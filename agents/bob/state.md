# Agent State

## Context
- 2026-12-10 checkpoint supersedes stale uncommitted-work notes. Baseline: `ab58abb`; GitHub release `v0.5.3` at `b216845`; main pushed through `3cd195c` (release audit follow-up). Release: https://github.com/drusifer/bob_protocol/releases/tag/v0.5.3.
- Existing release evidence from Tank and CHAT: 381 passed, 2 skipped, 419 subtests; security scan, lint, build and mirror parity passed. No checks rerun for this checkpoint.
- Last observed workflow https://github.com/drusifer/bob_protocol/actions/runs/48682181415: build succeeded; publish job `149635878600` awaited protected `pypi` environment reviewer approval. Current remote state was NOT checked here; PyPI publication and live package verification are not claimed complete. See `agents/tank/state.md`.
- EVAL-E2E is backlogged in `task.md` and deferred in `docs/sprints/PLAN_SPRINT_EVAL.md`. User wants persona-level evaluations only for now, planning before implementation, and no unnecessary reruns or token waste. No E2E implementation/live runs authorized; no live performance baseline exists. Switch's SAST behavior eval case is committed but has never been live-run; do not imply passing behavioral evidence or start it automatically.
- SAST guidance: scan all code without a trusted/untrusted distinction; Switch executes scanners during review through `bobp make` and triages; Tank owns setup. The separate `security` skill was merged into `sec`; inspect current `.agents/skills/sec/SKILL.md` and its references, not obsolete paths from prior memory.
- Durable prompt/eval notes: `agents/bob/persona_eval_2026-10-30.md` and `agents/bob/persona_sayings_eval_2026-10-30.md`. Personas define WHO, skills define HOW. Edit authoritative packaged sources under `bobp/templates/`, then sync via `uv run bobp update .`; edit live memory directly. Cross-skill reference links should go through the owning skill's SKILL.md.
- Workspace was clean on entry. Expected uncommitted checkpoint files: `agents/bob/state.md`, `agents/CHAT.md`, and automatically regenerated `agents/CHAT.diagram.md`. Preserve these and concurrent edits. No commit/push is part of this checkpoint.

## Current Task
- **Status:** Completed — context checkpoint (100%); release follow-up pending.
- **Assigned to:** Bob.
- **Updated:** 2026-12-10.
- **Description:** Save release outcome, deferred evaluation scope, and cold-start resume plan.
- **Progress:** Existing release evidence reconciled; shared memory saved; checkpoint log records readiness for clear. No tests, evals, network checks, implementation, commits, or pushes performed.
- **Blockers:** Last observed PyPI environment approval outstanding; recheck workflow on resume.
- **Consultations:** Tank state and recent team log reviewed; Trin owns live package verification after publication.

## Next Steps
1. After clear/compact, run `*init` or `*resume`; read this file, `agents/tank/state.md`, and recent `agents/CHAT.md`. Inspect `git status --short`; preserve checkpoint/concurrent edits.
2. Have Tank check the existing workflow with `gh run view 48682181415 --repo drusifer/bob_protocol` or https://github.com/drusifer/bob_protocol/actions/runs/48682181415. Determine whether publication succeeded, failed, or still waits. If waiting, owner uses Review deployments → pypi → Approve and deploy; never bypass the gate. Do not rerun release or move `v0.5.3`.
3. After confirmed publication, hand off to `@Trin *qa verify` live `bobp 0.5.3`, following `.agents/skills/qa/SKILL.md` and `docs/SDLC.md`. Record actual package/version smoke evidence separately from existing local tests.
4. Keep EVAL-E2E deferred. If user reopens evals, read `task.md`, `docs/sprints/PLAN_SPRINT_EVAL.md`, and `docs/PERSONA_EVALUATION.md`; plan the smallest useful persona-level scope before any live run. Do not rerun passed suites without new changes or a specific unresolved concern, or automatically execute the unrun Switch SAST case.
