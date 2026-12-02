# Agent State

## Context
- **Owner rules:**
  - Say what you will do before doing it; wait for approval on changes.
  - Touch nothing outside the project. Do not raise the owner's global Codex config.
  - No backward compatibility. `bobp update` behaves like a package install; only memory is preserved.
  - No copies; keep it DRY. Keep answers plain and not overcomplicated.
  - Do not rerun tests or scans already run. Do not hand-search for secrets; gitleaks (pre-commit hook, `bobp make security-scan`) does that.
  - No CI. The owner does not care about old Pythons or branch protection here.
- **Released:** `bobp 0.4.0` is on PyPI (release workflow run 46301972032 succeeded) and on GitHub. Commits `5ec06d7` (sprint 6 + installer + Claude eval target), `8cca6dd` (CI removed), `71de4d3` (bump). Released without rerunning tests, at the owner's direction.
- **Persona eval:** `--target claude` (2026-11-29): 10 of 11 passed; `bob-persona-authoring` failed one criterion Jev flagged for manual review. Codex target not run on this layout (usage limit). Reports in `build/persona-eval/claude/`.
- **Layout complaint (unresolved):** the owner says harness-specific entries should be symbolic references, not copies ("keep it dry... You've created a monster"; "I want one layout and only one"). Rejected: untracking installed files in this repo; then, after research, "No, don't do any of that" to personas-as-skills with `.claude/skills` links. Do not re-propose either.
- **Facts:** git tracks no symlinks. Up to 0.2.0 one real copy lived under `agents/` with harness symlinks; 0.3.0 switched to copies. This repo tracks installed output, so skills, templates and docs are in git twice, plus 30 generated persona files.
- **Standards research (official docs):** `.agents/skills/` is a convention read by Codex, Gemini CLI, Cursor, Copilot. Claude Code reads only `.claude/skills/` (follows symlinks) and reads `AGENTS.md` only without a `CLAUDE.md`. No standard exists for subagents/personas (`.claude/agents/*.md`, `.codex/agents/*.toml`, `.gemini/agents/*.md`).
- **Personas:** no special cases. Minor differences: `bob/` ships `HELP.md` (protocol-wide help); `oracle/` seeds `lessons.md`, `memory.md`; Switch has four sayings; Bob has no personality eval, Morpheus has two suites.

## Current Task
- **Status:** Waiting
- **Assigned to:** Neo
- **Started:** 2026-11-29
- **Description:** Decide the skill/persona layout with the owner.
- **Progress:** Release finished. Layout discussion open; nothing changed for it.
- **Blockers:** Owner has not said what layout they want.
- **Consultations:** None.

## Next Steps
- **Immediate next action:** Wait for the owner's direction on the layout; ask what they want rather than proposing a rejected option again.
- **Waiting on:** Owner.
- **Planned work:** Only if asked:
  - Uncommitted: this file, `agents/CHAT.md`, `agents/CHAT.diagram.md` (checkpoint).
  - `agents/PROJECT.md` is still the old format with a `via` section.
  - Shipped instructions still say `$persona` invokes a persona in Codex, which no longer works.
  - Old loose notes in `agents/<persona>/`, e.g. `agents/neo/via_mcp_fix_Summary_2026-04-12T12-56.md`.

---
*Last updated: 2026-11-29*
