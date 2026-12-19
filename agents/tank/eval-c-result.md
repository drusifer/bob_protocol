# EVAL-C — Windows cleanup mechanism correction

2026-12-19, Tank. **Bounded correction/regression complete; independent
EVAL-CQ → EVAL-CS → EVAL-CR required. Full clean conformance remains BLOCKED.**

## Change and observed behavior

`Makefile` now wraps each complete Windows IF/ELSE in parentheses, preventing
CMD from binding subsequent targets to ELSE. Native `rmdir`/`del` failures exit
the recipe shell with `exit 1`. A separate existence check catches native
commands that leave residue while reporting success. Failure is immediate;
later targets are untouched. Missing targets remain no-ops. The POSIX
`rm -rf` implementation is unchanged.

The first regression caught an additional error-propagation defect in the
initial correction: `exit /b 1` printed the intended failure but Make returned
0. Harmless echo probes reproduced this, while `exit 1` and an `&&` probe
returned Make exit 2. The final correction uses `exit 1`, which terminates only
Make's recipe shell. An Oracle consultation was posted to CHAT before the
single corrected regression; no third attempt occurred.

`tools/check_windows_clean.py` and `test-windows-clean` provide a bounded,
retained regression. Each fixture gets its own copy of the actual Makefile,
own `agents/`, own wrapper log, and an external interpreter. Generated probe
recipes call the production `RM_RF` macro. All actual filesystem deletion is
performed by that native CMD macro through `bobp make`; there is no manual
cleanup, PowerShell-to-CMD path enumeration/deletion pipeline, bare Make,
application-source change, or automatic fixture teardown. Before each command,
the complete fixture subtree is checked for resolved absolute containment under
the primary `build/` and absence of symlinks/junctions/reparse points, including
ancestors. This is a local trusted fixture guard, not a concurrent hostile
filesystem security guarantee.

## Verification

Ran `.venv/Scripts/bobp.exe make help` and
`.venv/Scripts/bobp.exe make test-windows-clean`. Final regression: **9 checks
PASS**, Make exit 0:

| Check | Observed result |
| --- | --- |
| Windows command shape, no deletion | Grouped clauses and failure exit emitted; all sentinels still present |
| POSIX command shape (`-n OS=Linux HOME=/nonexistent`) | Original `rm -rf` command retained; no Linux execution |
| Multiple mixed targets, missing paths, two egg-info wildcard matches | All five existing targets removed |
| All targets now absent | Exit 0, harmless `rem` |
| File first, directory second | Both removed |
| Open file held by test process | Make exit 2; file and later directory preserved |
| Directory containing open file | Make exit 2; locked child and later directory preserved |
| Actual `clean` with wrapper-held log | Make exit 2; dist/build sentinel removed; log and later egg/.venv sentinels remain |
| Actual `distclean` alias | Same expected failure and postconditions |

The final two are successful **negative regression checks**, not conformance
passes. The wrapper keeps `build/build.out` open, so Windows cannot remove it.
This is now demonstrated live rather than merely reasoned from source. No
failure is ignored or log excluded from the cleanup contract. A separately
assigned wrapper/output-lifecycle correction is needed before a fresh full
EVAL-11 run; rerunning conformance now would repeat a known failure. Application
wrapper changes belong to Neo, outside this Makefile-only assignment.

## Retained evidence and preservation

- Final run: `build/windows-clean-5bddd10aae3246cfa4ad27976e02054b/evidence/`:
  `Makefile.input`, `results.json`, nine numbered logs, and before/after
  preservation manifests. The entire fixture tree remains available.
- First failed regression:
  `build/windows-clean-a4fd15834704436895bc700fcdd904b1/evidence/`.
- `build/eval-c-entry/`: original root log (`pre-EVAL-C-build.out`),
  `first-regression-failure.out`, `exit-shape.mk`, `exit-b.out`,
  `exit-process.out`, `and-chain.out`, and `final-regression-pass.out`.
- **2,171 protected files unchanged**, including the entire original failed
  EVAL-11 source/evidence tree, prior eval-briefs/Linux logs, and primary
  `.venv/Scripts/python.exe`. The primary build log was archived before the
  authorized root Make calls; those calls naturally replace `build/build.out`.
  No root clean, failed-snapshot deletion, or manual sentinel removal occurred.
- Targeted `git diff --check` passed. No full suite, package build, Linux probe,
  paid call, global change, commit, push, release, or `task.md` edit occurred.

## Documentation and handoff

Owned edits this task: `Makefile`, new `tools/check_windows_clean.py`,
`docs/SDLC.md`, this report, Tank state, and shared CHAT/diagram. Existing dirty
sprint files belong to teammates and were preserved. Earlier Makefile additions
are not part of this correction. The final Makefile input is retained for
reviewing the exact tested mechanism.

SDLC now documents the new target, explicit deletion failure, observed open-log
blocker, SEC-025 code CLOSED, and Morpheus EVAL-10's supported Windows/offline
approval plus accepted EVAL-ADR-6 two-stage freeze. Genuine Linux EPERM and
current clean conformance remain BLOCKED. BENCHMARK/LESSONS were left to Oracle.
SDLC self-check: TRUE/WHOLE/CLASS/CHECK/GAPS pass for this documentation update;
CLEAN remains blocked. Oracle owns independent documentation clearance.

**Root Make slot RELEASED on handoff; tests complete, no processes running.**
Conductor: route EVAL-CQ/CS/CR independently and register the separate open-log
lifecycle correction before another full conformance attempt. Smith may use
the slot when the conductor assigns it. Do not rerun the unchanged Linux EPERM
probe or treat supported-scope approval as full sprint acceptance.
