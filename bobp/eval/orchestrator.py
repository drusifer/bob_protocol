"""Expect-style reactive multi-turn orchestrator and safe Act 1/2 snapshotting.

Strictly acyclic: depends only on `bobp.eval.checks`, `bobp.tools._common`, and
stdlib (zero imports from `workspace.py` or `scenarios.py`). Accepts any object
satisfying the structural `Transport` `Protocol` (`ADR-EE-1`, `ADR-EE-2`).
"""
from __future__ import annotations

import json
import math
import os
import re
import re._parser as sre_parse  # Python 3.15 stdlib regex AST parser
import shutil
import signal
import stat
import subprocess
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol, Sequence

from bobp.eval import checks
from bobp.tools._common import (
    SafeIOError,
    is_junction,
    open_nofollow,
    printable,
    read_regular_strict,
    write_text_safely,
)

RULE_TABLE_SCHEMA_VERSION = 1
RUN_META_SCHEMA_VERSION = 2

EVAL_LOGS_DIR = "eval_logs"
ORCHESTRATION_LOG_FILE = "orchestration_log.jsonl"
RUN_META_FILE = "run_meta.json"
SNAPSHOTS_DIR = "snapshots"

ALLOWED_ACTIONS = frozenset({"REPLY", "CLEAR_AND_UNPACK", "NEXT_ACT", "STOP", "FAIL"})
ALLOWED_DEFAULT_ACTIONS = frozenset({"STOP", "FAIL"})
ALLOWED_EVENTS = frozenset({"turn_end", "permission_denied", "error", "timeout"})
ALLOWED_FIELDS = frozenset({"assistant_text", "last_message", "stop_reason", "error_text"})
ALLOWED_REGEX_FLAGS = frozenset({"i", "m"})
ALLOWED_TEMPLATE_VARS = frozenset({"ACT1_PROMPT", "ACT2_PROMPT", "RUN_ID"})

MAX_RULES_BYTES = 512 * 1024
MAX_PATTERN_LEN = 256
MAX_ALLOWED_TURNS = 100
MAX_TURN_TIMEOUT_SECONDS = 7200.0
MAX_SESSION_TIMEOUT_SECONDS = 14400.0
MATCH_HEAD_BYTES = 64 * 1024
MATCH_TAIL_BYTES = 64 * 1024

SNAPSHOT_EXCLUDES = frozenset({
    ".venv",
    "eval_logs",
    "__pycache__",
    ".git",
    ".pytest_cache",
    "build",
    "dist",
    "node_modules",
})
MAX_SNAPSHOT_FILES = 1000
MAX_SNAPSHOT_FILE_BYTES = 2 * 1024 * 1024
MAX_SNAPSHOT_TOTAL_BYTES = 16 * 1024 * 1024

_RULE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_INLINE_GROUP_RE = re.compile(r"(?<!\\)(?:\\\\)*\(\?(?:[aiLmsux-]|[(])")
_VAR_TOKEN_RE = re.compile(r"\$\$|\$([A-Za-z_][A-Za-z0-9_]*)|\$\{([^}]*)\}")
_WHEN_ALLOWED_KEYS = frozenset({"event", "field", "contains", "pattern", "flags"})
_IS_POSIX = os.name != "nt"

_MAX_UNICODE = 0x10FFFF
_REPEAT_OPS = frozenset(
    op
    for name in ("MAX_REPEAT", "MIN_REPEAT", "POSSESSIVE_REPEAT")
    if (op := getattr(sre_parse, name, None)) is not None
)
_BACKREF_OPS = frozenset(
    op
    for name in ("GROUPREF", "GROUPREF_EXISTS", "GROUPREF_IGNORE")
    if (op := getattr(sre_parse, name, None)) is not None
)


class Transport(Protocol):
    """Structural transport protocol matching `bobp.eval.workspace.Transport`."""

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
        timeout: float = 600.0,
    ) -> Any: ...

    def dry_run_argv(
        self,
        *,
        turn_index: int,
        session_id: str | None = None,
    ) -> list[str]: ...


@dataclass(frozen=True)
class CompiledRule:
    id: str
    act: int | None
    event: str
    field: str
    contains_cf: str | None
    pattern: re.Pattern[str] | None
    action: str
    reply: str | None
    reason: str


@dataclass(frozen=True)
class RuleTable:
    name: str
    max_turns: int
    turn_timeout_seconds: float
    session_timeout_seconds: float
    default_action: str
    rules: tuple[CompiledRule, ...]
    sha256: str


# ---------------------------------------------------------------------------
# Character-set interval math for AST-level ReDoS checking (Switch Check #5)
# ---------------------------------------------------------------------------

def _normalize_ranges(ranges: list[tuple[int, int]]) -> tuple[tuple[int, int], ...]:
    if not ranges:
        return ()
    ordered = sorted(ranges)
    merged: list[tuple[int, int]] = [ordered[0]]
    for lo, hi in ordered[1:]:
        prev_lo, prev_hi = merged[-1]
        if lo <= prev_hi + 1:
            merged[-1] = (prev_lo, max(prev_hi, hi))
        else:
            merged.append((lo, hi))
    return tuple(merged)


def _complement_ranges(ranges: tuple[tuple[int, int], ...]) -> tuple[tuple[int, int], ...]:
    out: list[tuple[int, int]] = []
    cur = 0
    for lo, hi in ranges:
        if cur < lo:
            out.append((cur, lo - 1))
        cur = hi + 1
    if cur <= _MAX_UNICODE:
        out.append((cur, _MAX_UNICODE))
    return tuple(out)


def _ranges_overlap(a: tuple[tuple[int, int], ...], b: tuple[tuple[int, int], ...]) -> bool:
    i = 0
    j = 0
    while i < len(a) and j < len(b):
        if a[i][1] < b[j][0]:
            i += 1
        elif b[j][1] < a[i][0]:
            j += 1
        else:
            return True
    return False


_ALL_CHARS = ((0, _MAX_UNICODE),)
_DIGIT_RANGES = ((ord("0"), ord("9")),)
_SPACE_RANGES = ((9, 13), (32, 32))
_WORD_RANGES = ((ord("0"), ord("9")), (ord("A"), ord("Z")), (ord("_"), ord("_")), (ord("a"), ord("z")))


def _fold_ascii_case(ranges: tuple[tuple[int, int], ...]) -> tuple[tuple[int, int], ...]:
    expanded = list(ranges)
    for lo, hi in ranges:
        if lo <= ord("Z") and hi >= ord("A"):
            sub_lo = max(lo, ord("A")) + 32
            sub_hi = min(hi, ord("Z")) + 32
            expanded.append((sub_lo, sub_hi))
        if lo <= ord("z") and hi >= ord("a"):
            sub_lo = max(lo, ord("a")) - 32
            sub_hi = min(hi, ord("z")) - 32
            expanded.append((sub_lo, sub_hi))
    return _normalize_ranges(expanded)


def _category_ranges(cat: Any) -> tuple[tuple[int, int], ...]:
    if cat == sre_parse.CATEGORY_DIGIT:
        return _DIGIT_RANGES
    if cat == sre_parse.CATEGORY_NOT_DIGIT:
        return _complement_ranges(_DIGIT_RANGES)
    if cat == sre_parse.CATEGORY_SPACE:
        return _SPACE_RANGES
    if cat == sre_parse.CATEGORY_NOT_SPACE:
        return _complement_ranges(_SPACE_RANGES)
    if cat == sre_parse.CATEGORY_WORD:
        return _WORD_RANGES
    if cat == sre_parse.CATEGORY_NOT_WORD:
        return _complement_ranges(_WORD_RANGES)
    return _ALL_CHARS


def _in_ranges(items: list[Any], ignore_case: bool) -> tuple[tuple[int, int], ...]:
    negated = False
    raw: list[tuple[int, int]] = []
    for op, av in items:
        if op == sre_parse.NEGATE:
            negated = True
        elif op == sre_parse.LITERAL:
            raw.append((av, av))
        elif op == sre_parse.RANGE:
            raw.append((av[0], av[1]))
        elif op == sre_parse.CATEGORY:
            raw.extend(_category_ranges(av))
        else:
            raw.append((0, _MAX_UNICODE))
    norm = _normalize_ranges(raw)
    if ignore_case:
        norm = _fold_ascii_case(norm)
    return _complement_ranges(norm) if negated else norm


def _first_charset(sub: Any, ignore_case: bool) -> tuple[tuple[tuple[int, int], ...], bool]:
    """Return `(first_char_ranges, is_nullable)` for a parsed regex subpattern."""
    chars: list[tuple[int, int]] = []
    nullable = True
    for op, av in sub:
        if op == sre_parse.AT:
            continue
        if op == sre_parse.LITERAL:
            r = ((av, av),)
            chars.extend(_fold_ascii_case(r) if ignore_case else r)
            nullable = False
            break
        if op == sre_parse.NOT_LITERAL:
            r = ((av, av),)
            chars.extend(_complement_ranges(_fold_ascii_case(r) if ignore_case else r))
            nullable = False
            break
        if op == sre_parse.ANY:
            chars.extend(_ALL_CHARS)
            nullable = False
            break
        if op == sre_parse.IN:
            chars.extend(_in_ranges(av, ignore_case))
            nullable = False
            break
        if op == sre_parse.CATEGORY:
            chars.extend(_category_ranges(av))
            nullable = False
            break
        if op == sre_parse.SUBPATTERN:
            sub_cs, sub_null = _first_charset(av[3], ignore_case)
            chars.extend(sub_cs)
            if not sub_null:
                nullable = False
                break
        elif op == sre_parse.BRANCH:
            any_null = False
            for branch in av[1]:
                b_cs, b_null = _first_charset(branch, ignore_case)
                chars.extend(b_cs)
                if b_null:
                    any_null = True
            if not any_null:
                nullable = False
                break
        elif op in _REPEAT_OPS:
            min_c, _max_c, body = av
            b_cs, b_null = _first_charset(body, ignore_case)
            chars.extend(b_cs)
            if min_c > 0 and not b_null:
                nullable = False
                break
        elif op in (sre_parse.ASSERT, sre_parse.ASSERT_NOT):
            continue
        else:
            chars.extend(_ALL_CHARS)
            nullable = False
            break
    return _normalize_ranges(chars), nullable


def _is_any_or_negated_class(body: Any) -> bool:
    for op, av in body:
        if op in (sre_parse.ANY, sre_parse.NOT_LITERAL):
            return True
        if op == sre_parse.IN and av and av[0][0] == sre_parse.NEGATE:
            return True
        if op == sre_parse.SUBPATTERN and _is_any_or_negated_class(av[3]):
            return True
    return False


def _has_overlapping_branch_in_repeat(
    body: Any,
    ignore_case: bool,
    rule_id: str | None,
    *,
    check_in_overlap: bool = False,
) -> None:
    for op, av in body:
        if op == sre_parse.SUBPATTERN:
            _has_overlapping_branch_in_repeat(
                av[3], ignore_case, rule_id, check_in_overlap=check_in_overlap
            )
        elif op == sre_parse.BRANCH:
            seen: list[tuple[tuple[int, int], ...]] = []
            for branch in av[1]:
                b_cs, b_null = _first_charset(branch, ignore_case)
                if b_null:
                    raise _rule_error(rule_id, "nullable alternation branch inside repeat (ReDoS risk).")
                for prev in seen:
                    if _ranges_overlap(prev, b_cs):
                        raise _rule_error(rule_id, "overlapping alternation inside repeat (ReDoS risk).")
                seen.append(b_cs)
        elif check_in_overlap and op == sre_parse.IN and av and av[0][0] != sre_parse.NEGATE:
            # Python's re._parser folds single-char alternations like `(\w|\d)` and `(?i)(a|A)` into IN.
            seen_items: list[tuple[tuple[int, int], ...]] = []
            for iop, iav in av:
                if iop == sre_parse.LITERAL:
                    rng = ((iav, iav),)
                    if ignore_case:
                        rng = _fold_ascii_case(rng)
                elif iop == sre_parse.RANGE:
                    rng = ((iav[0], iav[1]),)
                    if ignore_case:
                        rng = _fold_ascii_case(rng)
                elif iop == sre_parse.CATEGORY:
                    rng = _category_ranges(iav)
                else:
                    continue
                for prev in seen_items:
                    if _ranges_overlap(prev, rng):
                        raise _rule_error(rule_id, "overlapping alternation/class inside repeat (ReDoS risk).")
                seen_items.append(rng)


def _rule_error(rule_id: str | None, message: str) -> checks.EvalError:
    prefix = f"Rule {printable(rule_id)!r}: " if rule_id else ""
    return checks.EvalError(f"{prefix}{message}", exit_code=2)


def _contains_maxrepeat(sub: Any) -> bool:
    for op, av in sub:
        if op in _REPEAT_OPS:
            if av[1] == sre_parse.MAXREPEAT or _contains_maxrepeat(av[2]):
                return True
        elif op == sre_parse.SUBPATTERN:
            if _contains_maxrepeat(av[3]):
                return True
        elif op == sre_parse.BRANCH:
            if any(_contains_maxrepeat(branch) for branch in av[1]):
                return True
    return False


def _check_ast_redos(
    sub: Any,
    *,
    ignore_case: bool,
    in_repeat: bool,
    is_top_level: bool,
    check_in_overlap: bool,
    rule_id: str | None,
) -> None:
    open_quantified: list[tuple[tuple[int, int], ...]] = []
    at_start = False
    anchored_start = False
    seen_mandatory_prefix = False

    for idx, (op, av) in enumerate(sub):
        if op in _BACKREF_OPS:
            raise _rule_error(rule_id, "backreferences and conditionals are disallowed in patterns.")

        if op in (sre_parse.ASSERT, sre_parse.ASSERT_NOT):
            lo, hi = av[1].getwidth()
            if lo != hi:
                raise _rule_error(rule_id, "variable-width lookarounds are disallowed in patterns.")
            _check_ast_redos(
                av[1],
                ignore_case=ignore_case,
                in_repeat=in_repeat,
                is_top_level=False,
                check_in_overlap=check_in_overlap,
                rule_id=rule_id,
            )
            continue

        if op == sre_parse.AT:
            if av in (sre_parse.AT_BEGINNING, sre_parse.AT_BEGINNING_STRING):
                if idx == 0 and is_top_level:
                    at_start = True
                    anchored_start = True
            continue

        if op in _REPEAT_OPS:
            min_c, max_c, body = av
            if max_c > 1 and in_repeat:
                raise _rule_error(rule_id, "nested quantifiers are disallowed (ReDoS risk).")
            if min_c == 0 and _contains_maxrepeat(body):
                raise _rule_error(
                    rule_id,
                    "optional wrapper around unbounded repeat is disallowed (ReDoS risk).",
                )
            if is_top_level and not anchored_start and not seen_mandatory_prefix:
                if max_c == sre_parse.MAXREPEAT or _contains_maxrepeat(body):
                    raise _rule_error(
                        rule_id,
                        "unanchored leading unbounded repeat is disallowed (ReDoS risk).",
                    )
            if max_c > 1:
                _has_overlapping_branch_in_repeat(
                    body, ignore_case, rule_id, check_in_overlap=check_in_overlap
                )
            if max_c == sre_parse.MAXREPEAT and _is_any_or_negated_class(body):
                # Reject unanchored `.*`, `.+`, `[^\n]*`, `[^\n]+` (and any second `.*` after start).
                if not (is_top_level and at_start and idx == 1):
                    raise _rule_error(rule_id, "unanchored wildcard/negated repeat is disallowed (ReDoS risk).")
            _check_ast_redos(
                body,
                ignore_case=ignore_case,
                in_repeat=(in_repeat or max_c > 1),
                is_top_level=False,
                check_in_overlap=check_in_overlap,
                rule_id=rule_id,
            )
            cs, body_null = _first_charset(body, ignore_case)
            if max_c > 1:
                for prev_cs in open_quantified:
                    if _ranges_overlap(prev_cs, cs):
                        raise _rule_error(rule_id, "adjacent compatible quantifiers are disallowed (ReDoS risk).")
                if min_c == 0 or body_null:
                    open_quantified.append(cs)
                else:
                    open_quantified = [cs]
            elif min_c == 0 or body_null:
                open_quantified.append(cs)
            else:
                open_quantified.clear()
            if min_c > 0 and not body_null:
                seen_mandatory_prefix = True
            at_start = False
            continue

        if op == sre_parse.BRANCH:
            for branch in av[1]:
                _check_ast_redos(
                    branch,
                    ignore_case=ignore_case,
                    in_repeat=in_repeat,
                    is_top_level=is_top_level and idx == 0,
                    check_in_overlap=check_in_overlap,
                    rule_id=rule_id,
                )
            open_quantified.clear()
            at_start = False
            seen_mandatory_prefix = True
            continue

        if op == sre_parse.SUBPATTERN:
            body = av[3]
            _check_ast_redos(
                body,
                ignore_case=ignore_case,
                in_repeat=in_repeat,
                is_top_level=is_top_level and len(sub) == 1,
                check_in_overlap=check_in_overlap,
                rule_id=rule_id,
            )
            cs, body_null = _first_charset(body, ignore_case)
            if body_null:
                open_quantified.append(cs)
            else:
                open_quantified.clear()
                seen_mandatory_prefix = True
            at_start = False
            continue

        # Mandatory single-character matcher clears adjacent-quantifier chain.
        open_quantified.clear()
        at_start = False
        seen_mandatory_prefix = True


def validate_regex_pattern(
    pattern: str,
    flags: Sequence[str] = (),
    *,
    rule_id: str | None = None,
) -> re.Pattern[str]:
    """Compile `pattern` after enforcing strict AST-level ReDoS and flag allowlist checks."""
    if not isinstance(pattern, str) or not pattern:
        raise _rule_error(rule_id, "pattern must be a non-empty string.")
    if len(pattern) > MAX_PATTERN_LEN:
        raise _rule_error(rule_id, f"pattern exceeds {MAX_PATTERN_LEN} character limit.")
    if _INLINE_GROUP_RE.search(pattern):
        raise _rule_error(rule_id, "inline flag overrides and conditional groups are disallowed.")

    if not isinstance(flags, (list, tuple)) or not all(isinstance(f, str) for f in flags):
        raise _rule_error(rule_id, "flags must be a list of strings.")
    flag_bits = 0
    ignore_case = False
    for fl in flags:
        if fl not in ALLOWED_REGEX_FLAGS:
            raise _rule_error(
                rule_id,
                f"disallowed regex flag {printable(fl)!r} (allowed: {', '.join(sorted(ALLOWED_REGEX_FLAGS))}).",
            )
        if fl == "i":
            flag_bits |= re.IGNORECASE
            ignore_case = True
        elif fl == "m":
            flag_bits |= re.MULTILINE

    try:
        parsed = sre_parse.parse(pattern, flags=flag_bits)
    except re.error as exc:
        raise _rule_error(rule_id, f"invalid regex pattern: {printable(str(exc))}") from exc

    _check_ast_redos(
        parsed,
        ignore_case=ignore_case,
        in_repeat=False,
        is_top_level=True,
        check_in_overlap=("|" in pattern),
        rule_id=rule_id,
    )
    try:
        return re.compile(pattern, flag_bits)
    except re.error as exc:
        raise _rule_error(rule_id, f"failed to compile regex: {printable(str(exc))}") from exc


# ---------------------------------------------------------------------------
# Template validation & single-pass `$VAR` expansion (`G2-P5`)
# ---------------------------------------------------------------------------

def validate_reply_template(template: str, *, rule_id: str | None = None) -> str:
    if not isinstance(template, str) or not template:
        raise _rule_error(rule_id, "reply must be a non-empty string.")
    for match in _VAR_TOKEN_RE.finditer(template):
        if match.group(0) == "$$":
            continue
        braced = match.group(2)
        if braced is not None:
            raise _rule_error(
                rule_id,
                f"braced template variable ${{{printable(braced)}}} is disallowed; "
                f"use {', '.join(sorted('$' + v for v in ALLOWED_TEMPLATE_VARS))}.",
            )
        var_name = match.group(1)
        if var_name not in ALLOWED_TEMPLATE_VARS:
            raise _rule_error(
                rule_id,
                f"unknown template variable ${printable(var_name)} "
                f"(allowed: {', '.join(sorted('$' + v for v in ALLOWED_TEMPLATE_VARS))}).",
            )
    return template


def expand_reply_template(template: str, variables: dict[str, str]) -> str:
    """Expand allowlisted `$VAR` tokens in a single pass (no recursive expansion)."""
    def _replace(match: re.Match[str]) -> str:
        if match.group(0) == "$$":
            return "$"
        var_name = match.group(1)
        if var_name is None or var_name not in ALLOWED_TEMPLATE_VARS:
            raise checks.EvalError(f"Unknown template variable in reply: {printable(match.group(0))}", exit_code=2)
        return str(variables.get(var_name, ""))

    return _VAR_TOKEN_RE.sub(_replace, template)


# ---------------------------------------------------------------------------
# Rule-table loading & validation
# ---------------------------------------------------------------------------

def _validate_positive_int(val: Any, name: str, limit: int) -> int:
    if isinstance(val, bool) or not isinstance(val, int) or val <= 0 or val > limit:
        raise checks.EvalError(f"Rule table {name} must be an integer in 1..{limit}.", exit_code=2)
    return val


def _validate_positive_float(val: Any, name: str, limit: float) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise checks.EvalError(f"Rule table {name} must be a positive number.", exit_code=2)
    num = float(val)
    if not math.isfinite(num) or num <= 0 or num > limit:
        raise checks.EvalError(f"Rule table {name} must be > 0 and <= {limit:g}.", exit_code=2)
    return num


def validate_rule_table(raw: Any) -> RuleTable:
    """Strictly validate a parsed rule-table JSON dict and compile its rules."""
    if not isinstance(raw, dict):
        raise checks.EvalError("Rule table must be a JSON object.", exit_code=2)
    ver = raw.get("schema_version")
    if isinstance(ver, bool) or ver != RULE_TABLE_SCHEMA_VERSION:
        raise checks.EvalError(
            f"Unsupported rule table schema_version {printable(str(ver))!r} "
            f"(expected {RULE_TABLE_SCHEMA_VERSION}).",
            exit_code=2,
        )
    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        raise checks.EvalError("Rule table requires a non-empty string 'name'.", exit_code=2)

    max_turns = _validate_positive_int(raw.get("max_turns"), "max_turns", MAX_ALLOWED_TURNS)
    turn_timeout = _validate_positive_float(
        raw.get("turn_timeout_seconds"), "turn_timeout_seconds", MAX_TURN_TIMEOUT_SECONDS
    )
    session_timeout = _validate_positive_float(
        raw.get("session_timeout_seconds"), "session_timeout_seconds", MAX_SESSION_TIMEOUT_SECONDS
    )
    default_action = raw.get("default_action", "STOP")
    if default_action not in ALLOWED_DEFAULT_ACTIONS:
        raise checks.EvalError(
            f"Invalid default_action {printable(str(default_action))!r} "
            f"(allowed: {', '.join(sorted(ALLOWED_DEFAULT_ACTIONS))}).",
            exit_code=2,
        )

    raw_rules = raw.get("rules")
    if not isinstance(raw_rules, list):
        raise checks.EvalError("Rule table 'rules' must be a JSON array.", exit_code=2)

    compiled: list[CompiledRule] = []
    seen_ids: set[str] = set()
    for idx, item in enumerate(raw_rules):
        if not isinstance(item, dict):
            raise checks.EvalError(f"Rule at index {idx} must be a JSON object.", exit_code=2)
        rid = item.get("id")
        if not isinstance(rid, str) or not _RULE_ID_RE.fullmatch(rid):
            raise checks.EvalError(f"Rule at index {idx} has invalid 'id': {printable(str(rid))!r}.", exit_code=2)
        if rid in seen_ids:
            raise _rule_error(rid, "duplicate rule id.")
        seen_ids.add(rid)

        act = item.get("act")
        if act is not None and (isinstance(act, bool) or act not in (1, 2)):
            raise _rule_error(rid, "'act' must be null, 1, or 2.")

        when = item.get("when")
        if not isinstance(when, dict):
            raise _rule_error(rid, "'when' must be a JSON object.")
        unknown_when = set(when) - _WHEN_ALLOWED_KEYS
        if unknown_when:
            raise _rule_error(rid, f"unknown 'when' keys: {', '.join(sorted(printable(k) for k in unknown_when))}.")
        event = when.get("event")
        if event not in ALLOWED_EVENTS:
            raise _rule_error(rid, f"unknown event {printable(str(event))!r}.")
        field = when.get("field", "assistant_text")
        if field not in ALLOWED_FIELDS:
            raise _rule_error(rid, f"unknown field {printable(str(field))!r}.")

        has_contains = "contains" in when and when["contains"] is not None
        has_pattern = "pattern" in when and when["pattern"] is not None
        if has_contains and has_pattern:
            raise _rule_error(rid, "specify at most one of 'contains' or 'pattern'.")

        contains_cf: str | None = None
        compiled_pat: re.Pattern[str] | None = None
        if has_contains:
            c_val = when["contains"]
            if not isinstance(c_val, str) or not c_val:
                raise _rule_error(rid, "'contains' must be a non-empty string.")
            contains_cf = c_val.casefold()
        if has_pattern:
            p_flags = when.get("flags", [])
            compiled_pat = validate_regex_pattern(when["pattern"], p_flags, rule_id=rid)
        elif "flags" in when and when["flags"] is not None:
            raise _rule_error(rid, "'flags' requires 'pattern'.")

        action = item.get("action")
        if action not in ALLOWED_ACTIONS:
            raise _rule_error(rid, f"unknown action {printable(str(action))!r}.")

        reply = item.get("reply")
        if action in ("REPLY", "CLEAR_AND_UNPACK", "NEXT_ACT"):
            reply = validate_reply_template(reply, rule_id=rid)
        elif reply is not None:
            if not isinstance(reply, str):
                raise _rule_error(rid, "'reply' must be a string.")
            validate_reply_template(reply, rule_id=rid)

        reason = item.get("reason")
        if reason is None:
            reason = rid
        elif not isinstance(reason, str) or not reason.strip():
            raise _rule_error(rid, "'reason' must be a non-empty string.")

        compiled.append(CompiledRule(
            id=rid,
            act=act,
            event=event,
            field=field,
            contains_cf=contains_cf,
            pattern=compiled_pat,
            action=action,
            reply=reply,
            reason=reason,
        ))

    return RuleTable(
        name=name.strip(),
        max_turns=max_turns,
        turn_timeout_seconds=turn_timeout,
        session_timeout_seconds=session_timeout,
        default_action=default_action,
        rules=tuple(compiled),
        sha256=checks.sha256_text(checks.canonical_json(raw)),
    )


def load_rule_table(
    path: Path,
    *,
    max_turns_override: int | None = None,
    turn_timeout_override: float | None = None,
    session_timeout_override: float | None = None,
) -> RuleTable:
    if any(p == ".." for p in path.parts):
        raise checks.EvalError(f"Refusing path containing '..': {printable(str(path))}", exit_code=2)
    checks.validate_path_chain(path.parent, must_exist=True, purpose="read rule table")
    try:
        raw_text = read_regular_strict(path.parent, path.name, MAX_RULES_BYTES, error_cls=SafeIOError)
    except SafeIOError as exc:
        raise checks.EvalError(str(exc), exit_code=2) from exc
    if raw_text is None:
        raise checks.EvalError(f"Rule table does not exist: {printable(str(path))}", exit_code=2)
    data = checks.load_json_strict(raw_text, source=path.name)
    table = validate_rule_table(data)
    if (
        max_turns_override is not None
        or turn_timeout_override is not None
        or session_timeout_override is not None
    ):
        eff_turns = (
            _validate_positive_int(max_turns_override, "max_turns", MAX_ALLOWED_TURNS)
            if max_turns_override is not None
            else table.max_turns
        )
        eff_turn_to = (
            _validate_positive_float(turn_timeout_override, "turn_timeout_seconds", MAX_TURN_TIMEOUT_SECONDS)
            if turn_timeout_override is not None
            else table.turn_timeout_seconds
        )
        eff_sess_to = (
            _validate_positive_float(session_timeout_override, "session_timeout_seconds", MAX_SESSION_TIMEOUT_SECONDS)
            if session_timeout_override is not None
            else table.session_timeout_seconds
        )
        return RuleTable(
            name=table.name,
            max_turns=eff_turns,
            turn_timeout_seconds=eff_turn_to,
            session_timeout_seconds=eff_sess_to,
            default_action=table.default_action,
            rules=table.rules,
            sha256=table.sha256,
        )
    return table


# ---------------------------------------------------------------------------
# Matching window & process cleanup
# ---------------------------------------------------------------------------

def _head_utf8(data: bytes, limit: int) -> str:
    return data[:limit].decode("utf-8", errors="ignore")


def _tail_utf8(data: bytes, limit: int) -> str:
    return data[-limit:].decode("utf-8", errors="ignore")


def window_text(
    text: str,
    *,
    head_bytes: int = MATCH_HEAD_BYTES,
    tail_bytes: int = MATCH_TAIL_BYTES,
) -> str:
    """Return a bounded 64+64 KiB head+tail window so end markers are never lost."""
    raw = text.encode("utf-8", errors="replace")
    if len(raw) <= head_bytes + tail_bytes:
        return text
    return _head_utf8(raw, head_bytes) + "\n" + _tail_utf8(raw, tail_bytes)


def terminate_process_group(proc: subprocess.Popen[bytes], started_new_session: bool) -> None:
    """Terminate a child process group (`SIGKILL` on POSIX, `.kill()` on Windows)."""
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


# ---------------------------------------------------------------------------
# Symlink/junction-safe capped Act 1 / Act 2 snapshotting (Switch Check #4)
# ---------------------------------------------------------------------------

def _mkdir_private(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    if _IS_POSIX:
        os.chmod(path, 0o700)


def _copy_regular_nofollow(src: Path, dst: Path, *, max_bytes: int) -> int:
    read_flags = (
        os.O_RDONLY
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
    )
    in_fd = open_nofollow(src, read_flags)
    try:
        st = os.fstat(in_fd)
        if not stat.S_ISREG(st.st_mode):
            raise checks.EvalError(f"Non-regular file skipped: {printable(str(src))}", exit_code=1)
        chunks: list[bytes] = []
        total = 0
        limit = max_bytes + 1
        while total < limit:
            chunk = os.read(in_fd, min(65536, limit - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        if total > max_bytes:
            raise checks.EvalError(
                f"Snapshot file exceeds {max_bytes} byte cap: {printable(src.name)}",
                exit_code=1,
            )
        payload = b"".join(chunks)
    finally:
        os.close(in_fd)

    _mkdir_private(dst.parent)
    write_flags = (
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
    )
    mode = 0o600 if _IS_POSIX else 0o666
    out_fd = open_nofollow(dst, write_flags, mode)
    try:
        if _IS_POSIX and hasattr(os, "fchmod"):
            os.fchmod(out_fd, 0o600)
        with os.fdopen(out_fd, "wb") as handle:
            handle.write(payload)
    except BaseException:
        try:
            os.unlink(dst)
        except OSError:
            pass
        raise
    return len(payload)


def snapshot_workspace(workspace: Path, snapshot_dir: Path) -> dict[str, Any]:
    """Copy product files safely into `snapshot_dir`, skipping symlinks/junctions/excludes."""
    checks.validate_path_chain(workspace, must_exist=True, purpose="snapshot eval workspace")
    checks.validate_path_chain(snapshot_dir, must_exist=False, purpose="write workspace snapshot")
    if snapshot_dir.exists():
        shutil.rmtree(snapshot_dir)
    _mkdir_private(snapshot_dir)

    copied = 0
    total_bytes = 0
    skipped: list[dict[str, str]] = []

    for dirpath, dirnames, filenames in os.walk(workspace, followlinks=False):
        dp = Path(dirpath)
        kept_dirs: list[str] = []
        for dname in sorted(dirnames):
            cand = dp / dname
            if dname in SNAPSHOT_EXCLUDES:
                continue
            if cand.is_symlink() or is_junction(cand):
                skipped.append({"path": printable(cand.relative_to(workspace).as_posix()), "reason": "symlink_or_junction"})
                continue
            kept_dirs.append(dname)
        dirnames[:] = kept_dirs

        for fname in sorted(filenames):
            fpath = dp / fname
            rel = fpath.relative_to(workspace)
            try:
                st = os.lstat(fpath)
            except OSError as exc:
                skipped.append({"path": printable(rel.as_posix()), "reason": f"lstat_failed:{type(exc).__name__}"})
                continue
            if stat.S_ISLNK(st.st_mode) or is_junction(fpath):
                skipped.append({"path": printable(rel.as_posix()), "reason": "symlink_or_junction"})
                continue
            if not stat.S_ISREG(st.st_mode):
                skipped.append({"path": printable(rel.as_posix()), "reason": "non_regular"})
                continue
            copied += 1
            if copied > MAX_SNAPSHOT_FILES:
                raise checks.EvalError(
                    f"Workspace snapshot exceeded {MAX_SNAPSHOT_FILES} file cap.",
                    exit_code=1,
                )
            remaining = MAX_SNAPSHOT_TOTAL_BYTES - total_bytes
            if remaining < 0:
                raise checks.EvalError(
                    f"Workspace snapshot exceeded {MAX_SNAPSHOT_TOTAL_BYTES} byte cap.",
                    exit_code=1,
                )
            n_bytes = _copy_regular_nofollow(
                fpath,
                snapshot_dir / rel,
                max_bytes=min(MAX_SNAPSHOT_FILE_BYTES, remaining),
            )
            total_bytes += n_bytes

    return {
        "snapshot_dir": str(snapshot_dir.resolve()),
        "files_copied": copied,
        "total_bytes": total_bytes,
        "skipped": skipped,
    }


# ---------------------------------------------------------------------------
# Orchestration loop & 0o600 JSONL trace
# ---------------------------------------------------------------------------

def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _field_value(result: Any, field: str) -> str:
    if field == "assistant_text":
        val = getattr(result, "assistant_text", "")
    elif field == "last_message":
        val = getattr(result, "assistant_text", "")
    elif field == "stop_reason":
        val = getattr(result, "stop_reason", "")
    elif field == "error_text":
        val = getattr(result, "raw_stdout", "")
    else:
        val = ""
    return val if isinstance(val, str) else ""


def _match_rule(table: RuleTable, act: int, event: str, result: Any) -> CompiledRule | None:
    cache: dict[str, str] = {}
    for rule in table.rules:
        if rule.act is not None and rule.act != act:
            continue
        if rule.event != event:
            continue
        if rule.contains_cf is None and rule.pattern is None:
            return rule
        text = cache.get(rule.field)
        if text is None:
            text = window_text(_field_value(result, rule.field))
            cache[rule.field] = text
        if rule.contains_cf is not None and rule.contains_cf in text.casefold():
            return rule
        if rule.pattern is not None and rule.pattern.search(text):
            return rule
    return None


def _open_private_log(path: Path):
    flags = (
        os.O_WRONLY
        | os.O_CREAT
        | os.O_TRUNC
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
    )
    fd = open_nofollow(path, flags, 0o600 if _IS_POSIX else 0o666)
    if _IS_POSIX and hasattr(os, "fchmod"):
        os.fchmod(fd, 0o600)
    return os.fdopen(fd, "w", encoding="utf-8", newline="\n")


def run_session(
    *,
    workspace: Path,
    transport: Transport,
    rule_table: RuleTable,
    act1_prompt: str,
    act2_prompt: str | None = None,
    run_id: str | None = None,
) -> dict[str, Any]:
    """Drive a bounded multi-turn evaluation session and write `orchestration_log.jsonl` + `run_meta.json`."""
    checks.validate_path_chain(workspace, must_exist=True, purpose="orchestrate eval session")
    ws = workspace.resolve()
    logs_dir = ws / EVAL_LOGS_DIR
    _mkdir_private(logs_dir)
    snapshots_root = logs_dir / SNAPSHOTS_DIR
    orch_log_path = logs_dir / ORCHESTRATION_LOG_FILE
    private_mode = 0o600 if _IS_POSIX else None

    eff_run_id = run_id or ws.name
    variables = {
        "RUN_ID": eff_run_id,
        "ACT1_PROMPT": act1_prompt,
        "ACT2_PROMPT": act2_prompt or "",
    }

    started_at = _now_iso()
    t_start = time.monotonic()
    act1_start = t_start
    act1_elapsed: float | None = None
    transition_elapsed: float | None = None
    act2_start: float | None = None
    act2_elapsed: float | None = None

    act = 1
    session_id: str | None = None
    session_ids_seen: list[str] = []
    current_prompt = act1_prompt
    turns_executed = 0
    act1_completed = False
    act2_started = False
    act2_completed = False
    status = "incomplete"
    stop_reason = "uninitialized"
    snap_act1: dict[str, Any] | None = None
    snap_act2: dict[str, Any] | None = None

    with _open_private_log(orch_log_path) as log_fh:
        for turn_index in range(1, rule_table.max_turns + 1):
            remaining_session = rule_table.session_timeout_seconds - (time.monotonic() - t_start)
            if remaining_session <= 0:
                status = "timed_out"
                stop_reason = "session_timeout"
                break

            eff_timeout = min(rule_table.turn_timeout_seconds, remaining_session)
            result = transport.start_turn(
                current_prompt,
                turn_index=turn_index,
                session_id=session_id,
                timeout=eff_timeout,
            )
            turns_executed = turn_index

            new_sid = getattr(result, "session_id", None)
            if isinstance(new_sid, str) and new_sid:
                session_id = new_sid
                if new_sid not in session_ids_seen:
                    session_ids_seen.append(new_sid)

            denials = getattr(result, "permission_denials", []) or []
            if getattr(result, "timed_out", False):
                event = "timeout"
            elif getattr(result, "exit_code", 0) != 0:
                event = "error"
            elif denials:
                event = "permission_denied"
            else:
                event = "turn_end"

            matched = _match_rule(table=rule_table, act=act, event=event, result=result)
            reply_text: str | None = None
            if matched is None:
                if event == "timeout":
                    action = "STOP"
                    status = "timed_out"
                    stop_reason = "turn_timeout"
                elif event == "error":
                    action = "FAIL"
                    status = "error"
                    stop_reason = "harness_error"
                else:
                    action = rule_table.default_action
                    status = "completed" if action == "STOP" else "blocked"
                    stop_reason = "default_stop" if action == "STOP" else "default_fail"
                matched_id = None
            else:
                matched_id = matched.id
                action = matched.action
                stop_reason = matched.reason
                if action in ("REPLY", "CLEAR_AND_UNPACK", "NEXT_ACT") and matched.reply is not None:
                    reply_text = expand_reply_template(matched.reply, variables)

            entry = {
                "turn_index": turn_index,
                "act": act,
                "session_id_hash": checks.sha256_text(session_id) if session_id else None,
                "event": event,
                "matched_rule_id": matched_id,
                "action": action,
                "reply_sha256": checks.sha256_text(reply_text) if reply_text is not None else None,
                "stop_reason": stop_reason,
                "permission_denials_count": len(denials),
                "monotonic_s": round(max(0.0, time.monotonic() - t_start), 4),
                "elapsed_turn_s": float(getattr(result, "elapsed_seconds", 0.0)),
            }
            log_fh.write(checks.canonical_json(entry) + "\n")
            log_fh.flush()

            if action == "FAIL":
                if matched is not None:
                    status = "blocked"
                break
            if action == "STOP":
                if matched is not None:
                    status = "completed"
                    if act == 1:
                        act1_completed = True
                    else:
                        act2_completed = True
                break
            if action == "REPLY":
                assert reply_text is not None
                current_prompt = reply_text
                continue
            if action in ("NEXT_ACT", "CLEAR_AND_UNPACK"):
                if act == 1:
                    t_trans_start = time.monotonic()
                    act1_elapsed = round(max(0.0, t_trans_start - act1_start), 4)
                    act1_completed = True
                    snap_act1 = snapshot_workspace(ws, snapshots_root / "act1")
                    act = 2
                    act2_started = True
                    if action == "CLEAR_AND_UNPACK":
                        session_id = None
                    act2_start = time.monotonic()
                    transition_elapsed = round(max(0.0, act2_start - t_trans_start), 4)
                elif action == "CLEAR_AND_UNPACK":
                    session_id = None
                assert reply_text is not None
                current_prompt = reply_text
                continue
        else:
            status = "incomplete"
            stop_reason = "max_turns_exceeded"

    t_end = time.monotonic()
    total_elapsed = round(max(0.0, t_end - t_start), 4)
    if act1_elapsed is None:
        act1_elapsed = total_elapsed
    if act2_started and act2_start is not None:
        act2_elapsed = round(max(0.0, t_end - act2_start), 4)
        snap_act2 = snapshot_workspace(ws, snapshots_root / "act2")
    elif snap_act1 is None and status == "completed":
        snap_act1 = snapshot_workspace(ws, snapshots_root / "act1")

    run_meta: dict[str, Any] = {
        "schema_version": RUN_META_SCHEMA_VERSION,
        "run_id": eff_run_id,
        "harness": transport.harness,
        "execution_kind": transport.execution_kind,
        "elevated_permissions": bool(transport.elevated_permissions),
        "codex_resume_sandbox": transport.codex_resume_sandbox,
        "rule_table_name": rule_table.name,
        "rule_table_sha256": rule_table.sha256,
        "status": status,
        "stop_reason": stop_reason,
        "turns_executed": turns_executed,
        "act1_completed": act1_completed,
        "act2_started": act2_started,
        "act2_completed": act2_completed,
        "session_ids": session_ids_seen,
        "elapsed_seconds": total_elapsed,
        "act1_elapsed_seconds": act1_elapsed,
        "transition_elapsed_seconds": transition_elapsed,
        "act2_elapsed_seconds": act2_elapsed,
        "clock": "monotonic",
        "snapshots": {
            "act1": snap_act1,
            "act2": snap_act2,
        },
        "orchestration_log": f"{EVAL_LOGS_DIR}/{ORCHESTRATION_LOG_FILE}",
        "started_at": started_at,
        "completed_at": _now_iso(),
    }
    write_text_safely(
        logs_dir / RUN_META_FILE,
        checks.canonical_json(run_meta) + "\n",
        mode=private_mode,
    )
    return run_meta
