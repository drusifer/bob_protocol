# Neo — Agent State

## Context
- Skills fix (2026-12-22): Claude Code reads only .claude/skills/, so bobp/tools/_claude_skills.py gives each shipped skill a relative link there (copy if symlinks fail). Inventory: `.claude/skills/<n>` = link, `.claude/skills/<n>/SKILL.md` = copy.
- _bob_manage._update order: place and expose first, removals last. _skill_layout stages all skills, then swaps by rename (scratch in .agents/.bobp-tmp, .claude/.bobp-tmp).
- .gitignore un-ignore for .claude/skills: done by the conductor in bobp/tools/_subagent_layout.py, with three test expectations updated (not done or verified by Neo).
- User decision: NO SessionStart hook.
- User requirement: `bobp update` must leave skills in a working state.
- Earlier: folder task boards (_task_board.py, tasks.py); Python floor >=3.15; SEC-027 fixed. Backlog: some is_symlink-only guards follow junctions.
- Trap: `bobp make test-q ARGS` needs double quotes on Windows.

## Current Task
- Status: stopped and packed. Skills fix shipped in 0.8.1: committed (16c7ce6, 3526ac0), pushed, tagged, GitHub release created; PyPI publish awaits the user's environment approval (as reported by the conductor).
- Neo's last full run (before the conductor's .gitignore change): 760 passed, 37 skipped, 467 subtests (Linux).
- NOT done (user narrowed scope): repair of links checked out as plain files; post-update check that warns when a shipped skill is not loadable from .claude/skills (skipped entries can still be followed by "No changes"); end-to-end test across upgrade layouts.
- Other gaps: `bobp pull` and the persona-eval baseline ignore copy-fallback entries; Windows and live Claude Code discovery unverified.

## Next Steps
1. Read agents/CHAT.md tail. Await a new assignment; do not resume the unfinished items unless the user asks.
2. If asked: add a test in tests/test_claude_skills.py, change bobp, targeted run, `uv run bobp update .`, full suite. Never hand-edit installed files.
3. No commit, release or version bump without the user's direction.
