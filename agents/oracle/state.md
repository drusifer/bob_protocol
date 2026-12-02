# Agent State

## Context
- 2026-12-02: `*ora groom` over the whole project docs after 0.4.0. Verified and fixed: links in `agents/BOB_AGENTS.md` and `bloop`; machine-specific `file:///home/...` links in shipped skills; commands not defined by any role skill (`*pm req`, `*ora search`, `*sm block`, `*qa strategy`); chains missing Switch or in the wrong order; `/init` (a built-in in Claude Code); stale counts, 0.1.0 note, `.bobp-subagents`, `setup-agent-links`, Via config claim; `_template_PROJECT.md` missing from ARTIFACTS.
- `$persona` in Codex: no longer present in shipped text; `PersonaInvocationWordingTests` guards it. Neo's state note is out of date.
- Mirrors: live files must match `bobp/templates/` (skills are `SKILL.md.txt`). A link checker reports dead links on packaged copies because they resolve only at the installed path.
- `docs/SDLC.md` is Tank's; report findings, do not edit.
- 2026-11-28 (Sprint 6): Phase 3 docs/mirrors; stale-pointer test in `tests/test_skill_spec.py`.

### Open conflicts (preserved, not rewritten)
- Story loop order: `story/SKILL.md` puts Smith Gate 2 before Trin; README-linked docs and HELP put Trin before Gate 2.
- `*qa uat` (impl, fix, uat, sprint skills) is not in the `qa` role skill; `*pm plan sprint` and `*pm launch` are not rows in the `pm` command interface.

## Current Task
**Status:** 2026-12-02 groom done (100%). Uncommitted. `bobp diff .` clean, `update --dry-run` no changes, 46 targeted tests passed. The owner's uncommitted edits (subagent delegation, run-init-at-start) are intact.

## Next Steps
1. Await the owner's decisions on the conflicts above and the proposals in the groom report (STARTUP wording vs run-init-at-start, `agents/PROJECT.md` format, SDLC items for Tank, loose notes in `agents/<persona>/`).
