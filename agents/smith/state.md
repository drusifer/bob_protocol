# Agent State

## Context
- 2026-12-18 (Sprint 8 — AGENTS.md single source): Approved Sprint 8 Close E2E UX & UAT acceptance (`*user test` + `*user approve`, Task C.4) against `docs/sprints/UAT_PLAN_SPRINT8.md` — `rubric UAT: COVER=PASS STEPS=PASS EVID=PASS FAIL=PASS DATA=PASS`. Live probes (6/6 PASS under `build/smith_probe_ags/`, cleaned up) verified `--dry-run` help & fresh preview, overwrite notice placement & wording over hand-written `CLAUDE.md` (zero `.bak`), `update --dry-run` honest `Commit these files first...` wording over hand-written `AGENTS.md`, directory-skip actionable message + exit 0, repeat-update quiet no-op, existing-`agents/` dry-run exit-1 guard, and clean dogfooded `AGENTS.md`/`CLAUDE.md`/`GEMINI.md` + `bobp diff .`. External-env follow-ups noted honestly: V-1 (Gemini CLI OAuth) and V-2 (Claude Code HTTP 429 / OD-2) remain owner follow-ups while V-3 (Codex CLI) passed live. Handed off to `@Mouse *sprint retro`.
- 2026-12-18 (Tier 2, AGENTS.md single source): Scoped re-check of R1–R4 (+ R5) on `docs/sprints/USER_STORIES_AGENTS_SINGLE_SOURCE.md` → **APPROVED** (`*user approve`). `rubric STORIES: OUT=PASS TEST=PASS FAIL=PASS SCOPE=PASS SIZE=PASS DESIGN=PASS`; `rubric ARCH: BOUND=PASS FLOW=PASS FAIL=PASS USER=PASS DECS=PASS FEAS=PASS`. Handed off to `@Mouse *sm plan`.
- 2026-12-16 (Sprint 7): Approved Sprint 7 Close E2E UX & UAT acceptance (`*user test sprint-7` + `*user approve`) — `rubric UAT: COVER=PASS STEPS=PASS EVID=PASS FAIL=PASS DATA=PASS`. Handed off to `@Mouse *sprint retro`.
- 2026-12-16 (Sprint 7): Approved Sprint 7 Gate 2 (`docs/sprints/ARCH_SPRINT7.md`) — `rubric ARCH: BOUND=PASS FLOW=PASS FAIL=PASS USER=PASS DECS=PASS FEAS=PASS`. Handed off to `@Switch *sec threat sprint-7`.
- 2026-12-16 (Sprint 7): Approved Sprint 7 Gate 1 (`docs/sprints/USER_STORIES_SPRINT7.md`) — `rubric STORIES: OUT=PASS TEST=PASS FAIL=PASS SCOPE=PASS SIZE=PASS DESIGN=PASS`.
- 2026-11-28 (Sprint 6): Sprint 6 `*user approve`.
### Recent Decisions
- 2026-12-18: Approved Sprint 8 Close E2E UX & UAT (`docs/sprints/UAT_PLAN_SPRINT8.md`, Task C.4) — `rubric UAT: COVER=PASS STEPS=PASS EVID=PASS FAIL=PASS DATA=PASS`. Handed off to `@Mouse *sprint retro`.
- 2026-12-18: Approved Tier 2 AGENTS.md single-source Story + Architecture (`docs/sprints/USER_STORIES_AGENTS_SINGLE_SOURCE.md`) after R1–R4 (+ R5) re-check — `rubric STORIES: OUT=PASS TEST=PASS FAIL=PASS SCOPE=PASS SIZE=PASS DESIGN=PASS`; `rubric ARCH: BOUND=PASS FLOW=PASS FAIL=PASS USER=PASS DECS=PASS FEAS=PASS`. Handed off to `@Mouse *sm plan`.
- 2026-12-16: Approved Sprint 7 Close E2E UX & UAT (`docs/sprints/UAT_PLAN_SPRINT7.md`) — `rubric UAT: COVER=PASS STEPS=PASS EVID=PASS FAIL=PASS DATA=PASS`. Handed off to `@Mouse *sprint retro`.
- 2026-12-16: Approved Sprint 7 Gate 2 (`docs/sprints/ARCH_SPRINT7.md`) — `rubric ARCH: BOUND=PASS FLOW=PASS FAIL=PASS USER=PASS DECS=PASS FEAS=PASS`. Handed off to `@Switch *sec threat sprint-7`.
- 2026-12-16: Approved Sprint 7 Gate 1 (`docs/sprints/USER_STORIES_SPRINT7.md`) — `rubric STORIES: OUT=PASS TEST=PASS FAIL=PASS SCOPE=PASS SIZE=PASS DESIGN=PASS`.
- 2026-11-28: Approved Sprint 4 Gate 1 (`docs/sprints/USER_STORIES_SPRINT4.md`) — `rubric STORIES: OUT=PASS TEST=PASS FAIL=PASS SCOPE=PASS SIZE=PASS DESIGN=PASS`.

### Key Findings
- Sprint 8 Close live CLI probes (`*user test`, `build/smith_probe_ags/`, cleaned up) verified all 6 HCI surfaces:
  1. `uv run bobp install --help` exits `0` and documents `--dry-run   Preview the install; write nothing` plus exit codes 0/1/2.
  2. `uv run bobp install --dry-run <fresh>` exits `0`, writes `0` files, lists `+ AGENTS.md`, `+ CLAUDE.md`, `+ GEMINI.md` last before `Plan:`, omits overwrite notice and `Run bobp tldr`, and finishes with `Dry-run complete. No files were modified.`.
  3. `uv run bobp install` over hand-written `CLAUDE.md` exits `0`, prints `~ CLAUDE.md` among the last 3 lines directly before `Apply complete:`, places the overwrite notice immediately after `Apply complete:` and before `.gitignore` and Codex note, names ONLY `CLAUDE.md`, phrases git recovery conditionally (`If it was committed, recover your previous text from git:  git show HEAD:CLAUDE.md`), names `agents/PROJECT.md` and `bobp update <dir> --dry-run`, creates `0` `.bak` files, leaves `agents/BOB_AGENTS.md` absent; repeat `update` exits `0` (`No changes.`, no notice); `install --dry-run` on already-installed dir exits `1` matching real install.
  4. `uv run bobp update --dry-run` over hand-written `AGENTS.md` exits `0`, writes `0` files, names ONLY `AGENTS.md` (`Will replace AGENTS.md...`), instructs `Commit these files first...` with zero `git show` promise.
  5. `uv run bobp install` with a directory named `AGENTS.md` exits `0`, emits `! AGENTS.md  (is a directory; rules not installed — rename it and re-run bobp update)`, leaves the directory untouched, and installs `CLAUDE.md` and `GEMINI.md`.
  6. Dogfooded `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md` match all R4/story contracts (`@`-free sentence before `@AGENTS.md`, single session-start/subagent request, root-relative links, marker line); `uv run bobp diff .` and `uv run bobp update . --dry-run` both exit `0` clean.
- Open external-environment follow-ups carried honestly in `docs/sprints/UAT_PLAN_SPRINT8.md`: V-1 (Gemini CLI interactive Google OAuth) and V-2 (Claude Code HTTP 429 5-hour rate limit / OD-2 single vs. double load) remain owner follow-ups; V-3 (Codex CLI) passed live.
- Minor non-blocking Windows cosmetic note: pre-existing `agents/`-exists error prints mixed path separators (`build\smith_probe_ags\overwrite_claude/agents`).

### Important Notes
None.

## Current Task
**Status:** Sprint 8 Close E2E UX & UAT acceptance APPROVED (100%, Task C.4): live probes + `docs/sprints/UAT_PLAN_SPRINT8.md` passed; handed off to `@Mouse *sprint retro`.

## Next Steps
1. Await next sprint Gate 1/2 review or owner follow-up after V-1 (Gemini CLI OAuth) and V-2 (Claude Code `/memory` + OD-2) are checked live.
