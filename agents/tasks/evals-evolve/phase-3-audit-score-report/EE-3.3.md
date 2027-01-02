- [x] **EE-3.3:** Update `bobp/eval/report.py` and `bobp/eval/__init__.py` (composition root): write `0o600` `score.json` `schema_version: 2`, split `eligibility.what` vs `eligibility.how` (`control` `N/A`, non-Claude & cut-off Bob `HOW-ineligible`), zero composite / `token × time`, cohort grouping by `(cohort_id, execution_kind, run_mode)` naming mismatched keys, repeat preservation + `min`/`median`/`max` + `n=1` warning (`G2-P3` ≤120-col table), `G2-P1` `--repeat` vs `--workspace` mutual exclusion (`exit 2`, retaining failed repeat `k` while running `k+1`, final `exit 1` if any errored), `G2-P4` `schema_version: 1` upgrade diagnostic (`exit 1`), Check #4 `printable()` on `--dry-run` argv (`__init__.py:222`) + `is_junction(direct.parent)` in `report.py`, Check #7 redaction/sanitization in tables & `--json-out`, and `allow_abbrev=False` exit codes `0`/`1`/`2`.
  (*Owner: Neo | Level: L2 | Trace: STORY-EE-5 AC 1–7; ADR-EE-6; Switch Checks #4, #7; G2-P1/G2-P3/G2-P4 | Verification: `uv run bobp make test-q ARGS="tests/test_eval_cli.py tests/test_eval_report.py"` passes offline*)

```bobp-handoff
{"version": 2, "loop": "phase-3", "kind": "impl", "step": "3 - split-eligibility report v2 & CLI wiring",
 "output": "Updated bobp/eval/report.py, __init__.py, and CLI/report offline tests",
 "next": "EE-4.1 (Trin)"}
```

## Result
PASS — Updated `bobp/eval/report.py` v2 + `bobp/eval/__init__.py` CLI wiring (incl. `Note-3`, `D3`, `act1_completed`/denials eligibility, `G2-P1`/`P3`/`P4`/`P7`); combined Phase 3 run `101 passed, 144 subtests` (`5.71s`, `build/build.out`).
