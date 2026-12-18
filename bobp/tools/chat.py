#!/usr/bin/env python3
"""
CLI tool for appending formatted messages to agents/CHAT.md.

TLDR:
    Provides a simple command-line interface for posting messages to the shared
    CHAT.md communication log used by AI agents in the project. Each message is
    stamped with a timestamp, persona, command prefix, and optional recipient list.
    Key function: main() — parses arguments and posts a formatted message entry
    to agents/CHAT.md, enforcing a 512-character message limit. Concurrent callers
    coordinate via stdlib-only Drop-and-Drain leader election: each caller drops
    an atomic timestamped `.msg` file into `agents/.chat-inbox/` and attempts a
    single non-blocking `fcntl.flock(LOCK_EX | LOCK_NB)` on `agents/CHAT.md`.
    Losers exit 0 immediately; the single elected leader drains all pending `.msg`
    files in timestamp order, regenerates `agents/CHAT.diagram.md` once for the
    batch via chat_diagram.regenerate(), removes the empty inbox directory, and
    re-checks after unlock so no message can ever be stranded.
    Role in the system: consumed by make.py (bobp's `bobp make` wrapper, which
    calls it to post build status) and invoked directly by agents or developers
    to coordinate via the chat log.

"""

import argparse
import contextlib
import datetime
import errno
import os
import secrets
import stat
import sys
import time
from pathlib import Path

try:
    import fcntl
    msvcrt = None
except ImportError:  # Windows: no fcntl, use msvcrt byte-range locking
    fcntl = None
    import msvcrt

try:
    from . import chat_diagram  # imported as bobp.tools.chat
    from ._common import SafeIOError, find_project_root, is_junction, open_nofollow, printable, replace_with_retry
except ImportError:
    import chat_diagram  # run directly as a script
    from _common import SafeIOError, find_project_root, is_junction, open_nofollow, printable, replace_with_retry


INBOX_DIR_NAME = ".chat-inbox"
MAX_MSG_BYTES = 16 * 1024
MAX_DROP_RETRIES = 4


def is_make_build(persona, cmd):
    """Return whether this message is bobp make's build-status chat entry."""
    return persona.lower() == "make" and cmd.lstrip("*").lower() == "build"


def entry_is_make_build(entry_text):
    """Detect whether a formatted chat entry is a make build-status entry."""
    first_line = next((line for line in entry_text.splitlines() if line.startswith("[")), "")
    return "[**make**]" in first_line and "build" in first_line


def last_entry_is_make_build(content):
    """Detect whether the final chat entry is a make build-status entry."""
    marker = "\n---\n["
    start = content.rfind(marker)
    if start == -1:
        return False

    return entry_is_make_build(content[start + 1 :])


def _write_all(fd: int, data: bytes) -> None:
    """Write every byte in `data` to `fd`, looping on partial writes."""
    view = memoryview(data)
    written = 0
    while written < len(view):
        n = os.write(fd, view[written:])
        if n <= 0:
            raise OSError("short write")
        written += n


def _validate_dir(path: Path, *, must_exist: bool) -> bool:
    """Verify `path` is a real directory (not a symlink or non-dir) per SEC-005.

    Returns True if `path` exists as a real directory, False if it does not
    exist and `must_exist` is False.
    """
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        if must_exist:
            raise SafeIOError(f"{printable(str(path))} does not exist.")
        return False
    except OSError as exc:
        raise SafeIOError(f"Cannot inspect {printable(str(path))}: {printable(str(exc))}") from exc

    if stat.S_ISLNK(st.st_mode) or is_junction(path):
        raise SafeIOError(f"{printable(str(path))} is a symlink or junction; refusing to write through it.")
    if not stat.S_ISDIR(st.st_mode):
        raise SafeIOError(f"{printable(str(path))} exists and is not a directory.")
    return True


def _validate_chat_file_not_symlink(chat_md: Path) -> None:
    """Fail closed if `chat_md` already exists as a symlink or non-regular file."""
    try:
        st = os.lstat(chat_md)
    except FileNotFoundError:
        return
    except OSError as exc:
        raise SafeIOError(f"Cannot inspect {printable(str(chat_md))}: {printable(str(exc))}") from exc

    if stat.S_ISLNK(st.st_mode):
        raise SafeIOError(f"{printable(str(chat_md))} is a symlink; refusing to write through it.")
    if not stat.S_ISREG(st.st_mode):
        raise SafeIOError(f"{printable(str(chat_md))} is not a regular file; refusing to write to it.")


# Windows byte-range locks are mandatory, so lock one byte far past EOF where no
# reader or writer of CHAT.md ever touches; the lock only elects the leader.
_WIN_LOCK_OFFSET = 0x7FFFFFFF


def _try_lock(fd: int) -> None:
    """Take the exclusive non-blocking leader lock on `fd`; raise BlockingIOError if held."""
    if fcntl is not None:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return
    try:
        os.lseek(fd, _WIN_LOCK_OFFSET, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    except OSError as exc:
        if exc.errno in (errno.EACCES, errno.EDEADLOCK):
            raise BlockingIOError(exc.errno, "leader lock held") from exc
        raise
    finally:
        os.lseek(fd, 0, os.SEEK_SET)


def _unlock(fd: int) -> None:
    """Release the leader lock taken by `_try_lock`."""
    if fcntl is not None:
        fcntl.flock(fd, fcntl.LOCK_UN)
        return
    try:
        os.lseek(fd, _WIN_LOCK_OFFSET, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    except OSError:
        pass  # closing the fd releases it anyway
    finally:
        os.lseek(fd, 0, os.SEEK_SET)


def _open_chat_fd(chat_md: Path) -> int:
    """Open `chat_md` for read/write (creating if missing), refusing symlinks/non-regular files."""
    flags = (
        os.O_RDWR
        | os.O_CREAT
        | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )
    try:
        fd = open_nofollow(chat_md, flags, 0o666)
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise SafeIOError(
                f"{printable(str(chat_md))} is a symlink; refusing to write through it."
            ) from exc
        if exc.errno == errno.EISDIR:
            raise SafeIOError(
                f"{printable(str(chat_md))} is not a regular file; refusing to write to it."
            ) from exc
        raise SafeIOError(f"Cannot open {printable(str(chat_md))}: {printable(str(exc))}") from exc

    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise SafeIOError(
                f"{printable(str(chat_md))} is not a regular file; refusing to write to it."
            )
    except BaseException:
        os.close(fd)
        raise
    return fd


def _drop_message(inbox_dir: Path, payload: bytes) -> Path:
    """Atomically write `payload` to `<inbox_dir>/<ns>-<pid>-<rand>.msg` via `.tmp` + `os.replace`."""
    open_flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)

    for attempt in range(MAX_DROP_RETRIES):
        _validate_dir(inbox_dir, must_exist=False)
        try:
            os.mkdir(inbox_dir, 0o700)
        except FileExistsError:
            if not _validate_dir(inbox_dir, must_exist=False):
                continue
        except PermissionError:
            if os.name == "nt" and attempt < MAX_DROP_RETRIES - 1:
                time.sleep(0.01 * (attempt + 1))
                continue
            raise

        stamp = f"{time.time_ns():020d}-{os.getpid()}-{secrets.token_hex(6)}"
        tmp_path = inbox_dir / f".{stamp}.tmp"
        msg_path = inbox_dir / f"{stamp}.msg"

        try:
            tmp_fd = os.open(tmp_path, open_flags, 0o600)
        except FileNotFoundError:
            # Benign race: a finishing leader removed the empty inbox right after mkdir.
            continue
        except OSError as exc:
            if exc.errno == errno.ELOOP:
                raise SafeIOError(
                    f"{printable(str(tmp_path))} is a symlink; refusing to write through it."
                ) from exc
            raise SafeIOError(
                f"Cannot create message file in {printable(str(inbox_dir))}: {printable(str(exc))}"
            ) from exc

        try:
            try:
                _write_all(tmp_fd, payload)
            finally:
                os.close(tmp_fd)
            replace_with_retry(tmp_path, msg_path)
            return msg_path
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(tmp_path)
            raise

    raise SafeIOError(f"Could not drop message into {printable(str(inbox_dir))}.")


def _list_msg_files(inbox_dir: Path) -> "list[Path]":
    """Return sorted `*.msg` paths in `inbox_dir`, verifying `inbox_dir` is not a symlink."""
    if not _validate_dir(inbox_dir, must_exist=False):
        return []
    try:
        with os.scandir(inbox_dir) as it:
            names = sorted(entry.name for entry in it if entry.name.endswith(".msg"))
    except FileNotFoundError:
        return []
    return [inbox_dir / name for name in names]


def _has_pending_messages(inbox_dir: Path) -> bool:
    """Return True if `inbox_dir` exists and contains at least one `*.msg` file."""
    if not _validate_dir(inbox_dir, must_exist=False):
        return False
    try:
        with os.scandir(inbox_dir) as it:
            return any(entry.name.endswith(".msg") for entry in it)
    except FileNotFoundError:
        return False


def _read_msg_safely(msg_path: Path) -> "str | None":
    """Read a queued `.msg` file safely (O_NOFOLLOW | O_NONBLOCK, S_ISREG, <= MAX_MSG_BYTES)."""
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    try:
        fd = open_nofollow(msg_path, flags)
    except FileNotFoundError:
        return None
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise SafeIOError(
                f"{printable(str(msg_path))} is a symlink; refusing to read it."
            ) from exc
        if exc.errno == errno.EISDIR:
            raise SafeIOError(
                f"{printable(str(msg_path))} is not a regular file; refusing to read it."
            ) from exc
        raise SafeIOError(f"Cannot open {printable(str(msg_path))}: {printable(str(exc))}") from exc

    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise SafeIOError(
                f"{printable(str(msg_path))} is not a regular file; refusing to read it."
            )
        chunks: list[bytes] = []
        total = 0
        limit = MAX_MSG_BYTES + 1
        while total < limit:
            chunk = os.read(fd, min(65536, limit - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        if total > MAX_MSG_BYTES:
            raise SafeIOError(
                f"{printable(str(msg_path))} exceeds the {MAX_MSG_BYTES} byte safety limit."
            )
        raw = b"".join(chunks)
    except OSError as exc:
        raise SafeIOError(f"Cannot read {printable(str(msg_path))}: {printable(str(exc))}") from exc
    finally:
        os.close(fd)

    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise SafeIOError(f"{printable(str(msg_path))} is not valid UTF-8.") from exc


def _apply_entry_locked(fd: int, entry_text: str, *, allow_replace_make_build: bool = True) -> str:
    """Append `entry_text` (or replace the trailing make-build entry in-place) on locked `fd`."""
    if allow_replace_make_build and entry_is_make_build(entry_text):
        os.lseek(fd, 0, os.SEEK_SET)
        chunks: list[bytes] = []
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            chunks.append(chunk)
        content = b"".join(chunks).decode("utf-8", errors="replace")
        if last_entry_is_make_build(content):
            marker = "\n---\n["
            start = content.rfind(marker)
            updated = (content[:start] + entry_text).encode("utf-8")
            os.lseek(fd, 0, os.SEEK_SET)
            _write_all(fd, updated)
            os.ftruncate(fd, len(updated))
            return "Replaced last make build message in"

    os.lseek(fd, 0, os.SEEK_END)
    _write_all(fd, entry_text.encode("utf-8"))
    return "Appended to"


def _try_remove_empty_inbox(inbox_dir: Path) -> None:
    """Remove `inbox_dir` if empty; silently ignore non-empty or already-removed races."""
    if not _validate_dir(inbox_dir, must_exist=False):
        return
    with contextlib.suppress(OSError):
        os.rmdir(inbox_dir)


def _regenerate_diagram_safely(chat_md: Path) -> None:
    """Best-effort regeneration of `CHAT.diagram.md` next to `chat_md`."""
    diagram_file = chat_md.with_name("CHAT.diagram.md")
    try:
        _validate_chat_file_not_symlink(diagram_file)
        chat_diagram.regenerate(chat_md, diagram_file)
    except Exception as exc:  # best-effort: never let diagram rendering block a chat post
        print(f"Warning: could not regenerate {printable(str(diagram_file))}: {printable(str(exc))}")


def write_message(chat_file, formatted_line, overwrite_last_make_build, *, regenerate_diagram=True):
    """Post `formatted_line` to `chat_file` using Drop-and-Drain leader election."""
    chat_md = Path(chat_file)
    _validate_dir(chat_md.parent, must_exist=True)
    _validate_chat_file_not_symlink(chat_md)

    inbox_dir = chat_md.parent / INBOX_DIR_NAME
    own_msg_path = _drop_message(inbox_dir, formatted_line.encode("utf-8"))

    fd = _open_chat_fd(chat_md)
    try:
        try:
            _try_lock(fd)
        except BlockingIOError:
            # Another process is already the active leader and will drain our `.msg`.
            return "Appended to"

        own_action = "Appended to"
        while True:
            drained_any = False
            try:
                while True:
                    msg_files = _list_msg_files(inbox_dir)
                    if not msg_files:
                        break
                    for msg_path in msg_files:
                        payload_text = _read_msg_safely(msg_path)
                        if payload_text is None:
                            continue
                        allow_replace = (
                            overwrite_last_make_build if msg_path == own_msg_path else True
                        )
                        action = _apply_entry_locked(
                            fd,
                            payload_text,
                            allow_replace_make_build=allow_replace,
                        )
                        if msg_path == own_msg_path:
                            own_action = action
                        with contextlib.suppress(FileNotFoundError):
                            os.unlink(msg_path)
                        drained_any = True

                if drained_any and regenerate_diagram:
                    _regenerate_diagram_safely(chat_md)

                _try_remove_empty_inbox(inbox_dir)
            finally:
                _unlock(fd)

            # Post-unlock race guard: re-elect once if a loser dropped a `.msg` right before LOCK_UN.
            if not _has_pending_messages(inbox_dir):
                break
            try:
                _try_lock(fd)
            except BlockingIOError:
                break

        return own_action
    finally:
        os.close(fd)


def main():
    from ._common import EXIT_CODES_EPILOG, ensure_utf8_streams

    ensure_utf8_streams()  # `python -m bobp.tools.chat` (used by `bobp make`) bypasses bobp.cli

    parser = argparse.ArgumentParser(
        prog="bobp chat",
        description="Append a message to agents/CHAT.md",
        epilog=EXIT_CODES_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("message", help="The message content max 512 characters")
    parser.add_argument("--persona", "-p", default=os.environ.get("USER") or os.environ.get("USERNAME") or "User", help="Persona name (default: $USER)")
    parser.add_argument("--cmd", "-c", default="chat", help="Command prefix (default: chat)")
    parser.add_argument("--to", "-t", action="append", help="Name of intended recipient. Can be provided multiple times. (default: all)")

    args = parser.parse_args()

    # CHAT.md lives at <project_root>/agents/CHAT.md; project_root is found by
    # walking up from cwd, not from this script's install location.
    chat_file = str(find_project_root() / "agents" / "CHAT.md")

    timestamp = datetime.datetime.now().strftime("<small>%Y-%m-%d %H:%M:%S</small>")

    if len(args.message) > 512:
        print("Error: Message exceeds 512 characters. Use a Markdown file for longer messages. Then use chat to send the location of the file and a short summary.")
        sys.exit(1)

    # Format: [DATETIME] [Persona] *cmd message
    # If cmd doesn't start with *, add it
    cmd = args.cmd
    if not cmd.startswith("*"):
        cmd = "*" + cmd

    # Handle list of recipients or default to "all"
    to = ','.join(args.to) if args.to else "all"

    formatted_line = f"\n---\n[{timestamp}] [**{args.persona}**]->[**{to}**] {cmd}*:\n {args.message}\n"

    try:
        action = write_message(
            chat_file,
            formatted_line,
            overwrite_last_make_build=is_make_build(args.persona, cmd),
        )
    except (SafeIOError, OSError) as exc:
        print(f"Error: {printable(str(exc))}", file=sys.stderr)
        sys.exit(1)

    print(f"{action} {printable(chat_file)}:")
    print(formatted_line.strip())


if __name__ == "__main__":
    main()
