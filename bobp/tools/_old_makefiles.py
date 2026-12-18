"""Remove what the old `make install_bob` put in a project root.

TLDR:
    Releases before 0.1.0 installed bobp's own Makefile into the project: as
    `Makefile` (renaming an existing one to `Makefile.prj` in some versions) or
    as `Makefile.bob` with `include Makefile.bob` added to the project's
    Makefile. Those targets run scripts that no longer exist. remove_old_makefiles()
    deletes only files carrying all of bobp's MARKERS, takes the include line out,
    and renames Makefile.prj back when deleting bobp's Makefile left no Makefile.
    Links are never followed; unreadable files are reported and left alone.
"""

import os
import stat
from pathlib import Path

from ._common import open_nofollow, replace_with_retry, write_text_safely
from ._skill_layout import Action

MARKERS = ("MKF_ACTIVE", "agents/tools/mkf.py", "install_bob:")
INCLUDE_LINES = frozenset({"include Makefile.bob", "-include Makefile.bob"})
MAX_BYTES = 1024 * 1024


def _read(path: Path) -> "str | None":
    """Exact text of a small regular file (never through a link), else None."""
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    try:
        fd = open_nofollow(path, flags)
    except OSError:
        return None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
            return None
        with os.fdopen(fd, "rb", closefd=False) as handle:
            return handle.read(MAX_BYTES).decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    finally:
        os.close(fd)


def _is_bobp_makefile(text: "str | None") -> bool:
    return text is not None and all(marker in text for marker in MARKERS)


def _without_include(text: str) -> str:
    return "".join(
        line for line in text.splitlines(keepends=True) if line.strip() not in INCLUDE_LINES
    )


def remove_old_makefiles(project: Path, dry_run: bool = False) -> "list[Action]":
    makefile, bob, prj = (project / n for n in ("Makefile", "Makefile.bob", "Makefile.prj"))
    actions: "list[Action]" = []

    bob_text = _read(bob)
    if os.path.lexists(bob) and not _is_bobp_makefile(bob_text):
        # Not recognisably ours, so the line that includes it stays too.
        return [Action("skipped", "Makefile.bob", "not recognised as bobp's; left alone")]
    if bob_text is not None:
        actions.append(Action("remove", "Makefile.bob", "old bobp Makefile"))
        if not dry_run:
            bob.unlink()

    removed_main = _is_bobp_makefile(_read(makefile))
    if removed_main:
        actions.append(Action("remove", "Makefile", "old bobp Makefile"))
        if not dry_run:
            makefile.unlink()

    restore = removed_main and _read(prj) is not None
    for path in (makefile, prj):
        if path == makefile and removed_main:
            continue
        text = _read(path)
        if text is None or _without_include(text) == text:
            continue
        actions.append(Action("replace", path.name, "removed 'include Makefile.bob'"))
        if not dry_run:
            mode = stat.S_IMODE(os.lstat(path).st_mode)
            write_text_safely(path, _without_include(text))
            os.chmod(path, mode)

    if restore:
        actions.append(Action("remove", "Makefile.prj", "your Makefile, renamed by an old install"))
        actions.append(Action("create", "Makefile", "renamed back from Makefile.prj"))
        if not dry_run:
            replace_with_retry(prj, makefile)
    return actions
