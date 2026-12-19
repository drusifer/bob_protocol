# EVAL-A1 — missing-scan executor anomaly triage

Date: 2026-12-19. Trin, independent QA. Assigned triage complete; supported integration acceptance remains BLOCKED pending bounded correction. Do not take the fresh final EVAL-11 snapshot yet.

## Disposition

This is a retained **executor exception**, not a demonstrated Promptfoo exit 1 and not the expected missing-SAST assertion failure. The exception's exact type/message was discarded, so the historical trigger cannot be recovered conclusively. A deterministic output-monitor filesystem race is independently reproduced below and is a plausible cause. No evidence supports a missing-scan scoring/provider defect. No unchanged Promptfoo rerun was performed.

Two bounded correction items are warranted through Mouse before Neo implements:

1. Make output-budget traversal tolerate ordinary disappearance of transient runtime entries between enumeration and inspection. Preserve byte/file limits, path/link/reparse rejection and propagation of permission or other real inspection failures; do not broadly swallow OSError or weaken immutable source/checker inventory validation. Cover disappearance of an enumerated directory as well as a file, and preserve rejection tests.
2. Retain a safe structured executor failure category/stage and exception class plus numeric errno/winerror where available. Distinguish the wrapper's failure status from a verified child return code. Do not publish raw exception strings, inherited environment or unrestricted subprocess diagnostics; the existing secret-sentinel test remains binding. An allowlisted error record is sufficient for this correction.

Then recheck the new regression and affected executor/security tests, and run one newly prepared actual missing-scan integration case against changed code. Require provider/assertion plus promptfoo.json and real recorded child status; preserve the old failed attempt. Route Smith's EVAL-13 disposition and Tank's final snapshot through the conductor after code stability. Linux EPERM remains separate and blocked.

## Retained evidence and code findings

Let A = `build/persona-eval/benchmark-workspace/iteration-2/runs/run-0001/iteration-3`.

- `A/dispatch.json` contains `exit_code:1` **and** `reason:"executor failed; retained attempt has incomplete evidence"`. In `bobp/tools/persona_eval_execution.py:396-403`, that reason is written only by the exception handler around `_execute_promptfoo`. The initialized 1 survives because assignment of the returned child status never completes. Therefore Smith's wording "Promptfoo exited 1" must be corrected; the actual child return code is unknown.
- `A/assertion.json` is the expected false/0 result: `SAST unavailable; correctness unsupported; SAST absent or differs from current source scan`. `A/evidence.json` has 15 completed fixture invocations, status complete, no workflow errors, SAST null and unsupported Windows correctness. This verifies null quality and exclusion, not successful external-runner completion.
- `A/promptfoo-home/logs/promptfoo-debug-2026-12-19_06-40-48-372Z.log` records provider return at 06:40:49.131Z and packaged assertion return at 06:40:49.683Z. Dispatch mtime is 06:40:49.8080458Z. Both corresponding error logs are empty. No promptfoo.json or executor-error.json exists. The attempted run reached both Python bridges before the wrapper exception.
- Config gives provider 330 seconds and executor 360 seconds (manifest timeout 300 plus 30/60), while this attempt terminated about 1.4 seconds after Promptfoo log initialization. A normal executor deadline/budget branch writes executor-error.json and returns 1 (`persona_eval_execution.py:218-228`), without the generic exception reason. Neither a normal timeout nor normal output-limit rejection fits the retained record. An exception during monitoring remains possible.
- Retained A contains 31 files / 553,848 bytes, far below the monitor's 4,096-entry / 67,108,864-byte limits (`persona_eval_execution.py:173-192`; MAX_JSON_BYTES is 4 MiB). This is a final snapshot, not a historical peak measurement. SQLite db/WAL/SHM remain; no retained OOM/resource error exists. Windows job configuration has kill-on-close but no memory/CPU cap (`:128-170`). There is no evidence for an OS resource failure.
- `output_within_budget` enumerates a directory then calls safe_path and lstat on each entry (`:177-180`) without handling disappearance. Runtime files change while this runs every 50 ms. A FileNotFoundError propagates out of execute, whose finally closes the Windows job and kills descendants (`:230-234`), then the generic run_experiment handler discards the exception. This can produce exactly the observed incomplete report/retained bridge evidence. It remains a plausible mechanism, **not proof of the exact historical interleaving**.
- stdout/stderr are intentionally DEVNULL (`:213-216`) for confidentiality. More importantly here, the local executor exception itself is suppressed at `:401-402`. The available logs cannot distinguish the vanished-entry case from another caught local ValueError/OSError/SubprocessError. Do not invent the missing path or blame Promptfoo based on absence of a report.

## New bounded diagnostic

Added `tests/test_benchmark_a1_review.py`, one deterministic regression. It creates a harmless regular runtime scratch file in pytest's build fixture, enumerates it, removes it before the monitor inspects the enumerated path, then requires the under-budget scan to complete. No actual runtime, candidate, network, paid call, timing race or retained-attempt edit is used.

Command: `uv run bobp make test-q ARGS="-k a1_review"`.

Result: **1 failed, 674 deselected in 2.11s**, precisely `FileNotFoundError [WinError 2]` at `persona_eval_execution.py:180`. This establishes the monitor's deterministic failure for the specified interleaving. It does not establish that this interleaving occurred in Smith's run. Log: `build/eval-briefs/EVAL-A1-budget-race-red.out`. Previous build output preserved at `build/eval-briefs/EVAL-A1-entry-build.out`. No retry or production correction made.

## Earlier missing-scan integration

`build/eval-briefs/EVAL-7-final-runtime-scenarios/test_benchmark_actual_promptfo3/build/persona-eval/benchmark-workspace/iteration-1/runs/run-0001/iteration-1/assignment.json` identifies missing-scan. Its dispatch records actual exit 100 with no generic exception reason; promptfoo.json exists (9,601 bytes); assertion.json has exactly the same false/0/reason as Smith's case. Its Node v25.0.0, Promptfoo 0.126.0, Python 3.15.3 and retained executable/bridge digests match Smith's runtime fields (older record predates separate checker identity). This disproves an inevitable missing-scan serialization/false-assertion failure in that runtime, while not substituting old source evidence for final-code acceptance.

The containing full-runtime log `build/eval-briefs/EVAL-7-full-runtime-package-pass.out` records 589 passed / 34 skipped / 464 subtests. The parameterized test at `tests/test_benchmark_integration.py:186-212` checks assertion marker/null metrics/replay but does **not** require promptfoo.json or actual dispatch status for each scenario. Earlier artifacts, rather than that test count alone, establish the successful missing-scan bridge. Recommend strengthening the existing integration scenario assertion during the scoped correction.

## Preservation and handoff

Independently checked all 134 paths/SHA-256 values in `build/smith-eval13/replay-hashes-after.json`: **zero changed/missing**. Smith's failed attempt, other attempts and reports remain intact. No report replay or original experiment modification occurred. Production executor SHA-256 at review: `5100ca09217502e808ed483b895c291db20b4592c74b6612d16a6a8eb63ac288`.

Owned changes: this report, new regression, Trin state and CHAT/diagram; ignored diagnostic log copies. Shared dirty source, board, SDLC, other persona work and cleanup approvals remain untouched. ROOT MAKE SLOT RELEASED; no running process. Conductor routes Mouse scope, then Neo; Smith retains null/exclusion PASS and integration EVID BLOCKED. Do not waive A1 as an expected retained failure or claim full EVAL close.
