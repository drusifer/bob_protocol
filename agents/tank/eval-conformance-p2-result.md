# EVAL-11 path-budget correction — 2026-12-19

**Verdict: Windows/source clean-copy conformance PASS.** Help, clean, offline
locked install, full actual-Promptfoo tests, offline isolated build and package
inspection passed. First path-budget correction succeeded; no second attempt.
Genuine Linux acceptance remains BLOCKED, so this is not full sprint closure.

## Scope and path budget

Mouse registered this first correction for the distinct ENAMETOOLONG root cause.
Consumed the complete regenerated path-budget brief and current shared board.
No production, test, guard, Makefile, dependency or Git mutation. Historical failed
copies and evidence remain in place. The new guarded run is
`build/eval-conformance-p2/`, containing a 452-file current-source snapshot in
`source/` and sibling `evidence/`. Snapshot utility unchanged.

Before dispatch, `build/eval-11-p2-control.py path-budget` verified the run absent
and mapped all sixteen retained diagnostic paths from the failed post-fixture run.
The maximum new worker-directory template is **226 characters**, including the six
mkdtemp placeholder characters. Conservatively adding twelve expansion characters
and three pytest allocation digits gives **241**, below the observed failing
minimum 248. Promptfoo's longest worker leaf, `response.json`, adds fourteen for a
conservative file-path maximum of **255**, leaving four characters before the
conventional 259-character usable path budget. The exact OS/Node threshold is
unestablished; these are preflight estimates, not a threshold experiment.
Unchanged test names/parameterization and iteration/run nesting were inspected.
Evidence: `build/eval-briefs/EVAL-11-p2-path-budget.json`.

The controller retains the prior copy-owned agents/root/import assertions, link
rejection, absolute copy-only clean targets, external interpreter and no-overwrite
evidence writes. Four sentinels were created with edit tools. Every project gate
uses `python -m bobp.cli make` from the actual copy cwd. It reuses a copied local uv
cache and cached setuptools 84.2.1 wheel with `UV_OFFLINE=1`, Python downloads
disabled and pip no-index/local wheelhouse. Existing Promptfoo 0.126.0 and Node
v25.0.0 use absolute paths. Credentials and paid/live opt-ins are removed from gate
environments. This is source/Python clean-copy verification, not clean-machine or
fresh npm installation proof.

## Observed gates

| Gate | Result | Sibling evidence |
|---|---|---|
| Help | PASS, exit 0 | `00-help.out` |
| Clean | PASS, exit 0; all targets absent | `01-clean.stdout`, `.stderr`, `.json`, `01-clean-postconditions.json` |
| Offline locked install | PASS, Python 3.15.3, 24 packages, copy-local import/prefix | `02-install.out`, `02-install-identity.json` |
| Full test | PASS: **666 passed, 37 skipped, 464 subtests**, 271.92s | `03-test.out`, `.json` |
| Offline isolated build | PASS: wheel and sdist | `04-build.out`, `.json` |
| Distribution regression | PASS: **1 passed, 702 deselected**, 0.68s | `05-package.out`, `.json` |

All sixteen actual Promptfoo integration/UAT scenarios retain nonempty provider
evidence, assertion and report, completed executor and verified child status 100.
The full tests validate their expected synthetic/negative/unsupported outcomes;
child100 is not a live benchmark success. No ENAMETOOLONG recurrence. The hermetic
Git fixture also passed. The 37 skips remain skips, not acceptance evidence.

Archive inspection matched fifteen evaluator source/assets byte-for-byte in each
archive, including the packaged provider/assertion/driver and fixtures covered by
the distribution regression. No node_modules entries. Wheel: **162 entries**,
SHA256 `d191f510e34c68ca8b313a32bc5844bae3cc6b9e9ac85c26cdb1dc52afdcf3dc`.
Sdist: **278 entries**, SHA256
`13e011647bcd98d64fe2b08765049afcd97a56e6ef876c9ce01556fbf9543fe1`.
Both are `bobp-0.7.1` artifacts under the copy's `dist/`; version unchanged.

## Preservation and applicable gates

Before inventory: `build/eval-briefs/EVAL-11-p2-preservation-before.json`, containing
**30,534 protected entries, all unchanged**. Includes old conformance trees,
root environment/build log, Linux denial, fixture/cleanup evidence and Smith runs.
Controller final inspection records source identity, actual integration evidence,
manifest consistency and archive contents in the new sibling evidence directory.
`final-source-identity.json` confirms **211 inputs match root and copy**;
`smith-preservation.json` confirms original **134** and newer **36** files unchanged.
`preservation-after.json`, `actual-promptfoo-inspection.json`, `artifacts.json` and
`manifest-audit.json` retain the remaining checks. Root Git HEAD is unchanged.

No changed dependencies or newly authored diagrams warrant unchanged scan/lint
reruns. Retained Switch audits and TQ/TS/TR fixture approvals remain scoped evidence.
Repository Python/Jinja/JavaScript/Make/shell SAST and uncommitted-secret coverage
gaps remain. Candidate four-rule AST scanning does not fill these gaps.

## Linux acceptance remains BLOCKED

Preserve `build/eval-linux/preflight-namespace-denied.out`: the tested unprivileged
WSL/Docker route returned `unshare(0x10000000): Operation not permitted`. No repeated
probe, privileged workaround or provisioning was performed. This does not prove
all Linux environments unsupported, and installing packages alone cannot fix it.

A future authorized host needs working unprivileged user/network/PID namespaces,
trusted `/usr/bin/bwrap` and `/usr/bin/python3`, standard library under
`/usr/lib/python*`, and read-only `/lib`/`/lib64` where present. Record checker
Python/bubblewrap versions/digests, complete mounted-runtime inventory and sandbox
arguments separately from collector identity. Both namespace preflight and
complete available provenance must pass. Keep candidate credentials/network absent,
inputs read-only, resources/output bounded and descendant cleanup enforced.

Collector prerequisites: GNU make, locked uv/Python environment, Node >=22.22.0 and
verified existing pinned Promptfoo 0.126.0 runtime. Set absolute `BOBP_NODE` and
`BOBP_PROMPTFOO` to those verified tools. After prerequisites change and the
conductor grants the Make slot, run from repository root:

```sh
uv run bobp make test-q ARGS="-k 'benchmark_real_linux_candidate or benchmark_linux_driver_spoof or benchmark_linux_stdout_forgery' -rs"
uv run bobp make test-q ARGS="-k 'benchmark_runtime_identity or sec025_review or sec025_live' -rs"
```

Outstanding: actual known-good/bad/import-crash/timeout execution, driver tampering
and stdout-forgery negatives, complete checker identity/revalidation; UAT-9 real
host-sentinel/protected-expectation access denial, network denial, bounded oversized
output and no surviving descendants on normal/error/timeout outcomes. Selections
include simulations and can skip; they do not alone complete containment acceptance.
Trin/Switch must provide remaining dedicated evidence. Windows unsupported
correctness, synthetic exclusion and no full sprint closure remain explicit.

Oracle owns the independent final SDLC rubric. No launch, release, version bump,
commit or push was performed.

SDLC self-check: TRUE/WHOLE/CLEAN/CLASS/CHECK/GAPS PASS for documented supported
Windows copy scope; Linux and security coverage gaps explicitly retained.
Owned edits: this report, prep runbook, SDLC, Tank state/shared CHAT, and ignored
controller/evidence. No application/test/guard/build-mechanism changes.

**ROOT MAKE SLOT RELEASED; no Tank gate process remains.** Return to conductor for
Oracle EVAL-12 final rubric and Mouse reconciliation. Do not rerun unchanged gates.
