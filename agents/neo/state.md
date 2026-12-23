# Neo — Agent State

## Context
- Skills fix (2026-12-22): Claude Code reads only .claude/skills/, so bobp/tools/_claude_skills.py gives each shipped skill a relative link there (copy if symlinks fail). Inventory: `.claude/skills/<n>` = link, `.claude/skills/<n>/SKILL.md` = copy.
- _bob_manage._update order: place and expose first, removals last. _skill_layout stages all skills, then swaps by rename (scratch in .agents/.bobp-tmp, .claude/.bobp-tmp).
- User decision: NO SessionStart hook, now or later.
- Earlier: folder task boards (_task_board.py, tasks.py); Python floor >=3.15; SEC-027 fixed. Backlog: some is_symlink-only guards follow junctions.
- Trap: `bobp make test-q ARGS` needs double quotes on Windows.

## Current Task
- Status: skills fix complete (100%), awaiting Trin review. Full suite after `bobp update .`: 760 passed, 37 skipped, 467 subtests (Linux).
- Uncommitted. No commit, release or version bump.
- Not done: .gitignore rules that hide .claude/ are not extended to skills; `bobp pull` and the persona-eval baseline ignore copy-fallback entries (Windows only); Windows and live Claude Code discovery unverified.

## Next Steps
1. Read agents/CHAT.md tail. Only address Trin findings: add a test in tests/test_claude_skills.py, fix, targeted run.
2. Do not hand-edit installed files; change bobp and run `uv run bobp update .`.
