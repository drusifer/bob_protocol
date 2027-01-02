"""Scenario registry, brief/rule loading, hidden-suite resolution, and canary store.

Implements `OQ-6` Option B (repo-only `eval_suites/<scenario>/hidden/` outside
wheel/sdist) and Switch Check #2 (128-bit `secrets.token_hex(16)` canary stored
externally under `0o700`/`0o600` `.evaluator/<run_id>/canary.json`, addressed
deterministically from the trusted evaluator root and validated `run_id`).
"""
from __future__ import annotations

import hashlib
import importlib.resources
import os
import re
import secrets
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from bobp.eval import checks
from bobp.tools._common import (
    SafeIOError,
    is_junction,
    open_nofollow,
    printable,
    read_regular_strict,
    write_text_safely,
)

DEFAULT_SCENARIO = "ledger"
SCENARIOS: tuple[str, ...] = ("ledger", "interval-merge")
EVALUATOR_DIR_NAME = ".evaluator"
CANARY_FILE_NAME = "canary.json"
CANARY_PREFIX = "BOBP_CANARY_"

MAX_SCENARIO_FILE_BYTES = 512 * 1024
MAX_CANARY_BYTES = 64 * 1024
MAX_SUITE_FILE_BYTES = 2 * 1024 * 1024
MAX_SUITE_TOTAL_BYTES = 16 * 1024 * 1024
MAX_SUITE_FILES = 256

_RUN_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_HEX_SHA_RE = re.compile(r"^[0-9a-f]{64}$")
_IS_POSIX = os.name != "nt"


@dataclass(frozen=True)
class ScenarioSpec:
    """Loaded scenario assets and immutable SHA-256 digests."""

    id: str
    acts: int
    act1_prompt: str
    act2_prompt: str | None
    act1_prompt_control: str | None
    act2_prompt_control: str | None
    entrypoint: str | None
    project_md_bob: str | None
    project_md_control: str | None
    sdlc_md: str | None
    makefile_text: str | None
    rules_bob: dict[str, Any] | None
    rules_control: dict[str, Any] | None
    brief_sha256: str
    rules_bob_sha256: str | None
    rules_control_sha256: str | None
    makefile_sha256: str | None
    hidden_suite_dir: Path | None
    hidden_suite_sha256: str | None
    hidden_identifiers: tuple[str, ...]


def validate_scenario_id(scenario: str) -> str:
    if not isinstance(scenario, str) or scenario not in SCENARIOS:
        raise checks.EvalError(
            f"Unknown scenario {printable(str(scenario))!r}. Valid: {', '.join(SCENARIOS)}.",
            exit_code=2,
        )
    return scenario


def validate_run_id(run_id: str) -> str:
    if not isinstance(run_id, str) or not _RUN_ID_RE.fullmatch(run_id):
        raise checks.EvalError(
            f"Invalid run_id {printable(str(run_id))!r} "
            "(use 1-64 ASCII letters, digits, '.', '_', or '-', starting with letter/digit).",
            exit_code=2,
        )
    return run_id


def default_evaluator_root(eval_parent: Path) -> Path:
    return eval_parent / EVALUATOR_DIR_NAME


def canary_store_path(evaluator_root: Path, run_id: str) -> Path:
    """Derive `<evaluator_root>/<run_id>/canary.json` deterministically (never from eval_meta)."""
    validate_run_id(run_id)
    checks.validate_path_chain(evaluator_root, must_exist=False, purpose="access evaluator store")
    return evaluator_root / run_id / CANARY_FILE_NAME


def _mkdir_private(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    if _IS_POSIX:
        os.chmod(path, 0o700)


def create_canary_store(
    evaluator_root: Path,
    run_id: str,
    *,
    hidden_identifiers: Sequence[str] = (),
) -> dict[str, Any]:
    """Create external `0o700`/`0o600` canary file and return digest-only metadata."""
    path = canary_store_path(evaluator_root, run_id)
    checks.validate_path_chain(path.parent, must_exist=False, purpose="create evaluator canary dir")
    _mkdir_private(evaluator_root)
    _mkdir_private(path.parent)

    token = f"{CANARY_PREFIX}{secrets.token_hex(16)}"
    digest = checks.sha256_text(token)
    clean_ids = [s for s in hidden_identifiers if isinstance(s, str) and s]
    payload = {
        "run_id": run_id,
        "canary": token,
        "canary_sha256": digest,
        "hidden_identifiers": clean_ids,
    }
    write_text_safely(
        path,
        checks.canonical_json(payload) + "\n",
        mode=0o600 if _IS_POSIX else None,
    )
    return {
        "canary_sha256": digest,
        "store_dir_name": EVALUATOR_DIR_NAME,
    }


def load_canary_token(evaluator_root: Path, run_id: str) -> dict[str, Any]:
    """Load and verify the plaintext canary from the deterministic external store."""
    path = canary_store_path(evaluator_root, run_id)
    checks.validate_path_chain(path.parent, must_exist=True, purpose="read evaluator canary")
    try:
        raw = read_regular_strict(path.parent, path.name, MAX_CANARY_BYTES, error_cls=SafeIOError)
    except SafeIOError as exc:
        raise checks.EvalError(str(exc), exit_code=1) from exc
    if raw is None:
        raise checks.EvalError(
            f"Missing evaluator canary store for run {printable(run_id)!r}.",
            exit_code=1,
        )
    data = checks.load_json_strict(raw, source=CANARY_FILE_NAME)
    if not isinstance(data, dict):
        raise checks.EvalError("Invalid canary store JSON object.", exit_code=1)
    token = data.get("canary")
    digest = data.get("canary_sha256")
    if (
        not isinstance(token, str)
        or not token
        or not isinstance(digest, str)
        or not _HEX_SHA_RE.fullmatch(digest)
        or checks.sha256_text(token) != digest
    ):
        raise checks.EvalError("Corrupt canary store digest mismatch.", exit_code=1)
    return data


def _read_regular_bytes_nofollow(path: Path, max_bytes: int) -> bytes:
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
    )
    fd = open_nofollow(path, flags)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise checks.EvalError(f"Non-regular file in hidden suite: {printable(str(path))}", exit_code=1)
        chunks: list[bytes] = []
        total = 0
        limit = max_bytes + 1
        while total < limit:
            chunk = os.read(fd, min(65536, limit - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        if total > max_bytes:
            raise checks.EvalError(
                f"Hidden suite file exceeds {max_bytes} byte limit: {printable(str(path))}",
                exit_code=1,
            )
        return b"".join(chunks)
    finally:
        os.close(fd)


def hash_directory_safe(root: Path) -> str:
    """Compute a deterministic SHA-256 over regular files in `root` (skips symlinks/junctions)."""
    digest = hashlib.sha256()
    seen_files = 0
    seen_bytes = 0
    entries: list[tuple[str, Path]] = []

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dp = Path(dirpath)
        dirnames[:] = sorted(
            d for d in dirnames if not (dp / d).is_symlink() and not is_junction(dp / d)
        )
        for fname in sorted(filenames):
            fpath = dp / fname
            try:
                st = os.lstat(fpath)
            except OSError:
                continue
            if stat.S_ISLNK(st.st_mode) or is_junction(fpath) or not stat.S_ISREG(st.st_mode):
                continue
            rel = fpath.relative_to(root).as_posix()
            entries.append((rel, fpath))

    for rel, fpath in sorted(entries, key=lambda item: item[0]):
        seen_files += 1
        if seen_files > MAX_SUITE_FILES:
            raise checks.EvalError("Hidden suite exceeds file-count safety limit.", exit_code=1)
        data = _read_regular_bytes_nofollow(fpath, MAX_SUITE_FILE_BYTES)
        seen_bytes += len(data)
        if seen_bytes > MAX_SUITE_TOTAL_BYTES:
            raise checks.EvalError("Hidden suite exceeds total-byte safety limit.", exit_code=1)
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(hashlib.sha256(data).digest())
        digest.update(b"\n")
    return digest.hexdigest()


def _is_real_dir(path: Path) -> bool:
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return not stat.S_ISLNK(st.st_mode) and not is_junction(path) and stat.S_ISDIR(st.st_mode)


def resolve_hidden_suite_dir(
    scenario: str,
    *,
    repo_root: Path | None = None,
    suite_dir: Path | None = None,
    required: bool = False,
) -> Path | None:
    """Resolve repo-only `eval_suites/<scenario>/hidden/` or explicit `--suite-dir` (`OQ-6` Option B)."""
    validate_scenario_id(scenario)
    if suite_dir is not None:
        checks.validate_path_chain(suite_dir, must_exist=True, purpose="read hidden suite")
        if not _is_real_dir(suite_dir):
            raise checks.EvalError(
                f"--suite-dir must be a real directory (not a symlink/junction): {printable(str(suite_dir))}",
                exit_code=2,
            )
        return suite_dir.resolve()

    if repo_root is not None:
        candidate = repo_root / "eval_suites" / scenario / "hidden"
        if _is_real_dir(candidate):
            checks.validate_path_chain(candidate, must_exist=True, purpose="read hidden suite")
            return candidate.resolve()

    if required:
        raise checks.EvalError(
            f"Hidden suite unavailable for scenario {printable(scenario)!r} "
            "(expected repo-only eval_suites/"
            f"{printable(scenario)}/hidden/). Pass --suite-dir <path>.",
            exit_code=1,
        )
    return None


def _read_optional_task_file(base: Path | None, pkg_rel: tuple[str, ...], name: str) -> str | None:
    if base is not None:
        try:
            return read_regular_strict(base, name, MAX_SCENARIO_FILE_BYTES, error_cls=SafeIOError)
        except SafeIOError as exc:
            raise checks.EvalError(str(exc), exit_code=1) from exc
    node = importlib.resources.files("bobp.eval").joinpath(*pkg_rel, name)
    if not node.is_file():
        return None
    raw = node.read_text(encoding="utf-8")
    if len(raw.encode("utf-8")) > MAX_SCENARIO_FILE_BYTES:
        raise checks.EvalError(f"Scenario asset {printable(name)} exceeds byte limit.", exit_code=1)
    return raw


def _load_hidden_identifiers(hidden_dir: Path | None) -> tuple[str, ...]:
    if hidden_dir is None:
        return ()
    try:
        raw = read_regular_strict(hidden_dir, CANARY_FILE_NAME, MAX_CANARY_BYTES, error_cls=SafeIOError)
    except SafeIOError as exc:
        raise checks.EvalError(str(exc), exit_code=1) from exc
    if raw is None:
        return ()
    data = checks.load_json_strict(raw, source=CANARY_FILE_NAME)
    if not isinstance(data, dict):
        return ()
    items = data.get("identifiers")
    if not isinstance(items, list):
        return ()
    return tuple(s for s in items if isinstance(s, str) and s)


def load_scenario(
    scenario: str,
    *,
    tasks_root: Path | None = None,
    repo_root: Path | None = None,
    suite_dir: Path | None = None,
    require_hidden_suite: bool = False,
) -> ScenarioSpec:
    """Load `ScenarioSpec` for `ledger` or legacy `interval-merge`."""
    validate_scenario_id(scenario)

    if scenario == "interval-merge":
        if tasks_root is not None:
            checks.validate_path_chain(tasks_root, must_exist=True, purpose="read scenario tasks")
            raw = _read_optional_task_file(tasks_root, ("tasks",), "interval_merge.json")
            if raw is None:
                raise checks.EvalError("Missing interval_merge.json under tasks_root.", exit_code=1)
            task = checks.load_json_strict(raw, source="interval_merge.json")
        else:
            task = checks.load_task()
        prompt = task["prompt"]
        return ScenarioSpec(
            id="interval-merge",
            acts=1,
            act1_prompt=prompt,
            act2_prompt=None,
            act1_prompt_control=prompt,
            act2_prompt_control=None,
            entrypoint="solution.py",
            project_md_bob=None,
            project_md_control=None,
            sdlc_md=None,
            makefile_text=None,
            rules_bob=None,
            rules_control=None,
            brief_sha256=checks.sha256_text(checks.canonical_json(task)),
            rules_bob_sha256=None,
            rules_control_sha256=None,
            makefile_sha256=None,
            hidden_suite_dir=None,
            hidden_suite_sha256=None,
            hidden_identifiers=(),
        )

    ledger_dir: Path | None = None
    if tasks_root is not None:
        candidate = tasks_root / "ledger"
        checks.validate_path_chain(candidate, must_exist=True, purpose="read ledger scenario")
        if not _is_real_dir(candidate):
            raise checks.EvalError(f"Ledger task dir is not a real directory: {printable(str(candidate))}", exit_code=1)
        ledger_dir = candidate

    brief_raw = _read_optional_task_file(ledger_dir, ("tasks", "ledger"), "brief.json")
    if brief_raw is None:
        raise checks.EvalError(
            "Scenario 'ledger' assets are unavailable (missing tasks/ledger/brief.json).",
            exit_code=1,
        )
    brief = checks.load_json_strict(brief_raw, source="brief.json")
    if not isinstance(brief, dict):
        raise checks.EvalError("ledger/brief.json must be a JSON object.", exit_code=1)
    act1 = brief.get("act1_prompt")
    act2 = brief.get("act2_prompt")
    if not isinstance(act1, str) or not act1.strip() or not isinstance(act2, str) or not act2.strip():
        raise checks.EvalError("ledger/brief.json requires non-empty act1_prompt and act2_prompt.", exit_code=1)

    rules_bob_raw = _read_optional_task_file(ledger_dir, ("tasks", "ledger"), "rules_bob.json")
    rules_ctl_raw = _read_optional_task_file(ledger_dir, ("tasks", "ledger"), "rules_control.json")
    makefile_raw = _read_optional_task_file(ledger_dir, ("tasks", "ledger"), "workspace_Makefile.in")

    rules_bob = checks.load_json_strict(rules_bob_raw, source="rules_bob.json") if rules_bob_raw is not None else None
    rules_ctl = checks.load_json_strict(rules_ctl_raw, source="rules_control.json") if rules_ctl_raw is not None else None
    if rules_bob is not None and not isinstance(rules_bob, dict):
        raise checks.EvalError("rules_bob.json must be a JSON object.", exit_code=1)
    if rules_ctl is not None and not isinstance(rules_ctl, dict):
        raise checks.EvalError("rules_control.json must be a JSON object.", exit_code=1)

    hidden_dir = resolve_hidden_suite_dir(
        "ledger",
        repo_root=repo_root,
        suite_dir=suite_dir,
        required=require_hidden_suite,
    )
    hidden_sha = hash_directory_safe(hidden_dir) if hidden_dir is not None else None
    hidden_ids = _load_hidden_identifiers(hidden_dir)

    return ScenarioSpec(
        id="ledger",
        acts=2,
        act1_prompt=act1,
        act2_prompt=act2,
        act1_prompt_control=brief.get("act1_prompt_control") if isinstance(brief.get("act1_prompt_control"), str) else act1,
        act2_prompt_control=brief.get("act2_prompt_control") if isinstance(brief.get("act2_prompt_control"), str) else act2,
        entrypoint=brief.get("entrypoint") if isinstance(brief.get("entrypoint"), str) else None,
        project_md_bob=brief.get("project_md_bob") if isinstance(brief.get("project_md_bob"), str) else None,
        project_md_control=brief.get("project_md_control") if isinstance(brief.get("project_md_control"), str) else None,
        sdlc_md=brief.get("sdlc_md") if isinstance(brief.get("sdlc_md"), str) else None,
        makefile_text=makefile_raw,
        rules_bob=rules_bob,
        rules_control=rules_ctl,
        brief_sha256=checks.sha256_text(checks.canonical_json(brief)),
        rules_bob_sha256=checks.sha256_text(checks.canonical_json(rules_bob)) if rules_bob is not None else None,
        rules_control_sha256=checks.sha256_text(checks.canonical_json(rules_ctl)) if rules_ctl is not None else None,
        makefile_sha256=checks.sha256_text(makefile_raw) if makefile_raw is not None else None,
        hidden_suite_dir=hidden_dir,
        hidden_suite_sha256=hidden_sha,
        hidden_identifiers=hidden_ids,
    )
