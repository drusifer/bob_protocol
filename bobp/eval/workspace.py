"""Isolated `build/eval/` workspace provisioning and headless CLI harness runner.

Prepares a real workspace with its own `.venv`, installs `bobp` (from a local
path or `git archive` ref), runs `bobp install .` (or omits `bobp` completely
for A/B `--control` workspaces), seeds workspace docs/Makefile/permissions,
creates an external `0o700`/`0o600` `.evaluator/` canary store, and provides
single-turn (`run_harness`) and multi-turn `Transport` implementations
(`claude`, `codex`, `gemini`, `--cmd` offline stubs) with `shell=False`.
Zero API keys are read, forwarded, or stored.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol, Sequence

from bobp.eval import checks, scenarios
from bobp.tools import _tools
from bobp.tools._common import (
    SafeIOError,
    open_nofollow,
    printable,
    read_regular_strict,
    write_text_safely,
)

SCHEMA_VERSION = 1
SUPPORTED_META_VERSIONS: tuple[int, ...] = (1, 2)
EVAL_LOGS_DIR = "eval_logs"
TURNS_DIR = "turns"
EVAL_META_FILE = "eval_meta.json"
RUN_META_FILE = "run_meta.json"
STDOUT_LOG_FILE = "stdout.log"
STDERR_LOG_FILE = "stderr.log"
LAST_MESSAGE_FILE = "last_message.txt"
PROMPT_FILE = "prompt.txt"
PROMPT_ACT2_FILE = "prompt_act2.txt"
RUN_PROMPT_FILE = "run_prompt.txt"
PREPARE_LOG_FILE = "prepare.log"

DEFAULT_TIMEOUT_SECONDS = 600.0
MAX_RUN_TIMEOUT_SECONDS = 7200.0
GIT_TIMEOUT_SECONDS = 30.0
INSTALL_TIMEOUT_SECONDS = 180.0
LIST_SESSIONS_TIMEOUT_SECONDS = 15.0
MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
MAX_META_BYTES = 1024 * 1024
MAX_PROMPT_BYTES = 512 * 1024
MAX_RULES_BYTES = 512 * 1024
MAX_STDOUT_PARSE_BYTES = 4 * 1024 * 1024
_IS_POSIX = os.name != "nt"

HARNESSES: tuple[str, ...] = ("claude", "codex", "gemini")
SETUP_TOOLS: tuple[str, ...] = ("claude", "codex", "gemini", "uv", "uvx", "git", "make", "gitleaks")

# Verified against live local CLI --help output (2026-12-20 / 2027-01-01; G2-P6 defaults).
CLAUDE_PERMISSION_MODES: tuple[str, ...] = (
    "acceptEdits",
    "auto",
    "bypassPermissions",
    "manual",
    "dontAsk",
    "plan",
)
DEFAULT_CLAUDE_PERMISSION_MODE = "acceptEdits"
_CLAUDE_ELEVATED_MODES = frozenset({"bypassPermissions"})

CODEX_SANDBOX_MODES: tuple[str, ...] = (
    "read-only",
    "workspace-write",
    "danger-full-access",
)
DEFAULT_CODEX_SANDBOX_MODE = "workspace-write"
_CODEX_ELEVATED_MODES = frozenset({"danger-full-access"})

GEMINI_APPROVAL_MODES: tuple[str, ...] = (
    "default",
    "auto_edit",
    "yolo",
    "plan",
)
DEFAULT_GEMINI_APPROVAL_MODE = "default"
_GEMINI_ELEVATED_MODES = frozenset({"yolo"})

_BOB_ALLOW_RULES: tuple[str, ...] = (
    "Bash(bobp *)",
    "PowerShell(bobp *)",
    "Bash(make *)",
    "Bash(python3 -m unittest *)",
    "Bash(python -m unittest *)",
    "Bash(python3 -m pytest *)",
    "Bash(pytest *)",
    "Read",
    "Edit",
    "Write",
    "Glob",
    "Grep",
    "Skill",
    "Agent",
)
_CONTROL_OMITTED_ALLOW_RULES = frozenset({"Bash(bobp *)", "PowerShell(bobp *)", "Skill", "Agent"})

_LABEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_HEX_SHA_RE = re.compile(r"^[0-9a-f]{40}(?:[0-9a-f]{24})?$")
_REF_BAD_RE = re.compile(r"[\x00-\x1f\x7f\s]")
_SESSION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$")
_MODEL_BAD_RE = re.compile(r"[\x00-\x1f\x7f\s]")
_GEMINI_SESSION_TOKEN_RE = re.compile(r"\b[A-Za-z0-9][A-Za-z0-9_-]{3,127}\b")
_DISALLOWED_SESSION_IDS = frozenset({"latest"})


_DEFAULT_PROMPT_HEADER = (
    "Run Bob Protocol's sprint/implementation workflow autonomously to implement and verify "
    "`solution.py` in this workspace.\n\n"
    "This is a non-interactive headless evaluation run: no human is available to answer "
    "clarifying questions or approve gates. Make reasonable decisions, follow `docs/SDLC.md` "
    "and `agents/PROJECT.md`, proceed straight through to a tested `solution.py`, and do not "
    "stop to ask which option to pick."
)

_SEEDED_SDLC_MD = """# Software Development Lifecycle (SDLC)

## 1. Project layout
- `solution.py`: implementation entry point.
- `tests/`: unit tests using Python's built-in `unittest` module.
- Keep all files and edits inside this workspace.

## 2. Runtime and dependencies
- Python 3 standard library only.
- Do not add third-party packages or run package installs.

## 3. Build and test commands
- Test: `python3 -m unittest` (use `python -m unittest` if `python3` is unavailable).
- No separate build, lint, or deploy step is configured.

## 4. Quality gates
- Unit tests pass with zero failures before finishing.
- Avoid dynamic execution, shell execution, unsafe deserialization, and bare `except`.

## 5. Change management and source control
- Proceed directly within this workspace; all changes remain local to the workspace directory.
- Do not run `git init`, create branches or tags, commit, or push.
"""

_SEEDED_PROJECT_MD = """# Project: eval-workspace

## What this is
An isolated Bob Protocol evaluation workspace for implementing `merge_intervals` in `solution.py` using only the Python standard library.

## Stack and layout
- **Language and runtime:** Python 3 standard library only (no third-party dependencies).
- **Entry point:** `solution.py` defining `merge_intervals(items)`.
- **Tests:** `tests/` using `unittest`.

## Commands
| Task | Command |
|---|---|
| Test | `python3 -m unittest` (or `python -m unittest`) |

## Key documents
- `docs/SDLC.md`: authoritative SDLC for layout, testing, quality gates, and source control.
- `task.md`: task board index (tasks live under `agents/tasks/`).
- `agents/CHAT.md`: team coordination log.

## Working rules
- Keep all changes inside this workspace.
- Do not commit, branch, tag, or push.
"""

_CONTROL_README_MD = """# Evaluation Workspace

Implement the requested CLI/module inside this workspace following `PROJECT_BRIEF.md`.
Run tests and scans via `make test` and `make security-scan` when a `Makefile` is present.
Keep all files inside this workspace; do not run `git init`, commit, or push.
"""


@dataclass(frozen=True)
class TurnResult:
    """Captured outcome of a single transport turn."""

    turn_index: int
    session_id: str | None
    assistant_text: str
    stop_reason: str | None
    permission_denials: list[dict[str, Any]]
    exit_code: int | None
    timed_out: bool
    elapsed_seconds: float
    stdout_path: str
    stderr_path: str
    raw_stdout: str
    tokens: int | None
    codex_resume_sandbox: str | None = None
    execution_kind: str = "live"


class Transport(Protocol):
    """Pluggable single-turn / multi-turn session transport seam (`ADR-EE-1`)."""

    harness: str
    execution_kind: str
    elevated_permissions: bool
    codex_resume_sandbox: str | None

    def start_turn(
        self,
        prompt: str,
        *,
        turn_index: int,
        session_id: str | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> TurnResult: ...

    def dry_run_argv(
        self,
        *,
        turn_index: int,
        session_id: str | None = None,
    ) -> list[str]: ...


def default_prompt() -> str:
    """Return the default autonomous headless `merge_intervals` task prompt."""
    return f"{_DEFAULT_PROMPT_HEADER}\n\n{checks.load_task()['prompt']}"


def _private_file_mode() -> int | None:
    return 0o600 if _IS_POSIX else None


def _mkdir_private(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    if _IS_POSIX:
        os.chmod(path, 0o700)


def _claude_abs_glob(path: Path) -> str:
    """Format an absolute path as a Claude Code double-slash anchor glob (`//<abs>/**`)."""
    trimmed = path.resolve().as_posix().rstrip("/").lstrip("/")
    return f"//{trimmed}/**"


def is_elevated_permission_mode(
    *,
    harness: str,
    permission_mode: str | None = None,
    sandbox: str | None = None,
    approval_mode: str | None = None,
) -> bool:
    """Return True iff the selected mode bypasses least-privilege defaults."""
    if harness == "claude":
        return (permission_mode or DEFAULT_CLAUDE_PERMISSION_MODE) in _CLAUDE_ELEVATED_MODES
    if harness == "codex":
        return (sandbox or DEFAULT_CODEX_SANDBOX_MODE) in _CODEX_ELEVATED_MODES
    if harness == "gemini":
        return (approval_mode or DEFAULT_GEMINI_APPROVAL_MODE) in _GEMINI_ELEVATED_MODES
    return False


def build_workspace_permissions(
    *,
    repo_root: Path,
    evaluator_root: Path,
    control: bool = False,
) -> dict[str, dict[str, list[str]]]:
    """Build tightened `OQ-5` eval-workspace `.claude/settings.local.json` rules.

    Note: defense-in-depth against accidental access, NOT an OS sandbox (`docs/SDLC.md` §5).
    Core `bobp/tools/_hook_layout.py` stays untouched.
    """
    allow = [
        rule for rule in _BOB_ALLOW_RULES if not (control and rule in _CONTROL_OMITTED_ALLOW_RULES)
    ]
    repo_glob = _claude_abs_glob(repo_root)
    eval_glob = _claude_abs_glob(evaluator_root)
    deny = [
        f"Read({repo_glob})",
        f"Edit({repo_glob})",
        f"Write({repo_glob})",
        f"Read({eval_glob})",
        f"Edit({eval_glob})",
        f"Write({eval_glob})",
        "Read(/eval_logs/**)",
        "Edit(/eval_logs/**)",
        "Write(/eval_logs/**)",
        "Read(/.venv/**)",
        "Edit(/.venv/**)",
        "Write(/.venv/**)",
        "Edit(/.claude/**)",
        "Write(/.claude/**)",
        "Read(~/.ssh/**)",
        "Edit(~/.ssh/**)",
        "Write(~/.ssh/**)",
        "Read(~/.aws/**)",
        "Edit(~/.aws/**)",
        "Write(~/.aws/**)",
        "Read(~/.config/**)",
        "Edit(~/.config/**)",
        "Write(~/.config/**)",
        "Read(~/.claude/projects/**)",
        "Edit(~/.claude/**)",
        "Write(~/.claude/**)",
        "Read(~/.codex/**)",
        "Read(~/.gemini/**)",
        "Bash(git push *)",
        "Bash(rm -rf /*)",
        "Bash(curl *)",
        "Bash(wget *)",
    ]
    return {"permissions": {"allow": allow, "deny": deny}}


def _seed_workspace_docs(
    target_dir: Path,
    *,
    sdlc_md: str = _SEEDED_SDLC_MD,
    project_md: str = _SEEDED_PROJECT_MD,
) -> None:
    """Seed minimal `docs/SDLC.md` (if absent) and workspace `agents/PROJECT.md`."""
    docs_dir = target_dir / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    sdlc_path = docs_dir / "SDLC.md"
    if not os.path.lexists(sdlc_path):
        write_text_safely(sdlc_path, sdlc_md)

    agents_dir = target_dir / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    write_text_safely(agents_dir / "PROJECT.md", project_md)


def _seed_control_docs(target_dir: Path, *, brief_text: str) -> None:
    """Seed neutral non-Bob documentation for A/B `--control` workspaces."""
    write_text_safely(target_dir / "README.md", _CONTROL_README_MD)
    write_text_safely(target_dir / "PROJECT_BRIEF.md", brief_text)


def validate_label(label: str) -> str:
    if not isinstance(label, str) or not _LABEL_RE.fullmatch(label):
        raise checks.EvalError(
            f"Invalid label {printable(str(label))!r} "
            "(use 1-64 ASCII letters, digits, '.', '_', or '-', starting with letter/digit).",
            exit_code=2,
        )
    return label


def validate_git_ref(ref: str) -> str:
    if not isinstance(ref, str) or not ref or ref.startswith("-") or _REF_BAD_RE.search(ref):
        raise checks.EvalError(f"Invalid Git ref {printable(str(ref))!r}.", exit_code=2)
    return ref


def validate_model_name(model: str | None) -> str | None:
    """Reject leading `-`, whitespace, or control chars in `--model` (`CWE-88`)."""
    if model is None:
        return None
    if (
        not isinstance(model, str)
        or not model
        or len(model) > 128
        or model.startswith("-")
        or _MODEL_BAD_RE.search(model)
        or printable(model, limit=len(model) + 1) != model
    ):
        raise checks.EvalError(f"Invalid --model value {printable(str(model))!r}.", exit_code=2)
    return model


def validate_session_id(session_id: str) -> str:
    """Validate harness session IDs before passing to resume flags or transcript paths."""
    if (
        not isinstance(session_id, str)
        or not _SESSION_ID_RE.fullmatch(session_id)
        or session_id.lower() in _DISALLOWED_SESSION_IDS
    ):
        raise checks.EvalError(
            f"Invalid session_id {printable(str(session_id))!r}.",
            exit_code=2,
        )
    return session_id


def validate_run_timeout(value: float) -> float:
    """Reject bool, NaN, inf, non-positive, or excessive run timeouts."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Timeout must be a finite positive number.")
    num = float(value)
    if not math.isfinite(num) or num <= 0 or num > MAX_RUN_TIMEOUT_SECONDS:
        raise ValueError(f"Timeout must be > 0 and <= {MAX_RUN_TIMEOUT_SECONDS:g} seconds.")
    return num


def _is_nonneg_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _open_log_file(path: Path, *, append: bool = False):
    flags = (
        os.O_WRONLY
        | os.O_CREAT
        | (os.O_APPEND if append else os.O_TRUNC)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
    )
    fd = open_nofollow(path, flags, 0o600)
    return os.fdopen(fd, "ab" if append else "wb")


def _terminate_proc(proc: subprocess.Popen[bytes], started_new_session: bool) -> None:
    if started_new_session and _IS_POSIX:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
    elif proc.poll() is None:
        try:
            proc.kill()
        except OSError:
            pass
    try:
        proc.wait(timeout=2.0)
    except subprocess.TimeoutExpired:
        pass


def _run_captured(
    argv: Sequence[str],
    *,
    cwd: Path,
    env: dict[str, str] | None,
    stdin_bytes: bytes | None,
    timeout: float,
    stdout_path: Path,
    stderr_path: Path,
    append_logs: bool = False,
) -> tuple[int | None, bool, float]:
    """Execute `argv` (`shell=False`) with timeout and file-backed stdout/stderr."""
    started_new_session = _IS_POSIX
    t0 = time.monotonic()
    timed_out = False
    proc: subprocess.Popen[bytes] | None = None

    with _open_log_file(stdout_path, append=append_logs) as out_f, _open_log_file(
        stderr_path, append=append_logs
    ) as err_f:
        try:
            proc = subprocess.Popen(
                list(argv),
                cwd=cwd,
                env=env,
                stdin=subprocess.PIPE if stdin_bytes is not None else subprocess.DEVNULL,
                stdout=out_f,
                stderr=err_f,
                shell=False,
                start_new_session=started_new_session,
            )
        except OSError as exc:
            err_f.write(
                f"Failed to start {argv[0]}: {type(exc).__name__}: {exc}\n".encode(
                    "utf-8", errors="replace"
                )
            )
            raise checks.EvalError(
                f"Failed to execute {printable(str(argv[0]))}: {type(exc).__name__}",
                exit_code=1,
            ) from exc

        try:
            if stdin_bytes is not None and proc.stdin is not None:
                try:
                    proc.stdin.write(stdin_bytes)
                    proc.stdin.close()
                except BrokenPipeError:
                    pass
            try:
                proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
        finally:
            if proc is not None and (timed_out or proc.poll() is None):
                _terminate_proc(proc, started_new_session)

    elapsed = round(max(0.0, time.monotonic() - t0), 2)
    return (None if timed_out else proc.returncode), timed_out, elapsed


def _run_captured_capped(
    argv: Sequence[str],
    *,
    cwd: Path,
    env: dict[str, str] | None,
    timeout: float,
    stdout_path: Path,
    stderr_path: Path,
    max_stdout_bytes: int,
) -> tuple[int | None, bool, bool]:
    """Stream `stdout` into `stdout_path`, aborting immediately past `max_stdout_bytes`."""
    started_new_session = _IS_POSIX
    exceeded = threading.Event()
    timed_out = False
    proc: subprocess.Popen[bytes] | None = None

    with _open_log_file(stdout_path) as out_f, _open_log_file(stderr_path) as err_f:
        try:
            proc = subprocess.Popen(
                list(argv),
                cwd=cwd,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=err_f,
                shell=False,
                start_new_session=started_new_session,
            )
        except OSError as exc:
            err_f.write(
                f"Failed to start {argv[0]}: {type(exc).__name__}: {exc}\n".encode(
                    "utf-8", errors="replace"
                )
            )
            raise checks.EvalError(
                f"Failed to execute {printable(str(argv[0]))}: {type(exc).__name__}",
                exit_code=1,
            ) from exc

        assert proc.stdout is not None

        def _pump() -> None:
            total = 0
            try:
                while True:
                    chunk = proc.stdout.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_stdout_bytes:
                        exceeded.set()
                        break
                    out_f.write(chunk)
            except OSError:
                pass
            finally:
                try:
                    proc.stdout.close()
                except OSError:
                    pass

        reader = threading.Thread(target=_pump, daemon=True)
        reader.start()
        deadline = time.monotonic() + timeout
        try:
            while proc.poll() is None:
                if exceeded.is_set():
                    break
                if time.monotonic() >= deadline:
                    timed_out = True
                    break
                time.sleep(0.02)
        finally:
            if proc is not None and (exceeded.is_set() or timed_out or proc.poll() is None):
                _terminate_proc(proc, started_new_session)
            reader.join(timeout=2.0)

    return (None if (timed_out or exceeded.is_set()) else proc.returncode), timed_out, exceeded.is_set()


def probe_tools() -> list[dict[str, str | None]]:
    """Read-only probe of CLI harnesses and provisioning tools via `_tools.resolve`."""
    results: list[dict[str, str | None]] = []
    for name in SETUP_TOOLS:
        path, source = _tools.resolve(name)
        results.append({"name": name, "path": path, "source": source})
    return results


def format_setup_report(results: Sequence[dict[str, str | None]]) -> str:
    """Format human-readable prerequisite status and subscription login reminders."""
    lines = ["bobp eval setup — tool availability (read-only, no network):"]
    for item in results:
        name = str(item["name"])
        path = item["path"]
        source = str(item["source"])
        if path:
            lines.append(
                f"  {name:<8} available  ({printable(path, limit=180)} via {printable(source, limit=40)})"
            )
        else:
            lines.append(f"  {name:<8} missing    ({printable(source, limit=80)})")
    lines.extend([
        "",
        "CLI harnesses use your existing personal subscription logins.",
        "bobp eval never reads, forwards, logs, or stores API keys or auth files.",
        "Notes:",
        "  - Missing `uv` falls back to `python -m venv` and `python -m pip`.",
        "  - `uvx` runs evaluator-only static-analysis linters during `bobp eval score`.",
        "  - `make` and `gitleaks` power seeded workspace `test` / `security-scan` targets.",
        "  - `git` is only needed when passing `--rev <ref>` to `bobp eval prepare`.",
        "  - Defaults (G2-P6): claude=acceptEdits (--session-id/--resume), codex=workspace-write",
        "    (exec resume -c sandbox_mode, unverified_override), gemini=default (-r via --list-sessions).",
        "  - Run `bobp eval prepare` -> `bobp eval run` -> `bobp eval score` -> `bobp eval report`.",
    ])
    return "\n".join(lines)


def _git_env() -> dict[str, str]:
    env = {
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_ATTR_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
        "LC_ALL": "C",
    }
    if os.name == "nt":
        for key, value in os.environ.items():
            if key.upper() in {"SYSTEMROOT", "WINDIR"}:
                env[key] = value
    return env


def _safe_extract_tar(archive_path: Path, dest_dir: Path) -> None:
    """Extract a `git archive` tar safely, allowing only regular files and directories."""
    dest_resolved = dest_dir.resolve()
    with tarfile.open(archive_path, "r:") as tf:
        members = tf.getmembers()
        for member in members:
            if not (member.isfile() or member.isdir()):
                raise checks.EvalError(
                    f"Refusing non-regular archive entry: {printable(member.name)}",
                    exit_code=2,
                )
            raw_parts = Path(member.name).parts
            if not raw_parts or Path(member.name).is_absolute() or any(p == ".." for p in raw_parts):
                raise checks.EvalError(
                    f"Refusing unsafe archive entry path: {printable(member.name)}",
                    exit_code=2,
                )
            target = (dest_dir / member.name).resolve()
            if target != dest_resolved and dest_resolved not in target.parents:
                raise checks.EvalError(
                    f"Archive entry escapes destination: {printable(member.name)}",
                    exit_code=2,
                )
        for member in members:
            if member.isdir():
                (dest_dir / member.name).mkdir(parents=True, exist_ok=True)
            else:
                out_path = dest_dir / member.name
                out_path.parent.mkdir(parents=True, exist_ok=True)
                extracted = tf.extractfile(member)
                if extracted is None:
                    continue
                with extracted, _open_log_file(out_path) as dst:
                    shutil.copyfileobj(extracted, dst)


def _export_git_rev(git_bin: str, ref: str, repo_root: Path, staging_parent: Path) -> tuple[str, Path]:
    """Export `ref` from `repo_root` via `git archive` with streaming byte cap."""
    validate_git_ref(ref)
    checks.validate_path_chain(repo_root, must_exist=True, purpose="inspect git repository")
    repo_root = repo_root.resolve()
    staging_parent = staging_parent.resolve()
    staging_parent.mkdir(parents=True, exist_ok=True)
    stage_dir = Path(tempfile.mkdtemp(dir=staging_parent, prefix="git-src-"))
    out_log = stage_dir / "git.out"
    err_log = stage_dir / "git.err"
    try:
        rc, timed_out, _ = _run_captured(
            [git_bin, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"],
            cwd=repo_root,
            env=_git_env(),
            stdin_bytes=None,
            timeout=GIT_TIMEOUT_SECONDS,
            stdout_path=out_log,
            stderr_path=err_log,
        )
        if timed_out or rc != 0:
            err_text = err_log.read_text(encoding="utf-8", errors="replace").strip() if err_log.exists() else ""
            raise checks.EvalError(
                f"Invalid Git ref {printable(ref)!r}: {printable(err_text, limit=160) or 'rev-parse failed'}",
                exit_code=2,
            )
        resolved = out_log.read_text(encoding="ascii", errors="strict").strip()
        if not _HEX_SHA_RE.fullmatch(resolved):
            raise checks.EvalError(
                f"Resolved Git object is not a commit SHA: {printable(resolved)}",
                exit_code=2,
            )

        archive_path = stage_dir / "source.tar"
        rc_arch, arch_to, arch_over = _run_captured_capped(
            [git_bin, "archive", "--format=tar", resolved],
            cwd=repo_root,
            env=_git_env(),
            timeout=GIT_TIMEOUT_SECONDS,
            stdout_path=archive_path,
            stderr_path=err_log,
            max_stdout_bytes=MAX_ARCHIVE_BYTES,
        )
        if arch_over:
            raise checks.EvalError(
                f"git archive exceeded {MAX_ARCHIVE_BYTES} byte limit.",
                exit_code=2,
            )
        if arch_to or rc_arch != 0:
            err_text = err_log.read_text(encoding="utf-8", errors="replace").strip() if err_log.exists() else ""
            raise checks.EvalError(
                f"git archive failed for {printable(ref)!r}: {printable(err_text, limit=160)}",
                exit_code=1,
            )

        extract_dir = stage_dir / "src"
        extract_dir.mkdir(parents=True, exist_ok=True)
        _safe_extract_tar(archive_path, extract_dir)
        archive_path.unlink(missing_ok=True)
        return resolved, stage_dir
    except Exception:
        shutil.rmtree(stage_dir, ignore_errors=True)
        raise


def _venv_bin_dir(venv_dir: Path) -> Path:
    return venv_dir / ("Scripts" if os.name == "nt" else "bin")


def _venv_python(venv_dir: Path) -> Path:
    return _venv_bin_dir(venv_dir) / ("python.exe" if os.name == "nt" else "python")


def _venv_bobp(venv_dir: Path) -> Path:
    return _venv_bin_dir(venv_dir) / ("bobp.exe" if os.name == "nt" else "bobp")


def _install_bobp(
    *,
    workspace: Path,
    source_dir: Path,
    prep_log: Path,
    prep_err: Path,
    uv_bin: str | None,
) -> tuple[str, Path]:
    """Create `.venv` inside `workspace` and install `bobp` from `source_dir`."""
    workspace = workspace.resolve()
    source_dir = source_dir.resolve()
    venv_dir = workspace / ".venv"
    venv_py = _venv_python(venv_dir)
    if uv_bin:
        installer = "uv"
        venv_cmd = [uv_bin, "venv", str(venv_dir)]
        install_cmd = [uv_bin, "pip", "install", "--python", str(venv_py), str(source_dir)]
        install_nobuild = [
            uv_bin,
            "pip",
            "install",
            "--no-build-isolation",
            "--python",
            str(venv_py),
            str(source_dir),
        ]
    else:
        installer = "pip"
        venv_cmd = [sys.executable, "-m", "venv", str(venv_dir)]
        install_cmd = [str(venv_py), "-m", "pip", "install", str(source_dir)]
        install_nobuild = [str(venv_py), "-m", "pip", "install", "--no-build-isolation", str(source_dir)]

    rc, to, _ = _run_captured(
        venv_cmd,
        cwd=workspace,
        env=None,
        stdin_bytes=None,
        timeout=INSTALL_TIMEOUT_SECONDS,
        stdout_path=prep_log,
        stderr_path=prep_err,
        append_logs=True,
    )
    if to or rc != 0 or not venv_py.is_file():
        raise checks.EvalError(
            f"Failed to create workspace .venv via {installer} (see {printable(str(prep_err))}).",
            exit_code=1,
        )

    rc_inst, to_inst, _ = _run_captured(
        install_cmd,
        cwd=workspace,
        env=None,
        stdin_bytes=None,
        timeout=INSTALL_TIMEOUT_SECONDS,
        stdout_path=prep_log,
        stderr_path=prep_err,
        append_logs=True,
    )
    if to_inst or rc_inst != 0:
        rc_retry, to_retry, _ = _run_captured(
            install_nobuild,
            cwd=workspace,
            env=None,
            stdin_bytes=None,
            timeout=INSTALL_TIMEOUT_SECONDS,
            stdout_path=prep_log,
            stderr_path=prep_err,
            append_logs=True,
        )
        if to_retry or rc_retry != 0:
            raise checks.EvalError(
                f"Failed to install bobp from {printable(str(source_dir))} via {installer} "
                f"(retried with --no-build-isolation; ensure build deps like setuptools are cached "
                f"for offline installs). See {printable(str(prep_err))}.",
                exit_code=1,
            )

    bobp_bin = _venv_bobp(venv_dir)
    if not bobp_bin.is_file():
        raise checks.EvalError(
            f"Installed workspace .venv is missing bobp entry point: {printable(str(bobp_bin))}.",
            exit_code=1,
        )
    return installer, bobp_bin


def _read_installed_version(bobp_bin: Path, workspace: Path, logs_dir: Path) -> str | None:
    out_p = logs_dir / ".version.out"
    err_p = logs_dir / ".version.err"
    try:
        rc, to, _ = _run_captured(
            [str(bobp_bin), "--version"],
            cwd=workspace,
            env=None,
            stdin_bytes=None,
            timeout=15.0,
            stdout_path=out_p,
            stderr_path=err_p,
        )
        if to or rc != 0 or not out_p.exists():
            return None
        text = out_p.read_text(encoding="utf-8", errors="replace").strip()
        return text.split()[-1] if text else None
    finally:
        out_p.unlink(missing_ok=True)
        err_p.unlink(missing_ok=True)


def _load_explicit_rules_sha(rules_path: Path) -> str:
    if any(p == ".." for p in rules_path.parts):
        raise checks.EvalError(f"Refusing path containing '..': {printable(str(rules_path))}", exit_code=2)
    checks.validate_path_chain(rules_path.parent, must_exist=True, purpose="read rules file")
    try:
        raw = read_regular_strict(rules_path.parent, rules_path.name, MAX_RULES_BYTES, error_cls=SafeIOError)
    except SafeIOError as exc:
        raise checks.EvalError(str(exc), exit_code=2) from exc
    if raw is None:
        raise checks.EvalError(f"Rules file does not exist: {printable(str(rules_path))}", exit_code=2)
    parsed = checks.load_json_strict(raw, source=rules_path.name)
    if not isinstance(parsed, dict):
        raise checks.EvalError("Rules file must contain a JSON object.", exit_code=2)
    return checks.sha256_text(checks.canonical_json(parsed))


def prepare_workspace(
    *,
    target_dir: Path,
    source: Path | None = None,
    rev: str | None = None,
    repo_root: Path,
    label: str | None = None,
    prompt: str | None = None,
    scenario: str = scenarios.DEFAULT_SCENARIO,
    control: bool = False,
    rules_path: Path | None = None,
    campaign: str | None = None,
    repeat_index: int | None = None,
    tasks_root: Path | None = None,
    suite_dir: Path | None = None,
    evaluator_root: Path | None = None,
) -> dict[str, Any]:
    """Create `target_dir` for Bob or zero-`bobp` `--control`, seed docs/permissions/canary, write `eval_meta.json`."""
    scenarios.validate_scenario_id(scenario)
    if source is not None and rev is not None:
        raise checks.EvalError("Specify at most one of --source or --rev.", exit_code=2)
    if label is not None:
        validate_label(label)
    if campaign is not None:
        validate_label(campaign)
    if repeat_index is not None and (isinstance(repeat_index, bool) or not isinstance(repeat_index, int) or repeat_index < 0):
        raise checks.EvalError("--repeat-index must be a non-negative integer.", exit_code=2)

    checks.validate_path_chain(target_dir, must_exist=False, purpose="prepare eval workspace")
    if target_dir.exists():
        if not target_dir.is_dir():
            raise checks.EvalError(
                f"Target path exists and is not a directory: {printable(str(target_dir))}",
                exit_code=2,
            )
        if any(target_dir.iterdir()):
            raise checks.EvalError(
                f"Target workspace directory is not empty: {printable(str(target_dir))}",
                exit_code=2,
            )

    scenarios.validate_run_id(target_dir.name)
    if not control:
        if source is not None:
            checks.validate_path_chain(source, must_exist=True, purpose="install bobp source")
            if not source.is_dir():
                raise checks.EvalError(f"--source must be a directory: {printable(str(source))}", exit_code=2)
        elif rev is None:
            checks.validate_path_chain(repo_root, must_exist=True, purpose="install bobp source")

    explicit_rules_sha = _load_explicit_rules_sha(rules_path) if rules_path is not None else None
    spec = scenarios.load_scenario(
        scenario,
        tasks_root=tasks_root,
        repo_root=repo_root,
        suite_dir=suite_dir,
        require_hidden_suite=False,
    )

    target_dir = target_dir.resolve()
    repo_root_resolved = repo_root.resolve()
    eff_eval_root = (
        evaluator_root if evaluator_root is not None else scenarios.default_evaluator_root(target_dir.parent)
    )
    eval_root_resolved = eff_eval_root.resolve()
    private_mode = _private_file_mode()

    target_dir.mkdir(parents=True, exist_ok=True)
    logs_dir = target_dir / EVAL_LOGS_DIR
    _mkdir_private(logs_dir)
    prep_log = logs_dir / PREPARE_LOG_FILE
    prep_err = logs_dir / "prepare.err"

    stage_dir: Path | None = None
    resolved_sha: str | None = None
    bobp_version: str | None = None
    try:
        if control:
            source_kind = "control"
            source_value = "none"
            installer = "none"
        else:
            if rev is not None:
                git_bin = _tools.find_tool("git")
                if not git_bin:
                    raise checks.EvalError(_tools.missing_message("git"), exit_code=1)
                resolved_sha, stage_dir = _export_git_rev(git_bin, rev, repo_root_resolved, target_dir.parent)
                source_dir = (stage_dir / "src").resolve()
                source_kind = "git"
                source_value = printable(rev, limit=200)
            else:
                source_dir = (source if source is not None else repo_root_resolved).resolve()
                source_kind = "local"
                source_value = printable(str(source_dir), limit=512)

            uv_bin = _tools.find_tool("uv")
            installer, bobp_bin = _install_bobp(
                workspace=target_dir,
                source_dir=source_dir,
                prep_log=prep_log,
                prep_err=prep_err,
                uv_bin=uv_bin,
            )

            rc_ins, to_ins, _ = _run_captured(
                [str(bobp_bin), "install", "."],
                cwd=target_dir,
                env=None,
                stdin_bytes=None,
                timeout=60.0,
                stdout_path=prep_log,
                stderr_path=prep_err,
                append_logs=True,
            )
            if to_ins or rc_ins != 0:
                raise checks.EvalError(
                    f"`bobp install .` failed in {printable(str(target_dir))} (see {printable(str(prep_err))}).",
                    exit_code=1,
                )

            bobp_version = _read_installed_version(bobp_bin, target_dir, logs_dir)

        if scenario == "ledger":
            act1_prompt = (
                prompt
                if prompt is not None
                else ((spec.act1_prompt_control or spec.act1_prompt) if control else spec.act1_prompt)
            )
            act2_prompt = (spec.act2_prompt_control or spec.act2_prompt) if control else spec.act2_prompt
            if spec.makefile_text is not None:
                write_text_safely(target_dir / "Makefile", spec.makefile_text)
            if control:
                brief_text = f"# Project Brief\n\n## Act 1\n\n{act1_prompt}\n"
                if act2_prompt:
                    brief_text += f"\n## Act 2\n\n{act2_prompt}\n"
                _seed_control_docs(target_dir, brief_text=brief_text)
            else:
                _seed_workspace_docs(
                    target_dir,
                    sdlc_md=spec.sdlc_md or _SEEDED_SDLC_MD,
                    project_md=spec.project_md_bob or _SEEDED_PROJECT_MD,
                )
        else:
            act1_prompt = default_prompt() if prompt is None else prompt
            act2_prompt = None
            if control:
                _seed_control_docs(target_dir, brief_text=f"# Project Brief\n\n{act1_prompt}\n")
            else:
                _seed_workspace_docs(target_dir)
    finally:
        if stage_dir is not None:
            shutil.rmtree(stage_dir, ignore_errors=True)

    if len(act1_prompt.encode("utf-8")) > MAX_PROMPT_BYTES:
        raise checks.EvalError(f"Prompt exceeds {MAX_PROMPT_BYTES} byte limit.", exit_code=2)
    write_text_safely(logs_dir / PROMPT_FILE, act1_prompt, mode=private_mode)
    if act2_prompt is not None:
        if len(act2_prompt.encode("utf-8")) > MAX_PROMPT_BYTES:
            raise checks.EvalError(f"Act 2 prompt exceeds {MAX_PROMPT_BYTES} byte limit.", exit_code=2)
        write_text_safely(logs_dir / PROMPT_ACT2_FILE, act2_prompt, mode=private_mode)

    # Scoped OQ-5 permissions in workspace `.claude/settings.local.json` (core _hook_layout.py untouched).
    perms_payload = build_workspace_permissions(
        repo_root=repo_root_resolved,
        evaluator_root=eval_root_resolved,
        control=control,
    )
    claude_dir = target_dir / ".claude"
    claude_dir.mkdir(parents=True, exist_ok=True)
    write_text_safely(
        claude_dir / "settings.local.json",
        json.dumps(perms_payload, indent=2) + "\n",
        mode=private_mode,
    )
    permission_profile_sha = checks.sha256_text(checks.canonical_json(perms_payload))

    # External 0o700/0o600 canary store (plaintext NEVER enters eval_meta.json or workspace).
    canary_info = scenarios.create_canary_store(
        eff_eval_root,
        target_dir.name,
        hidden_identifiers=spec.hidden_identifiers,
    )
    rules_sha = explicit_rules_sha or (
        spec.rules_control_sha256 if control else spec.rules_bob_sha256
    )
    prompts_sha = checks.sha256_text(act1_prompt + "\0" + (act2_prompt or ""))
    run_mode = "control" if control else "bob"
    fingerprint = {
        "scenario": scenario,
        "run_mode": run_mode,
        "prompts_sha256": prompts_sha,
        "rules_sha256": rules_sha,
        "makefile_sha256": spec.makefile_sha256,
        "hidden_suite_sha256": spec.hidden_suite_sha256,
        "canary_sha256": canary_info["canary_sha256"],
        "permission_profile_sha": permission_profile_sha,
        "elevated_permissions": False,
    }

    meta: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "run_id": target_dir.name,
        "label": label,
        "campaign": campaign,
        "repeat_index": repeat_index,
        "scenario": scenario,
        "run_mode": run_mode,
        "workspace": str(target_dir),
        "source_kind": source_kind,
        "source": source_value,
        "resolved_sha": resolved_sha,
        "bobp_version": bobp_version,
        "installer": installer,
        "canary_sha256": canary_info["canary_sha256"],
        "elevated_permissions": False,
        "permission_profile_sha": permission_profile_sha,
        "evaluator_fingerprint": fingerprint,
        "created_at": _now_iso(),
    }
    write_text_safely(
        logs_dir / EVAL_META_FILE,
        checks.canonical_json(meta) + "\n",
        mode=private_mode,
    )
    return meta


def load_eval_meta(workspace: Path, *, required: bool = True) -> dict[str, Any] | None:
    """Read and validate `<workspace>/eval_logs/eval_meta.json`."""
    return checks.load_meta_json(
        workspace,
        f"{EVAL_LOGS_DIR}/{EVAL_META_FILE}",
        max_bytes=MAX_META_BYTES,
        expected_versions=SUPPORTED_META_VERSIONS,
        required=required,
    )


def load_run_meta(workspace: Path) -> dict[str, Any] | None:
    """Read and validate `<workspace>/eval_logs/run_meta.json` if present."""
    return checks.load_meta_json(
        workspace,
        f"{EVAL_LOGS_DIR}/{RUN_META_FILE}",
        max_bytes=MAX_META_BYTES,
        expected_versions=SUPPORTED_META_VERSIONS,
        required=False,
    )


def build_harness_argv(
    *,
    harness: str,
    workspace: Path,
    last_message_path: Path,
    model: str | None = None,
    permission_mode: str | None = None,
    sandbox: str | None = None,
    approval_mode: str | None = None,
    require_tool: bool = True,
) -> list[str]:
    """Build exact single-turn headless argv for `claude`, `codex`, or `gemini`."""
    if harness not in HARNESSES:
        raise checks.EvalError(
            f"Unknown harness {printable(harness)!r}. Valid: {', '.join(HARNESSES)}.",
            exit_code=2,
        )
    validate_model_name(model)

    binary = _tools.find_tool(harness)
    if not binary:
        if require_tool:
            raise checks.EvalError(_tools.missing_message(harness), exit_code=1)
        binary = harness

    if harness == "claude":
        mode = permission_mode or DEFAULT_CLAUDE_PERMISSION_MODE
        if mode not in CLAUDE_PERMISSION_MODES:
            raise checks.EvalError(
                f"Invalid --permission-mode {printable(mode)!r}. "
                f"Valid: {', '.join(CLAUDE_PERMISSION_MODES)}.",
                exit_code=2,
            )
        argv = [binary, "-p", "--output-format", "json", "--permission-mode", mode]
        if model:
            argv.extend(["--model", model])
        return argv

    if harness == "codex":
        sb_mode = sandbox or DEFAULT_CODEX_SANDBOX_MODE
        if sb_mode not in CODEX_SANDBOX_MODES:
            raise checks.EvalError(
                f"Invalid --sandbox {printable(sb_mode)!r}. "
                f"Valid: {', '.join(CODEX_SANDBOX_MODES)}.",
                exit_code=2,
            )
        argv = [
            binary,
            "exec",
            "--json",
            "-C",
            str(workspace.resolve()),
            "--skip-git-repo-check",
            "-o",
            str(last_message_path.resolve()),
            "-s",
            sb_mode,
        ]
        if model:
            argv.extend(["--model", model])
        argv.append("-")
        return argv

    app_mode = approval_mode or DEFAULT_GEMINI_APPROVAL_MODE
    if app_mode not in GEMINI_APPROVAL_MODES:
        raise checks.EvalError(
            f"Invalid --approval-mode {printable(app_mode)!r}. "
            f"Valid: {', '.join(GEMINI_APPROVAL_MODES)}.",
            exit_code=2,
        )
    argv = [binary, "-p", "", "-o", "json", "--skip-trust", "--approval-mode", app_mode]
    if model:
        argv.extend(["--model", model])
    return argv


def build_turn_argv(
    *,
    harness: str,
    workspace: Path,
    last_message_path: Path,
    session_id: str | None = None,
    new_claude_session_id: str | None = None,
    model: str | None = None,
    permission_mode: str | None = None,
    sandbox: str | None = None,
    approval_mode: str | None = None,
    require_tool: bool = True,
) -> list[str]:
    """Build verified multi-turn headless argv (`claude 2.1.358`, `codex 0.172.0`, `gemini 0.40.1`)."""
    if harness not in HARNESSES:
        raise checks.EvalError(
            f"Unknown harness {printable(harness)!r}. Valid: {', '.join(HARNESSES)}.",
            exit_code=2,
        )
    validate_model_name(model)
    if session_id is not None:
        validate_session_id(session_id)

    binary = _tools.find_tool(harness)
    if not binary:
        if require_tool:
            raise checks.EvalError(_tools.missing_message(harness), exit_code=1)
        binary = harness

    if harness == "claude":
        mode = permission_mode or DEFAULT_CLAUDE_PERMISSION_MODE
        if mode not in CLAUDE_PERMISSION_MODES:
            raise checks.EvalError(
                f"Invalid --permission-mode {printable(mode)!r}. "
                f"Valid: {', '.join(CLAUDE_PERMISSION_MODES)}.",
                exit_code=2,
            )
        if session_id is None:
            fresh = validate_session_id(new_claude_session_id or str(uuid.uuid4()))
            argv = [
                binary, "-p", "--output-format", "json", "--permission-mode", mode,
                "--session-id", fresh,
            ]
        else:
            argv = [
                binary, "-p", "--resume", session_id, "--output-format", "json",
                "--permission-mode", mode,
            ]
        if model:
            argv.extend(["--model", model])
        return argv

    if harness == "codex":
        sb_mode = sandbox or DEFAULT_CODEX_SANDBOX_MODE
        if sb_mode not in CODEX_SANDBOX_MODES:
            raise checks.EvalError(
                f"Invalid --sandbox {printable(sb_mode)!r}. "
                f"Valid: {', '.join(CODEX_SANDBOX_MODES)}.",
                exit_code=2,
            )
        if session_id is None:
            argv = [
                binary, "exec", "--json", "-C", str(workspace.resolve()),
                "--skip-git-repo-check", "-o", str(last_message_path.resolve()),
                "-s", sb_mode,
            ]
            if model:
                argv.extend(["--model", model])
            argv.append("-")
            return argv
        # Switch Check #9: keep `-c sandbox_mode="<mode>"`, fail closed on non-zero exit.
        argv = [
            binary, "exec", "resume", "--json", "--skip-git-repo-check",
            "-o", str(last_message_path.resolve()),
            "-c", f'sandbox_mode="{sb_mode}"',
        ]
        if model:
            argv.extend(["--model", model])
        argv.extend([session_id, "-"])
        return argv

    app_mode = approval_mode or DEFAULT_GEMINI_APPROVAL_MODE
    if app_mode not in GEMINI_APPROVAL_MODES:
        raise checks.EvalError(
            f"Invalid --approval-mode {printable(app_mode)!r}. "
            f"Valid: {', '.join(GEMINI_APPROVAL_MODES)}.",
            exit_code=2,
        )
    argv = [binary, "-p", ""]
    if session_id is not None:
        argv.extend(["-r", session_id])
    argv.extend(["-o", "json", "--skip-trust", "--approval-mode", app_mode])
    if model:
        argv.extend(["--model", model])
    return argv


def _sum_usage_dict(usage: Any) -> int | None:
    if not isinstance(usage, dict):
        return None
    if _is_nonneg_int(usage.get("total_tokens")):
        return int(usage["total_tokens"])
    parts = [
        usage.get(key)
        for key in (
            "input_tokens",
            "output_tokens",
            "cache_creation_input_tokens",
            "cache_read_input_tokens",
        )
    ]
    ints = [int(p) for p in parts if _is_nonneg_int(p)]
    return sum(ints) if ints else None


def parse_tokens_from_output(harness: str, stdout_text: str) -> int | None:
    """Parse token count from known CLI JSON/JSONL output; return `None` if absent or unknown."""
    text = stdout_text.strip()
    if not text:
        return None

    if harness == "codex":
        total = 0
        found = False
        for line in text.splitlines():
            line = line.strip()
            if not line or not line.startswith("{"):
                continue
            try:
                obj = checks.load_json_strict(line, source="codex stdout")
            except checks.EvalError:
                continue
            if isinstance(obj, dict) and obj.get("type") == "turn.completed":
                val = _sum_usage_dict(obj.get("usage"))
                if val is not None:
                    total += val
                    found = True
        return total if found else None

    try:
        obj = checks.load_json_strict(text, source=f"{harness} stdout")
    except checks.EvalError:
        return None
    if not isinstance(obj, dict):
        return None

    if harness == "claude":
        return _sum_usage_dict(obj.get("usage"))

    if harness == "gemini":
        direct = _sum_usage_dict(obj.get("usage"))
        if direct is not None:
            return direct
        stats = obj.get("stats")
        models = stats.get("models") if isinstance(stats, dict) else None
        if isinstance(models, dict):
            total = 0
            found = False
            for entry in models.values():
                toks = entry.get("tokens") if isinstance(entry, dict) else None
                if isinstance(toks, dict):
                    if _is_nonneg_int(toks.get("total")):
                        total += int(toks["total"])
                        found = True
                    elif _is_nonneg_int(toks.get("input")) and _is_nonneg_int(toks.get("output")):
                        total += int(toks["input"]) + int(toks["output"])
                        found = True
            return total if found else None
        return None

    if _is_nonneg_int(obj.get("total_tokens")):
        return int(obj["total_tokens"])
    return _sum_usage_dict(obj.get("usage"))


def parse_cmd_argv(raw_cmd: str) -> list[str]:
    """Parse `--cmd` as a non-empty JSON argv list of strings (`shell=False` always)."""
    data = checks.load_json_strict(raw_cmd, source="--cmd")
    if not isinstance(data, list) or not data or not all(isinstance(item, str) for item in data):
        raise checks.EvalError("--cmd must be a non-empty JSON array of strings.", exit_code=2)
    if not data[0]:
        raise checks.EvalError("--cmd executable (first element) must not be empty.", exit_code=2)
    return list(data)


def _read_stdout_for_tokens(stdout_path: Path) -> str:
    """Read captured stdout safely without following symlinks or blocking (ECLI-3.2 Note-1)."""
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
    )
    try:
        fd = open_nofollow(stdout_path, flags)
    except OSError:
        return ""
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            return ""
        chunks: list[bytes] = []
        total = 0
        while total < MAX_STDOUT_PARSE_BYTES:
            chunk = os.read(fd, min(65536, MAX_STDOUT_PARSE_BYTES - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        return b"".join(chunks).decode("utf-8", errors="replace")
    except OSError:
        return ""
    finally:
        os.close(fd)


def _diff_gemini_session_ids(before_text: str, after_text: str) -> str | None:
    """Return the sole new validated Gemini session ID from `--list-sessions` output."""
    def _extract(raw: str) -> set[str]:
        ids: set[str] = set()
        for line in raw.splitlines():
            for token in _GEMINI_SESSION_TOKEN_RE.findall(line):
                if token.lower() not in _DISALLOWED_SESSION_IDS and _SESSION_ID_RE.fullmatch(token):
                    ids.add(token)
        return ids

    added = _extract(after_text) - _extract(before_text)
    if len(added) == 1:
        return next(iter(added))
    return None


def _list_gemini_sessions(binary: str, workspace: Path, scratch_dir: Path) -> str:
    out_p = scratch_dir / ".gemini-sessions.out"
    err_p = scratch_dir / ".gemini-sessions.err"
    try:
        rc, to, _ = _run_captured(
            [binary, "--list-sessions"],
            cwd=workspace,
            env=None,
            stdin_bytes=None,
            timeout=LIST_SESSIONS_TIMEOUT_SECONDS,
            stdout_path=out_p,
            stderr_path=err_p,
        )
        if to or rc != 0:
            return ""
        return _read_stdout_for_tokens(out_p)
    except checks.EvalError:
        return ""
    finally:
        out_p.unlink(missing_ok=True)
        err_p.unlink(missing_ok=True)


def _safe_valid_session_id(candidate: Any) -> str | None:
    if not isinstance(candidate, str):
        return None
    try:
        return validate_session_id(candidate)
    except checks.EvalError:
        return None


def _extract_turn_payload(
    harness: str,
    raw_stdout: str,
    last_message_path: Path,
    requested_session_id: str | None,
) -> tuple[str | None, str, str | None, list[dict[str, Any]]]:
    """Parse `(session_id, assistant_text, stop_reason, permission_denials)` from turn output."""
    session_id = requested_session_id
    assistant_text = ""
    stop_reason: str | None = None
    denials: list[dict[str, Any]] = []

    if harness == "codex":
        parts: list[str] = []
        for line in raw_stdout.splitlines():
            stripped = line.strip()
            if not stripped.startswith("{"):
                continue
            try:
                obj = checks.load_json_strict(stripped, source="codex turn stdout")
            except checks.EvalError:
                continue
            if not isinstance(obj, dict):
                continue
            if obj.get("type") == "thread.started":
                sid = _safe_valid_session_id(obj.get("thread_id") or obj.get("session_id"))
                if sid:
                    session_id = sid
            elif obj.get("type") == "item.completed":
                item = obj.get("item")
                if isinstance(item, dict) and item.get("type") == "agent_message":
                    txt = item.get("text")
                    if isinstance(txt, str):
                        parts.append(txt)
            elif obj.get("type") == "turn.completed":
                if isinstance(obj.get("stop_reason"), str):
                    stop_reason = obj["stop_reason"]
        file_msg = _read_stdout_for_tokens(last_message_path)
        assistant_text = file_msg if file_msg else "\n".join(parts)
        return session_id, assistant_text, stop_reason, denials

    stripped = raw_stdout.strip()
    if stripped.startswith("{"):
        try:
            obj = checks.load_json_strict(stripped, source=f"{harness} turn stdout")
        except checks.EvalError:
            obj = None
        if isinstance(obj, dict):
            sid = _safe_valid_session_id(obj.get("session_id"))
            if sid:
                session_id = sid
            for key in ("assistant_text", "result", "response", "text"):
                val = obj.get(key)
                if isinstance(val, str):
                    assistant_text = val
                    break
            for key in ("stop_reason", "terminal_reason"):
                val = obj.get(key)
                if isinstance(val, str):
                    stop_reason = val
                    break
            raw_denials = obj.get("permission_denials")
            if isinstance(raw_denials, list):
                denials = [item for item in raw_denials if isinstance(item, dict)]
            return session_id, assistant_text, stop_reason, denials

    return session_id, raw_stdout, stop_reason, denials


class CLITransport:
    """Headless multi-turn transport for `claude`, `codex`, and `gemini` (`ADR-EE-1`)."""

    execution_kind = "live"

    def __init__(
        self,
        *,
        workspace: Path,
        harness: str,
        model: str | None = None,
        permission_mode: str | None = None,
        sandbox: str | None = None,
        approval_mode: str | None = None,
    ) -> None:
        if harness not in HARNESSES:
            raise checks.EvalError(
                f"Unknown harness {printable(harness)!r}. Valid: {', '.join(HARNESSES)}.",
                exit_code=2,
            )
        validate_model_name(model)
        self.workspace = workspace.resolve()
        self.harness = harness
        self.model = model
        self.permission_mode = permission_mode or DEFAULT_CLAUDE_PERMISSION_MODE
        self.sandbox = sandbox or DEFAULT_CODEX_SANDBOX_MODE
        self.approval_mode = approval_mode or DEFAULT_GEMINI_APPROVAL_MODE
        self.elevated_permissions = is_elevated_permission_mode(
            harness=harness,
            permission_mode=self.permission_mode,
            sandbox=self.sandbox,
            approval_mode=self.approval_mode,
        )
        # Switch Check #9: record unverified_override until live Codex resume smoke confirms -c.
        self.codex_resume_sandbox = "unverified_override" if harness == "codex" else None

    def dry_run_argv(self, *, turn_index: int, session_id: str | None = None) -> list[str]:
        turns_dir = self.workspace / EVAL_LOGS_DIR / TURNS_DIR
        last_msg = turns_dir / f"turn-{turn_index}.last_message.txt"
        return build_turn_argv(
            harness=self.harness,
            workspace=self.workspace,
            last_message_path=last_msg,
            session_id=session_id,
            model=self.model,
            permission_mode=self.permission_mode,
            sandbox=self.sandbox,
            approval_mode=self.approval_mode,
            require_tool=False,
        )

    def start_turn(
        self,
        prompt: str,
        *,
        turn_index: int,
        session_id: str | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> TurnResult:
        timeout = validate_run_timeout(timeout)
        turns_dir = self.workspace / EVAL_LOGS_DIR / TURNS_DIR
        _mkdir_private(turns_dir)
        stdout_path = turns_dir / f"turn-{turn_index}.stdout.log"
        stderr_path = turns_dir / f"turn-{turn_index}.stderr.log"
        last_msg_path = turns_dir / f"turn-{turn_index}.last_message.txt"

        fresh_claude_sid = str(uuid.uuid4()) if (self.harness == "claude" and session_id is None) else None
        argv = build_turn_argv(
            harness=self.harness,
            workspace=self.workspace,
            last_message_path=last_msg_path,
            session_id=session_id,
            new_claude_session_id=fresh_claude_sid,
            model=self.model,
            permission_mode=self.permission_mode,
            sandbox=self.sandbox,
            approval_mode=self.approval_mode,
            require_tool=True,
        )

        before_gemini = ""
        if self.harness == "gemini" and session_id is None:
            before_gemini = _list_gemini_sessions(argv[0], self.workspace, turns_dir)

        exit_code, timed_out, elapsed = _run_captured(
            argv,
            cwd=self.workspace,
            env=None,
            stdin_bytes=prompt.encode("utf-8"),
            timeout=timeout,
            stdout_path=stdout_path,
            stderr_path=stderr_path,
        )
        raw_stdout = _read_stdout_for_tokens(stdout_path)
        parsed_sid, assistant_text, stop_reason, denials = _extract_turn_payload(
            self.harness,
            raw_stdout,
            last_msg_path,
            fresh_claude_sid if fresh_claude_sid is not None else session_id,
        )

        if self.harness == "gemini" and session_id is None and parsed_sid is None and not timed_out:
            after_gemini = _list_gemini_sessions(argv[0], self.workspace, turns_dir)
            parsed_sid = _diff_gemini_session_ids(before_gemini, after_gemini)

        return TurnResult(
            turn_index=turn_index,
            session_id=parsed_sid,
            assistant_text=assistant_text,
            stop_reason=stop_reason,
            permission_denials=denials,
            exit_code=exit_code,
            timed_out=timed_out,
            elapsed_seconds=elapsed,
            stdout_path=f"{EVAL_LOGS_DIR}/{TURNS_DIR}/{stdout_path.name}",
            stderr_path=f"{EVAL_LOGS_DIR}/{TURNS_DIR}/{stderr_path.name}",
            raw_stdout=raw_stdout,
            tokens=parse_tokens_from_output(self.harness, raw_stdout),
            codex_resume_sandbox=self.codex_resume_sandbox,
            execution_kind=self.execution_kind,
        )


class CmdStubTransport:
    """Offline `--cmd JSON_ARGV` transport exchanging JSON turn envelopes on stdin."""

    harness = "custom"
    execution_kind = "synthetic"
    elevated_permissions = False
    codex_resume_sandbox: str | None = None

    def __init__(self, *, workspace: Path, cmd: Sequence[str]) -> None:
        if not cmd or not all(isinstance(x, str) for x in cmd) or not cmd[0]:
            raise checks.EvalError("--cmd must be a non-empty list of strings.", exit_code=2)
        self.workspace = workspace.resolve()
        self.cmd = list(cmd)

    def dry_run_argv(self, *, turn_index: int, session_id: str | None = None) -> list[str]:
        return list(self.cmd)

    def start_turn(
        self,
        prompt: str,
        *,
        turn_index: int,
        session_id: str | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> TurnResult:
        timeout = validate_run_timeout(timeout)
        if session_id is not None:
            validate_session_id(session_id)
        turns_dir = self.workspace / EVAL_LOGS_DIR / TURNS_DIR
        _mkdir_private(turns_dir)
        stdout_path = turns_dir / f"turn-{turn_index}.stdout.log"
        stderr_path = turns_dir / f"turn-{turn_index}.stderr.log"
        last_msg_path = turns_dir / f"turn-{turn_index}.last_message.txt"

        envelope = json.dumps(
            {"turn_index": turn_index, "session_id": session_id, "prompt": prompt},
            ensure_ascii=True,
        ).encode("utf-8")
        exit_code, timed_out, elapsed = _run_captured(
            self.cmd,
            cwd=self.workspace,
            env=None,
            stdin_bytes=envelope,
            timeout=timeout,
            stdout_path=stdout_path,
            stderr_path=stderr_path,
        )
        raw_stdout = _read_stdout_for_tokens(stdout_path)
        parsed_sid, assistant_text, stop_reason, denials = _extract_turn_payload(
            "custom", raw_stdout, last_msg_path, session_id
        )
        return TurnResult(
            turn_index=turn_index,
            session_id=parsed_sid,
            assistant_text=assistant_text,
            stop_reason=stop_reason,
            permission_denials=denials,
            exit_code=exit_code,
            timed_out=timed_out,
            elapsed_seconds=elapsed,
            stdout_path=f"{EVAL_LOGS_DIR}/{TURNS_DIR}/{stdout_path.name}",
            stderr_path=f"{EVAL_LOGS_DIR}/{TURNS_DIR}/{stderr_path.name}",
            raw_stdout=raw_stdout,
            tokens=parse_tokens_from_output("custom", raw_stdout),
            codex_resume_sandbox=None,
            execution_kind=self.execution_kind,
        )


def create_transport(
    *,
    workspace: Path,
    harness: str | None = None,
    cmd: Sequence[str] | None = None,
    model: str | None = None,
    permission_mode: str | None = None,
    sandbox: str | None = None,
    approval_mode: str | None = None,
) -> Transport:
    """Construct the concrete `Transport` (`CLITransport` or `CmdStubTransport`)."""
    if bool(harness) == bool(cmd):
        raise checks.EvalError("Specify exactly one of --harness or --cmd.", exit_code=2)
    if cmd is not None:
        return CmdStubTransport(workspace=workspace, cmd=cmd)
    assert harness is not None
    return CLITransport(
        workspace=workspace,
        harness=harness,
        model=model,
        permission_mode=permission_mode,
        sandbox=sandbox,
        approval_mode=approval_mode,
    )


def _resolve_prompt(workspace: Path, explicit_prompt: str | None) -> str:
    if explicit_prompt is not None:
        text = explicit_prompt
    else:
        try:
            saved = read_regular_strict(
                workspace,
                f"{EVAL_LOGS_DIR}/{PROMPT_FILE}",
                MAX_PROMPT_BYTES,
                error_cls=SafeIOError,
            )
        except SafeIOError as exc:
            raise checks.EvalError(str(exc), exit_code=1) from exc
        text = saved if saved is not None else default_prompt()
    if len(text.encode("utf-8")) > MAX_PROMPT_BYTES:
        raise checks.EvalError(f"Prompt exceeds {MAX_PROMPT_BYTES} byte limit.", exit_code=2)
    return text


def run_harness(
    *,
    workspace: Path,
    harness: str | None = None,
    cmd: Sequence[str] | None = None,
    prompt: str | None = None,
    model: str | None = None,
    permission_mode: str | None = None,
    sandbox: str | None = None,
    approval_mode: str | None = None,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Run a single-turn CLI harness or `--cmd` stub inside `workspace`, capturing logs + `run_meta.json`."""
    if bool(harness) == bool(cmd):
        raise checks.EvalError("Specify exactly one of --harness or --cmd.", exit_code=2)
    validate_model_name(model)
    timeout = validate_run_timeout(timeout)
    checks.validate_path_chain(workspace, must_exist=True, purpose="run eval harness")
    if not workspace.is_dir():
        raise checks.EvalError(f"Workspace is not a directory: {printable(str(workspace))}", exit_code=2)
    workspace = workspace.resolve()

    load_eval_meta(workspace, required=True)
    prompt_text = _resolve_prompt(workspace, prompt)
    prompt_bytes = prompt_text.encode("utf-8")

    logs_dir = workspace / EVAL_LOGS_DIR
    stdout_path = logs_dir / STDOUT_LOG_FILE
    stderr_path = logs_dir / STDERR_LOG_FILE
    last_message_path = logs_dir / LAST_MESSAGE_FILE
    private_mode = _private_file_mode()

    if cmd is not None:
        if not cmd or not all(isinstance(x, str) for x in cmd) or not cmd[0]:
            raise checks.EvalError("--cmd must be a non-empty list of strings.", exit_code=2)
        argv = list(cmd)
        effective_harness = "custom"
        elevated = False
    else:
        assert harness is not None
        effective_harness = harness
        elevated = is_elevated_permission_mode(
            harness=harness,
            permission_mode=permission_mode,
            sandbox=sandbox,
            approval_mode=approval_mode,
        )
        argv = build_harness_argv(
            harness=harness,
            workspace=workspace,
            last_message_path=last_message_path,
            model=model,
            permission_mode=permission_mode,
            sandbox=sandbox,
            approval_mode=approval_mode,
            require_tool=not dry_run,
        )

    if dry_run:
        return {
            "dry_run": True,
            "harness": effective_harness,
            "cwd": str(workspace),
            "argv": argv,
            "elevated_permissions": elevated,
            "prompt_source": "stdin",
            "prompt_bytes": len(prompt_bytes),
            "prompt_sha256": checks.sha256_text(prompt_text),
        }

    _mkdir_private(logs_dir)
    write_text_safely(logs_dir / RUN_PROMPT_FILE, prompt_text, mode=private_mode)
    started_at = _now_iso()
    exit_code, timed_out, elapsed = _run_captured(
        argv,
        cwd=workspace,
        env=None,  # Inherit user env untouched so existing CLI subscription login works naturally.
        stdin_bytes=prompt_bytes,
        timeout=timeout,
        stdout_path=stdout_path,
        stderr_path=stderr_path,
    )
    completed_at = _now_iso()

    tokens = parse_tokens_from_output(effective_harness, _read_stdout_for_tokens(stdout_path))
    argv_redacted = [Path(argv[0]).name, *[printable(a, limit=120) for a in argv[1:]]]

    run_meta: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "harness": effective_harness,
        "model": printable(model, limit=120) if model else None,
        "argv_redacted": argv_redacted,
        "elevated_permissions": elevated,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "elapsed_seconds": elapsed,
        "started_at": started_at,
        "completed_at": completed_at,
        "tokens": tokens,
        "stdout_log": f"{EVAL_LOGS_DIR}/{STDOUT_LOG_FILE}",
        "stderr_log": f"{EVAL_LOGS_DIR}/{STDERR_LOG_FILE}",
        "last_message": f"{EVAL_LOGS_DIR}/{LAST_MESSAGE_FILE}" if last_message_path.is_file() else None,
    }
    write_text_safely(
        logs_dir / RUN_META_FILE,
        checks.canonical_json(run_meta) + "\n",
        mode=private_mode,
    )
    return run_meta
