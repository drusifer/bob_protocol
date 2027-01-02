#!/usr/bin/env python3
"""
bobp make — captured wrapper around a project's own `make <target>`.

TLDR:
    Wraps `make <target>` invocations in the host project's own Makefile
    (bobp does not install or manage that Makefile), capturing all
    stdout/stderr to `agents/<persona>/build.out` when `-p/--persona` is given
    or `build/build.out` when omitted (cleanup requests use memory only and
    preserve existing persona logs). Never posts to `agents/CHAT.md` or
    regenerates `agents/CHAT.diagram.md`. Also provides bounded, safe-I/O
    inspect modes (`--tail`, `--grep`) to read the last captured log without
    re-running `make`.
    Key functions: main() orchestrates run or inspect mode; parse_args() splits
    leading wrapper flags from make argv; validate_persona() enforces strict
    cross-platform persona slugs; _open_log_for_write() and _read_log_bytes()
    enforce SEC-005 no-symlink/regular-file/bounded I/O; _validate_grep_regex()
    blocks ReDoS patterns before scanning ANSI-stripped lines.
    Role in the system: invoked by developers and agents instead of bare `make`
    or piped build commands.
    Usage:
      bobp make [-v|-vv|-vvv] [-p PERSONA] <target> [make-args...]
      bobp make [-p PERSONA] --tail [N]
      bobp make [-p PERSONA] --grep PATTERN [-i] [-F] [-C N] [--max-matches M] [--tail N]
"""

from collections import deque
from contextlib import nullcontext
import datetime
import errno
import os
import queue
import re
import re._parser as sre_parse
import stat
import subprocess
import sys
import threading
import unicodedata
from pathlib import Path

# ── Constants ────────────────────────────────────────────────────────────────

FAILURE_PATTERNS = re.compile(r"×|FAIL|Error:|AssertionError|failed \(|npm ERR")
ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")
TAIL_LINES = 10

DEFAULT_INSPECT_TAIL = 50
MIN_INSPECT_TAIL = 1
MAX_INSPECT_TAIL = 500

DEFAULT_CONTEXT = 0
MIN_CONTEXT = 0
MAX_CONTEXT = 10

DEFAULT_MAX_MATCHES = 50
MIN_MAX_MATCHES = 1
MAX_MAX_MATCHES = 200

MAX_TAIL_READ_BYTES = 2 * 1024 * 1024
MAX_GREP_READ_BYTES = 10 * 1024 * 1024
MAX_PATTERN_LEN = 256
MAX_SCAN_LINE_LEN = 4096
MAX_OUTPUT_CHARS = 32_768

_PERSONA_RE = re.compile(r"\A[a-z][a-z0-9_-]{0,63}\Z")
_INT_TOKEN_RE = re.compile(r"\A-?\d+\Z")
_WINDOWS_RESERVED = frozenset(
    {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}
)

try:
    from ._common import EXIT_CODES_EPILOG, SafeIOError, check_dir_chain, find_project_root, open_nofollow, printable
    from ._tools import find_tool, missing_message
except ImportError:
    from _common import EXIT_CODES_EPILOG, SafeIOError, check_dir_chain, find_project_root, open_nofollow, printable
    from _tools import find_tool, missing_message


# ── Sanitization & Validation ────────────────────────────────────────────────

def strip_ansi(text: str) -> str:
    return ANSI_ESCAPE.sub("", text)


def _sanitize_output(text: str) -> str:
    """Strip ANSI codes and non-printable control characters while preserving tabs (SEC-007)."""
    cleaned = strip_ansi(text)
    return "".join(ch for ch in cleaned if ch == "\t" or not unicodedata.category(ch).startswith("C"))


def validate_persona(raw: str) -> str:
    """Normalize and validate `--persona` against path traversal and Windows reserved names."""
    persona = raw.lower()
    if not _PERSONA_RE.fullmatch(persona) or persona in _WINDOWS_RESERVED:
        raise ValueError(
            f"Invalid persona name {printable(raw)!r}: must match [a-z][a-z0-9_-]{{0,63}} "
            "and must not be a reserved Windows device name."
        )
    return persona


def _parse_bounded_int(raw: str, flag: str, lo: int, hi: int) -> int:
    try:
        val = int(raw)
    except ValueError as exc:
        raise ValueError(f"{flag} expects an integer in {lo}..{hi}, got {printable(raw)!r}.") from exc
    if val < lo or val > hi:
        raise ValueError(f"{flag} value {val} out of range ({lo}..{hi}).")
    return val


def _resolve_log_target(project_root: Path, persona: "str | None") -> "tuple[tuple[str, ...], str, Path]":
    if persona is not None:
        rel_dir: tuple[str, ...] = ("agents", persona)
    else:
        rel_dir = ("build",)
    filename = "build.out"
    return rel_dir, filename, project_root.joinpath(*rel_dir, filename)


# ── ReDoS-Safe Regex Validation ──────────────────────────────────────────────

def _ast_has_var_repeat(node_list) -> bool:
    """Return True if any sub-expression inside `node_list` contains a variable-length repeat."""
    for op, av in node_list:
        if op in (sre_parse.MAX_REPEAT, sre_parse.MIN_REPEAT):
            lo, hi, sub = av
            if lo != hi or _ast_has_var_repeat(sub):
                return True
        elif op == sre_parse.SUBPATTERN:
            if _ast_has_var_repeat(av[3]):
                return True
        elif op == sre_parse.BRANCH:
            if any(_ast_has_var_repeat(branch) for branch in av[1]):
                return True
        elif op in (sre_parse.ASSERT, sre_parse.ASSERT_NOT):
            if _ast_has_var_repeat(av[1]):
                return True
    return False


def _validate_regex_seq(node_list, *, in_repeat: bool, anchored: bool, in_multi_repeat: bool = False) -> None:
    prev_var_repeat = False
    unbounded_in_seq = 0
    for op, av in node_list:
        if op in (sre_parse.GROUPREF, sre_parse.GROUPREF_EXISTS, sre_parse.GROUPREF_IGNORE):
            raise ValueError("Unsafe --grep regex: backreferences are not allowed (use -F for literal text).")
        if op in (sre_parse.MAX_REPEAT, sre_parse.MIN_REPEAT):
            lo, hi, sub = av
            is_var = lo != hi
            is_unbounded = hi == sre_parse.MAXREPEAT
            if in_repeat and (is_var or hi > 1):
                raise ValueError("Unsafe --grep regex: nested quantifiers are not allowed.")
            if is_var and prev_var_repeat:
                raise ValueError("Unsafe --grep regex: adjacent variable-length quantifiers are not allowed.")
            _validate_regex_seq(
                sub,
                in_repeat=in_repeat or is_var or hi > 1,
                anchored=False,
                in_multi_repeat=in_multi_repeat or hi > 1,
            )
            if is_unbounded:
                unbounded_in_seq += 1
                if not anchored and unbounded_in_seq >= 2:
                    raise ValueError(
                        "Unsafe --grep regex: multiple unbounded quantifiers in an unanchored sequence are not allowed."
                    )
            prev_var_repeat = is_var or _ast_has_var_repeat(sub)
        elif op == sre_parse.SUBPATTERN:
            sub = av[3]
            _validate_regex_seq(
                sub,
                in_repeat=in_repeat,
                anchored=anchored,
                in_multi_repeat=in_multi_repeat,
            )
            has_var = _ast_has_var_repeat(sub)
            if has_var and prev_var_repeat:
                raise ValueError("Unsafe --grep regex: adjacent variable-length quantifiers are not allowed.")
            prev_var_repeat = has_var
        elif op == sre_parse.BRANCH:
            if in_multi_repeat and len(av[1]) >= 2:
                raise ValueError(
                    "Unsafe --grep regex: alternation inside a repeated group is not allowed (use -F for literal text)."
                )
            any_var = False
            for branch in av[1]:
                _validate_regex_seq(
                    branch,
                    in_repeat=in_repeat,
                    anchored=anchored,
                    in_multi_repeat=in_multi_repeat,
                )
                if _ast_has_var_repeat(branch):
                    any_var = True
            if any_var and prev_var_repeat:
                raise ValueError("Unsafe --grep regex: adjacent variable-length quantifiers are not allowed.")
            prev_var_repeat = any_var
        elif op in (sre_parse.ASSERT, sre_parse.ASSERT_NOT):
            _validate_regex_seq(
                av[1],
                in_repeat=in_repeat,
                anchored=False,
                in_multi_repeat=in_multi_repeat,
            )
            prev_var_repeat = False
        else:
            prev_var_repeat = False


def _is_fully_anchored(node_list) -> bool:
    if len(node_list) < 2:
        return False
    first_op, first_av = node_list[0]
    last_op, last_av = node_list[-1]
    start_ok = first_op == sre_parse.AT and first_av in (sre_parse.AT_BEGINNING, sre_parse.AT_BEGINNING_STRING)
    end_ok = last_op == sre_parse.AT and last_av in (sre_parse.AT_END, sre_parse.AT_END_STRING)
    return start_ok and end_ok


def _compile_grep_regex(pattern: str, *, ignore_case: bool) -> "re.Pattern[str]":
    if len(pattern) > MAX_PATTERN_LEN:
        raise ValueError(f"--grep pattern exceeds {MAX_PATTERN_LEN} characters.")
    try:
        parsed = sre_parse.parse(pattern)
    except re.error as exc:
        raise ValueError(f"Invalid --grep regex: {printable(str(exc))}") from exc
    _validate_regex_seq(parsed, in_repeat=False, anchored=_is_fully_anchored(parsed), in_multi_repeat=False)
    flags = re.IGNORECASE if ignore_case else 0
    try:
        return re.compile(pattern, flags)
    except re.error as exc:
        raise ValueError(f"Invalid --grep regex: {printable(str(exc))}") from exc


# ── Safe File I/O (SEC-005 / SEC-006) ────────────────────────────────────────

def _open_error_message(path: Path, exc: OSError, action: str) -> str:
    safe_path = printable(str(path))
    if exc.errno == errno.ELOOP:
        return f"{safe_path} is a symlink; refusing to {action} through it."
    if exc.errno == errno.EISDIR or (os.name == "nt" and os.path.isdir(path)):
        return f"{safe_path} is not a regular file; refusing to {action} it."
    if exc.errno == errno.ENXIO:
        return f"{safe_path} is not a regular file; refusing to {action} it."
    return f"Cannot open {safe_path}: {printable(str(exc))}"


def _open_log_for_write(project_root: Path, rel_dir: "tuple[str, ...]", filename: str):
    """Safely create parent dirs and open `<project_root>/<rel_dir>/<filename>` for truncated write."""
    check_dir_chain(project_root, rel_dir, must_exist=False, error_cls=SafeIOError, purpose="write build log")
    current = project_root
    for part in rel_dir:
        current = current / part
        try:
            os.mkdir(current)
        except FileExistsError:
            pass
        except OSError as exc:
            raise SafeIOError(f"Cannot create {printable(str(current))}: {printable(str(exc))}") from exc
    check_dir_chain(project_root, rel_dir, must_exist=True, error_cls=SafeIOError, purpose="write build log")

    log_path = project_root.joinpath(*rel_dir, filename)
    # Never pass O_TRUNC before verifying S_ISREG on the opened descriptor (SEC-005).
    flags = (
        os.O_WRONLY
        | os.O_CREAT
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_BINARY", 0)
    )
    try:
        fd = open_nofollow(log_path, flags, 0o666)
    except OSError as exc:
        raise SafeIOError(_open_error_message(log_path, exc, "write")) from exc

    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise SafeIOError(f"{printable(str(log_path))} is not a regular file; refusing to write to it.")
        os.ftruncate(fd, 0)
    except BaseException:
        os.close(fd)
        raise

    return os.fdopen(fd, "w", encoding="utf-8", errors="replace", newline="\n")


def _read_fd_bounded(fd: int, max_bytes: int, *, from_end: bool) -> "tuple[bytes, bool]":
    if from_end:
        size = os.fstat(fd).st_size
        start = max(0, size - max_bytes)
        os.lseek(fd, start, os.SEEK_SET)
        chunks: list[bytes] = []
        total = 0
        while total < max_bytes:
            chunk = os.read(fd, min(65536, max_bytes - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        data = b"".join(chunks)
        truncated = start > 0
        if truncated:
            nl = data.find(b"\n")
            if nl != -1:
                data = data[nl + 1 :]
        return data, truncated

    chunks = []
    total = 0
    limit = max_bytes + 1
    while total < limit:
        chunk = os.read(fd, min(65536, limit - total))
        if not chunk:
            break
        chunks.append(chunk)
        total += len(chunk)
    truncated = total > max_bytes
    raw = b"".join(chunks)
    if truncated:
        raw = raw[:max_bytes]
    return raw, truncated


def _read_log_bytes(
    project_root: Path,
    rel_dir: "tuple[str, ...]",
    filename: str,
    max_bytes: int,
    *,
    from_end: bool,
) -> "tuple[bytes, bool]":
    """Read `<project_root>/<rel_dir>/<filename>` safely with bounded memory (SEC-005/006)."""
    check_dir_chain(project_root, rel_dir, must_exist=True, error_cls=SafeIOError, purpose="read build log")
    log_path = project_root.joinpath(*rel_dir, filename)
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_BINARY", 0)
    )
    try:
        fd = open_nofollow(log_path, flags)
    except FileNotFoundError as exc:
        raise SafeIOError(f"Build log not found: {printable(str(log_path))}") from exc
    except OSError as exc:
        raise SafeIOError(_open_error_message(log_path, exc, "read")) from exc

    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise SafeIOError(f"{printable(str(log_path))} is not a regular file; refusing to read it.")
        return _read_fd_bounded(fd, max_bytes, from_end=from_end)
    except OSError as exc:
        raise SafeIOError(f"Cannot read {printable(str(log_path))}: {printable(str(exc))}") from exc
    finally:
        os.close(fd)


def tail(path, n):
    """Return the last `n` lines from regular file `path`, or `[]` when missing/unsafe/non-positive."""
    if n <= 0:
        return []
    target = Path(path)
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_BINARY", 0)
    )
    try:
        fd = open_nofollow(target, flags)
    except (OSError, SafeIOError):
        return []
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return []
        data, _ = _read_fd_bounded(fd, MAX_TAIL_READ_BYTES, from_end=True)
    except OSError:
        return []
    finally:
        os.close(fd)
    return data.decode("utf-8", errors="replace").splitlines()[-n:]


# ── Bounded Output & Inspect Mode ────────────────────────────────────────────

def _emit_bounded(lines: "list[str]") -> None:
    """Print `lines` capped at `MAX_OUTPUT_CHARS` with a clear truncation notice."""
    emitted = 0
    for line in lines:
        chunk = line + "\n"
        if emitted + len(chunk) > MAX_OUTPUT_CHARS:
            remaining = MAX_OUTPUT_CHARS - emitted
            if remaining > 0:
                sys.stdout.write(chunk[:remaining])
                if not chunk[:remaining].endswith("\n"):
                    sys.stdout.write("\n")
            sys.stdout.write(f"... [output truncated at {MAX_OUTPUT_CHARS} chars]\n")
            return
        sys.stdout.write(chunk)
        emitted += len(chunk)


def _run_inspect_tail(project_root: Path, rel_dir: "tuple[str, ...]", filename: str, tail_n: int) -> int:
    log_path = project_root.joinpath(*rel_dir, filename)
    try:
        raw, truncated = _read_log_bytes(project_root, rel_dir, filename, MAX_TAIL_READ_BYTES, from_end=True)
    except SafeIOError as exc:
        print(f"Error: {printable(str(exc))}", file=sys.stderr)
        return 1
    lines = [_sanitize_output(ln) for ln in raw.decode("utf-8", errors="replace").splitlines()[-tail_n:]]
    out = [f"=== last {tail_n} lines: {printable(str(log_path))} ==="]
    if truncated:
        out.append(f"... [reading last {MAX_TAIL_READ_BYTES} bytes only] ...")
    out.extend(lines)
    _emit_bounded(out)
    return 0


def _run_inspect_grep(
    project_root: Path,
    rel_dir: "tuple[str, ...]",
    filename: str,
    *,
    pattern: str,
    ignore_case: bool,
    fixed_strings: bool,
    context: int,
    max_matches: int,
    tail_n: "int | None",
) -> int:
    log_path = project_root.joinpath(*rel_dir, filename)
    if fixed_strings:
        needle = pattern.casefold() if ignore_case else pattern
        matcher = lambda s: needle in (s.casefold() if ignore_case else s)  # noqa: E731
    else:
        try:
            compiled = _compile_grep_regex(pattern, ignore_case=ignore_case)
        except ValueError as exc:
            print(f"Error: {printable(str(exc))}", file=sys.stderr)
            return 2
        matcher = lambda s: compiled.search(s) is not None  # noqa: E731

    try:
        raw, byte_truncated = _read_log_bytes(project_root, rel_dir, filename, MAX_GREP_READ_BYTES, from_end=False)
    except SafeIOError as exc:
        print(f"Error: {printable(str(exc))}", file=sys.stderr)
        return 1

    all_lines = raw.decode("utf-8", errors="replace").splitlines()
    keep_cap = min(tail_n, max_matches) if tail_n is not None else max_matches
    if tail_n is not None:
        kept_deque: deque[int] = deque(maxlen=keep_cap)
        total_matches = 0
        for idx, raw_line in enumerate(all_lines):
            scan_line = strip_ansi(raw_line)[:MAX_SCAN_LINE_LEN]
            if matcher(scan_line):
                kept_deque.append(idx)
                total_matches += 1
        match_indices = list(kept_deque)
        omitted_matches = total_matches - len(match_indices)
    else:
        match_indices = []
        total_matches = 0
        for idx, raw_line in enumerate(all_lines):
            scan_line = strip_ansi(raw_line)[:MAX_SCAN_LINE_LEN]
            if matcher(scan_line):
                total_matches += 1
                if len(match_indices) < keep_cap:
                    match_indices.append(idx)
        omitted_matches = total_matches - len(match_indices)

    if total_matches == 0:
        msg = f"=== grep: 0 matches in {printable(str(log_path))} ==="
        out = [msg]
        if byte_truncated:
            out.append(f"... [scan truncated at {MAX_GREP_READ_BYTES} bytes] ...")
        _emit_bounded(out)
        return 0

    match_set = set(match_indices)
    ranges: list[tuple[int, int]] = []
    for idx in match_indices:
        lo = max(0, idx - context)
        hi = min(len(all_lines) - 1, idx + context)
        if ranges and lo <= ranges[-1][1] + 1:
            ranges[-1] = (ranges[-1][0], max(ranges[-1][1], hi))
        else:
            ranges.append((lo, hi))

    out = [f"=== grep: {total_matches} match(es) in {printable(str(log_path))} ==="]
    if byte_truncated:
        out.append(f"... [scan truncated at {MAX_GREP_READ_BYTES} bytes] ...")
    if omitted_matches > 0:
        where = "earlier" if tail_n is not None else "later"
        out.append(f"... [{omitted_matches} {where} match(es) omitted; showing {len(match_indices)}] ...")
    for r_i, (lo, hi) in enumerate(ranges):
        if r_i > 0:
            out.append("--")
        for idx in range(lo, hi + 1):
            sep = ":" if idx in match_set else "-"
            out.append(f"{idx + 1}{sep} {_sanitize_output(all_lines[idx])}")
    _emit_bounded(out)
    return 0


# ── Process Helpers ──────────────────────────────────────────────────────────

def should_echo(line: str, is_stderr: bool, verbosity: int) -> bool:
    if verbosity == 0:
        return False
    if is_stderr:
        return verbosity >= 1
    if verbosity >= 3:
        return True
    if verbosity == 2:
        return bool(FAILURE_PATTERNS.search(strip_ansi(line)))
    return False


MAKE_INSTALL_HINT = (
    "  Install GNU make:\n"
    "    Windows: winget install ezwinports.make   (or: scoop install make / choco install make)\n"
    "             Recipes also need a POSIX shell: Git for Windows' sh.exe.\n"
    "    macOS:   xcode-select --install   (or: brew install make)\n"
    "    Linux:   sudo apt install make    (or: dnf/pacman/apk equivalent)\n"
)


def find_make():
    """Return the path of a usable GNU make (env, config, then PATH), or None."""
    return find_tool("make")


def _pump(stream, is_stderr: bool, sink: queue.Queue) -> None:
    """Read lines from a pipe on a worker thread (select() cannot poll pipes on Windows)."""
    try:
        for line in iter(stream.readline, b""):
            sink.put((line, is_stderr))
    finally:
        sink.put((None, is_stderr))


# ── Argument Parsing ─────────────────────────────────────────────────────────

def _print_help() -> None:
    print("usage: bobp make [-h] [-v | -vv | -vvv] [-p PERSONA] <target> [make-args...]")
    print("       bobp make [-p PERSONA] --tail [N]")
    print("       bobp make [-p PERSONA] --grep PATTERN [-i] [-F] [-C N] [--max-matches M] [--tail N]")
    print()
    print("Run this project's own `make <target>`, capturing full output to")
    print("agents/<persona>/build.out (when --persona is set) or build/build.out.")
    print("clean/distclean requests stay memory-only and preserve existing persona logs.")
    print("Does not post to agents/CHAT.md.")
    print("To run the project Makefile's own `help` target, run: bobp make help")
    print()
    print("options:")
    print("  -h, --help             Show this wrapper help message and exit")
    print("  -v | -vv | -vvv        Stream stderr, stderr+failures, or all output live")
    print("  -p, --persona PERSONA  Write/inspect agents/<persona>/build.out")
    print(f"  --tail [N]             Inspect last N lines (default {DEFAULT_INSPECT_TAIL}, {MIN_INSPECT_TAIL}..{MAX_INSPECT_TAIL})")
    print("  --grep PATTERN         Search last captured log (regex unless -F)")
    print("  -i, --ignore-case      Case-insensitive --grep")
    print("  -F, --fixed-strings    Treat --grep PATTERN as a literal substring")
    print(f"  -C, --context N        Lines of context around --grep matches ({MIN_CONTEXT}..{MAX_CONTEXT})")
    print(f"  --max-matches M        Max --grep matches shown (default {DEFAULT_MAX_MATCHES}, {MIN_MAX_MATCHES}..{MAX_MAX_MATCHES})")
    print()
    print(EXIT_CODES_EPILOG, end="")


def _die_usage(message: str) -> None:
    _print_help()
    print(f"Error: {printable(message)}", file=sys.stderr)
    sys.exit(2)


def _need_arg_value(args: "list[str]", idx: int, flag: str) -> "tuple[str, int]":
    if idx + 1 >= len(args):
        _die_usage(f"{flag} requires a value.")
    return args[idx + 1], idx + 2


def parse_args(argv):
    """Parse leading wrapper flags, stopping at the first non-wrapper token for GNU make."""
    args = list(argv)
    verbosity = 0
    persona: str | None = None
    tail_n: int | None = None
    grep_pattern: str | None = None
    ignore_case = False
    fixed_strings = False
    context: int | None = None
    max_matches: int | None = None

    idx = 0
    while idx < len(args):
        tok = args[idx]
        if tok in ("-h", "--help"):
            _print_help()
            sys.exit(0)
        if re.fullmatch(r"-v{1,3}", tok):
            verbosity = len(tok) - 1
            idx += 1
        elif tok in ("-p", "--persona"):
            raw, idx = _need_arg_value(args, idx, tok)
            try:
                persona = validate_persona(raw)
            except ValueError as exc:
                _die_usage(str(exc))
        elif tok.startswith("--persona="):
            try:
                persona = validate_persona(tok.split("=", 1)[1])
            except ValueError as exc:
                _die_usage(str(exc))
            idx += 1
        elif tok == "--tail":
            if idx + 1 < len(args) and _INT_TOKEN_RE.fullmatch(args[idx + 1]):
                try:
                    tail_n = _parse_bounded_int(args[idx + 1], "--tail", MIN_INSPECT_TAIL, MAX_INSPECT_TAIL)
                except ValueError as exc:
                    _die_usage(str(exc))
                idx += 2
            else:
                tail_n = DEFAULT_INSPECT_TAIL
                idx += 1
        elif tok.startswith("--tail="):
            try:
                tail_n = _parse_bounded_int(tok.split("=", 1)[1], "--tail", MIN_INSPECT_TAIL, MAX_INSPECT_TAIL)
            except ValueError as exc:
                _die_usage(str(exc))
            idx += 1
        elif tok == "--grep":
            raw, idx = _need_arg_value(args, idx, tok)
            if not raw:
                _die_usage("--grep requires a non-empty pattern.")
            grep_pattern = raw
        elif tok.startswith("--grep="):
            raw = tok.split("=", 1)[1]
            if not raw:
                _die_usage("--grep requires a non-empty pattern.")
            grep_pattern = raw
            idx += 1
        elif tok in ("-i", "--ignore-case"):
            ignore_case = True
            idx += 1
        elif tok in ("-F", "--fixed-strings"):
            fixed_strings = True
            idx += 1
        elif tok in ("-C", "--context"):
            raw, idx = _need_arg_value(args, idx, tok)
            try:
                context = _parse_bounded_int(raw, tok, MIN_CONTEXT, MAX_CONTEXT)
            except ValueError as exc:
                _die_usage(str(exc))
        elif tok.startswith("--context="):
            try:
                context = _parse_bounded_int(tok.split("=", 1)[1], "--context", MIN_CONTEXT, MAX_CONTEXT)
            except ValueError as exc:
                _die_usage(str(exc))
            idx += 1
        elif tok == "--max-matches":
            raw, idx = _need_arg_value(args, idx, tok)
            try:
                max_matches = _parse_bounded_int(raw, "--max-matches", MIN_MAX_MATCHES, MAX_MAX_MATCHES)
            except ValueError as exc:
                _die_usage(str(exc))
        elif tok.startswith("--max-matches="):
            try:
                max_matches = _parse_bounded_int(
                    tok.split("=", 1)[1], "--max-matches", MIN_MAX_MATCHES, MAX_MAX_MATCHES
                )
            except ValueError as exc:
                _die_usage(str(exc))
            idx += 1
        else:
            break

    remaining = args[idx:]
    inspect_mode = tail_n is not None or grep_pattern is not None
    grep_only_used = ignore_case or fixed_strings or context is not None or max_matches is not None

    if grep_only_used and grep_pattern is None:
        _die_usage("-i, -F, -C/--context, and --max-matches require --grep.")

    if inspect_mode:
        if verbosity > 0:
            _die_usage("-v/-vv/-vvv cannot be combined with --tail or --grep.")
        if remaining:
            _die_usage("--tail and --grep cannot be combined with a make target or extra arguments.")
        return {
            "mode": "inspect",
            "persona": persona,
            "tail_n": tail_n,
            "grep_pattern": grep_pattern,
            "ignore_case": ignore_case,
            "fixed_strings": fixed_strings,
            "context": DEFAULT_CONTEXT if context is None else context,
            "max_matches": DEFAULT_MAX_MATCHES if max_matches is None else max_matches,
        }

    if not remaining:
        _die_usage("no make target specified.")

    return {
        "mode": "run",
        "verbosity": verbosity,
        "persona": persona,
        "target": remaining[0],
        "extra_args": remaining[1:],
    }


# ── Main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    opts = parse_args(sys.argv[1:])
    project_root = find_project_root()
    rel_dir, filename, log_path = _resolve_log_target(project_root, opts["persona"])

    if opts["mode"] == "inspect":
        if opts["grep_pattern"] is not None:
            rc = _run_inspect_grep(
                project_root,
                rel_dir,
                filename,
                pattern=opts["grep_pattern"],
                ignore_case=opts["ignore_case"],
                fixed_strings=opts["fixed_strings"],
                context=opts["context"],
                max_matches=opts["max_matches"],
                tail_n=opts["tail_n"],
            )
        else:
            rc = _run_inspect_tail(project_root, rel_dir, filename, opts["tail_n"])
        sys.exit(rc)

    verbosity = opts["verbosity"]
    target = opts["target"]
    extra_args = opts["extra_args"]

    # Inspect every argument: cleanup may follow another goal or a make option.
    # Conservatively include option operands named clean/distclean rather than
    # duplicating GNU make's parser. Assignments and similar names do not match.
    cleanup = any(arg in {"clean", "distclean"} for arg in [target, *extra_args])
    capture_label = "memory only (clean/distclean; no build log)" if cleanup else log_path

    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    header = f"=== make {target} @ {timestamp} ===\n"

    make_exe = find_make()
    if make_exe is None:
        print(missing_message("make"), file=sys.stderr)
        print(MAKE_INSTALL_HINT, file=sys.stderr, end="")
        sys.exit(127)

    cmd = [make_exe, target] + extra_args

    tail_buf: deque[str] = deque(maxlen=TAIL_LINES)
    tail_buf.append(header.rstrip("\r\n"))

    # Never create or hold a log inside a tree being cleaned, including on
    # failure; existing agents/<persona>/build.out stays untouched.
    try:
        capture = nullcontext() if cleanup else _open_log_for_write(project_root, rel_dir, filename)
    except SafeIOError as exc:
        print(f"Error: {printable(str(exc))}", file=sys.stderr)
        sys.exit(1)

    with capture as out_file:
        if out_file is not None:
            out_file.write(header)
            out_file.flush()

        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=project_root,
        )

        sink: queue.Queue = queue.Queue()
        threads = [
            threading.Thread(target=_pump, args=(proc.stdout, False, sink), daemon=True),
            threading.Thread(target=_pump, args=(proc.stderr, True, sink), daemon=True),
        ]
        for t in threads:
            t.start()

        open_streams = len(threads)
        while open_streams:
            line, is_stderr = sink.get()
            if line is None:
                open_streams -= 1
                continue
            decoded = line.decode(errors="replace")
            tail_buf.extend(decoded.splitlines())
            if out_file is not None:
                try:
                    out_file.write(decoded)
                    out_file.flush()
                except OSError:
                    pass
            if should_echo(decoded, is_stderr, verbosity):
                dest = sys.stderr if is_stderr else sys.stdout
                dest.write(decoded)
                dest.flush()

        proc.wait()
        exit_code = proc.returncode

    tail_lines = [_sanitize_output(line) for line in tail_buf]
    print(f"\n=== last {TAIL_LINES} lines: {capture_label} ===")
    print("\n".join(tail_lines))
    print(f"=== exit {exit_code} ===\n")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
