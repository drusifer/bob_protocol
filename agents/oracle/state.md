# Agent State

## Context
- 2026-12-02 (groom follow-up): Completed all remaining doc-grooming proposals and mirror sync after Bob's and Tank's updates:
  - Rewrote `agents/PROJECT.md` from `agents/templates/_template_PROJECT.md` with source-backed facts (`pyproject.toml`, `Makefile`, `docs/SDLC.md`, `bobp/cli.py`).
  - Removed 5 obsolete loose notes via `git rm`: `agents/neo/via_mcp_fix_Summary_2026-04-12T12-56.md`, `agents/smith/bugs/sprint9_bug_001_schema_migration.md` (stray `via` bug; `agents/smith/bugs/` removed), `agents/oracle/template_audit_2026-10-29.md`, `agents/bob/persona_eval_2026-10-30.md`, `agents/bob/persona_sayings_eval_2026-10-30.md`.
  - Archived Sprint 1 artifacts via `git mv` into `docs/sprints/` (`USER_STORIES_SPRINT1.md`, `ARCH_SPRINT1.md`, `UAT_PLAN_SPRINT1.md`) and updated active references in `agents/mouse/sprint_log.md` and `docs/sprints/UAT_PLAN_SPRINT1.md`.
  - Synced live mirrors via `uv run bobp update .` (13 files changed: `pm`/`qa`/`sprint` skills, `cypher`/`trin` subagents across Claude/Codex/Gemini, `HELP.md`, `BOB_PROTOCOL.md`, `SHORTHAND_GUIDE.md`, `STARTUP.md`).
  - Verified `uv run bobp diff .` clean, `uv run bobp update . --dry-run` no changes, rubric hygiene clean, and `docs/SDLC.md` passes all 6 SDLC rubric criteria (`TRUE`, `WHOLE`, `CLEAN`, `CLASS`, `CHECK`, `GAPS`).
  - Targeted tests green: `test_skill_spec or test_skill_layout or test_role_migration` (46 passed, 331 subtests) and `test_subagent_layout or test_bob_manage` (27 passed, 38 subtests).
  - Previously open conflicts (`*plan story` order, `*qa uat`, `*pm launch`, `*pm plan sprint`, `STARTUP.md` auto-init wording) are all resolved and synced.
- 2026-12-02 (initial groom): Fixed broken links, machine-specific `file:///home/...` links, undefined commands, missing Switch chains, `/init`, stale counts, and `_template_PROJECT.md` in `ARTIFACTS.md`.
- Mirrors: live files must match `bobp/templates/` (skills are `SKILL.md.txt`). `docs/SDLC.md` is owned by Tank.

## Current Task
**Status:** 2026-12-02 `*ora groom` follow-up complete (100%, uncommitted).
**Grooming Gate Verdict:** `ACCURACY: PASS`, `USABILITY: PASS`, `CONSISTENCY: PASS`, `SYNC: PASS`.

## Next Steps
1. Hand off to `@Switch *sec review` / `bobp make security-scan` and `@Trin *qa test all` ahead of any owner-authorized version bump, commit, or release.
2. Do not bump version, commit, or push until explicitly directed by the owner.

---
*Last updated: 2026-12-02*
