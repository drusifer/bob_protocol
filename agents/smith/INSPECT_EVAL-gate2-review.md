# Smith Gate 2 Review — `ARCH_INSPECT_EVAL.md`

- **Date:** 2026-12-20
- **Reviewer:** Smith (HCI Expert & UX Advocate)
- **Target:** `docs/sprints/ARCH_INSPECT_EVAL.md` (`bobp/eval/` powered by `inspect-ai`, `STORY-IEVAL-1`..`6`)
- **Rubric:** `ARCH` (`agents/templates/_template_ARCH.md`)
- **Verdict:** **APPROVE** (`*user approve`) → handoff to `@Switch *sec threat INSPECT_EVAL`

## Rubric Verdict

`rubric ARCH: BOUND=PASS FLOW=PASS FAIL=PASS USER=PASS DECS=PASS FEAS=PASS`

| Criterion | Score | Evidence |
| :--- | :--- | :--- |
| `BOUND` | PASS | Explicit context diagram and 4 trust boundaries (revision data, model provider, candidate subprocess, `inspect view` loopback). Strict-DAG `bobp/eval/` layout (5 modules + 1 task JSON, zero cycles), exact `_common.py`/`_tools.py` reuse table, and full legacy deletion/reference-cleanup list. |
| `FLOW` | PASS | Flows A (`run`/`demo`), B (`snapshot`), and C (`check_candidate`) trace step-by-step from CLI preflight to `.eval` log readback, including all 15 stages, repair loop, single-pass AST scan, and a 4-item `inspect-ai` `0.3.298+` API verification checklist for Neo. |
| `FAIL` | PASS | 9-row failure-mode matrix maps trigger, system behavior, exit code (`0`/`1`/`2`), user impact, and blast radius — covering missing `bobp[evals]`, missing `--allow-paid`, unsafe/missing snapshot paths, bad scenarios/config, API/JSON/timeout errors, candidate crash/timeout/output cap, bad AST source, and corrupt `--log-dir`. |
| `USER` | PASS | Concrete 5-verb CLI grammar (`setup`, `snapshot`, `demo`, `run`, `report`) + `--help`, `0`/`1`/`2` exit-code contract, plain-English `merge_intervals` prompt, header + per-row `SYNTHETIC` tags, `N/A`/`null` honesty, copy-pasteable `inspect view --log-dir <dir>` hint, packaged `bobp/templates/` snapshot contract, and clean `bobp persona-eval` removal. |
| `DECS` | PASS | `ADR-IEVAL-1`..`6` document decisions, drivers, and rejected alternatives; 4 trade-offs/debt items are stated explicitly (API drift, fixed 15-stage vs autonomous CLI agents, local subprocess ≠ hostile-code sandbox, no paid live run). |
| `FEAS` | PASS | Core `pyproject.toml` verified (`Jinja2>=3.1` only; `typesafe-sdk` already removed); optional `evals = ["inspect-ai"]` unpinned with binary wheels checked on Python 3.15 Linux `aarch64` + Windows `x86_64`. Build-Environment Check = **Yes** and flags Tank Phase 0 (`*devops sdlc`) before implementation with concrete `pyproject.toml`, `MANIFEST.in`, `uv.lock`, `Makefile`, `docs/SDLC.md`, `agents/PROJECT.md`, and `bobp make build` items. |

## Verification of Gate 1 UX Polish Notes (`agents/smith/INSPECT_EVAL-gate1-review.md`)

1. **`--help` & `setup` without `bobp[evals]`:** **ADDRESSED** — Both require no extra, exit `0`, never install or reach the network, and `setup` prints both `pip install 'bobp[evals]'` and `uv sync --extra evals`; `demo`/`run`/`report` exit `1` with both install commands when missing.
2. **Exact CLI grammar & exit codes:** **ADDRESSED** — Concrete verbs `setup`, `snapshot`, `demo`, `run`, `report` (+ `--help`) with `bobp`'s `0`/`1`/`2` contract matching `bobp/tools/_common.py::EXIT_CODES_EPILOG`.
3. **Plain-English `merge_intervals` prompt:** **ADDRESSED** — Full prompt text has zero "endpoints" jargon and gives concrete examples for overlap, touching, gap, empty, negative, and zero-length intervals, plus `ValueError`, generator rejection without consumption, and no-mutation rules.
4. **Summary honesty & next step:** **ADDRESSED** — `N/A` (terminal) / `null` (JSON) distinct from `0`/`100`/`PASS`; `[SYNTHETIC — ...]` header + per-row `SYNTHETIC` in `Notes` + JSON `synthetic_present`/`synthetic`; prints `Inspect transcripts: inspect view --log-dir <dir>`.
5. **Snapshot layout expectations:** **ADDRESSED** — Explicitly requires packaged `bobp/templates/` layout only (verified all 22 relative paths exist on disk today), explains why installed `.agents/`/`.claude/` layouts are rejected, and fails closed exit `2` naming exact missing relative path(s).
6. **Clean `bobp persona-eval` removal:** **ADDRESSED** — Dropped with no alias or shim; verified `bobp/cli.py` exits `1` on unknown subcommands and prints the sorted subcommand list including `eval`.

*(Gate 1 factual note #7 also reflected: `typesafe-sdk` already removed, `STORY-IEVAL-1` AC 1 kept as regression guard.)*

## Non-Blocking HCI/UX Polish Notes for Implementation (Neo / Morpheus)

1. **`--snapshot` flag meaning between `demo` and `run`:** In the grammar table, `demo` uses `--snapshot DIR` (default: repo `bobp/templates/`), while `run` uses `--snapshot FILE` (pointing to `snapshot.json` written inside `--out DIR`). Consider accepting either a `snapshot.json` file or template directory (or using distinct flag names such as `--snapshot-file` / `--dir`) so users switching from `demo` to `run` don't hit an avoidable usage error.
2. **`demo` exit `0` semantics on failure scenarios:** Exit `0` when `demo --scenario wrong` or `demo --scenario api-error` successfully completes and records `FAIL`/`ERROR` is right for a measurement tool, so add one short note in `bobp eval demo --help` / footer explaining that exit `0` means the run completed and wrote logs (check the `Correctness` column for the benchmark verdict).
3. **Failure-modes table completeness:** `missing git` is covered in the exit-code contract (exit `1`), but not listed as its own row in the Failure Modes table. Optional small doc tweak during implementation/doc update.
4. **Illustrative example row:** The example table combines `missing-usage, missing-scan` on one row for brevity; keep real `demo --scenario` outputs cleanly scoped to the selected scenario.
5. **Verify `inspect view` hint & loopback:** Confirm during implementation that `inspect view --log-dir <dir>` matches installed `inspect-ai`'s exact flag and binds loopback by default before printing it as a recommended command (also in Switch Gate 2b's scope).

*Note: Design/architecture approval only. Live E2E CLI UX approval happens at sprint close via `*user test`.*
