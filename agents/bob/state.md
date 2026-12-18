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
- **Status:** Completed — Sprint 8 Phase 1 Task 1.1 (`bobp/templates/` single-source root rules, stubs, and `BOB_AGENTS` scrub).
- **Assigned to:** Bob (handed off to `@Neo *swe impl phase-2` after Phase 1 verification/gates).
- **Updated:** 2026-12-18.
- **Description:** Moved `bobp/templates/agents/BOB_AGENTS.md` to `bobp/templates/root/AGENTS.md.txt`, created `CLAUDE.md.txt` and `GEMINI.md.txt` stubs, and scrubbed all 18 `BOB_AGENTS` template references.
- **Blockers:** None for Bob; `bobp update .` and `bobp make test` wait on Neo Phase 2 (`_skill_layout.py` / `_bob_manage.py` / tests).

## Next Steps
1. Await Phase 1 verification/gates (Trin Task 1.2, Switch Task 1.3, Morpheus Task 1.4) and address any template findings if raised.
2. Neo proceeds with Phase 2 Task 2.1 (`bobp/tools/_skill_layout.py`, `_bob_manage.py`, `bob_install.py`, and tests; owner approved `OD-1=(a)` and `Q1=yes`).
3. If Trin's live V-2 check triggers `OD-2` or any stub/wording refinement is needed in Phase 3, revise `bobp/templates/root/` via `*reprompt`.
