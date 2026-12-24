# Phase 1: `bobp/eval/` Implementation, Legacy Removal & Gates

**Goal**: Deliver the strict-DAG Python-only `bobp/eval/` package powered by `inspect-ai`, remove all legacy Promptfoo/`persona_eval*` modules, assets, and obsolete benchmark tests, and pass Trin QA UAT and Switch Gate 5a security review.

## Acceptance criteria

- `bobp/eval/` (`__init__.py`, `snapshot.py`, `workflow.py`, `checks.py`, `report.py`, `tasks/interval_merge.json`) implements `STORY-IEVAL-1`..`6` with zero circular imports, lazy `inspect_ai` imports, and helper reuse from `bobp/tools/_common.py` and `bobp/tools/_tools.py`.
- `bobp/cli.py` wires `eval` and removes `persona-eval` with no alias/shim; `bobp/tools/doctor.py` and `bobp/tools/_tools.py` drop stale `persona-eval`/`promptfoo` references (once no caller remains).
- All 7 `bobp/tools/persona_eval*.py`, entire `bobp/tools/persona_eval_assets/`, and all 9 obsolete benchmark test files (`tests/test_benchmark_*.py`, `tests/test_persona_eval_benchmark.py`) are deleted; 4 focused `tests/test_eval_{snapshot,checks,workflow,cli}.py` suites cover behavior and security regressions.
- `bobp eval` enforces exit codes `0`/`1`/`2`, works offline with `mockllm/model` across all 11 scenarios (`good`, `repair`, `wrong`, `crash`, `timeout`, `exhausted`, `bad-json`, `truncated`, `api-error`, `missing-usage`, `missing-scan`), prints `SYNTHETIC` header + per-row labels, uses `N/A`/`null` for unavailable metrics, and never auto-installs or accesses the network on `setup`/`--help`/missing-extra/`demo`.
- Switch Gate 2b hardening checks #1–#7 and Smith Gate 2 polish notes #1–#5 are satisfied (including `inspect-ai 0.3.298+` API and `inspect view` loopback checks).
- `uv run bobp make test` passes, Trin UAT passes, and Switch Gate 5a (`*sec review`) records `SAST:` + verdict with `uv run bobp make security-scan` green.

## Constraints

- Zero paid API calls; never touch `tools/mermaid_validate/`, unrelated `bobp/tools/` modules, or `bobp/__init__.py`.
- Keep all logs, snapshots, and temp candidate dirs under project-local `build/`, never `/tmp`.
- Follow `ARCH_INSPECT_EVAL.md` §4 `inspect-ai` API verification checklist before coding `workflow.py` and `report.py`.

## Dependencies

- Phase 0 (`IEVAL-0.1`) complete with `uv.lock` and `.venv` synced including `evals`.
