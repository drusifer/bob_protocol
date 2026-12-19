# EVAL-7 SEC-025 correction — 2026-12-19

Implementation ready for independent Trin and Switch review, not gate acceptance.

The frozen runtime now includes correctness.runtime_identity(): candidate Python
and bubblewrap resolved paths, bounded digests and versions, adapter version,
actual sandbox arguments and mounted-tree content inventories. Unsupported
platforms retain explicit unsupported/null identities. The existing runtime
dispatch comparison and matrix cohort digest include this nested record.
Provider entry, each provider request and candidate checks compare it; checks.json
contains the identity used. Replay rejects executed checks with absent or
mismatched identities. Prepare/report still do not probe an installed runtime.

Mount inventories hash regular-file contents, modes and link targets, without
following directory symlinks; each tree has 100k-entry/8GiB-total/256MiB-file limits.
Limit/read/probe failures mean unavailable execution. Content hashing on large
Linux library trees may be expensive and is part of elapsed workflow time.
This is ordinary change detection, not authentication or protection against
concurrent privileged replacement. Genuine Linux performance and containment
remain for Tank EVAL-L; no such execution occurred on Windows.

Changed: persona_eval_correctness.py, persona_eval_execution.py,
persona_eval_workflow.py, docs/BENCHMARK.md; new test_benchmark_runtime_identity.py.
Existing integration and Trin UAT fixture setup gained the required runtime.json
record; their assertions were not weakened. No Tank/Make/SDLC/task-board edits.

Evidence under build/eval-briefs:

- EVAL-7-sec025-red.out: initial ten old fixture failures (missing runtime.json).
- EVAL-7-sec025-test-fixture-red.out: 94 passed,25 skipped; new tampering test
  incorrectly used exclusive-write helper to replace existing evidence.
- EVAL-7-sec025-missing-identity-pass.out: corrected tampering fixture,1 passed.
- EVAL-7-sec025-full-pass.out:590 passed,51 skipped,464 subtests,86.47 seconds.
- EVAL-7-sec025-promptfoo-pass.out: actual pinned offline Promptfoo,1 passed.
- EVAL-7-sec025-promptfoo-attempt/: retained actual smoke workspace.
- EVAL-7-sec025-identity-pass.out:8 focused tests passed on final source,
  including mount mode inventory refinement made during the broader run.

git diff --check passed. No paid calls, Windows candidate execution, global edits,
commits, pushes or releases. Root Make slot is now free for Tank. First-run freeze
variance remains subject to Morpheus approval. Conductor should dispatch Trin
EVAL-8, then Switch EVAL-9, incorporating Tank's genuine Linux evidence or blocker.
