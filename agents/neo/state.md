# Agent State

## Context
- 2026-11-28 (owner corrections): `bobp update` is declarative like `terraform apply`; no backward compatibility; only memory is preserved. Owner rules: touch nothing outside the project, and say what you will do before doing it. 362 passed, 2 skipped.
- 2026-11-28 (Sprint 6): Sprint 6 Phase 2: persona dirs -> role skills; tests in tests/test_role_migration.py. Backlog: install --force should remove obsolete persona dirs.
- 2026-11-28: Sprint 4 Phase 1 passed all gates (Trin UAT, Switch Gate 5a after fixing SEC-008 & SEC-009, Morpheus `APPROVE`).
- 2026-11-28: Sprint 4 Phase 2 implemented via TDD (`tests/test_merge.py` RED → GREEN):
  - Implemented `merge_git_driver(base_path, ours_path, theirs_path, order="auto")` in `bobp/tools/merge.py` (`--git-driver BASE OURS THEIRS`).
  - 3-way preamble merge, 3-way entry merge keyed by entry identity with duplicate-key fallback, direction fallback (`ours -> theirs -> base -> asc`), conflict markers (`<<<<<<< ours` / `=======` / `>>>>>>> theirs`) + exit `1` on preamble/same-entry/delete-vs-modify conflicts, SEC-005 regular-file I/O on all 3 paths, writes strictly to `OURS`, never creates `.bak`.
  - Added unit, SEC-005 hostile-input, and isolated real-`git` E2E merge tests (`GIT_CONFIG_GLOBAL=/dev/null`, `shell=False`) across `CHAT.md`, `LESSONS.md`, and `DECISIONS.md`.
  - Full suite passed: `353 passed, 2 skipped, 218 subtests passed`.

## Current Task
**Status:** Sprint 6 complete & launched (2026-11-28), uncommitted.

## Next Steps
- Open: shipped instructions still say `$persona` invokes a persona in Codex (e.g. `bob-protocol` skill), which no longer works. Not started; wait for the owner.
1. Await owner direction (commit/release, live persona-eval, backlog in agents/mouse/sprint_log.md).
