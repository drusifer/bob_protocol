# EVAL-T — hermetic real-Git snapshot fixture

2026-12-19. Neo implementation evidence; independent EVAL-TQ/TS/TR gates pending.

## Correction

Only `tests/test_persona_eval_benchmark.py` changed for this implementation.
`test_benchmark_real_git_snapshot_is_data_only` now initializes an empty disposable
repository beneath pytest's unique build basetemp. It writes known UTF-8 blobs at
every allowlisted template path and commits them with fixture-only identity.
System/global Git configuration and inherited Git routing variables are excluded;
init templates, hooks and commit signing are disabled for fixture commands only.
No checkout history is copied, read as the fixture source, committed or pushed.
Missing Git fails the regression rather than skipping it.

The snapshot uses the first fixture commit's explicit object ID after a second
commit changes one template and an additional uncommitted edit changes it again.
Exact returned content and revision must match the first commit, proving actual
object reads independent of HEAD and working-tree content. An unrelated Python
blob is excluded. The nonexistent-revision rejection remains, and both calls
must leave fixture HEAD, status and uncommitted content unchanged. Production
`git_snapshot` and all other application files remain unchanged.

Tank's retained failing full suite and Git diagnostic are the red evidence:
`agents/tank/eval-conformance-final-result.md` and
`build/eval-conformance-final-20261219-0219/evidence/03-test.out`.
No rerun or modification of that failed copy occurred.

## Verification

Retained controller: `build/eval-t-control.py`. All test runs use
`python -m bobp.cli make test-q`, with full wrapper stdout/stderr, command/cwd/exit
JSON and copied Make output under `build/eval-t-evidence/`. Unique basetemps keep
prior pytest evidence intact. The full selection uses test-q without a filter
solely to supply a unique basetemp; it executes the complete tests directory.

- Root focused: **1 passed, 702 deselected**, 2.71s (`root-focused.out`).
- Nested no-.git copy focused: **1 passed, 702 deselected**, 3.23s
  (`copy-focused.out`).
- Full root regression: **652 passed, 51 skipped, 464 subtests passed**, 94.26s
  (`root-full.out`). No selection filter; live/unsupported prerequisite skips
  remain skips. `git diff --check` passed. No test edits after these runs.

Tank's existing snapshot helper produced a NEW 446-file source snapshot at
`build/eval-conformance-fixture-20261219/source`, with source manifest in its
sibling `evidence/source-sha256.json`. No clean or package build was requested.
The focused Make target's normal install prerequisite created a copy-local
locked environment. `copy-preflight.json` proves actual copy cwd, copy-owned
`find_project_root()` and bobp import, unchanged corrected-test hash, no copy
`.git`, no linked path ancestors, and Git parent discovery resolving to the
primary checkout. Thus the failing nested-source boundary was exercised without
redirecting the test to parent history. The test itself asserts its Git top-level
is the fixture root.

## Preservation and remaining gates

Preservation **PASS: 14,105 protected entries unchanged**, root HEAD unchanged,
and all 30,612 hashed files beneath `bobp/` unchanged (including local dependency
files; this count is not a count of authored source files). Evidence:
`build/eval-t-evidence/preservation-before.json` and `preservation-after.json`.
Corrected-test SHA256:
`755bd91852dd43476e11f6f9fd0ebbb161486a6a6d8b67d52b683274b01b3bac`.
Root's prior `build/build.out` is
archived at `build/eval-t-evidence/prior-build.out` before the first Make call.
The controller records original root HEAD and hashes all application files.
Prior failed copies, Smith experiments, Linux-denial records, cleanup fixtures,
briefs/evidence and root environment are in the protected baseline.

Morpheus EVAL-TR must explicitly retain or clarify the API's repository-root
contract: current `git_snapshot(root, ...)` uses repository-root allowlist paths
with Git `-C root`, so an arbitrary subdirectory is not equivalent. This test
correction does not normalize callers or widen the product contract.

Conductor routes EVAL-TQ → EVAL-TS → EVAL-TR, then Tank uses another NEW guarded
source copy for complete conformance. This focused copy is not a full-conformance
attempt or approval. No paid/live calls, Windows candidates, global changes,
root clean, Linux EPERM retry, task-board/release edits or root history mutations.
Existing Linux acceptance and repository SAST limits remain unchanged.

**ROOT MAKE SLOT RELEASED.** No Neo process remains. State saved; implementation
and self-validation complete, independent reviews pending.
