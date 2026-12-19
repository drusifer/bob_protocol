# Security Finding: SEC-024 — Candidate controls correctness observation channel

- Date/reviewer: 2026-12-19, Switch
- Severity: High (benchmark eligibility integrity, not demonstrated host escape)
- Status: Closed within agreed conventional-observation scope, 2026-12-19 independent Switch recheck
- Weakness: CWE-345, insufficient verification of data authenticity
- Evidence: persona_eval_correctness.py:133-136 treats sandbox stdout JSON as trusted unchanged/type observations; benchmark_driver.py:86 imports candidate in that process before emitting its own record at line 101.

The candidate inherits the same output descriptor as the driver and can emit a schema-valid record and terminate the process successfully before the driver completes. Parent-side expected values do not independently validate mutation/type observations. Capturing builtins/json primitives does not protect this channel. This is ordinary process I/O, not arbitrary Python reflection. No working exploit or host candidate execution was performed.

## Next Action

| Who | Does what | Trigger |
|---|---|---|
| Morpheus | Choose an enforceable observation boundary or explicitly limit correctness to conventional cooperative functional testing and prevent hostile-input integrity claims | Before EVAL-5 clearance |
| Neo | Implement selected boundary; fail closed for unsupported verification rather than treating candidate metadata as independent evidence | After architecture decision |
| Trin | Add candidate-output/early-termination negative regression on supported Linux isolation; Windows must not execute candidate code | After fix |
| Switch | Re-review channel and gate semantics | After QA |

## Correction verification

Parent generates a fresh per-case completion token and requires it in exactly one strict JSON record. Driver consumes the envelope before candidate import, removes token from the candidate input and retains it only locally until captured final emission. Parent rejects missing/wrong token, duplicate fields, additional documents, unknown fields and wrong flag/error types. This closes ordinary stdout/early-exit substitution within the task-board contract; it does not establish hostile introspection resistance. Source inspected independently, including preserved prior typed-observation checks. Parser tests pass; actual Linux forgery regressions remain skipped on Windows.

Evidence: EVAL-3-sec024-focused-pass.out 39 passed/8 skipped; full 534 passed/34 skipped/464 subtests. Reused unchanged scan EVAL-5-security-scan.out exit 0. No candidate executed on Windows and no risk acceptance. Real Linux sandbox verification remains pending.

Severity: Info | Verdict: No blocking findings | Owner: Morpheus
