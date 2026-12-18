"""Shared helpers for bobp.tools scripts.

TLDR:
    find_project_root() locates the project a bobp tool is operating on by
    walking upward from the current working directory looking for an
    agents/ directory. Tool scripts used to derive this from __file__
    (assuming they lived at <project>/agents/tools/<script>.py); once they
    ship as installed package modules under bobp/tools/, __file__ points
    into site-packages instead, so cwd-based discovery is the only option
    that works both in editable dev installs and real installs.
    find_persona_dirs() lists the persona folders, agents/<name>/, identified
    by the state.md they hold (or, in older projects, a SKILL.md).
"""

import errno
import os
import secrets
import stat
import sys
import time
import unicodedata
from pathlib import Path


IS_WINDOWS = os.name == "nt"


class SafeIOError(Exception):
    """A project path or file failed SEC-005 safe-I/O validation."""


def printable(text: str, limit: int = 200) -> str:
    """Drop control and format characters and cap the length, for text echoed to a terminal.

    Names come from the project, which may be a cloned repository (SEC-007).
    """
    cleaned = "".join(ch for ch in text if not unicodedata.category(ch).startswith("C"))
    return cleaned if len(cleaned) <= limit else cleaned[:limit] + "..."


def is_junction(path) -> bool:
    """Return True if `path` is a Windows directory junction (Python 3.12+); False elsewhere."""
    return bool(getattr(os.path, "isjunction", lambda _p: False)(path))


def normalize_lf(text: str) -> str:
    """Normalise CRLF line endings to LF for cross-platform file comparison (ADR-AGS-4)."""
    return text.replace("\r\n", "\n")


def file_matches_lf(path: Path, expected_text: str, *, max_bytes: int = 1024 * 1024) -> bool:
    """True if `path` is a regular file (not a symlink) matching `expected_text` after CRLF->LF."""
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
    )
    try:
        fd = open_nofollow(path, flags)
    except OSError:
        return False
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            return False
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
            return False
        return normalize_lf(b"".join(chunks).decode("utf-8")) == normalize_lf(expected_text)
    except (OSError, UnicodeDecodeError):
        return False
    finally:
        os.close(fd)


def check_dir_chain(
    root: Path,
    rel_parts: "tuple[str, ...]",
    *,
    must_exist: bool = False,
    error_cls: "type[Exception]" = SafeIOError,
    purpose: str = "access files",
) -> None:
    """Verify every directory component in `rel_parts` under `root` is not a symlink, junction, or non-dir."""
    current = root
    for part in rel_parts:
        current = current / part
        try:
            st = os.lstat(current)
        except FileNotFoundError:
            if must_exist:
                raise error_cls(f"{printable(str(current))} does not exist.")
            return
        except OSError as exc:
            raise error_cls(
                f"Cannot inspect {printable(str(current))}: {printable(str(exc))}"
            ) from exc
        if stat.S_ISLNK(st.st_mode) or is_junction(current):
            raise error_cls(
                f"{printable(str(current))} is a symlink or junction; refusing to {purpose} through it."
            )
        if not stat.S_ISDIR(st.st_mode):
            raise error_cls(f"{printable(str(current))} exists and is not a directory.")


def dir_chain_is_safe(root: Path, rel_parts: "tuple[str, ...]") -> bool:
    """Boolean wrapper around `check_dir_chain` for non-fatal read paths (diff/pull)."""
    try:
        check_dir_chain(root, rel_parts, error_cls=SafeIOError)
    except SafeIOError:
        return False
    return True


def read_regular_strict(
    root: Path,
    rel_path: str,
    max_bytes: int,
    *,
    error_cls: "type[Exception]" = SafeIOError,
) -> "str | None":
    """Read a regular UTF-8 file under `root` without following symlinks or blocking (SEC-005).

    Returns `None` ONLY when the target file (or a parent directory on its path)
    does not exist (`FileNotFoundError`). Raises `error_cls` on invalid paths,
    symlinked parents or leaf (`ELOOP`), non-regular files (FIFO/dir/device),
    permission/read errors, files exceeding `max_bytes`, or invalid UTF-8.
    """
    parts = tuple(p for p in rel_path.split("/") if p)
    if not parts or any(p in (".", "..") for p in parts):
        raise error_cls(f"{printable(rel_path)} is not a valid project-relative path.")
    if len(parts) > 1:
        check_dir_chain(root, parts[:-1], error_cls=error_cls, purpose="read")
    target = root.joinpath(*parts)
    safe_rel = printable(rel_path)

    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    try:
        fd = open_nofollow(target, flags)
    except FileNotFoundError:
        return None
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise error_cls(f"{safe_rel} is a symlink; refusing to read or overwrite it.") from exc
        # Windows reports opening a directory as EACCES rather than EISDIR.
        if exc.errno == errno.EISDIR or (os.name == "nt" and os.path.isdir(target)):
            raise error_cls(f"{safe_rel} is not a regular file; refusing to read it.") from exc
        raise error_cls(f"Cannot open {safe_rel}: {printable(str(exc))}") from exc

    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise error_cls(f"{safe_rel} is not a regular file; refusing to read it.")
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
            raise error_cls(f"{safe_rel} exceeds the {max_bytes} byte safety limit.")
        raw = b"".join(chunks)
    except OSError as exc:
        raise error_cls(f"Cannot read {safe_rel}: {printable(str(exc))}") from exc
    finally:
        os.close(fd)

    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise error_cls(f"{safe_rel} is not valid UTF-8.") from exc


def read_regular_safe(root: Path, rel_path: str, max_bytes: int) -> "str | None":
    """Non-fatal wrapper around `read_regular_strict`: returns `None` on missing or unsafe files."""
    try:
        return read_regular_strict(root, rel_path, max_bytes, error_cls=SafeIOError)
    except SafeIOError:
        return None


# The record in <project>/agents/ of the bobp version and every path it installed.
INVENTORY_NAME = ".bobp-inventory"
EXIT_CODES_EPILOG = (
    "Exit codes:\n"
    "  0  Success\n"
    "  1  Failure\n"
    "  2  Invalid usage or confirmation required\n"
)


def ensure_utf8_streams() -> None:
    """Make stdout/stderr UTF-8 and unable to raise on an unencodable character.

    On Windows a redirected or piped stream defaults to the ANSI code page
    (cp1252), so printing an emoji from a chat message or a CHAT.md line raises
    UnicodeEncodeError after the work has already succeeded. Harmless elsewhere.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def open_nofollow(path, flags: int, mode: int = 0o777) -> int:
    """`os.open` that never opens through a symlink, on every platform (SEC-005/006).

    POSIX gets this atomically from O_NOFOLLOW (the caller's flags already carry
    it). Windows has no O_NOFOLLOW, so a symlink or junction at the leaf is
    refused up front with the same ELOOP error, followed by a post-open
    `os.path.samestat(fstat, lstat)` identity check to narrow TOCTOU races.
    """
    if not hasattr(os, "O_NOFOLLOW"):
        if stat.S_ISLNK(_lstat_mode(path)) or is_junction(path):
            raise OSError(errno.ELOOP, "Too many levels of symbolic links", os.fspath(path))
        fd = os.open(path, flags, mode)
        try:
            st_fd = os.fstat(fd)
            st_path = os.lstat(path)
            if (
                stat.S_ISLNK(st_path.st_mode)
                or is_junction(path)
                or not os.path.samestat(st_fd, st_path)
            ):
                raise OSError(errno.ELOOP, "Too many levels of symbolic links", os.fspath(path))
        except OSError as exc:
            os.close(fd)
            if exc.errno == errno.ELOOP:
                raise
            raise OSError(errno.ELOOP, "Too many levels of symbolic links", os.fspath(path)) from exc
        except BaseException:
            os.close(fd)
            raise
        return fd
    return os.open(path, flags, mode)


def _lstat_mode(path) -> int:
    try:
        return os.lstat(path).st_mode
    except OSError:
        return 0  # missing or unreadable: let os.open report it


def replace_with_retry(src, dst, *, attempts: int = 12, delay: float = 0.05) -> None:
    """`os.replace` that rides out Windows' transient sharing violations.

    On Windows a freshly written file or directory tree is often held open for a
    moment by Defender or the search indexer, so renaming it fails with
    PermissionError (WinError 5/32) until the scanner lets go. POSIX never hits
    this, and there the first attempt always succeeds. Backs off up to ~5 s.
    """
    for attempt in range(attempts):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if not IS_WINDOWS or attempt == attempts - 1:
                raise
            time.sleep(delay * (attempt + 1))


def default_file_mode() -> int:
    """The permissions an ordinary new file gets under the caller's umask."""
    mask = os.umask(0)
    os.umask(mask)
    return 0o666 & ~mask


def write_text_safely(
    path: Path,
    text: str,
    newline: "str | None" = "\n",
    *,
    mode: "int | None" = None,
) -> None:
    """Write `text` to `path` without ever writing through a symlink at `path`.

    The project may be a cloned repository that planted a symlink where bobp
    writes (SEC-006). The text goes to a fresh, randomly named file in the same
    directory (created exclusively), which is then renamed over `path`; a rename
    replaces a symlink itself and never its target, and readers never see a
    half-written file. When `mode` is given on POSIX, the temp file is created
    and `fchmod`ed to `mode` before any bytes are written or renamed into place.
    Otherwise an existing regular file keeps its permissions and a new one gets
    the usual permissions for the caller's umask.
    """
    if mode is not None:
        keep: "int | None" = mode
        open_mode = mode if not IS_WINDOWS else 0o666
    else:
        try:
            info = os.lstat(path)
            keep = stat.S_IMODE(info.st_mode) if stat.S_ISREG(info.st_mode) else None
        except OSError:
            keep = None
        open_mode = 0o666
    tmp = path.parent / f".{path.name}.{secrets.token_hex(8)}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(tmp, flags, open_mode)  # the umask applies; mkstemp would force 600
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline=newline) as handle:
            if keep is not None and hasattr(os, "fchmod"):
                os.fchmod(handle.fileno(), keep)  # before any content is written
            handle.write(text)
        replace_with_retry(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def find_project_root_or_none(start: "Path | None" = None) -> "Path | None":
    """Walk upward from `start` (default: cwd) for a directory containing agents/."""
    current = (start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / "agents").is_dir():
            return candidate
    return None


def find_project_root(start: "Path | None" = None) -> Path:
    """Like find_project_root_or_none, but exit with an error when there is no project."""
    root = find_project_root_or_none(start)
    if root is None:
        current = (start or Path.cwd()).resolve()
        print(f"Error: Could not find agents/ directory from {printable(str(current))}", file=sys.stderr)
        sys.exit(1)
    return root


# Directories under agents/ that are never personas.
NON_PERSONA_DIRS = frozenset({"skills", "templates", "chat_archive", "tools"})


def find_persona_dirs(agents_dir: Path) -> list[tuple[str, Path]]:
    """Find persona folders: agents/<name>/ directories holding persona memory.

    A persona's memory (state.md) lives in agents/<name>/; its SKILL.md lives in
    .claude/skills/<name>/. A folder that still holds a SKILL.md (older layout)
    also counts, so a project can be found before it is migrated.
    """
    personas = []
    for item in sorted(agents_dir.iterdir()):
        if item.name in NON_PERSONA_DIRS or item.name.startswith("."):
            continue
        if item.is_dir() and ((item / "state.md").exists() or (item / "SKILL.md").exists()):
            personas.append((item.name, item))
    return personas
