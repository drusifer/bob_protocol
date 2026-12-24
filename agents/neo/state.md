# Neo — Agent State

## Context
- Skills fix (2026-12-22): Claude Code reads only .claude/skills/, so bobp/tools/_claude_skills.py gives each shipped skill a relative link there (copy if symlinks fail). Inventory: `.claude/skills/<n>` = link, `.claude/skills/<n>/SKILL.md` = copy.
- _bob_manage._update order: place and expose first, removals last. _skill_layout stages all skills, then swaps by rename (scratch in .agents/.bobp-tmp, .claude/.bobp-tmp).
- .gitignore un-ignore for .claude/skills: done by the conductor in bobp/tools/_subagent_layout.py, with three test expectations updated (not done or verified by Neo).
- User decision: NO SessionStart hook.
- User requirement: `bobp update` must leave skills in a working state.
- Earlier: folder task boards (_task_board.py, tasks.py); Python floor >=3.15; SEC-027 fixed. Backlog: some is_symlink-only guards follow junctions.
- Trap: `bobp make test-q ARGS` needs double quotes on Windows.

- Fixed the 3 findings from the first live `make eval` run in `bobp/eval/workspace.py` (while leaving CLI argv flags/permission modes, `checks.py`, `report.py`, `__init__.py`, `Makefile`, `bobp/templates/`, `docs/SDLC.md`, `agents/tasks/`, `task.md`, and `build/eval/run/` untouched).
- Finding 1: `prepare_workspace()` now calls `_seed_workspace_docs(target_dir)` right after `bobp install .` succeeds to seed `docs/SDLC.md` (only if absent via `os.path.lexists`) and overwrite the blank `agents/PROJECT.md` with clean, placeholder-free Python stdlib workspace facts.
- Finding 2: `run_harness()` now saves the exact `prompt_text` sent via stdin into `eval_logs/run_prompt.txt` (`RUN_PROMPT_FILE`) on non-`dry_run` executions (before `_run_captured`, so it is preserved even on timeout or non-zero exit). `dry_run=True` does not write `run_prompt.txt`.
- Finding 3: `default_prompt()` now prepends `_DEFAULT_PROMPT_HEADER` (autonomous non-interactive headless evaluation framing, no human available to answer questions/approve gates, proceed straight to a tested `solution.py`) before the full `checks.load_task()['prompt']` `merge_intervals` spec.

## Current Task
- Status: **COMPLETE** (100% — ready for next live eval run / review).
- Files changed:
  - `bobp/eval/workspace.py`:
    - Added `RUN_PROMPT_FILE = "run_prompt.txt"`, `_DEFAULT_PROMPT_HEADER`, `_SEEDED_SDLC_MD`, `_SEEDED_PROJECT_MD`, and `_seed_workspace_docs()`.
    - Updated `default_prompt()` to prepend `_DEFAULT_PROMPT_HEADER` to `checks.load_task()["prompt"]`.
    - Called `_seed_workspace_docs(target_dir)` right after `bobp install .` succeeds in `prepare_workspace()`.
    - Saved `prompt_text` to `logs_dir / RUN_PROMPT_FILE` via `write_text_safely()` in `run_harness()` before `_run_captured()` (non-`dry_run` only).
  - `tests/test_eval_workspace.py`:
    - Verified `prepare_workspace()` creates placeholder-free `docs/SDLC.md` and `agents/PROJECT.md`, and default `eval_logs/prompt.txt` includes both non-interactive autonomous directive and full `merge_intervals` spec.
    - Added `test_seed_workspace_docs_preserves_existing_sdlc_and_overwrites_project_md`.
    - Verified `dry_run=True` does not write `run_prompt.txt`, and non-`dry_run` writes exact stdin sent to `eval_logs/run_prompt.txt` for both default and `--prompt` override.
  - `tests/test_eval_cli.py`:
    - Verified `dry_run` omits `eval_logs/run_prompt.txt`, normal run records `eval_logs/prompt.txt` contents, and `--prompt` override records the exact override text.
- Verification:
  - `uv run bobp make test-q ARGS="-k 'eval_workspace or eval_cli or eval_checks'"` → **25 passed, 516 deselected, 37 subtests passed in 1.78s** (exit 0, `build/build.out`).
  - Offline smoke (`build/neo-eval-seed-smoke`, removed after check): `prepare` (uv, bobp 0.7.1) created `docs/SDLC.md`, `agents/PROJECT.md`, and framed `eval_logs/prompt.txt` (1515 bytes); `run --harness claude --dry-run` exited 0 without creating `run_prompt.txt` or modifying `build/eval/run/`.
- Untouched: `claude`/`codex`/`gemini` argv flags & permission modes, `bobp/eval/checks.py`, `bobp/eval/report.py`, `bobp/eval/__init__.py`, `Makefile`, `bobp/templates/`, `docs/SDLC.md`, `agents/tasks/`, `task.md`, `build/eval/run/`. No commit/push.

## Next Steps
1. Ready for conductor to run the next live `make eval` check (watching for any `permission_denials` under `acceptEdits`).
2. Follow-up review/QA if requested.

## Previous Task: skills fix 0.8.1 (from origin/main)
- Status: stopped and packed. Skills fix shipped in 0.8.1: committed (16c7ce6, 3526ac0), pushed, tagged, GitHub release created; PyPI publish awaits the user's environment approval (as reported by the conductor).
- Neo's last full run (before the conductor's .gitignore change): 760 passed, 37 skipped, 467 subtests (Linux).
- NOT done (user narrowed scope): repair of links checked out as plain files; post-update check that warns when a shipped skill is not loadable from .claude/skills (skipped entries can still be followed by "No changes"); end-to-end test across upgrade layouts.
- Other gaps: `bobp pull` and the persona-eval baseline ignore copy-fallback entries; Windows and live Claude Code discovery unverified.

### Next Steps (then)
1. Read agents/CHAT.md tail. Await a new assignment; do not resume the unfinished items unless the user asks.
2. If asked: add a test in tests/test_claude_skills.py, change bobp, targeted run, `uv run bobp update .`, full suite. Never hand-edit installed files.
3. No commit, release or version bump without the user's direction.
