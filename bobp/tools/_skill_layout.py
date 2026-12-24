"""Where Bob Protocol skills live in a project, and how they get there.

TLDR:
    update works like `terraform apply`: each function compares what bobp ships
    with what is on disk and returns only the changes (create, replace, remove);
    a dry run returns the same plan without writing; a second run has nothing to
    do. Every role, workflow and tool skill is an ordinary Agent Skills directory,
    .agents/skills/<name>/SKILL.md (https://agentskills.io/specification), copied
    in as real files. place_skills() overwrites every skill bobp ships, whatever
    is there now. remove_obsolete_skills() deletes persona skill folders and
    skills bobp placed before but no longer ships. Skills with other names are
    the project's own and are not touched. Personas are compiled into harness
    subagents; their memory (state.md, lessons, ...) stays in agents/<persona>/.

    remove_legacy_links() and remove_legacy_copies() delete artifacts earlier
    bobp versions left behind; update runs them only after the replacements are
    in place. place_files() installs every other packaged file under agents/ and
    deletes the ones no longer shipped. What was installed is recorded in
    agents/.bobp-inventory (see _inventory).
    Only memory files (MEMORY_FILES) are never overwritten.

    Safety: a project may be a cloned repository, so a symlinked agents/,
    .agents or .agents/skills is refused (a bobp-made .agents -> agents link is
    removed first), writes never go through a link, the manifest is read as a
    small regular file without following links or blocking, and every name in
    it is validated before it is used as a path.
"""

import os
import re
import shutil
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path

from . import _inventory
from ._common import (
    INVENTORY_NAME,
    default_file_mode,
    file_matches_lf,
    normalize_lf,
    open_nofollow,
    printable,
    replace_with_retry,
    write_text_safely,
)

SKILLS_DIR = Path(".agents") / "skills"
# Where Claude Code itself looks; _claude_skills gives each skill an entry there.
CLAUDE_SKILLS_DIR = Path(".claude") / "skills"
# Staging and replaced entries while skills are swapped (outside the skills directory).
SCRATCH_NAME = ".bobp-tmp"
# The project's own memory: created from the package when missing, never overwritten.
MEMORY_FILES = frozenset({"state.md", "lessons.md", "memory.md", "CHAT.md", "CHAT.diagram.md"})
# Skills earlier versions shipped that are neither skills nor personas now.
RETIRED_SKILLS = ("init", "loops", "prep-clear", "resume")
# Also shipped once under agents/skills/. Elsewhere such a name now belongs to another
# tool (via installs its own), so it is removed only if the record says bobp put it there.
OLD_LOCATION_SKILLS = ("via",)
_RETIRED_TEMPLATES = tuple(
    f"_template_{name}.md"
    for name in (
        "AGENT", "context", "current_task", "INFO_AGENT", "next_steps", "PE_AGENT",
        "PM_AGENT", "QA_AGENT", "SE_AGENT", "SM_AGENT", "SWE_AGENT", "src_header",
    )
)
_RETIRED_TOOLS = (
    "README.md", "bob_mcp.md", "chat.py", "chat_diagram.py", "chat_merge.py",
    "code_analysis_mcp.md", "cypher_mcp.md", "debug_mcp.md", "editor_mcp.md",
    "filesystem_mcp.md", "git_mcp.md", "markdown_mcp.md", "mcp_protocol.md",
    "metrics_mcp.md", "mkf.py", "morpheus_mcp.md", "mouse_mcp.md", "neo_mcp.md",
    "oracle_mcp.md", "prep_tldr.py", "project_management_mcp.md", "search_mcp.md",
    "session_trace.py", "setup_agent_links.py", "task_management_mcp.md",
    "teardown_agent_links.py", "testing_mcp.md", "tldr.py", "trace_annotate.py",
    "trin_mcp.md",
)
# Files earlier versions installed, from releases that did not record them.
RETIRED_FILES = (
    "agents/BOB_AGENTS.md",
    "agents/DOCUMENTATION_INDEX.md",
    "agents/oracle/.archive_COMMANDS.md",
    "agents/AGENTS.md",
    "agents/AGENT.md",
    "agents/_CORE_PROTOCOL.md",
    "agents/MCP_INTEGRATION_SUMMARY.md",
    "agents/PROJECT.md.template",
    "agents/tools/__pycache__",
    *(f"agents/{name}" for name in _RETIRED_TEMPLATES),
    *(f"agents/templates/{name}" for name in _RETIRED_TEMPLATES),
    *(f"agents/tools/{name}" for name in _RETIRED_TOOLS),
)
MAX_NAME_LENGTH = 64

_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
PERSONA_FILE = "PERSONA.md"
# Which role skill each persona owns.
PERSONA_ROLE_SKILLS = {
    "bob": "prompt",
    "cypher": "pm",
    "morpheus": "lead",
    "mouse": "sm",
    "neo": "swe",
    "oracle": "doc",
    "smith": "user",
    "switch": "sec",
    "tank": "devops",
    "trin": "qa",
}


class SkillLayoutError(Exception):
    """The project layout cannot be written safely."""


@dataclass(frozen=True)
class Action:
    """One thing place_skills did (or, in a dry run, would do)."""

    kind: str  # create | replace | remove | skipped | note
    path: str  # project-relative, posix style
    note: str = ""


def valid_name(name: str) -> bool:
    """Agent Skills name rule: lowercase letters, digits, single hyphens, <= 64 chars."""
    return bool(name) and len(name) <= MAX_NAME_LENGTH and _NAME_RE.match(name) is not None


def skills_root(project: Path) -> Path:
    return project / SKILLS_DIR


def _check_writable_root(project: Path) -> Path:
    """Return the skills directory, refusing to write through a symlinked parent."""
    for part in (project / SKILLS_DIR.parent, skills_root(project)):
        if part.is_symlink():
            raise SkillLayoutError(
                f"{printable(str(part))} is a symlink; refusing to write skills through it."
            )
        if part.exists() and not part.is_dir():
            raise SkillLayoutError(f"{printable(str(part))} exists and is not a directory.")
    return skills_root(project)


def _skill_section(path: str) -> bool:
    return path.startswith(f"{SKILLS_DIR.as_posix()}/")


def read_manifest(agents_dir: Path) -> "set[str]":
    """Names of the skills bobp placed here, from the inventory."""
    prefix = f"{SKILLS_DIR.as_posix()}/"
    names = (p[len(prefix):] for p in _inventory.read(agents_dir)[1] if _skill_section(p))
    return {name for name in names if valid_name(name)}


def preflight(project: Path) -> None:
    """Refuse a hostile agents/, .agents/ or skills manifest before anything is written.

    A legacy bobp `.agents -> agents` link is allowed through: update removes it first.
    """
    agents_dir = project / "agents"
    if agents_dir.is_symlink():
        raise SkillLayoutError(f"{printable(str(agents_dir))} is a symlink; refusing to write through it.")
    if agents_dir.exists() and not agents_dir.is_dir():
        raise SkillLayoutError(f"{printable(str(agents_dir))} exists and is not a directory.")
    dot_agents = project / SKILLS_DIR.parent
    if not (dot_agents.is_symlink() and _points_into_agents(dot_agents, project)):
        _check_writable_root(project)
        check_writable(dot_agents)
        check_writable(skills_root(project))

    manifest = agents_dir / INVENTORY_NAME
    try:
        st = os.lstat(manifest)
    except FileNotFoundError:
        return
    except OSError as exc:
        raise SkillLayoutError(f"Cannot inspect {printable(str(manifest))}.") from exc
    if not stat.S_ISREG(st.st_mode):
        raise SkillLayoutError(f"{printable(str(manifest))} is not a regular file; refusing to use it.")
    if st.st_size > _inventory.MAX_BYTES:
        raise SkillLayoutError(f"{printable(str(manifest))} is too large; refusing to use it.")


def write_manifest(agents_dir: Path, names: "set[str]") -> None:
    """Record `names` as the installed skills."""
    _inventory.replace(
        agents_dir, _skill_section, [f"{SKILLS_DIR.as_posix()}/{name}" for name in names]
    )


def template_skills(tmpl: Path) -> "list[tuple[str, Path]]":
    """(name, source directory) for every skill the packaged templates ship."""
    shared = tmpl / "agents" / "skills"
    if not shared.is_dir():
        return []
    return [
        (child.name, child)
        for child in sorted(shared.iterdir())
        if (child / "SKILL.md.txt").is_file()
    ]


def persona_names(tmpl: Path) -> "list[str]":
    """Names of the packaged personas (each has an agents/<name>/PERSONA.md)."""
    return [
        path.parent.name
        for path in sorted((tmpl / "agents").glob(f"*/{PERSONA_FILE}"))
        if valid_name(path.parent.name)
    ]


def _points_into_agents(link: Path, project: Path) -> bool:
    """True if `link` is a symlink whose literal target is inside <project>/agents (no following)."""
    try:
        target = os.readlink(link)
    except OSError:
        return False
    resolved = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(link)), target))
    agents = os.path.normpath(os.path.join(os.path.abspath(project), "agents"))
    return resolved == agents or resolved.startswith(agents + os.sep)


def _copy_file(src: str, dst: str) -> str:
    """Copy contents only, so the package's own permissions never reach a project."""
    shutil.copyfile(src, dst)
    if os.stat(src).st_mode & 0o111:
        os.chmod(dst, default_file_mode() | 0o111)
    return dst


def build_skill(src: Path, dest: Path) -> None:
    """Copy one skill from the templates into `dest` as real files."""
    shutil.copytree(src, dest, symlinks=False, copy_function=_copy_file)
    (dest / "SKILL.md.txt").rename(dest / "SKILL.md")


def _relative(project: Path, path: Path) -> str:
    return path.relative_to(project).as_posix()


def remove_path(path: Path) -> None:
    """Delete whatever is at `path`; a symlink is removed itself, never followed."""
    if path.is_symlink() or not path.is_dir():
        path.unlink(missing_ok=True)
    else:
        shutil.rmtree(path)


def check_writable(path: Path) -> None:
    """Refuse up front a directory that exists but cannot be written."""
    if path.is_dir() and not path.is_symlink() and not os.access(path, os.W_OK | os.X_OK):
        raise SkillLayoutError(f"{printable(str(path))} is not writable; no files were modified.")


def scratch_dir(root: Path) -> Path:
    """A new empty directory under `root`, so stale leftovers never get in the way."""
    if root.is_symlink():
        root.unlink()
    root.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(dir=root))


def discard_scratch(root: Path) -> None:
    if root.is_symlink():
        root.unlink()
    else:
        shutil.rmtree(root, ignore_errors=True)


def swap_in(staging: Path, dest: Path, scratch: Path) -> None:
    """Put `staging` at `dest`, keeping what was there until the new entry is in place.

    Two renames: if the second fails or is interrupted the old entry is renamed
    back. Only killing the process between them leaves `dest` missing, and the
    next update recreates it.
    """
    aside = scratch_dir(scratch) / dest.name
    try:
        if os.path.lexists(dest):
            replace_with_retry(dest, aside)
        replace_with_retry(staging, dest)
    except BaseException:
        if not os.path.lexists(dest) and os.path.lexists(aside):
            os.replace(aside, dest)
        raise


def discard(path: Path, scratch: Path) -> None:
    """Remove `path` whole: rename it away first, so it is never left half deleted."""
    replace_with_retry(path, scratch_dir(scratch) / path.name)


def _file_matches(path: Path, data: bytes) -> bool:
    """True if `path` is a regular file (not a link) holding exactly `data`."""
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    try:
        fd = open_nofollow(path, flags)
    except OSError:
        return False
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size != len(data):
            return False
        with os.fdopen(fd, "rb", closefd=False) as handle:
            return handle.read(len(data) + 1) == data
    except OSError:
        return False
    finally:
        os.close(fd)


def _skill_file_matches(dest: Path, src: Path) -> bool:
    raw = src.read_bytes()
    try:
        expected_text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return _file_matches(dest, raw)
    return file_matches_lf(dest, expected_text, max_bytes=max(MAX_AGENTS_MD_BYTES, len(raw) * 2))


def skill_matches(src: Path, dest: Path) -> bool:
    """True if the installed skill matches the packaged one (CRLF-normalised for text, no links)."""
    if dest.is_symlink() or not dest.is_dir():
        return False
    expected = {
        "SKILL.md" if rel == "SKILL.md.txt" else rel: path
        for path in src.rglob("*")
        if path.is_file()
        for rel in [path.relative_to(src).as_posix()]
    }
    found: "set[str]" = set()
    for dirpath, dirnames, filenames in os.walk(dest, followlinks=False):
        here = Path(dirpath)
        if any((here / name).is_symlink() for name in dirnames):
            return False
        found.update((here / name).relative_to(dest).as_posix() for name in filenames)
    return found == set(expected) and all(
        _skill_file_matches(dest / rel, path) for rel, path in expected.items()
    )


def place_skills(project: Path, tmpl: Path, dry_run: bool = False) -> "list[Action]":
    """Make every packaged skill under .agents/skills/ match the package.

    Every changed skill is built in full before the first one is swapped in, so
    a failure while writing (disk full, permissions) changes nothing.
    """
    root = _check_writable_root(project)
    scratch = root.parent / SCRATCH_NAME
    agents_dir = project / "agents"
    installed: "set[str]" = set()
    actions: "list[Action]" = []
    changed: "list[tuple[Path, Path]]" = []

    for name, src in template_skills(tmpl):
        if not valid_name(name):
            actions.append(Action("skipped", name, "not a valid skill name"))
            continue
        dest = root / name
        installed.add(name)
        if skill_matches(src, dest):
            continue
        actions.append(
            Action("replace" if os.path.lexists(dest) else "create", _relative(project, dest))
        )
        changed.append((src, dest))

    if dry_run:
        return actions
    try:
        staged = []
        for src, dest in changed:
            staging = scratch_dir(scratch) / dest.name
            build_skill(src, staging)
            staged.append((staging, dest))
        # Recorded before the swap, so an interrupted run never loses track of a skill.
        if agents_dir.is_dir():
            write_manifest(agents_dir, read_manifest(agents_dir) | installed)
        if staged:
            root.mkdir(parents=True, exist_ok=True)
        for staging, dest in staged:
            swap_in(staging, dest, scratch)
    finally:
        discard_scratch(scratch)
    return actions


def remove_obsolete_skills(project: Path, tmpl: Path, dry_run: bool = False) -> "list[Action]":
    """Remove persona skill folders, and skills bobp placed before but no longer ships."""
    root = _check_writable_root(project)
    packaged = {name for name, _ in template_skills(tmpl)}
    obsolete = set(persona_names(tmpl)) | set(RETIRED_SKILLS)
    obsolete |= read_manifest(project / "agents") - packaged
    actions: "list[Action]" = []
    for name in sorted(obsolete):
        dest = root / name
        if not os.path.lexists(dest):
            continue
        actions.append(Action("remove", _relative(project, dest), "no longer a bobp skill"))
        if not dry_run:
            discard(dest, root.parent / SCRATCH_NAME)
    if not dry_run:
        discard_scratch(root.parent / SCRATCH_NAME)
        agents_dir = project / "agents"
        if agents_dir.is_dir():
            write_manifest(agents_dir, read_manifest(agents_dir) & packaged)
    return actions


# Links older bobp versions created inside a project. A link is removed only if
# its literal target is inside the project's agents/ directory.
LEGACY_LINKS = (
    ".agents",
    "AGENT.md",
    "GEMINI.md",
    ".cursorrules",
    "CHATGPT.md",
    ".github/copilot-instructions.md",
    "agents/AGENT.md",
)


def replace_agents_link(project: Path, tmpl: Path, dry_run: bool = False) -> "list[Action]":
    """Turn an old `.agents -> agents` link into a real directory without losing a skill.

    The new .agents/ is built next to the link first. Project skills that were
    visible through the link stay where they are and are linked (or copied) in.
    """
    link = project / SKILLS_DIR.parent
    staging = project / f"{SKILLS_DIR.parent}.bobp-new"
    if not dry_run and not os.path.lexists(link) and staging.is_dir() and not staging.is_symlink():
        os.rename(staging, link)  # finish an interrupted conversion
    if not (link.is_symlink() and _points_into_agents(link, project)):
        return []
    shipped = template_skills(tmpl)
    actions = [Action("remove", _relative(project, link), "legacy link")]
    actions += [Action("create", f"{SKILLS_DIR.as_posix()}/{name}") for name, _ in shipped]
    if dry_run:
        return actions

    original = os.readlink(link)
    old = Path(os.path.normpath(os.path.join(os.path.abspath(project), original))) / "skills"
    remove_path(staging)
    new_skills = staging / SKILLS_DIR.name
    new_skills.mkdir(parents=True)
    for name, src in shipped:
        build_skill(src, new_skills / name)
    skip = {name for name, _ in shipped} | set(persona_names(tmpl)) | set(RETIRED_SKILLS)
    for child in sorted(old.iterdir()) if old.is_dir() else []:
        if child.name in skip or not (child / "SKILL.md").is_file():
            continue
        try:
            target = os.path.relpath(child, os.path.abspath(project / SKILLS_DIR))
            os.symlink(target, new_skills / child.name, target_is_directory=True)
        except (OSError, NotImplementedError):
            shutil.copytree(child, new_skills / child.name)
    try:
        link.unlink()
        os.rename(staging, link)
    except BaseException:
        if not os.path.lexists(link):
            os.symlink(original, link, target_is_directory=True)
        raise
    return actions


def remove_legacy_links(
    project: Path, dry_run: bool = False, *, keep: "tuple[str, ...]" = ()
) -> "list[Action]":
    """Remove the symlinks older bobp versions created; never touch anything else.

    `keep` names bobp links that something else replaces in place. .claude/skills
    belongs to _claude_skills.

    Real files and directories are never touched. A symlink is removed only when
    its literal target (read without following it) lies inside <project>/agents;
    any other symlink is left and reported. Nothing is done through a symlinked
    parent directory.
    """
    actions: "list[Action]" = []
    removed_copilot = False
    for rel in LEGACY_LINKS:
        link = project / rel
        if link.parent != project and link.parent.is_symlink():
            continue
        if not link.is_symlink():
            continue
        if not _points_into_agents(link, project):
            actions.append(Action("skipped", rel, "symlink not created by bobp"))
            continue
        if rel in keep:
            continue
        actions.append(Action("remove", rel, "legacy link"))
        removed_copilot = removed_copilot or rel.startswith(".github/")
        if not dry_run:
            link.unlink()

    github = project / ".github"
    if removed_copilot and not dry_run and github.is_dir() and not github.is_symlink():
        if not any(github.iterdir()):
            github.rmdir()
    return actions


def remove_legacy_copies(project: Path, tmpl: Path, dry_run: bool = False) -> "list[Action]":
    """Delete the copies of bobp's skills that older versions kept under agents/.

    Only packaged skill and persona names are removed; anything else there is left
    alone. Nothing is done through a symlinked agents/ or agents/skills/.
    """
    agents = project / "agents"
    actions: "list[Action]" = []
    if agents.is_symlink() or not agents.is_dir():
        return actions

    def remove(path: Path) -> None:
        actions.append(Action("remove", _relative(project, path), "old bobp copy"))
        if not dry_run:
            remove_path(path)

    personas = persona_names(tmpl)
    for name in personas:
        folder = agents / name
        if folder.is_dir() and not folder.is_symlink() and os.path.lexists(folder / "SKILL.md"):
            remove(folder / "SKILL.md")

    shared = agents / "skills"
    if shared.is_dir() and not shared.is_symlink():
        names = {n for n, _ in template_skills(tmpl)} | set(personas)
        for name in sorted(names | set(RETIRED_SKILLS) | set(OLD_LOCATION_SKILLS)):
            if os.path.lexists(shared / name):
                remove(shared / name)
        if not dry_run and not any(shared.iterdir()):
            shared.rmdir()
    return actions


def package_files(tmpl: Path) -> "dict[str, Path]":
    """Project-relative destination -> source, for every packaged file outside skills,
    persona sources and memory."""
    source = tmpl / "agents"
    files = {}
    for path in sorted(source.rglob("*")):
        rel = path.relative_to(source)
        if (
            not path.is_file()
            or rel.parts[0] == "skills"
            or "evals" in rel.parts
            or "__pycache__" in rel.parts
            or path.name == PERSONA_FILE
            or (path.name in MEMORY_FILES and rel.parts[0] != "templates")
        ):
            continue
        files[f"agents/{rel.as_posix()}"] = path
    files["agents/tools/trace_rules.json"] = tmpl.parent / "tools" / "trace_rules.json"
    return files


def repair_permissions(
    project: Path, relpaths: "list[str]", dry_run: bool = False
) -> "list[Action]":
    """Give files an earlier bobp wrote as owner-only (600) the usual permissions.

    Only the listed paths, only regular files whose mode is exactly 600, and never
    through a link. Contents are not touched.
    """
    wanted = default_file_mode()
    actions: "list[Action]" = []
    if wanted == 0o600:
        return actions
    for rel in sorted(set(relpaths)):
        parts = rel.split("/")
        if any(project.joinpath(*parts[:i]).is_symlink() for i in range(1, len(parts))):
            continue
        path = project / rel
        try:
            info = os.lstat(path)
        except OSError:
            continue
        if not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o600:
            continue
        actions.append(Action("replace", rel, f"permissions 600 -> {wanted:o}"))
        if not dry_run:
            os.chmod(path, wanted)
    return actions


def remove_old_records(project: Path, dry_run: bool = False) -> "list[Action]":
    """Delete the separate record files that the inventory replaces."""
    agents_dir = project / "agents"
    actions: "list[Action]" = []
    if agents_dir.is_symlink() or not agents_dir.is_dir():
        return actions
    for path in _inventory.old_records(agents_dir):
        if path.is_dir() and not path.is_symlink():
            continue
        actions.append(Action("remove", _relative(project, path), f"now in agents/{INVENTORY_NAME}"))
        if not dry_run:
            path.unlink()
    return actions


def _safe_under_agents(project: Path, rel: str) -> bool:
    """True if `rel` stays under agents/ and no directory on the way is a link."""
    parts = rel.split("/")
    if len(parts) < 2 or parts[0] != "agents" or any(p in ("", ".", "..") for p in parts):
        return False
    return not any((project.joinpath(*parts[:i])).is_symlink() for i in range(1, len(parts)))


def place_files(project: Path, tmpl: Path, dry_run: bool = False) -> "list[Action]":
    """Install every packaged file and delete the ones this version no longer ships."""
    files = package_files(tmpl)
    agents_dir = project / "agents"
    actions: "list[Action]" = []
    for rel, source in files.items():
        dest = project / rel
        if not _safe_under_agents(project, rel):
            raise SkillLayoutError(
                f"{printable(str(dest.parent))} is a symlink; refusing to write through it."
            )
        if dest.is_dir() and not dest.is_symlink():
            raise SkillLayoutError(f"{printable(str(dest))} is a directory.")
        text = normalize_lf(source.read_text(encoding="utf-8"))
        if file_matches_lf(dest, text, max_bytes=MAX_AGENTS_MD_BYTES):
            continue
        actions.append(Action("replace" if os.path.lexists(dest) else "create", rel))
        if not dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            write_text_safely(dest, text)

    # The manifest comes from the project, so every entry is checked before it is used.
    gone = {p for p in _inventory.read(agents_dir)[1] if p.startswith("agents/")}
    gone |= set(RETIRED_FILES)
    gone |= {f"agents/{name}/evals" for name in persona_names(tmpl)}
    for rel in sorted(gone - set(files)):
        dest = project / rel
        if Path(rel).name in MEMORY_FILES or not _safe_under_agents(project, rel):
            continue
        if not os.path.lexists(dest) or (dest.is_dir() and not rel.endswith(("/evals", "/__pycache__"))):
            continue
        actions.append(Action("remove", rel))
        if not dry_run:
            remove_path(dest)
    if not dry_run:
        agents_dir.mkdir(parents=True, exist_ok=True)
        _inventory.replace(agents_dir, lambda p: p.startswith("agents/"), files)
    return actions


def seed_memory(project: Path, tmpl: Path) -> None:
    """Create any memory file the package ships that the project does not have yet."""
    source = tmpl / "agents"
    for path in sorted(source.rglob("*")):
        rel = path.relative_to(source)
        if not path.is_file() or path.name not in MEMORY_FILES or rel.parts[0] == "templates":
            continue
        dest = project / "agents" / rel
        if os.path.lexists(dest) or not _safe_under_agents(project, f"agents/{rel.as_posix()}"):
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        write_text_safely(dest, path.read_text(encoding="utf-8"))


MAX_AGENTS_MD_BYTES = 1024 * 1024
# Keep root AGENTS.md well under Codex's 32 KiB project_doc_max_bytes so nested project docs fit.
ROOT_RULES_BUDGET_BYTES = 24 * 1024
ROOT_RULES: "tuple[tuple[str, str], ...]" = (
    ("AGENTS.md", "AGENTS.md.txt"),
    ("CLAUDE.md", "CLAUDE.md.txt"),
    ("GEMINI.md", "GEMINI.md.txt"),
)
ROOT_DIR_SKIP_NOTE = "is a directory; rules not installed — rename it and re-run bobp update"


def _read_regular(path: Path) -> "str | None":
    """Text of a regular, small file (not a symlink), else None."""
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_AGENTS_MD_BYTES:
            return None
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _root_rule_text(tmpl: Path, tmpl_name: str) -> str:
    """Read a packaged root rules template normalised to LF line endings."""
    return normalize_lf((tmpl / "root" / tmpl_name).read_text(encoding="utf-8"))


def plan_root_rules(project: Path, tmpl: Path) -> "list[tuple[str, str, str]]":
    """Classify each ROOT_RULES file without writing: current | directory | create | replace."""
    plan: "list[tuple[str, str, str]]" = []
    for name, tmpl_name in ROOT_RULES:
        packaged = _root_rule_text(tmpl, tmpl_name)
        dest = project / name
        if not os.path.lexists(dest):
            status = "create"
        elif dest.is_dir() and not dest.is_symlink():
            status = "directory"
        elif file_matches_lf(dest, packaged, max_bytes=MAX_AGENTS_MD_BYTES):
            status = "current"
        else:
            status = "replace"
        plan.append((name, status, packaged))
    return plan


def check_overwrite_policy(target: Path, replace_names: "list[str]", force: bool = False) -> None:
    """Preflight policy seam for replacing existing regular root rules files (ADR-AGS-6).

    Owner decision OD-1 = (a): unconditional overwrite with notice; this hook is a no-op.
    """
    del target, replace_names, force


def place_root_rules(project: Path, tmpl: Path, dry_run: bool = False) -> "list[Action]":
    """Install or refresh root AGENTS.md, CLAUDE.md, and GEMINI.md unconditionally (no backup)."""
    actions: "list[Action]" = []
    for name, status, packaged in plan_root_rules(project, tmpl):
        if status == "current":
            continue
        if status == "directory":
            actions.append(Action("skipped", name, ROOT_DIR_SKIP_NOTE))
            continue
        actions.append(Action(status, name))
        if not dry_run:
            write_text_safely(project / name, packaged)  # replaces a link, never its target
    return actions


def root_rules_notice(
    replaced: "list[str]", target_display: str, *, dry_run: bool = False
) -> "list[str]":
    """Return overwrite notice lines when one or more root rules files are replaced."""
    if not replaced:
        return []
    files = ", ".join(replaced)
    if dry_run:
        return [
            f"Will replace {files} with the Bob Protocol rules. "
            "bobp owns AGENTS.md, CLAUDE.md and GEMINI.md and rewrites them on every update.",
            "  Commit these files first, or copy out anything you want to keep, "
            "then move project facts to agents/PROJECT.md.",
        ]
    first = replaced[0]
    return [
        f"Replaced {files} with the Bob Protocol rules. "
        "bobp owns AGENTS.md, CLAUDE.md and GEMINI.md and rewrites them on every update.",
        f"  If it was committed, recover your previous text from git:  git show HEAD:{first}",
        "  Keep project facts in agents/PROJECT.md (bobp never rewrites it).",
        f"  Preview this next time with: bobp update {printable(target_display)} --dry-run",
    ]


def diff_root_rules(project: Path, tmpl: Path) -> "list[str]":
    """Report missing or differing root rules files after CRLF->LF normalisation."""
    lines: "list[str]" = []
    for name, tmpl_name in ROOT_RULES:
        packaged = _root_rule_text(tmpl, tmpl_name)
        dest = project / name
        if not os.path.lexists(dest):
            lines.append(f"Only in template: {name}")
        elif not file_matches_lf(dest, packaged, max_bytes=MAX_AGENTS_MD_BYTES):
            lines.append(f"Files differ: {name}")
    return lines


_HIDING_GITIGNORE_LINES = frozenset(
    {".agents", ".agents/", "/.agents", "/.agents/", ".agents/*", "/.agents/*"}
)


def gitignore_hides_skills(project: Path) -> bool:
    """True if the project's .gitignore ignores all of .agents/, so its skills would not be committed."""
    text = _read_regular(project / ".gitignore")
    if text is None:
        return False
    return any(line.strip() in _HIDING_GITIGNORE_LINES for line in text.splitlines())


_SYMBOLS = {"create": "+", "replace": "~", "remove": "-", "skipped": "!", "note": "?"}


def render(actions: "list[Action]", dry_run: bool = False) -> "list[str]":
    """The plan (dry run) or what was applied: + add, ~ change, - destroy, then totals."""
    lines = [
        f"  {_SYMBOLS[a.kind]} {printable(a.path)}" + (f"  ({printable(a.note)})" if a.note else "")
        for a in actions
    ]
    added, changed, destroyed = (
        sum(a.kind == kind for a in actions) for kind in ("create", "replace", "remove")
    )
    if not added + changed + destroyed:
        lines.append("No changes. The project matches this version of bobp.")
    elif dry_run:
        lines.append(f"Plan: {added} to add, {changed} to change, {destroyed} to destroy.")
    else:
        lines.append(f"Apply complete: {added} added, {changed} changed, {destroyed} destroyed.")
    return lines
