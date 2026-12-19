# EVAL-11 preparation — 2026-12-19

## Current path-budget correction (2026-12-19)

This supersedes the historical commands/status below. Mouse authorized the first
correction for ENAMETOOLONG. Use NEW `build/eval-conformance-p2/source` and sibling
`evidence`, never an existing run. Controller `build/eval-11-p2-control.py` retains
the prior guarded copy-root/import/cleanup and offline gate mechanism. Before
snapshot it checked the run was absent and mapped all 16 retained diagnostic paths
to the new basename: maximum worker template 226 characters (including six
mkdtemp placeholders), plus 12 extra expansion characters and three allocation
digits = 241. This is below the observed failing minimum 248; the exact OS threshold
is unestablished. Longest worker leaf `response.json` adds 14 = 255 conservatively,
below the conventional 260-character path budget including room for the terminator.
Evidence: `build/eval-briefs/EVAL-11-p2-path-budget.json`. Test names and fixed
iteration/run nesting match the retained 16 integration/UAT cases. No guard,
test selection or scratch location changes.

Execution sequence: controller `before`; snapshot utility `--copy --run-name
eval-conformance-p2`; create four copy-only cleanup sentinels with edit tools;
controller `seed-cache`, `seed-wheel`, `preflight`; then from the actual copy cwd
invoke controller stages `help`, `clean`, `install`, `test`, `build`, `package`
separately. Stop on any failure and preserve every run. Finally `final` inventories
protected old copies/evidence, Smith experiments, source identities, actual reports
and distributions. Each project gate invokes `python -m bobp.cli make`; clean uses
the external root interpreter. Cache and wheel reuse stay offline/local. No root
clean, global install, paid call, Git mutation or unchanged Linux probe.

Completed result: help/clean/install/full test/build/package PASS. Full suite:
666 passed, 37 skipped, 464 subtests (271.92s); package selection: 1 passed,
702 deselected (0.68s). All sixteen actual provider/assertion/report records exist.
Wheel162/sdist278 entries; fifteen evaluator files byte-match each, no node_modules.
30,534 protected entries, Smith134/36 and211 source inputs unchanged. See
`agents/tank/eval-conformance-p2-result.md` for scope, evidence and Linux handoff.
This run now exists: **do not replay it or overwrite evidence**. A future authorized
copy needs a new absent guarded basename and fresh path-budget calculation.
Root Make slot released; no Tank gate processes remain.

Status: preparation ready; copy and all Make gates unexecuted. Neo owns the slot until the conductor grants it. Linux acceptance remains BLOCKED by the retained namespace EPERM; this work does not waive it or close the sprint.

## Inspected findings

- `find_project_root_or_none` selects the nearest ancestor containing `agents/`, not the nearest Makefile. The source copy must contain its own `agents/` and pass the explicit root assertion below before any wrapper invocation.
- `clean` removes `dist`, `build`, `*.egg-info`, `.venv`. Its Windows recipe can return success despite the wrapper's open `build/build.out` preventing full removal. Inspect actual postconditions and preserve the log; exit zero alone is insufficient.
- Python manifest and lock metadata agree: runtime Jinja2 >=3.1 and typesafe-sdk >=0.7.5; dev pytest/build; Python >=3.10,<4. Benchmark module/provider imports inspected are stdlib/internal. Manifest, Python lock, packaging rules and release workflow have no current diff.
- npm manifest and lock root direct pins agree; resolved versions are Claude Agent SDK 0.3.296, Codex SDK 0.156.1, Promptfoo 0.126.0. Earlier repaired lock installation evidence remains intact. Final locked install/build still required.
- Package-data includes evaluator JSON; Python modules are discovered under bobp. The existing `test_benchmark_distribution_assets` checks actual wheel/sdist for provider, assertion, driver, cases, modules and manifests, plus node_modules exclusion. Run it against the new copy's dist, not old root artifacts.
- `.gitignore` covers build, dist, .venv, node_modules and keeps the packaged npm lock visible. Release workflow remains release-event-only, pinned actions, read-only default and publish-only OIDC.
- SDLC §3/§4 still says benchmark actions/provider integration are pending Phase 0. Reconcile against final reviewed delivery and fresh evidence later; do not overwrite historical verification with a prep pass.
- Existing make resolves to `C:/ProgramData/chocolatey/bin/make.exe`, not the nonexistent WinGet make alias. Existing uv/gitleaks WinGet aliases and Node executable are present. No installation occurred.

## Checked paths and snapshot

Root: `C:/Users/drusi/VSCode_Projects/BobProtocol`.

Copy: `C:/Users/drusi/VSCode_Projects/BobProtocol/build/eval-conformance/source`.

Evidence sibling: `C:/Users/drusi/VSCode_Projects/BobProtocol/build/eval-conformance/evidence`.

Root, root build and root .venv inspected as non-links/non-junctions; destination absent. Read-only snapshot preparation passed with 424 eligible files at inspection time. Inventory must be regenerated after Neo finishes; this count is not a final source identity.

`agents/tank/eval_conformance_snapshot.py` defaults to inspection only. Its explicit `--copy` copies current tracked and nonignored untracked files (including uncommitted benchmark sources), excludes environments/build output/local config/credential filenames, rejects links/junctions in path components, refuses an existing destination/evidence directory and detects per-file drift while copying. It records SHA-256 file identities outside the copy's clean targets. It does not run gates or delete anything. If preparation/copy fails, retain partial evidence; do not overwrite/retry unchanged.

## Exact next commands after the conductor grants the slot

Run separately and stop on nonzero exit. Do not pipe wrapper output. Preserve each copy `build/build.out` into the evidence sibling with a unique name before the next wrapper. Before copying, record root build/build.out digest and root .venv interpreter identity for final preservation checks. Recheck that Neo has stopped edits and save `git status --short` evidence.

```powershell
& 'C:/Users/drusi/VSCode_Projects/BobProtocol/.venv/Scripts/python.exe' agents/tank/eval_conformance_snapshot.py --copy
Set-Location 'C:/Users/drusi/VSCode_Projects/BobProtocol/build/eval-conformance/source'
& 'C:/Users/drusi/VSCode_Projects/BobProtocol/.venv/Scripts/python.exe' -c "from pathlib import Path; import bobp; from bobp.tools._common import find_project_root; p=Path.cwd().resolve(); assert str(p).replace(chr(92),'/') == 'C:/Users/drusi/VSCode_Projects/BobProtocol/build/eval-conformance/source'; assert find_project_root()==p; assert Path(bobp.__file__).resolve().is_relative_to(p); print(p)"
```

Resolve clean targets to the copy's `dist`, `build`, `.venv`, and any root-level egg-info entries; reject links/reparse points and any path outside this exact copy. For meaningful deletion evidence, place disposable sentinel files in these copy-only targets using edit tools before clean. Record their paths. The running interpreter below lives in the preserved primary .venv, outside every copy clean target; no global bobp is needed.

```powershell
& 'C:/Users/drusi/VSCode_Projects/BobProtocol/.venv/Scripts/python.exe' -m bobp.cli make clean
Copy-Item -LiteralPath './build/build.out' -Destination '../evidence/01-clean.out'
& 'C:/Users/drusi/VSCode_Projects/BobProtocol/.venv/Scripts/python.exe' -m bobp.cli make install
Copy-Item -LiteralPath './build/build.out' -Destination '../evidence/02-install.out'
```

Before install verify uv/gitleaks still exist so `deps` cannot take a global bootstrap branch. Use a process-scoped `UV_CACHE_DIR` beneath the evidence sibling to keep dependency cache writes local. Inspect clean postconditions before install; report Windows log residue explicitly. Assert subsequent `bobp.__file__` and `sys.prefix` resolve to this copy and its new .venv.

```powershell
$env:BOBP_PROMPTFOO='C:/Users/drusi/VSCode_Projects/BobProtocol/build/eval-runtime/node_modules/.bin/promptfoo.cmd'
$env:BOBP_NODE='C:/Program Files/nodejs/node.exe'
& './.venv/Scripts/bobp.exe' make test
Copy-Item -LiteralPath './build/build.out' -Destination '../evidence/03-test.out'
& './.venv/Scripts/bobp.exe' make build
Copy-Item -LiteralPath './build/build.out' -Destination '../evidence/04-build.out'
$env:BOBP_BENCHMARK_DISTRIBUTIONS='C:/Users/drusi/VSCode_Projects/BobProtocol/build/eval-conformance/source/dist'
& './.venv/Scripts/bobp.exe' make test-q 'ARGS=-k benchmark_distribution_assets'
Copy-Item -LiteralPath './build/build.out' -Destination '../evidence/05-distribution.out'
```

Save and restore preexisting environment overrides around execution. Clear inherited paid/live opt-in flags and credentials in the gate process without printing values. The existing external Promptfoo runtime is reused deliberately; this is a clean Python/source rebuild, not a new npm installation or clean-machine proof. Inspect reported actual-Promptfoo cases and Linux skips independently of total suite success. No candidate execution on Windows.

No `.git` is copied: git-aware secrets scanning inside this nested copy would reach parent history and is not an independent copy gate. Reuse final Switch scan evidence only when it covers the identical manifests/source; ask the conductor for a separately serialized root scan if changed coverage requires it. Do not manufacture a git history or run a no-git substitute. Mermaid lint is applicable only if diagram changes need fresh validation, with explicit Node/npm paths; coordinate with Oracle rather than rerunning unchanged checks.

Finally compare source inventory against final application/build inputs (ignore expected copy CHAT/runtime changes), verify original root build output and .venv unchanged, record artifacts and limitations, and update SDLC delivered behavior. Return to conductor; EVAL-12 remains another persona's boundary.
