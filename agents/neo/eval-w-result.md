# EVAL-W — Cleanup wrapper capture lifecycle

2026-12-19, Neo. Implementation and focused/full self-validation complete. Independent combined
EVAL-CQ / EVAL-CS / EVAL-CR remain required.

## Change

`bobp/tools/make.py` no longer creates or opens `build/build.out` for requests
containing an exact `clean` or `distclean` argument. It uses the existing
10-line in-memory tail and existing stdout/stderr verbosity filtering, reports
the real Make exit status, and identifies capture as memory-only in terminal
and CHAT output. It never recreates the cleanup directory after success or
failure. Normal targets retain full file logging. Help describes the cleanup
exception.

Recognition covers additional goals, leading Make flags, and assignments before
the goal. Similar target names and assignment values do not match. Deliberately
conservative: a separate option operand literally named `clean` also selects
memory capture. This avoids a second GNU Make argument parser and is tested.
The wrapper does not infer custom aliases or Makefile dependency graphs.
The existing tail is bounded by line count, not by byte count; existing stream
queue/line-reading behavior is unchanged. Full cleanup output is available live
with `-vvv`; only the final ten lines are retained by the wrapper itself.

## Regression and preservation

New `tests/test_make_capture.py` covers memory/file capture selection, output
and error preservation, exit propagation, verbosity, bounded tail, missing Make
and launch errors, plus actual Windows clean/distclean and an externally locked
file. Real executions use the current production Makefile and CLI in unique
`build/make-capture-*/fixture` directories, with their own `agents/` and an
interpreter outside that fixture. Before each cleanup, the reused Tank guard
checks complete absolute fixture paths for containment and rejects links,
junctions and reparse points. Successful fixtures and failed residues remain;
there is no test teardown or manual removal.

Each real execution saves stdout/stderr outside the cleanup targets, plus
matching preservation manifests for the root Python executable, failed EVAL-11
copy/evidence, eval-briefs, eval-linux and eval-c-entry. Successful clean and
distclean leave all of dist/build/egg metadata/.venv absent. An external lock in
build causes exit 2, retains the locked file and later egg/.venv sentinels, and
reports FAILED in fixture CHAT. The wrapper creates no log even on this failure.

Evidence:
- `build/eval-briefs/EVAL-W-entry-build.out`: root log archived before tests.
- `EVAL-W-test-import-error.out`: initial test collection error (helper is a
  source script, not an importable installed package); corrected using explicit
  importlib source loading, without changing Tank's helper.
- `EVAL-W-red.out`: expected pre-fix failure opening build.out for clean. The
  filename selector unintentionally included the full suite because test-q
  prepends tests/: 1 expected failure, 272 passed, 30 skipped, 52 subtests.
- `EVAL-W-focused-pass.out`: `uv run bobp make test-q 'ARGS=-k make_capture'`,
  14 passed / 657 deselected, including all three real disposable executions.
- Initial real fixture roots: `build/make-capture-02b13bc0cd864f97bc9da6a7df69aae2`,
  `build/make-capture-10e613a4196e4b80b4268f3b825df7a3`,
  `build/make-capture-52969fdd9f6a4303b523cb5c3bb7bd63`.

## Handoff boundary

Final validation: `uv run bobp make test` passed **623 tests, 51 skips, 464
subtests** in 90.22 seconds, including all 17 new tests after adding startup-error
and conservative option-operand cases. Log: `build/eval-briefs/EVAL-W-full-pass.out`.
Final fixtures: `build/make-capture-1b6cf6b8ec1e4228b37f37c3be034bb1`,
`build/make-capture-44e2f78273354c4d9a5ad24c924159eb`,
`build/make-capture-56becf91fae049a79bd5fe4c0d5a3f16`.
All six fixture pairs have byte-identical preservation manifests: 2,183 protected
files initially, 2,184 in each final execution (the focused-pass archive is the
extra file). Targeted git diff --check passed; no source/test edits after full pass.

Tank owns `tools/check_windows_clean.py` and SDLC; neither was edited. Its two
actual-clean cases must now expect success and complete target absence. Its
invocation helper must capture subprocess stdout/stderr for cleanup requests,
since build/build.out intentionally no longer exists. Preserve both external
lock failure assertions and all old evidence. Run after root Make slot release.

No benchmark implementation, task.md, Makefile, SDLC, dependencies or generated
skill mirrors changed. No root clean, Linux EPERM retry, paid call, global
configuration, commit, push or release. This fixes the bounded wrapper blocker;
fresh EVAL-11 copy conformance and genuine Linux acceptance remain outstanding.

**ROOT MAKE SLOT RELEASED.** No Neo process remains. Conductor dispatches Tank's
focused helper expectation/capture update, then independent combined CQ/CS/CR.
