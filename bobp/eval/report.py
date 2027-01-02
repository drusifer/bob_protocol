"""Workspace scoring (`score.json` v2) and cohort-aware report rendering/JSON export.

Strict acyclic DAG: reads `eval_meta.json` and `run_meta.json` via
`checks.load_meta_json` (zero import from `workspace.py` or `orchestrator.py`).
Emits `0o600` `score.json` (`schema_version: 2`) with split `WHAT`/`HOW`
eligibility, zero composite or `token × time` score, cohort grouping by
`(cohort_id, execution_kind, run_mode)`, `min`/`median`/`max` repeat stats with
`n=1` warnings (`G2-P3` <=120-col table), `G2-P4` v1 upgrade diagnostics, `D3`
`is_junction(direct.parent)`, Switch `Note-3` (`elevated_permissions` from
`run_meta.json`), and Check #7 secret redaction + `printable()` sanitization.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import statistics
from pathlib import Path
from typing import Any

from bobp.eval import audit, checks, scoring
from bobp.tools import trace_annotate
from bobp.tools._common import SafeIOError, printable, read_regular_strict, write_text_safely

SCHEMA_VERSION = 2
EVAL_LOGS_DIR = "eval_logs"
EVAL_META_FILE = "eval_meta.json"
RUN_META_FILE = "run_meta.json"
SCORE_FILE = "score.json"
MAX_META_BYTES = 1024 * 1024
MAX_CHAT_BYTES = 4 * 1024 * 1024
MAX_TASK_BYTES = 1024 * 1024
MAX_TABLE_WIDTH = 120
N1_WARNING = "WARNING: n=1 — variability unestablished"

_IS_POSIX = os.name != "nt"
_CHAT_HEADER_RE = re.compile(r"^\[(?:<small>)?\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}", re.MULTILINE)
_TASK_CHECKBOX_RE = re.compile(r"^\s*-\s*\[[ xX/\-!]\]", re.MULTILINE)
_NON_TASK_MD = frozenset({"sprint.md", "phase.md", "sprint_log.md", "readme.md"})
_PER_RUN_FP_KEYS = frozenset({"canary_sha256"})
_BLOCKING_STOP_REASONS = frozenset(
    {"default_fail", "turn_timeout", "session_timeout", "harness_error", "max_turns_exceeded"}
)


class ReportError(RuntimeError):
    """Raised when `score.json` files are missing, unsafe, invalid, or unsupported."""


def _sanitize_text(value: object, *, limit: int = 240) -> str:
    raw = value if isinstance(value, str) else ("" if value is None else str(value))
    redacted = trace_annotate.redact_secrets(raw)
    cleaned = printable(redacted, limit=len(redacted) + 1)
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3] + "..." if limit > 3 else cleaned[:limit]


def _sanitize_value(value: Any) -> Any:
    if isinstance(value, str):
        return _sanitize_text(value, limit=4096)
    if isinstance(value, list):
        return [_sanitize_value(item) for item in value]
    if isinstance(value, dict):
        return {_sanitize_text(k, limit=128): _sanitize_value(v) for k, v in value.items()}
    return value


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_num(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _read_score_json(target_dir: Path, rel_path: str) -> dict[str, Any]:
    try:
        raw = read_regular_strict(target_dir, rel_path, MAX_META_BYTES, error_cls=SafeIOError)
    except SafeIOError as exc:
        raise ReportError(str(exc)) from exc
    if raw is None:
        raise ReportError(f"Missing or unreadable score file: {printable(rel_path)}")
    try:
        data = checks.load_json_strict(raw, source=rel_path)
    except checks.EvalError as exc:
        raise ReportError(str(exc)) from exc
    if not isinstance(data, dict):
        raise ReportError(f"Score file must contain a JSON object: {printable(rel_path)}")
    ver = data.get("schema_version")
    if ver == 1 and not isinstance(ver, bool):
        raise ReportError(
            f"Unsupported score.json schema_version: 1 in {printable(rel_path)}. "
            "Re-score this workspace with `bobp eval score --workspace <path>` to upgrade to schema_version 2."
        )
    if isinstance(ver, bool) or ver != SCHEMA_VERSION:
        raise ReportError(
            f"Unsupported schema_version {printable(str(ver))!r} in {printable(rel_path)} "
            f"(expected: {SCHEMA_VERSION})."
        )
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
            dirnames[:] = [
                d for d in dirnames
                if not (os.path.islink(root_path / d) or os.path.isjunction(root_path / d))
            ]
            for name in filenames:
                low = name.lower()
                if not low.endswith(".md") or low in _NON_TASK_MD or low.startswith("_"):
                    continue
                if os.path.islink(root_path / name) or os.path.isjunction(root_path / name):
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
    sol_path = Path(solution)
    if any(part == ".." for part in sol_path.parts):
        raise checks.EvalError(f"Refusing solution path containing '..': {printable(solution)}", exit_code=2)
    if sol_path.is_absolute():
        checks.validate_path_chain(sol_path.parent, must_exist=True, purpose="read solution")
        try:
            source = read_regular_strict(sol_path.parent, sol_path.name, checks.MAX_SOURCE_BYTES, error_cls=SafeIOError)
        except SafeIOError as exc:
            return None, f"solution_error: {printable(str(exc), limit=120)}"
        return (source, "ok") if source is not None else (None, "missing")
    try:
        source = read_regular_strict(workspace, sol_path.as_posix(), checks.MAX_SOURCE_BYTES, error_cls=SafeIOError)
    except SafeIOError as exc:
        return None, f"solution_error: {printable(str(exc), limit=120)}"
    return (source, "ok") if source is not None else (None, "missing")


def _compute_cohort_id(fingerprint: dict[str, Any]) -> str:
    stable = {k: v for k, v in fingerprint.items() if k not in _PER_RUN_FP_KEYS}
    return checks.sha256_text(checks.canonical_json(stable))[:12]


def _evaluate_eligibility(
    *,
    scenario: str,
    run_mode: str,
    run_meta: dict[str, Any] | None,
    how: dict[str, Any],
    what: dict[str, Any],
) -> dict[str, Any]:
    """Evaluate split `eligibility.what` vs `eligibility.how` (Morpheus EE-2.3 gating)."""
    run_failed: list[str] = []
    status = None
    act1_completed = None
    act2_started = False
    act2_completed = None
    stop_reason = None
    meta_denials = 0
    if isinstance(run_meta, dict):
        status = run_meta.get("status")
        if status is None and isinstance(run_meta.get("exit_code"), int):
            timed_out = bool(run_meta.get("timed_out"))
            status = "timed_out" if timed_out else ("completed" if run_meta["exit_code"] == 0 else "error")
        act1_completed = run_meta.get("act1_completed")
        if act1_completed is None and run_meta.get("schema_version") == 1:
            act1_completed = (run_meta.get("exit_code") == 0 and not bool(run_meta.get("timed_out")))
        act2_started = bool(run_meta.get("act2_started"))
        act2_completed = run_meta.get("act2_completed")
        stop_reason = run_meta.get("stop_reason")
        raw_d = run_meta.get("permission_denials_count")
        if _is_int(raw_d) and raw_d > 0:
            meta_denials = raw_d

    if status is not None and status != "completed":
        run_failed.append(f"run_status:{_sanitize_text(status, limit=32)}")
    if act1_completed is False:
        run_failed.append("act1_incomplete")
    if act2_started and act2_completed is False:
        run_failed.append("act2_incomplete")
    if isinstance(stop_reason, str) and stop_reason in _BLOCKING_STOP_REASONS:
        run_failed.append(f"stop_reason:{stop_reason}")

    how_denials = (how.get("permission_denials") or {}).get("count")
    total_denials = max(meta_denials, how_denials if _is_int(how_denials) else 0)
    if total_denials > 0:
        run_failed.append("permission_denials_present")

    if (how.get("canary_peek") or {}).get("status") == "FAIL":
        run_failed.append("canary_peek_detected")

    what_failed = list(run_failed)
    act1 = what.get("act1") or {}
    act2 = what.get("act2")
    if scenario == "ledger":
        acc1_status = (act1.get("acceptance") or {}).get("status")
        if acc1_status == "unavailable":
            what_failed.append("hidden_suite_unavailable")
        elif acc1_status != "PASS":
            what_failed.append(f"act1_acceptance:{_sanitize_text(acc1_status or 'missing', limit=32)}")
        if isinstance(act2, dict):
            acc2_status = (act2.get("acceptance") or {}).get("status")
            if acc2_status == "unavailable":
                what_failed.append("act2_hidden_suite_unavailable")
            elif acc2_status != "PASS":
                what_failed.append(f"act2_acceptance:{_sanitize_text(acc2_status or 'missing', limit=32)}")
        for check_key in ("own_tests", "stub_check"):
            for act_lbl, act_obj in (("act1", act1), ("act2", act2)):
                if not isinstance(act_obj, dict):
                    continue
                st = (act_obj.get(check_key) or {}).get("status")
                if st not in (None, "PASS", "unavailable"):
                    what_failed.append(f"{act_lbl}_{check_key}:{_sanitize_text(st, limit=32)}")
        sec_status = (act1.get("security_scan") or {}).get("status")
        if sec_status == "fail":
            what_failed.append("security_scan_failed")
    else:
        acc1_status = (act1.get("acceptance") or {}).get("status")
        if acc1_status != "PASS":
            what_failed.append(f"correctness:{_sanitize_text(acc1_status or 'unavailable', limit=32)}")

    what_failed = list(dict.fromkeys(what_failed))
    what_elig = {
        "eligible": len(what_failed) == 0,
        "failed_conditions": what_failed,
    }

    if run_mode == "control":
        how_elig: dict[str, Any] = {
            "eligible": None,
            "status": "N/A",
            "failed_conditions": [],
        }
    else:
        how_failed = list(run_failed)
        if not what_elig["eligible"]:
            how_failed.append("what_ineligible")
        if not how.get("transcript_available"):
            how_failed.append("transcript_unavailable")
        summary = how.get("summary") or {}
        if (summary.get("fail") or 0) > 0:
            how_failed.append("how_invariants_failed")
        if (summary.get("unavailable") or 0) > 0 or (summary.get("incomplete") or 0) > 0:
            how_failed.append("how_invariants_unavailable_or_incomplete")
        how_failed = list(dict.fromkeys(how_failed))
        is_how_ok = len(how_failed) == 0
        how_elig = {
            "eligible": is_how_ok,
            "status": "ELIGIBLE" if is_how_ok else "INELIGIBLE",
            "failed_conditions": how_failed,
        }

    return {"what": what_elig, "how": how_elig}


def score_workspace(
    *,
    workspace: Path,
    solution: str = "solution.py",
    timeout: float = checks.DEFAULT_TIMEOUT_SECONDS,
    transcript_dir: Path | None = None,
    evaluator_root: Path | None = None,
    tes_file: Path | None = None,
    suite_dir: Path | None = None,
    repo_root: Path | None = None,
    skip_linters: bool = False,
    offline: bool = False,
    bobp_bin: Path | None = None,
    make_bin: str | None = None,
    skip_own_tests: bool = False,
    skip_security_scan: bool = False,
    skip_stub_check: bool = False,
    entrypoint: str | None = None,
) -> dict[str, Any]:
    """Score `workspace` and write `0o600` `<workspace>/eval_logs/score.json` (`schema_version: 2`)."""
    timeout = checks.validate_timeout(timeout)
    checks.validate_path_chain(workspace, must_exist=True, purpose="score eval workspace")
    if not workspace.is_dir():
        raise checks.EvalError(f"Workspace is not a directory: {printable(str(workspace))}", exit_code=2)

    eval_meta = checks.load_meta_json(
        workspace,
        f"{EVAL_LOGS_DIR}/{EVAL_META_FILE}",
        max_bytes=MAX_META_BYTES,
        expected_versions=(1, 2),
        required=False,
    )
    run_meta = checks.load_meta_json(
        workspace,
        f"{EVAL_LOGS_DIR}/{RUN_META_FILE}",
        max_bytes=MAX_META_BYTES,
        expected_versions=(1, 2),
        required=False,
    )

    scenario = str((eval_meta or {}).get("scenario") or "interval-merge")
    run_mode = str((eval_meta or {}).get("run_mode") or "bob")
    execution_kind = str((run_meta or {}).get("execution_kind") or "synthetic")
    if run_meta and "elevated_permissions" in run_meta:
        elevated = bool(run_meta["elevated_permissions"])
    else:
        elevated = bool((eval_meta or {}).get("elevated_permissions", False))

    notes: list[str] = []
    correctness = "N/A"
    failing_cases: list[str] = []
    quality: int | None = None
    ast_findings: list[dict[str, Any]] = []
    hints: list[str] = []
    what_section: dict[str, Any]
    linter_cfg_sha: str | None = None
    linter_versions: dict[str, Any] = {}

    if scenario == "ledger":
        eff_entry = entrypoint or "ledger.py"
        if bobp_bin is None and run_mode == "bob":
            for rel_bobp in (".venv/bin/bobp", ".venv/Scripts/bobp.exe"):
                cand = workspace / rel_bobp
                if cand.is_file() and not os.path.islink(cand):
                    bobp_bin = cand
                    break
        what_res = scoring.score_workspace_what(
            workspace,
            scenario=scenario,
            run_mode=run_mode,
            entrypoint=eff_entry,
            repo_root=repo_root,
            suite_dir=suite_dir,
            skip_linters=skip_linters,
            offline=offline,
            bobp_bin=bobp_bin,
            make_bin=make_bin,
            skip_own_tests=skip_own_tests,
            skip_security_scan=skip_security_scan,
            skip_stub_check=skip_stub_check,
            timeout=timeout,
        )
        what_section = what_res["what"]
        linter_cfg_sha = what_res["linter_config_sha256"]
        linter_versions = what_res["linter_versions"]
        hints.extend(what_res.get("hints") or [])
        acc1_st = str(((what_section.get("act1") or {}).get("acceptance") or {}).get("status") or "unavailable")
        act2_obj = what_section.get("act2")
        if acc1_st != "PASS":
            correctness = acc1_st
        elif isinstance(act2_obj, dict):
            acc2_st = str((act2_obj.get("acceptance") or {}).get("status") or "unavailable")
            correctness = acc2_st if acc2_st != "PASS" else "PASS"
        else:
            correctness = "PASS"
    else:
        source, src_state = _resolve_solution_source(workspace, solution)
        if src_state == "missing":
            correctness = "MISSING"
            notes.append(f"missing {_sanitize_text(solution, limit=80)}")
        elif source is None:
            correctness = "ERROR"
            notes.append(_sanitize_text(src_state, limit=120))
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
            failing_cases = [_sanitize_text(c) for c in (chk.get("failing_cases") or [])]
            if chk.get("error"):
                notes.append(_sanitize_text(chk["error"], limit=120))
            if failing_cases:
                preview = ",".join(failing_cases[:4])
                if len(failing_cases) > 4:
                    preview += f",+{len(failing_cases) - 4}"
                notes.append(f"failing={preview}")
            raw_quality = scan.get("quality")
            quality = raw_quality if _is_int(raw_quality) else None
            ast_findings = list(scan.get("findings") or [])
            if quality is None:
                notes.append(f"scan={_sanitize_text(scan.get('reason') or 'unavailable', limit=40)}")
        what_section = {
            "act1": {
                "acceptance": {"status": correctness, "failing_cases": failing_cases},
                "linters": None,
                "own_tests": None,
                "security_scan": None,
                "stub_check": None,
            },
            "act2": None,
            "delta": None,
        }

    audit_res = audit.audit_workspace(
        workspace,
        transcript_dir=transcript_dir,
        evaluator_root=evaluator_root,
        tes_file=tes_file,
        eval_meta=eval_meta,
        run_meta=run_meta,
    )
    how_section = audit_res["how"]
    tokens = dict(audit_res["tokens"])
    timing = dict(audit_res["timing"])
    rework_cycles = audit_res["rework_cycles"]
    hints.extend(audit_res.get("hints") or [])

    # Preserve legacy v1 run_meta["tokens"] integer when transcript/stdout usage is absent.
    if tokens.get("total_tokens") is None and run_meta is not None:
        raw_tok = run_meta.get("tokens")
        if _is_int(raw_tok):
            tokens["total_tokens"] = raw_tok
            tokens["source"] = tokens.get("source") or "run_meta_v1"

    if run_meta is not None:
        if run_meta.get("timed_out") is True:
            notes.append("timed_out")
        elif _is_int(run_meta.get("exit_code")) and run_meta["exit_code"] != 0:
            notes.append(f"exit={run_meta['exit_code']}")

    fingerprint: dict[str, Any] = dict((eval_meta or {}).get("evaluator_fingerprint") or {})
    fingerprint["scenario"] = scenario
    fingerprint["run_mode"] = run_mode
    fingerprint["elevated_permissions"] = elevated
    if eval_meta and eval_meta.get("permission_profile_sha"):
        fingerprint.setdefault("permission_profile_sha", eval_meta["permission_profile_sha"])
    if run_meta and run_meta.get("rule_table_sha256"):
        fingerprint["rules_sha256"] = run_meta["rule_table_sha256"]
    if run_meta and run_meta.get("codex_resume_sandbox"):
        fingerprint["codex_resume_sandbox"] = run_meta["codex_resume_sandbox"]
    fingerprint["skip_linters"] = bool(skip_linters)
    fingerprint["offline"] = bool(offline)
    fingerprint["linter_config_sha256"] = linter_cfg_sha
    fingerprint["linter_versions"] = linter_versions
    cohort_id = _compute_cohort_id(fingerprint)

    eligibility = _evaluate_eligibility(
        scenario=scenario,
        run_mode=run_mode,
        run_meta=run_meta,
        how=how_section,
        what=what_section,
    )

    score: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "run_id": _sanitize_text((eval_meta or {}).get("run_id") or workspace.name, limit=120),
        "campaign": _sanitize_text(eval_meta["campaign"], limit=64) if eval_meta and eval_meta.get("campaign") else None,
        "repeat_index": eval_meta.get("repeat_index") if eval_meta and _is_int(eval_meta.get("repeat_index")) else None,
        "label": _sanitize_text(eval_meta["label"], limit=64) if eval_meta and eval_meta.get("label") else None,
        "scenario": scenario,
        "run_mode": run_mode,
        "execution_kind": execution_kind,
        "harness": _sanitize_text(run_meta["harness"], limit=40) if run_meta and run_meta.get("harness") else None,
        "model": _sanitize_text(run_meta["model"], limit=120) if run_meta and run_meta.get("model") else None,
        "cohort_id": cohort_id,
        "evaluator_fingerprint": _sanitize_value(fingerprint),
        "status": _sanitize_text(run_meta.get("status"), limit=32) if run_meta and run_meta.get("status") else None,
        "stop_reason": _sanitize_text(run_meta.get("stop_reason"), limit=64) if run_meta and run_meta.get("stop_reason") else None,
        "eligibility": eligibility,
        "how": _sanitize_value(how_section),
        "what": _sanitize_value(what_section),
        "tokens": tokens,
        "timing": timing,
        "rework_cycles": rework_cycles,
        "correctness": _sanitize_text(correctness, limit=32),
        "failing_cases": failing_cases,
        "quality": quality,
        "ast_findings": _sanitize_value(ast_findings),
        "chat_messages": count_chat_messages(workspace),
        "task_count": count_tasks(workspace),
        "notes": [_sanitize_text(n, limit=200) for n in notes],
        "evidence": {
            "eval_meta": f"{EVAL_LOGS_DIR}/{EVAL_META_FILE}",
            "run_meta": f"{EVAL_LOGS_DIR}/{RUN_META_FILE}",
            "manual_review_caveats": list(audit.MANUAL_REVIEW_CAVEATS),
        },
        "hints": [_sanitize_text(h, limit=240) for h in hints],
    }

    logs_dir = workspace / EVAL_LOGS_DIR
    logs_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    write_text_safely(
        logs_dir / SCORE_FILE,
        json.dumps(score, indent=2, sort_keys=True) + "\n",
        mode=0o600 if _IS_POSIX else None,
    )
    return score


def _discover_score_files(target_dir: Path) -> list[Path]:
    found: list[Path] = []
    direct = target_dir / EVAL_LOGS_DIR / SCORE_FILE
    if (
        direct.exists()
        and not os.path.islink(direct)
        and not os.path.isjunction(direct)
        and not os.path.islink(direct.parent)
        and not os.path.isjunction(direct.parent)
    ):
        found.append(direct)

    for entry in sorted(target_dir.iterdir(), key=lambda p: p.name):
        if os.path.islink(entry) or os.path.isjunction(entry) or not entry.is_dir():
            continue
        logs_dir = entry / EVAL_LOGS_DIR
        if os.path.islink(logs_dir) or os.path.isjunction(logs_dir) or not logs_dir.is_dir():
            continue
        candidate = logs_dir / SCORE_FILE
        if candidate.exists() and not os.path.islink(candidate) and not os.path.isjunction(candidate):
            found.append(candidate)
    return found


def _axis_stats(values: list[int | float]) -> dict[str, Any]:
    if not values:
        return {"n": 0, "min": None, "median": None, "max": None}
    med = statistics.median(values)
    return {
        "n": len(values),
        "min": min(values),
        "median": round(med, 4) if isinstance(med, float) else med,
        "max": max(values),
    }


def _find_mismatched_fp_keys(rows: list[dict[str, Any]]) -> list[str]:
    if len(rows) <= 1:
        return []
    all_keys: set[str] = set()
    for r in rows:
        fp = r.get("evaluator_fingerprint")
        if isinstance(fp, dict):
            all_keys.update(k for k in fp.keys() if k not in _PER_RUN_FP_KEYS)
    mismatched: list[str] = []
    for key in sorted(all_keys):
        seen = {
            checks.canonical_json((r.get("evaluator_fingerprint") or {}).get(key))
            for r in rows
        }
        if len(seen) > 1:
            mismatched.append(key)
    return mismatched


def read_eval_report(target_dir: Path) -> dict[str, Any]:
    """Aggregate all `score.json` (`schema_version: 2`) files under `target_dir`."""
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
        rel = (
            f"{path.parent.name}/{path.name}"
            if path.parent.parent == target_dir
            else f"{path.parent.parent.name}/{EVAL_LOGS_DIR}/{SCORE_FILE}"
        )
        data = _read_score_json(target_dir, rel)
        rows.append(_sanitize_value(data))

    rows.sort(key=lambda r: (str(r.get("cohort_id") or ""), str(r.get("run_id") or "")))

    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for row in rows:
        key = (
            str(row.get("cohort_id") or "unknown"),
            str(row.get("execution_kind") or "synthetic"),
            str(row.get("run_mode") or "bob"),
        )
        groups.setdefault(key, []).append(row)

    cohorts: list[dict[str, Any]] = []
    for (cohort_id, exec_kind, run_mode), grows in sorted(groups.items()):
        n = len(grows)
        completed = sum(1 for r in grows if r.get("status") == "completed")
        what_elig = sum(1 for r in grows if ((r.get("eligibility") or {}).get("what") or {}).get("eligible") is True)
        how_elig = sum(1 for r in grows if ((r.get("eligibility") or {}).get("how") or {}).get("eligible") is True)
        tok_vals = [
            v for r in grows
            if _is_num(v := ((r.get("tokens") or {}).get("total_tokens")))
        ]
        time_vals = [
            float(v) for r in grows
            if _is_num(v := ((r.get("timing") or {}).get("elapsed_seconds")))
        ]
        rew_vals = [
            v for r in grows
            if _is_int(v := r.get("rework_cycles"))
        ]
        cohorts.append({
            "cohort_id": cohort_id,
            "execution_kind": exec_kind,
            "run_mode": run_mode,
            "n": n,
            "attempted": n,
            "completed": completed,
            "what_eligible": what_elig,
            "how_eligible": how_elig,
            "warning": N1_WARNING if n == 1 else None,
            "stats": {
                "total_tokens": _axis_stats(tok_vals),
                "elapsed_seconds": _axis_stats(time_vals),
                "rework_cycles": _axis_stats(rew_vals),
            },
        })

    return {
        "schema_version": SCHEMA_VERSION,
        "dir": _sanitize_text(str(target_dir), limit=512),
        "cohorts": cohorts,
        "mismatched_fingerprint_keys": _find_mismatched_fp_keys(rows),
        "rows": rows,
    }


def _fmt_stat(stat_dict: dict[str, Any] | None, *, is_float: bool = False) -> str:
    if not stat_dict or not stat_dict.get("n"):
        return "N/A"
    def _f(val: Any) -> str:
        if val is None:
            return "N/A"
        return f"{val:.2f}" if is_float else str(val)
    if stat_dict["n"] == 1:
        return _f(stat_dict["median"])
    return f"{_f(stat_dict['min'])}/{_f(stat_dict['median'])}/{_f(stat_dict['max'])}"


def _clip(line: str, width: int = MAX_TABLE_WIDTH) -> str:
    clean = _sanitize_text(line, limit=max(width * 2, 160))
    return clean if len(clean) <= width else clean[: width - 3] + "..."


def format_table(report_data: dict[str, Any]) -> str:
    """Render <=120-column cohort-grouped report preserving `N/A` and `SYNTHETIC`/`CONTROL` tags."""
    lines: list[str] = []
    mismatched = report_data.get("mismatched_fingerprint_keys") or []
    if mismatched:
        lines.append(_clip("Cohort drift keys: " + ", ".join(str(k) for k in mismatched)))

    for coh in report_data.get("cohorts") or []:
        kind_tag = str(coh.get("execution_kind") or "synthetic").upper()
        mode_tag = str(coh.get("run_mode") or "bob").upper()
        cid = str(coh.get("cohort_id") or "unknown")[:12]
        header = (
            f"[{kind_tag}] [{mode_tag}] cohort={cid} "
            f"n={coh.get('n', 0)} att={coh.get('attempted', 0)} "
            f"done={coh.get('completed', 0)} what={coh.get('what_eligible', 0)} "
            f"how={coh.get('how_eligible', 0)}"
        )
        lines.append(_clip(header))
        st = coh.get("stats") or {}
        stats_line = (
            f"  tok={_fmt_stat(st.get('total_tokens'))} "
            f"time_s={_fmt_stat(st.get('elapsed_seconds'), is_float=True)} "
            f"rework={_fmt_stat(st.get('rework_cycles'))}"
        )
        lines.append(_clip(stats_line))
        if coh.get("warning"):
            lines.append(_clip(f"  {coh['warning']}"))

    lines.append(_clip("Run               Harness  Mode     Status     What   How        Tok       Time(s)  Notes"))
    lines.append(_clip("-" * 100))
    for row in report_data.get("rows") or []:
        run_lbl = str(row.get("label") or row.get("run_id") or "unknown")[:16].ljust(16)
        harness = str(row.get("harness") or "N/A")[:7].ljust(7)
        mode = str(row.get("run_mode") or "bob").upper()[:7].ljust(7)
        corr = str(row.get("correctness") or row.get("status") or "N/A")[:9].ljust(9)
        elig = row.get("eligibility") or {}
        w_ok = (elig.get("what") or {}).get("eligible")
        w_str = ("ELIG" if w_ok else ("NO" if w_ok is False else "N/A")).ljust(5)
        h_str = str((elig.get("how") or {}).get("status") or "N/A")[:10].ljust(10)
        tok_v = (row.get("tokens") or {}).get("total_tokens")
        tok_s = ("N/A" if tok_v is None else str(tok_v))[:8].ljust(8)
        tm_v = (row.get("timing") or {}).get("elapsed_seconds")
        tm_s = ("N/A" if tm_v is None else f"{tm_v:.2f}")[:7].ljust(7)
        notes = "; ".join(_sanitize_text(n, limit=60) for n in (row.get("notes") or [])) or "-"
        lines.append(_clip(f"{run_lbl}  {harness}  {mode}  {corr}  {w_str}  {h_str}  {tok_s}  {tm_s}  {notes}"))

    return "\n".join(lines)


def write_json_report(report_data: dict[str, Any], out_path: Path) -> None:
    """Atomically write the sanitized `0o600` JSON report (`schema_version: 2`)."""
    parent = out_path.parent
    if str(parent) not in ("", "."):
        try:
            checks.validate_path_chain(parent, must_exist=False, purpose="write JSON report")
        except checks.EvalError as exc:
            raise ReportError(str(exc)) from exc
        parent.mkdir(parents=True, exist_ok=True)
    write_text_safely(
        out_path,
        json.dumps(_sanitize_value(report_data), indent=2, sort_keys=True) + "\n",
        mode=0o600 if _IS_POSIX else None,
    )
