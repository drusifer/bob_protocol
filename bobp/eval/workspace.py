"""Isolated `build/eval/` workspace provisioning and headless CLI harness runner.

Prepares a real workspace with its own `.venv`, installs `bobp` (from a local
path or `git archive` ref), runs `bobp install .`, and invokes subscription-
backed CLI harnesses (`claude`, `codex`, `gemini`) or an explicit argv `--cmd`
override with `shell=False`. Zero API keys are read, forwarded, or stored.
"""
from __future__ import annotations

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
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from bobp.eval import checks
from bobp.tools import _tools
from bobp.tools._common import (
    SafeIOError,
    open_nofollow,
    printable,
    read_regular_strict,
    write_text_safely,
)

SCHEMA_VERSION = 1
EVAL_LOGS_DIR = "eval_logs"
EVAL_META_FILE = "eval_meta.json"
RUN_META_FILE = "run_meta.json"
STDOUT_LOG_FILE = "stdout.log"
STDERR_LOG_FILE = "stderr.log"
LAST_MESSAGE_FILE = "last_message.txt"
PROMPT_FILE = "prompt.txt"
RUN_PROMPT_FILE = "run_prompt.txt"
PREPARE_LOG_FILE = "prepare.log"

DEFAULT_TIMEOUT_SECONDS = 600.0
MAX_RUN_TIMEOUT_SECONDS = 7200.0
GIT_TIMEOUT_SECONDS = 30.0
INSTALL_TIMEOUT_SECONDS = 180.0
MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
MAX_META_BYTES = 1024 * 1024
MAX_PROMPT_BYTES = 512 * 1024
MAX_STDOUT_PARSE_BYTES = 4 * 1024 * 1024

HARNESSES: tuple[str, ...] = ("claude", "codex", "gemini")
SETUP_TOOLS: tuple[str, ...] = ("claude", "codex", "gemini", "uv", "git")

# Verified against live local CLI --help output (2026-12-20).
CLAUDE_PERMISSION_MODES: tuple[str, ...] = (
    "acceptEdits",
    "auto",
    "bypassPermissions",
    "manual",
    "dontAsk",
    "plan",
)
DEFAULT_CLAUDE_PERMISSION_MODE = "acceptEdits"

CODEX_SANDBOX_MODES: tuple[str, ...] = (
    "read-only",
    "workspace-write",
    "danger-full-access",
)
DEFAULT_CODEX_SANDBOX_MODE = "workspace-write"

GEMINI_APPROVAL_MODES: tuple[str, ...] = (
    "default",
    "auto_edit",
    "yolo",
    "plan",
)
DEFAULT_GEMINI_APPROVAL_MODE = "auto_edit"

_LABEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_HEX_SHA_RE = re.compile(r"^[0-9a-f]{40}(?:[0-9a-f]{24})?$")
_REF_BAD_RE = re.compile(r"[\x00-\x1f\x7f\s]")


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


def default_prompt() -> str:
    """Return the default autonomous headless `merge_intervals` task prompt."""
    return f"{_DEFAULT_PROMPT_HEADER}\n\n{checks.load_task()['prompt']}"


def _seed_workspace_docs(target_dir: Path) -> None:
    """Seed minimal `docs/SDLC.md` (if absent) and workspace `agents/PROJECT.md`."""
    docs_dir = target_dir / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    sdlc_path = docs_dir / "SDLC.md"
    if not os.path.lexists(sdlc_path):
        write_text_safely(sdlc_path, _SEEDED_SDLC_MD)

    agents_dir = target_dir / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)
    write_text_safely(agents_dir / "PROJECT.md", _SEEDED_PROJECT_MD)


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
    if started_new_session and os.name != "nt":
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
    started_new_session = os.name != "nt"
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
            err_f.write(f"Failed to start {argv[0]}: {type(exc).__name__}: {exc}\n".encode("utf-8", errors="replace"))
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
            lines.append(f"  {name:<8} available  ({printable(path, limit=180)} via {printable(source, limit=40)})")
        else:
            lines.append(f"  {name:<8} missing    ({printable(source, limit=80)})")
    lines.extend([
        "",
        "CLI harnesses use your existing personal subscription logins.",
        "bobp eval never reads, forwards, logs, or stores API keys or auth files.",
        "Notes:",
        "  - Missing `uv` falls back to `python -m venv` and `python -m pip`.",
        "  - `git` is only needed when passing `--rev <ref>` to `bobp eval prepare`.",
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
    """Export `ref` from `repo_root` via `git archive` into a temp dir under `staging_parent`."""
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
            raise checks.EvalError(f"Resolved Git object is not a commit SHA: {printable(resolved)}", exit_code=2)

        archive_path = stage_dir / "source.tar"
        rc_arch, arch_to, _ = _run_captured(
            [git_bin, "archive", "--format=tar", resolved],
            cwd=repo_root,
            env=_git_env(),
            stdin_bytes=None,
            timeout=GIT_TIMEOUT_SECONDS,
            stdout_path=archive_path,
            stderr_path=err_log,
        )
        if arch_to or rc_arch != 0:
            err_text = err_log.read_text(encoding="utf-8", errors="replace").strip() if err_log.exists() else ""
            raise checks.EvalError(
                f"git archive failed for {printable(ref)!r}: {printable(err_text, limit=160)}",
                exit_code=1,
            )
        if archive_path.stat().st_size > MAX_ARCHIVE_BYTES:
            raise checks.EvalError(f"git archive exceeded {MAX_ARCHIVE_BYTES} byte limit.", exit_code=2)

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
        # Offline fallback: retry once with --no-build-isolation when build deps are unavailable.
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


def prepare_workspace(
    *,
    target_dir: Path,
    source: Path | None = None,
    rev: str | None = None,
    repo_root: Path,
    label: str | None = None,
    prompt: str | None = None,
) -> dict[str, Any]:
    """Create `target_dir`, install `bobp` into `.venv`, run `bobp install .`, write `eval_meta.json`."""
    if source is not None and rev is not None:
        raise checks.EvalError("Specify at most one of --source or --rev.", exit_code=2)
    if label is not None:
        validate_label(label)

    checks.validate_path_chain(target_dir, must_exist=False, purpose="prepare eval workspace")
    if target_dir.exists():
        if not target_dir.is_dir():
            raise checks.EvalError(f"Target path exists and is not a directory: {printable(str(target_dir))}", exit_code=2)
        if any(target_dir.iterdir()):
            raise checks.EvalError(
                f"Target workspace directory is not empty: {printable(str(target_dir))}",
                exit_code=2,
            )

    if source is not None:
        checks.validate_path_chain(source, must_exist=True, purpose="install bobp source")
        if not source.is_dir():
            raise checks.EvalError(f"--source must be a directory: {printable(str(source))}", exit_code=2)
    elif rev is None:
        checks.validate_path_chain(repo_root, must_exist=True, purpose="install bobp source")

    target_dir = target_dir.resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    logs_dir = target_dir / EVAL_LOGS_DIR
    logs_dir.mkdir(parents=True, exist_ok=True)
    prep_log = logs_dir / PREPARE_LOG_FILE
    prep_err = logs_dir / "prepare.err"

    stage_dir: Path | None = None
    resolved_sha: str | None = None
    try:
        if rev is not None:
            git_bin = _tools.find_tool("git")
            if not git_bin:
                raise checks.EvalError(_tools.missing_message("git"), exit_code=1)
            resolved_sha, stage_dir = _export_git_rev(git_bin, rev, repo_root, target_dir.parent)
            source_dir = (stage_dir / "src").resolve()
            source_kind = "git"
            source_value = printable(rev, limit=200)
        else:
            source_dir = (source if source is not None else repo_root).resolve()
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

        _seed_workspace_docs(target_dir)
        bobp_version = _read_installed_version(bobp_bin, target_dir, logs_dir)
    finally:
        if stage_dir is not None:
            shutil.rmtree(stage_dir, ignore_errors=True)

    task_prompt = default_prompt() if prompt is None else prompt
    if len(task_prompt.encode("utf-8")) > MAX_PROMPT_BYTES:
        raise checks.EvalError(f"Prompt exceeds {MAX_PROMPT_BYTES} byte limit.", exit_code=2)
    write_text_safely(logs_dir / PROMPT_FILE, task_prompt)

    meta: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "run_id": target_dir.name,
        "label": label,
        "workspace": str(target_dir.resolve()),
        "source_kind": source_kind,
        "source": source_value,
        "resolved_sha": resolved_sha,
        "bobp_version": bobp_version,
        "installer": installer,
        "created_at": _now_iso(),
    }
    write_text_safely(logs_dir / EVAL_META_FILE, checks.canonical_json(meta) + "\n")
    return meta


def load_eval_meta(workspace: Path, *, required: bool = True) -> dict[str, Any] | None:
    """Read and validate `<workspace>/eval_logs/eval_meta.json`."""
    try:
        raw = read_regular_strict(workspace, f"{EVAL_LOGS_DIR}/{EVAL_META_FILE}", MAX_META_BYTES, error_cls=SafeIOError)
    except SafeIOError as exc:
        raise checks.EvalError(str(exc), exit_code=1) from exc
    if raw is None:
        if required:
            raise checks.EvalError(
                f"Missing {EVAL_LOGS_DIR}/{EVAL_META_FILE} in {printable(str(workspace))}. "
                "Run `bobp eval prepare` first.",
                exit_code=1,
            )
        return None
    try:
        data = checks.load_json_strict(raw, source=EVAL_META_FILE)
    except checks.EvalError as exc:
        raise checks.EvalError(str(exc), exit_code=1) from exc
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
        raise checks.EvalError(f"Unsupported {EVAL_META_FILE} schema in {printable(str(workspace))}.", exit_code=1)
    return data


def load_run_meta(workspace: Path) -> dict[str, Any] | None:
    """Read and validate `<workspace>/eval_logs/run_meta.json` if present."""
    try:
        raw = read_regular_strict(workspace, f"{EVAL_LOGS_DIR}/{RUN_META_FILE}", MAX_META_BYTES, error_cls=SafeIOError)
    except SafeIOError as exc:
        raise checks.EvalError(str(exc), exit_code=1) from exc
    if raw is None:
        return None
    try:
        data = checks.load_json_strict(raw, source=RUN_META_FILE)
    except checks.EvalError as exc:
        raise checks.EvalError(str(exc), exit_code=1) from exc
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
        raise checks.EvalError(f"Unsupported {RUN_META_FILE} schema in {printable(str(workspace))}.", exit_code=1)
    return data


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
    """Build exact headless argv for `claude`, `codex`, or `gemini` (prompt passed via stdin)."""
    if harness not in HARNESSES:
        raise checks.EvalError(
            f"Unknown harness {printable(harness)!r}. Valid: {', '.join(HARNESSES)}.",
            exit_code=2,
        )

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
    try:
        st = os.lstat(stdout_path)
        if not stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode):
            return ""
        with open(stdout_path, "rb") as fh:
            return fh.read(MAX_STDOUT_PARSE_BYTES).decode("utf-8", errors="replace")
    except OSError:
        return ""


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
    """Run a real CLI harness or `--cmd` stub inside `workspace`, capturing logs + `run_meta.json`."""
    if bool(harness) == bool(cmd):
        raise checks.EvalError("Specify exactly one of --harness or --cmd.", exit_code=2)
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

    if cmd is not None:
        if not cmd or not all(isinstance(x, str) for x in cmd) or not cmd[0]:
            raise checks.EvalError("--cmd must be a non-empty list of strings.", exit_code=2)
        argv = list(cmd)
        effective_harness = "custom"
    else:
        assert harness is not None
        effective_harness = harness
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
            "prompt_source": "stdin",
            "prompt_bytes": len(prompt_bytes),
            "prompt_sha256": checks.sha256_text(prompt_text),
        }

    write_text_safely(logs_dir / RUN_PROMPT_FILE, prompt_text)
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
    write_text_safely(logs_dir / RUN_META_FILE, checks.canonical_json(run_meta) + "\n")
    return run_meta
