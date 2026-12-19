# EVAL-11 conformance result — 2026-12-19

**Verdict: FAIL at Windows clean postconditions.** No install, test, build or new
distribution validation followed the failed prerequisite. This is a diagnosed
tooling defect, separate from SEC-025 and the genuine Linux acceptance blocker.
No root clean, deletion retry, manual cleanup, application edit, task-board edit,
commit, push, release, global install or paid call occurred.

## Snapshot and isolation evidence

The reviewed `agents/tank/eval_conformance_snapshot.py --copy` captured 428 current
tracked/nonignored source files after Neo round 2. Destination:
`build/eval-conformance/source`; evidence sibling: `build/eval-conformance/evidence`.
The inventory is `source-sha256.json`. Credentials, environments, build outputs,
links and junctions were excluded/rejected by the utility. The snapshot remains
preserved; do not overwrite it or rerun the utility with its current fixed path.

Before clean, assertions passed for the exact absolute copy path beneath main
build, its own `agents/`, `find_project_root()`, copied `bobp.__file__`, external
interpreter, and non-link/non-junction clean targets. Disposable sentinels were
created with the edit tool under copy-only `dist`, `build`, `.venv` and
`conformance.egg-info`. Running interpreter:
`C:/Users/drusi/VSCode_Projects/BobProtocol/.venv/Scripts/python.exe`.

All Make calls had actual cwd
`C:/Users/drusi/VSCode_Projects/BobProtocol/build/eval-conformance/source` and used
process-local `UV_CACHE_DIR` under the evidence sibling. No dependency setup ran.

## Commands and observed result

```powershell
uv run --no-project --python 'C:/Users/drusi/VSCode_Projects/BobProtocol/.venv/Scripts/python.exe' python -m bobp.cli make clean
```

Exit 0; wrapper root/log/chat all resolved to the copy. `01-clean.out` preserves
the exact emitted recipe. The postcondition assertion failed: only `dist` was
removed. `build/clean-sentinel.txt`, `.venv/clean-sentinel.txt` and
`conformance.egg-info/clean-sentinel.txt` remain. Install was behind that assertion
and did not execute. The clean log surviving is not itself the finding: the
untouched sentinels establish that whole later commands were skipped.

Nondestructive diagnosis used a separate evidence Makefile through the same
wrapper, never another clean:

```powershell
uv run --no-project --python 'C:/Users/drusi/VSCode_Projects/BobProtocol/.venv/Scripts/python.exe' python -m bobp.cli make diagnose -f ../evidence/diagnostic.mk
```

`02-clean-diagnostic.out` records GNU make 4.4.1, explicit
`C:/Windows/System32/cmd.exe /c`, and the original ungrouped conditional-chain
shape printing `CHAIN_ONE` but no `CHAIN_TWO`. Separate lines print both.
`03-clean-diagnostic-grouped.out` additionally shows a false condition executes
both ELSE-chain echoes, and outer-grouped complete IF/ELSE clauses print both
`GROUP_ONE` and `GROUP_TWO`.

**Concrete cause:** Makefile `RM_RF` emits `if ... (...) else (...) & if ...` without
grouping each complete conditional. CMD associates the following chain with the
ELSE branch; a true first directory branch skips the remainder. Thus the first
existing directory is removed and later targets survive. This differs from the
previously documented open `build.out` handle issue. Grouping the full clauses or
separate recipe lines is a candidate correction, not a validated deletion fix.
Deletion error propagation and Windows open-log behavior also need review.

No unchanged destructive retry was attempted. Scope correction goes through
Mouse/conductor before further work; the main Makefile was not changed here.

## Preservation and remaining gates

`preservation-before.json` and `preservation-after.json` record identical SHA-256
identities for main `build/build.out`, `.venv/Scripts/python.exe`, the Linux
namespace-denial log and Trin's independent failing regression log. The audit
also compared 208 application/test/tool/build/package inputs against the frozen
inventory in both root and copy: zero changes. Final dirty status is retained in
the after record; existing teammate changes were preserved.

Package provider/assertion/driver/case inclusion was previously verified by Neo,
but **no new package exists from this conformance attempt**. The retained
`tests/test_benchmark_distribution.py` requires a freshly built wheel and sdist
selected with `BOBP_BENCHMARK_DISTRIBUTIONS`; that gate remains unexecuted. Prior
full regression (606 passed / 51 skipped / 464 subtests) and actual Promptfoo smoke
(separate 1 passed) are Neo's evidence, not a substitute clean-copy pass.

No `.git` was copied, so a nested git-aware secrets scan would reach parent
history and was not run as an independent copy gate. Retained Switch EVAL-9 scan
passes cover history/dependencies with explicitly incomplete worktree secrets
and repository SAST coverage. No new diagram required a Mermaid rerun here.

SDLC sections 3/4 now describe delivered actions, actual benchmark evidence,
nullable axes, narrow SAST and pending independent security/architecture review.
Sections 5/9/10 preserve exact Linux prerequisites/selections, absent containment
proof, this clean failure, and mandatory postcondition checks. Oracle's TRUE/GAPS
staleness is addressed for re-review; CLEAN remains blocked. Self-check:
TRUE/WHOLE/CLASS/CHECK/GAPS PASS for documentation; CLEAN FAIL for current
conformance. Oracle still owns independent rubric clearance.

At 01:07:29 Trin reported SEC-025 round-2 PASS for both prior findings using
retained evidence and matching source hashes. Switch closed the SEC-025 code
finding at 01:10:13; Phase 2 remains incomplete. Linux known-good/bad/crash/timeout, actual checker identity and
containment remain BLOCKED by retained namespace EPERM; no repeated probe or
sandbox weakening occurred. No full sprint close or scope waiver is implied.

## Next handoff

Conductor/Mouse: register the diagnosed Makefile correction and assign Tank's
bounded fix plus independent review. Preserve this failed snapshot and all logs;
review a new copy path for corrected final source. Verify deletion postconditions
with sentinels before install/test/build/package gates. Do not manually remove
the surviving sentinels to manufacture clean success. Release the root Make slot
to the conductor now; no Tank command remains running.
