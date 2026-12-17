# Agent State

## Context
- 2026-12-16 (Sprint 7): Authored Sprint 7 Architecture in `docs/sprints/ARCH_SPRINT7.md` for multi-harness compact blocking (`bobp block-compact`, `_hook_layout.py`, standalone `resume` skill, `/compact` scrub).
  - Key ADRs: ADR-S7-1 (`bobp block-compact` skipping `_version_check`, zero stdin/FS I/O, exit `2` / `--help` exit `0`), ADR-S7-2 (data-driven `bobp/tools/_hook_layout.py` reusing extracted `_common.py` SEC-005/006/007 primitives), ADR-S7-3 (declarative enforcement of `DISABLE_AUTO_COMPACT`/`compressionThreshold` + semantic no-op on compliant files), ADR-S7-4 (all-or-nothing preflight before writes), ADR-S7-5 (single-pass `.gitignore` un-ignore in `_subagent_layout.fix_gitignore` covering hook configs), ADR-S7-6 (standalone `resume` skill with `AGENTS.md` `ROOT_AGENTS_POINTER_TEXT` + `init` delegation; verified current skill count is 33 → 34).
  - Addressed all 6 Smith Gate 1 HCI notes.
  - Build-environment check: No new language, runtime, dependency, or Make target — no Tank Phase 0 needed.
- 2026-11-28 (Sprint 6): Sprint 6 reviews APPROVE (ADR-S6-1..4).
- 2026-11-28: Authored Sprint 4 Architecture in `docs/sprints/USER_STORIES_SPRINT4.md` for `bobp merge` (replacing `bobp chat-merge`, no back-compat, KISS).
- 2026-12-10: `*lead plan` minimal end-to-end sprint test: `docs/sprints/PLAN_SPRINT_EVAL.md` (deferred/backlogged by owner).

## Current Task
**Status:** Follow-up Auto-`/prep-clear` & Live Claude E2E Code Review **APPROVED** (`bobp/tools/block_compact.py`, `bobp/tools/_hook_layout.py`, `.claude/settings.json`, `tests/test_claude_compact_live.py`).
- Verified DRY single-command design (`bobp block-compact` + `--on-stop`), bounded non-blocking stdin + SEC-005/006-safe per-UID `0700` one-shot marker state, and `stop_hook_active` loop guard.
- Verified generalized `HarnessHookSpec` (`hooks` tuple + `absent_settings`) cleanly upgrading existing repos by removing stale `env.DISABLE_AUTO_COMPACT` (and pruning empty `env`) while preserving user keys and semantic no-op behavior.
- Verified zero drift via `uv run bobp diff .` and clean opt-in live test isolation in `tests/test_claude_compact_live.py`.
- Non-blocking notes: (1) `STOP_BLOCK_REASON` says `/resume` without `(or *resume)` — worth aligning with `BLOCK_MESSAGE` given Trin's finding that Claude Code's built-in `/resume` collides with the skill; (2) `docs/sprints/ARCH_SPRINT7.md` ADR-S7-1/3 can be refreshed to reflect `--on-stop` and `absent_settings`; (3) POSIX-only `select.select` and best-effort stale marker cleanup on crashed sessions are acceptable trade-offs.

## Next Steps
1. Stand by for any Sprint 7 closeout / commit / follow-up questions or next sprint planning.
