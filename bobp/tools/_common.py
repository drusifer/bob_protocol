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
import unicodedata
from pathlib import Path


class SafeIOError(Exception):
    """A project path or file failed SEC-005 safe-I/O validation."""


def printable(text: str, limit: int = 200) -> str:
    """Drop control and format characters and cap the length, for text echoed to a terminal.

    Names come from the project, which may be a cloned repository (SEC-007).
    """
    cleaned = "".join(ch for ch in text if not unicodedata.category(ch).startswith("C"))
    return cleaned if len(cleaned) <= limit else cleaned[:limit] + "..."


def check_dir_chain(
    root: Path,
    rel_parts: "tuple[str, ...]",
    *,
    must_exist: bool = False,
    error_cls: "type[Exception]" = SafeIOError,
    purpose: str = "access files",
) -> None:
    """Verify every directory component in `rel_parts` under `root` is not a symlink or non-dir."""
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
        if stat.S_ISLNK(st.st_mode):
            raise error_cls(
                f"{printable(str(current))} is a symlink; refusing to {purpose} through it."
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

    flags = os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(target, flags)
    except FileNotFoundError:
        return None
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise error_cls(f"{safe_rel} is a symlink; refusing to read or overwrite it.") from exc
        if exc.errno == errno.EISDIR:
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


def default_file_mode() -> int:
    """The permissions an ordinary new file gets under the caller's umask."""
    mask = os.umask(0)
    os.umask(mask)
    return 0o666 & ~mask


def write_text_safely(path: Path, text: str, newline: "str | None" = None) -> None:
    """Write `text` to `path` without ever writing through a symlink at `path`.

    The project may be a cloned repository that planted a symlink where bobp
    writes (SEC-006). The text goes to a fresh, randomly named file in the same
    directory (created exclusively), which is then renamed over `path`; a rename
    replaces a symlink itself and never its target, and readers never see a
    half-written file. An existing regular file keeps its permissions; a new one
    gets the usual permissions for the caller's umask.
    """
    try:
        info = os.lstat(path)
        keep = stat.S_IMODE(info.st_mode) if stat.S_ISREG(info.st_mode) else None
    except OSError:
        keep = None
    tmp = path.parent / f".{path.name}.{secrets.token_hex(8)}.tmp"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(tmp, flags, 0o666)  # the umask applies; mkstemp would force 600
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline=newline) as handle:
            if keep is not None and hasattr(os, "fchmod"):
                os.fchmod(handle.fileno(), keep)  # before any content is written
            handle.write(text)
        os.replace(tmp, path)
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
        print(f"Error: Could not find agents/ directory from {current}", file=sys.stderr)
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
