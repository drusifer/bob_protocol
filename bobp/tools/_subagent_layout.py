"""Compile and manage harness-native subagent definitions for Bob Protocol personas.

TLDR:
    Single source of truth is the 10 packaged persona PERSONA.md files.
    place_subagents() compiles and writes 30 real project-local subagent files
    (never symlinks) across:
      - Claude Code: .claude/agents/<persona>.md  (YAML frontmatter + Markdown)
      - OpenAI Codex: .codex/agents/<persona>.toml (TOML with developer_instructions)
      - Gemini CLI:  .gemini/agents/<persona>.md  (YAML frontmatter with kind: local)

    Every generated subagent directs the persona to the single shared project
    memory at agents/<persona>/state.md and agents/CHAT.md (no harness-private
    memory, no hardcoded model pins, inherited tools).

    The 30 persona files are always overwritten; subagents with other names are
    not touched. agents/.bobp-inventory lists what bobp wrote. All reads/writes enforce parent-chain
    symlink checks, O_NOFOLLOW | O_NONBLOCK regular-file reads with fail-closed
    size caps (SEC-005), atomic writes (SEC-006), and terminal output
    sanitization (SEC-007).
"""

import os
import re
import stat
from pathlib import Path

from . import _inventory, _skill_layout
from ._common import (
    INVENTORY_NAME,
    check_dir_chain,
    dir_chain_is_safe,
    file_matches_lf,
    normalize_lf,
    printable,
    read_regular_safe,
    write_text_safely,
)
from ._skill_layout import Action, valid_name

HARNESS_SPECS: "dict[str, tuple[str, str]]" = {
    "claude": (".claude/agents", ".md"),
    "codex": (".codex/agents", ".toml"),
    "gemini": (".gemini/agents", ".md"),
}
HARNESS_ORDER: "tuple[str, ...]" = ("claude", "codex", "gemini")
MAX_GITIGNORE_BYTES = 256 * 1024
MAX_SUBAGENT_BYTES = 1024 * 1024
MAX_RELPATH_LEN = 128

_TRIPLE_QUOTES_RE = re.compile(r'"{3,}')


class SubagentLayoutError(Exception):
    """The project's harness subagent directories or manifest cannot be used safely."""


def _check_dir_chain(root: Path, rel_parts: "tuple[str, ...]", *, must_exist: bool = False) -> None:
    """Verify every directory component in `rel_parts` under `root` is not a symlink or non-dir."""
    check_dir_chain(
        root,
        rel_parts,
        must_exist=must_exist,
        error_cls=SubagentLayoutError,
        purpose="write subagents",
    )


_dir_chain_is_safe = dir_chain_is_safe
_read_regular_safe = read_regular_safe


def preflight(project: Path) -> None:
    """Validate agents/, all 3 harness dir chains, and the inventory before ANY write."""
    _check_dir_chain(project, ("agents",))
    for harness in HARNESS_ORDER:
        hdir, _ = HARNESS_SPECS[harness]
        _check_dir_chain(project, tuple(hdir.split("/")))

    manifest_path = project / "agents" / INVENTORY_NAME
    try:
        st = os.lstat(manifest_path)
    except FileNotFoundError:
        return
    except OSError as exc:
        raise SubagentLayoutError(
            f"Cannot inspect {printable(str(manifest_path))}: {printable(str(exc))}"
        ) from exc
    if stat.S_ISLNK(st.st_mode):
        raise SubagentLayoutError(
            f"{printable(str(manifest_path))} is a symlink; refusing to read or overwrite it."
        )
    if not stat.S_ISREG(st.st_mode):
        raise SubagentLayoutError(
            f"{printable(str(manifest_path))} is not a regular file; refusing to use it."
        )


def valid_subagent_relpath(line: str) -> bool:
    """Regex-free validation for an owned subagent project-relative POSIX path."""
    if not line or len(line) > MAX_RELPATH_LEN:
        return False
    for harness in HARNESS_ORDER:
        hdir, ext = HARNESS_SPECS[harness]
        prefix = f"{hdir}/"
        if line.startswith(prefix) and line.endswith(ext):
            stem = line[len(prefix) : len(line) - len(ext)]
            return "/" not in stem and valid_name(stem)
    return False


def read_manifest(project: Path) -> "set[str]":
    """Subagent paths bobp wrote, from the inventory."""
    if not _dir_chain_is_safe(project, ("agents",)):
        return set()
    return {p for p in _inventory.read(project / "agents")[1] if valid_subagent_relpath(p)}


def _subagent_section(path: str) -> bool:
    return any(path.startswith(f"{HARNESS_SPECS[h][0]}/") for h in HARNESS_ORDER)


def write_manifest(project: Path, relpaths: "set[str]") -> None:
    """Record `relpaths` as the installed subagents, without following symlinks."""
    _check_dir_chain(project, ("agents",))
    _inventory.replace(
        project / "agents", _subagent_section, [p for p in relpaths if valid_subagent_relpath(p)]
    )


def _unquote_yaml_scalar(raw: str) -> str:
    val = raw.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
        if val[0] == '"':
            import json

            try:
                return str(json.loads(val))
            except ValueError:
                return val[1:-1]
        return val[1:-1].replace("''", "'")
    return val


def parse_persona_skill(text: str, expected_name: "str | None" = None) -> "tuple[str, str, str]":
    """Parse YAML frontmatter (`name`, `description`) and body via a linear line-by-line scan."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("Persona SKILL.md missing opening '---' frontmatter fence.")
    end_idx: "int | None" = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        raise ValueError("Persona SKILL.md missing closing '---' frontmatter fence.")

    fields: dict[str, str] = {}
    for line in lines[1:end_idx]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" not in line:
            continue
        key, raw_val = line.split(":", 1)
        fields[key.strip()] = _unquote_yaml_scalar(raw_val)

    name = fields.get("name", "").strip()
    description = fields.get("description", "").strip()
    if not valid_name(name):
        raise ValueError(f"Invalid persona skill name: {name!r}")
    if expected_name is not None and name != expected_name:
        raise ValueError(f"Persona name {name!r} does not match directory {expected_name!r}")
    if not description:
        raise ValueError(f"Persona {name!r} has an empty description.")

    body = "\n".join(lines[end_idx + 1 :]).lstrip("\n").rstrip() + "\n"
    return name, description, body


def _yaml_double_quote(text: str) -> str:
    """Render `text` as a single-line YAML double-quoted scalar with full control escaping."""
    out = ['"']
    for ch in text:
        code = ord(ch)
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\r":
            out.append("\\r")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\b":
            out.append("\\b")
        elif ch == "\f":
            out.append("\\f")
        elif code < 0x20 or code == 0x7F or 0x80 <= code <= 0x9F or code in (0x2028, 0x2029):
            out.append(f"\\u{code:04x}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _toml_basic_string(text: str) -> str:
    """Render `text` as a single-line TOML basic string (escaping controls including 0x7F)."""
    out = ['"']
    for ch in text:
        code = ord(ch)
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\b":
            out.append("\\b")
        elif ch == "\t":
            out.append("\\t")
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\f":
            out.append("\\f")
        elif ch == "\r":
            out.append("\\r")
        elif code < 0x20 or code == 0x7F:
            out.append(f"\\u{code:04x}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _toml_multiline_string(text: str) -> str:
    """Render `text` as a TOML multiline basic string (`\"\"\"\\n...\\n\"\"\"`)."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    escaped_chars: list[str] = []
    for ch in normalized:
        code = ord(ch)
        if ch == "\\":
            escaped_chars.append("\\\\")
        elif ch in ("\n", "\t"):
            escaped_chars.append(ch)
        elif code < 0x20 or code == 0x7F:
            escaped_chars.append(f"\\u{code:04x}")
        else:
            escaped_chars.append(ch)
    escaped = "".join(escaped_chars)
    # Escape any run of 3+ quotes so it never terminates the multiline basic string.
    escaped = _TRIPLE_QUOTES_RE.sub(lambda m: '\\"' * len(m.group(0)), escaped)
    if not escaped.endswith("\n"):
        escaped += "\n"
    return f'"""\n{escaped}"""'


def _shared_memory_preamble(name: str) -> str:
    return (
        f"**Shared Working Memory:** Read and update `agents/{name}/state.md` and "
        "`agents/CHAT.md` at the project root (shared across Claude Code, Codex, "
        "and Gemini CLI — never store separate harness-local state)."
    )


def _generated_notice(name: str) -> str:
    role = _skill_layout.PERSONA_ROLE_SKILLS.get(name)
    pointer = f" (role skill: .agents/skills/{role}/SKILL.md)" if role else ""
    return (
        f"Generated by bobp from its packaged {name}/PERSONA.md{pointer} — "
        "overwritten by `bobp update`."
    )


def render_claude(name: str, description: str, body: str) -> str:
    """Render `.claude/agents/<name>.md`."""
    return (
        "---\n"
        f"name: {name}\n"
        f"description: {_yaml_double_quote(description)}\n"
        "---\n"
        f"<!-- {_generated_notice(name)} -->\n\n"
        f"{_shared_memory_preamble(name)}\n\n"
        f"{body}"
    )


def render_gemini(name: str, description: str, body: str) -> str:
    """Render `.gemini/agents/<name>.md`."""
    return (
        "---\n"
        f"name: {name}\n"
        f"description: {_yaml_double_quote(description)}\n"
        "kind: local\n"
        "---\n"
        f"<!-- {_generated_notice(name)} -->\n\n"
        f"{_shared_memory_preamble(name)}\n\n"
        f"{body}"
    )


def render_codex(name: str, description: str, body: str) -> str:
    """Render `.codex/agents/<name>.toml`."""
    instructions = f"{_shared_memory_preamble(name)}\n\n{body}"
    return (
        f"# {_generated_notice(name)}\n"
        f"name = {_toml_basic_string(name)}\n"
        f"description = {_toml_basic_string(description)}\n"
        f"developer_instructions = {_toml_multiline_string(instructions)}\n"
    )


_RENDERERS = {
    "claude": render_claude,
    "codex": render_codex,
    "gemini": render_gemini,
}


def compile_subagents(tmpl: Path) -> "dict[str, str]":
    """Compile all packaged PERSONA.md files into `{rel_path: content}` across all 3 harnesses.

    Raises ValueError naming the file for a symlinked or malformed persona source.
    """
    compiled: dict[str, str] = {}
    for name in _skill_layout.persona_names(tmpl):
        src = tmpl / "agents" / name / _skill_layout.PERSONA_FILE
        if src.is_symlink():
            raise ValueError(f"{printable(src.as_posix())}: persona source must not be a symlink.")
        try:
            raw = src.read_text(encoding="utf-8")
            parsed_name, description, body = parse_persona_skill(raw, expected_name=name)
        except ValueError as exc:
            raise ValueError(f"{printable(src.as_posix())}: {printable(str(exc))}") from exc
        for harness in HARNESS_ORDER:
            hdir, ext = HARNESS_SPECS[harness]
            rel = f"{hdir}/{parsed_name}{ext}"
            compiled[rel] = _RENDERERS[harness](parsed_name, description, body)
    return compiled


def place_subagents(project: Path, tmpl: Path, dry_run: bool = False) -> "list[Action]":
    """Install or refresh compiled subagent files for all 10 personas across 3 harnesses."""
    compiled = compile_subagents(tmpl)
    preflight(project)
    installed = read_manifest(project)
    actions: list[Action] = []

    for rel in sorted(compiled):
        dest = project / rel
        if dest.is_dir() and not dest.is_symlink():
            actions.append(Action("skipped", rel, "is a directory"))
            continue
        installed.add(rel)
        if file_matches_lf(dest, compiled[rel], max_bytes=MAX_SUBAGENT_BYTES):
            continue
        actions.append(Action("replace" if os.path.lexists(dest) else "create", rel))
        if not dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            write_text_safely(dest, compiled[rel])  # replaces a link, never its target

    if not dry_run and (project / "agents").is_dir():
        write_manifest(project, installed)
    return actions


def gitignore_hides_subagents(project: Path) -> "list[str]":
    """Return harness subagent dirs (e.g. `.claude/agents/`) hidden by `<project>/.gitignore`.

    Only literal rules naming a harness directory are recognised, and the last match
    wins. Git needs three things to be un-ignored: the harness directory, its
    `agents/` directory and the files in it.
    """
    return [hdir for hdir, excluded in _gitignore_exclusions(project).items() if any(excluded)]


def _parse_gitignore_rules(text: str) -> "list[tuple[str, bool]]":
    rules: list[tuple[str, bool]] = []
    for line in text.lstrip("\ufeff").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        pattern = line.removeprefix("!")
        rules.append((pattern.removeprefix("**/").removeprefix("/"), pattern != line))
    return rules


def _ignored_by(rules: "list[tuple[str, bool]]", rel: str) -> bool:
    """Do `rules` ignore file `rel` (`<top>/<name>`), by its directory or by a file pattern?

    Conservative: an unrecognised pattern counts as not ignoring, so the caller appends
    a redundant but harmless explicit rule.
    """
    top = rel.split("/", 1)[0]
    dir_ignored = file_ignored = False
    for pattern, negated in rules:
        if pattern in (top, f"{top}/"):
            dir_ignored = not negated
        elif pattern in (f"{top}/*", f"{top}/**", rel):
            file_ignored = not negated
    return dir_ignored or file_ignored


def _gitignore_exclusions(project: Path) -> "dict[str, list[bool]]":
    """Per subagent dir: is the harness dir, its `agents/` dir, or the agent files ignored?"""
    text = _read_regular_safe(project, ".gitignore", MAX_GITIGNORE_BYTES)
    if text is None:
        return {}
    rules = _parse_gitignore_rules(text)

    exclusions: "dict[str, list[bool]]" = {}
    for harness in HARNESS_ORDER:
        hdir, _ = HARNESS_SPECS[harness]
        top = hdir.split("/")[0]  # e.g. ".claude"
        matchers = (
            {top, f"{top}/"},  # the harness directory
            {f"{top}/*", f"{top}/**", f"{top}/**/", hdir, f"{hdir}/"},  # agents/
            {f"{top}/**", f"{hdir}/*", f"{hdir}/**"},  # the agent files
        )
        excluded = [False, False, False]
        for pattern, negated in rules:
            for level, patterns in enumerate(matchers):
                if pattern in patterns:
                    excluded[level] = not negated
        exclusions[f"{hdir}/"] = excluded
    return exclusions


def fix_gitignore(
    project: Path,
    dry_run: bool = False,
    *,
    extra_paths: "tuple[str, ...]" = (),
    ignore_paths: "tuple[str, ...]" = (),
) -> "tuple[list[str], str]":
    """Append rules to `<project>/.gitignore` so Git (and harnesses) see subagents & managed files.

    Existing lines are never rewritten: the last match wins, so appending is enough.
    Never appends `<top>/*` unless `<top>/` itself is currently ignored (avoiding
    clobbering earlier negations like `!.claude/agents/`), and always pairs `!<top>/`
    with `<top>/*` so unrelated local files (e.g. `.claude/settings.local.json`)
    remain ignored. Each of `ignore_paths` (per-user files such as
    `.claude/settings.local.json`) is appended unless the rules already ignore it.
    Returns `(rules appended, warning)`. A missing file is created only to hold
    `ignore_paths`; without them it is left missing.
    """
    path = project / ".gitignore"
    if not os.path.lexists(path):
        if not ignore_paths:
            return [], ""
        if not dry_run:
            write_text_safely(path, "\n".join(ignore_paths) + "\n")
        return list(ignore_paths), ""
    text = _read_regular_safe(project, ".gitignore", MAX_GITIGNORE_BYTES)
    if text is None:
        return [], (
            "Warning: .gitignore is a symlink, not a regular UTF-8 file, or too large, so it "
            "was left alone. If it ignores the agents directories, Claude will not see the agents."
        )

    rules = _parse_gitignore_rules(text)
    subagent_exclusions = _gitignore_exclusions(project)

    # Group extra_paths by top-level directory (e.g. ".claude" -> [".claude/settings.json"]).
    extras_by_top: dict[str, list[str]] = {}
    for rel in extra_paths:
        top = rel.split("/", 1)[0]
        extras_by_top.setdefault(top, []).append(rel)

    tops: list[str] = [HARNESS_SPECS[h][0].split("/")[0] for h in HARNESS_ORDER]
    for top in extras_by_top:
        if top not in tops:
            tops.append(top)

    hdir_by_top = {HARNESS_SPECS[h][0].split("/")[0]: f"{HARNESS_SPECS[h][0]}/" for h in HARNESS_ORDER}

    added: list[str] = []
    for top in tops:
        hdir = hdir_by_top.get(top)
        sub_excl = subagent_exclusions.get(hdir, [False, False, False]) if hdir else [False, False, False]

        top_patterns = {top, f"{top}/"}
        top_excluded = False
        for pattern, negated in rules:
            if pattern in top_patterns:
                top_excluded = not negated

        extras_for_top = extras_by_top.get(top, [])
        hidden_extras: list[str] = []
        for rel in extras_for_top:
            file_patterns = {f"{top}/*", f"{top}/**", rel}
            file_excluded = False
            for pattern, negated in rules:
                if pattern in file_patterns:
                    file_excluded = not negated
            if top_excluded or file_excluded:
                hidden_extras.append(rel)

        # Claude Code's skill entries (.claude/skills/<name>) must be committable too.
        sdir = ".claude/skills" if top == ".claude" else None
        skill_excluded = [False, False]  # the skills directory, the entries in it
        if sdir:
            levels = (
                {f"{top}/*", f"{top}/**", f"{top}/**/", sdir, f"{sdir}/"},
                {f"{top}/**", f"{sdir}/*", f"{sdir}/**"},
            )
            for pattern, negated in rules:
                for level, patterns in enumerate(levels):
                    if pattern in patterns:
                        skill_excluded[level] = not negated
        skills_hidden = bool(sdir and (top_excluded or any(skill_excluded)))

        hdir_excluded = bool(hdir and any(sub_excl))
        if not hdir_excluded and not hidden_extras and not skills_hidden:
            continue

        if top_excluded:
            # Whole harness dir ignored: un-ignore dir, re-ignore siblings, then un-ignore managed paths.
            added += [f"!{top}/", f"{top}/*"]
            if hdir:
                added += [f"!{hdir}", f"!{hdir}**"]
            for rel in extras_for_top:
                added.append(f"!{rel}")
        else:
            if hdir_excluded and hdir:
                added += [f"!{hdir}", f"!{hdir}**"]
            for rel in hidden_extras:
                added.append(f"!{rel}")
        if skills_hidden:
            added += [f"!{sdir}/", f"!{sdir}/**"]

    rules_after = rules + _parse_gitignore_rules("\n".join(added))
    for rel in ignore_paths:
        if not _ignored_by(rules_after, rel):
            added.append(rel)

    if added and not dry_run:
        eol = "\r\n" if "\r\n" in text else "\n"
        separator = "" if text.endswith("\n") else eol
        write_text_safely(path, text + separator + eol.join(added) + eol, newline="")
    return added, ""


def diff_subagents(project: Path, tmpl: Path) -> "list[str]":
    """Compare the shipped subagent files in `project` against freshly compiled templates."""
    lines: list[str] = []
    if not _dir_chain_is_safe(project, ("agents",)):
        lines.append("Skipped subagent diff: agents/ is a symlink or not a directory.")
        return lines

    compiled = compile_subagents(tmpl)
    for rel in sorted(compiled):
        target_text = _read_regular_safe(project, rel, MAX_SUBAGENT_BYTES)
        if target_text is None:
            lines.append(f"Only in template: {printable(rel)}")
        elif normalize_lf(target_text) != normalize_lf(compiled[rel]):
            lines.append(f"Files differ: {printable(rel)}")
    return lines


def pull_subagents(src: Path, dest: Path, *, dry_run: bool = False) -> "list[Path]":
    """Safely pull existing bobp-owned subagent files from `src` into `dest`."""
    updated: list[Path] = []
    if not _dir_chain_is_safe(dest, ("agents",)):
        return updated
    owned = read_manifest(dest)
    for rel in sorted(owned):
        src_text = _read_regular_safe(src, rel, MAX_SUBAGENT_BYTES)
        if src_text is None:
            continue
        dest_text = _read_regular_safe(dest, rel, MAX_SUBAGENT_BYTES)
        if dest_text is None:
            continue
        dest_path = dest / rel
        if not dry_run:
            write_text_safely(dest_path, src_text)
        updated.append(dest_path)
    return updated
