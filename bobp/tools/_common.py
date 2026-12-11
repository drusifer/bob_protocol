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

import os
import secrets
import stat
import sys
from pathlib import Path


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
