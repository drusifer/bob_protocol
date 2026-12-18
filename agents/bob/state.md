# Agent State

## Context
- Completed Sprint 8 Phase 1 Task 1.1 (`AGENTS.md` Single Source of Operating Rules) on 2026-12-18, strictly source-only under `bobp/templates/` (no generated installed files or Python modules touched; `bobp update .` and `bobp make test` intentionally deferred until Phase 2 updates `_skill_layout.py`).
- Created `bobp/templates/root/AGENTS.md.txt` (12,160 bytes, well under the 24,576-byte Codex budget) from `bobp/templates/agents/BOB_AGENTS.md` and removed `bobp/templates/agents/BOB_AGENTS.md`:
  - Added generated-file + `agents/PROJECT.md` header note, merged session-start (`bob-init`/`unpack`) and standing persona-subagent request once each at the top, changed `"See ... there"` to `"below"`, preserved all sections and Core Operational Principles 1–11, converted all 24 relative links to root-relative paths (0 `../`, 0 missing targets), and ended with `<!-- Installed by bobp and overwritten by \`bobp update\`. -->`.
- Created `bobp/templates/root/CLAUDE.md.txt` and `bobp/templates/root/GEMINI.md.txt` per `STORY-AGS-2 AC 1` and Architecture §3/§5 (`@`-free explanatory sentence naming `Claude Code` / `Gemini CLI` and `agents/PROJECT.md`, blank line, `@AGENTS.md`, blank line, marker line).
- Scrubbed all 18 `BOB_AGENTS` template references under `bobp/templates/` to point to root `AGENTS.md` (all 10 `*/PERSONA.md`, `skills/{bloop,bob-init,bob-protocol,bob-tools,doc,personas,unpack}/SKILL.md.txt`, and `docs/BOB_PROTOCOL.md`).
- Verified: `BOB_AGENTS_MATCHES=0` in `bobp/templates/`, `DOTDOT_MATCHES=0` in `bobp/templates/root/AGENTS.md.txt`, `AGENTS_BYTES=12160` (`< 24576`), `LINK_COUNT=24; MISSING_LINKS=0`, `CR=0 BOM=0` across all 21 created/updated files, `SESSION_START_COUNT=1`, `STANDING_REQ_COUNT=1`, `DELETED_BOB_AGENTS=True`.
- Earlier prompt history: renamed `init` → `bob-init`, `prep-clear` → `pack`, `resume` → `unpack`; added Step 0 operating-rules load and Conductor Relay to `pack`/`bob-init`/`unpack`. Durable eval notes at `agents/bob/persona_eval_2026-10-30.md` and `agents/bob/persona_sayings_eval_2026-10-30.md`.

## Current Task
- **Status:** Completed — `*reprompt` for Task-ID inter-agent comms & Mouse single-owner plan updates (`*sm add` / `*sm update`).
- **Assigned to:** Bob (`*reprompt`).
- **Updated:** 2026-12-18.
- **Description:** Updated 9 packaged templates (`bobp/templates/root/AGENTS.md.txt`, `sm/SKILL.md.txt`, `mouse/PERSONA.md`, `bloop/SKILL.md.txt`, `chat/SKILL.md.txt`, `bob-protocol/SKILL.md.txt`, `_template_task.md`, `HELP.md`, `SHORTHAND_GUIDE.md`) so multi-persona briefs and `CHAT.md` handoffs cite canonical Task IDs in root `task.md` (deltas only) and all plan/scope/guardrail changes route through Mouse (`*sm add` / `*sm update`). Synced 11 installed artifacts via `uv run bobp update .` (`uv run bobp diff .` clean; `AGENTS.md` 13,167 B). Uncommitted pending user direction.
- **Blockers:** None.

## Next Steps
1. Await user direction (commit/push, or additional protocol refinements).
