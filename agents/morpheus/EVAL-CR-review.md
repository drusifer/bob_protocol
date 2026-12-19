# EVAL-CR mechanism review

2026-12-19 — Morpheus, independent reviewer. **APPROVE scoped combined EVAL-C/EVAL-W and final helper correction. No blocking findings.**

Tank may proceed with EVAL-11 in a NEW guarded disposable copy after Smith releases the exclusive Make slot and the conductor assigns it. This approves proceeding, not the outcome of full conformance. Preserve the failed `build/eval-conformance/source`, its evidence, root environment and all earlier failure records unchanged.

## Review

- Windows RM_RF groups each complete conditional and propagates native failure; the absence check detects false-success deletion with locked residue. Fail-fast retains later targets. Cleanup targets and the POSIX rm command are unchanged. Fixed trusted fixture names are the boundary; this is not arbitrary-filename sanitization.
- Wrapper capture uses one shared stream/verbosity/tail/status path with an optional file sink. Exact clean/distclean arguments select memory-only capture, avoiding a Windows open-handle conflict and avoiding recreation of build after deletion. Normal requests retain full logging. Conservative option-operand matches and unsupported custom alias/dependency inference are documented, intentional limits. No unintended legacy behavior found in this scope.
- Helper checks resolved containment and rejects links/reparse points before execution, uses independent fixture project roots, and stores verbose stdout/stderr in sibling evidence. Final expectations require all cleanup targets absent; external-lock failures remain failures with residue and later sentinels. No manual cleanup or exclusion manufactures success. Preflight is not atomic protection against a concurrent hostile filesystem writer.
- No new dependency or runtime required. Tank owns the documented regression target and SDLC. Python nullcontext is compatible with the package's supported minimum; native Windows evidence and POSIX command-shape evidence must remain distinct.

## Evidence and limits

Read generated handoff, current board constraints, source diff, complete wrapper/helper/regressions, Trin EVAL-CQ PASS and Switch EVAL-CS No blocking findings. Independently checked current wrapper/test/helper SHA256 values against CQ/CS: all three match. Current Makefile equals retained Makefile.input after newline normalization. Read final results.json and retained pass logs: 623 passed / 51 skipped / 464 subtests, then final helper 9 checks (seven successful invocations and two expected exit-2 lock failures). The full suite predates the helper-only expectation update; the dedicated final helper run covers that update.

Reuse Trin's independent 2,304-file rehash: zero missing/changed protected files. No redundant rehash or new tests claimed. This review ran no Make, cleanup, tests, scans or runtime probes and changed no implementation or task board.

Existing limits remain: Linux correctness/identity/containment EPERM block; Python/Make/CMD/sh repository SAST gap and incomplete uncommitted-secret coverage; line-count-bounded tail rather than byte-bounded queue/lines; existing normal-log write-error suppression; helper timeout may prevent complete diagnostic capture. None is waived or newly represented as passing. Full fresh conformance, remaining acceptance and sprint closure are outstanding.

rubric LOOP_IMPL (bounded correction): TFIRST=A VERIF=A MODUL=A REGRESS=A BUDGET=A. Regression evidence addresses the observed failures; full-phase VERIF is not cleared.

## Handoff

Conductor routes EVAL-11 to Tank after slot release. Validate the new copy and cleanup paths, reject links/junctions, use an interpreter outside that copy's .venv for clean, capture evidence outside cleanup targets, then run install/test/applicable gates sequentially. Preserve failed-copy/root evidence and record actual outcomes without widening Linux claims. Re-review if the reviewed mechanism changes. No full sprint close, global changes, paid execution, commit, push or release authorized.
