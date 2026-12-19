# Neo — Agent State

## Context
- Folder task boards (docs/sprints/ARCH_TASK_FOLDERS.md, STORY-TASK-1). bobp/tools/_task_board.py is the shared parser/resolver (scan, task_fields, validate_task, board_index, list_board, folder_brief); bobp/tools/tasks.py is read-only `bobp tasks`; handoff.py branches on the `bobp-board` fence; template bobp/templates/handoff.md.j2. Legacy brief verified byte-identical on a fixture.
- Choices beyond the design (accepted by Morpheus 2.3): sprint-level adhoc/ ignored; invalid folder names in the active sprint fail handoff; stray files reported only by `bobp tasks`; dot entries ignored (links still fail); `bobp tasks` exits 1 on a single-file board; extra bobp-board keys tolerated.
- Fixes done: SEC-027 (linear has_placeholder/_metadata_blocks/Level pattern), D1 (UTF-8 BOM), R1 (task definitions in sprint.md/phase.md refused and reported), R2 (non-Mouse briefs say not to edit board files).
- Python floor is >=3.15 (user): is_junction is now just os.path.isjunction (satisfies SEC-026); tomllib fallback removed. Someone else edited pyproject.toml and the persona_eval.py fixture requires-python.
- Backlog, not done: is_symlink-only guards follow junctions (_skill_layout.py, _bob_manage.py, persona_eval_workspace.py).
- Traps: `bobp make test-q ARGS` needs double quotes on Windows; old build/pytest long paths break basetemp cleanup, so pass `--basetemp=build/<short-new>`.
- Prior EVAL work: acceptance HOLD (Linux namespace EPERM, security/live gaps). Records: agents/cypher/EVAL-15-disposition.md, agents/oracle/EVAL-16-checkpoint.md, agents/neo/eval-t-result.md.

## Current Task
- Status: Completed (100%) for Task 1.1 and all assigned fix/refactor rounds. No Neo process or Make slot held.
- Latest targeted run (Windows): 207 passed, 4 FIFO/POSIX skips (build/neo-py315). Neo did not run the full suite or Linux.
- Uncommitted at pack: M agents/neo/state.md, bobp/cli.py, bobp/templates/handoff.md.j2, bobp/tools/{_common,handoff,persona_eval}.py, tests/{test_hook_layout,test_subagent_layout}.py; new bobp/tools/{_task_board,tasks}.py, tests/test_task_board.py. Other personas' changes are also in the tree.

## Next Steps
1. Read agents/CHAT.md tail. The user plans to have the conductor commit and push; Neo does not commit, bump or push.
2. Only if assigned a finding: add a failing test in tests/test_task_board.py, fix, then `uv run bobp make test-q ARGS='--basetemp=build/<new> -k "task_board or handoff"'`.
3. Do not edit bobp/templates/agents or root (Bob's) or run `bobp update`.
