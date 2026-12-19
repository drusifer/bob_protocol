# EVAL-A1R — bounded executor review

Morpheus, 2026-12-19. **APPROVE within EVAL-A1F scope.** No blocking code findings. The reviewed executor is stable for Smith's affected EVAL-13 disposition and Tank's subsequent NEW guarded EVAL-11 source snapshot, through the conductor. This is not full conformance or sprint acceptance.

## Review basis

Consumed the complete generated EVAL-A1R worker handoff and current board constraints. Reviewed the correction against the retained pre-correction executor in `build/eval-conformance/source`, traced shared executor dispatch and report consumers, and inspected immutable source/checker inventory implementations and regression assertions. Preconditions are satisfied by Trin's scoped PASS (`agents/trin/EVAL-A1Q-review.md`) and Switch's scoped No blocking findings (`agents/switch/reviews/2026-12-19-eval-a1-executor.md`). Neo's implementation record is `agents/neo/eval-a1f-result.md`.

Reviewed executor SHA-256: `c78de7fd9f6c49de5a7c4ed11a30ac5cdab2ac50aeb568fed1e18e79cd567066`. Independently compared all 12 source/asset hashes in the final actual experiment against current files: 12 matches, zero mismatches. No tests, scans, Make calls or runtime probes were repeated.

## Architectural and maintainability disposition

- Mutable monitor (`persona_eval_execution.py:174`): only FileNotFoundError is tolerated for enumerated entries and nested directory traversal, including deferred iterator failure. Root disappearance raises. Entry accounting precedes inspection, so vanished entries still consume the 4,096-entry budget; traversal stops at the first excess entry without eagerly materializing the iterator. Aggregate regular-file byte accounting remains. Queued directories are revalidated, observed links/reparse points and nonregular entries reject, and permission/I/O/not-directory failures propagate. This remains a sampled monitor, not an atomic filesystem snapshot or OS quota.
- Immutable inventory boundary: disappearance tolerance is local to this mutable monitor. `safe_read`, `directory_snapshot`, and correctness `_mounted_identity` remain strict; mounted traversal retains its raising `onerror`. Their disappearance regressions and existing SEC-025 checks are included in retained focused evidence. No integrity fallback, unavailable-runtime waiver or broader exception suppression was introduced.
- Diagnostics (`persona_eval_execution.py:205`): the small shared helper serializes fixed categories, parent-owned stage labels, exact allowlisted built-in exception classes (otherwise OtherError), and bounded exact integer OS codes. Call sites supply fixed stages. It excludes raw messages, custom class names, command/environment details and child streams. The trusted producer boundary makes this suitably narrow without a new abstraction or dependency.
- Lifecycle/status (`persona_eval_execution.py:222`): `execute` centralizes exception annotation while `_execute` retains the lifecycle. Initial child status is null; cleanup records only observed process returncode. Containment setup is covered by cleanup. Timeout/output rejection and exception/cleanup paths stay failed; completed assertion failures can correctly have child status 100. Existing integer executor return behavior and legacy shared-executor branch are preserved. A fresh outcome dictionary is created for each attempt; dispatch fallback covers exceptions before the inner executor can annotate them.
- Integration (`persona_eval_execution.py:454`): additive dispatch fields preserve the existing exit_code consumer contract, while separating executor failure from actual child termination. Exclusive writes preserve prior evidence. Tests cover outer fallback, launch, containment, monitor/final-monitor, cleanup, limits and completed status, with secret sentinels and custom-class rejection. Strengthened actual integration assertions now require provider evidence, assertion, report and completed child status; the historical missing-report symptom cannot satisfy them.

No new build mechanism, dependency, pipeline, or architecture variance. Existing cleanup review approval remains in force. Inherited filesystem concurrency and OS cleanup failure limits are not expanded into stronger assurance claims.

## Retained evidence verified

| Evidence | Observed result |
|---|---|
| `build/eval-briefs/EVAL-A1F-focused-bounded-pass.out` | 35 passed, 668 deselected |
| `build/eval-briefs/EVAL-A1F-full-pass.out` | 652 passed, 51 skipped, 464 subtests passed |
| `build/eval-briefs/EVAL-A1F-final-actual-missing-scan-pass.out` | 1 passed, 702 deselected; actual pinned Promptfoo |
| `build/eval-briefs/EVAL-A1F-build-pass.out` / `EVAL-A1F-package-pass.out` | Wheel/sdist built; package inspection 1 passed, 702 deselected |
| Final actual experiment source/asset fingerprints | 12 current files match |
| `build/smith-eval13/replay-hashes-after.json` | Independently rehashed 134 files, zero missing/changed |

Actual experiment: `build/eval-briefs/EVAL-A1F-final-actual-missing-scan/test_benchmark_actual_promptfo0/build/persona-eval/benchmark-workspace/iteration-1`, attempt `runs/run-0001/iteration-1`. Inspected 15 retained provider call files, false/0 assertion, valid 9,856-byte Promptfoo JSON, and completed dispatch with child_returncode=exit_code=100 and no failure/reason. Promptfoo reports zero successes, one assertion failure, zero errors. Trin independently verifies null quality, synthetic exclusion and unsupported correctness. These results establish integration and truthful status, not candidate correctness.

The original deterministic red and historical Smith failure remain preserved. Historical A1 exception cause is **UNKNOWN**. The reproduced race and new successful integration do not prove the old interleaving; historical fallback exit_code 1 is not a verified child exit.

rubric LOOP_IMPL: TFIRST=A VERIF=A MODUL=A REGRESS=A BUDGET=A — bounded correction only. Independent red preceded the fix; final targeted/full/integration/package evidence and matching source support this disposition. Skipped Linux cases and overall conformance are not graded as passed.

## Handoff and limits

Conductor routes Smith EVAL-13 affected-probe/disposition, then Tank fresh EVAL-11 with coordinated exclusive Make ownership. Use a NEW guarded source copy and external cleanup interpreter; preserve root evidence/environment and the failed conformance copy. Reconcile board status through Mouse; this review does not edit task.md.

Genuine Linux correctness/containment remains blocked by retained EPERM. Full clean-copy conformance remains pending. Switch's repository SAST and uncommitted-secret scan gaps remain explicit; prior scans were reused, not rerun or broadened. No full sprint close, release, paid call, Windows candidate execution, global change, root clean, commit or push.

Owned changes: this report, Morpheus state, CHAT/diagram only. Root Make slot was not acquired; no review runtime processes remain.
