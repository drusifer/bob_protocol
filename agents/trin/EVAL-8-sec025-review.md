# EVAL-8 SEC-025 independent recheck — round 2 PASS

## Round 2 verdict — 2026-12-19

**PASS for the two correction findings below.** This supersedes their prior
FAIL; it does not clear EVAL-8's separately **BLOCKED** Linux execution acceptance
or Switch's security gate. No additional defect found in this bounded review.

Independently inspected current implementation, the unchanged three Trin
regressions, thirteen Neo boundary cases, preserved logs and actual offline
Promptfoo artifacts. No make/test invocation was performed: Tank owns the slot,
and unchanged meaningful tests already ran on this correction.

- Finding 1 resolved: `persona_eval_correctness.py:85-108` requires available
  status, current adapter, both executable paths/digests/versions, nonempty mount
  records with valid digests/resolved paths/counts, and configuration. It then
  requires equality to freshly measured identity and successful preflight.
  This guard runs at run setup (`persona_eval_execution.py:372`), actual executor
  dispatch (`:205`), provider entry (`:271`), direct collector entry
  (`persona_eval_workflow.py:137`) and every transport call (`:184`). The request
  cannot proceed when a later identity or namespace check fails; the failed
  invocation is retained. Candidate execution independently checks fresh identity,
  availability, namespace preflight and equality before each case.
- Finding 2 resolved: `_mounted_identity` supplies a raising `os.walk` error
  handler (`persona_eval_correctness.py:34-36`). All executable and mounted-tree
  values are evaluated before `result.update` (`:71-73`), so a late traversal
  exception leaves status unsupported and every execution identity field null.
  The new partial-inventory test exercises a successful first mount followed by
  denied traversal; the independent denied-scandir regression remains intact.
- Offline preservation confirmed: provider and workflow retain identity equality
  without the live availability requirement. Actual runtime.json and checks.json
  record unsupported/null checker identity on Windows, and assertion.json records
  `pass:false`, `score:0`, `reason:correctness unsupported`. No executed correctness
  or eligible live result is inferred from the integration smoke.

Reused evidence, independently read under `build/eval-briefs/`:

| Log | Observed result |
| --- | --- |
| EVAL-7-sec025-round2-focused-pass.out | 16 passed, 641 deselected, 1.14s; includes all three prior independent red cases |
| EVAL-7-sec025-round2-benchmark-pass.out | 111 passed, 25 skipped, 521 deselected, 21.80s |
| EVAL-7-sec025-round2-full-pass.out | 606 passed, 51 skipped, 464 subtests, 95.53s |
| EVAL-7-sec025-round2-promptfoo-pass.out | 1 passed, 656 deselected, 15.29s; actual pinned offline Promptfoo |

The preserved `EVAL-7-sec025-round2-promptfoo-attempt/experiment.json` fingerprints
match current correctness, execution and workflow source bytes, independently
checked with Get-FileHash. Runtime identifies Promptfoo 0.126.0, Node v25.0.0 and
collector Python 3.15.3. The real-binary test asserts fifteen invocations, 285
synthetic tokens and empty live rankings. No new execution or combined run total
is claimed. The original three-failure log remains preserved.

Read the retained Linux probe log: namespace creation still failed with EPERM;
no candidate ran. Known-good/bad/crash/timeout, containment and genuine Linux
checker identity remain unexecuted. Identity is ordinary drift detection, not
authentication against privileged replacement. Linux hashing/preflight cost is
not measured. First-run freeze variance remains with Morpheus.

Handoff: conductor routes EVAL-9 to Switch for independent SEC-025 disposition;
retain the Linux blocker and no full sprint acceptance. No third correction is
requested. This review changed only this report, Trin state and CHAT/diagram;
existing shared source, tests, board and evidence were preserved. No tests,
paid calls, candidate execution, global changes, commits, pushes or releases.

## Historical round 1 — FAIL

2026-12-19, Trin. Correction is not accepted: two fail-closed defects remain.
Actual Linux execution is separately **BLOCKED**, not failed application testing.

## Findings

1. **Medium: unavailable identity does not prevent paid dispatch/collection.**
   `bobp/tools/persona_eval_execution.py:364-377` freezes a runtime whose nested
   correctness status can be unsupported, provided namespace preflight succeeds.
   `provider_call` at lines 262-270 checks equality and namespace capability but
   never requires an available checker identity. A stable fingerprinting failure
   (mount inventory byte limit, unreadable file, executable version probe error)
   can therefore pass both gates. `workflow.invoke` also only compares equality
   before calling transport. Namespace availability does not establish successful
   provenance capture. Require complete available checker identity before live
   dispatch and collection; preserve explicit unsupported offline operation.
   Independent tests reached both the dispatcher and collector sentinels with
   unsupported/null identity and successful namespace preflight. No real request
   was made: each sentinel fails before external execution/transport.

2. **Medium: mounted inventory silently suppresses traversal failures.**
   `bobp/tools/persona_eval_correctness.py:31` calls `os.walk` without `onerror`.
   A denied `scandir` yields an empty/partial inventory rather than rejecting
   unavailable provenance. `runtime_identity` can mark that digest available.
   This contradicts the correction's stated fail-closed read-failure behavior.
   The independent test injects PermissionError into real os.walk traversal and
   observes no exception from `_mounted_identity`. Propagate traversal errors
   and reject an incomplete inventory; do not retain a partial success digest.

## New verification

Added `tests/test_benchmark_sec025_review.py`, three isolated tests. After Tank
released the root Make slot and the conductor assigned it to Trin:

`uv run bobp make test-q ARGS="-k sec025_review"`

**3 failed, 641 deselected, 0.90s**. Failures match the findings above, with no
fixture/setup failure. Preserved complete log:
`build/eval-briefs/EVAL-8-sec025-independent-red.out`.
No retry, full-suite repeat, paid call, candidate execution or implementation edit.

## Verified correction and reused evidence

Source inspection confirms checker Python/bwrap resolved executable identities,
versions/digests, config and mounted-tree records enter `runtime.json` via
`execution.runtime`; dispatch compares the nested record; provider entry and
each workflow request compare it; candidate checks compare it again and retain
it in checks.json. Replay rejects missing/mismatched executed identities;
workspace cohort hashing includes the outer runtime. Windows records explicit
unsupported/null checker fields; prepare/report do not probe installed tools.
These improvements do not close the two failure paths above.

Independently inspected Neo's preserved logs:

- `EVAL-7-sec025-full-pass.out`: 590 passed / 51 skipped / 464 subtests, 86.47s.
- `EVAL-7-sec025-identity-pass.out`: 8 passed / 633 deselected, 1.09s.
- `EVAL-7-sec025-promptfoo-pass.out`: 1 passed / 640 deselected, 13.44s.

All reside under build/eval-briefs. The final identity selection follows the
mount-mode refinement; do not represent the earlier full suite as a fresh run
after every last edit. Preserved actual Promptfoo attempt runtime identifies
0.126.0, Node v25.0.0, collector Python 3.15.3 and unsupported/null checker fields.
Its actual assertion is pass:false, score:0, reason:correctness unsupported.
This proves offline integration with honest ineligibility, not Linux correctness.

## Linux blocker and handoff

Inspected `agents/tank/eval-linux-probe.md`: the corrected Docker launch reached
the existing unprivileged container, where user namespace creation failed with
`unshare(0x10000000): Operation not permitted`. Evidence is preserved at
`build/eval-linux/preflight-namespace-denied.out`. No candidate or real checker
ran; good/bad/crash/timeout and host/network/descendant containment remain
unexecuted. This is a blocker for that route, not proof all Linux hosts fail.

Conductor should route the two findings and new regressions to Neo, then request
Trin recheck and Switch SEC-025 disposition. Switch must retain the Linux gap.
First-run freeze architecture variance remains for Morpheus; no architecture,
security or full-story pass is implied. Prior EVAL-8 report remains historical
offline acceptance evidence, superseded by this correction-specific FAIL.
Root Make slot released. Only this report, the new test file, Trin state and
CHAT/diagram changed in this review; prior shared EVAL work is preserved.
