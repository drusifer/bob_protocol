# EVAL-7 SEC-025 correction round 2 — 2026-12-19

Implementation correction for the two findings in agents/trin/EVAL-8-sec025-review.md.
Independent gate acceptance remains with Trin and Switch. Linux acceptance remains
BLOCKED by the existing namespace EPERM; no probe repeat or candidate execution.

## Changes

- persona_eval_correctness.verify_live_runtime requires an available record with
  the current adapter, both executable paths/digests/versions, nonempty mounted
  inventory records and sandbox configuration. It then compares the freshly
  measured identity and requires successful namespace preflight. Equal missing,
  unsupported or partial records cannot authorize a live boundary.
- The shared guard runs at live run setup, the actual executor dispatch,
  provider entry, direct collector entry and before every transport request.
  Offline paths retain identity equality checks and explicit unsupported results.
  Drift or namespace loss during collection closes the failed invocation and
  retains evidence without sending the next request.
- _mounted_identity supplies a raising os.walk onerror callback. runtime_identity
  only updates its available record after every inventory succeeds, so a late
  failure leaves all execution identity fields null, not a partial digest.
- Added tests/test_benchmark_sec025_live.py (13 cases); preserved Trin's three
  independent tests unchanged. Tests use sentinels/synthetic transports, never
  actual model calls or candidates. No dependencies, templates or Make changes.

## Attempts and evidence

For live authorization, correction round 1 failed independent verification;
round 2 is the one Oracle-informed bounded retry. For swallowed traversal errors,
this is the first implementation correction of the independently discovered
defect. No failed implementation/test attempt in this round has been hidden.
If independent verification rejects the same correction again, escalate under
the anti-loop protocol; do not begin a third correction automatically.

Preserved original red: build/eval-briefs/EVAL-8-sec025-independent-red.out,
3 failed / 641 deselected (dispatch, provider collector, traversal).

- EVAL-7-sec025-round2-focused-pass.out: 16 passed / 641 deselected, 1.14s.
- EVAL-7-sec025-round2-benchmark-pass.out: 111 passed / 25 skipped /
  521 deselected, 21.80s.

- EVAL-7-sec025-round2-full-pass.out: 606 passed / 51 skipped / 464 subtests,
  95.53s, final implementation source.
- EVAL-7-sec025-round2-promptfoo-pass.out: actual pinned Promptfoo offline smoke,
  1 passed / 656 deselected, 15.29s. Explicit local BOBP_NODE and BOBP_PROMPTFOO
  settings match prior state. Fifteen stages, 285 synthetic tokens, no live
  rankings; Windows correctness remains unsupported and ineligible.
- EVAL-7-sec025-round2-promptfoo-attempt/: complete copied experiment, runtime,
  provider evidence and actual packaged assertion. Assertion pass:false,
  score:0, reason:correctness unsupported is the expected honest result.

All evidence paths above are under build/eval-briefs. git diff --check passed.
No source changes occurred during or after these validation runs. Package
mechanisms/assets are unchanged; Tank EVAL-11 will rebuild the final source.

## Handoff limits

Runtime identity is ordinary drift detection, not authentication or defense
against concurrent privileged replacement. Repeated Linux mount hashing and
namespace preflight cost remain unmeasured on this host. No paid calls, Windows
candidate execution, global changes, commits, pushes, releases or task.md edits.
First-run runtime freeze remains for Morpheus. Oracle owns public documentation;
Tank owns conformance. Root Make slot is RELEASED; no Neo processes remain.
