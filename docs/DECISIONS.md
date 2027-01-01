# Architectural Decisions

Canonical decision log for `bob_protocol`. Each entry records context, decision drivers, evaluated alternatives, rationale, and acknowledged trade-offs.

---

# ADR-IEVAL-1: Adopt `inspect-ai` as optional `bobp[evals]` extra and delete Promptfoo/Node wrapper

*   **Status**: Superseded (2026-12-20) by **ADR-ECLI-1** (and **ADR-ECLI-3** for harness execution) — deletion of Promptfoo/Node wrapper remains in force
*   **Deciders**: Morpheus, Cypher, Smith, Switch (user-approved Sprint `INSPECT_EVAL` architecture)
*   **Date**: 2026-12-20
*   **Consulted**: Tank (build/manifest/lockfile), Trin (QA/offline scenarios)
*   **Related**: `docs/sprints/ARCH_INSPECT_EVAL.md`, `docs/sprints/USER_STORIES_INSPECT_EVAL.md` (`STORY-IEVAL-1`..`6`), `agents/smith/INSPECT_EVAL-gate2-review.md`, `agents/switch/reviews/2026-12-20-inspect-eval-design.md`

---

## 1. Context and Problem Statement

The legacy benchmark runner wrapped Promptfoo through a Python-to-Node-to-Python bridge carrying a 9,674-line `package-lock.json` and 503 LOC of glue code while Promptfoo executed zero prompts, models, or parallelism itself. The project needed a lightweight, Python-only evaluation harness with offline verification, standard logs, and a minimal core install.

## 2. Decision Drivers

* Keep core `[project].dependencies` at `Jinja2>=3.1` only.
* Eliminate Node.js/npm/Promptfoo from evaluations (leaving dev-only `tools/mermaid_validate/` untouched).
* Support offline verification via `mockllm/model` with zero paid API calls and strict `--allow-paid` gating for live models.
* Provide built-in matrix execution (`eval_set`, `epochs=N`), token/time tracking, `.eval` logs, and local transcript viewing (`inspect view`).

## 3. Considered Options

| Option | Benefits | Costs / risks | Reason selected or rejected |
|---|---|---|---|
| **Adopt `inspect-ai` as optional `bobp[evals]` extra; delete Promptfoo/Node wrapper** | Native `eval_set`, `epochs=N`, `mockllm/model`, `.eval` logs, and `inspect view`; deletes 9,674-line npm lockfile and Node runtime requirement; keeps core at `Jinja2>=3.1` only | Adds optional Python dependency (`inspect-ai` + transitives) | **Selected** — best satisfies all drivers with one Python runner |
| Keep Promptfoo as an optional adapter | Preserves legacy Promptfoo config/logs | Retains second runtime (Node/npm), lockfile churn, and wrapper complexity | Rejected — unneeded second runtime |

## 4. Decision Outcome & Justification

* **Chosen Option:** **Adopt `inspect-ai` as optional `bobp[evals]` extra and delete Promptfoo/Node wrapper**
* **Justification:** Removes the Promptfoo/Node sandwich and gives native evaluation primitives (`eval_set`, `epochs=N`, `mockllm/model`, `.eval` logs, `inspect view`) while keeping core `bobp` at `Jinja2>=3.1` only. `bobp/tools/persona_eval_assets/` and `tools/eval_runtime.py` are deleted with no `bobp persona-eval` alias or shim.

### Consequences
- **Expected benefit:** Python-only evaluation workflow, zero Node/npm prerequisite for evals, cleaner security scanning (`pip-audit --extra dev --extra evals`), and standard `.eval` logs inspectable on loopback `127.0.0.1` via `inspect view`.
- **Costs or risks:** `bobp[evals]` pulls `inspect-ai` and its transitive Python wheels when opted in (never auto-installed at runtime); future `inspect-ai` API changes are tracked under `ADR-IEVAL-5`.

---

# ADR-IEVAL-2: Replace flat `bobp/tools/persona_eval*.py` with strict-DAG `bobp/eval/` package

*   **Status**: Partially Superseded (2026-12-20) by **ADR-ECLI-1**, **ADR-ECLI-2**, and **ADR-ECLI-4** — strict-DAG `bobp/eval/` package layout and deletion of `persona_eval*.py` remain in force; `workflow.py` and `snapshot.py` are replaced by `workspace.py`, with 5 micro-helpers relocated into `checks.py`
*   **Deciders**: Morpheus, Smith, Switch
*   **Date**: 2026-12-20
*   **Consulted**: Neo, Trin
*   **Related**: `docs/sprints/ARCH_INSPECT_EVAL.md` §3, `agents/morpheus/IEVAL-2.1-review.md`

---

## 1. Context and Problem Statement

Seven flat `bobp/tools/persona_eval*.py` modules (plus `persona_eval_jev.py`) mixed CLI, snapshotting, workflow, execution, SAST, and workspace logic alongside 30+ unrelated tool modules, with circular/lazy self-imports and duplicated `safe_*` filesystem helpers.

## 2. Decision Drivers

* Enforce a strict, acyclic dependency DAG with zero imports back into `__init__.py`.
* Keep `inspect_ai` strictly lazy-imported so `bobp eval --help`, `setup`, and `snapshot` work without `bobp[evals]`.
* Reuse existing safety helpers in `bobp/tools/_common.py` and `bobp/tools/_tools.py` instead of duplicating `safe_*` logic.
* Co-locate task definitions (`tasks/interval_merge.json`) with evaluation code.

## 3. Considered Options

| Option | Benefits | Costs / risks | Reason selected or rejected |
|---|---|---|---|
| **New strict-DAG `bobp/eval/` package (`__init__`, `snapshot`, `checks`, `workflow`, `report`, `tasks/interval_merge.json`)** | Clear boundaries, zero circular imports, co-located task data, drops empty `persona-eval` shell with no shim | Requires updating `bobp/cli.py`, `pyproject.toml`, `MANIFEST.in`, `Makefile`, and docs | **Selected** — cleanly isolates evaluation code and helpers |
| Continue flat `bobp/tools/persona_eval*.py` prefix convention | Zero package layout change | Keeps flat clutter in `bobp/tools/`, circular/lazy self-imports, and legacy compatibility burden | Rejected — prolongs coupling and helper duplication |

## 4. Decision Outcome & Justification

* **Chosen Option:** **New strict-DAG `bobp/eval/` package**
* **Justification:** Eliminates circular imports, co-locates `tasks/interval_merge.json`, reuses `bobp/tools/_common.py` and `bobp/tools/_tools.py`, and deletes legacy `persona_eval*` modules cleanly (16,463 lines deleted across 57 files in Phase 1).

### Consequences
- **Expected benefit:** Acyclic, readable, lazily imported package (`1,888 LOC` actual vs. `~585` initial estimate — documented candidly in `agents/morpheus/IEVAL-2.1-review.md`).
- **Costs or risks:** Minor non-`safe_*` helper duplication (`M3`: `_reject_dups`, `validate_path_chain` helper, `MOCK_MODEL`) and `report.py -> snapshot.py` edge (still acyclic) deferred to a future hygiene pass; `bobp persona-eval` is a hard break (exits `1` listing `eval`).

---

# ADR-IEVAL-3: Plain `python -I -S` subprocess correctness runner (no container/tamper ceremony)

*   **Status**: Accepted — carried forward and reaffirmed (2026-12-20) by **ADR-ECLI-4** (`dir=tmp_dir` scratch containment resolved)
*   **Deciders**: Morpheus, Switch, User
*   **Date**: 2026-12-20
*   **Consulted**: Tank, Trin
*   **Related**: `docs/sprints/ARCH_INSPECT_EVAL.md` §4 & §6, `docs/LESSONS.md` (2026-12-19 EVAL lesson)

---

## 1. Context and Problem Statement

The legacy benchmark gated candidate `merge_intervals` execution on Linux bubblewrap (`bwrap`), `/usr/lib` hashing, `RLIMIT_NPROC`, and `builtins`/`json` tamper nonces. WSL/Docker namespace creation failed with `EPERM`, blocking genuine Linux verification while leaving Windows unable to execute candidates at all.

## 2. Decision Drivers

* Cross-platform execution on Linux, macOS, and Windows without WSL/Docker/`bwrap` prerequisites.
* Match the actual local maintainer benchmark threat model (not hostile-code sandboxing).
* Enforce deterministic resource and environment hygiene on candidate subprocesses.

## 3. Considered Options

| Option | Benefits | Costs / risks | Reason selected or rejected |
|---|---|---|---|
| **Plain `python -I -S` subprocess with clean env, 5 s timeout, 64 KiB cap, process-group kill / `.kill()`** | Works identically on Linux, macOS, and Windows; deletes container/tamper ceremony and `probe-eval-linux` | Not a hostile-code OS sandbox | **Selected** — matches local benchmark threat model and unblocks cross-platform verification |
| Containerize candidate checks (`bwrap` / Docker) | Stronger OS-level namespace isolation | Blocked by WSL/Docker namespace `EPERM`; irrelevant to local dev benchmarks; excludes native Windows execution | Rejected — disproportionate complexity and unresolvable host blocker |

## 4. Decision Outcome & Justification

* **Chosen Option:** **Plain `python -I -S` subprocess correctness runner**
* **Justification:** Runs candidate `solution.py` in `python -I -S` with stripped environment (`SYSTEMROOT`/`WINDIR` only on Windows; empty on POSIX), file-backed bounded stdout/stderr (`64 KiB`), configurable timeout (default `5 s`), and guaranteed kill/cleanup (`os.killpg` on POSIX, `.kill()` on Windows).

### Consequences
- **Expected benefit:** Uniform cross-platform correctness checks (`PASS`/`FAIL`/`ERROR`) with zero `bwrap`/WSL dependency; removes legacy `EVAL-L` `bwrap` blocker for the new runner.
- **Costs or risks:** Must be documented explicitly as a **local benchmark harness**, never a hostile-code sandbox. Minor hygiene note `N1`/`M7` (`tempfile.TemporaryFile()` omitting `dir=tmp_dir` in `bobp/eval/checks.py:305`) deferred as non-blocking.

---

# ADR-IEVAL-4: Packaged `bobp/templates/` layout only for local-dir snapshots

*   **Status**: Superseded (2026-12-20) by **ADR-ECLI-2** — 22-file `snapshot.py` replaced by real `build/eval/<run>/` install via `bobp install .`
*   **Deciders**: Morpheus, Smith
*   **Date**: 2026-12-20
*   **Consulted**: Switch, Trin
*   **Related**: `docs/sprints/ARCH_INSPECT_EVAL.md` §5, `agents/smith/INSPECT_EVAL-gate1-review.md`

---

## 1. Context and Problem Statement

Bob Protocol stores authoritative source templates under `bobp/templates/` (`.txt` skill mirrors, `PERSONA.md`), while `bobp update` compiles installed copies into `.agents/skills/` and `.claude/agents/`. Accepting both layouts in snapshots would make template comparisons ambiguous.

## 2. Decision Drivers

* Keep Git revision snapshots (`--rev`) and local-directory snapshots (`--dir`) structurally identical.
* Avoid conflating template edits with `bobp update` installation/compilation behavior.
* Fail closed with exact missing relative paths when a directory does not match.

## 3. Considered Options

| Option | Benefits | Costs / risks | Reason selected or rejected |
|---|---|---|---|
| **Packaged `bobp/templates/` layout only (exact 22-file allowlist)** | Identical schema and digests across `--rev` and `--dir`; clear error listing missing relative path(s) | Installed `.agents/`/`.claude/` directories are rejected | **Selected** — guarantees apples-to-apples comparisons |
| Accept installed `.agents/`/`.claude/` layouts too | Convenient for downstream user repos | Conflates raw templates with compiled output; doubles allowlist/validation surface | Rejected — breaks comparability |

## 4. Decision Outcome & Justification

* **Chosen Option:** **Packaged `bobp/templates/` layout only**
* **Justification:** Both Git revisions and local directory snapshots enforce the same 22 UTF-8 regular-file allowlist (each ≤ 128 KiB), validated via `bobp/tools/_common.py` safe-read helpers.

### Consequences
- **Expected benefit:** Deterministic, tamper-evident snapshot digests across Git commits and local checkouts.
- **Costs or risks:** Callers pointing `--dir` at an installed project root fail closed with exit `2` naming the missing `bobp/templates/...` paths. *(Pre-live note `M5`: `_build_stage_prompt()` must inject the frozen 22-file contents before any `--allow-paid` comparative revision benchmark.)*

---

# ADR-IEVAL-5: Unpinned `evals = ["inspect-ai"]` with committed `uv.lock`

*   **Status**: Superseded (2026-12-20) by **ADR-ECLI-1** — `evals = ["inspect-ai"]` optional extra removed (`uv.lock` trimmed 89 -> 11 packages; core `Jinja2>=3.1` and dev `pytest`/`build` only)
*   **Deciders**: Morpheus, Tank, User
*   **Date**: 2026-12-20
*   **Consulted**: Switch
*   **Related**: `docs/sprints/ARCH_INSPECT_EVAL.md` §7, `docs/SDLC.md` §1 & §10, `agents/tank/IEVAL-2.2-sdlc-check.md`

---

## 1. Context and Problem Statement

`inspect-ai` releases frequently, and the repository follows a latest-by-default dependency policy (`[tool.uv] resolution = "highest"`, minimum floors only where required). Pinning an upper bound in `pyproject.toml` would create drift and manual bump churn.

## 2. Decision Drivers

* Follow repository latest-by-default dependency policy (`docs/SDLC.md` §1).
* Keep developer and conformance environments reproducible via committed `uv.lock`.
* Ensure core `install`/`test`/`build` targets do not silently uninstall optional `bobp[evals]`.

## 3. Considered Options

| Option | Benefits | Costs / risks | Reason selected or rejected |
|---|---|---|---|
| **Unpinned `evals = ["inspect-ai"]` with committed `uv.lock`** | Matches repo policy; `pip install 'bobp[evals]'` receives latest compatible wheels; `uv.lock` locks `inspect-ai==0.3.298` (89 packages, 0 sdist-only) | Future `inspect-ai` releases could alter `eval_set`/`mockllm`/log APIs | **Selected** — matches explicit owner policy |
| Upper-bound version pinning (e.g., `inspect-ai<0.4`) | Reduces surprise breakage on fresh installs | Causes drift, blocks bugfixes, and adds manual bump churn | Rejected — conflicts with latest-by-default policy |

## 4. Decision Outcome & Justification

* **Chosen Option:** **Unpinned `evals = ["inspect-ai"]` with committed `uv.lock`**
* **Justification:** Verified `inspect-ai==0.3.298` resolves 100% binary wheels on Python 3.15 (`89` locked packages, `0` sdist-only). `Makefile` `install` uses `uv sync --python 3.15 --managed-python --inexact --extra dev` (preserving installed optional extras without restoring `--locked`, per explicit 2026-12-20 user policy).

### Consequences
- **Expected benefit:** Zero pin-maintenance churn while preserving reproducible `uv.lock` snapshots and `pip-audit --extra dev --extra evals` coverage.
- **Costs or risks:** Upstream `inspect-ai` API drift is mitigated by concise offline tests in `tests/test_eval_workflow.py` and `tests/test_eval_cli.py`, and explicit loopback checks in `report.py`.

---

# ADR-IEVAL-6: Single-pass checks & `.eval` logs as source of truth

*   **Status**: Superseded (2026-12-20) by **ADR-ECLI-3** and **ADR-ECLI-4** — `.eval` ZIP logs and `inspect view` replaced by `eval_logs/{eval_meta.json,run_meta.json,score.json}` (`schema_version: 1`) with honest `N/A`/`null` metrics
*   **Deciders**: Morpheus, Smith
*   **Date**: 2026-12-20
*   **Consulted**: Neo, Trin
*   **Related**: `docs/sprints/ARCH_INSPECT_EVAL.md` §4–§5

---

## 1. Context and Problem Statement

The legacy Promptfoo wrapper duplicated hashes, re-scanned candidate source multiple times, and maintained a separate parallel JSON experiment schema alongside Promptfoo reports.

## 2. Decision Drivers

* Eliminate redundant hashing/scanning inside the 15-stage workflow.
* Maintain one durable log format inspectable by both CLI summaries and `inspect view`.
* Preserve honest `N/A`/`null` metrics without fabricating `0`, `100`, or `PASS`.

## 3. Considered Options

| Option | Benefits | Costs / risks | Reason selected or rejected |
|---|---|---|---|
| **Single-pass AST scan per source hash & `.eval` logs as sole source of truth** | One log format powers both `bobp eval report` and `inspect view`; AST scanner runs once per unique candidate hash; zero sync bugs between parallel formats | `report.py` depends on `inspect-ai` log reader schema (`bobp[evals]` required for `report`) | **Selected** — simpler, faster, and strictly honest |
| Maintain parallel wrapper JSON experiment logs | `report` could run without `bobp[evals]` | Duplicates truth, risks format drift, and complicates retention | Rejected — redundant state |

## 4. Decision Outcome & Justification

* **Chosen Option:** **Single-pass checks & `.eval` logs as source of truth**
* **Justification:** Inside the solver, `checks.scan_source()` is cached by candidate source SHA-256 so unchanged code is never re-scanned. `report.py` reads `.eval` ZIP/JSON logs directly (verified zero `pickle` in `inspect_ai.log._recorders.eval`), formats `N/A` / `null` and `SYNTHETIC` tags honestly, and optionally exports `--json-out` (`schema_version: 1`).

### Consequences
- **Expected benefit:** Eliminates redundant work and guarantees CLI reports match `inspect view` transcripts.
- **Costs or risks:** `bobp eval report` requires `bobp[evals]` installed (exits `1` with install instructions otherwise).

---

# ADR-ECLI-1: Drop `inspect-ai` and `bobp[evals]` for zero-extra CLI harness runner

*   **Status**: Accepted
*   **Deciders**: Morpheus, Tank, User (Sprint `EVAL_CLI` pivot)
*   **Date**: 2026-12-20
*   **Consulted**: Neo, Trin, Switch
*   **Supersedes**: `ADR-IEVAL-1`, `ADR-IEVAL-5`, and `workflow.py` scope of `ADR-IEVAL-2`
*   **Related**: `docs/sprints/ARCH_EVAL_CLI.md` §7–§8, `docs/sprints/ARCH_INSPECT_EVAL.md` (superseded banner), `docs/SDLC.md` §§1–3, `pyproject.toml`, `uv.lock`

---

## 1. Context and Problem Statement

`inspect-ai` (`bobp[evals]`) pulled 78 transitive packages into `uv.lock` (89 total), required an API-key billing model incompatible with personal CLI subscriptions, and executed a synthetic 15-stage loop (`workflow.py`) that did not match how developers actually use `bobp` inside Claude Code, Codex CLI, or Gemini CLI.

## 2. Decision Drivers

* Restore zero optional extras in `pyproject.toml` (core `Jinja2>=3.1`, dev `pytest` and `build` only).
* Eliminate synthetic `mockllm/model` / `--allow-paid` billing complexity.
* Maintain a single minimal evaluation runner rather than two competing adapters.

## 3. Considered Options

| Option | Benefits | Costs / risks | Reason selected or rejected |
|---|---|---|---|
| **Drop `inspect-ai` and `bobp[evals]` completely** | Zero optional extras (`uv.lock` 89 -> 11 packages); deletes `workflow.py`; one small stdlib-only runner | Loses `.eval` zip viewer (`inspect view`) and built-in `eval_set` matrix orchestration | **Selected** — matches actual subscription CLI usage and KISS mandate |
| Keep `inspect-ai` as an optional adapter alongside CLI harnesses | Retains `inspect view` and `mockllm/model` | Maintains two runners, 78 extra locked packages, and API-key billing surface | Rejected — unnecessary dual-runner complexity |

## 4. Decision Outcome & Justification

* **Chosen Option:** **Drop `inspect-ai` and `bobp[evals]` completely**
* **Justification:** Removed `evals = ["inspect-ai"]` from `pyproject.toml`, dropped `--extra evals` from `Makefile` (`eval-setup`, `eval`, `security-scan-python`), trimmed `uv.lock` from 89 to 11 packages, deleted `bobp/eval/workflow.py`, and kept Promptfoo/Node deleted (`ADR-IEVAL-1` Promptfoo retirement remains in force).

### Consequences
- **Expected benefit:** Core install stays `Jinja2>=3.1` only; `bobp eval setup|prepare|run|score|report` runs with zero extra packages and zero runtime installs.
- **Costs or risks:** `bobp eval demo` and `bobp eval snapshot` are removed with no backward-compatibility shim; multi-run matrices are invoked via repeated `prepare`/`run`/`score` steps and aggregated with `report --dir`.

---

# ADR-ECLI-2: Real `build/eval/<run>/` install (`bobp install .`) replaces 22-file `snapshot.py`

*   **Status**: Accepted
*   **Deciders**: Morpheus, User
*   **Date**: 2026-12-20
*   **Consulted**: Tank, Neo
*   **Supersedes**: `ADR-IEVAL-4` and `snapshot.py` scope of `ADR-IEVAL-2`
*   **Related**: `docs/sprints/ARCH_EVAL_CLI.md` §1, §3–§4, §8; `bobp/eval/workspace.py`

---

## 1. Context and Problem Statement

`bobp/eval/snapshot.py` extracted a fixed 22-file allowlist from raw `bobp/templates/` into a synthetic prompt, which bypassed `bobp install .` compilation, subagent generation, hooks, root rule files, and real CLI tool execution.

## 2. Decision Drivers

* Exercise the actual installed product (`bobp install .`) inside an isolated workspace.
* Support evaluating either a local checkout (`--source`) or a Git revision (`--rev`, exported via `git archive`).
* Keep all eval workspaces, scratch files, and logs under project-local `build/eval/`, never `/tmp`.

## 3. Considered Options

| Option | Benefits | Costs / risks | Reason selected or rejected |
|---|---|---|---|
| **Provision isolated `build/eval/<run>/` with `.venv`, install `bobp`, and run `bobp install .`** | Tests compiled subagents, skills, rules, hooks, and CLI directly; replaces 22-file allowlist drift | Workspace creation installs `bobp` into an isolated `.venv` (slightly slower than raw file copy) | **Selected** — evaluates the real packaged product end to end |
| Retain `snapshot.py` as a second prompt-only mode | Fast raw-template diffing | Dead complexity and divergence from real installed behavior | Rejected — second mode adds maintenance burden without testing installs |

## 4. Decision Outcome & Justification

* **Chosen Option:** **Real `build/eval/<run>/` install (`bobp install .`)**
* **Justification:** `bobp eval prepare --dir PATH` (default `build/eval/<run-id>`) creates an isolated `.venv` (`uv venv` with `python -m venv` fallback), installs `bobp` from `--source` (default repo root) or `--rev` (`git archive` export with isolated Git config), runs `<venv_bobp> install .` (`shell=False`), and writes `eval_logs/eval_meta.json` (`schema_version: 1`). `bobp/eval/snapshot.py` is deleted after relocating its 5 micro-helpers (`EvalError`, `sha256_text`, `canonical_json`, `load_json_strict`, `validate_path_chain`) into `bobp/eval/checks.py`.

### Consequences
- **Expected benefit:** Evaluations test the exact installed protocol experience, not template slices.
- **Costs or risks:** Offline `prepare` against a clean `.venv` depends on cached build dependencies (`setuptools`) or `--no-build-isolation` where applicable.

---

# ADR-ECLI-3: Real subscription CLIs (`claude`/`codex`/`gemini`) via `shell=False`, no API-key injection

*   **Status**: Accepted
*   **Deciders**: Morpheus, User
*   **Date**: 2026-12-20
*   **Consulted**: Neo, Switch, Trin
*   **Supersedes**: `mockllm/model` / `--allow-paid` and `.eval` execution parts of `ADR-IEVAL-1` and `ADR-IEVAL-6`
*   **Related**: `docs/sprints/ARCH_EVAL_CLI.md` §2, §4–§6, §8; `bobp/eval/workspace.py`

---

## 1. Context and Problem Statement

Developers run `bobp` through authenticated personal CLI subscriptions (`claude`, `codex`, `gemini`), not raw SDK API-key calls. Automated tests still need deterministic, offline verification with zero paid LLM calls.

## 2. Decision Drivers

* Invoke real headless CLI harnesses using existing local subscription logins.
* Delegate authentication to the local CLI. Bobp has no separate credential-management interface.
* Guarantee safe process execution (`shell=False`, list argv, prompt via stdin to avoid OS argv length limits) and deterministic offline testability.

## 3. Considered Options

| Option | Benefits | Costs / risks | Reason selected or rejected |
|---|---|---|---|
| **Direct headless CLI invocation (`--harness claude|codex|gemini`) plus `--cmd JSON_ARGV` and `--dry-run`** | Works with personal subscription logins; CLI-managed authentication; full offline testing via `--dry-run` and `--cmd` stubs | CLI JSON output schemas may evolve across upstream releases | **Selected** — matches user workflow and stays offline-testable |
| API-key SDK wrappers | Structured token/usage response objects | Incompatible with personal CLI subscriptions; forces credential management and billing guards | Rejected — wrong auth/billing model |

## 4. Decision Outcome & Justification

* **Chosen Option:** **Direct headless CLI invocation via `shell=False` with stdin prompts, `--cmd`, and `--dry-run`**
* **Justification:** `bobp eval run --workspace PATH` invokes `claude`, `codex`, or `gemini` (or an explicit `--cmd JSON_ARGV` override for offline stubs) with `shell=False`, `cwd=workspace`, and prompt delivered over stdin (avoiding Windows command-line length limits). Permission/sandbox/approval modes (`--permission-mode`, `--sandbox`, `--approval-mode`) and `--model` / `--timeout` (default `600 s`) are explicit flags. Outputs are written to `eval_logs/{stdout.log,stderr.log,run_meta.json}` (`schema_version: 1`) even on timeout or non-zero exit.

### Consequences
- **Expected benefit:** Use the authenticated local CLI, observe its behavior, and fast offline tests using `--dry-run` and `--cmd` stub scripts.
- **Costs or risks:** Upstream CLI flags/JSON outputs can drift; mitigated by isolating `build_harness_argv()` in `bobp/eval/workspace.py` and treating unparseable tokens as `None`/`N/A`. Harnesses run with normal user trust inside `build/eval/<run>/`. They inherit exported credentials, and the runner records the prompt, command arguments, and raw stdout/stderr.

---

# ADR-ECLI-4: Reuse `checks.py` unchanged + honest `N/A`/`null` metrics

*   **Status**: Accepted
*   **Deciders**: Morpheus, User
*   **Date**: 2026-12-20
*   **Consulted**: Neo, Trin, Switch
*   **Supersedes**: `.eval` log reading / `inspect view` coupling of `ADR-IEVAL-6` (reaffirms `ADR-IEVAL-3`)
*   **Related**: `docs/sprints/ARCH_EVAL_CLI.md` §1, §3–§5, §8; `bobp/eval/checks.py`, `bobp/eval/report.py`

---

## 1. Context and Problem Statement

`bobp/eval/checks.py` already implements a reviewed, hardened 30-case `merge_intervals` correctness runner (`python -I -S`, stripped env, `dir=tmp_dir` scratch containment, 64 KiB output cap, 5 s timeout, process-group kill / `.kill()`) and the narrow 4-rule `python-ast-v1` AST scan. Removing `inspect-ai` removed `.eval` ZIP logs, requiring a plain JSON scoring and aggregation path without rewriting or weakening candidate checks.

## 2. Decision Drivers

* Reuse `bobp/eval/checks.py` behavior unchanged without creating a tiny extra helper module.
* Keep metrics strictly honest: unknown or unparsed values remain `None` (`null` in JSON, `N/A` in table).
* Aggregate scores across one or many workspaces cleanly with zero external dependencies.

## 3. Considered Options

| Option | Benefits | Costs / risks | Reason selected or rejected |
|---|---|---|---|
| **Reuse `checks.py` unchanged (relocating 5 `snapshot.py` micro-helpers) + `eval_logs/score.json` (`schema_version: 1`)** | Preserves hardened `-I -S` runner and AST scanner; keeps `bobp/eval/` at 4 strictly acyclic modules; honest `N/A`/`null` reporting | No graphical transcript viewer (`inspect view` retired) | **Selected** — minimal, accurate, and preserves prior security review |
| Rewrite scorer from scratch or estimate missing token counts | Fresh design or fuller-looking tables | Wastes reviewed code and fabricates inaccurate metrics | Rejected — violates KISS and honesty invariants |

## 4. Decision Outcome & Justification

* **Chosen Option:** **Reuse `checks.py` unchanged + `score.json` honest reporting**
* **Justification:** Relocated `EvalError` (renamed from `SnapshotError`), `sha256_text`, `canonical_json`, `load_json_strict`, and `validate_path_chain` into `bobp/eval/checks.py`. `bobp eval score --workspace PATH [--solution PATH] [--timeout TIMEOUT]` runs `checks.py` on `solution.py`, collects on-disk `agents/CHAT.md` message count, `task.md`/`agents/tasks/` counts, and `eval_logs/run_meta.json` timing/exit/token fields, and writes `eval_logs/score.json` (`schema_version: 1`). `bobp eval report --dir DIR [--json-out FILE]` aggregates `score.json` files into an aligned terminal table (displaying `N/A` for `None`) and optional JSON file.

### Consequences
- **Expected benefit:** Strictly acyclic 4-module package (`__init__.py`, `workspace.py`, `checks.py`, `report.py` + `tasks/interval_merge.json`) with zero fabricated metrics and preserved `-I -S` scoring isolation.
- **Costs or risks:** Token counts stay `None`/`N/A` whenever a CLI emits plain text or an unrecognized JSON format.
