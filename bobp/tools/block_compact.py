"""Compact-blocking hook command shared across Claude Code, Gemini CLI, and Codex CLI.

TLDR:
    Single DRY hook target (`bobp block-compact`) invoked by PreCompact / PreCompress
    hooks across all three AI coding harnesses, plus `--on-stop` for Claude Code's
    `Stop` hook:
      - Default (`bobp block-compact`): reads optional hook JSON from stdin with a
        bounded non-blocking read (never hangs on unclosed/hostile pipes), records a
        per-session one-shot pending marker when `trigger == "auto"` with a validated
        `session_id`, leaves stdout empty, emits an action-first `/pack` ->
        `/clear` -> `/unpack` directive to stderr, and exits with status 2.
      - Stop hook (`bobp block-compact --on-stop`): consumes the one-shot pending
        marker for `session_id` (unless `stop_hook_active` is truthy) and emits
        `{"decision": "block", "reason": "..."}` on stdout so Claude immediately runs
        `/pack` and instructs the user to run `/clear` -> `/unpack`, then exits 0.
"""

import argparse
import io
import json
import os
import re
import queue
import select
import threading
import stat
import sys
import tempfile
from pathlib import Path

try:
    from ._common import open_nofollow
except ImportError:  # run directly as a script
    from _common import open_nofollow

MAX_STDIN_BYTES = 64 * 1024
_STDIN_FIRST_TIMEOUT_S = 0.05
_STDIN_NEXT_TIMEOUT_S = 0.02
_SESSION_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_STATE_DIR_ENV = "BOBP_COMPACT_STATE_DIR"

BLOCK_MESSAGE = (
    "Compaction is disabled by Bob Protocol (compacting degrades loaded skills "
    "and breaks active work threads).\n"
    "\n"
    "Do this instead:\n"
    "  1. Run /pack to save your persona checkpoint to "
    "agents/<persona>/state.md and agents/CHAT.md.\n"
    "  2. Run /clear to reset the context window cleanly.\n"
    "  3. Run /unpack (or *unpack) to restore your checkpoint and continue immediately.\n"
)

STOP_BLOCK_REASON = (
    "Context limit approaching — compaction was blocked by Bob Protocol. "
    "Run /pack now to save agents/<persona>/state.md and post a checkpoint "
    "to agents/CHAT.md, then stop and tell the user to run /clear followed by /unpack (or *unpack)."
)

_EPILOG = (
    "Exit codes:\n"
    "  0  Help displayed (-h / --help) or --on-stop hook completed\n"
    "  2  Compaction blocked (normal hook invocation) or invalid usage\n"
)


def _read_stdin_json() -> "dict[str, object] | None":
    """Read an optional bounded JSON object from stdin without blocking on open pipes."""
    stdin = sys.stdin
    if stdin is None:
        return None
    try:
        if stdin.isatty():
            return None
        fd = stdin.fileno()
    except (AttributeError, io.UnsupportedOperation, OSError, ValueError):
        return None

    chunks: list[bytes] = []
    total = 0
    if os.name == "posix":
        timeout = _STDIN_FIRST_TIMEOUT_S
        while total < MAX_STDIN_BYTES:
            try:
                ready, _, _ = select.select([fd], [], [], timeout)
            except (OSError, ValueError):
                return None
            if not ready:
                break
            try:
                data = os.read(fd, MAX_STDIN_BYTES - total)
            except OSError:
                return None
            if not data:
                break
            chunks.append(data)
            total += len(data)
            timeout = _STDIN_NEXT_TIMEOUT_S
    else:
        # select() cannot poll a pipe on Windows, and a plain os.read would block
        # forever when the harness leaves stdin open. Read on a daemon thread and
        # wait with the same first/next timeouts the POSIX branch uses.
        inbox: "queue.Queue[bytes | None]" = queue.Queue()

        def _pump() -> None:
            got = 0
            try:
                while got < MAX_STDIN_BYTES:
                    data = os.read(fd, MAX_STDIN_BYTES - got)
                    if not data:
                        break
                    got += len(data)
                    inbox.put(data)
            except (OSError, ValueError):
                pass
            finally:
                inbox.put(None)

        threading.Thread(target=_pump, daemon=True).start()
        timeout = _STDIN_FIRST_TIMEOUT_S
        while total < MAX_STDIN_BYTES:
            try:
                data = inbox.get(timeout=timeout)
            except queue.Empty:
                break
            if data is None:
                break
            chunks.append(data)
            total += len(data)
            timeout = _STDIN_NEXT_TIMEOUT_S

    if not chunks:
        return None
    try:
        parsed = json.loads(b"".join(chunks).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _valid_session_id(payload: "dict[str, object] | None") -> "str | None":
    """Extract and strictly validate `session_id` (SEC-005: no path traversal)."""
    if not payload:
        return None
    sid = payload.get("session_id")
    if not isinstance(sid, str) or sid in (".", ".."):
        return None
    if not _SESSION_ID_RE.fullmatch(sid):
        return None
    return sid


def _state_dir_path() -> Path:
    override = os.environ.get(_STATE_DIR_ENV, "").strip()
    if override:
        return Path(override)
    uid = str(os.getuid()) if hasattr(os, "getuid") else "user"
    return Path(tempfile.gettempdir()) / f"bobp-compact-{uid}"


def _verified_state_dir(*, create: bool) -> "Path | None":
    """Return the per-user marker directory only if it is a safe owned 0700 directory."""
    state_dir = _state_dir_path()
    try:
        if create:
            os.makedirs(state_dir, mode=0o700, exist_ok=True)
        st = os.lstat(state_dir)
    except OSError:
        return None

    if not stat.S_ISDIR(st.st_mode):
        return None
    if hasattr(os, "getuid"):
        if st.st_uid != os.getuid():
            return None
        if (st.st_mode & 0o077) != 0:
            try:
                os.chmod(state_dir, 0o700)
                st = os.lstat(state_dir)
            except OSError:
                return None
            if not stat.S_ISDIR(st.st_mode) or (st.st_mode & 0o077) != 0:
                return None
    return state_dir


def _mark_pending(session_id: str) -> None:
    """Safely write a one-shot pending marker for `session_id` (best-effort, fail-safe)."""
    state_dir = _verified_state_dir(create=True)
    if state_dir is None:
        return
    marker = state_dir / f"{session_id}.pending"
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = -1
    try:
        fd = open_nofollow(marker, flags, 0o600)
        if stat.S_ISREG(os.fstat(fd).st_mode):
            os.write(fd, b"1\n")
    except OSError:
        return
    finally:
        if fd != -1:
            try:
                os.close(fd)
            except OSError:
                pass


def _consume_pending(session_id: str) -> bool:
    """Atomically remove and return True if a pending regular marker exists for `session_id`."""
    state_dir = _verified_state_dir(create=False)
    if state_dir is None:
        return False
    marker = state_dir / f"{session_id}.pending"
    try:
        st = os.lstat(marker)
        if not stat.S_ISREG(st.st_mode):
            return False
        os.unlink(marker)
        return True
    except OSError:
        return False


def _run_on_stop() -> None:
    payload = _read_stdin_json()
    session_id = _valid_session_id(payload)
    if not session_id:
        sys.exit(0)
    if payload and payload.get("stop_hook_active"):
        # Clean up any marker re-created while /pack was running; never loop.
        _consume_pending(session_id)
        sys.exit(0)
    if _consume_pending(session_id):
        sys.stdout.write(json.dumps({"decision": "block", "reason": STOP_BLOCK_REASON}) + "\n")
        sys.stdout.flush()
    sys.exit(0)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="bobp block-compact",
        description=(
            "Block harness context compaction (PreCompact / PreCompress hook) "
            "and direct the user/agent to /pack -> /clear -> /unpack."
        ),
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--on-stop",
        action="store_true",
        help=(
            "Claude Code Stop hook mode: if auto-compaction was just blocked for this "
            "session, emit a one-shot block decision instructing Claude to run /pack."
        ),
    )
    args = parser.parse_args()
    if args.on_stop:
        _run_on_stop()

    payload = _read_stdin_json()
    if payload and payload.get("trigger") == "auto":
        session_id = _valid_session_id(payload)
        if session_id:
            _mark_pending(session_id)

    sys.stderr.write(BLOCK_MESSAGE)
    sys.stderr.flush()
    sys.exit(2)


if __name__ == "__main__":
    main()
