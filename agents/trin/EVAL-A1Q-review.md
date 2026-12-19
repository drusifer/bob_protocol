# EVAL-A1Q — executor correction QA

Trin, 2026-12-19. **Scoped PASS** for EVAL-A1F. No blocking finding in mutable output-monitor disappearance handling or structured executor diagnostics. This independent review reuses unchanged valid test runs and inspects their source and retained actual artifacts; no Make command or new test was needed. EVAL-A1S security and EVAL-A1R code stability review remain required through the conductor.

## Scope and prerequisites

Authority: current task.md EVAL-A1F/A1Q and shared constraints; original independent findings in agents/trin/EVAL-A1-review.md; Neo delivery in agents/neo/eval-a1f-result.md. Consumed the full generated build/eval-briefs/EVAL-A1Q.md worker package. The expected behavior is the bounded correction defined by A1F, not a claim of Linux correctness or full sprint acceptance.

Inspected bobp/tools/persona_eval_execution.py, shared safe-path/read and immutable inventory implementations, the unchanged shared executor entry, tests/test_benchmark_a1_review.py and affected integration/distribution tests. Source SHA-256 is c78de7fd9f6c49de5a7c4ed11a30ac5cdab2ac50aeb568fed1e18e79cd567066, matching Neo's final report and the fresh actual experiment. Independently compared all 12 source/asset fingerprints recorded by that experiment: zero mismatches. The benchmark and correctness modules also match the older Smith experiment's fingerprints, confirming that immutable inventory code was not changed by this correction.

## Cases and outcomes

Each case below uses current source review plus retained post-correction regression evidence. Reproducible focused selection: `uv run bobp make test-q ARGS="-k 'a1 or executor_failure_retained or output_budget or controlled_environment or sec025_review'"`; no repeat executed during QA.

| Case / requirement | Steps and expected observation | Actual result |
|---|---|---|
| Q1: transient file/directory disappearance | Inspect deterministic unlink-before-inspection regression, enumerated/queued directory tests and lazy iterator failure. Only transient FileNotFoundError may be tolerated. | PASS. Monitor catches that exception locally; a missing attempt root raises. Original independent red is preserved and the same regression is now green. |
| Q2: strict path and resource failures | Inspect EACCES/EIO/ENOTDIR for inspection/traversal, symlink/reparse/FIFO rejection, aggregate byte limits and vanished-entry count test. | PASS. Other errors propagate, unsafe types reject, queued paths are revalidated. Every enumerated entry counts; monitor stops consuming after entry 4,097 and retains aggregate byte checks. This bounds the monitor's iteration, not an OS-wide instantaneous snapshot guarantee. |
| Q3: immutable inventory boundaries | Compare historical/current module hashes and inspect source/checker disappearance and SEC-025 regressions. | PASS. No broad OSError suppression added to inventories; missing immutable inputs still fail and mounted traversal uses raising onerror. |
| Q4: truthful failure status | Inspect launch, containment, monitor, final-monitor, cleanup, timeout, output-limit and completed-child cases, plus outer-dispatch fallback. | PASS. Prelaunch failure has null child_returncode; terminated/completed children have observed status. Executor failure remains distinct from a completed assertion-failing child. Existing exit_code remains executor status. |
| Q5: confidential diagnostics | Inspect fixed stage/category producers, exact built-in exception-class allowlist, bounded numeric codes, custom-class and secret-sentinel checks. | PASS. No exception text, paths, command, environment or unrestricted child output copied into failure records. Unknown custom class is OtherError; noninteger codes are excluded. Actual stage values originate in the parent executor. |
| Q6: actual missing-scan integration | Inspect newly prepared offline assignment, provider evidence, packaged assertion, valid Promptfoo JSON, dispatch and matrix; compare fingerprints. | PASS. Actual pinned Promptfoo 0.126.0; 15 provider records; false/0 assertion; 9,856-byte report; executor completed, child_returncode=exit_code=100, no failure/reason. Promptfoo stats: 0 successes, 1 assertion failure, 0 errors. Matrix quality null, eligible false, synthetic true, correctness unsupported, live_rankings empty. |
| Q7: preservation and regression | Rehash Smith's replay manifest and inspect final focused/full/build/package logs. | PASS. 134 files, zero changed/missing. Final logs support the counts below. |

## Evidence

- `build/eval-briefs/EVAL-A1F-focused-bounded-pass.out`: **35 passed, 668 deselected**, 1.79s. Inspected each relevant regression; this includes the original Trin reproducer. Historical red remains `build/eval-briefs/EVAL-A1-budget-race-red.out`.
- `build/eval-briefs/EVAL-A1F-full-pass.out`: **652 passed, 51 skipped, 464 subtests passed**, 92.55s. Test file modification times precede the final full run; source fingerprints match final actual evidence. Skips are not passes.
- `build/eval-briefs/EVAL-A1F-final-actual-missing-scan-pass.out`: **1 passed, 702 deselected**, 11.50s. The strengthened scenario requires provider/assertion/report and verified completed child status, so the historical missing-report symptom no longer satisfies this integration test.
- Actual experiment: `build/eval-briefs/EVAL-A1F-final-actual-missing-scan/test_benchmark_actual_promptfo0/build/persona-eval/benchmark-workspace/iteration-1`; attempt `runs/run-0001/iteration-1`. Assignment, dispatch, evidence, assertion, Promptfoo report and saved matrix were inspected read-only, without replay or rewriting them.
- `build/eval-briefs/EVAL-A1F-build-pass.out` and `EVAL-A1F-package-pass.out`: fresh wheel/sdist built; distribution inspection **1 passed, 702 deselected**. Reviewed test checks required executor/provider/assertion/assets, no node_modules and no wheel tests. These are package checks, not fresh clean-copy conformance.
- Independently rehashed `build/smith-eval13/replay-hashes-after.json`: **134 unchanged / 0 missing**.

## Results and handoff

Seven scoped review cases PASS; zero blocking correction findings. UAT self-check: COVER/STEPS/FAIL/DATA/EVID PASS for this bounded review. Codex trace-annotate is unsupported; no numeric TES or repository SAST pass is claimed.

The historical Smith exception cause remains **UNKNOWN**. A1 established a deterministic race and this correction handles it; the new successful run does not prove that the race caused the old failure. Historical exit_code 1 was a fallback after a caught exception, not a known child exit. Preserve the old report as historical evidence and use this review for correction disposition.

Conductor next routes **Switch EVAL-A1S**, then Morpheus EVAL-A1R; Smith affected-probe disposition and Tank's NEW final EVAL-11 snapshot follow their gates. Genuine Linux EPERM/containment and full conformance remain separately pending. No paid call, Windows candidate execution, global edit, root cleanup, task.md change, commit, push or release. Owned changes: this report, Trin state, CHAT/diagram only. **ROOT MAKE SLOT RELEASED; no QA processes running.**
