# Task Board: EVAL_CLI — KISS CLI Harness Evaluation Runner

Index only. Tasks are files under `agents/tasks/`; each task's checkbox in its own file is the only
completion status. Run `uv run bobp tasks` to print the board. Recipients read their assigned task files,
not this index or other tasks.

```bobp-board
{"version": 2, "sprint": "eval-cli"}
```

## Phases

- `phase-0-deps-arch`: Remove `inspect-ai` optional extra / update `Makefile` & `docs/SDLC.md` (`ECLI-0.1`), write `docs/sprints/ARCH_EVAL_CLI.md` & supersede `ARCH_INSPECT_EVAL.md` (`ECLI-0.2`)
- `phase-1-impl`: Replace `workflow.py`/`snapshot.py` with `workspace.py`, simplify `report.py`/`__init__.py`, reuse `checks.py`, and swap offline stub tests (`ECLI-1.1`)
- `phase-2-docs`: Update `bobp/templates/` eval docs & skills, sync mirrors (`ECLI-2.1`), and update `agents/PROJECT.md` & `docs/DECISIONS.md` (`ECLI-2.2`)
- `phase-3-verify`: Full test suite, build & offline CLI smoke (`ECLI-3.1`), security scan & `workspace.py` review (`ECLI-3.2`)
