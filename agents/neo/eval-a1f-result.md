# EVAL-A1F — executor monitoring and safe failure status

Neo, 2026-12-19. Implementation/self-validation report; independent EVAL-A1Q → EVAL-A1S → EVAL-A1R gates remain required, then Smith's affected probe and final EVAL-11 snapshot disposition. Linux EPERM remains a separate blocked acceptance item.

## Change and boundary

Production changes are confined to `bobp/tools/persona_eval_execution.py`:

- Mutable output monitoring tolerates `FileNotFoundError` for enumerated files and directories, including deferred iterator failure and queued directories. A missing attempt root still fails. Count every enumerated entry, including vanished entries, and stop consuming the iterator after the 4,096-entry budget. Byte accounting remains conservative and limited. Validate queued directory paths again before traversal and reject symlinks/reparse attributes at inspection. Other inspection errors still propagate. Immutable source and mounted-checker inventories are unchanged and remain fail-closed.
- The shared executor still returns its integer status. A parent-owned outcome record carries `executor_status` (`completed` or `failed`), nullable verified `child_returncode`, and optional `failure`. The existing dispatch `exit_code` remains the executor's return/failure status, not a substitute for unknown child status. A terminated child can have a verified return code while its executor status is failed. A child that completes with assertion failure (100) has executor status completed. Failures before launch retain null child status.
- Failure records use fixed category/stage labels, an exact exception-class allowlist (custom classes become `OtherError`), and bounded integer errno/winerror only. No exception message, command, environment, stdout/stderr, custom class name, or filename is copied into these diagnostics. Existing restricted child output handling remains unchanged. Lifecycle stages distinguish preflight/runtime/configuration/version probe/launch/containment/monitor/final monitor/cleanup; the outer dispatch fallback is explicitly identified.

The monitor race is deterministically reproduced by Trin's retained red test. The exact historical exception/interleaving in Smith's old missing-scan attempt remains unknown. This correction does **not** prove that race caused the historical failure, or that the old child exited 1.

## Verification

- Trin's original red remains `build/eval-briefs/EVAL-A1-budget-race-red.out` (1 failed/674 deselected). It was not rerun unchanged before implementation.
- Final focused check: **35 passed, 668 deselected**, 1.79s, `build/eval-briefs/EVAL-A1F-focused-bounded-pass.out`. Selection: `a1 or executor_failure_retained or output_budget or controlled_environment or sec025_review`. Covers file/directory/lazy disappearance, root disappearance, entry/byte limits, permission/EIO/ENOTDIR propagation, link/reparse/nonregular rejection, immutable inventory disappearance, safe error fields/sentinel/custom classes, launch/containment/monitor/final-monitor/cleanup/limit/normal status, and existing SEC-025 rejection tests.
- Final actual pinned Promptfoo check: **1 passed, 702 deselected**, 11.50s, `build/eval-briefs/EVAL-A1F-final-actual-missing-scan-pass.out`. New prepared experiment with offline missing-scan transport; no paid or Windows candidate execution. The strengthened integration test requires actual provider evidence, assertion marker, report and completed executor with verified child status, in addition to null-axis/replay assertions.
- Final actual attempt: `build/eval-briefs/EVAL-A1F-final-actual-missing-scan/test_benchmark_actual_promptfo0/build/persona-eval/benchmark-workspace/iteration-1/runs/run-0001/iteration-1/`. Contains 15 provider invocation records, `assertion.json` false/0 (SAST unavailable and Windows correctness unsupported), `promptfoo.json` 9,856 bytes, and `dispatch.json` with executor completed / exit_code 100 / child_returncode 100, without a failure/reason field. Quality stays null and synthetic data stays outside live rankings.
- Earlier successful implementation checks are retained: focused29, focused34, actual missing-scan1 (9,820-byte report), and initial full651/51skip/464sub. Final self-review removed eager directory-list materialization to retain iterator consumption bounds; this production refinement justified new focused/full/integration verification. No failed correction iteration occurred. Earlier final-looking log filenames refer to those intermediate checks, not the final source below.

## Preservation and scope

- All **134** Smith replay-manifest files match `build/smith-eval13/replay-hashes-after.json`; zero changed/missing. Old iteration-2/run-0001/iteration-3 and its logs remain untouched.
- No root clean, failed-copy cleanup, global changes, paid calls, candidate execution, commits, pushes, releases, task board or build-mechanism changes. Previously approved cleanup fixes remain untouched.
- Failed EVAL-11 snapshot inventory comparison matches 427/428 files; the sole historical mismatch is its `agents/CHAT.md`, last modified at 01:08:06 before this task, containing the retained cleanup diagnostics. This is not a newly introduced mismatch or a claim that its pre-run snapshot still matches all 428 files. The copy and failure logs were not modified.
- Prior `dist/bobp-0.7.1` wheel/sdist saved under `build/eval-briefs/EVAL-A1F-prior-dist/` before rebuilding. Older version artifacts remain in dist. Root build output was archived before each subsequent Make command. All actual-case fixtures use unique retained basetemp paths.
- Owned files: execution module, `tests/test_benchmark_a1_review.py`, `tests/test_benchmark_integration.py`, this report, Neo state, CHAT/diagram and ignored evidence/build artifacts. Existing dirty work from the broader EVAL sprint is preserved.

Final production SHA-256: `c78de7fd9f6c49de5a7c4ed11a30ac5cdab2ac50aeb568fed1e18e79cd567066`.

## Final full-suite and package evidence

- `uv run bobp make test`: **652 passed, 51 skipped, 464 subtests passed**, 92.55s. Log `build/eval-briefs/EVAL-A1F-full-pass.out`. No production or test changes after this run.
- `uv run bobp make build`: PASS, fresh 0.7.1 wheel and sdist. Log `build/eval-briefs/EVAL-A1F-build-pass.out`; selected artifacts copied into `build/eval-briefs/EVAL-A1F-dist/`.
- Package inspection with `BOBP_BENCHMARK_DISTRIBUTIONS` pointing to that selected directory: **1 passed, 702 deselected**, 0.26s. Log `build/eval-briefs/EVAL-A1F-package-pass.out`. Required executor/benchmark/provider/assertion/assets present in both archives; no node_modules leakage and no wheel tests.
- `git diff --check` PASS. Final Smith preservation recheck: 134 unchanged/0 missing. No dependency/diagram-source changes; no new dependency/security scan claimed. Security review belongs to Switch.

Implementation/self-validation complete. **ROOT MAKE SLOT RELEASED**, no running Neo command. Conductor should generate EVAL-A1Q for Trin, then EVAL-A1S for Switch and EVAL-A1R for Morpheus. Smith's affected-probe disposition and Tank's NEW final snapshot follow those gates; do not reuse the old failed conformance copy or claim Linux acceptance/full sprint closure.
