# Eval Code Architecture Audit

- **Author:** Morpheus (Tech Lead / Architect)
- **Date:** 2026-12-20
- **Type:** Read-only architecture review (no code, test, Makefile, or board edits)
- **Trigger:** User asked directly: *"What is the design? What's the architecture? And why is there just a giant list of files in one directory?"*

> **Plain verdict:** You're right — it *is* a mess. What remains after today's cleanup (`-3,748 / +336` lines uncommitted) is a **1,749-line, 7-module Python benchmark + 161 lines of assets + a 9,674-line `package-lock.json`**, flatly bolted onto a repo layout that wasn't meant for multi-module subsystems, wrapped in a **Python → Node (Promptfoo) → Python → Python** sandwich that re-hashes and re-validates the same files 3 times. I co-authored the original design (`docs/sprints/ARCH_EVAL_ENHANCEMENTS.md`), so I'm not defending it — here's exactly what it is, how it got here, and what it should become.

---

## 1. What the current design & architecture actually is

There is only one feature left: a **fixed-workflow API benchmark** (`interval-merge-v1`). It takes a snapshot of the 10 personas + skills + `AGENTS.md` + `bob-protocol`, runs a hard-coded 15-stage loop against Anthropic's Messages API (or `MockTransport` offline), saves the Python code Neo outputs to `revision-N/solution.py`, runs two local checks on it (a subprocess test runner for `merge_intervals` and a 4-rule AST scanner), and writes a JSON/Markdown report.

**Runtime dataflow today:**

```text
bobp persona-eval --benchmark run --experiment <dir> --adapter offline|anthropic
  └─ persona_eval.py (81 lines)              [CLI parser + dead trampoline]
       └─ persona_eval_execution.py:benchmark_action() / run_experiment()
            └─ persona_eval._execute_promptfoo()     <-- bounces BACK into execution!
                 └─ persona_eval_execution.py:execute() (503 lines)
                      └─ Node subprocess: promptfoo eval --config promptfooconfig.json
                           ├─ Python subprocess: persona_eval_assets/workflow_provider.py (8 lines)
                           │    └─ persona_eval_execution.py:provider_call()
                           │         └─ persona_eval_workflow.py:collect() (416 lines)
                           │              ├─ 15× HTTP POST (or MockTransport) [+ up to 2 repair loops]
                           │              ├─ persona_eval_correctness.py:check_candidate() (177 lines)
                           │              │    └─ Python subprocess (-I -S): benchmark_driver.py (114 lines)
                           │              │         └─ imports candidate.py (merge_intervals)
                           │              └─ persona_eval_sast.py:scan_source() (74 lines AST scan)
                           └─ Python subprocess: persona_eval_assets/benchmark_assertion.py (6 lines)
                                └─ persona_eval_execution.py:assert_result()
                                     └─ inspect_evidence()   <-- re-reads, re-hashes, re-runs SAST (#2)
            └─ persona_eval_workspace.py:write_benchmark_matrix() (136 lines)
                 └─ execution.inspect_evidence()             <-- re-reads, re-hashes, re-runs SAST (#3)
```

Notice what **Promptfoo** is actually doing in the middle of this: it spawns a single-test eval with `maxConcurrency: 1`, hands an opaque `config` dict to an 8-line Python shim (`workflow_provider.py`) that runs the *entire* 15-call benchmark in synchronous Python, gets back `{"run_id", "evidence_sha256"}`, hands that string to a 6-line Python shim (`benchmark_assertion.py`) that calls back into the exact same Python module to re-check the files, and writes a JSON wrapper that `persona_eval_workspace.py` unpacks. Promptfoo runs **no prompts, no models, no LLM assertions, and no parallelism**.

### Current module inventory (post-cleanup)

| File | Lines | Actual job |
|---|---:|---|
| `bobp/tools/persona_eval.py` | 81 | Argparse CLI + `--setup` text + dead `_execute_promptfoo()` trampoline + duplicate `find_project_root()` |
| `bobp/tools/persona_eval_benchmark.py` | 362 | Manifest validation, git/dir snapshots, SHA-256 fingerprinting, `prepare()`/`verify_experiment()`, **and** its own `safe_path`/`safe_read`/`safe_write`/`read_json` |
| `bobp/tools/persona_eval_execution.py` | 503 | Node/Promptfoo lookup, Windows Job Objects, output-budget poll loop, `provider_call`, `assert_result`, `inspect_evidence`, `run_experiment`, `benchmark_action` |
| `bobp/tools/persona_eval_workflow.py` | 416 | `STAGES`, `GOOD_SOURCE`, `MockTransport`, `anthropic_transport`, `collect()`, `validate_record()`, **and** a 2nd custom JSON parser (`_json`) |
| `bobp/tools/persona_eval_correctness.py` | 177 | `-I -S` subprocess runner for `merge_intervals`, unused `preflight()`, **and** a 3rd custom JSON parser (`parse_observation`) |
| `bobp/tools/persona_eval_sast.py` | 74 | 4-rule `ast.walk` scanner (`eval`/`exec`, `shell=True`/`os.system`, `pickle`/`yaml.load`, bare `except`) |
| `bobp/tools/persona_eval_workspace.py` | 136 | `iteration-N` directory allocator + `write_benchmark_matrix()` report builder |
| `persona_eval_assets/workflow_provider.py` | 8 | Promptfoo shim → `provider_call()` |
| `persona_eval_assets/benchmark_assertion.py` | 6 | Promptfoo shim → `assert_result()` |
| `persona_eval_assets/benchmark_driver.py` | 114 | Runs `candidate.py` in subprocess with closure-captured `builtins`/`json` tamper detection + custom JSON serializer |
| `persona_eval_assets/benchmark_cases.json` | 32 | 30 `merge_intervals` input/expected test cases |
| `persona_eval_assets/__init__.py` | 1 | Empty marker |
| `persona_eval_assets/package.json` | 18 | Pins Promptfoo **plus two unused agent SDKs** |
| `persona_eval_assets/package-lock.json` | **9,674** | 330 KB, **650 npm packages** (still includes the 2 unused SDKs) |

**Totals:** 1,749 lines of Python in `bobp/tools/` + 161 lines of assets + 9,692 lines of npm manifest/lock = **11,602 lines** (plus **1,207 lines** across 9 `tests/test_*benchmark*.py` files).

### Recent uncommitted cleanup (verified via `git diff --stat`)
Today's uncommitted simplification already deleted **3,748 lines** (added 336):
- Removed `persona_eval_jev.py` (332 lines), all 10 `bobp/templates/agents/*/evals/evals.json`, `tools/eval_runtime.py` (74 lines), 3 legacy test files (`test_persona_eval.py`, `test_persona_eval_runner.py`, `test_persona_eval_workspace.py`), and 2 SEC-025 test files.
- Replaced `bwrap`/`RLIMIT_NPROC`/`/usr/lib` hashing with plain `-I -S` subprocess execution in `persona_eval_correctness.py`.
- Slimmed `persona_eval.py` (`-1,066` lines) and `persona_eval_workspace.py` (`-282` lines).

So the legacy persona/Jev evaluator is **already gone** — which makes the remaining legacy scaffolding stand out even more starkly.

---

## 2. Why it's a giant flat list of files in `bobp/tools/`

`bobp/tools/` currently has **36 `.py` files** (29 non-eval + 7 `persona_eval*.py`), plus `trace_rules.json` and 2 subdirectories (`mermaid_render/`, `persona_eval_assets/`). Four root causes produced the pile-up:

1. **Flat repo convention + no subpackage policy.** Every CLI command in `bobp/cli.py` maps to a single file under `bobp/tools/` (e.g., `chat.py`, `doctor.py`, `merge.py`, `tasks.py`, plus `_*` helpers). When a multi-module feature arrived, it copied the prefix (`persona_eval_*.py`) into the flat directory instead of creating `bobp/eval/`.
2. **Bolted onto the dead legacy CLI (`EVAL-ADR-1`).** `docs/sprints/ARCH_EVAL_ENHANCEMENTS.md` mandated extending `persona_eval.py`, `_execute_promptfoo`, and `persona_eval_workspace.py` with "no second runner." Because we couldn't start clean, every new piece had to be squeezed alongside the old persona/Jev runner. Now the old runner is deleted, leaving the benchmark wearing its empty shell (`persona_eval_*` names, `skill` parameter in `workspace_dir()`, docstrings claiming *"legacy branch unchanged"*).
3. **Splitting by defensive/sprint phase rather than cohesion.** As tasks EVAL-2 → EVAL-10 landed one by one under tight gates, each concern became another flat file (`_benchmark`, `_execution`, `_workflow`, `_correctness`, `_sast`, `_workspace`) instead of cohesive modules inside a package.
4. **Circular imports patched with lazy imports.** The import graph is tangled across all 7 files:
   - `persona_eval.py` → lazily imports `persona_eval_execution`
   - `persona_eval_execution.py` → top-level imports `benchmark`, `workflow`, `correctness`, `sast`; lazily imports `persona_eval` (solely to call `_execute_promptfoo`, which bounces right back to `execution.execute`) and `persona_eval_workspace`
   - `persona_eval_workspace.py` → lazily imports `benchmark` and `execution` (and reaches through `execution.workflow._json`)
   - `persona_eval_benchmark.py` → top-level imports `workspace`
   - `workflow`, `correctness`, `sast` → all import `benchmark` (which mixes manifest logic with file I/O helpers)

   If `safe_read`/`read_json`/`digest` hadn't been dumped into `persona_eval_benchmark.py` while `benchmark` imported `workspace`, none of those lazy imports would have been needed.

---

## 3. What's still over-engineered (with exact evidence)

1. **Promptfoo wrapping synchronous Python in the middle.**
   `persona_eval_execution.py` is **503 lines** — the largest file in the subsystem — mostly to manage a Node/Promptfoo subprocess that executes a single Python function (`provider_call`). That forces:
   - `controlled_environment()` + `promptfoo_package()` + `runtime()` + `assertion_reference()` (Windows drive-colon workaround) + `--version` probe **twice** (once inside `runtime()` fallback, once in `_execute()`)
   - `windows_job()` (43 lines of `ctypes` Win32 Job Object boilerplate whose docstring still falsely says *"Candidates never execute on Windows"*)
   - `output_within_budget()` polling loop waking up every 50 ms to recursively `lstat` up to 4,096 files
   - Two tiny Promptfoo shims (`workflow_provider.py` 8 lines, `benchmark_assertion.py` 6 lines)
   - Plus `package.json` still pinning **unused** `@anthropic-ai/claude-agent-sdk` and `@openai/codex-sdk`, pulling **650 packages / 9,674 lines** into `package-lock.json`.

2. **Triple-duplicated JSON parsers and duplicated filesystem helpers.**
   - Strict JSON parsing (duplicate-key `object_pairs_hook`, reject `NaN`/`Inf`, depth/count caps) is implemented **3 separate times**: `persona_eval_benchmark.py:99-123` (`read_json`), `persona_eval_workflow.py:102-123` (`_json`), and `persona_eval_correctness.py:57-81` (`parse_observation`).
   - `persona_eval_benchmark.py:51-96` reimplements `safe_path`/`safe_read`/`safe_write`, even though `bobp/tools/_common.py` already provides `check_dir_chain`, `read_regular_strict`, `open_nofollow`, `write_text_safely`, and `find_project_root` (which `persona_eval.py:11-20` *also* duplicates).

3. **Triple-pass verification & repetitive fingerprinting.**
   - `inspect_evidence()` (and inside it `sast.scan_file()`, full call-record re-reads, and SHA-256 checks) runs **once in `assert_result()`** and **again in `write_benchmark_matrix()`** (after `collect()` already ran `sast.scan_source()` and `validate_record()`).
   - `fixed_fingerprints()` hashes 12 files (including the entire 330 KB `package-lock.json`, though not `package.json`) on prepare, run, `provider_call`, `assert_result`, and report.
   - `runtime_identity()` / `verify_live_runtime()` is re-checked in `run_experiment()`, `_execute()`, `provider_call()`, `collect()`, inside **every single one of the 15 HTTP calls**, and again in `check_candidate()`.

4. **One hard-coded task spread across 4 files.**
   `interval-merge-v1` lives simultaneously in:
   - `persona_eval_benchmark.py:29-38` (`TASK`, `TASK_BRIEF`)
   - `persona_eval_workflow.py:28-42, 66-68` (`GOOD_SOURCE`, faulty mock snippets)
   - `persona_eval_assets/benchmark_cases.json` (30 test cases)
   - `persona_eval_assets/benchmark_driver.py` (`outer_tuple`/`inner_tuple`/`outer_generator`, `module.merge_intervals`)

5. **Security-gate residue that outlived the threat model.**
   - `benchmark_driver.py` (114 lines) captures `builtins.__dict__` and `json.__dict__`, uses a 32-byte completion nonce, and hand-rolls a typed JSON encoder — ceremony built to survive hostile reflection inside `bwrap` (SEC-024/025), now running in a plain `-I -S` subprocess for `merge_intervals`.
   - `failure_details()` strips all exception messages down to `{category, stage, exception_class, errno}`, making debugging harder when there is no untrusted remote log viewer.
   - `validate_record()` (128 lines, `persona_eval_workflow.py:289-416`) re-verifies every internal invariant of `collect()`'s own output dict as if it came from an adversarial third-party importer.

6. **Leftover dead/orphaned artifacts after today's cleanup.**
   - `pyproject.toml` still lists `typesafe-sdk>=0.7.5` in runtime `dependencies`, though zero code imports it (only 2 doc templates mention it).
   - `package.json` still lists `@anthropic-ai/claude-agent-sdk` and `@openai/codex-sdk` (unused anywhere in `bobp/`).
   - `persona_eval.py:_execute_promptfoo()` is a pure trampoline called only by `persona_eval_execution.py:452` (and monkeypatched by one test).
   - `persona_eval_correctness.py:preflight()` is only called by `tests/test_persona_eval_benchmark.py:177`.
   - `docs/SDLC.md` and `agents/PROJECT.md` still describe Jev, 12 persona suites, `bwrap`, and `install-evals-local`.
   - `tests/` carries **9 separate benchmark test files** (1,207 lines) mirroring the fragmented module layout and internal mocks (e.g. `test_benchmark_a1_review.py` named after a review ticket).

---

## 4. Target architecture: Dramatically simpler

**First, ask the honest question:** *Does Promptfoo earn its keep here?*
- **Today: No.** We don't use Promptfoo's LLM providers, prompt templates, rubric graders, matrix UI, or concurrency. We pay Node >=22.22, a 9,674-line lockfile, 2 extra subprocess hops per run, and 503 lines of wrapper code just to pass a dict from Python to Python.
- **Keep Promptfoo only if** you explicitly plan to run native prompt/model matrices through Promptfoo again (e.g., comparing models via Promptfoo's built-in Anthropic/OpenAI providers, UI viewer, or JS assertions). If you do, keep **just `promptfoo`** (drop both unused SDKs) as a thin optional wrapper.
- **Otherwise (recommended):** drop Promptfoo from the benchmark runner entirely. Run `workflow.py` straight from Python, and write the report straight from Python. You immediately delete Node as a benchmark dependency, `package-lock.json` (9,674 lines), the 2 shim files, `controlled_environment()`, `windows_job()`, `promptfoo_package()`, `assertion_reference()`, and the output-budget polling loop.

### Proposed layout: `bobp/eval/` (~600 lines total, 5 small files)

```text
bobp/eval/
├── __init__.py      # CLI entry point (prepare / run / report / demo) — ~70 lines
├── snapshot.py      # Manifest validation, git/dir snapshot freeze, SHA-256 — ~140 lines
├── workflow.py      # 15-stage fixed workflow + Anthropic/Mock transports — ~160 lines
├── checks.py        # Subprocess correctness check (driver + cases) + AST SAST — ~140 lines
└── report.py        # Matrix grouping, nullable axes, JSON + Markdown output — ~90 lines
```

*(Plus `bobp/eval/cases/interval_merge.json` for the task brief + test cases together in one place — or inline if it stays a single task. Zero circular imports, strict DAG: `__init__ → snapshot, workflow, report`; `workflow → checks`; `checks → _common`; `report → snapshot`. Reuse `bobp/tools/_common.py` for safe reads/writes and `find_project_root`, and one tiny shared JSON loader.)*

*(If you also want to clean up the rest of `bobp/tools/` later, that's a separate question: grouping `bob_*.py` or `chat_*.py` would bring 36 flat files down to ~10 top-level entries, though don't mix that refactor with the eval simplification.)*

### Exact migration plan (low risk, incremental)

1. **Delete dead dependencies & residue first (tiny PR, zero behavior change):**
   - Remove `typesafe-sdk` from `pyproject.toml` (+ `uv lock`), and remove unused `@anthropic-ai/claude-agent-sdk` and `@openai/codex-sdk` from `package.json` (or remove `persona_eval_assets/package*.json` completely if dropping Promptfoo).
   - Delete `persona_eval._execute_promptfoo` trampoline and unused `correctness.preflight()`.
   - Update stale docs (`docs/SDLC.md`, `agents/PROJECT.md`, `bobp/templates/agents/skills/judge/SKILL.md.txt`).
2. **Collapse into `bobp/eval/`:**
   - Replace the 3 duplicate JSON parsers and duplicate `safe_*` helpers with `bobp/tools/_common.py` + one helper in `snapshot.py`.
   - Drop Promptfoo from the benchmark execution path (or, if keeping it for future model comparison, isolate it to a single ~60-line `promptfoo_runner.py` adapter instead of letting it own the control flow).
   - Run `sast` and `validate_record` **once** (at collection / report replay), not 3 times.
   - Co-locate `interval-merge-v1` (brief, mock source, cases, driver) in one place.
   - Simplify `bobp/cli.py` command mapping (`"persona-eval": "bobp.eval"` — or rename to `bobp eval` if breaking CLI is acceptable).
3. **Consolidate the 9 benchmark test files** (1,207 lines) into 2–3 behavior-focused files (`test_eval_workflow.py`, `test_eval_checks.py`, `test_eval_cli.py`), dropping review-ticket names like `test_benchmark_a1_review.py`.

### Decision needed from user before Neo touches anything
1. **Drop Promptfoo from the benchmark runner** (recommended — removes Node, 9,674-line lockfile, and ~500 lines of wrapper glue), or keep Promptfoo as a thin optional runner for future Promptfoo-native matrices?
2. **Keep CLI command name `bobp persona-eval`** for compatibility, or rename to `bobp eval`?
3. **Scope of security checks on `candidate.py`:** keep simple `-I -S` subprocess + timeout + parent-side expected values (recommended for local dev), and drop the `builtins`/`json` tamper snapshot + completion nonce ceremony?
