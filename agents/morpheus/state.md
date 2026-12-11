# Agent State

## Context
- 2026-11-28 (Sprint 6): Sprint 6 reviews APPROVE (ADR-S6-1..4).
- 2026-11-28: Authored Sprint 4 Architecture in `docs/sprints/USER_STORIES_SPRINT4.md` for `bobp merge` (replacing `bobp chat-merge`, no back-compat, KISS).
- Key ADRs: ADR-S4-1 (single stdlib `bobp/tools/merge.py` exporting `BLOCK_SEP`/`parse_blocks` for `chat_report.py`), ADR-S4-2 (explicit `--git-driver BASE OURS THEIRS` flag), ADR-S4-3 (no `.bak` by default, opt-in `--backup`, never in driver mode), ADR-S4-4 (heading-level scoping for `heading`/`metadata` styles), ADR-S4-5 (exact-key 3-way merge emitting standard conflict markers on same-entry/preamble conflicts).
- Incorporated all 6 Smith Gate 1 HCI notes and SEC-005 regular-file I/O (`O_NOFOLLOW | O_NONBLOCK`, `fstat` `S_ISREG`, 10 MiB cap, `ftruncate` after `fstat`).
- Build-environment check: No new language, dependency, runtime, or Make target — no Tank Phase 0 needed.

- 2026-12-10: `*lead plan` minimal end-to-end sprint test: `docs/sprints/PLAN_SPRINT_EVAL.md`. Repo-only `tools/sprint_eval.py` calling `claude -p` directly (no Promptfoo/Jev), 5 pass/fail checks, 3 tasks (Neo, Trin/Neo, Tank), Switch gate before first live run. No live run yet; loading, subagent waiting and sandbox behavior unverified.

## Current Task
**Status:** Sprint-test plan drafted (100%); awaiting Trin (grading/pass rule) and user approval. Nothing built.

## Next Steps
1. `@Trin` finalizes the Checks section of the plan.
2. User answers the 4 open decisions; then Neo builds task 1 (fixture, runner, `--smoke`).
