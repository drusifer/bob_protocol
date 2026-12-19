# EVAL-11 post-fixture conformance — 2026-12-19

**Verdict: clean/install PASS; full test FAIL; build/package unexecuted.**
The reviewed hermetic Git fixture passed. This new failure is a Windows path-length
limit reached by actual Promptfoo worker-directory creation in the longer
conformance copy path. No full conformance, Linux acceptance or sprint closure.

## Scope and safeguards

Consumed the generated EVAL-11-post-fixture handoff, board constraints, prior
runbooks and Morpheus EVAL-TR scoped APPROVE. TQ PASS, TS no blockers and Smith's
supported Windows/offline approval remain valid within their reviewed scope.
No production, tests, Makefile, dependency, task-board or root Git changes.

New run: `build/eval-conformance-postfixture-20261219-0244/`, with **450**
inventoried files in `source/` and sibling `evidence/source-sha256.json`.
Used the unchanged `agents/tank/eval_conformance_snapshot.py --copy --run-name`
guarded snapshot mechanism. Existing copies, failed evidence and root build/.venv
were preserved. No root history was copied or created.

Controller: `build/eval-11-postfixture-control.py`, derived from the prior retained
controller with the unique paths, broader preservation inventory, local cache
reuse and failure-tolerant evidence inspection. Its inspection records failures;
no test assertion or selection was weakened. All project gates use
`python -m bobp.cli make` from the actual copy cwd. Preflight verified copy-owned
agents/root/import, link-free paths, absolute copy-only cleanup targets and an
external root `.venv/Scripts/python.exe` interpreter. Four edit-tool-created
sentinels made cleanup observable. Existing uv/gitleaks prevent bootstrap installs.

Copied the previous run's uv cache to the NEW evidence directory, leaving the
original unchanged; `UV_OFFLINE=1` and `UV_PYTHON_DOWNLOADS=never` kept install on
existing local dependencies/runtime. Locked install created a copy-local Python
3.15.3 environment with 24 packages. Existing Promptfoo 0.126.0 and Node v25.0.0
were supplied by absolute paths. Credentials/live opt-ins were removed from the
gate environment. A cached setuptools 84.2.1 wheel was also copied into a local
offline wheelhouse for the proposed build, but build was never run. No downloads,
global install/config changes, paid requests or unsupported candidate execution.

## Observed gates

| Gate | Result | Sibling evidence |
|---|---|---|
| Make help | PASS, exit 0 | `00-help.out`, command/stdout/stderr |
| `make -vvv clean` | PASS, exit 0; all cleanup targets absent before install | `01-clean.stdout`, `.stderr`, `.json`, `01-clean-postconditions.json` |
| `make install` | PASS, exit 0; copy-local environment and import | `02-install.out`, `02-install-identity.json` |
| `make test` | **FAIL, Make exit 2: 16 failed, 650 passed, 37 skipped, 464 subtests**, 263.39s | `03-test.out`, `.stdout`, `.stderr`, `.json` |
| Build/package | **Unexecuted after failed prerequisite** | Empty `artifacts.json`; no new distributions |

The full test selection was unchanged, with actual Promptfoo enabled. The
hermetic real-Git regression is not in the failure list. All 16 failures are the
actual Promptfoo integration/UAT scenarios, failing because `assertion.json`
was never created. Eleven integration cases are separately inventoried in
`actual-promptfoo-inspection.json`; all sixteen integration/UAT reports are in
`03-path-diagnosis.json`.

## Narrow diagnosis and next disposition

Every retained Promptfoo report contains the same concrete failure:

```text
Error: ENAMETOOLONG: name too long, mkdtemp '...\tmp\promptfoo-worker-XXXXXX'
```

The actual stack originates in Node `fs.promises.mkdtemp`, then Promptfoo's
`createSecureTempDirectory`, `PythonWorker.executeCall` and Python provider.
Worker path templates are **248 or 249 characters**. The chosen new run basename
is six characters longer than the prior final-copy basename. Thus this attempt
exposed a path-budget problem in the conformance setup. It does not implicate
the Git fixture correction or establish a regression in unchanged production code.
The exact OS/Node threshold is not experimentally established here.

All sixteen dispatch records retain executor `completed` and verified child
return code **100**, and actual `promptfoo.json` reports exist. Provider evidence
and assertions are absent; child completion is **not** a successful integration
result. This is distinct from the historical missing-scan exception (whose cause
remains UNKNOWN), and from the prior Git-fixture failure.

No retry or production/test change was made. Conductor should route the path-budget
disposition through Mouse before another attempt. A shorter NEW guarded basename
(for example `eval-conformance-pf2`, subject to absence check) is the narrow
conformance-runbook correction to consider; preserve this failed copy and do not
relocate or overwrite it. Preflight should calculate the longest downstream
Promptfoo worker path before dispatch. Do not shorten by escaping project scratch,
disable path guards, weaken tests, or treat an unexecuted build as passed.

## Preservation and applicable-gate audit

- Before inventory: `build/eval-briefs/EVAL-11-postfixture-preservation-before.json`.
  `evidence/preservation-after.json`: **20,800 protected entries unchanged**,
  including previous conformance trees, cleanup/T fixture evidence, root .venv
  and build.out, brief evidence and Linux denial logs. Intentional test links
  are inventoried by link target, not followed for mutation.
- `smith-preservation.json`: **134 original + 36 newer files unchanged**.
- `final-source-identity.json`: **211 application/test/tool/build/package inputs**
  match the snapshot in root and copy. Subsequent SDLC/state/report/CHAT edits
  are outside this source subset.
- Root HEAD remains `ba59b6d9ab85e4efef9915a66c7c509c29bd54ef`; reviewed fixture
  hash remains `755bd91852dd43476e11f6f9fd0ebbb161486a6a6d8b67d52b683274b01b3bac`.
- `manifest-audit.json`: Python declarations/lock metadata retained; npm direct
  pins match locked metadata. Read-only inspection found no diff in pyproject,
  uv.lock, MANIFEST.in, ignores or release workflow; Make target delivery matches SDLC.
- No new authored diagram or dependency change requires an unchanged Mermaid
  or dependency-scan rerun. Reuse Switch's retained relevant audits and TS review;
  do not claim a nested no-.git scan of copied history. Repository SAST and
  uncommitted-secret coverage gaps remain explicit.

## Genuine Linux acceptance handoff — still BLOCKED

Retain `build/eval-linux/preflight-namespace-denied.out`: the tested unprivileged
WSL/Docker route reports `unshare(0x10000000): Operation not permitted`. No repeat
probe, provisioning or privileged/security-disabled fallback was attempted.

A future authorized environment needs working unprivileged user/network/PID
namespaces, trusted `/usr/bin/bwrap` and `/usr/bin/python3`, system standard library
under `/usr/lib/python*`, and read-only `/lib`/`/lib64` where present. Record actual
checker Python/bubblewrap versions and executable digests, full mounted-tree
inventory and sandbox arguments separately from collector identity. Namespace
preflight and complete available provenance must both pass. Keep credentials and
network absent, inputs read-only, resources/output bounded, and process-group
cleanup enforced. Collector requires the locked uv/Python environment, GNU make,
Node >=22.22.0 and the existing pinned Promptfoo 0.126.0 local runtime for integration.
Set absolute `BOBP_NODE` and `BOBP_PROMPTFOO` paths after local runtime verification.

Ready-to-run existing acceptance selections, from repository root only after
prerequisites change and the conductor grants the Make slot:

```sh
uv run bobp make test-q ARGS="-k 'benchmark_real_linux_candidate or benchmark_linux_driver_spoof or benchmark_linux_stdout_forgery' -rs"
uv run bobp make test-q ARGS="-k 'benchmark_runtime_identity or sec025_review or sec025_live' -rs"
```

Outstanding: real known-good/bad/import-crash/timeout execution, driver tampering
and stdout-forgery negatives, complete checker identity/revalidation, plus UAT-9
host-sentinel/protected-expectation denial, network denial, bounded oversized
output and no surviving descendants after normal/error/timeout outcomes. These
selections include simulations and may skip; neither is a universal containment
acceptance command. Trin/Switch must supply remaining dedicated containment
evidence before acceptance. No such evidence exists yet.

SDLC self-check: TRUE/WHOLE/CLASS/CHECK/GAPS PASS; full clean conformance remains
FAIL at actual integration due to the documented path budget. Oracle owns the
independent final rubric. No sprint close, launch, commit, push, version or release.

**ROOT MAKE SLOT RELEASED; no Tank gate process remains.** State saved; return to
conductor for the narrow path-budget disposition and Oracle's SDLC review.
