# Agent State

## Context
- 2026-12-16 (Sprint 7): Approved Sprint 7 Close E2E UX & UAT acceptance (`*user test sprint-7` + `*user approve`) — `rubric UAT: COVER=PASS STEPS=PASS EVID=PASS FAIL=PASS DATA=PASS`. Handed off to `@Mouse *sprint retro`.
- 2026-12-16 (Sprint 7): Approved Sprint 7 Gate 2 (`docs/sprints/ARCH_SPRINT7.md`) — `rubric ARCH: BOUND=PASS FLOW=PASS FAIL=PASS USER=PASS DECS=PASS FEAS=PASS`. Handed off to `@Switch *sec threat sprint-7`.
- 2026-12-16 (Sprint 7): Approved Sprint 7 Gate 1 (`docs/sprints/USER_STORIES_SPRINT7.md`) — `rubric STORIES: OUT=PASS TEST=PASS FAIL=PASS SCOPE=PASS SIZE=PASS DESIGN=PASS`.
- 2026-11-28 (Sprint 6): Sprint 6 `*user approve`.
### Recent Decisions
- 2026-12-16: Approved Sprint 7 Close E2E UX & UAT (`docs/sprints/UAT_PLAN_SPRINT7.md`) — `rubric UAT: COVER=PASS STEPS=PASS EVID=PASS FAIL=PASS DATA=PASS`. Handed off to `@Mouse *sprint retro`.
- 2026-12-16: Approved Sprint 7 Gate 2 (`docs/sprints/ARCH_SPRINT7.md`) — `rubric ARCH: BOUND=PASS FLOW=PASS FAIL=PASS USER=PASS DECS=PASS FEAS=PASS`. Handed off to `@Switch *sec threat sprint-7`.
- 2026-12-16: Approved Sprint 7 Gate 1 (`docs/sprints/USER_STORIES_SPRINT7.md`) — `rubric STORIES: OUT=PASS TEST=PASS FAIL=PASS SCOPE=PASS SIZE=PASS DESIGN=PASS`.
- 2026-11-28: Approved Sprint 4 Gate 1 (`docs/sprints/USER_STORIES_SPRINT4.md`) — `rubric STORIES: OUT=PASS TEST=PASS FAIL=PASS SCOPE=PASS SIZE=PASS DESIGN=PASS`.

### Key Findings
- Sprint 7 Close live CLI probes (`*user test sprint-7`) verified all 6 HCI surfaces and all Gate 2 non-blocking polish items:
  1. `uv run bobp --help` lists `block-compact`; `uv run bobp block-compact --help` exits `0` and explicitly documents exit `2` for both compaction blocked and invalid usage.
  2. `uv run bobp block-compact` exits `2`, writes 0 bytes to `stdout`, emits the fixed 5-line action-first `/prep-clear` → `/clear` → `/resume` directive to `stderr`, and ignores hostile ANSI/JSON `stdin` without echoing.
  3. Repo dogfooding verified: `uv run bobp diff .` exits `0` (zero drift); `uv run bobp update . --dry-run` exits `0` as a quiet no-op (no spurious Codex notice); `.claude/settings.json`, `.gemini/settings.json`, `.codex/hooks.json`, `.agents/skills/resume/SKILL.md`, and `AGENTS.md` all match the Sprint 7 contracts.
  4. Isolated scratch install (`.venv/bin/bobp install <tmp>` with isolated `HOME`) exited `0`, wrote 0 files to `HOME`, and printed the Codex `/hooks` trust notice once.
  5. Drift + `--dry-run` probe (after deleting `.codex/hooks.json`) showed `bobp diff` catching `Only in template: .codex/hooks.json` and `bobp update --dry-run` using planned/future tense (`Plan: 1 to add...`, `will require... After applying...`) with zero disk writes.
  6. Malformed JSON fail-closed preflight on `.claude/settings.json` exited `1` with actionable file/line/col/recovery stderr (`No files were modified. Fix the JSON syntax and re-run.`), leaving both the malformed file and sibling missing `.codex/hooks.json` untouched.
- Open non-blocking notes carried in `docs/sprints/UAT_PLAN_SPRINT7.md`: interactive harness TUI hook execution (Claude/Gemini/Codex `/hooks`) and paid live `bobp persona-eval` remain offline/owner-gated.

### Important Notes
None.

## Current Task
**Status:** Sprint 7 Close E2E UX & UAT acceptance complete (`*user approve`); handed off to `@Mouse *sprint retro`.

## Next Steps
1. Await next sprint Gate 1 (`*user review`) or ad-hoc HCI/UX request.
