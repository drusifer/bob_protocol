#!/usr/bin/env python3
"""
trace_annotate.py — Annotated tool-use extractor for Claude Code JSONL sessions.

Usage:
    python agents/tools/trace_annotate.py [--date YYYY-MM-DD] [--out FILE]
                                           [--format html|md] [--rules FILE]
                                           [--project DIR]

Defaults:
    --date      yesterday
    --out       agents/trin/judge_tool_trace.html  (or .md if --format md)
    --format    html
    --rules     agents/tools/trace_rules.json   (auto-loaded if present)
    --project   auto-detected from CWD

Anti-patterns detected:
    AP-SKILL-RELOAD       Same Skill invoked more than once in a session
    AP-MAKE-BYPASS        Bash runs pytest/ruff/python/.venv directly instead of make
    AP-MAKE-PIPE          Bash pipes make output (violates make skill rule)
    AP-DUP-READ           Same file Read 3+ times in one session
    AP-RAW-VENV           Bash calls .venv/bin/<tool> directly
    AP-SHELL-REWRITE      Bash mutates files via sed -i / perl -pi / awk / redirects / heredocs
    AP-PERMISSION-DENIAL  Harness denied a tool call via permission rules
"""

import argparse
import json
import os
import posixpath
import re
import stat
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

from jinja2 import Environment
from markupsafe import Markup

try:
    from ._common import is_junction, open_nofollow, printable, write_text_safely
except ImportError:
    from _common import is_junction, open_nofollow, printable, write_text_safely


# ---------------------------------------------------------------------------
# Built-in rules & safety limits
# ---------------------------------------------------------------------------

MAX_RULES_BYTES = 256 * 1024
MAX_SESSION_BYTES = 16 * 1024 * 1024
MAX_BASH_CMD_LEN = 128 * 1024
MAX_REDACT_INPUT_LEN = 16 * 1024
MAX_REDACT_RAW_LEN = 256 * 1024
_REDACT_OVERLAP = 1024
_DEFAULT_COLOR = "#64748b"
_SAFE_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{5})?$")

BUILTIN_RULES: dict[str, dict] = {
    'AP-SKILL-RELOAD': {
        'description': 'Same Skill invoked >1× in a session — wastes full SKILL.md reload (~6k tokens each).',
        'fix': 'After the first Skill load, call sub-commands via Bash directly. Do NOT re-invoke Skill(make,...) or Skill(chat,...) within the same session.',
        'color': '#6366f1',
    },
    'AP-MAKE-BYPASS': {
        'description': 'Bash runs pytest/ruff/pylint/mypy directly — bypasses make targets.',
        'fix': 'Always use `bobp make [-p <persona>] <target>`. Output is captured to `agents/<persona>/build.out` (or `build/build.out` when `--persona` is omitted).',
        'color': '#ef4444',
    },
    'AP-RAW-VENV': {
        'description': 'Bash calls .venv/bin/<tool> directly.',
        'fix': "Use `bobp make <target>` — never reference .venv/bin directly. If no target exists, add one to this project's own Makefile.",
        'color': '#dc2626',
    },
    'AP-MAKE-PIPE': {
        'description': 'Bash pipes `bobp make` output — it already captures to `agents/<persona>/build.out` (or `build/build.out`).',
        'fix': 'Run `bobp make [-p <persona>] <target>`, then `bobp make [-p <persona>] --tail 30` or `--grep <pattern>`. Or use `bobp make -vv <target>` to see failures live. Never pipe.',
        'color': '#f97316',
    },
    'AP-DUP-READ': {
        'description': 'Same file Read 3+ times in one session without the file changing.',
        'fix': 'Read once, keep excerpt in context. Re-Read only to verify after an edit.',
        'color': '#eab308',
    },
    'AP-SHELL-REWRITE': {
        'description': 'Bash performs in-place file edits via sed -i, perl -pi, awk rewrite, or shell redirects/heredocs mutating project files instead of dedicated edit tools (Principle 11).',
        'fix': 'Use dedicated Edit/Write tools instead of in-place shell rewrites (`sed -i`, `perl -pi`, `awk` rewrite, or redirecting/heredoc-writing project files). Read-only inspection is fine.',
        'color': '#b91c1c',
    },
    'AP-PERMISSION-DENIAL': {
        'description': 'Harness denied a tool call due to permission rules (recorded in transcript `permission_denials`).',
        'fix': 'Review the workspace `permissions.allow`/`permissions.deny` profile and route commands through allowed project targets instead of retrying denied calls.',
        'color': '#9333ea',
    },
}

DEFAULT_RULES_PATH = Path('agents/tools/trace_rules.json')

TOOL_COLORS = {
    'Bash': '#64748b',
    'Read': '#3b82f6',
    'Edit': '#10b981',
    'Write': '#f59e0b',
    'Skill': '#8b5cf6',
    'Agent': '#ec4899',
    'TaskCreate': '#84cc16',
    'TaskUpdate': '#84cc16',
    'TaskGet': '#84cc16',
    'TaskList': '#84cc16',
    'WebSearch': '#f43f5e',
    'WebFetch': '#f43f5e',
}


# ---------------------------------------------------------------------------
# Safe I/O & sanitization helpers
# ---------------------------------------------------------------------------

def _safe_color(value: object, fallback: str = _DEFAULT_COLOR) -> str:
    if isinstance(value, str) and _SAFE_COLOR_RE.fullmatch(value.strip()):
        return value.strip()
    return fallback


def _read_regular_file(path: Path, max_bytes: int) -> tuple[bytes | None, str]:
    """Read `path` without following symlinks, blocking on FIFOs, or exceeding `max_bytes`.

    Returns `(data, "ok")`, `(None, "missing")`, or `(None, "error")`.
    """
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
    )
    try:
        fd = open_nofollow(path, flags)
    except FileNotFoundError:
        return None, "missing"
    except OSError as exc:
        print(
            f"Warning: refusing to read {printable(str(path))}: {printable(str(exc))}",
            file=sys.stderr,
        )
        return None, "error"
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            print(
                f"Warning: refusing non-regular file {printable(str(path))}",
                file=sys.stderr,
            )
            return None, "error"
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
            print(
                f"Warning: refusing oversized file {printable(str(path))} (> {max_bytes} bytes)",
                file=sys.stderr,
            )
            return None, "error"
        return b"".join(chunks), "ok"
    except OSError as exc:
        print(
            f"Warning: failed reading {printable(str(path))}: {printable(str(exc))}",
            file=sys.stderr,
        )
        return None, "error"
    finally:
        os.close(fd)


def _cap_head_tail(text: str, limit: int, *, preserve_markers: bool = False) -> str:
    if len(text) <= limit:
        return text
    half = limit // 2
    head_end = half
    tail_start = len(text) - half
    if preserve_markers:
        # Avoid slicing straight through an inserted `[REDACTED]` / `[REDACTED_CANARY]` marker.
        for marker in ("[REDACTED_CANARY]", "[REDACTED]"):
            m_pos = text.rfind(
                marker,
                max(0, head_end - len(marker) + 1),
                min(len(text), head_end + len(marker) - 1),
            )
            if m_pos != -1 and m_pos < head_end < m_pos + len(marker):
                head_end = m_pos + len(marker)
            t_pos = text.rfind(
                marker,
                max(0, tail_start - len(marker) + 1),
                min(len(text), tail_start + len(marker) - 1),
            )
            if t_pos != -1 and t_pos < tail_start < t_pos + len(marker):
                tail_start = t_pos
    return text[:head_end] + "\n" + text[tail_start:]


_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?i)(authorization[ \t]*[:=][ \t]*(?:bearer|basic)[ \t]+)[^\s'\"`,;)}]{4,512}"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(\bbearer[ \t]+)[A-Za-z0-9._~+/=-]{8,512}"), r"\1[REDACTED]"),
    (re.compile(r"sk-ant-[A-Za-z0-9_-]{8,512}"), "[REDACTED]"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,512}"), "[REDACTED]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,512}"), "[REDACTED]"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{16,512}"), "[REDACTED]"),
    (re.compile(r"\bAIza[A-Za-z0-9_-]{20,512}"), "[REDACTED]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}"), "[REDACTED]"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,512}"), "[REDACTED]"),
    (
        re.compile(
            r"(?i)(?<![A-Za-z0-9_])((?:[a-z0-9]{1,24}_){0,4}"
            r"(?:api_?key|access_?token|auth_?token|client_?secret|secret|password|passwd|token)"
            r"[\"']?[ \t]*[:=][ \t]*)"
            r"(?:\"[^\"\r\n]{1,512}\"|'[^'\r\n]{1,512}'|[^\s'\"`,;)}]{1,512})"
        ),
        r"\1[REDACTED]",
    ),
)


def _apply_redactions(text: str, extra_secrets: tuple[str, ...]) -> str:
    out = text
    for secret in extra_secrets:
        if secret:
            out = out.replace(secret, "[REDACTED_CANARY]")
    for pattern, repl in _SECRET_PATTERNS:
        out = pattern.sub(repl, out)
    return out


def redact_secrets(text: str, *, extra_secrets: tuple[str, ...] = ()) -> str:
    """Redact credentials/canaries in linear time before head+tail capping."""
    if len(text) <= MAX_REDACT_RAW_LEN:
        return _cap_head_tail(
            _apply_redactions(text, extra_secrets),
            MAX_REDACT_INPUT_LEN,
            preserve_markers=True,
        )
    # Over MAX_REDACT_RAW_LEN: pad both slices past the cut boundary so secrets
    # spanning the slice edge are redacted completely before trimming back.
    half = MAX_REDACT_INPUT_LEN // 2
    head_pad = _apply_redactions(text[: half + _REDACT_OVERLAP], extra_secrets)
    tail_pad = _apply_redactions(text[-(half + _REDACT_OVERLAP) :], extra_secrets)
    head_trim = _cap_head_tail(head_pad, half * 2, preserve_markers=True) if len(head_pad) <= half else head_pad[:half]
    tail_trim = _cap_head_tail(tail_pad, half * 2, preserve_markers=True) if len(tail_pad) <= half else tail_pad[-half:]
    return head_trim + "\n" + tail_trim


def _truncate_printable(text: str, limit: int, *, extra_secrets: tuple[str, ...] = ()) -> str:
    """Redact secrets before truncating so key prefixes cannot leak, then strip control chars."""
    redacted = redact_secrets(text, extra_secrets=extra_secrets)
    cleaned = printable(redacted, limit=len(redacted) + 1)
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3] + "..." if limit > 3 else cleaned[:limit]


# ---------------------------------------------------------------------------
# Rules management
# ---------------------------------------------------------------------------

def _clone_builtin_rules() -> dict[str, dict]:
    return {k: dict(v) for k, v in BUILTIN_RULES.items()}


def load_rules(path: Path) -> dict[str, dict]:
    rules = _clone_builtin_rules()
    raw, status = _read_regular_file(path, MAX_RULES_BYTES)
    if status == "ok" and raw is not None:
        try:
            saved = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            print(
                f"Warning: invalid rules JSON in {printable(str(path))}: {printable(str(exc))}",
                file=sys.stderr,
            )
            return rules
        if not isinstance(saved, dict):
            print(
                f"Warning: rules file {printable(str(path))} must contain a JSON object",
                file=sys.stderr,
            )
            return rules
        for code, entry in saved.items():
            if not isinstance(code, str) or not isinstance(entry, dict):
                continue
            merged = dict(rules[code]) if code in rules else {}
            merged.update(entry)
            fallback_color = (
                BUILTIN_RULES[code]['color'] if code in BUILTIN_RULES else _DEFAULT_COLOR
            )
            merged['color'] = _safe_color(merged.get('color'), fallback_color)
            rules[code] = merged
        return rules

    if status == "error" or os.path.lexists(path):
        return rules

    # Missing regular file: seed safely without following symlinked parent or leaf.
    try:
        if os.path.lexists(path.parent) and (
            path.parent.is_symlink() or is_junction(path.parent)
        ):
            print(
                f"Warning: refusing to create rules under symlink/junction {printable(str(path.parent))}",
                file=sys.stderr,
            )
            return rules
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(
            {k: {kk: vv for kk, vv in v.items() if kk != 'color'} for k, v in BUILTIN_RULES.items()},
            indent=2,
        )
        write_text_safely(path, payload + "\n", newline="\n")
        print(f'Created rules file: {printable(str(path))}')
    except OSError as exc:
        print(
            f"Warning: could not seed rules file {printable(str(path))}: {printable(str(exc))}",
            file=sys.stderr,
        )
    return rules


# ---------------------------------------------------------------------------
# Detection (linear-time Bash lexer + non-backtracking regexes)
# ---------------------------------------------------------------------------

MAKE_BYPASS_RE = re.compile(
    r'(?:^|\s)(?:\.venv/bin/|venv/bin/)?(pytest|ruff|pylint|mypy|black|isort|coverage|py\.test)\b',
)
VENV_RE = re.compile(r'(?:^|\s)(?:\.venv|venv)/bin/\w+')
# Linear-time `bobp make [-v|-vv|-vvv] <target> ... |` (ignores `||` and avoids
# quadratic re-scanning on lines with repeated `bobp make` and no single pipe).
MAKE_PIPE_RE = re.compile(
    r'(?m)^(?=[^\n|]*+\|(?!\|))[^\n|]*?\bbobp[ \t]++make[ \t]++(?:-v{1,3}[ \t]++)?(?P<target>[a-zA-Z_-]++)[^\n|]*+\|(?!\|)'
)

_ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_SED_SHORT_I_RE = re.compile(r"^-[a-zA-Z]*i")
_PERL_SHORT_I_RE = re.compile(r"^-[a-zA-Z0-9]*i")
_EXEMPT_REDIR_TARGETS = frozenset({"/dev/null", "-"})


def _parse_heredoc_delim(cmd: str, pos: int) -> tuple[str, bool, int]:
    """Parse heredoc delimiter starting immediately after `<<` (or `<<-`)."""
    n = len(cmd)
    strip_tabs = False
    if pos < n and cmd[pos] == "-":
        strip_tabs = True
        pos += 1
    while pos < n and cmd[pos] in " \t":
        pos += 1
    chars: list[str] = []
    while pos < n and cmd[pos] not in " \t\r\n;|&<>()":
        ch = cmd[pos]
        if ch == "'":
            pos += 1
            while pos < n and cmd[pos] != "'":
                chars.append(cmd[pos])
                pos += 1
            if pos < n:
                pos += 1
        elif ch == '"':
            pos += 1
            while pos < n and cmd[pos] != '"':
                if cmd[pos] == "\\" and pos + 1 < n:
                    pos += 1
                chars.append(cmd[pos])
                pos += 1
            if pos < n:
                pos += 1
        elif ch == "\\" and pos + 1 < n:
            pos += 1
            chars.append(cmd[pos])
            pos += 1
        else:
            chars.append(ch)
            pos += 1
    return "".join(chars), strip_tabs, pos


def _scan_shell_tokens(cmd: str) -> list[list[list[tuple[str, str, str]]]]:
    """Single-pass O(N) shell scanner returning list-of-pipelines.

    Each pipeline is a list of stages (split on unquoted single `|`), and each
    stage is a list of `(kind, text, unquoted_text)` tokens where `kind` is one
    of `"WORD"`, `"REDIR"`, or `"REDIR_DUP"`. Quoted prose yields empty
    `unquoted_text`, and heredoc bodies are skipped after parsing the header.
    """
    pipelines: list[list[list[tuple[str, str, str]]]] = []
    cur_pipeline: list[list[tuple[str, str, str]]] = []
    cur_stage: list[tuple[str, str, str]] = []
    pending_heredocs: list[tuple[str, bool]] = []

    text_buf: list[str] = []
    unq_buf: list[str] = []
    in_word = False

    def flush_word() -> None:
        nonlocal in_word
        if in_word:
            cur_stage.append(("WORD", "".join(text_buf), "".join(unq_buf)))
            text_buf.clear()
            unq_buf.clear()
            in_word = False

    def flush_stage() -> None:
        flush_word()
        if cur_stage:
            cur_pipeline.append(list(cur_stage))
            cur_stage.clear()

    def flush_pipeline() -> None:
        flush_stage()
        if cur_pipeline:
            pipelines.append(list(cur_pipeline))
            cur_pipeline.clear()

    i = 0
    n = len(cmd)
    while i < n:
        ch = cmd[i]

        if ch == "\n":
            flush_pipeline()
            i += 1
            while pending_heredocs and i < n:
                delim, strip_tabs = pending_heredocs.pop(0)
                while i < n:
                    nl = cmd.find("\n", i)
                    end = n if nl == -1 else nl
                    line = cmd[i:end]
                    if strip_tabs:
                        line = line.lstrip("\t")
                    i = n if nl == -1 else nl + 1
                    if line == delim:
                        break
            continue

        if ch in " \t\r":
            flush_word()
            i += 1
            continue

        if ch == "#" and not in_word:
            nl = cmd.find("\n", i)
            i = n if nl == -1 else nl
            continue

        if ch == ";":
            flush_pipeline()
            i += 1
            continue

        if ch == "&" and i + 1 < n and cmd[i + 1] == "&":
            flush_pipeline()
            i += 2
            continue

        if ch == "|":
            if i + 1 < n and cmd[i + 1] == "|":
                flush_pipeline()
                i += 2
            else:
                flush_stage()
                i += 1
            continue

        if ch == "<":
            flush_word()
            if i + 2 < n and cmd[i + 1] == "<" and cmd[i + 2] == "<":
                i += 3
            elif i + 1 < n and cmd[i + 1] == "<":
                delim, strip_tabs, new_i = _parse_heredoc_delim(cmd, i + 2)
                if delim:
                    pending_heredocs.append((delim, strip_tabs))
                i = new_i
            else:
                i += 1
            continue

        if ch == "&" and i + 1 < n and cmd[i + 1] == ">":
            flush_word()
            op = "&>"
            i += 2
            if i < n and cmd[i] == ">":
                op = "&>>"
                i += 1
            cur_stage.append(("REDIR", op, op))
            continue

        if ch == ">":
            # Drop optional glued numeric fd prefix (e.g. `2>` or `1>>`).
            if in_word and unq_buf and "".join(text_buf).isdigit() and len(unq_buf) == len(text_buf):
                text_buf.clear()
                unq_buf.clear()
                in_word = False
            else:
                flush_word()
            op = ">"
            i += 1
            if i < n and cmd[i] == ">":
                op = ">>"
                i += 1
            elif i < n and cmd[i] == "|":
                op = ">|"
                i += 1
            if op == ">" and i < n and cmd[i] == "&":
                j = i + 1
                while j < n and (cmd[j].isdigit() or cmd[j] == "-"):
                    j += 1
                if j > i + 1:
                    cur_stage.append(("REDIR_DUP", ">&" + cmd[i + 1 : j], ">&" + cmd[i + 1 : j]))
                    i = j
                    continue
            cur_stage.append(("REDIR", op, op))
            continue

        if ch == "'":
            in_word = True
            i += 1
            while i < n and cmd[i] != "'":
                text_buf.append(cmd[i])
                i += 1
            if i < n:
                i += 1
            continue

        if ch == '"':
            in_word = True
            i += 1
            while i < n and cmd[i] != '"':
                if cmd[i] == "\\" and i + 1 < n:
                    i += 1
                text_buf.append(cmd[i])
                i += 1
            if i < n:
                i += 1
            continue

        if ch == "\\" and i + 1 < n:
            in_word = True
            i += 1
            text_buf.append(cmd[i])
            unq_buf.append(cmd[i])
            i += 1
            continue

        in_word = True
        text_buf.append(ch)
        unq_buf.append(ch)
        i += 1

    flush_pipeline()
    return pipelines


def _is_shell_rewrite_stage(stage: list[tuple[str, str, str]]) -> bool:
    """Detect Principle 11 in-place edits or non-exempt output redirects in one stage."""
    args: list[tuple[str, str]] = []
    idx = 0
    while idx < len(stage):
        kind, text, unq = stage[idx]
        if kind == "REDIR":
            target = stage[idx + 1][1] if idx + 1 < len(stage) and stage[idx + 1][0] == "WORD" else ""
            if target not in _EXEMPT_REDIR_TARGETS:
                return True
            idx += 2 if idx + 1 < len(stage) and stage[idx + 1][0] == "WORD" else 1
            continue
        if kind == "REDIR_DUP":
            idx += 1
            continue
        args.append((text, unq))
        idx += 1

    pos = 0
    while pos < len(args) and _ENV_ASSIGN_RE.match(args[pos][1]):
        pos += 1
    if pos >= len(args):
        return False

    cmd_raw = args[pos][1]
    if not cmd_raw:
        return False
    cmd_name = posixpath.basename(cmd_raw.replace("\\", "/"))
    rest = args[pos + 1 :]

    if cmd_name == "sed":
        skip_next = False
        for _text, unq in rest:
            if skip_next:
                skip_next = False
                continue
            if unq == "--":
                break
            if unq in ("-e", "-f"):
                skip_next = True
                continue
            if unq == "--in-place" or unq.startswith("--in-place="):
                return True
            if not unq.startswith("--") and _SED_SHORT_I_RE.match(unq):
                return True
    elif cmd_name == "perl":
        skip_next = False
        for _text, unq in rest:
            if skip_next:
                skip_next = False
                continue
            if unq == "--":
                break
            if unq in ("-e", "-E", "-I", "-M", "-m"):
                skip_next = True
                continue
            if not unq.startswith("--") and _PERL_SHORT_I_RE.match(unq):
                return True
    elif cmd_name in ("awk", "gawk", "mawk"):
        for k, (_text, unq) in enumerate(rest):
            if unq == "--":
                break
            if unq == "-iinplace":
                return True
            if unq == "-i" and k + 1 < len(rest) and rest[k + 1][0] == "inplace":
                return True
    return False


def _stage_unquoted_text(stage: list[tuple[str, str, str]]) -> str:
    return " ".join(unq for kind, _text, unq in stage if kind == "WORD" and unq)


def classify_bash(cmd: str) -> list[str]:
    """Return ordered anti-pattern rule IDs detected in a Bash command string."""
    if not isinstance(cmd, str) or not cmd:
        return []
    bounded = _cap_head_tail(cmd, MAX_BASH_CMD_LEN)
    pipelines = _scan_shell_tokens(bounded)

    bypass = False
    raw_venv = False
    make_pipe = False
    shell_rewrite = False

    for pipeline in pipelines:
        last_idx = len(pipeline) - 1
        for idx, stage in enumerate(pipeline):
            unquoted = _stage_unquoted_text(stage)
            if unquoted:
                if not bypass and MAKE_BYPASS_RE.search(unquoted):
                    bypass = True
                if not raw_venv and VENV_RE.search(unquoted):
                    raw_venv = True
                if idx < last_idx and not make_pipe and MAKE_PIPE_RE.search(unquoted + " |"):
                    make_pipe = True
            if not shell_rewrite and _is_shell_rewrite_stage(stage):
                shell_rewrite = True

    flags: list[str] = []
    if bypass:
        flags.append('AP-MAKE-BYPASS')
    if raw_venv:
        flags.append('AP-RAW-VENV')
    if make_pipe:
        flags.append('AP-MAKE-PIPE')
    if shell_rewrite:
        flags.append('AP-SHELL-REWRITE')
    return flags


def classify_bash_details(
    cmd: str,
    *,
    extra_secrets: tuple[str, ...] = (),
) -> list[dict[str, str]]:
    """Return detected Bash anti-pattern IDs paired with redacted, printable excerpts."""
    flags = classify_bash(cmd)
    if not flags:
        return []
    excerpt = _truncate_printable(cmd, 200, extra_secrets=extra_secrets)
    return [{'rule': code, 'excerpt': excerpt} for code in flags]


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------

def parse_session(path: Path) -> list[dict]:
    """Parse assistant tool_use events from a JSONL transcript safely (SEC-005)."""
    raw, status = _read_regular_file(path, MAX_SESSION_BYTES)
    if status != "ok" or raw is None:
        return []
    text = raw.decode("utf-8", errors="replace")
    events: list[dict] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict) or obj.get('type') != 'assistant':
            continue
        msg = obj.get('message')
        if not isinstance(msg, dict):
            continue
        content = msg.get('content')
        if not isinstance(content, list):
            continue
        for c in content:
            if not isinstance(c, dict) or c.get('type') != 'tool_use':
                continue
            inp = c.get('input')
            name = c.get('name', '')
            events.append({
                'name': name if isinstance(name, str) else str(name),
                'input': inp if isinstance(inp, dict) else {},
                'id': c.get('id', '') if isinstance(c.get('id', ''), str) else '',
                'ts': obj.get('timestamp', '') if isinstance(obj.get('timestamp', ''), str) else '',
            })
    return events


def _as_str(value: object) -> str:
    return value if isinstance(value, str) else ("" if value is None else str(value))


def summarize_input(
    name: str,
    inp: dict,
    *,
    extra_secrets: tuple[str, ...] = (),
) -> str:
    """Summarize tool inputs with secret redaction before truncation and control-char cleanup."""
    if not isinstance(inp, dict):
        inp = {}
    if name == 'Bash':
        return _truncate_printable(_as_str(inp.get('command')), 200, extra_secrets=extra_secrets)
    if name == 'Read':
        p = _as_str(inp.get('file_path'))
        suffix = ''
        if inp.get('offset'):
            suffix += f' [offset={inp["offset"]}]'
        if inp.get('limit'):
            suffix += f' [limit={inp["limit"]}]'
        return _truncate_printable(p + suffix, 200, extra_secrets=extra_secrets)
    if name == 'Edit':
        old = _truncate_printable(_as_str(inp.get('old_string')), 80, extra_secrets=extra_secrets)
        fp = _truncate_printable(_as_str(inp.get('file_path')), 120, extra_secrets=extra_secrets)
        return fp + ' | ' + repr(old)
    if name == 'Write':
        return _truncate_printable(_as_str(inp.get('file_path')), 200, extra_secrets=extra_secrets)
    if name == 'Skill':
        skill = _truncate_printable(_as_str(inp.get('skill')), 60, extra_secrets=extra_secrets)
        args = _truncate_printable(_as_str(inp.get('args')), 100, extra_secrets=extra_secrets)
        return f"skill={skill}  args={args}"
    if name == 'Agent':
        return _truncate_printable(_as_str(inp.get('description')), 100, extra_secrets=extra_secrets)
    if name in ('TaskCreate', 'TaskUpdate', 'TaskGet', 'TaskList', 'TaskStop'):
        return _truncate_printable(str(inp), 120, extra_secrets=extra_secrets)
    if name == 'WebSearch':
        return _truncate_printable(_as_str(inp.get('query')), 100, extra_secrets=extra_secrets)
    if name == 'WebFetch':
        return _truncate_printable(_as_str(inp.get('url')), 120, extra_secrets=extra_secrets)
    return _truncate_printable(str(inp), 140, extra_secrets=extra_secrets)


def annotate_events(events: list[dict], rules: dict) -> list[dict]:
    """Return list of annotated event dicts for template rendering."""
    skill_seen: Counter = Counter()
    # Per-path edit "generation" — bumped on every Edit/Write to that path, so a
    # Read at a given offset only counts as a duplicate of an earlier Read at
    # the same offset if no edit landed on the file in between.
    edit_generation: Counter = Counter()
    read_sig_seen: Counter = Counter()
    skill_reload_allowed = set(rules.get('AP-SKILL-RELOAD', {}).get('multi_call_allowed', []))
    annotated = []

    for seq, ev in enumerate(events, 1):
        name = ev['name']
        inp = ev['input']
        flags: list[str] = []

        if name == 'Bash':
            flags = classify_bash(inp.get('command', ''))
        elif name == 'Read':
            path = inp.get('file_path', '')
            sig = (path, inp.get('offset'), inp.get('limit'), edit_generation[path])
            read_sig_seen[sig] += 1
            if read_sig_seen[sig] >= 3:
                flags.append('AP-DUP-READ')
        elif name in ('Edit', 'Write'):
            path = inp.get('file_path', '')
            if path:
                edit_generation[path] += 1
        elif name == 'Skill':
            skill = inp.get('skill', '')
            skill_seen[skill] += 1
            if skill_seen[skill] > 1 and skill not in skill_reload_allowed:
                flags.append('AP-SKILL-RELOAD')

        if ev.get('permission_denied'):
            flags.append('AP-PERMISSION-DENIAL')

        annotated.append({
            'seq': seq,
            'name': name,
            'summary': summarize_input(name, inp),
            'flags': flags,
            'color': TOOL_COLORS.get(name, _DEFAULT_COLOR),
        })

    return annotated


# ---------------------------------------------------------------------------
# HTML template & safe rendering
# ---------------------------------------------------------------------------

def _escape_json_for_html(raw: str) -> str:
    return (
        raw.replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("'", "\\u0027")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _js_str(value: object) -> str:
    """JSON-encode a JS string literal for HTML attribute contexts (autoescape escapes quotes)."""
    return _escape_json_for_html(json.dumps(str(value)))


def _js_safe_json(value: object) -> Markup:
    """JSON-encode data safely for embedding inside a `<script>` block."""
    return Markup(_escape_json_for_html(json.dumps(value)))


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Tool-Use Trace — {{ project }} {{ target_date }}</title>
<style>
  :root {
    --bg: #0f172a; --surface: #1e293b; --surface2: #263244;
    --border: #334155; --text: #e2e8f0; --muted: #94a3b8;
    --clean-row: #1e293b; --flagged-row: #2d1f0e;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: var(--bg); color: var(--text); font: 13px/1.5 'JetBrains Mono', 'Fira Code', monospace; }
  a { color: #60a5fa; }

  /* Header */
  .header { padding: 20px 24px 16px; border-bottom: 1px solid var(--border); background: var(--surface); }
  .header h1 { font-size: 18px; font-weight: 700; margin-bottom: 6px; }
  .header .meta { color: var(--muted); font-size: 12px; }
  .stats { display: flex; gap: 24px; margin-top: 12px; flex-wrap: wrap; }
  .stat { display: flex; flex-direction: column; }
  .stat .val { font-size: 22px; font-weight: 700; }
  .stat .lbl { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; }

  /* Filters */
  .filters { padding: 12px 24px; border-bottom: 1px solid var(--border); background: var(--surface2);
             display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
  .filters span { color: var(--muted); font-size: 11px; text-transform: uppercase; letter-spacing: .05em; margin-right: 4px; }
  .filter-btn { border: none; border-radius: 4px; padding: 3px 10px; font: inherit;
                font-size: 11px; cursor: pointer; transition: opacity .15s; }
  .filter-btn.active { opacity: 1; }
  .filter-btn.inactive { opacity: 0.35; }
  .filter-btn.all-btn { background: #334155; color: #e2e8f0; }

  /* Sessions */
  .sessions { padding: 16px 24px; display: flex; flex-direction: column; gap: 12px; }
  details { border: 1px solid var(--border); border-radius: 8px; overflow: hidden; }
  details[open] summary { border-bottom: 1px solid var(--border); }
  summary { padding: 10px 16px; cursor: pointer; background: var(--surface2); list-style: none;
            display: flex; align-items: center; gap: 12px; user-select: none; }
  summary::-webkit-details-marker { display: none; }
  summary .chevron { color: var(--muted); transition: transform .2s; font-size: 10px; }
  details[open] summary .chevron { transform: rotate(90deg); }
  summary .sid { font-weight: 700; }
  summary .smeta { color: var(--muted); font-size: 11px; }
  summary .sflag { margin-left: auto; display: flex; gap: 6px; align-items: center; }

  /* Tool call table */
  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  tr.clean { background: var(--clean-row); }
  tr.flagged { background: var(--flagged-row); }
  tr:hover td { filter: brightness(1.12); }
  td { padding: 4px 8px; border-bottom: 1px solid #1a2535; vertical-align: top; }
  td.seq { color: var(--muted); width: 44px; text-align: right; white-space: nowrap; padding-right: 12px; }
  td.tool { width: 160px; white-space: nowrap; }
  td.summary { word-break: break-all; }
  td.badges { width: 220px; }

  /* Tool name chip */
  .tool-chip { display: inline-block; padding: 1px 7px; border-radius: 3px; font-weight: 600;
               font-size: 11px; color: #fff; }

  /* AP badge */
  .badge { display: inline-block; padding: 2px 6px; border-radius: 3px; font-size: 10px;
           font-weight: 700; color: #fff; cursor: help; position: relative; margin: 1px 2px 1px 0;
           white-space: nowrap; }
  .badge .tooltip { display: none; position: absolute; z-index: 100; bottom: calc(100% + 6px); left: 0;
                    background: #0f172a; border: 1px solid #475569; border-radius: 6px;
                    padding: 10px 12px; width: 320px; font-size: 11px; line-height: 1.5;
                    font-weight: 400; box-shadow: 0 8px 24px rgba(0,0,0,.5); }
  .badge:hover .tooltip { display: block; }
  .tooltip .t-code { font-weight: 700; margin-bottom: 4px; }
  .tooltip .t-desc { color: #94a3b8; margin-bottom: 6px; }
  .tooltip .t-fix-lbl { color: #64748b; font-size: 10px; text-transform: uppercase; letter-spacing: .04em; }
  .tooltip .t-fix { color: #e2e8f0; margin-top: 2px; }

  /* Summary table */
  .summary-section { padding: 0 24px 24px; }
  .summary-section h2 { font-size: 14px; margin-bottom: 12px; color: var(--muted);
                         text-transform: uppercase; letter-spacing: .06em; }
  .sum-table { border-collapse: collapse; width: 100%; max-width: 700px; }
  .sum-table th { text-align: left; padding: 6px 12px; font-size: 11px; color: var(--muted);
                   text-transform: uppercase; letter-spacing: .05em; border-bottom: 1px solid var(--border); }
  .sum-table td { padding: 6px 12px; border-bottom: 1px solid #1e293b; font-size: 12px; }
  .sum-table .count { font-weight: 700; font-size: 14px; }

  /* Hidden rows for filtering */
  tr.hidden { display: none; }
</style>
</head>
<body>

<div class="header">
  <h1>Tool-Use Trace — {{ project }}</h1>
  <div class="meta">{{ target_date }} &nbsp;·&nbsp; {{ sessions|length }} sessions &nbsp;·&nbsp;
    Rules: {{ rules_path }}</div>
  <div class="stats">
    <div class="stat"><span class="val">{{ total_calls }}</span><span class="lbl">Tool Calls</span></div>
    <div class="stat"><span class="val">{{ total_flags }}</span><span class="lbl">Flags</span></div>
    <div class="stat"><span class="val">{{ "%.1f"|format(total_flags / total_calls * 100 if total_calls else 0) }}%</span><span class="lbl">Flag Rate</span></div>
    <div class="stat"><span class="val">{{ sessions|length }}</span><span class="lbl">Sessions</span></div>
  </div>
</div>

<div class="filters">
  <span>Filter:</span>
  <button class="filter-btn all-btn active" onclick="filterAll(this)">Show All</button>
  {% for code, rule in rules.items() %}
  <button class="filter-btn active" data-ap="{{ code }}"
          style="background:{{ rule.color }}; color:#fff;"
          onclick="filterAP(this, {{ code | js_str }})">{{ code }}</button>
  {% endfor %}
</div>

<div class="sessions">
{% for s in sessions %}
<details open>
  <summary>
    <span class="chevron">▶</span>
    <span class="sid">{{ s.sid }}</span>
    <span class="smeta">{{ s.time }} &nbsp;·&nbsp; {{ s.events|length }} calls &nbsp;·&nbsp; {{ s.flag_count }} flags</span>
    <span class="sflag">
      {% for code, cnt in s.ap_counts.items() %}
      <span class="badge" style="background:{{ rules[code].color if code in rules else '#64748b' }}">
        {{ code }} ×{{ cnt }}
      </span>
      {% endfor %}
    </span>
  </summary>
  <table>
    {% for ev in s.events %}
    <tr class="{{ 'flagged' if ev.flags else 'clean' }}{% for f in ev.flags %} ap-{{ f }}{% endfor %}"
        data-flags="{{ ev.flags|join(' ') }}">
      <td class="seq">{{ ev.seq }}</td>
      <td class="tool">
        <span class="tool-chip" style="background:{{ ev.color }}">{{ ev.name }}</span>
      </td>
      <td class="summary">{{ ev.summary }}</td>
      <td class="badges">
        {% for f in ev.flags %}
        {% set rule = rules.get(f, {}) %}
        <span class="badge" style="background:{{ rule.get('color','#64748b') }}">
          {{ f }}
          <span class="tooltip">
            <div class="t-code">{{ f }}</div>
            <div class="t-desc">{{ rule.get('description','') }}</div>
            <div class="t-fix-lbl">Fix</div>
            <div class="t-fix">{{ rule.get('fix','') }}</div>
          </span>
        </span>
        {% endfor %}
      </td>
    </tr>
    {% endfor %}
  </table>
</details>
{% endfor %}
</div>

<div class="summary-section">
  <h2>Summary</h2>
  <table class="sum-table">
    <tr><th>Anti-Pattern</th><th>Count</th><th>Fix</th></tr>
    {% for code, cnt in flag_counts %}
    {% set rule = rules.get(code, {}) %}
    <tr>
      <td><span class="badge" style="background:{{ rule.get('color','#64748b') }}">{{ code }}</span></td>
      <td class="count">{{ cnt }}</td>
      <td style="color:#94a3b8">{{ rule.get('fix','') }}</td>
    </tr>
    {% endfor %}
  </table>
</div>

<script>
const ALL_APS = {{ ap_codes | tojson }};
let activeFilters = new Set(ALL_APS);

function updateRows() {
  document.querySelectorAll('tr[data-flags]').forEach(row => {
    const flags = row.dataset.flags ? row.dataset.flags.split(' ').filter(Boolean) : [];
    if (flags.length === 0) {
      row.classList.remove('hidden');
      return;
    }
    // Show row if ANY of its flags are active
    const visible = flags.some(f => activeFilters.has(f));
    row.classList.toggle('hidden', !visible);
  });
}

function filterAP(btn, code) {
  if (activeFilters.has(code)) {
    activeFilters.delete(code);
    btn.classList.remove('active');
    btn.classList.add('inactive');
  } else {
    activeFilters.add(code);
    btn.classList.remove('inactive');
    btn.classList.add('active');
  }
  updateRows();
}

function filterAll(btn) {
  const allActive = activeFilters.size === ALL_APS.length;
  if (allActive) {
    activeFilters.clear();
    document.querySelectorAll('.filter-btn[data-ap]').forEach(b => {
      b.classList.remove('active'); b.classList.add('inactive');
    });
    btn.textContent = 'Show All';
  } else {
    activeFilters = new Set(ALL_APS);
    document.querySelectorAll('.filter-btn[data-ap]').forEach(b => {
      b.classList.add('active'); b.classList.remove('inactive');
    });
    btn.textContent = 'Show All';
  }
  updateRows();
}
</script>
</body>
</html>
"""


def render_html(
    *,
    project: str,
    target_date: date,
    rules: dict[str, dict],
    rules_path: str,
    sessions: list[dict],
    total_calls: int,
    total_flags: int,
    flag_counts: list[tuple[str, int]],
) -> str:
    """Render the trace HTML report with autoescaping, CSS color validation, and JS escaping."""
    safe_rules = {
        code: {**rule, 'color': _safe_color(rule.get('color'))}
        for code, rule in rules.items()
    }
    env = Environment(autoescape=True)
    env.filters['js_str'] = _js_str
    env.filters['tojson'] = _js_safe_json
    tmpl = env.from_string(HTML_TEMPLATE)
    return tmpl.render(
        project=printable(project),
        target_date=target_date,
        rules=safe_rules,
        rules_path=printable(rules_path),
        sessions=sessions,
        total_calls=total_calls,
        total_flags=total_flags,
        flag_counts=flag_counts,
        ap_codes=list(safe_rules.keys()),
    )


# ---------------------------------------------------------------------------
# Project / session helpers
# ---------------------------------------------------------------------------

SESSION_TIMES = {
    '4889fc26': '16:06', '382f5b6d': '16:45', 'afa45da3': '17:27',
    'a6e0e4e9': '17:57', '06e03489': '18:52', '1c48b96a': '19:11',
}


def _is_real_dir(path: Path) -> bool:
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return not stat.S_ISLNK(st.st_mode) and not is_junction(path) and stat.S_ISDIR(st.st_mode)


def find_project_dir(cwd: Path) -> Path | None:
    raw = str(cwd)
    if "\x00" in raw or ".." in cwd.parts:
        return None
    slug = '-' + raw.replace('\\', '-').replace(':', '-').replace('/', '-').lstrip('-')
    if not slug or slug in ('.', '..') or '/' in slug or '\\' in slug or '\x00' in slug:
        return None
    projects_root = Path.home() / '.claude' / 'projects'
    candidate = projects_root / slug
    if candidate.parent != projects_root or not _is_real_dir(candidate):
        return None
    try:
        if not candidate.resolve().is_relative_to(projects_root.resolve()):
            return None
    except OSError:
        return None
    return candidate


def sessions_for_date(project_dir: Path, target: date) -> list[tuple[str, Path]]:
    if not _is_real_dir(project_dir):
        return []
    dated: list[tuple[float, str, Path]] = []
    for p in sorted(project_dir.glob('*.jsonl')):
        try:
            st = p.lstat()
        except OSError:
            continue
        if stat.S_ISLNK(st.st_mode) or is_junction(p) or not stat.S_ISREG(st.st_mode):
            continue
        if date.fromtimestamp(st.st_mtime) == target:
            dated.append((st.st_mtime, p.stem[:8], p))
    dated.sort(key=lambda item: item[0])
    return [(sid, p) for _, sid, p in dated]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    from ._common import EXIT_CODES_EPILOG

    parser = argparse.ArgumentParser(
        prog='bobp trace-annotate',
        description=__doc__,
        epilog=EXIT_CODES_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument('--date', default=str(date.today() - timedelta(days=1)))
    parser.add_argument('--out', default=None, help='Output file (default: auto by format)')
    parser.add_argument('--format', choices=['html', 'md'], default='html')
    parser.add_argument('--rules', default=str(DEFAULT_RULES_PATH))
    parser.add_argument('--project', default=None)
    args = parser.parse_args()

    target_date = date.fromisoformat(args.date)
    cwd = Path.cwd()

    if args.project:
        explicit = Path(args.project)
        if "\x00" in args.project or ".." in explicit.parts or not _is_real_dir(explicit):
            print(f'ERROR: Invalid project dir: {printable(args.project)}', file=sys.stderr)
            sys.exit(2)
        project_dir = explicit
    else:
        project_dir = find_project_dir(cwd)
    if not project_dir:
        print(f'ERROR: Could not find Claude project dir for {printable(str(cwd))}', file=sys.stderr)
        sys.exit(1)

    rules = load_rules(Path(args.rules))
    sessions_raw = sessions_for_date(project_dir, target_date)
    if not sessions_raw:
        print(f'No sessions found for {target_date}', file=sys.stderr)
        sys.exit(1)

    if args.out:
        out_path = Path(args.out)
    else:
        ext = 'html' if args.format == 'html' else 'md'
        out_path = Path(f'agents/trin/judge_tool_trace.{ext}')
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Build session data
    sessions_data = []
    total_calls = 0
    total_flags_list: list[str] = []

    for sid, path in sessions_raw:
        events_raw = parse_session(path)
        if not events_raw:
            continue
        annotated = annotate_events(events_raw, rules)
        all_flags = [f for ev in annotated for f in ev['flags']]
        ap_counts = Counter(all_flags)
        total_calls += len(annotated)
        total_flags_list.extend(all_flags)
        sessions_data.append({
            'sid': sid,
            'time': SESSION_TIMES.get(sid, '??:??'),
            'events': annotated,
            'flag_count': len(all_flags),
            'ap_counts': dict(ap_counts.most_common()),
        })

    flag_counts = Counter(total_flags_list)

    if args.format == 'html':
        rendered = render_html(
            project=cwd.name,
            target_date=target_date,
            rules=rules,
            rules_path=args.rules,
            sessions=sessions_data,
            total_calls=total_calls,
            total_flags=len(total_flags_list),
            flag_counts=flag_counts.most_common(),
        )
        write_text_safely(out_path, rendered, newline="\n")
    else:
        lines = [f'# Tool-Use Trace — {printable(cwd.name)} {target_date}', '']
        for s in sessions_data:
            lines.append(f'\n## Session {printable(s["sid"])} ({s["time"]}) — {len(s["events"])} calls\n')
            for ev in s['events']:
                flags_str = '  '.join(f'`[⚠ {f}]`' for f in ev['flags'])
                lines.append(f'  `[{ev["seq"]:03d}]` **{printable(ev["name"])}**: {ev["summary"]}' +
                              (f'\n    > {flags_str}' if flags_str else ''))
        lines += ['', '---', '## Summary', '',
                  f'**Total:** {total_calls} calls, {len(total_flags_list)} flags', '',
                  '| AP | Count |', '|---|---|']
        for ap, cnt in flag_counts.most_common():
            lines.append(f'| `{printable(ap)}` | {cnt} |')
        write_text_safely(out_path, '\n'.join(lines), newline="\n")

    print(f'Written: {printable(str(out_path))}')
    print(f'{total_calls} tool calls · {len(total_flags_list)} flags · {len(sessions_data)} sessions')


if __name__ == '__main__':
    main()
