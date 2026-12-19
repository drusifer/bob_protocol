# EVAL-TR — fixture and repository-root contract review

2026-12-19 — Morpheus. **Scoped APPROVE. No blocking findings. Code stable for Tank's NEW EVAL-11 snapshot.**

## Scope and contract disposition

Reviewed the generated EVAL-TR handoff, current board constraints, EVAL-T delta against the retained failed source copy, production snapshot/caller code, Trin EVAL-TQ PASS and Switch EVAL-TS No blocking findings. This approval covers the test-only correction, not full conformance.

**Retain the repository-root API contract.** For revision snapshots, `git_snapshot(root, revision, git)` requires the intended repository root with the packaged allowlisted paths at that root. `prepare` forwards that root unchanged. The CLI's project-root discovery is marker-based; it is not a promise to normalize arbitrary nested source directories to the ancestor Git top-level. `git -C` discovering parent history does not make a no-.git source copy a supported revision-snapshot repository. No ancestor-history fallback, pathspec rebasing, automatic root normalization, or production API widening is approved. This states the existing supported precondition; it does not claim a new explicit top-level validation was implemented. Unsupported/missing blobs retain the existing ValueError path. Content-addressed directory snapshots retain their separate existing contract.

The original conformance failure was therefore a test fixture assumption: it selected its source directory and ambient HEAD as if they supplied the required Git repository. A fresh pytest-local Git repository is the correct test input. Tank must not add root history to a source copy or omit this test to pass conformance.

## Findings and evidence

- The only test-file delta against the failed copy is two imports and this fixture/assertion correction. Git remains real, resolved with `safe_which`; subprocesses have explicit fixture cwd, checked exits and bounded timeouts. Only fixture-local commits are allowed. Global/system configuration, inherited Git routing, templates, hooks and signing are excluded or disabled for fixture creation.
- Two fixture commits plus an uncommitted edit distinguish the requested first commit from both HEAD and working-tree content. Exact revision and complete blob-map assertions strengthen the original checks. Invalid revision still raises ValueError; unrelated executable-looking content is excluded; HEAD, status and edited content remain unchanged. No mock replaces object reads, no parent history supplies data, and missing Git now fails instead of skipping. Existing skips were not weakened.
- Production `git_snapshot` retains rev-parse/ls-tree/cat-file reads, regular-blob allowlisting, size/UTF-8 checks and data-only behavior. Its current SHA256 equals the failed-copy production file: `8850bfc6b23363be6b6bc8caf71303960813e8304f2b3e16f7bad9428cbe64df`. No production/dependency change or regression is identified in this correction.
- Current corrected-test SHA256 independently checked: `755bd91852dd43476e11f6f9fd0ebbb161486a6a6d8b67d52b683274b01b3bac`, matching the retained preflight and post-run evidence. Root HEAD independently checked unchanged at `ba59b6d9ab85e4efef9915a66c7c509c29bd54ef`.
- Reused command/cwd/exit records and logs under `build/eval-t-evidence/`: root focused 1 pass, NEW nested no-.git copy focused 1 pass, full root 652 passed / 51 skipped / 464 subtests, all wrapper exits zero. Full selection has no filter. Copy preflight shows copy-owned root/imports and parent Git discovery; the test creates and asserts its own repository top-level. No tests or scans repeated.
- Reused Trin's and Switch's independent preservation verification: 14,105 protected entries and 30,612 recorded files under bobp (including dependency files), zero changed/missing. These are not counts of authored production files. Retained preservation-after.json agrees. This review did not repeat their full inventories.

The prior failed full conformance result (665 passed / 1 failed / 37 skipped / 464 subtests) remains historical evidence. Different opt-in runtime selections are not combined into a conformance pass.

## Gate and handoff

rubric LOOP_IMPL: TFIRST=A VERIF=A MODUL=A REGRESS=A BUDGET=A.

Rubric applies only to EVAL-T: retained failed-copy evidence supplies the red phase; independent QA/security review and matching retained runs supply verification without redundant execution. Full-phase verification remains open.

Conductor may route EVAL-11 to Tank with the exclusive Make slot, using another NEW guarded source copy of the reviewed code, external clean interpreter, copy-owned roots/imports and evidence outside cleanup targets. Preserve every previous failed copy/log and the primary environment. Mouse reconciles the board; no task.md edit by this reviewer.

Genuine Linux correctness/containment remains blocked by the retained EPERM. Repository SAST and uncommitted-secret coverage gaps, fresh full conformance and later closeout gates remain pending. No full-close, paid execution, root commit/push or release approval.

Review changes only this report, Morpheus state and CHAT/diagram. No Make slot or child process held; state saved before handoff.
