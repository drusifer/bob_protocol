- [x] **ECLI-1.1:** Replace `bobp/eval/workflow.py` and `bobp/eval/snapshot.py` with `bobp/eval/workspace.py` (`setup`, `prepare`, `run` for `claude`/`codex`/`gemini` headless plus `--dry-run` and argv `--cmd` stub hook), simplify `bobp/eval/report.py` (`score`, `report`) and `bobp/eval/__init__.py` (`allow_abbrev=False`, clean exit codes `0`/`1`/`2`), and reuse `bobp/eval/checks.py` unchanged. Replace `tests/test_eval_workflow.py` and `tests/test_eval_snapshot.py` with offline stub tests `tests/test_eval_workspace.py` and updated `tests/test_eval_cli.py`.
  (*Owner: Neo | Level: L3 | Trace: ARCH_EVAL_CLI.md; ADR-ECLI-1..4 | Verification: `uv run bobp make test-q ARGS="tests/test_eval_checks.py tests/test_eval_workspace.py tests/test_eval_cli.py"` passes offline with zero `inspect_ai` imports*)

```bobp-handoff
{"version": 2, "loop": "phase-1", "kind": "impl", "step": "1 - implementation",
 "output": "bobp/eval/workspace.py, simplified report.py and __init__.py, deleted workflow.py and snapshot.py, unchanged checks.py, offline tests/test_eval_workspace.py and updated tests/test_eval_cli.py",
 "next": "ECLI-2.1 (Bob) and ECLI-2.2 (Oracle)"}
```

## Result
PASS — `workflow.py`/`snapshot.py` replaced by `workspace.py`, `report.py`/`__init__.py` simplified, `checks.py` helpers relocated with scoring intact. Tests: `526 passed, 12 skipped, 504 subtests` (`33.26s`, exit `0`); acyclic DAG, zero `inspect_ai`/`mockllm`/`allow_paid`/`inspect view`, offline smoke PASS.
