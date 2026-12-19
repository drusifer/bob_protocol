# EVAL-4 core QA: FAIL

## SEC-024 correction QA — 2026-12-19: PASS within agreed scope

Independently reviewed current task-board correction contract, driver, parent parser and tests/test_benchmark_completion.py. Each case obtains a fresh parent-generated token; the input envelope is consumed before candidate import, the token removed from the descriptor and retained only in the driver's local completion variable. It is absent from argv/environment/candidate function inputs. Final serialization uses the captured writer/encoder. Parent requires matching token, exactly the five defined fields, strict flag/error types and one JSON document; duplicate fields and additional stdout documents reject. The prior fixed-task/version/Cartesian inventory and typed-observation fixes remain present.

Recorded evidence inspected: EVAL-3-sec024-focused-pass.out **39 passed, 8 skipped, 521 deselected**, 4.72s; EVAL-3-sec024-full-pass.out **534 passed, 34 skipped, 464 subtests**, 73.37s. Parent parser tests cover missing/wrong token, duplicate key, extra document and valid record. Linux-only regressions cover plausible stdout plus exit 0 and extra stdout preceding driver completion. Those regressions are skipped on this Windows host, alongside the previous Linux cases. No candidate executed here; no unchanged suite repeated.

This closes the requested QA correction contract, not the independent SEC-024 security disposition. Switch EVAL-5 must re-review. Arbitrary hostile reflection remains outside the explicitly agreed conventional-observation assurance. Actual Linux execution remains unverified; phase/core PASS does not imply end-to-end sandbox acceptance or completed EVAL-8.

## Correction recheck 1 — 2026-12-19: core QA PASS with Linux coverage gap

Both preceding findings are addressed for the agreed conventional functional-test boundary. `verify_experiment` now validates strict schema version, fixed task text, runtime asset flag, recomputed Cartesian inventory and exact snapshot inventory/content identities. The three independently authored regression cases remain unchanged and are included in the recorded passing benchmark selection.

The driver captures primitive functions and types before importing candidate code, serializes with a captured encoder rather than candidate-replaceable json.dumps/print, uses typed recursive observations rather than repr equality, and rejects changes to watched builtins/json entries. Exact int output and exception-type collection use captured type references. These changes address the reported straightforward repr/type/JSON spoofing and bool/float equality pitfalls. This is conventional tester hardening, explicitly not a comprehensive hostile Python reflection boundary; bubblewrap remains the host isolation boundary.

Evidence independently inspected: build/eval-briefs/EVAL-3-fix1-focused-pass.out **34 passed, 6 skipped, 521 deselected**, 4.88s; EVAL-3-fix1-full-pass.out **529 passed, 32 skipped, 464 subtests**, 74.88s. Trusted helper tests exercise captured observation without loading candidate source on Windows. Two real Linux spoof regressions accompany known-good/bad/crash/timeout cases, but all six Linux cases are skipped here. No unchanged tests repeated and no Windows candidate execution performed.

UAT-1 semantic negatives now PASS by unchanged regression evidence; UAT-3 conventional observation correction PASS by source inspection/helper evidence. UAT-2 actual Linux execution remains BLOCKED; no claim of locally executed correctness or proved sandbox enforcement. Integrated provider/report UAT remains EVAL-8 scope. Next: Switch EVAL-5, then Morpheus EVAL-6; preserve this execution gap in downstream verdicts.

Historical first-round findings follow unchanged.

2026-12-18, Trin. Scope: EVAL-3 core only. Provider/report execution remains EVAL-7/8.

## Blocking findings

1. **Correctness evidence is candidate-influenceable.** `bobp/tools/persona_eval_assets/benchmark_driver.py` executes the candidate module in the same interpreter that then calls `repr`, `type`, `all`, and `json.dumps` to produce trusted `unchanged`, `valid_type`, and exception metadata. Candidate code can replace `builtins.repr` with a constant function, mutate its input and return otherwise correct output; the driver then reports unchanged. Candidate can also alter `json.dumps`. `persona_eval_correctness.py` accepts those booleans as proof. Expected output secrecy does not independently establish the nonmutation requirement. Fix the trust boundary or provide a demonstrably tamper-resistant observation mechanism. Regression must include candidate tampering under real Linux isolation; Windows must not execute that candidate on host. Static finding; no exploit executed here.

2. **Experiment verification accepts inconsistent fixed metadata.** `verify_experiment` checks digest files and manifest but does not validate outer schema version, require the full expected Cartesian runs, or bind `task_brief` to TASK_BRIEF. Independently authored `tests/test_benchmark_record_validation.py` changes each of these fields and recomputes the record's ordinary content hash. All three are accepted. A self-consistent imported hash is not validation; recompute expected run inventory/task values and validate outer version plus snapshot inventory/structure before downstream use.

## Evidence and limits

- New targeted negative tests: `uv run bobp make test-q ARGS="-k benchmark_rejects_inconsistent_experiment"`: **3 failed, 550 deselected**, all DID NOT RAISE ValueError, 1.91s. Output in build/build.out. This failure is expected reproduction of finding 2, not a repeat of unchanged tests.
- Existing implementation evidence reused: Neo reports focused 25 passed/4 Linux skips; full 520 passed/30 skipped/464 subtests. No full rerun.
- Inspected protected cases and descriptor driver: Python tuple/generator invalid types preserved; no expectations mounted; large integers and strict output types represented. Cases are not sufficient to protect observation from monkeypatching.
- Windows path returns unsupported before runtime/candidate invocation. Genuine Linux candidate execution and namespace/resource enforcement remain unverified here; no local execution pass claimed.
- Scanner is actual AST parsing with versioned rules and unavailable/error handling. Its documented lack of general alias/dataflow coverage is retained.
- Snapshot loader reads allowlisted Git blobs without checkout. Fixed source assets and limits are fingerprinted. Provider/runtime asset enforcement remains downstream scope.

## UAT status and handoff

UAT-1 negative record validation FAIL; UAT-3 nonmutation evidence FAIL by static review. UAT-2 Linux execution BLOCKED by environment. Remaining integrated scenarios await EVAL-7/8. Return to Neo for first correction via conductor, then EVAL-4 re-review. Do not advance EVAL-5 as a passing QA gate.
