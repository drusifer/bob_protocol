# EVAL-7 implementation evidence

The benchmark extends the existing `persona-eval` CLI, `_execute_promptfoo`
dispatcher and workspace writer. Legacy suite generation/execution remains
unchanged. The Phase 1 benchmark/core, correctness adapter, protected cases and
scanner are preserved.

`persona_eval_workflow.py` owns the fixed fifteen-stage, ten-persona workflow,
stdlib Anthropic Messages transport and identical offline mock transport. It
records each request before transport, closes successful/error invocations,
retains known usage on malformed/truncated replies, and permits at most two
repairs with the full affected gate sequence. Errors retain generic diagnostics;
HTTP bodies and exception messages are not persisted. The validator checks
stage/persona/order/parent/source continuity, repair causality, closed events,
clock domains and unique authoritative usage. Unknown axes remain null.

`persona_eval_execution.py` binds trusted assignment, output digest, candidate,
call sidecars, frozen model/settings, independent checks and current scan. It
uses the shared dispatcher with no shell, a minimal environment, local runtime
storage, disabled telemetry/cache/retries, deadline and total output bounds.
POSIX process groups and a Windows kill-on-close job contain trusted runtime
workers. Windows never executes candidate code. Failed dispatches keep their
attempt and a redacted failure record.

Source/evaluator identities freeze at preparation. Installed Node, Python,
Promptfoo CLI, bundled JavaScript/Python bridges and lock identities freeze at
the first run and are rechecked immediately before dispatch. Preparation and
report replay require no runtime execution. This first-run runtime freeze is
explicit in docs/BENCHMARK.md and flagged for Morpheus's architecture review.

Reports preserve every attempt, separate workflow status from evaluated status,
bind their source records and render nullable axes, per-axis sample counts and
min/median/max. Synthetic rows never enter live rankings; model configurations
and runtime/fixed fingerprints define comparable cohorts. Replaying identical
evidence reuses a content-addressed summary and rejects a modified existing
summary. There is no combined score or native-agent superiority claim.

## Runtime correction history

The predecessor's basePath failure and absolute Windows assertion URI failure
are preserved in `build/eval-briefs/EVAL-7-runtime-bridge-*.out` and
`EVAL-7-runtime-failed-attempt`. Oracle inspected the installed parser: it splits
the first colon as an optional function separator, so a drive-qualified URI
breaks Python assertion detection. The conductor authorized a bounded correction.
The trusted config-relative URI passed the first actual correction attempt:
`EVAL-7-runtime-relative-pass.out`, 1 passed; full attempt copied beside it.
Tank's earlier generic probe was inline Python and was not claimed as evidence
for this correction.

## Verification ledger

- Initial new validation red: `EVAL-7-validation-red.out` (6 failures; a file
  selector also selected the broader suite, recorded honestly).
- Workflow hardening: `EVAL-7-workflow-hardening-pass.out`, 22 passed.
- Sidecar/path red and pass: `EVAL-7-evidence-red.out`,
  `EVAL-7-sidecars-pass.out`, 17 passed/1 runtime opt-in skip.
- Executor red and pass: `EVAL-7-executor-red.out`,
  `EVAL-7-executor-pass.out`, 19 passed/11 runtime opt-in skips.
- Actual pinned Promptfoo scenario batch: `EVAL-7-focused-runtime-pass.out`,
  91 passed/8 Linux-only skips. Preserved attempts in `EVAL-7-runtime-scenarios/`.
  Cases include baseline, wrong source, duplicate, missing usage/scan, incomplete,
  mismatched fingerprint, malformed JSON, API error, repair and exhaustion.
- Final report contracts: `EVAL-7-report-contract-{red,pass}.out`,
  82 passed/20 explicit runtime/package/Linux skips on the focused pass.
- Package build: `EVAL-7-build-pass.out`; current-version wheel/sdist copied to
  `EVAL-7-distributions/` for explicit inclusion inspection.
- Documented CLI demo preparation: `EVAL-7-demo-prepare-pass.out`.
  Actual packaged-data run: `EVAL-7-demo-windows-unsupported.out`, complete
  fifteen-call workflow, 285 synthetic tokens, actual SAST, assertion marker and
  correctness unsupported. CLI exit 1 (Make exit 2) is the expected evaluated
  ineligibility, not a bridge failure. Replay:
  `EVAL-7-demo-report-replay.out`. Original experiment is under
  `build/persona-eval/benchmark-workspace/iteration-1/`.

- Comprehensive full suite with actual runtime scenarios and distribution
  inspection: `EVAL-7-full-runtime-package-pass.out`, 589 passed/34 skipped/
  464 subtests (200.58s).
- Final portability review corrected package discovery for resolved POSIX npm
  launchers and followed the trusted virtualenv Python executable symlink for
  its fingerprint. `EVAL-7-portability-{red,pass}.out`: 2 layout tests pass;
  `EVAL-7-portability-runtime-pass.out`: actual pinned runtime 1 passed (11.18s).
  Its complete attempt is retained in `EVAL-7-portability-runtime-attempt/`.
  This is Windows execution plus portable layout tests, not actual Linux proof.
- Final rebuild: `EVAL-7-final-build-pass.out`; rebuilt wheel/sdist in
  `EVAL-7-final-distributions/`. Final full regression and rebuilt package
  inspection: `EVAL-7-final-full-package-pass.out`, 580 passed/45 skipped/
  464 subtests (79.37s). The 11 opt-in runtime cases were verified separately;
  the 8 benchmark Linux-only cases remain unexecuted. No source changed after
  this build. `git diff --check` is clean.

All log names above are under `build/eval-briefs/`. Source fingerprints intentionally
prevent replaying an older prepared experiment after evaluator code changes;
its original reports remain preserved. Prepare a new experiment with final code.

## Assurance boundaries

No paid/API calls, global changes, commits, pushes, version bumps or releases.
No Windows candidate execution. Linux correctness/containment tests are present
but unexecuted on this host; unsupported is not a pass. Candidate AST scanning
is narrow syntax analysis and does not provide repository-wide SAST or hostile
Python introspection assurance. Runtime/file fingerprints detect changes but
do not authenticate externally edited evidence. Independent QA/security/
architecture gates remain with Trin, Switch and Morpheus.
