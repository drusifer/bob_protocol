"""Expose bobp's skills to Claude Code, which only reads .claude/skills/.

TLDR:
    expose_skills() gives every packaged skill an entry .claude/skills/<name>:
    a relative symlink to ../../.agents/skills/<name>, or a real copy where the
    platform cannot make symlinks. remove_retired() removes the entries of
    skills bobp no longer ships. Both return the plan and write nothing in a
    dry run. A second run has nothing to do.

    Ownership: the inventory lists `.claude/skills/<name>` for a link and
    `.claude/skills/<name>/SKILL.md` for a copy. Only those, links into
    bobp's own directories, and directories identical to the packaged skill are
    ever replaced; anything else under .claude/skills/ is the project's.

    Safety: a working entry is never removed before its replacement exists, and
    nothing is written through a symlinked .claude or .claude/skills.
"""

import os
import shutil
from pathlib import Path

from . import _inventory
from . import _skill_layout as layout
from ._common import is_junction
from ._skill_layout import Action

SKILLS = layout.CLAUDE_SKILLS_DIR
_PREFIX = f"{SKILLS.as_posix()}/"
_STAGING = SKILLS.parent / "skills.bobp-new"  # whole-directory conversion
_TMP = SKILLS.parent / ".bobp-tmp"  # per-entry staging and replaced entries
_COPY_MARK = "/SKILL.md"


def link_target(name: str) -> str:
    return os.path.join("..", "..", *layout.SKILLS_DIR.parts, name)


def _records(project: Path) -> "tuple[set[str], set[str]]":
    """(names recorded as links, names recorded as copies)."""
    links: "set[str]" = set()
    copies: "set[str]" = set()
    for path in _inventory.read(project / "agents")[1]:
        if not path.startswith(_PREFIX):
            continue
        name = path[len(_PREFIX):]
        found = copies if name.endswith(_COPY_MARK) else links
        name = name.removesuffix(_COPY_MARK)
        if layout.valid_name(name):
            found.add(name)
    return links, copies


def _record(project: Path, links: "set[str]", copies: "set[str]") -> None:
    agents = project / "agents"
    if agents.is_symlink() or not agents.is_dir():
        return
    entries = [_PREFIX + name for name in links]
    entries += [_PREFIX + name + _COPY_MARK for name in copies]
    _inventory.replace(agents, lambda path: path.startswith(_PREFIX), entries)


def _literal_target(link: Path) -> str:
    """Where a link points, made absolute without following anything."""
    target = os.readlink(link)
    return os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(link)), target))


def _skill_path(project: Path, name: str) -> str:
    return os.path.normpath(os.path.abspath(project / layout.SKILLS_DIR / name))


def _is_link(path: Path) -> bool:
    return path.is_symlink() or is_junction(path)


def _directory_state(project: Path) -> "tuple[str, str]":
    """("ok" | "legacy" | "shared" | "blocked", reason) for .claude/skills itself."""
    claude, skills = project / SKILLS.parent, project / SKILLS
    if _is_link(claude):
        return "blocked", ".claude is a symlink"
    if claude.exists() and not claude.is_dir():
        return "blocked", ".claude is not a directory"
    if _is_link(skills):
        if os.path.realpath(skills) == os.path.realpath(project / layout.SKILLS_DIR):
            return "shared", ""  # already shows every skill
        if skills.is_symlink() and layout._points_into_agents(skills, project):
            return "legacy", ""
        return "blocked", "a symlink bobp did not make"
    if skills.exists() and not skills.is_dir():
        return "blocked", "not a directory"
    return "ok", ""


def preflight(project: Path) -> None:
    for rel in (SKILLS.parent, SKILLS):
        layout.check_writable(project / rel)


def _symlink(target: str, dest: Path) -> None:
    os.symlink(target, dest, target_is_directory=True)


def _make_link(project: Path, name: str, dest: Path) -> bool:
    """Atomically put the link at `dest`; False if symlinks are unavailable."""
    tmp = layout.scratch_dir(project / _TMP) / name
    try:
        _symlink(link_target(name), tmp)
    except (OSError, NotImplementedError):
        return False
    if _is_link(dest):
        try:
            os.replace(tmp, dest)  # atomic on POSIX
            return True
        except OSError:
            pass  # Windows cannot rename over a directory link
    layout.swap_in(tmp, dest, project / _TMP)
    return True


def _make_copy(project: Path, name: str, src: Path, dest: Path) -> None:
    staging = layout.scratch_dir(project / _TMP) / name
    layout.build_skill(src, staging)
    layout.swap_in(staging, dest, project / _TMP)


def _ours(project: Path, name: str, dest: Path, recorded: "set[str]", known: "set[str]") -> bool:
    """Is the link at `dest` one bobp (now or earlier) is responsible for?"""
    if layout._points_into_agents(dest, project):
        return True
    target = _literal_target(dest)
    if any(target == _skill_path(project, other) for other in known):
        return True
    return name in recorded and not os.path.exists(dest)


def _convert_directory_link(project: Path, sources: "dict[str, Path]") -> "set[str]":
    """Replace .claude/skills -> agents/skills with a real directory; return copied names."""
    skills, staging = project / SKILLS, project / _STAGING
    old = Path(_literal_target(skills))
    # Project skills the old link showed stay visible.
    others = {
        child.name: child
        for child in (sorted(old.iterdir()) if old.is_dir() else [])
        if child.name not in sources
        and child.name not in layout.RETIRED_SKILLS
        and (child / "SKILL.md").is_file()
    }
    layout.remove_path(staging)
    staging.mkdir()
    copies: "set[str]" = set()
    for name in [*sources, *others]:
        target = link_target(name) if name in sources else os.path.relpath(others[name], skills)
        try:
            _symlink(target, staging / name)
        except (OSError, NotImplementedError):
            if name in sources:
                layout.build_skill(sources[name], staging / name)
                copies.add(name)
            else:
                shutil.copytree(others[name], staging / name)
    original = os.readlink(skills)
    try:
        skills.unlink()
        os.rename(staging, skills)
    except BaseException:
        if not os.path.lexists(skills):
            _symlink(original, skills)
        raise
    return copies


def expose_skills(project: Path, tmpl: Path, dry_run: bool = False) -> "list[Action]":
    """Give every packaged skill a working entry under .claude/skills/."""
    sources = {name: src for name, src in layout.template_skills(tmpl) if layout.valid_name(name)}
    skills = project / SKILLS
    staging = project / _STAGING
    if not dry_run and not os.path.lexists(skills) and staging.is_dir() and not _is_link(staging):
        os.rename(staging, skills)  # finish an interrupted conversion
    state, reason = _directory_state(project)
    if state == "shared":
        return []
    if state == "blocked":
        return [Action("skipped", SKILLS.as_posix(), f"{reason}; Claude Code skills not installed here")]

    if state == "legacy":
        actions = [Action("replace", SKILLS.as_posix(), "legacy skills directory link")]
        actions += [Action("create", _PREFIX + name) for name in sources]
        if not dry_run:
            copies = _convert_directory_link(project, sources)
            _record(project, set(sources) - copies, copies)
        return actions

    actions: "list[Action]" = []
    recorded_links, recorded_copies = _records(project)
    links, copies = set(recorded_links), set(recorded_copies)
    known = set(sources) | set(layout.RETIRED_SKILLS)
    if not dry_run:
        skills.mkdir(parents=True, exist_ok=True)

    def leave_alone(rel: str, name: str, what: str) -> None:
        actions.append(Action("skipped", rel, f"{what}; this bobp skill is not shown to Claude"))
        links.discard(name)

    for name, src in sources.items():
        dest = skills / name
        rel = _PREFIX + name
        mode = "link"
        if dest.is_symlink():
            if _literal_target(dest) == _skill_path(project, name):
                links.add(name)
                copies.discard(name)
                continue
            if not _ours(project, name, dest, recorded_links, known):
                leave_alone(rel, name, "your own link")
                continue
            actions.append(Action("replace", rel, "wrong target"))
        elif not os.path.lexists(dest):
            actions.append(Action("create", rel))
        elif dest.is_dir() and not is_junction(dest):
            matches = layout.skill_matches(src, dest)
            if name in recorded_copies:
                if matches:
                    continue
                actions.append(Action("replace", rel))
                mode = "copy"
            elif matches:
                actions.append(Action("replace", rel, "identical copy becomes a link"))
            else:
                leave_alone(rel, name, "your own directory")
                continue
        else:
            leave_alone(rel, name, "not bobp's")
            continue

        if dry_run:
            continue
        if mode == "link" and _make_link(project, name, dest):
            links.add(name)
            copies.discard(name)
            continue
        links.discard(name)
        copies.add(name)
        _record(project, links, copies)  # before the copy, so it is never an orphan
        _make_copy(project, name, src, dest)

    if not dry_run:
        _record(project, links, copies)
        layout.discard_scratch(project / _TMP)
    return actions


def remove_retired(project: Path, tmpl: Path, dry_run: bool = False) -> "list[Action]":
    """Remove entries for skills bobp no longer ships. Run before their skill folders go."""
    skills = project / SKILLS
    if _directory_state(project)[0] != "ok" or not skills.is_dir():
        return []
    shipped = {name for name, _ in layout.template_skills(tmpl)}
    recorded_links, recorded_copies = _records(project)
    obsolete = set(layout.persona_names(tmpl)) | set(layout.RETIRED_SKILLS)
    obsolete |= layout.read_manifest(project / "agents") | recorded_links | recorded_copies
    obsolete -= shipped

    actions: "list[Action]" = []
    for dest in sorted(skills.iterdir()):
        name = dest.name
        if name in shipped:
            continue
        if dest.is_symlink():
            if name in obsolete:
                remove = _ours(project, name, dest, recorded_links, obsolete | shipped)
            else:  # an older bobp's link to a project skill: drop it only once it is dead
                remove = layout._points_into_agents(dest, project) and not os.path.exists(dest)
        else:
            remove = name in recorded_copies and dest.is_dir()
        if not remove:
            continue
        actions.append(Action("remove", _PREFIX + name, "no longer a bobp skill"))
        if not dry_run:
            layout.discard(dest, project / _TMP)

    if not dry_run:
        _record(project, recorded_links & shipped, recorded_copies & shipped)
        layout.discard_scratch(project / _TMP)
    return actions


def diff_skills(project: Path, tmpl: Path) -> "list[str]":
    """`bobp diff` lines: what an update would change under .claude/skills/."""
    actions = expose_skills(project, tmpl, dry_run=True) + remove_retired(project, tmpl, dry_run=True)
    labels = {"create": "Only in template", "replace": "Files differ", "remove": "Retired"}
    return [f"{labels[a.kind]}: {a.path}" for a in actions if a.kind in labels]
