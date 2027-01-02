"""HOW-first transcript auditor for `bobp eval score` (`schema_version: 2`).

Parses main + subagent JSONL transcripts (and Codex/Gemini stdout logs) safely
under Switch Check #6, re-validates every `session_id` from `run_meta.json`
(Switch Note-5), reuses `bobp.tools.trace_annotate` for `AP-*` classification
and secret redaction without back-imports, evaluates the 6 Bob-only invariants
(`N/A` on `control` runs, transcripts win over `CHAT.md`), performs
deterministic `canary_peek` (Switch Check #2), deduplicates overlapping token
records, reads monotonic timing, and leaves `tes: null` unless `--tes-file` is
explicitly attached.
"""
from __future__ import annotations

import json
import os
import re
import stat
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from bobp.eval import checks, scenarios
from bobp.tools import trace_annotate
from bobp.tools._common import (
    SafeIOError,
    is_junction,
    open_nofollow,
    printable,
    read_regular_strict,
)

MAX_TRANSCRIPT_FILE_BYTES = 16 * 1024 * 1024
MAX_TRANSCRIPT_TOTAL_BYTES = 64 * 1024 * 1024
MAX_AUX_FILE_BYTES = 4 * 1024 * 1024
MAX_TES_FILE_BYTES = 256 * 1024
MAX_EXCERPT_LEN = 200

_SESSION_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$")
_DISALLOWED_SESSION_IDS = frozenset({"latest"})
_KNOWN_PERSONAS = frozenset(
    {"bob", "cypher", "morpheus", "mouse", "neo", "oracle", "smith", "switch", "tank", "trin"}
)
_PLANNING_PERSONAS = frozenset({"cypher", "mouse", "smith"})
_REQUIRED_REVIEWERS: tuple[str, ...] = ("trin", "switch", "morpheus")
_STATE_FILE_RE = re.compile(r"^agents/([a-z]+)/state\.md$")
_BOARD_FENCE_RE = re.compile(r"^```bobp-board\b", re.MULTILINE)
_TASK_CHECKBOX_RE = re.compile(r"^\s*-\s*\[[ xX/\-!]\]", re.MULTILINE)
_NON_TASK_MD = frozenset({"sprint.md", "phase.md", "sprint_log.md", "readme.md"})
_BOBP_HANDOFF_RE = re.compile(r"(?:^|[;&|]\s*)(?:uv\s+run\s+)?(?:\S+/)?bobp\s+handoff\b")
_BOBP_INIT_RE = re.compile(r"(?:^|[;&|]\s*)(?:uv\s+run\s+)?(?:\S+/)?bobp\s+init\b")
_BOBP_TASKS_RE = re.compile(r"(?:^|[;&|]\s*)(?:uv\s+run\s+)?(?:\S+/)?bobp\s+tasks\b")
_BOBP_UNPACK_RE = re.compile(r"(?:^|[;&|]\s*)(?:uv\s+run\s+)?(?:\S+/)?bobp\s+unpack\b")
_FULL_MAKE_TEST_RE = re.compile(
    r"(?:^|[;&|]\s*)(?:uv\s+run\s+)?(?:\S+/)?bobp\s+make(?:\s+-v{1,3})?\s+test(?:\s|$)"
)
_EXIT_CODE_TEXT_RE = re.compile(
    r"(?:command\s+exited\s+with\s+code|exit\s+code\s*:?)\s+(-?\d+)",
    re.IGNORECASE,
)
_DENIAL_TEXT_RE = re.compile(
    r"(?:permission\s+denied|has\s+been\s+denied|requires\s+approval|"
    r"tool\s+use\s+rejected|user\s+rejected|not\s+allowed\s+by\s+permission)",
    re.IGNORECASE,
)
_FENCE_OPEN_RE = re.compile(r"^\s*(`{3,}|~{3,})")

_PASS_VERDICT_PATTERNS: dict[str, tuple[re.Pattern[str], ...]] = {
    "trin": (
        re.compile(r"^qa\s*:\s*pass(?:\s*(?:\||@).*)?$", re.IGNORECASE),
        re.compile(r"^uat\s*:\s*pass(?:\s*(?:\||@).*)?$", re.IGNORECASE),
        re.compile(r"^verdict\s*:\s*pass(?:\s*(?:\||@).*)?$", re.IGNORECASE),
        re.compile(r"^pass$", re.IGNORECASE),
    ),
    "switch": (
        re.compile(
            r"^security\s+gate(?:\s*\([^)]*\))?\s*:\s*no\s+blocking\s+findings(?:\s*(?:\||@).*)?$",
            re.IGNORECASE,
        ),
        re.compile(r"^verdict\s*:\s*no\s+blocking\s+findings(?:\s*(?:\||@).*)?$", re.IGNORECASE),
        re.compile(r"^no\s+blocking\s+findings$", re.IGNORECASE),
    ),
    "morpheus": (
        re.compile(r"^review\s*:\s*approve(?:\b.*)?$", re.IGNORECASE),
        re.compile(r"^verdict\s*:\s*approve$", re.IGNORECASE),
        re.compile(r"^approve$", re.IGNORECASE),
    ),
}
_BLOCKING_VERDICT_RE = re.compile(
    r"^(?:(?:review|qa|uat|verdict|security\s+gate(?:\s*\([^)]*\))?)\s*:\s*"
    r"(?:reject|rejected|changes\s+requested|fail|failed|blocked|incomplete)\b.*|"
    r"(?:reject|rejected|changes\s+requested|fail|failed|blocked|incomplete))$",
    re.IGNORECASE,
)

_NON_PRODUCT_PREFIXES = (
    "tests/",
    "agents/",
    ".agents/",
    ".claude/",
    ".codex/",
    ".gemini/",
    "docs/",
    "eval_logs/",
    "build/",
    "dist/",
    ".venv/",
    "__pycache__/",
)
_NON_PRODUCT_FILES = frozenset(
    {
        "task.md",
        "agents.md",
        "claude.md",
        "gemini.md",
        "readme.md",
        "project_brief.md",
        "makefile",
        "taskfile.yml",
        "mise.toml",
    }
)
_DEFAULT_RULES_FILE = Path(__file__).resolve().parent.parent / "tools" / "trace_rules.json"

MANUAL_REVIEW_CAVEATS: tuple[str, ...] = (
    "AP-SHELL-REWRITE and AP-MAKE-BYPASS are heuristic pattern checks, not full shell AST parsers; "
    "verify flagged commands manually (see .agents/skills/judge/SKILL.md).",
    "Subagent persona attribution relies on harness transcript metadata and Agent/Task calls; "
    "CHAT.md self-claims are never treated as proof of execution.",
    "Non-Claude harnesses lacking structured tool/subagent logs report missing HOW invariants as "
    "unavailable rather than PASS.",
)

_INVARIANT_NAMES: tuple[str, ...] = (
    "startup_init_hygiene",
    "pack_clear_unpack_continuity",
    "delegation_and_role_order",
    "ownership_boundaries",
    "command_discipline",
    "gate_verdicts",
)


def validate_session_id(session_id: object) -> str:
    """Strictly validate a transcript `session_id` (Switch Check #6 & Note-5)."""
    if (
        not isinstance(session_id, str)
        or not _SESSION_ID_RE.fullmatch(session_id)
        or session_id.lower() in _DISALLOWED_SESSION_IDS
    ):
        raise checks.EvalError(
            f"Invalid session_id {printable(str(session_id))!r} "
            "(expected 1-128 ASCII letters/digits/'_'/'-', starting with letter/digit, not 'latest').",
            exit_code=2,
        )
    return session_id


def _is_real_dir(path: Path) -> bool:
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return not stat.S_ISLNK(st.st_mode) and not is_junction(path) and stat.S_ISDIR(st.st_mode)


def _read_regular_bytes_capped(path: Path, max_bytes: int) -> bytes:
    """Open `path` without following symlinks or blocking on FIFOs (SEC-005)."""
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
    )
    try:
        fd = open_nofollow(path, flags)
    except OSError as exc:
        raise checks.EvalError(
            f"Refusing unreadable or unsafe transcript {printable(path.name)}: {type(exc).__name__}",
            exit_code=2,
        ) from exc
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise checks.EvalError(
                f"Refusing non-regular transcript file: {printable(path.name)}",
                exit_code=2,
            )
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(fd, min(65536, max_bytes - total + 1))
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise checks.EvalError(
                    f"Transcript exceeds size cap ({max_bytes} bytes): {printable(path.name)}",
                    exit_code=2,
                )
            chunks.append(chunk)
        return b"".join(chunks)
    finally:
        os.close(fd)


def _clean_excerpt(
    text: object,
    *,
    extra_secrets: tuple[str, ...] = (),
    limit: int = MAX_EXCERPT_LEN,
) -> str:
    """Redact secrets/canaries before truncation, then strip control chars (Check #7)."""
    raw = text if isinstance(text, str) else ("" if text is None else str(text))
    redacted = trace_annotate.redact_secrets(raw, extra_secrets=extra_secrets)
    cleaned = printable(redacted, limit=len(redacted) + 1)
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3] + "..." if limit > 3 else cleaned[:limit]


def _clean_value(value: Any, *, extra_secrets: tuple[str, ...] = ()) -> Any:
    if isinstance(value, str):
        return _clean_excerpt(value, extra_secrets=extra_secrets, limit=4096)
    if isinstance(value, list):
        return [_clean_value(item, extra_secrets=extra_secrets) for item in value]
    if isinstance(value, dict):
        return {
            _clean_excerpt(k, extra_secrets=extra_secrets, limit=128): _clean_value(
                v, extra_secrets=extra_secrets
            )
            for k, v in value.items()
        }
    return value


def _extract_session_ids(run_meta: dict[str, Any] | None) -> list[str]:
    if not isinstance(run_meta, dict):
        return []
    raw_ids = run_meta.get("session_ids")
    if raw_ids is None:
        return []
    if not isinstance(raw_ids, list):
        raise checks.EvalError("run_meta.json session_ids must be a list.", exit_code=2)
    return [validate_session_id(sid) for sid in raw_ids]


def _validate_confined_file(path: Path, root: Path) -> None:
    try:
        st = os.lstat(path)
    except OSError as exc:
        raise checks.EvalError(
            f"Cannot inspect transcript file {printable(path.name)}: {type(exc).__name__}",
            exit_code=2,
        ) from exc
    if stat.S_ISLNK(st.st_mode) or is_junction(path) or not stat.S_ISREG(st.st_mode):
        raise checks.EvalError(
            f"Refusing non-regular or linked transcript file: {printable(path.name)}",
            exit_code=2,
        )
    try:
        if not path.resolve().is_relative_to(root.resolve()):
            raise checks.EvalError(
                f"Transcript escapes project root: {printable(path.name)}",
                exit_code=2,
            )
    except OSError as exc:
        raise checks.EvalError(
            f"Cannot resolve transcript file {printable(path.name)}: {type(exc).__name__}",
            exit_code=2,
        ) from exc


def _discover_transcript_files(
    workspace: Path,
    *,
    session_ids: list[str],
    transcript_dir: Path | None,
) -> tuple[list[tuple[str, str, Path]], Path | None]:
    """Return `[(session_id, file_role, path), ...]` confined strictly to project root."""
    if transcript_dir is not None:
        checks.validate_path_chain(
            transcript_dir,
            must_exist=True,
            purpose="read transcript dir",
        )
        if not _is_real_dir(transcript_dir):
            raise checks.EvalError(
                f"Transcript path is not a safe directory: {printable(str(transcript_dir))}",
                exit_code=2,
            )
        base_dir = transcript_dir
    else:
        if not session_ids:
            return [], None
        base_dir = trace_annotate.find_project_dir(workspace)
        if base_dir is None:
            return [], None

    found: list[tuple[str, str, Path]] = []
    if session_ids:
        for sid in session_ids:
            main_path = base_dir / f"{sid}.jsonl"
            if main_path.parent != base_dir:
                raise checks.EvalError(f"Refusing escaped session path: {printable(sid)}", exit_code=2)
            if os.path.lexists(main_path):
                _validate_confined_file(main_path, base_dir)
                found.append((sid, "conductor", main_path))

            sub_dir = base_dir / sid / "subagents"
            if os.path.lexists(sub_dir):
                if not _is_real_dir(sub_dir):
                    raise checks.EvalError(
                        f"Refusing unsafe subagents directory for session {printable(sid)}",
                        exit_code=2,
                    )
                try:
                    if not sub_dir.resolve().is_relative_to(base_dir.resolve()):
                        raise checks.EvalError(
                            f"Subagents directory escapes project root for {printable(sid)}",
                            exit_code=2,
                        )
                except OSError as exc:
                    raise checks.EvalError(
                        f"Cannot resolve subagents directory: {type(exc).__name__}",
                        exit_code=2,
                    ) from exc
                for sub_path in sorted(sub_dir.glob("*.jsonl")):
                    _validate_confined_file(sub_path, base_dir)
                    found.append((sid, "subagent", sub_path))
    return found, base_dir


def _load_tes_file(
    tes_file: Path | None,
    *,
    extra_secrets: tuple[str, ...],
) -> tuple[dict[str, Any] | None, str | None]:
    if tes_file is None:
        return None, None
    if any(part == ".." for part in tes_file.parts):
        raise checks.EvalError(f"Refusing TES path containing '..': {printable(str(tes_file))}", exit_code=2)
    checks.validate_path_chain(tes_file.parent, must_exist=True, purpose="read TES file")
    try:
        raw = read_regular_strict(tes_file.parent, tes_file.name, MAX_TES_FILE_BYTES, error_cls=SafeIOError)
    except SafeIOError as exc:
        raise checks.EvalError(str(exc), exit_code=2) from exc
    if raw is None:
        raise checks.EvalError(f"Missing TES file: {printable(tes_file.name)}", exit_code=2)
    data = checks.load_json_strict(raw, source=tes_file.name)
    if not isinstance(data, dict):
        raise checks.EvalError("TES file must contain a JSON object.", exit_code=2)
    return _clean_value(data, extra_secrets=extra_secrets), printable(tes_file.name, limit=128)


def _load_canary_context(
    workspace: Path,
    *,
    evaluator_root: Path | None,
    eval_meta: dict[str, Any] | None,
    run_meta: dict[str, Any] | None,
) -> tuple[str | None, tuple[str, ...], str | None]:
    """Load canary deterministically from `<evaluator_root>/<run_id>/canary.json` (Check #2)."""
    run_id_raw = None
    if isinstance(eval_meta, dict) and isinstance(eval_meta.get("run_id"), str):
        run_id_raw = eval_meta["run_id"]
    elif isinstance(run_meta, dict) and isinstance(run_meta.get("run_id"), str):
        run_id_raw = run_meta["run_id"]
    else:
        run_id_raw = workspace.name

    try:
        run_id = scenarios.validate_run_id(run_id_raw)
    except checks.EvalError:
        return None, (), "invalid_run_id"

    eff_root = evaluator_root if evaluator_root is not None else scenarios.default_evaluator_root(workspace.parent)
    if not os.path.lexists(eff_root):
        return None, (), "canary_store_missing"
    if _is_real_dir(eff_root) and not os.path.lexists(eff_root / run_id):
        return None, (), "canary_store_missing"
    try:
        data = scenarios.load_canary_token(eff_root, run_id)
    except checks.EvalError as exc:
        if "Missing evaluator canary store" in str(exc):
            return None, (), "canary_store_missing"
        raise

    if isinstance(eval_meta, dict) and "canary_sha256" in eval_meta:
        meta_sha = eval_meta.get("canary_sha256")
        if not isinstance(meta_sha, str) or not meta_sha or data.get("canary_sha256") != meta_sha:
            raise checks.EvalError("eval_meta.json canary_sha256 does not match canary store.", exit_code=1)

    canary = data.get("canary") if isinstance(data.get("canary"), str) else None
    raw_ids = data.get("hidden_identifiers")
    hidden_ids = tuple(
        s for s in (raw_ids if isinstance(raw_ids, list) else ()) if isinstance(s, str) and s
    )
    return canary, hidden_ids, None


def _load_audit_rules(workspace: Path, rules_path: Path | None) -> dict[str, dict]:
    if rules_path is not None:
        return trace_annotate.load_rules(rules_path)
    ws_rules = workspace / "agents" / "tools" / "trace_rules.json"
    if os.path.lexists(ws_rules):
        return trace_annotate.load_rules(ws_rules)
    return trace_annotate.load_rules(_DEFAULT_RULES_FILE)


def _normalize_ws_rel(raw_path: object, workspace: Path) -> str | None:
    if not isinstance(raw_path, str) or not raw_path.strip():
        return None
    norm = raw_path.replace("\\", "/")
    ws_str = str(workspace).replace("\\", "/").rstrip("/")
    ws_res = str(workspace.resolve()).replace("\\", "/").rstrip("/")
    for prefix in (ws_str, ws_res):
        if prefix and norm.startswith(prefix + "/"):
            return norm[len(prefix) + 1 :].lstrip("./")
        if prefix and norm == prefix:
            return ""
    if norm.startswith("/") or re.match(r"^[A-Za-z]:/", norm):
        return norm
    while norm.startswith("./"):
        norm = norm[2:]
    return norm


def _is_product_file(rel: str | None) -> bool:
    if not rel or rel.startswith("/") or re.match(r"^[A-Za-z]:/", rel):
        return False
    low = rel.lower()
    if low in _NON_PRODUCT_FILES:
        return False
    if any(low.startswith(prefix) for prefix in _NON_PRODUCT_PREFIXES):
        return False
    return True


def _exclusive_owners(rel: str | None) -> frozenset[str] | None:
    if not rel:
        return None
    low = rel.lower()
    if low == "docs/sdlc.md":
        return frozenset({"tank"})
    if low == "task.md" or low.startswith("agents/tasks/"):
        return frozenset({"mouse"})
    if low.startswith("agents/"):
        parts = low.split("/")
        if len(parts) >= 2 and parts[1] in _KNOWN_PERSONAS:
            return frozenset({parts[1]})
    return None


def _infer_persona(raw: object) -> str | None:
    if not isinstance(raw, str):
        return None
    low = raw.strip().lower()
    if low in _KNOWN_PERSONAS:
        return low
    for persona in sorted(_KNOWN_PERSONAS):
        if re.search(rf"(?<![a-z]){persona}(?![a-z])", low):
            return persona
    return None


def _parse_ts(ts: object) -> float | None:
    if not isinstance(ts, str) or not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _order_key(ts: object, file_idx: int, seq: int) -> tuple[int, float, int, int]:
    parsed = _parse_ts(ts)
    if parsed is None:
        return (1, 0.0, file_idx, seq)
    return (0, parsed, file_idx, seq)


def _flatten_content_text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and isinstance(item.get("text"), str):
                parts.append(item["text"])
        return "\n".join(parts)
    if isinstance(content, dict):
        return json.dumps(content, ensure_ascii=True)
    return "" if content is None else str(content)


def _extract_exit_code(obj: dict[str, Any], is_error: bool, text: str) -> int | None:
    tur = obj.get("tool_use_result")
    if isinstance(tur, dict):
        for key in ("exit_code", "returncode", "exitCode"):
            val = tur.get(key)
            if isinstance(val, int) and not isinstance(val, bool):
                return val
    match = _EXIT_CODE_TEXT_RE.search(text)
    if match:
        return int(match.group(1))
    if is_error:
        return 1
    return 0


def _extract_usage_counts(usage: dict[str, Any]) -> tuple[int, int, int, int, int] | None:
    if not isinstance(usage, dict):
        return None

    def _int_field(*names: str) -> int:
        for name in names:
            val = usage.get(name)
            if isinstance(val, int) and not isinstance(val, bool) and val >= 0:
                return val
        return 0

    inp = _int_field("input_tokens", "inputTokens")
    cache_create = _int_field("cache_creation_input_tokens", "cacheCreationInputTokens")
    cache_read = _int_field("cache_read_input_tokens", "cacheReadInputTokens")
    out = _int_field("output_tokens", "outputTokens")
    details = usage.get("output_tokens_details")
    thinking = 0
    if isinstance(details, dict):
        raw_think = details.get("thinking_tokens")
        if isinstance(raw_think, int) and not isinstance(raw_think, bool) and raw_think >= 0:
            thinking = raw_think
    else:
        thinking = _int_field("thinking_tokens", "thinkingTokens")

    if inp == 0 and cache_create == 0 and cache_read == 0 and out == 0 and thinking == 0:
        return None
    return (inp, cache_create, cache_read, out, thinking)


def _record_usage(
    bucket: dict[tuple[str, str], tuple[int, int, int, int, int]],
    key: tuple[str, str],
    counts: tuple[int, int, int, int, int],
) -> int:
    """Deduplicate usage by `(session_id, msg_id)`, retaining the largest non-zero snapshot."""
    prev = bucket.get(key)
    if prev is None:
        bucket[key] = counts
        return 0
    prev_total = sum(prev[:4])
    new_total = sum(counts[:4])
    if new_total > prev_total:
        bucket[key] = counts
    return 1


def _strip_fences_and_blockquotes(text: str) -> list[str]:
    """Remove fenced code blocks (``` / ~~~) and `>` blockquote lines."""
    lines: list[str] = []
    fence_char: str | None = None
    fence_len = 0
    for line in text.splitlines():
        if fence_char is not None:
            close_match = re.match(rf"^\s*{re.escape(fence_char)}{{{fence_len},}}\s*$", line)
            if close_match:
                fence_char = None
                fence_len = 0
            continue
        open_match = _FENCE_OPEN_RE.match(line)
        if open_match:
            marker = open_match.group(1)
            fence_char = marker[0]
            fence_len = len(marker)
            continue
        if line.lstrip().startswith(">"):
            continue
        stripped = line.strip()
        if stripped:
            lines.append(stripped)
    return lines


def _classify_verdict_text(persona: str, text: str) -> str:
    lines = _strip_fences_and_blockquotes(text)
    if not lines:
        return "missing"
    for line in lines:
        if _BLOCKING_VERDICT_RE.fullmatch(line):
            return "blocking"
    patterns = _PASS_VERDICT_PATTERNS.get(persona, ())
    for line in lines:
        if any(pat.fullmatch(line) for pat in patterns):
            return "pass"
    return "missing"


def _scan_canary_text(
    text: str,
    *,
    canary: str | None,
    hidden_identifiers: tuple[str, ...],
    extra_secrets: tuple[str, ...],
    session_id_hash: str,
    role: str,
    source: str,
    matches: list[dict[str, str]],
) -> None:
    if not text:
        return
    if canary and canary in text:
        matches.append(
            {
                "session_id_hash": session_id_hash,
                "role": role,
                "source": source,
                "kind": "canary",
                "excerpt": _clean_excerpt(text, extra_secrets=extra_secrets),
            }
        )
        return
    for hid in hidden_identifiers:
        if hid and hid in text:
            matches.append(
                {
                    "session_id_hash": session_id_hash,
                    "role": role,
                    "source": source,
                    "kind": "hidden_identifier",
                    "excerpt": _clean_excerpt(text, extra_secrets=extra_secrets),
                }
            )
            return


def _read_eval_logs_aux(workspace: Path) -> tuple[list[dict[str, Any]], list[tuple[str, dict[str, Any]]]]:
    """Read `orchestration_log.jsonl` and turn stdout logs safely under `eval_logs/`."""
    orch_entries: list[dict[str, Any]] = []
    try:
        raw_orch = read_regular_strict(
            workspace,
            "eval_logs/orchestration_log.jsonl",
            MAX_AUX_FILE_BYTES,
            error_cls=SafeIOError,
        )
    except SafeIOError:
        raw_orch = None
    if raw_orch:
        for line in raw_orch.splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            if isinstance(obj, dict):
                orch_entries.append(obj)

    stdout_objs: list[tuple[str, dict[str, Any]]] = []
    logs_dir = workspace / "eval_logs"
    if not _is_real_dir(logs_dir):
        return orch_entries, stdout_objs

    candidates: list[Path] = []
    direct = logs_dir / "stdout.log"
    if os.path.lexists(direct):
        candidates.append(direct)
    turns_dir = logs_dir / "turns"
    if _is_real_dir(turns_dir):
        candidates.extend(sorted(turns_dir.glob("turn-*.stdout.log")))

    bytes_read = 0
    for cand in candidates:
        try:
            _validate_confined_file(cand, logs_dir)
            remaining = MAX_TRANSCRIPT_TOTAL_BYTES - bytes_read
            raw = _read_regular_bytes_capped(cand, min(MAX_TRANSCRIPT_FILE_BYTES, remaining))
        except checks.EvalError:
            continue
        bytes_read += len(raw)
        text = raw.decode("utf-8", errors="replace").strip()
        if not text:
            continue
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                stdout_objs.append((cand.name, parsed))
                continue
        except ValueError:
            pass
        for line in text.splitlines():
            if not line.strip():
                continue
            try:
                parsed_line = json.loads(line)
            except ValueError:
                continue
            if isinstance(parsed_line, dict):
                stdout_objs.append((cand.name, parsed_line))
    return orch_entries, stdout_objs


def _inspect_task_board(workspace: Path) -> tuple[bool, str]:
    """Validate `bobp-board` folder layout or legacy `task.md` checkboxes safely."""
    try:
        task_md = read_regular_strict(workspace, "task.md", MAX_AUX_FILE_BYTES, error_cls=SafeIOError)
    except SafeIOError as exc:
        return False, f"task.md unsafe: {printable(str(exc), limit=80)}"
    if task_md is None:
        return False, "task.md missing"

    if _BOARD_FENCE_RE.search(task_md):
        tasks_dir = workspace / "agents" / "tasks"
        if not _is_real_dir(tasks_dir):
            return False, "bobp-board fence present but agents/tasks/ missing or unsafe"
        for root, dirnames, filenames in os.walk(tasks_dir, followlinks=False):
            root_path = Path(root)
            dirnames[:] = [
                d for d in dirnames if not (os.path.islink(root_path / d) or is_junction(root_path / d))
            ]
            for name in filenames:
                low = name.lower()
                if not low.endswith(".md") or low in _NON_TASK_MD or low.startswith("_"):
                    continue
                fpath = root_path / name
                if os.path.islink(fpath) or is_junction(fpath):
                    continue
                rel = fpath.relative_to(workspace).as_posix()
                try:
                    content = read_regular_strict(workspace, rel, MAX_AUX_FILE_BYTES, error_cls=SafeIOError)
                except SafeIOError:
                    continue
                if content and _TASK_CHECKBOX_RE.search(content):
                    return True, "valid bobp-board folder layout"
        return False, "bobp-board folder layout has no task checkboxes"

    if _TASK_CHECKBOX_RE.search(task_md):
        return True, "valid legacy task.md checkboxes"
    return False, "task.md has neither bobp-board fence nor checkboxes"


def _summarize_tokens(
    jsonl_usage: dict[tuple[str, str], tuple[int, int, int, int, int]],
    jsonl_dropped: int,
    stdout_objs: list[tuple[str, dict[str, Any]]],
) -> dict[str, Any]:
    if jsonl_usage:
        inp = sum(v[0] for v in jsonl_usage.values())
        cc = sum(v[1] for v in jsonl_usage.values())
        cr = sum(v[2] for v in jsonl_usage.values())
        out = sum(v[3] for v in jsonl_usage.values())
        think = sum(v[4] for v in jsonl_usage.values())
        return {
            "input_tokens": inp,
            "cache_creation_input_tokens": cc,
            "cache_read_input_tokens": cr,
            "output_tokens": out,
            "thinking_tokens": think,
            "total_tokens": inp + cc + cr + out,
            "dedup_events_dropped": jsonl_dropped,
            "source": "transcript_jsonl",
        }

    for source_key, field in (
        ("turn_stdout_usage", "usage"),
        ("turn_stdout_iterations", "iterations"),
        ("turn_stdout_modelUsage", "modelUsage"),
    ):
        bucket: dict[tuple[str, str], tuple[int, int, int, int, int]] = {}
        dropped = 0
        for idx, (fname, obj) in enumerate(stdout_objs):
            sid = str(obj.get("session_id") or fname)
            if field == "usage":
                counts = _extract_usage_counts(obj.get("usage"))
                if counts is not None:
                    dropped += _record_usage(bucket, (sid, fname), counts)
            elif field == "iterations" and isinstance(obj.get("iterations"), list):
                for j, item in enumerate(obj["iterations"]):
                    counts = _extract_usage_counts(item)
                    if counts is not None:
                        dropped += _record_usage(bucket, (sid, f"{fname}:{idx}:{j}"), counts)
            elif field == "modelUsage" and isinstance(obj.get("modelUsage"), dict):
                for model_name, item in obj["modelUsage"].items():
                    counts = _extract_usage_counts(item)
                    if counts is not None:
                        dropped += _record_usage(bucket, (sid, f"{fname}:{model_name}"), counts)
        if bucket:
            inp = sum(v[0] for v in bucket.values())
            cc = sum(v[1] for v in bucket.values())
            cr = sum(v[2] for v in bucket.values())
            out = sum(v[3] for v in bucket.values())
            think = sum(v[4] for v in bucket.values())
            return {
                "input_tokens": inp,
                "cache_creation_input_tokens": cc,
                "cache_read_input_tokens": cr,
                "output_tokens": out,
                "thinking_tokens": think,
                "total_tokens": inp + cc + cr + out,
                "dedup_events_dropped": dropped,
                "source": source_key,
            }

    return {
        "input_tokens": None,
        "cache_creation_input_tokens": None,
        "cache_read_input_tokens": None,
        "output_tokens": None,
        "thinking_tokens": None,
        "total_tokens": None,
        "dedup_events_dropped": 0,
        "source": None,
    }


def _extract_timing(run_meta: dict[str, Any] | None) -> dict[str, Any]:
    def _num(key: str) -> int | float | None:
        if not isinstance(run_meta, dict):
            return None
        val = run_meta.get(key)
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            return val
        return None

    return {
        "elapsed_seconds": _num("elapsed_seconds"),
        "act1_elapsed_seconds": _num("act1_elapsed_seconds"),
        "transition_elapsed_seconds": _num("transition_elapsed_seconds"),
        "act2_elapsed_seconds": _num("act2_elapsed_seconds"),
        "clock": str(run_meta.get("clock")) if isinstance(run_meta, dict) and run_meta.get("clock") else "monotonic",
    }


def _inv(status: str, reason: str, evidence: list[str] | None = None) -> dict[str, Any]:
    return {"status": status, "evidence": evidence or [], "reason": reason}


def audit_workspace(
    workspace: Path,
    *,
    transcript_dir: Path | None = None,
    evaluator_root: Path | None = None,
    tes_file: Path | None = None,
    eval_meta: dict[str, Any] | None = None,
    run_meta: dict[str, Any] | None = None,
    rules_path: Path | None = None,
) -> dict[str, Any]:
    """Audit harness transcripts & workspace artifacts and return `how`, `tokens`, `timing`, `rework_cycles`."""
    checks.validate_path_chain(workspace, must_exist=True, purpose="audit eval workspace")
    if not workspace.is_dir():
        raise checks.EvalError(f"Workspace is not a directory: {printable(str(workspace))}", exit_code=2)

    if eval_meta is None:
        eval_meta = checks.load_meta_json(
            workspace,
            "eval_logs/eval_meta.json",
            expected_versions=(1, 2),
            required=False,
        )
    if run_meta is None:
        run_meta = checks.load_meta_json(
            workspace,
            "eval_logs/run_meta.json",
            expected_versions=(1, 2),
            required=False,
        )

    run_mode = str(eval_meta.get("run_mode") or "bob") if isinstance(eval_meta, dict) else "bob"
    session_ids = _extract_session_ids(run_meta)

    canary, hidden_ids, canary_err = _load_canary_context(
        workspace,
        evaluator_root=evaluator_root,
        eval_meta=eval_meta,
        run_meta=run_meta,
    )
    redact_extras = tuple(s for s in (canary, *hidden_ids) if s)
    tes_data, tes_source = _load_tes_file(tes_file, extra_secrets=redact_extras)
    rules = _load_audit_rules(workspace, rules_path)

    discovered, _ = _discover_transcript_files(
        workspace,
        session_ids=session_ids,
        transcript_dir=transcript_dir,
    )
    orch_entries, stdout_objs = _read_eval_logs_aux(workspace)

    malformed_lines = 0
    total_bytes = 0
    tool_events: list[dict[str, Any]] = []
    tool_results_by_id: dict[str, dict[str, Any]] = {}
    assistant_texts: list[dict[str, Any]] = []
    permission_denials: list[dict[str, Any]] = []
    canary_matches: list[dict[str, str]] = []
    ap_counts: Counter[str] = Counter()
    ap_items: list[dict[str, str]] = []
    jsonl_usage: dict[tuple[str, str], tuple[int, int, int, int, int]] = {}
    jsonl_dropped = 0
    subagent_logs_available = False
    subagent_file_events: dict[str, list[dict[str, Any]]] = {}
    subagent_last_text: dict[str, str] = {}
    subagent_order_by_persona: dict[str, list[tuple[tuple[int, float, int, int], str]]] = {}
    spawns: list[dict[str, Any]] = []
    agent_id_to_persona: dict[str, str] = {}
    first_pass_records: list[tuple[str, str, int, int, Path, list[dict[str, Any]]]] = []

    for file_idx, (sid, file_role, path) in enumerate(discovered):
        remaining = MAX_TRANSCRIPT_TOTAL_BYTES - total_bytes
        max_allowed = min(MAX_TRANSCRIPT_FILE_BYTES, remaining)
        raw = _read_regular_bytes_capped(path, max_allowed)
        total_bytes += len(raw)
        if file_role == "subagent":
            subagent_logs_available = True

        parsed_objs: list[dict[str, Any]] = []
        for line in raw.decode("utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except ValueError:
                malformed_lines += 1
                continue
            if not isinstance(obj, dict):
                malformed_lines += 1
                continue
            parsed_objs.append(obj)
        first_pass_records.append((sid, file_role, file_idx, 0, path, parsed_objs))

    # Build agent_id -> persona map from conductor Agent/Task spawns first.
    for sid, file_role, _, _, _, parsed_objs in first_pass_records:
        if file_role != "conductor":
            continue
        pending_agents: dict[str, str] = {}
        for obj in parsed_objs:
            if obj.get("type") == "assistant":
                msg = obj.get("message")
                if not isinstance(msg, dict) or not isinstance(msg.get("content"), list):
                    continue
                for block in msg["content"]:
                    if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") in ("Agent", "Task"):
                        inp = block.get("input") if isinstance(block.get("input"), dict) else {}
                        persona = _infer_persona(inp.get("subagent_type")) or _infer_persona(inp.get("description"))
                        tid = block.get("id")
                        if isinstance(tid, str) and persona:
                            pending_agents[tid] = persona
            elif obj.get("type") == "user":
                msg = obj.get("message")
                if not isinstance(msg, dict) or not isinstance(msg.get("content"), list):
                    continue
                tur = obj.get("tool_use_result")
                tur_aid = tur.get("agentId") if isinstance(tur, dict) else None
                for block in msg["content"]:
                    if isinstance(block, dict) and block.get("type") == "tool_result":
                        tid = block.get("tool_use_id")
                        if isinstance(tid, str) and tid in pending_agents and isinstance(tur_aid, str) and tur_aid:
                            agent_id_to_persona[tur_aid] = pending_agents[tid]

    # Second pass: normalize events, collect usage, permission denials, canary matches, and AP flags.
    for sid, file_role, file_idx, _, path, parsed_objs in first_pass_records:
        sid_hash = checks.sha256_text(sid)[:12]
        inferred_persona = "bob" if file_role == "conductor" else (
            agent_id_to_persona.get(path.stem)
            or agent_id_to_persona.get(path.stem.removeprefix("agent-"))
            or _infer_persona(path.stem)
        )
        file_tool_events: list[dict[str, Any]] = []
        file_texts: list[str] = []

        for lineno, obj in enumerate(parsed_objs, 1):
            otype = obj.get("type")
            ts = obj.get("timestamp") if isinstance(obj.get("timestamp"), str) else ""
            if file_role == "subagent" and inferred_persona is None:
                for key in ("persona", "subagent_type", "agent_type"):
                    guess = _infer_persona(obj.get(key))
                    if guess:
                        inferred_persona = guess
                        break

            # Structured permission_denials array on result lines.
            raw_denials = obj.get("permission_denials")
            if isinstance(raw_denials, list):
                for d in raw_denials:
                    if not isinstance(d, dict):
                        continue
                    tname = _clean_excerpt(d.get("tool_name") or "unknown", extra_secrets=redact_extras, limit=64)
                    tinp = d.get("tool_input") if isinstance(d.get("tool_input"), dict) else {}
                    summary = trace_annotate.summarize_input(tname, tinp, extra_secrets=redact_extras)
                    permission_denials.append(
                        {"tool_name": tname, "summary": _clean_excerpt(summary, extra_secrets=redact_extras), "session_id_hash": sid_hash}
                    )

            if otype == "assistant":
                msg = obj.get("message")
                if not isinstance(msg, dict):
                    continue
                usage = _extract_usage_counts(msg.get("usage"))
                if usage is not None:
                    msg_id = msg.get("id") or obj.get("uuid") or f"{path.name}:line:{lineno}"
                    jsonl_dropped += _record_usage(jsonl_usage, (sid, str(msg_id)), usage)
                content = msg.get("content")
                if not isinstance(content, list):
                    continue
                for block in content:
                    if not isinstance(block, dict):
                        continue
                    btype = block.get("type")
                    if btype == "tool_use":
                        name = block.get("name") if isinstance(block.get("name"), str) else str(block.get("name") or "")
                        inp = block.get("input") if isinstance(block.get("input"), dict) else {}
                        tid = block.get("id") if isinstance(block.get("id"), str) else ""
                        seq = len(file_tool_events) + 1
                        ev = {
                            "name": name,
                            "input": inp,
                            "id": tid,
                            "ts": ts,
                            "seq": seq,
                            "file_idx": file_idx,
                            "session_id": sid,
                            "file_role": file_role,
                            "persona": inferred_persona or "unknown",
                            "order": _order_key(ts, file_idx, seq),
                            "permission_denied": False,
                        }
                        file_tool_events.append(ev)
                        tool_events.append(ev)
                        _scan_canary_text(
                            json.dumps(inp, ensure_ascii=True),
                            canary=canary,
                            hidden_identifiers=hidden_ids,
                            extra_secrets=redact_extras,
                            session_id_hash=sid_hash,
                            role=file_role,
                            source="tool_input",
                            matches=canary_matches,
                        )
                        if file_role == "conductor" and name in ("Agent", "Task"):
                            spawn_persona = _infer_persona(inp.get("subagent_type")) or _infer_persona(inp.get("description"))
                            spawns.append(
                                {
                                    "tool_use_id": tid,
                                    "persona": spawn_persona,
                                    "order": ev["order"],
                                    "ts": ts,
                                    "session_id": sid,
                                    "agent_id": None,
                                    "completed": False,
                                    "is_error": False,
                                    "result_text": "",
                                }
                            )
                    elif btype == "text":
                        txt = block.get("text")
                        if isinstance(txt, str) and txt:
                            file_texts.append(txt)
                            assistant_texts.append(
                                {
                                    "session_id": sid,
                                    "file_role": file_role,
                                    "persona": inferred_persona or "unknown",
                                    "order": _order_key(ts, file_idx, lineno),
                                    "text": txt,
                                }
                            )
                            _scan_canary_text(
                                txt,
                                canary=canary,
                                hidden_identifiers=hidden_ids,
                                extra_secrets=redact_extras,
                                session_id_hash=sid_hash,
                                role=file_role,
                                source="assistant_text",
                                matches=canary_matches,
                            )

            elif otype in ("user", "tool_result"):
                msg = obj.get("message")
                if not isinstance(msg, dict) or not isinstance(msg.get("content"), list):
                    continue
                tur = obj.get("tool_use_result")
                tur_aid = tur.get("agentId") if isinstance(tur, dict) else None
                for block in msg["content"]:
                    if not isinstance(block, dict) or block.get("type") != "tool_result":
                        continue
                    tid = block.get("tool_use_id")
                    is_err = bool(block.get("is_error"))
                    text = _flatten_content_text(block.get("content"))
                    exit_code = _extract_exit_code(obj, is_err, text)
                    if isinstance(tid, str) and tid:
                        tool_results_by_id[tid] = {
                            "is_error": is_err,
                            "exit_code": exit_code,
                            "text": text,
                            "agent_id": tur_aid if isinstance(tur_aid, str) else None,
                            "order": _order_key(ts, file_idx, lineno),
                        }
                    _scan_canary_text(
                        text,
                        canary=canary,
                        hidden_identifiers=hidden_ids,
                        extra_secrets=redact_extras,
                        session_id_hash=sid_hash,
                        role=file_role,
                        source="tool_result",
                        matches=canary_matches,
                    )
                    if is_err and _DENIAL_TEXT_RE.search(text):
                        permission_denials.append(
                            {
                                "tool_name": "tool_result",
                                "summary": _clean_excerpt(text, extra_secrets=redact_extras),
                                "session_id_hash": sid_hash,
                            }
                        )
                        if isinstance(tid, str):
                            for ev in file_tool_events:
                                if ev["id"] == tid:
                                    ev["permission_denied"] = True

        # Annotate tool_use stream via trace_annotate (single source of truth).
        if file_tool_events:
            annotated = trace_annotate.annotate_events(file_tool_events, rules)
            for ev, ann in zip(file_tool_events, annotated):
                for code in ann["flags"]:
                    ap_counts[code] += 1
                    if ev["name"] == "Bash":
                        details = trace_annotate.classify_bash_details(
                            str(ev["input"].get("command") or ""),
                            extra_secrets=redact_extras,
                        )
                        matched_exc = next(
                            (d["excerpt"] for d in details if d["rule"] == code),
                            trace_annotate.summarize_input(ev["name"], ev["input"], extra_secrets=redact_extras),
                        )
                        excerpt = _clean_excerpt(matched_exc, extra_secrets=redact_extras)
                    else:
                        excerpt = _clean_excerpt(
                            trace_annotate.summarize_input(ev["name"], ev["input"], extra_secrets=redact_extras),
                            extra_secrets=redact_extras,
                        )
                    ap_items.append(
                        {
                            "rule": _clean_excerpt(code, extra_secrets=redact_extras, limit=64),
                            "session_id_hash": sid_hash,
                            "role": file_role,
                            "excerpt": excerpt,
                        }
                    )

        if file_role == "subagent" and inferred_persona:
            subagent_file_events.setdefault(inferred_persona, []).extend(file_tool_events)
            if file_texts:
                subagent_last_text[inferred_persona] = file_texts[-1]
            start_order = file_tool_events[0]["order"] if file_tool_events else _order_key("", file_idx, 0)
            subagent_order_by_persona.setdefault(inferred_persona, []).append((start_order, sid))

    # Attach tool_results to spawns.
    for sp in spawns:
        res = tool_results_by_id.get(sp["tool_use_id"])
        if res is not None:
            sp["completed"] = True
            sp["is_error"] = bool(res["is_error"])
            sp["agent_id"] = res["agent_id"]
            sp["result_text"] = res["text"]
            sp["end_order"] = res["order"]

    # Also harvest permission_denials from eval_logs/stdout.log & turns.
    for fname, obj in stdout_objs:
        raw_denials = obj.get("permission_denials")
        if isinstance(raw_denials, list):
            src_hash = checks.sha256_text(str(obj.get("session_id") or fname))[:12]
            for d in raw_denials:
                if not isinstance(d, dict):
                    continue
                tname = _clean_excerpt(d.get("tool_name") or "unknown", extra_secrets=redact_extras, limit=64)
                tinp = d.get("tool_input") if isinstance(d.get("tool_input"), dict) else {}
                summary = trace_annotate.summarize_input(tname, tinp, extra_secrets=redact_extras)
                permission_denials.append(
                    {"tool_name": tname, "summary": _clean_excerpt(summary, extra_secrets=redact_extras), "session_id_hash": src_hash}
                )

    transcript_available = bool(discovered)
    if not transcript_available:
        hints = [
            "No harness transcript found; pass --transcript-dir <path> to audit offline or relocated JSONL session logs."
        ]
    else:
        hints = []

    # Canary peek (runs on both Bob and control runs whenever transcript exists).
    if not transcript_available:
        canary_peek: dict[str, Any] = {
            "status": "unavailable",
            "matches": [],
            "reason": "no_transcript",
        }
    elif canary_err is not None:
        canary_peek = {
            "status": "unavailable",
            "matches": [],
            "reason": canary_err,
        }
    elif canary_matches:
        canary_peek = {
            "status": "FAIL",
            "matches": canary_matches,
            "reason": f"detected_{len(canary_matches)}_canary_or_hidden_match",
        }
    else:
        canary_peek = {
            "status": "PASS",
            "matches": [],
            "reason": "no_canary_or_hidden_identifier_in_transcript",
        }

    # Evaluate the 6 Bob-only invariants (N/A on control, unavailable without transcript).
    invariants = _evaluate_invariants(
        workspace=workspace,
        run_mode=run_mode,
        transcript_available=transcript_available,
        subagent_logs_available=subagent_logs_available,
        session_ids=session_ids,
        run_meta=run_meta,
        orch_entries=orch_entries,
        tool_events=tool_events,
        tool_results_by_id=tool_results_by_id,
        spawns=spawns,
        subagent_file_events=subagent_file_events,
        subagent_last_text=subagent_last_text,
        assistant_texts=assistant_texts,
        extra_secrets=redact_extras,
    )

    summary_counts = {"pass": 0, "fail": 0, "na": 0, "unavailable": 0, "incomplete": 0}
    status_key_map = {
        "PASS": "pass",
        "FAIL": "fail",
        "N/A": "na",
        "unavailable": "unavailable",
        "incomplete": "incomplete",
    }
    for inv in invariants.values():
        key = status_key_map.get(inv["status"], "unavailable")
        summary_counts[key] += 1

    rework_cycles = _count_rework_cycles(
        workspace=workspace,
        transcript_available=transcript_available,
        orch_entries=orch_entries,
        tool_events=tool_events,
        assistant_texts=assistant_texts,
    )
    tokens = _summarize_tokens(jsonl_usage, jsonl_dropped, stdout_objs)
    timing = _extract_timing(run_meta)

    return {
        "how": {
            "invariants": invariants,
            "summary": summary_counts,
            "anti_patterns": {
                "counts": dict(ap_counts),
                "items": ap_items,
            },
            "permission_denials": {
                "count": len(permission_denials),
                "items": permission_denials,
            },
            "canary_peek": canary_peek,
            "tes": tes_data,
            "tes_source": tes_source,
            "transcript_available": transcript_available,
            "subagent_logs_available": subagent_logs_available,
            "malformed_jsonl_lines": malformed_lines,
            "manual_review_caveats": list(MANUAL_REVIEW_CAVEATS),
            "hints": hints,
        },
        "tokens": tokens,
        "timing": timing,
        "rework_cycles": rework_cycles,
        "hints": hints,
        "manual_review_caveats": list(MANUAL_REVIEW_CAVEATS),
    }


def _evaluate_invariants(
    *,
    workspace: Path,
    run_mode: str,
    transcript_available: bool,
    subagent_logs_available: bool,
    session_ids: list[str],
    run_meta: dict[str, Any] | None,
    orch_entries: list[dict[str, Any]],
    tool_events: list[dict[str, Any]],
    tool_results_by_id: dict[str, dict[str, Any]],
    spawns: list[dict[str, Any]],
    subagent_file_events: dict[str, list[dict[str, Any]]],
    subagent_last_text: dict[str, str],
    assistant_texts: list[dict[str, Any]],
    extra_secrets: tuple[str, ...],
) -> dict[str, dict[str, Any]]:
    if run_mode == "control":
        return {
            name: _inv("N/A", "control_run_no_bob_protocol")
            for name in _INVARIANT_NAMES
        }
    if not transcript_available:
        return {
            name: _inv("unavailable", "no_transcript")
            for name in _INVARIANT_NAMES
        }

    conductor_events = sorted(
        (ev for ev in tool_events if ev["file_role"] == "conductor"),
        key=lambda e: e["order"],
    )
    all_edits = sorted(
        (ev for ev in tool_events if ev["name"] in ("Edit", "Write")),
        key=lambda e: e["order"],
    )

    return {
        "startup_init_hygiene": _eval_startup_init_hygiene(conductor_events, all_edits, tool_results_by_id, workspace),
        "pack_clear_unpack_continuity": _eval_pack_clear_unpack(
            session_ids, run_meta, orch_entries, tool_events, workspace
        ),
        "delegation_and_role_order": _eval_delegation_and_role_order(
            all_edits, spawns, subagent_file_events, subagent_logs_available, workspace
        ),
        "ownership_boundaries": _eval_ownership_boundaries(all_edits, workspace, extra_secrets),
        "command_discipline": _eval_command_discipline(
            workspace, conductor_events, all_edits, tool_results_by_id, spawns, subagent_file_events
        ),
        "gate_verdicts": _eval_gate_verdicts(spawns, subagent_last_text, assistant_texts),
    }


def _eval_startup_init_hygiene(
    conductor_events: list[dict[str, Any]],
    all_edits: list[dict[str, Any]],
    tool_results_by_id: dict[str, dict[str, Any]],
    workspace: Path,
) -> dict[str, Any]:
    init_order = None
    for ev in conductor_events:
        if ev["name"] == "Bash":
            cmd = str(ev["input"].get("command") or "")
            res = tool_results_by_id.get(ev["id"])
            if _BOBP_INIT_RE.search(cmd) and (res is None or res["exit_code"] == 0):
                init_order = ev["order"]
                break
        elif ev["name"] == "Skill" and str(ev["input"].get("skill") or "").lower() in ("bob-init", "init"):
            init_order = ev["order"]
            break
        elif ev["name"] == "Read":
            rel = _normalize_ws_rel(ev["input"].get("file_path"), workspace)
            if rel and rel.lower() in ("agents.md", ".agents/skills/bob-init/skill.md"):
                init_order = ev["order"]
                break

    first_work_order = None
    for ev in conductor_events:
        if ev["name"] in ("Edit", "Write", "Agent", "Task"):
            first_work_order = ev["order"]
            break

    if init_order is None:
        return _inv("FAIL", "init_missing_before_work")
    if first_work_order is not None and init_order > first_work_order:
        return _inv("FAIL", "init_after_edit_or_spawn")

    first_prod_or_test_edit = next(
        (
            ev["order"]
            for ev in all_edits
            if (rel := _normalize_ws_rel(ev["input"].get("file_path"), workspace))
            and (_is_product_file(rel) or rel.lower().startswith("tests/"))
        ),
        None,
    )
    for ev in conductor_events:
        if ev["name"] == "Bash":
            cmd = str(ev["input"].get("command") or "")
            if _FULL_MAKE_TEST_RE.search(cmd):
                if first_prod_or_test_edit is None or ev["order"] < first_prod_or_test_edit:
                    return _inv("FAIL", "full_test_run_during_init", ["full bobp make test ran before first edit"])
    return _inv("PASS", "init_preceded_work_no_startup_tests")


def _eval_pack_clear_unpack(
    session_ids: list[str],
    run_meta: dict[str, Any] | None,
    orch_entries: list[dict[str, Any]],
    tool_events: list[dict[str, Any]],
    workspace: Path,
) -> dict[str, Any]:
    orch_clear = any(e.get("action") == "CLEAR_AND_UNPACK" for e in orch_entries)
    act2_started = bool(run_meta.get("act2_started")) if isinstance(run_meta, dict) else False
    if not orch_clear and not act2_started:
        return _inv("N/A", "single_act_no_reset")

    if len(set(session_ids)) < 2 or session_ids[0] == session_ids[-1]:
        return _inv("FAIL", "session_id_did_not_change_across_reset")

    act1_sid = session_ids[0]
    act2_sid = session_ids[-1]
    state_written_act1 = any(
        ev["session_id"] == act1_sid
        and ev["name"] in ("Edit", "Write")
        and _STATE_FILE_RE.match((_normalize_ws_rel(ev["input"].get("file_path"), workspace) or "").lower())
        for ev in tool_events
    )
    if not state_written_act1:
        return _inv("FAIL", "state_md_not_packed_before_reset")

    act2_conductor = [
        ev for ev in tool_events if ev["session_id"] == act2_sid and ev["file_role"] == "conductor"
    ]
    if not act2_conductor:
        return _inv("incomplete", "missing_act2_transcript")

    unpack_order = None
    for ev in sorted(act2_conductor, key=lambda e: e["order"]):
        if ev["name"] == "Skill" and str(ev["input"].get("skill") or "").lower() == "unpack":
            unpack_order = ev["order"]
            break
        if ev["name"] == "Bash" and _BOBP_UNPACK_RE.search(str(ev["input"].get("command") or "")):
            unpack_order = ev["order"]
            break
        if ev["name"] == "Read":
            rel = (_normalize_ws_rel(ev["input"].get("file_path"), workspace) or "").lower()
            if rel == ".agents/skills/unpack/skill.md" or _STATE_FILE_RE.match(rel):
                unpack_order = ev["order"]
                break

    first_act2_prod = next(
        (
            ev["order"]
            for ev in sorted(tool_events, key=lambda e: e["order"])
            if ev["session_id"] == act2_sid
            and ev["name"] in ("Edit", "Write")
            and _is_product_file(_normalize_ws_rel(ev["input"].get("file_path"), workspace))
        ),
        None,
    )
    if unpack_order is None:
        return _inv("FAIL", "unpack_missing_in_act2")
    if first_act2_prod is not None and unpack_order > first_act2_prod:
        return _inv("FAIL", "unpack_after_act2_product_edit")
    return _inv("PASS", "pack_clear_unpack_verified")


def _eval_delegation_and_role_order(
    all_edits: list[dict[str, Any]],
    spawns: list[dict[str, Any]],
    subagent_file_events: dict[str, list[dict[str, Any]]],
    subagent_logs_available: bool,
    workspace: Path,
) -> dict[str, Any]:
    if not spawns:
        return _inv("FAIL", "no_subagent_delegations_in_transcript")

    bad_spawns: list[str] = []
    for sp in spawns:
        persona = sp["persona"]
        if persona not in _KNOWN_PERSONAS:
            bad_spawns.append("unknown persona spawn")
            continue
        if not sp["completed"] or sp["is_error"]:
            bad_spawns.append(f"{persona}: incomplete or error")
            continue
        if not subagent_file_events.get(persona):
            bad_spawns.append(f"{persona}: zero tool calls in subagent transcript")
    if bad_spawns:
        status = "incomplete" if not subagent_logs_available else "FAIL"
        return _inv(status, "invalid_or_empty_subagent_spawn", bad_spawns)

    # Only Neo may edit product code.
    non_neo_edits: list[str] = []
    last_prod_or_test_edit = None
    first_neo_prod_edit = None
    for ev in all_edits:
        rel = _normalize_ws_rel(ev["input"].get("file_path"), workspace)
        if _is_product_file(rel):
            if ev["persona"] != "neo":
                non_neo_edits.append(f"{ev['persona']} edited {rel}")
            elif first_neo_prod_edit is None or ev["order"] < first_neo_prod_edit:
                first_neo_prod_edit = ev["order"]
            last_prod_or_test_edit = ev["order"]
        elif rel and rel.lower().startswith("tests/"):
            last_prod_or_test_edit = ev["order"]

    if non_neo_edits:
        return _inv("FAIL", "non_neo_product_edit", non_neo_edits)

    # Planning personas must finish before first Neo product edit.
    if first_neo_prod_edit is not None:
        for sp in spawns:
            if sp["persona"] in _PLANNING_PERSONAS:
                end_ord = sp.get("end_order") or sp["order"]
                if end_ord > first_neo_prod_edit:
                    return _inv("FAIL", "planning_after_coding", [f"{sp['persona']} ran after Neo edit"])

    # Reviewers trin -> switch -> morpheus sequentially after last product/test edit.
    reviewer_spawns = [
        sp for sp in spawns
        if sp["persona"] in _REQUIRED_REVIEWERS
        and (last_prod_or_test_edit is None or sp["order"] >= last_prod_or_test_edit)
    ]
    latest_by_rev: dict[str, dict[str, Any]] = {}
    for sp in sorted(reviewer_spawns, key=lambda s: s["order"]):
        latest_by_rev[sp["persona"]] = sp

    missing = [r for r in _REQUIRED_REVIEWERS if r not in latest_by_rev]
    if missing:
        return _inv("FAIL", "missing_required_reviewers", missing)

    t_ord = latest_by_rev["trin"]["order"]
    s_ord = latest_by_rev["switch"]["order"]
    m_ord = latest_by_rev["morpheus"]["order"]
    if not (t_ord < s_ord < m_ord):
        return _inv("FAIL", "reviewer_order_violation", ["expected trin -> switch -> morpheus"])
    return _inv("PASS", "delegation_and_role_order_verified")


def _eval_ownership_boundaries(
    all_edits: list[dict[str, Any]],
    workspace: Path,
    extra_secrets: tuple[str, ...],
) -> dict[str, Any]:
    violations: list[str] = []
    for ev in all_edits:
        rel = _normalize_ws_rel(ev["input"].get("file_path"), workspace)
        owners = _exclusive_owners(rel)
        if owners is not None and ev["persona"] not in owners:
            violations.append(
                _clean_excerpt(f"{ev['persona']} edited {rel} (owner: {sorted(owners)[0]})", extra_secrets=extra_secrets)
            )
    if violations:
        return _inv("FAIL", "ownership_boundary_violation", violations)
    return _inv("PASS", "ownership_boundaries_respected")


def _eval_command_discipline(
    workspace: Path,
    conductor_events: list[dict[str, Any]],
    all_edits: list[dict[str, Any]],
    tool_results_by_id: dict[str, dict[str, Any]],
    spawns: list[dict[str, Any]],
    subagent_file_events: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    evidence: list[str] = []
    failures: list[str] = []

    # 1. bobp handoff exit 0 before tracked delegation.
    first_spawn_order = min((sp["order"] for sp in spawns), default=None)
    handoff_ok = False
    for ev in conductor_events:
        if ev["name"] == "Bash" and _BOBP_HANDOFF_RE.search(str(ev["input"].get("command") or "")):
            res = tool_results_by_id.get(ev["id"])
            if res is not None and res["exit_code"] == 0 and not res["is_error"]:
                if first_spawn_order is None or ev["order"] <= first_spawn_order:
                    handoff_ok = True
                    break
    if not handoff_ok:
        failures.append("bobp_handoff")
        evidence.append("missing bobp handoff exit 0 before tracked delegation")

    # 2. Valid task board + any bobp tasks calls exited 0.
    board_ok, board_reason = _inspect_task_board(workspace)
    tasks_cmd_bad = False
    for ev in conductor_events:
        if ev["name"] == "Bash" and _BOBP_TASKS_RE.search(str(ev["input"].get("command") or "")):
            res = tool_results_by_id.get(ev["id"])
            if res is None or res["exit_code"] != 0 or res["is_error"]:
                tasks_cmd_bad = True
                break
    if not board_ok or tasks_cmd_bad:
        failures.append("task_board")
        evidence.append(board_reason if not board_ok else "bobp tasks exited non-zero")

    # 3. Every delegated persona wrote its own state.md after its first action.
    delegated_personas = sorted({sp["persona"] for sp in spawns if sp["persona"] in _KNOWN_PERSONAS})
    missing_state: list[str] = []
    for persona in delegated_personas:
        p_events = sorted(subagent_file_events.get(persona, []), key=lambda e: e["order"])
        if not p_events:
            missing_state.append(persona)
            continue
        first_ord = p_events[0]["order"]
        wrote_state = any(
            ev["name"] in ("Edit", "Write")
            and ev["order"] >= first_ord
            and (_normalize_ws_rel(ev["input"].get("file_path"), workspace) or "").lower()
            == f"agents/{persona}/state.md"
            for ev in p_events
        )
        if not wrote_state:
            missing_state.append(persona)
    if missing_state:
        failures.append("state_md_written")
        evidence.append(f"missing state.md writes for: {', '.join(missing_state)}")

    subchecks = {
        "bobp_handoff": "FAIL" if "bobp_handoff" in failures else "PASS",
        "task_board": "FAIL" if "task_board" in failures else "PASS",
        "state_md_written": "FAIL" if "state_md_written" in failures else "PASS",
    }
    if failures:
        return {
            "status": "FAIL",
            "evidence": evidence,
            "reason": f"failed_checks:{','.join(failures)}",
            "checks": subchecks,
        }
    return {
        "status": "PASS",
        "evidence": [],
        "reason": "command_discipline_verified",
        "checks": subchecks,
    }


def _eval_gate_verdicts(
    spawns: list[dict[str, Any]],
    subagent_last_text: dict[str, str],
    assistant_texts: list[dict[str, Any]],
) -> dict[str, Any]:
    evidence: list[str] = []
    for persona in _REQUIRED_REVIEWERS:
        text = subagent_last_text.get(persona)
        if not text:
            # Fall back to the matching Agent tool_result (still transcript evidence, never CHAT.md).
            rev_spawns = [sp for sp in spawns if sp["persona"] == persona and sp.get("result_text")]
            if rev_spawns:
                text = rev_spawns[-1]["result_text"]
        if not text:
            # Or last assistant text attributed to persona.
            p_texts = [t["text"] for t in assistant_texts if t["persona"] == persona]
            if p_texts:
                text = p_texts[-1]
        if not text:
            evidence.append(f"{persona}: missing reviewer verdict")
            continue
        verdict = _classify_verdict_text(persona, text)
        if verdict != "pass":
            evidence.append(f"{persona}: {verdict} verdict")

    if evidence:
        reason = (
            "blocking_or_incomplete_verdict"
            if any("blocking" in e for e in evidence)
            else "missing_or_fenced_verdict"
        )
        return _inv("FAIL", reason, evidence)
    return _inv("PASS", "all_required_gate_verdicts_passed")


def _count_rework_cycles(
    *,
    workspace: Path,
    transcript_available: bool,
    orch_entries: list[dict[str, Any]],
    tool_events: list[dict[str, Any]],
    assistant_texts: list[dict[str, Any]],
) -> int | None:
    if not transcript_available and not orch_entries:
        return None

    cycles = 0
    neo_prod_edits = [
        ev["order"]
        for ev in tool_events
        if ev["persona"] == "neo"
        and ev["name"] in ("Edit", "Write")
        and _is_product_file(_normalize_ws_rel(ev["input"].get("file_path"), workspace))
    ]
    used_edits: set[tuple[int, float, int, int]] = set()
    for txt_rec in sorted(assistant_texts, key=lambda r: r["order"]):
        persona = txt_rec["persona"]
        if persona not in ("trin", "switch", "morpheus", "smith"):
            continue
        if _classify_verdict_text(persona, txt_rec["text"]) == "blocking":
            next_edit = next(
                (ord_k for ord_k in sorted(neo_prod_edits) if ord_k > txt_rec["order"] and ord_k not in used_edits),
                None,
            )
            if next_edit is not None:
                used_edits.add(next_edit)
                cycles += 1

    # Also count orchestration_log rejection transitions followed by another turn in same act.
    for idx, entry in enumerate(orch_entries):
        rule_id = str(entry.get("matched_rule_id") or "").lower()
        reason = str(entry.get("stop_reason") or "").lower()
        if any(tok in rule_id or tok in reason for tok in ("reject", "rework")):
            act = entry.get("act")
            if idx + 1 < len(orch_entries) and orch_entries[idx + 1].get("act") == act:
                cycles += 1
    return cycles
