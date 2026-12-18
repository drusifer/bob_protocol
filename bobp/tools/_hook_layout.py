"""Data-driven multi-harness compact-blocking hook & settings layout engine.

TLDR:
    Manages project-local compact-blocking configuration across all three AI
    coding harnesses from a single `HARNESS_HOOK_SPECS` specification table:
      - Claude Code:  .claude/settings.json (PreCompact -> `bobp block-compact`,
                      Stop -> `bobp block-compact --on-stop`, removes stale
                      `env.DISABLE_AUTO_COMPACT` so PreCompact:auto fires and triggers
                      automatic `/pack` handoff)
      - Gemini CLI:   .gemini/settings.json (PreCompress + model.compressionThreshold=0.99)
      - OpenAI Codex: .codex/hooks.json     (PreCompact + once-per-run /hooks trust notice)

    Preflight validates every config path and JSON payload before any write begins
    (fail-closed, SEC-005/006/007). Merges preserve unrelated user settings and hooks
    verbatim, declaratively enforce Bob Protocol keys, and treat semantically compliant
    files as no-ops.

    place_allow_rules() merges the bobp permission allow rules into the per-user,
    git-ignored .claude/settings.local.json (never the shared settings.json). That
    file is not inventoried or diffed; if it cannot be read or parsed it is left
    unchanged with a warning instead of aborting the install.
"""

import copy
import json
from dataclasses import dataclass
from pathlib import Path

from ._common import check_dir_chain, printable, read_regular_strict, write_text_safely
from ._skill_layout import Action

HOOK_COMMAND = "bobp block-compact"
STOP_HOOK_COMMAND = "bobp block-compact --on-stop"
MAX_CONFIG_BYTES = 256 * 1024

LOCAL_SETTINGS_RELPATH = ".claude/settings.local.json"
ALLOW_RULES: "tuple[str, ...]" = ("Bash(bobp *)", "PowerShell(bobp *)")

_CODEX_NOTICE_APPLIED = (
    "Note (Codex): OpenAI Codex CLI requires explicit user trust before project hooks "
    "in .codex/hooks.json execute. Run /hooks in Codex to review and approve the PreCompact hook."
)
_CODEX_NOTICE_DRY_RUN = (
    "Note (Codex): OpenAI Codex CLI will require explicit user trust before project hooks "
    "in .codex/hooks.json execute. After applying, run /hooks in Codex to review and approve "
    "the PreCompact hook."
)


class HookLayoutError(Exception):
    """A project harness hook/settings file cannot be inspected or updated safely."""


@dataclass(frozen=True)
class HarnessHookSpec:
    """Declarative specification for one harness's compact-blocking config file."""

    harness: str
    rel_path: str
    hooks: "tuple[tuple[str, str], ...]"
    extra_settings: "tuple[tuple[str, str, object], ...]" = ()
    absent_settings: "tuple[tuple[str, str], ...]" = ()


HARNESS_HOOK_SPECS: "tuple[HarnessHookSpec, ...]" = (
    HarnessHookSpec(
        harness="claude",
        rel_path=".claude/settings.json",
        hooks=(
            ("PreCompact", HOOK_COMMAND),
            ("Stop", STOP_HOOK_COMMAND),
        ),
        absent_settings=(("env", "DISABLE_AUTO_COMPACT"),),
    ),
    HarnessHookSpec(
        harness="gemini",
        rel_path=".gemini/settings.json",
        hooks=(("PreCompress", HOOK_COMMAND),),
        extra_settings=(("model", "compressionThreshold", 0.99),),
    ),
    HarnessHookSpec(
        harness="codex",
        rel_path=".codex/hooks.json",
        hooks=(("PreCompact", HOOK_COMMAND),),
    ),
)

MANAGED_RELPATHS: "tuple[str, ...]" = tuple(spec.rel_path for spec in HARNESS_HOOK_SPECS)


def codex_trust_notice(*, dry_run: bool = False) -> str:
    """Return the once-per-run Codex `/hooks` trust notice in applied or planned tense."""
    return _CODEX_NOTICE_DRY_RUN if dry_run else _CODEX_NOTICE_APPLIED


def _setting_matches(actual: object, expected: object) -> bool:
    if isinstance(actual, bool) != isinstance(expected, bool):
        return False
    return actual == expected


def _has_hook_command(data: "dict[str, object]", event: str, command: str) -> bool:
    """Return True if `hooks.<event>` already contains a command hook equal to `command`."""
    hooks = data.get("hooks")
    if not isinstance(hooks, dict):
        return False
    groups = hooks.get(event)
    if not isinstance(groups, list):
        return False
    for group in groups:
        if not isinstance(group, dict):
            continue
        nested = group.get("hooks")
        if not isinstance(nested, list):
            continue
        for entry in nested:
            if (
                isinstance(entry, dict)
                and entry.get("type") == "command"
                and entry.get("command") == command
            ):
                return True
    return False


def _missing_or_mismatched(data: "dict[str, object]", spec: HarnessHookSpec) -> "list[str]":
    """Return dotted names of missing, mismatched, or forbidden Bob Protocol keys/hooks."""
    issues: list[str] = []
    for section, key, expected in spec.extra_settings:
        sec_val = data.get(section)
        if not isinstance(sec_val, dict) or key not in sec_val or not _setting_matches(
            sec_val[key], expected
        ):
            issues.append(f"{section}.{key}")
    for section, key in spec.absent_settings:
        sec_val = data.get(section)
        if isinstance(sec_val, dict) and key in sec_val:
            issues.append(f"{section}.{key}")
    for event, command in spec.hooks:
        if not _has_hook_command(data, event, command):
            issues.append(f"hooks.{event}")
    return issues


def _load_and_validate(project: Path, spec: HarnessHookSpec) -> "dict[str, object] | None":
    """Safely read and validate an existing harness config, or return None if absent."""
    safe_rel = printable(spec.rel_path)
    parent_parts = Path(spec.rel_path).parent.parts
    if parent_parts:
        try:
            check_dir_chain(
                project,
                parent_parts,
                error_cls=HookLayoutError,
                purpose="write hook configs",
            )
        except HookLayoutError as exc:
            raise HookLayoutError(
                f"{printable(str(exc))} No files were modified. "
                f"Fix or replace {safe_rel}'s parent directory and re-run."
            ) from exc

    try:
        raw = read_regular_strict(
            project, spec.rel_path, MAX_CONFIG_BYTES, error_cls=HookLayoutError
        )
    except HookLayoutError as exc:
        raise HookLayoutError(
            f"{printable(str(exc))} No files were modified. "
            f"Fix or remove {safe_rel} and re-run."
        ) from exc

    if raw is None:
        return None

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise HookLayoutError(
            f"{safe_rel} contains invalid JSON (line {exc.lineno}, col {exc.colno}: "
            f"{printable(exc.msg)}). No files were modified. Fix the JSON syntax and re-run."
        ) from exc
    except RecursionError as exc:
        raise HookLayoutError(
            f"{safe_rel} JSON is too deeply nested to parse safely. "
            f"No files were modified. Simplify or repair {safe_rel} and re-run."
        ) from exc

    if not isinstance(data, dict):
        raise HookLayoutError(
            f"{safe_rel} must contain a JSON object at top level. "
            f"No files were modified. Fix or replace {safe_rel} and re-run."
        )

    if "hooks" in data:
        if not isinstance(data["hooks"], dict):
            raise HookLayoutError(
                f"{safe_rel}: 'hooks' must be a JSON object. "
                f"No files were modified. Fix {safe_rel} and re-run."
            )
        for event, _ in spec.hooks:
            if event in data["hooks"] and not isinstance(data["hooks"][event], list):
                raise HookLayoutError(
                    f"{safe_rel}: 'hooks.{event}' must be a JSON array. "
                    f"No files were modified. Fix {safe_rel} and re-run."
                )

    checked_sections = {section for section, _, _ in spec.extra_settings} | {
        section for section, _ in spec.absent_settings
    }
    for section in sorted(checked_sections):
        if section in data and not isinstance(data[section], dict):
            raise HookLayoutError(
                f"{safe_rel}: '{section}' must be a JSON object. "
                f"No files were modified. Fix {safe_rel} and re-run."
            )

    return data


def _merge_spec(
    existing: "dict[str, object] | None", spec: HarnessHookSpec
) -> "dict[str, object]":
    """Non-destructively merge Bob Protocol keys and hook entries into `existing`."""
    merged: dict[str, object] = copy.deepcopy(existing) if existing is not None else {}
    for section, key, expected in spec.extra_settings:
        sec_obj = merged.setdefault(section, {})
        assert isinstance(sec_obj, dict)
        sec_obj[key] = expected

    for section, key in spec.absent_settings:
        sec_obj = merged.get(section)
        if isinstance(sec_obj, dict) and key in sec_obj:
            del sec_obj[key]
            if not sec_obj:
                del merged[section]

    hooks_obj = merged.setdefault("hooks", {})
    assert isinstance(hooks_obj, dict)
    for event, command in spec.hooks:
        event_list = hooks_obj.setdefault(event, [])
        assert isinstance(event_list, list)
        if not _has_hook_command(merged, event, command):
            event_list.append({"hooks": [{"type": "command", "command": command}]})
    return merged


def preflight(project: Path) -> None:
    """Validate all harness hook directories and existing JSON configs before ANY write."""
    for spec in HARNESS_HOOK_SPECS:
        _load_and_validate(project, spec)


def place_hooks(project: Path, *, dry_run: bool = False) -> "list[Action]":
    """Create or non-destructively update compact-blocking configs for all 3 harnesses."""
    preflight(project)
    actions: list[Action] = []
    for spec in HARNESS_HOOK_SPECS:
        existing = _load_and_validate(project, spec)
        if existing is None:
            merged = _merge_spec(None, spec)
            actions.append(Action("create", spec.rel_path, "Bob Protocol compact-blocking hook"))
            if not dry_run:
                dest = project / spec.rel_path
                dest.parent.mkdir(parents=True, exist_ok=True)
                write_text_safely(dest, json.dumps(merged, indent=2) + "\n")
            continue

        if not _missing_or_mismatched(existing, spec):
            continue

        merged = _merge_spec(existing, spec)
        actions.append(Action("replace", spec.rel_path, "merge Bob Protocol compact-blocking hook"))
        if not dry_run:
            write_text_safely(project / spec.rel_path, json.dumps(merged, indent=2) + "\n")
    return actions


def place_allow_rules(project: Path, *, dry_run: bool = False) -> "list[Action]":
    """Merge ALLOW_RULES into the per-user .claude/settings.local.json, non-destructively.

    Creates the file if missing, keeps every existing key and permission entry, adds
    only missing rules (idempotent). A file that cannot be read safely, is not valid
    JSON, or has the wrong shape is left unchanged and reported as skipped.
    """
    rel = LOCAL_SETTINGS_RELPATH

    def skipped(reason: str) -> "list[Action]":
        return [Action("skipped", rel, f"{printable(reason, limit=160)}; left unchanged")]

    try:
        raw = read_regular_strict(project, rel, MAX_CONFIG_BYTES, error_cls=HookLayoutError)
    except HookLayoutError as exc:
        return skipped(str(exc))
    if raw is None:
        data: "dict[str, object]" = {}
    elif raw.startswith("\ufeff"):
        return skipped("has a UTF-8 BOM")
    else:
        try:
            loaded = json.loads(raw)
        except json.JSONDecodeError as exc:
            return skipped(f"invalid JSON (line {exc.lineno}, col {exc.colno})")
        except RecursionError:
            return skipped("JSON too deeply nested")
        if not isinstance(loaded, dict):
            return skipped("top level is not a JSON object")
        data = loaded

    permissions = data.get("permissions", {})
    if not isinstance(permissions, dict):
        return skipped("'permissions' is not a JSON object")
    allow = permissions.get("allow", [])
    if not isinstance(allow, list):
        return skipped("'permissions.allow' is not a JSON array")

    deny = permissions.get("deny", [])
    notes = [
        Action("note", rel, f"permissions.deny holds {rule}, which overrides the allow rule")
        for rule in ALLOW_RULES
        if isinstance(deny, list) and rule in deny
    ]

    missing = [rule for rule in ALLOW_RULES if rule not in allow]
    if not missing:
        return notes

    merged = copy.deepcopy(data)
    merged_permissions = merged.setdefault("permissions", {})
    assert isinstance(merged_permissions, dict)
    merged_allow = merged_permissions.setdefault("allow", [])
    assert isinstance(merged_allow, list)
    merged_allow.extend(missing)

    kind = "create" if raw is None else "replace"
    if not dry_run:
        dest = project / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        write_text_safely(dest, json.dumps(merged, indent=2) + "\n")
    return [Action(kind, rel, "bobp permission allow rules"), *notes]


def diff_hooks(project: Path) -> "list[str]":
    """Report missing, invalid, or non-compliant harness compact-blocking config files."""
    lines: list[str] = []
    for spec in HARNESS_HOOK_SPECS:
        safe_rel = printable(spec.rel_path)
        try:
            existing = _load_and_validate(project, spec)
        except HookLayoutError as exc:
            reason = printable(str(exc), limit=160)
            lines.append(f"Files differ: {safe_rel} ({reason})")
            continue
        if existing is None:
            lines.append(f"Only in template: {safe_rel}")
            continue
        issues = _missing_or_mismatched(existing, spec)
        if issues:
            lines.append(f"Files differ: {safe_rel} (missing/mismatched: {', '.join(issues)})")
    return lines
