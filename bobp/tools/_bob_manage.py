"""Shared implementation for the bob-protocol project-management subcommands.

TLDR:
    Python port of the old install_bob/update_bob/pull_bob/clean_bob/diff_bob
    Makefile targets (which used rsync + shell loops). install()/update()/
    pull()/clean()/diff() are called by the thin bob_install.py/bob_update.py/
    bob_pull.py/bob_clean.py/bob_diff.py argparse wrappers that bobp.cli
    dispatches to.

    Source of truth for install/update/diff is the packaged template dir
    (bobp/templates, found via `import bobp`), not a sibling agents/ — that
    distinction is what keeps a project's own real CHAT.md/state.md/lessons.md
    from ever being shipped as if they were generic template content.
    Template SKILL.md files ship as SKILL.md.txt (so they aren't picked up as
    live skills before install); _skill_layout.place_skills() copies them into
    the target's .agents/skills/<name>/SKILL.md as real files. Each persona's
    PERSONA.md is compiled into harness subagents. update overwrites everything
    bobp ships and removes what earlier versions left behind; it never rewrites
    existing state.md, CHAT.md, lessons, memory or PROJECT.md. install is the same
    operation on a project without agents/. Both run one pre-flight over the
    project tree before writing anything. Neither runs another tool. The only
    edit to .gitignore is appending rules that un-ignore the generated subagents.
"""

import contextlib
import os
import re
import shutil
import sys
from pathlib import Path

from . import _claude_skills, _hook_layout, _inventory, _old_makefiles, _skill_layout, _subagent_layout
from ._common import (
    INVENTORY_NAME,
    find_persona_dirs,
    find_project_root,
    normalize_lf,
    read_regular_safe,
    write_text_safely,
)


def write_stamp(agents_dir: Path) -> None:
    """Record which bobp version set up (or last updated) this project."""
    import bobp

    _inventory.set_version(agents_dir, bobp.__version__)


def templates_dir() -> Path:
    import bobp

    return Path(bobp.__file__).parent / "templates"


def _require_dir(path: Path, label: str) -> None:
    if not path.is_dir():
        print(f"Error: {label} {_skill_layout.printable(str(path))} does not exist", file=sys.stderr)
        sys.exit(1)


@contextlib.contextmanager
def _exit_on_layout_error():
    """Turn a refused project tree or bad persona source into a clean stderr message."""
    try:
        yield
    except OSError as exc:
        print(
            f"Error: {_skill_layout.printable(str(exc), limit=400)}\n"
            "Skills already installed still work; fix the cause and run `bobp update` again.",
            file=sys.stderr,
        )
        sys.exit(1)
    except (
        _skill_layout.SkillLayoutError,
        _subagent_layout.SubagentLayoutError,
        _hook_layout.HookLayoutError,
        ValueError,
    ) as exc:
        print(f"Error: {_skill_layout.printable(str(exc), limit=400)}", file=sys.stderr)
        sys.exit(1)


def _preflight(target: Path, tmpl: Path, *, force: bool = False) -> None:
    """Check everything install/update will write to, before the first write."""
    with _exit_on_layout_error():
        _subagent_layout.compile_subagents(tmpl)
        _skill_layout.preflight(target)
        _claude_skills.preflight(target)
        _subagent_layout.preflight(target)
        _hook_layout.preflight(target)
        root_plan = _skill_layout.plan_root_rules(target, tmpl)
        regular_replaces = [
            name
            for name, status, _ in root_plan
            if status == "replace"
            and not (target / name).is_symlink()
            and (target / name).is_file()
        ]
        _skill_layout.check_overwrite_policy(target, regular_replaces, force=force)


def _print_lines(lines: "list[str]") -> None:
    for line in lines:
        print(line)


_TEMPLATE_CHECK_RE = re.compile(
    r"(?ms)^<!-- RUBRIC-START -->\s*\n.*?^<!-- RUBRIC-END -->\s*\n?"
)


def _copy_artifact_template(template: Path, destination: Path) -> None:
    """Copy an artifact template without its reviewer-only check block."""
    content = _TEMPLATE_CHECK_RE.sub("", template.read_text(encoding="utf-8")).rstrip() + "\n"
    destination.write_text(content, encoding="utf-8", newline="\n")


def _write_missing_state_files(
    agents_dir: Path, template_state: Path, persona_names: "tuple[str, ...]" = ()
) -> None:
    """Give every persona a state.md; `persona_names` are personas that must exist even if new."""
    for name in persona_names:
        (agents_dir / name).mkdir(parents=True, exist_ok=True)
    persona_dirs = dict(find_persona_dirs(agents_dir))
    persona_dirs.update({name: agents_dir / name for name in persona_names})
    for persona_dir in persona_dirs.values():
        state_file = persona_dir / "state.md"
        if not state_file.exists():
            _copy_artifact_template(template_state, state_file)


def _ensure_chat_md(agents_dir: Path, template_chat: Path) -> None:
    chat_file = agents_dir / "CHAT.md"
    if not chat_file.exists():
        _copy_artifact_template(template_chat, chat_file)


def _regen_chat_diagram(agents_dir: Path) -> None:
    from . import chat_diagram

    chat_diagram.regenerate(agents_dir / "CHAT.md", agents_dir / "CHAT.diagram.md")


def _bobp_written_files(target: Path, tmpl: Path) -> "list[str]":
    """Every project-relative path bobp writes, including the memory files it creates."""
    relpaths = list(_skill_layout.package_files(tmpl))
    relpaths += list(_subagent_layout.compile_subagents(tmpl))
    relpaths += [name for name, _ in _skill_layout.ROOT_RULES] + [f"agents/{INVENTORY_NAME}"]
    relpaths += ["agents/CHAT.md", "agents/CHAT.diagram.md", "agents/PROJECT.md"]
    for name in _skill_layout.persona_names(tmpl):
        relpaths += [f"agents/{name}/{memory}" for memory in ("state.md", "lessons.md", "memory.md")]
    for name, source in _skill_layout.template_skills(tmpl):
        for path in source.rglob("*"):
            if path.is_file():
                rel = path.relative_to(source).as_posix().replace("SKILL.md.txt", "SKILL.md")
                relpaths.append(f"{_skill_layout.SKILLS_DIR.as_posix()}/{name}/{rel}")
    return relpaths


def _rename_docs_folders(agents_dir: Path) -> None:
    """Rename very old agents/<name>.docs/ folders to agents/<name>/ so state.md is kept.

    Nothing is overwritten: files that already exist in agents/<name>/ stay in the old
    folder, which is then left in place.
    """
    for old in sorted(agents_dir.glob("*.docs")):
        name = old.name.removesuffix(".docs")
        target = agents_dir / name
        if not name or old.is_symlink() or not old.is_dir() or target.is_symlink():
            continue
        if not target.exists():
            old.rename(target)
            print(f"  Renamed agents/{old.name}/ to agents/{name}/")
            continue
        if not target.is_dir():
            continue
        for item in sorted(old.rglob("*")):
            dest = target / item.relative_to(old)
            if item.is_file() and not os.path.lexists(dest):
                dest.parent.mkdir(parents=True, exist_ok=True)
                item.rename(dest)
        if not any(p.is_file() for p in old.rglob("*")):
            shutil.rmtree(old)


def _ensure_project_md(agents_dir: Path, template: Path, name: str) -> None:
    """Create agents/PROJECT.md from its template; an existing one is never touched."""
    dest = agents_dir / "PROJECT.md"
    if os.path.lexists(dest):
        return
    text = _TEMPLATE_CHECK_RE.sub("", template.read_text(encoding="utf-8"))
    write_text_safely(dest, text.replace("<Project Name>", _skill_layout.printable(name)))


def _merge_existing(src: Path, dst: Path, *, dry_run: bool = False) -> "list[Path]":
    """Like `rsync -a --existing`: update files already present at dst, never create new ones."""
    updated: list[Path] = []
    if not src.is_dir():
        return updated
    for item in sorted(src.rglob("*")):
        if item.is_file():
            target = dst / item.relative_to(src)
            if target.exists():
                if not dry_run:
                    shutil.copyfile(item, target)
                updated.append(target)
    return updated


def install(target: Path, force: bool = False, *, dry_run: bool = False) -> None:
    _require_dir(target, "target")
    if (target / "agents").exists() and not force:
        print(
            f"Error: {_skill_layout.printable(str(target))}/agents already exists. "
            "Use `bobp update` to refresh an existing install, or pass --force.",
            file=sys.stderr,
        )
        sys.exit(1)
    with _exit_on_layout_error():
        _update(target, dry_run=dry_run, verb="Install", force=force)
    if not dry_run:
        print("Run `bobp tldr` inside it to verify.")


def _version_key(text: str) -> "tuple[int, ...] | None":
    """Numeric release tuple of a version like '0.8.1' (None if it has no leading numbers)."""
    match = re.match(r"\d+(?:\.\d+)*", text.strip().lstrip("vV"))
    return tuple(int(part) for part in match.group(0).split(".")) if match else None


def _refuse_downgrade(target: Path) -> None:
    """Exit 1 when the project was installed by a newer bobp than the one running."""
    import bobp

    recorded, _paths = _inventory.read(target / "agents")
    installed, running = _version_key(recorded), _version_key(bobp.__version__)
    if installed is None or running is None:
        return  # unknown or unparsable versions never block an update
    # Compare padded so that 0.8 equals 0.8.0.
    width = max(len(installed), len(running))
    pad = lambda key: key + (0,) * (width - len(key))  # noqa: E731
    if pad(installed) > pad(running):
        print(
            f"Error: {_skill_layout.printable(str(target))} was installed by bobp {recorded}, "
            f"which is newer than the bobp {bobp.__version__} you are running. "
            "Updating would downgrade its skills, personas and instructions.\n"
            "Upgrade bobp first, or pass --force to downgrade anyway.",
            file=sys.stderr,
        )
        sys.exit(1)


def update(target: Path, *, dry_run: bool = False, force: bool = False) -> None:
    if not force:
        _refuse_downgrade(target)
    with _exit_on_layout_error():
        _update(target, dry_run=dry_run)


def _update(target: Path, *, dry_run: bool, verb: str = "Updat", force: bool = False) -> None:
    """install and update are the same operation: make the project match the package."""
    _require_dir(target, "target")
    tmpl = templates_dir()
    agents_dir = target / "agents"
    _preflight(target, tmpl, force=force)
    safe_target = _skill_layout.printable(str(target))
    if dry_run:
        action_noun = "install" if verb == "Install" else "update"
        print(f"Dry-run: previewing BobProtocol {action_noun} in {safe_target} (no changes will be written)...")
    else:
        print(f"{verb}ing BobProtocol in {safe_target}...")
        if agents_dir.is_dir():
            # Keep state.md from very old <name>.docs/ folders before anything else.
            _rename_docs_folders(agents_dir)
        agents_dir.mkdir(parents=True, exist_ok=True)

    # Order matters: everything that replaces a skill comes before anything that removes one.
    actions = _skill_layout.replace_agents_link(target, tmpl, dry_run=dry_run)
    # In a dry run the .agents link is still there, so nothing may be looked up through it.
    through_link = dry_run and bool(actions)
    # Before anything is rewritten, so that a rewrite keeps the repaired permissions.
    actions += _skill_layout.repair_permissions(
        target, _bobp_written_files(target, tmpl), dry_run=dry_run
    )
    if not through_link:
        actions += _skill_layout.place_skills(target, tmpl, dry_run=dry_run)
    actions += _claude_skills.expose_skills(target, tmpl, dry_run=dry_run)
    actions += _skill_layout.place_files(target, tmpl, dry_run=dry_run)
    actions += _subagent_layout.place_subagents(target, tmpl, dry_run=dry_run)
    hook_actions = _hook_layout.place_hooks(target, dry_run=dry_run)
    actions += hook_actions
    actions += _hook_layout.place_allow_rules(target, dry_run=dry_run)
    actions += _claude_skills.remove_retired(target, tmpl, dry_run=dry_run)
    if not through_link:
        actions += _skill_layout.remove_obsolete_skills(target, tmpl, dry_run=dry_run)
    actions += _skill_layout.remove_legacy_copies(target, tmpl, dry_run=dry_run)
    actions += _skill_layout.remove_old_records(target, dry_run=dry_run)
    actions += _old_makefiles.remove_old_makefiles(target, dry_run=dry_run)
    gitignore_existed = os.path.lexists(target / ".gitignore")
    ignore_rules, ignore_warning = _subagent_layout.fix_gitignore(
        target,
        dry_run=dry_run,
        extra_paths=_hook_layout.MANAGED_RELPATHS,
        ignore_paths=(_hook_layout.LOCAL_SETTINGS_RELPATH,),
    )
    if ignore_rules:
        actions.append(
            _skill_layout.Action(
                "replace" if gitignore_existed else "create",
                ".gitignore",
                "subagent, hook and local-settings ignore rules",
            )
        )
    root_actions = _skill_layout.place_root_rules(target, tmpl, dry_run=dry_run)
    actions += root_actions
    # Root rule links are replaced in place above, and .agents by replace_agents_link.
    actions += _skill_layout.remove_legacy_links(
        target,
        dry_run=dry_run,
        keep=(".agents", *(name for name, _ in _skill_layout.ROOT_RULES)),
    )
    _print_lines(_skill_layout.render(actions, dry_run=dry_run))
    replaced_roots = [a.path for a in root_actions if a.kind == "replace"]
    _print_lines(_skill_layout.root_rules_notice(replaced_roots, str(target), dry_run=dry_run))
    if ignore_rules:
        print(f"Lines {'to append' if dry_run else 'appended'} to .gitignore:")
        _print_lines([f"  + {rule}" for rule in ignore_rules])
    if ignore_warning:
        print(ignore_warning)
    codex_changed = any(
        a.path == ".codex/hooks.json" and a.kind in ("create", "replace") for a in hook_actions
    )
    show_codex_notice = (verb == "Install") or codex_changed
    if dry_run:
        if show_codex_notice:
            print(_hook_layout.codex_trust_notice(dry_run=True))
        print("Dry-run complete. No files were modified.")
        return

    if _skill_layout.gitignore_hides_skills(target):
        print(
            "Note: .gitignore ignores the whole .agents/ directory, so the skills in "
            ".agents/skills/ will not be committed. Remove that ignore rule if you want to share them."
        )
    if show_codex_notice:
        print(_hook_layout.codex_trust_notice(dry_run=False))
    print("Ensuring agent state files are initialised...")
    _skill_layout.seed_memory(target, tmpl)
    _write_missing_state_files(
        agents_dir,
        tmpl / "agents" / "templates" / "_template_state.md",
        tuple(_skill_layout.persona_names(tmpl)),
    )
    _ensure_chat_md(agents_dir, tmpl / "agents" / "templates" / "_template_CHAT.md")
    _ensure_project_md(
        agents_dir, tmpl / "agents" / "templates" / "_template_PROJECT.md", target.resolve().name
    )
    _regen_chat_diagram(agents_dir)

    write_stamp(agents_dir)
    print(f"\nDone. BobProtocol {verb.lower()}{'ed'} in {safe_target}")


def pull(src: Path, *, dry_run: bool = False) -> None:
    _require_dir(src, "source")
    root = find_project_root()
    agents_dir = root / "agents"
    safe_src = _skill_layout.printable(str(src))
    safe_root = _skill_layout.printable(str(root))
    if dry_run:
        print(f"Dry-run: previewing BobProtocol pull from {safe_src} into {safe_root}...")
    else:
        print(f"Pulling BobProtocol updates from {safe_src}...")
    owned = _skill_layout.read_manifest(agents_dir)
    updated: list[Path] = []
    for name in sorted(owned):
        updated += _merge_existing(
            src / _skill_layout.SKILLS_DIR / name,
            root / _skill_layout.SKILLS_DIR / name,
            dry_run=dry_run,
        )
    updated += _merge_existing(src / "agents" / "templates", agents_dir / "templates", dry_run=dry_run)
    src_agents_md = read_regular_safe(src, "AGENTS.md", _skill_layout.MAX_AGENTS_MD_BYTES)
    dst_agents_md = read_regular_safe(root, "AGENTS.md", _skill_layout.MAX_AGENTS_MD_BYTES)
    if src_agents_md is not None and dst_agents_md is not None:
        dst_path = root / "AGENTS.md"
        if not dry_run:
            write_text_safely(dst_path, src_agents_md)
        updated.append(dst_path)
    updated += _subagent_layout.pull_subagents(src, root, dry_run=dry_run)
    if dry_run:
        for path in updated:
            print(f"  would update {_skill_layout.printable(path.relative_to(root).as_posix())}")
        print(f"Dry-run complete: {len(updated)} file(s) would be updated. No files were modified.")
        return
    print(f"\nDone. BobProtocol pulled from {safe_src}")


def clean(*, dry_run: bool = False, yes: bool = False) -> None:
    root = find_project_root()
    agents_dir = root / "agents"
    targets: list[Path] = [
        persona_dir / "state.md" for _, persona_dir in find_persona_dirs(agents_dir)
    ]
    targets.append(agents_dir / "CHAT.md")
    targets.append(agents_dir / "CHAT.diagram.md")

    if dry_run:
        print("Dry-run: the following files would be reset:")
        for path in targets:
            print(f"  would reset {_skill_layout.printable(path.relative_to(root).as_posix())}")
        print("Dry-run complete. No files were modified.")
        return

    if not yes:
        print("The following files would be reset:", file=sys.stderr)
        for path in targets:
            print(f"  {_skill_layout.printable(path.relative_to(root).as_posix())}", file=sys.stderr)
        print(
            "Refusing to reset persona state and CHAT.md without confirmation. "
            "Re-run with: bobp clean --yes",
            file=sys.stderr,
        )
        sys.exit(2)

    print("Removing generated symlinks...")
    links = _skill_layout.remove_legacy_links(root, keep=(".agents",))  # skills must keep loading
    if links:
        _print_lines(_skill_layout.render(links))
    print("Resetting agent state files to templates...")
    template_state = agents_dir / "templates" / "_template_state.md"
    for _, persona_dir in find_persona_dirs(agents_dir):
        _copy_artifact_template(template_state, persona_dir / "state.md")
    _copy_artifact_template(
        agents_dir / "templates" / "_template_CHAT.md", agents_dir / "CHAT.md"
    )
    _regen_chat_diagram(agents_dir)
    print("Done. Environment cleaned and state reset.")


def diff(target: Path) -> None:
    _require_dir(target, "target")
    tmpl = templates_dir()
    print(f"Diffing BobProtocol template vs {_skill_layout.printable(str(target))}")
    print()
    for rel, source in _skill_layout.package_files(tmpl).items():
        installed = read_regular_safe(target, rel, _subagent_layout.MAX_SUBAGENT_BYTES)
        if installed is None:
            print(f"Only in template: {rel}")
        elif normalize_lf(installed) != normalize_lf(source.read_text(encoding="utf-8")):
            print(f"Files differ: {rel}")
    for name, source in _skill_layout.template_skills(tmpl):
        rel = f"{_skill_layout.SKILLS_DIR.as_posix()}/{name}/SKILL.md"
        installed = read_regular_safe(target, rel, _subagent_layout.MAX_SUBAGENT_BYTES)
        if installed is None:
            print(f"Only in template: {rel}")
        elif normalize_lf(installed) != normalize_lf((source / "SKILL.md.txt").read_text(encoding="utf-8")):
            print(f"Files differ: {rel}")
    _print_lines(_claude_skills.diff_skills(target, tmpl))
    _print_lines(_skill_layout.diff_root_rules(target, tmpl))
    with _exit_on_layout_error():
        _print_lines(_subagent_layout.diff_subagents(target, tmpl))
        _print_lines(_hook_layout.diff_hooks(target))
    print("\nDone.")
