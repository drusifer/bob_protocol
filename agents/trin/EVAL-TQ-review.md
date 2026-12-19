# EVAL-TQ independent fixture review

2026-12-19 — **PASS for the EVAL-T test-only correction. No blocking findings.**

Consumed the generated Trin handoff and current board constraints. Reviewed the
correction against Tank's retained failing copy, STORY-EVAL-1 AC2/5 and existing
production `git_snapshot`. No implementation changes or test reruns were needed.

| Check | Result and evidence |
|---|---|
| Independent Git history | PASS. `tests/test_persona_eval_benchmark.py:107` creates a fresh pytest-local repository, initializes it with no template and asserts its own Git top-level. No primary history or `.git` copy supplies data. |
| Actual immutable object reads | PASS. Two fixture commits plus a later uncommitted edit distinguish the requested explicit first revision from HEAD and working-tree content. Exact revision and complete blob mapping assertions replace weaker shape/content checks. Real production Git calls remain in use. |
| Negative and data-only behavior | PASS. Invalid revision still raises ValueError; unrelated executable-looking blob is excluded. HEAD, status and edited content remain unchanged after both snapshot calls. Missing Git now fails rather than skips. No existing skip was broadened. |
| Fixture side effects | PASS by source inspection and retained execution. Git environment excludes inherited routing variables, ignores system/global config, supplies fixture-only author/committer identity, and disables templates/hooks/signing for fixture commands. All writes/commits use explicit fixture cwd. No global config write or root commit/push occurs. |
| Original failure boundary | PASS. `build/eval-t-evidence/copy-preflight.json` proves a NEW nested source copy with no local `.git`, copy-owned import/root and parent Git discovery. The corrected test independently creates its own repository there. |
| Production scope and preservation | PASS. Independently rehashed all 30,612 recorded files beneath bobp (includes dependency files): zero changes; files also present in the failed source copy match. Independently checked all 14,105 protected entries, including dangling-link targets: zero changed/missing. Root HEAD remains `ba59b6d9ab85e4efef9915a66c7c509c29bd54ef`. |

Retained logs and command/cwd/exit records inspected under
`build/eval-t-evidence/`: root-focused **1 passed / 702 deselected** (2.71s),
copy-focused **1 passed / 702 deselected** (3.23s), root-full **652 passed /
51 skipped / 464 subtests passed** (94.26s). All wrapper exits are zero. Full
selection has no test filter. Current corrected-test SHA256 matches the copy
preflight and post-run evidence:
`755bd91852dd43476e11f6f9fd0ebbb161486a6a6d8b67d52b683274b01b3bac`.
No material coverage gap warrants repeating these unchanged runs.

Compared directly with the retained failing-copy test: the only test-file delta
is imports and this fixture/assertion correction. Tank's original failure remains
preserved at `build/eval-conformance-final-20261219-0219/evidence/03-test.out`
(1 failed / 665 passed / 37 skipped / 464 subtests). Different opt-in runtime
counts are separate runs, not merged evidence or a full-conformance pass.

UAT self-check: COVER/STEPS/FAIL/DATA/EVID PASS for this bounded
fixture gate. Codex trace-annotate is unsupported; no numeric TES asserted.

Next via conductor: Switch EVAL-TS, then Morpheus EVAL-TR must explicitly dispose
the repository-root API contract. Production currently uses repository-root
allowlist paths with `git -C root`; arbitrary subdirectories are not equivalent.
This test does not widen that contract. Only after those gates may Tank perform
fresh EVAL-11 in another NEW guarded copy. Genuine Linux EPERM, repository SAST
and fresh full conformance remain pending; no full close/release approval.

State saved. **ROOT MAKE SLOT RELEASED; no review process remains.** This review
changes only this report, Trin state and CHAT/diagram; all teammate work retained.
