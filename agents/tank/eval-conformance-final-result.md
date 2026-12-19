# EVAL-11 final-source conformance attempt — 2026-12-19

**Verdict: clean/install PASS; full test FAIL; build/package unexecuted.**
This is a distinct Git-dependent test/fixture mismatch, not recurrence of the
resolved Windows cleanup defect. No full conformance or sprint-close approval.

## Scope and safeguards

Consumed the full final Tank handoff and current board. Combined EVAL-CQ/CS/CR
and executor EVAL-A1Q/S/R scoped approvals precede this run. Smith EVAL-13 approved
supported Windows/offline integration after its new missing-scan probe. Linux
correctness/identity/containment remains separately blocked by retained EPERM.

Added only `--run-name` to `agents/tank/eval_conformance_snapshot.py`, accepting a
simple `eval-conformance[-suffix]` basename under root build, validating resolved
containment/ancestors, and retaining refusal of existing source/evidence. Default
behavior remains inspection-only. No application, Makefile, test or task.md edit.

New run: `build/eval-conformance-final-20261219-0219/`.
Its `source/` contains **445** inventoried current tracked/nonignored files;
`evidence/source-sha256.json` freezes all input hashes. Environments/build outputs,
credentials and local configuration were excluded; links/junctions were rejected.
The old `build/eval-conformance/source` and evidence were not modified.

Before clean, assertions verified exact absolute copy containment, its own
agents directory, `find_project_root()`, copied bobp import, no links/junctions
through the copy tree, resolved copy-only cleanup targets, and external interpreter
`C:/Users/drusi/VSCode_Projects/BobProtocol/.venv/Scripts/python.exe`. Existing
uv/gitleaks paths were checked so deps did not bootstrap global tools. Full
preflight evidence: `evidence/00-preflight.json`.

Every gate executed through `python -m bobp.cli make` with actual cwd equal to the
copy. Clean used the external interpreter; later tests used copy-local Python.
The retained evidence controller is `build/eval-11-final-control.py`. It writes
wrapper stdout/stderr directly to exclusive sibling evidence files, with verbose
clean capture; no pipe filters or log inside a cleanup target. Process-local
environment removes credential names/live opt-ins, keeps uv cache beneath the
evidence directory, disables Python downloads, and reuses the existing pinned
Promptfoo runtime through absolute Node/Promptfoo paths. No global configuration
or installation, paid adapter, Windows candidate or Linux probe ran.

## Observed gates

| Gate | Actual result | Evidence under new run's evidence/ |
|---|---|---|
| Make help | PASS / exit 0 | `00-help.out`, stdout/stderr/command JSON |
| `make -vvv clean` | PASS / exit 0; dist, build, .venv and all egg-info absent | `01-clean.stdout`, `.stderr`, `.json`, `01-clean-postconditions.json` |
| `make install` | PASS / exit 0; Python 3.15.3, locked 24-package environment | `02-install.out`, `02-install-identity.json` |
| `make test` | **FAIL / Make exit 2: 1 failed, 665 passed, 37 skipped, 464 subtests**, 264.54s | `03-test.out`, stdout/stderr/command JSON |
| Build / distribution inspection | **Not run after failed test prerequisite** | No new dist artifacts; `artifacts.json` is empty |

The initial cleanup targets each contained an edit-tool-created sentinel. The
postcondition check happened before install and confirmed entire directories were
absent, including the wrapper log directory. Install subsequently created the
copy's .venv and imports resolved to the copy, not the root checkout.

Eleven actual pinned Promptfoo cases completed in the new test fixtures. Each has
provider evidence, assertion.json and promptfoo.json, and dispatch reports
executor_status completed with verified child_returncode/exit_code 100. Case
reports are 9,155–10,152 bytes; invocation counts reflect each scenario (2–22).
The strengthened integration tests passed, including missing-scan null quality.
Inspection details and exact retained attempt paths are in
`actual-promptfoo-inspection.json`. These are successful integration checks of
expected assertion failures; Windows correctness remains unsupported and synthetic
data does not establish live rankings or model performance. This run reused npm
dependencies; it is not a fresh-machine npm bootstrap demonstration.

## Failure diagnosis and proposed correction

Failure: `tests/test_persona_eval_benchmark.py:105`,
`test_benchmark_real_git_snapshot_is_data_only`. It passes the test file's parent
source directory to `git_snapshot(root, "HEAD", git)`. The intentionally no-.git
nested source copy discovers the primary checkout's HEAD. Git ls-tree pathspecs
are relative to that nested cwd, so the allowlisted repository-root template path
returns no record. The function correctly rejects the absent blob at
`bobp/tools/persona_eval_benchmark.py:245`.

`03-git-diagnostic.json` captures read-only root/copy comparisons:

- Root and copy `rev-parse --show-toplevel` both resolve to the primary checkout.
- Root prefix is empty; copy prefix is
  `build/eval-conformance-final-20261219-0219/source/`.
- Root `ls-tree HEAD -- bobp/templates/root/AGENTS.md.txt` returns regular blob
  `e380646f129faac2dc540985cae969da179952a8`; the same call from the copy returns
  empty stdout with exit 0.

**Conductor/Mouse recommendation:** assign a narrow Neo test-fixture correction
with independent Trin review. Make this real-Git integration test use a
self-contained temporary Git fixture containing the allowlisted known template
blobs and an explicit revision, retaining real Git reads, invalid-revision
rejection and the data-only contract. Any fixture history creation must stay
inside the authorized disposable test fixture; no main-checkout commit is needed.
Morpheus should clarify whether the product API additionally requires a repository
root or should normalize subdirectory inputs; do not silently widen that contract.

Do not skip the test, hide Git, route it to parent history, copy primary .git into
the conformance tree, fabricate a pass, or repeat the same failing suite. No such
change/retry occurred here. Preserve this snapshot and route the concrete scope
through the conductor. After correction/reviews, use another NEW guarded copy for
the full sequence. The one PytestCacheWarning (WinError 5 renaming its cache
directory) is retained; it is not the test failure and was not suppressed or
diagnosed as a product defect.

## Preservation, audit and limitations

- Before manifest: `build/eval-briefs/EVAL-11-final-preservation-before.json`.
  After: `evidence/preservation-after.json`: **4,077 protected entries unchanged**,
  covering root .venv/build.out, earlier failed conformance, cleanup fixtures,
  prior brief/evidence and Linux-denial logs. Existing intentional test links are
  recorded by link target without traversal; they are never copied or cleaned.
- `smith-preservation.json`: original **134** plus new **36** manifest files all
  unchanged, including old failed and new completed attempts.
- `final-source-identity.json`: **211** application/test/tool/build/package inputs
  unchanged in root and copy against the snapshot. CHAT/runtime artifacts and
  subsequent root SDLC/state/report edits are intentionally outside that subset.
- `manifest-audit.json`: declared Python runtime/dev dependencies and uv project
  metadata retained; npm direct pins match lock root metadata. Inspected package
  inclusion rules, ignored output/environment paths and release workflow match
  SDLC. No dependency, diagram-source or release mechanism changed here.
- No copied Git history: no nested git-aware secrets scan claimed. Switch A1S
  reuses EVAL-9 history/dependency scans with unchanged inputs. Repository
  Python/Jinja/JavaScript/Make/cmd/sh SAST and uncommitted-secret coverage gaps
  remain. Candidate AST SAST is not a substitute. No unchanged Mermaid rerun.
- Prior Neo wheel/sdist evidence remains prior evidence; this attempt produced
  no distributions. Genuine Linux known-good/bad/crash/timeout, checker identity
  and containment remain unexecuted after EPERM; no privileged/new-machine fallback.

SDLC now reconciles the completed scoped reviews, actual new clean/install pass,
test failure, retained historical attempts and limits. Documentation self-check:
TRUE/WHOLE/CLASS/CHECK/GAPS PASS; CLEAN remains blocked for actual full conformance
by the undeclared Git-test checkout assumption. Full conformance is **FAIL**.
Oracle owns independent final rubric disposition after conductor
routes the new failure. No full sprint close, commit, push, version or release.

**ROOT MAKE SLOT RELEASED; no Tank gate process remains.** State saved. Return to
conductor for fixture/root-contract scope and Oracle's remaining disposition.
