"""Workspace scoring (`score.json`) and aggregate report rendering/JSON export.

Scores a completed workspace deterministically using `bobp.eval.checks` plus
real on-disk protocol artifacts (`agents/CHAT.md`, `task.md`/`agents/tasks/`,
and `eval_logs/run_meta.json`). Unknown metrics stay `None` / `N/A`.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
from pathlib import Path
from typing import Any

from bobp.eval import checks
from bobp.tools._common import SafeIOError, printable, read_regular_strict, write_text_safely

SCHEMA_VERSION = 1
EVAL_LOGS_DIR = "eval_logs"
EVAL_META_FILE = "eval_meta.json"
RUN_META_FILE = "run_meta.json"
SCORE_FILE = "score.json"
MAX_META_BYTES = 1024 * 1024
MAX_CHAT_BYTES = 4 * 1024 * 1024
MAX_TASK_BYTES = 1024 * 1024

_CHAT_HEADER_RE = re.compile(r"^\[(?:<small>)?\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}", re.MULTILINE)
_TASK_CHECKBOX_RE = re.compile(r"^\s*-\s*\[[ xX/\-!]\]", re.MULTILINE)
_NON_TASK_MD = frozenset({"sprint.md", "phase.md", "sprint_log.md", "readme.md"})


class ReportError(RuntimeError):
    """Raised when `score.json` files are missing, unsafe, invalid, or unreadable."""


def _read_optional_json(workspace: Path, rel_path: str) -> dict[str, Any] | None:
    try:
        raw = read_regular_strict(workspace, rel_path, MAX_META_BYTES, error_cls=SafeIOError)
    except SafeIOError as exc:
        raise ReportError(str(exc)) from exc
    if raw is None:
        return None
    try:
        data = checks.load_json_strict(raw, source=rel_path)
    except checks.EvalError as exc:
        raise ReportError(str(exc)) from exc
    if not isinstance(data, dict) or data.get("schema_version") != SCHEMA_VERSION:
        raise ReportError(f"Unsupported schema in {printable(rel_path)}.")
    return data


def count_chat_messages(workspace: Path) -> int | None:
    """Count timestamped messages in `agents/CHAT.md` (`None` if absent)."""
    try:
        text = read_regular_strict(workspace, "agents/CHAT.md", MAX_CHAT_BYTES, error_cls=SafeIOError)
    except SafeIOError:
        return None
    if text is None:
        return None
    return len(_CHAT_HEADER_RE.findall(text))


def count_tasks(workspace: Path) -> int | None:
    """Count task items across `agents/tasks/` folder layout or legacy `task.md` (`None` if absent)."""
    tasks_dir = workspace / "agents" / "tasks"
    try:
        st = os.lstat(tasks_dir)
    except FileNotFoundError:
        st = None
    except OSError:
        return None

    if st is not None:
        if stat.S_ISLNK(st.st_mode) or os.path.isjunction(tasks_dir) or not stat.S_ISDIR(st.st_mode):
            return None
        count = 0
        for root, dirnames, filenames in os.walk(tasks_dir, followlinks=False):
            root_path = Path(root)
            # Prune symlinked/junctioned subdirectories.
            dirnames[:] = [
                d for d in dirnames
                if not (os.path.islink(root_path / d) or os.path.isjunction(root_path / d))
            ]
            for name in filenames:
                low = name.lower()
                if not low.endswith(".md") or low in _NON_TASK_MD or low.startswith("_"):
                    continue
                if os.path.islink(root_path / name):
                    continue
                count += 1
        return count

    try:
        task_md = read_regular_strict(workspace, "task.md", MAX_TASK_BYTES, error_cls=SafeIOError)
    except SafeIOError:
        return None
    if task_md is None:
        return None
    return len(_TASK_CHECKBOX_RE.findall(task_md))


def _resolve_solution_source(workspace: Path, solution: str) -> tuple[str | None, str]:
    """Safely read candidate solution source. Returns `(source, status_if_missing_or_error)`."""
    sol_path = Path(solution)
    if any(part == ".." for part in sol_path.parts):
        raise checks.EvalError(f"Refusing solution path containing '..': {printable(solution)}", exit_code=2)
    if sol_path.is_absolute():
        checks.validate_path_chain(sol_path.parent, must_exist=True, purpose="read solution")
        try:
            source = read_regular_strict(
                sol_path.parent,
                sol_path.name,
                checks.MAX_SOURCE_BYTES,
                error_cls=SafeIOError,
            )
        except SafeIOError as exc:
            return None, f"solution_error: {printable(str(exc), limit=120)}"
        if source is None:
            return None, "missing"
        return source, "ok"

    rel_posix = sol_path.as_posix()
    try:
        source = read_regular_strict(
            workspace,
            rel_posix,
            checks.MAX_SOURCE_BYTES,
            error_cls=SafeIOError,
        )
    except SafeIOError as exc:
        return None, f"solution_error: {printable(str(exc), limit=120)}"
    if source is None:
        return None, "missing"
    return source, "ok"


def score_workspace(
    *,
    workspace: Path,
    solution: str = "solution.py",
    timeout: float = checks.DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Score `workspace` and write `<workspace>/eval_logs/score.json` (`schema_version: 1`)."""
    timeout = checks.validate_timeout(timeout)
    checks.validate_path_chain(workspace, must_exist=True, purpose="score eval workspace")
    if not workspace.is_dir():
        raise checks.EvalError(f"Workspace is not a directory: {printable(str(workspace))}", exit_code=2)

    eval_meta = _read_optional_json(workspace, f"{EVAL_LOGS_DIR}/{EVAL_META_FILE}")
    run_meta = _read_optional_json(workspace, f"{EVAL_LOGS_DIR}/{RUN_META_FILE}")

    notes: list[str] = []
    source, src_state = _resolve_solution_source(workspace, solution)
    if src_state == "missing":
        correctness = "MISSING"
        failing_cases: list[str] = []
        quality: int | None = None
        ast_findings: list[dict[str, Any]] = []
        notes.append(f"missing {printable(solution, limit=80)}")
    elif source is None:
        correctness = "ERROR"
        failing_cases = []
        quality = None
        ast_findings = []
        notes.append(src_state)
    else:
        logs_dir = workspace / EVAL_LOGS_DIR
        logs_dir.mkdir(parents=True, exist_ok=True)
        scratch_root = logs_dir / "check-scratch"
        try:
            chk = checks.check_candidate(source, scratch_root, timeout=timeout)
        finally:
            shutil.rmtree(scratch_root, ignore_errors=True)
        scan = checks.scan_source(source, path="solution.py")

        correctness = str(chk.get("status") or "ERROR")
        failing_cases = [printable(str(c)) for c in (chk.get("failing_cases") or [])]
        if chk.get("error"):
            notes.append(printable(str(chk["error"]), limit=120))
        if failing_cases:
            preview = ",".join(failing_cases[:4])
            if len(failing_cases) > 4:
                preview += f",+{len(failing_cases) - 4}"
            notes.append(f"failing={preview}")
        raw_quality = scan.get("quality")
        quality = raw_quality if isinstance(raw_quality, int) and not isinstance(raw_quality, bool) else None
        ast_findings = list(scan.get("findings") or [])
        if quality is None:
            notes.append(f"scan={printable(str(scan.get('reason') or 'unavailable'), limit=40)}")

    tokens = None
    elapsed_seconds = None
    exit_code = None
    timed_out = None
    harness = None
    model = None
    if run_meta is not None:
        harness = run_meta.get("harness")
        model = run_meta.get("model")
        raw_tokens = run_meta.get("tokens")
        tokens = raw_tokens if isinstance(raw_tokens, int) and not isinstance(raw_tokens, bool) else None
        raw_elapsed = run_meta.get("elapsed_seconds")
        elapsed_seconds = (
            float(raw_elapsed)
            if isinstance(raw_elapsed, (int, float)) and not isinstance(raw_elapsed, bool)
            else None
        )
        raw_exit = run_meta.get("exit_code")
        exit_code = raw_exit if isinstance(raw_exit, int) and not isinstance(raw_exit, bool) else None
        raw_to = run_meta.get("timed_out")
        timed_out = raw_to if isinstance(raw_to, bool) else None
        if timed_out:
            notes.append("timed_out")
        elif exit_code not in (None, 0):
            notes.append(f"exit={exit_code}")

    score: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "run_id": printable(str((eval_meta or {}).get("run_id") or workspace.name), limit=120),
        "label": printable(str(eval_meta["label"]), limit=64) if eval_meta and eval_meta.get("label") else None,
        "harness": printable(str(harness), limit=40) if harness else None,
        "model": printable(str(model), limit=120) if model else None,
        "correctness": correctness,
        "failing_cases": failing_cases,
        "quality": quality,
        "ast_findings": ast_findings,
        "chat_messages": count_chat_messages(workspace),
        "task_count": count_tasks(workspace),
        "elapsed_seconds": elapsed_seconds,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "tokens": tokens,
        "notes": notes,
    }

    logs_dir = workspace / EVAL_LOGS_DIR
    logs_dir.mkdir(parents=True, exist_ok=True)
    write_text_safely(logs_dir / SCORE_FILE, json.dumps(score, indent=2, sort_keys=True) + "\n")
    return score


def _discover_score_files(target_dir: Path) -> list[Path]:
    found: list[Path] = []
    direct = target_dir / EVAL_LOGS_DIR / SCORE_FILE
    if direct.exists() and not os.path.islink(direct) and not os.path.islink(direct.parent):
        found.append(direct)

    for entry in sorted(target_dir.iterdir(), key=lambda p: p.name):
        if os.path.islink(entry) or os.path.isjunction(entry) or not entry.is_dir():
            continue
        logs_dir = entry / EVAL_LOGS_DIR
        if os.path.islink(logs_dir) or os.path.isjunction(logs_dir) or not logs_dir.is_dir():
            continue
        candidate = logs_dir / SCORE_FILE
        if candidate.exists() and not os.path.islink(candidate):
            found.append(candidate)
    return found


def read_eval_report(target_dir: Path) -> dict[str, Any]:
    """Aggregate all `score.json` files under `target_dir` (single workspace or parent dir)."""
    try:
        checks.validate_path_chain(target_dir, must_exist=True, purpose="read eval scores")
    except checks.EvalError as exc:
        raise ReportError(str(exc)) from exc
    if not target_dir.is_dir():
        raise ReportError(f"Report directory is not a directory: {printable(str(target_dir))}")

    score_files = _discover_score_files(target_dir)
    if not score_files:
        raise ReportError(f"No score.json files found in {printable(str(target_dir))}")

    rows: list[dict[str, Any]] = []
    for path in score_files:
        rel = f"{path.parent.name}/{path.name}" if path.parent.parent == target_dir else f"{path.parent.parent.name}/{EVAL_LOGS_DIR}/{SCORE_FILE}"
        data = _read_optional_json(target_dir, rel)
        if data is None:
            raise ReportError(f"Missing or unreadable score file: {printable(str(path))}")
        rows.append({
            "run_id": printable(str(data.get("run_id") or path.parent.parent.name), limit=120),
            "label": printable(str(data["label"]), limit=64) if data.get("label") else None,
            "harness": printable(str(data["harness"]), limit=40) if data.get("harness") else None,
            "model": printable(str(data["model"]), limit=120) if data.get("model") else None,
            "correctness": printable(str(data.get("correctness") or "ERROR"), limit=20),
            "failing_cases": [printable(str(c)) for c in (data.get("failing_cases") or [])],
            "quality": data.get("quality") if isinstance(data.get("quality"), int) and not isinstance(data.get("quality"), bool) else None,
            "ast_findings": list(data.get("ast_findings") or []),
            "chat_messages": data.get("chat_messages") if isinstance(data.get("chat_messages"), int) and not isinstance(data.get("chat_messages"), bool) else None,
            "task_count": data.get("task_count") if isinstance(data.get("task_count"), int) and not isinstance(data.get("task_count"), bool) else None,
            "elapsed_seconds": float(data["elapsed_seconds"]) if isinstance(data.get("elapsed_seconds"), (int, float)) and not isinstance(data.get("elapsed_seconds"), bool) else None,
            "exit_code": data.get("exit_code") if isinstance(data.get("exit_code"), int) and not isinstance(data.get("exit_code"), bool) else None,
            "timed_out": data.get("timed_out") if isinstance(data.get("timed_out"), bool) else None,
            "tokens": data.get("tokens") if isinstance(data.get("tokens"), int) and not isinstance(data.get("tokens"), bool) else None,
            "notes": [printable(str(n), limit=120) for n in (data.get("notes") or [])],
        })

    rows.sort(key=lambda r: (r["run_id"], r["harness"] or "", r["model"] or ""))
    return {
        "schema_version": SCHEMA_VERSION,
        "dir": printable(str(target_dir), limit=512),
        "rows": rows,
    }


def _fmt_opt(value: Any) -> str:
    return "N/A" if value is None else str(value)


def format_table(report_data: dict[str, Any]) -> str:
    """Render an aligned terminal table preserving `N/A` for unknown values."""
    cols = ("Run", "Harness", "Model", "Correctness", "Quality", "Chat", "Tasks", "Tokens", "Time (s)", "Notes")
    table_rows: list[tuple[str, ...]] = []
    for row in report_data.get("rows", []):
        elapsed = row.get("elapsed_seconds")
        elapsed_str = "N/A" if elapsed is None else f"{elapsed:.2f}"
        notes_list = row.get("notes") or []
        notes_str = "; ".join(str(n) for n in notes_list) if notes_list else "-"
        table_rows.append((
            str(row.get("label") or row.get("run_id") or "unknown"),
            _fmt_opt(row.get("harness")),
            str(row.get("model") or "default"),
            str(row.get("correctness") or "N/A"),
            _fmt_opt(row.get("quality")),
            _fmt_opt(row.get("chat_messages")),
            _fmt_opt(row.get("task_count")),
            _fmt_opt(row.get("tokens")),
            elapsed_str,
            notes_str,
        ))

    widths = [len(c) for c in cols]
    for r in table_rows:
        for i, cell in enumerate(r):
            widths[i] = max(widths[i], len(cell))

    def _line(items: tuple[str, ...]) -> str:
        return "  ".join(item.ljust(widths[i]) for i, item in enumerate(items)).rstrip()

    lines = [_line(cols), _line(tuple("-" * w for w in widths))]
    lines.extend(_line(r) for r in table_rows)
    return "\n".join(lines)


def write_json_report(report_data: dict[str, Any], out_path: Path) -> None:
    """Atomically write the aggregated JSON report (`schema_version: 1`)."""
    parent = out_path.parent
    if str(parent) not in ("", "."):
        try:
            checks.validate_path_chain(parent, must_exist=False, purpose="write JSON report")
        except checks.EvalError as exc:
            raise ReportError(str(exc)) from exc
        parent.mkdir(parents=True, exist_ok=True)
    write_text_safely(out_path, json.dumps(report_data, indent=2, sort_keys=True) + "\n")
