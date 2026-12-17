# Agent State

## Context
- Renamed packaged skill `init` → `bob-init` under `bobp/templates/` on 2026-12-17 to eliminate `/init` built-in slash-command collisions in Claude Code, Codex CLI, and Gemini CLI, and upgraded Mode A to parallel warm-boot all 10 persona subagents on harnesses supporting resumable subagents.
- Created `bobp/templates/agents/skills/bob-init/SKILL.md.txt` (`name: bob-init`; triggers `/bob-init`, `*init`, `*bob-init`, `*startup`, `/bob-protocol init`; Mode A parallel team warm-boot with subagent ID reuse + fallback on non-resumable harnesses or quiet start; Mode B delegates DRY to `.agents/skills/unpack/SKILL.md`).
- Removed `bobp/templates/agents/skills/init/SKILL.md.txt` and empty `bobp/templates/agents/skills/init/` directory.
- Updated all 11 packaged template files under `bobp/templates/` referencing `init`: `BOB_AGENTS.md`, `bob/PERSONA.md`, `bob/HELP.md`, `skills/unpack/SKILL.md.txt`, `skills/bob-protocol/SKILL.md.txt`, `skills/prompt/SKILL.md.txt`, `skills/personas/SKILL.md.txt`, and 4 docs (`BOB_PROTOCOL.md`, `STARTUP.md`, `SHORTHAND_GUIDE.md`, `WALKTHROUGH.md`).
- Verified zero stale `skills/init`, `/init`, or `` `init` `` skill references under `bobp/templates/` via `grep`, and passed `uv run bobp make lint` (exit 0).
- Edited authoritative `bobp/templates/` ONLY; did not hand-edit generated `.agents/skills/` or `agents/BOB_AGENTS.md` (Neo updates Python code/tests and runs `uv run bobp update .`).
- Previous work: renamed `prep-clear` → `pack` and `resume` → `unpack` across `bobp/templates/` on 2026-12-17.
- Durable prompt/eval notes remain at `agents/bob/persona_eval_2026-10-30.md` and `agents/bob/persona_sayings_eval_2026-10-30.md`; EVAL-E2E remains backlogged/deferred.

## Current Task
- **Status:** Completed — Rename packaged skill `init` → `bob-init` with parallel team warm-boot (100%).
- **Assigned to:** Bob (handed off to Neo for `*swe impl bob-init`).
- **Updated:** 2026-12-17.
- **Description:** Rename `bobp/templates/agents/skills/init/` to `bob-init/` and update Mode A for parallel warm-boot of all 10 persona subagents plus all template references under `bobp/templates/`.
- **Progress:**
  - [x] Created `bobp/templates/agents/skills/bob-init/SKILL.md.txt` with `name: bob-init`, parallel warm-boot Mode A, fallback/quiet-start handling, and DRY Mode B delegation to `unpack`
  - [x] Removed `bobp/templates/agents/skills/init/SKILL.md.txt` and empty `bobp/templates/agents/skills/init/`
  - [x] Updated all 11 template files across `bobp/templates/` (`BOB_AGENTS.md`, `bob/PERSONA.md`, `bob/HELP.md`, 4 skills, 4 docs)
  - [x] Verified zero stale references via `grep` and Mermaid diagrams via `uv run bobp make lint` (exit 0)
  - [x] Posted handoff to Neo in `agents/CHAT.md`
- **Blockers:** None.
- **Consultations:** None.

## Next Steps
1. Neo executes `*swe impl bob-init`: update Python code (`ROOT_AGENTS_POINTER_TEXT`, install/update/tests referencing `skills/init`), run `uv run bobp update .`, verify `uv run bobp diff .`, and run `bobp make test` + `bobp make lint`.
2. If review or UAT flags any template wording adjustment, Bob applies surgical edits under `bobp/templates/`.
