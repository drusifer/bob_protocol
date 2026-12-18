"""The one record of what bobp installed in a project: agents/.bobp-inventory.

TLDR:
    Line 1 is "version: <bobp version>"; every other line is a project-relative
    path bobp installed (a skill directory, a persona subagent or a file under
    agents/). Each placement step replaces its own section with replace().
    A project that has no inventory yet is read from the four older records
    (LEGACY_RECORDS), which update then deletes. The record comes from the
    project, so it is read as a small regular file without following links,
    and callers validate every path before using it.
"""

import os
import stat
from pathlib import Path
from typing import Callable, Iterable

from ._common import INVENTORY_NAME, open_nofollow, write_text_safely

LEGACY_RECORDS = (".bobp-version", ".bobp-skills", ".bobp-subagents", ".bobp-files")
MAX_BYTES = 64 * 1024
MAX_PATH_LENGTH = 200
_VERSION_PREFIX = "version:"


def read_lines(path: Path) -> "list[str]":
    """Lines of a small regular file, never following a link; anything else -> empty."""
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    try:
        fd = open_nofollow(path, flags)
    except OSError:
        return []
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return []
        raw = b""
        while len(raw) <= MAX_BYTES:
            chunk = os.read(fd, MAX_BYTES + 1 - len(raw))
            if not chunk:
                break
            raw += chunk
    except OSError:
        return []
    finally:
        os.close(fd)
    if len(raw) > MAX_BYTES:
        return []
    return [line.strip() for line in raw.decode("utf-8", errors="replace").splitlines()]


def read(agents_dir: Path) -> "tuple[str, set[str]]":
    """(recorded version or "", installed paths). Missing, hostile or oversized -> empty."""
    path = agents_dir / INVENTORY_NAME
    if os.path.lexists(path):
        lines = read_lines(path)
        version = ""
        if lines and lines[0].startswith(_VERSION_PREFIX):
            version, lines = lines[0][len(_VERSION_PREFIX):].strip(), lines[1:]
        return version, {line for line in lines if 0 < len(line) <= MAX_PATH_LENGTH}
    version_lines, skills, subagents, files = (read_lines(agents_dir / n) for n in LEGACY_RECORDS)
    paths = {f".agents/skills/{name}" for name in skills if name} | set(subagents) | set(files)
    return (version_lines or [""])[0], {p for p in paths if 0 < len(p) <= MAX_PATH_LENGTH}


def _write(agents_dir: Path, version: str, paths: Iterable[str]) -> None:
    """Write atomically, replacing a link in its place and never writing through it."""
    agents_dir.mkdir(parents=True, exist_ok=True)
    body = "".join(f"{path}\n" for path in sorted(set(paths)))
    write_text_safely(agents_dir / INVENTORY_NAME, f"{_VERSION_PREFIX} {version}\n{body}")


def replace(agents_dir: Path, in_section: Callable[[str], bool], entries: Iterable[str]) -> None:
    """Swap the paths of one section for `entries`, leaving the rest as recorded."""
    version, paths = read(agents_dir)
    _write(agents_dir, version, [p for p in paths if not in_section(p)] + list(entries))


def set_version(agents_dir: Path, version: str) -> None:
    _write(agents_dir, version, read(agents_dir)[1])


def old_records(agents_dir: Path) -> "list[Path]":
    """The superseded record files still present."""
    return [agents_dir / name for name in LEGACY_RECORDS if os.path.lexists(agents_dir / name)]
