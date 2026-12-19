# EVAL-CQ independent combined correction review

2026-12-19 — Trin. **PASS for bounded EVAL-C + EVAL-W + final helper correction. No blocking finding or material missing test identified for this scope.** Next: Switch EVAL-CS, then Morpheus EVAL-CR through the conductor. Fresh full EVAL-11 conformance remains pending; genuine Linux correctness/identity/containment remains EPERM-blocked. No sprint-close or full acceptance claim.

Consumed the generated EVAL-CQ handoff and current board constraints. Independently reviewed the Makefile diff, complete wrapper, wrapper regression tests, final cleanup helper, SDLC contract, Tank/Neo evidence and Oracle/Smith documentation findings. Reused valid unchanged runs; started no Make, test, candidate or runtime probe while Smith owns the exclusive execution slot. This is source and retained-evidence QA, not a new test run.

## Findings and evidence

| Boundary | Independent observation / verdict |
|---|---|
| Windows deletion | `Makefile:152` groups each complete IF/ELSE, propagates failure using `exit 1`, and checks absence after native deletion. All existing wildcard-expanded targets are processed; fail-fast retains later targets. POSIX recipe remains `rm -rf`. PASS. |
| Target recognition | `bobp/tools/make.py:195` checks every remaining argument for exact `clean`/`distclean`, including later goals, flags and assignments preceding the goal. Assignment values and similar names do not match. Separate option operands matching those names intentionally choose memory capture; custom aliases/dependency graphs are not inferred. Eleven parameterized selection cases cover the documented policy. PASS. |
| Capture and errors | Cleanup never creates/opens `build/build.out` or recreates `build/`; normal requests keep full-file logging. Both streams feed the same 10-line tail and verbosity filter. Make status propagates unchanged; CHAT identifies memory capture. Unit coverage verifies stderr/stdout, exit 2/7, bounded tail, normal logging and missing/failed launch without creating cleanup logs. Launch OSError remains propagated, not converted to a success. Existing queue/line reading is not byte-bounded; the documentation makes no byte-bound claim. PASS. |
| Actual clean/distclean | Tank final `results.json` records both exit 0. Independently read verbose logs and inspected both retained fixtures: `dist`, `build`, `sample.egg-info`, `.venv` all absent; CHAT records PASS and memory-only capture. PASS. |
| External locks | Tank's file and directory probes both record exit 2, native lock diagnostics and `RM_RF failed to remove`; locked residue and later `after/sentinel.txt` still exist. Neo's three actual wrapper cases additionally cover a locked build sentinel with no wrapper log and later targets retained. No exclusion or manual clearing of failures. PASS. |
| Isolation | Helper validates absolute paths below project build, rejects build root/escapes, walks ancestors and complete descendants rejecting links/reparse points, and repeats validation before each nested invocation. Fixtures have their own `agents/` root and Makefile, explicit source PYTHONPATH and sibling evidence outside cleanup targets. Root Python is outside every fixture `.venv`; Neo explicitly asserts this. No primary checkout cleanup or widened target list. PASS for these fixed disposable fixtures, not a concurrent adversarial filesystem guarantee. |
| Preservation | Before/after final manifests are byte-identical, SHA256 `ff853211775bc09633989b028e6aca0e394153ca60de0f4eba192075c2ed996f`. Independently rehashed all **2,304** listed current files: **0 missing/changed**. Covers root interpreter, failed conformance source/evidence, earlier clean regressions, Neo fixtures and retained briefs/Linux/entry evidence. PASS. |

Retained logs inspected:

- `build/eval-briefs/EVAL-W-focused-pass.out`: 14 passed / 657 deselected (earlier focused increment).
- `build/eval-briefs/EVAL-W-full-pass.out`: **623 passed / 51 skipped / 464 subtests**, 90.22 seconds; includes all 17 final wrapper tests. This full run predates Tank's helper capture/expectation change; that subsequent change is covered by the final dedicated helper run below, not misrepresented as part of the earlier full run.
- `build/eval-briefs/EVAL-C-final-pass.out`: **9 checks PASS** using the final helper. Seven successful invocations, two expected external-lock failures. Includes Windows shape, POSIX dry-run shape, mixed targets, all missing, file first, both locks and actual clean/distclean. POSIX dry-run is not live Linux validation.
- Final detailed evidence: `build/windows-clean-d6afe52639ed4606aaa24d1ee4223997/evidence/` (`results.json`, per-case stdout/stderr, `Makefile.input`, preservation manifests).
- Original failed EVAL-11 and intermediate wrapper-held-log failures remain preserved and are superseded only for the bounded correction.

Current Makefile and retained `Makefile.input` have identical 19,186-character content after CRLF/LF normalization; raw hashes differ due to the helper's Windows text write. Wrapper/tests/helper modification times precede their corresponding passing runs. Current reviewed SHA256 values (audit identifiers, not authenticated historical snapshots):

- `bobp/tools/make.py`: `3a01dae95faa0e448154a240c80e31b94997ab575d23b83500c3f201c41dced1`
- `tests/test_make_capture.py`: `606376d55922c4c59f82796e11245ed31a54b4a3bc47dad0c4b0f60b286b78bf`
- `tools/check_windows_clean.py`: `118291fc010aa56caeef65ecc97ab7ba61ddebaa768b26f0076421146aec1448`

## UAT reconciliation and handoff

Updated only Trin's UAT plan to remove the unused low-severity term: `max(0,100−20H−5M)` matches the four delivered rules (three high, one medium). The scanner's generic weight map still includes low, but no current rule emits it. Linked SEC-025 round-2 code closure and EVAL-10/ADR-6 supported-scope approval; kept actual Linux identity/correctness/containment unverified, owner-paid selection, UX and conformance gates outstanding. Historical EVAL-8 counts remain historical. UAT self-check: COVER/STEPS/FAIL/DATA/EVID PASS for this correction and its explicit evidence limits.

Read-only document validation: tracked diff whitespace check passed; all three edited review/state/UAT files have zero trailing-whitespace lines, and all UAT Markdown file targets exist. No implementation, tests, helper, SDLC, task board, global configuration, commit, push or release edits. Review-owned changes: this report, UAT plan, Trin state and CHAT/diagram. Codex trace annotation is unsupported; no numeric TES claimed. Switch must independently review EVAL-CS; this QA verdict does not replace that security gate or Morpheus review. Coordinate any future execution through the conductor; do not rerun unchanged suites or the EPERM probe.
