> **Superseded (2026-12-20):** This architecture (`inspect-ai` / `bobp[evals]` / 22-file `snapshot.py` / synthetic 15-stage `workflow.py`) has been superseded by [**ARCH_EVAL_CLI.md**](file:///home/drusifer/Projects/bob_protocol/docs/sprints/ARCH_EVAL_CLI.md), which drops `inspect-ai` in favor of real `build/eval/<run>/` installed workspaces (`bobp install .`) and real subscription CLI harnesses (`claude`, `codex`, `gemini`). The document below is retained unchanged strictly as historical context.

# Architecture Document: `bobp/eval/` Powered by `inspect-ai`

*   **Status**: Draft — awaiting Smith Gate 2 and Switch Gate 2b
*   **Author**: Morpheus (Tech Lead / Architect)
*   **Last Updated**: 2026-12-20
*   **Scope**: Sprint `inspect_eval` Architecture (`STORY-IEVAL-1`..`6`)
*   **Inputs**: [USER_STORIES_INSPECT_EVAL.md](file:///home/drusifer/Projects/bob_protocol/docs/sprints/USER_STORIES_INSPECT_EVAL.md), [INSPECT_EVAL-gate1-review.md](file:///home/drusifer/Projects/bob_protocol/agents/smith/INSPECT_EVAL-gate1-review.md), [eval-architecture-audit.md](file:///home/drusifer/Projects/bob_protocol/agents/morpheus/eval-architecture-audit.md)

---

## 1. Executive Summary & System Overview

Replace the flat 7-module `bobp/tools/persona_eval*.py` files (1,749 LOC) and the Node/Promptfoo/Python wrapper sandwich (including a 9,674-line `package-lock.json`) with a small, cohesive, Python-only **`bobp/eval/`** package (~550 LOC across 5 modules + 1 JSON task file) powered by **`inspect-ai`** under the optional `bobp[evals]` extra.

### Goals
- **One runner, strict DAG:** Python calls `inspect-ai` directly (`eval_set`, `epochs=N`, `mockllm/model`, `.eval` logs, `inspect view`). Zero Node.js, npm, Promptfoo, shim files, or circular imports.
- **Tiny core install:** Core `bobp` keeps only `Jinja2>=3.1` (`typesafe-sdk` is already removed from `pyproject.toml`; `STORY-IEVAL-1` AC 1 serves as a regression guard). `inspect-ai` is an unpinned optional extra `[project.optional-dependencies].evals`.
- **Cross-platform simplicity:** Candidate `merge_intervals` solutions run in a plain `python -I -S` subprocess with a clean env, 5 s timeout, bounded output, and process-group kill on POSIX / `.kill()` on Windows.
- **Reuse existing safety helpers:** All path checks, symlink/junction refusal, bounded reads, and atomic writes delegate to `bobp/tools/_common.py` (zero duplicated `safe_*` code).
- **Honest metrics:** Correctness (`PASS`/`FAIL`/`ERROR`), 4-rule AST quality (`0–100` or `N/A`/`null`), token usage (`int` or `N/A`/`null`), and elapsed seconds (`float` or `N/A`/`null`), with synthetic/mock rows explicitly marked `SYNTHETIC` in both header and per-row output.

### Non-Goals
- No backward compatibility, alias, or shim for `bobp persona-eval` or legacy Promptfoo experiment logs.
- No OS/container sandboxing (`bwrap`, Docker, WSL, `/usr/lib` hashing, `RLIMIT_NPROC`, `builtins`/`json` tamper snapshot, or completion nonce ceremony).
- No auto-installation of `bobp[evals]` or network fetches during `bobp eval` commands.
- No paid API calls during this sprint (all verification runs offline on `mockllm/model`).
- No changes to `tools/mermaid_validate/` (separate dev-only lint tooling) or unrelated `bobp/tools/` modules.

---

## 2. System Context & Boundaries

```mermaid
flowchart LR
    User["Maintainer / CI"] -->|"bobp eval &lt;cmd&gt;"| CLI["bobp/eval/ (CLI)"]
    CLI -->|"git ls-tree / cat-file<br/>(data only, no checkout)"| Git["Local Git Repo<br/>or bobp/templates/ Dir"]
    CLI -->|"eval_set + epochs=N"| Inspect["inspect-ai<br/>(optional bobp[evals])"]
    Inspect -->|"mockllm/model (offline)"| Mock["Synthetic Responses<br/>($0, no network)"]
    Inspect -->|"HTTPS (only with --allow-paid)"| API["Model Provider API<br/>(e.g. Anthropic)"]
    CLI -->|"python -I -S (clean env,<br/>5s timeout, 64 KiB cap)"| Sub["Candidate Subprocess<br/>(merge_intervals)"]
    Inspect -->|"standard .eval logs"| Logs["build/eval-*/<br/>(project-local)"]
    Logs -->|"read-only local loopback"| View["inspect view<br/>--log-dir &lt;dir&gt;"]
```

### Trust Boundaries
1. **Revision sources (untrusted data):** Git commits/tags/branches and local template directories are read as bounded UTF-8 blobs via an explicit allowlist of 22 paths. Code from a captured revision is **never** executed, imported, or checked out.
2. **Model provider boundary:** Non-mock models require explicit `--allow-paid` and provider credentials in the environment (e.g., `ANTHROPIC_API_KEY`). Credentials never enter candidate subprocesses, CLI arguments, logs, reports, or error strings.
3. **Candidate execution boundary:** Generated `solution.py` runs in a fresh `python -I -S` subprocess inside a run-local temp directory under `build/` (never `/tmp`), with stripped environment, bounded stdout/stderr, hard timeout, and guaranteed child cleanup. It is a **local benchmark harness**, not a hostile-code sandbox.
4. **Log viewer boundary:** `inspect view --log-dir <dir>` serves `.eval` logs read-only for local browser inspection. `bobp eval` only prints the command; it does not start a persistent web server or bind external interfaces.

---

## 3. Component & Container Architecture

### Package Layout (`bobp/eval/` — ~550 LOC total, zero cycles)

```text
bobp/eval/
├── __init__.py                # CLI (setup/snapshot/demo/run/report) + lazy extra guard (~105 LOC)
├── snapshot.py                # 22-file allowlist, Git/local-dir capture, SHA-256 digests (~115 LOC)
├── workflow.py                # 15-stage loop + inspect-ai Task/Solver/eval_set/mockllm (~165 LOC)
├── checks.py                  # Plain -I -S subprocess runner + 4-rule AST scanner (~125 LOC)
├── report.py                  # .eval log reader, CLI summary table, JSON export (~85 LOC)
└── tasks/
    └── interval_merge.json    # Plain-English merge_intervals prompt + 30 test cases (~35 lines)
```

### Strict Dependency DAG (arrows mean "imports")

```mermaid
flowchart TD
    Init["__init__.py (CLI)"] --> Snapshot["snapshot.py"]
    Init --> Workflow["workflow.py"]
    Init --> Report["report.py"]
    Init --> Common["bobp/tools/_common.py"]
    Workflow --> Snapshot
    Workflow --> Checks["checks.py"]
    Workflow --> Common
    Workflow -. "lazy import" .-> Inspect["inspect_ai"]
    Report --> Common
    Report -. "lazy import" .-> InspectLog["inspect_ai.log"]
    Snapshot --> Common
    Snapshot --> Tools["bobp/tools/_tools.py"]
    Checks --> Common
```

- **Zero circular imports.** No module imports `__init__.py` or bounces back across modules.
- **Lazy `inspect_ai` boundary.** `inspect_ai` is imported only inside runtime functions of `workflow.py` and `report.py`. `bobp eval --help`, `bobp eval setup`, and `bobp eval snapshot` work cleanly without `bobp[evals]` installed.

### Component Inventory

| Component | Responsibility | Inputs | Outputs |
|---|---|---|---|
| `bobp/cli.py` | Register `"eval": "bobp.eval"`; drop `"persona-eval"` (no alias/shim) | `sys.argv` | Dispatches to `bobp.eval.main()` |
| `bobp/eval/__init__.py` | Argparse CLI for `setup`, `snapshot`, `demo`, `run`, `report`; exit codes `0`/`1`/`2`; `bobp[evals]` presence guard | CLI flags & env | Stdout/stderr, exit code |
| `bobp/eval/snapshot.py` | Validate revision labels & paths, capture allowlisted 22 files from Git or local `bobp/templates/` layout, compute SHA-256 digests, atomic write | Git rev or local dir, output path | Immutable `snapshot.json` (in-memory dict + optional file under `build/`) |
| `bobp/eval/workflow.py` | Build `inspect-ai` `Task`/dataset/solver for the 15-stage persona workflow (max 2 repair loops), execute matrix via `eval_set` with `epochs=N`, provide deterministic `mockllm/model` offline scenarios | Snapshots, models, epochs, scenario | `.eval` logs under run `--log-dir` |
| `bobp/eval/checks.py` | Load `tasks/interval_merge.json`, run candidate `solution.py` against all 30 cases in `python -I -S` subprocess, run 4-rule AST scanner (`python-ast-v1`) once per attempt | Candidate source text, scratch dir, timeout | Structured correctness + quality dicts |
| `bobp/eval/report.py` | Read `.eval` logs from `--log-dir`, aggregate per `(model, revision, epoch)`, preserve `null`/`N/A`, label `SYNTHETIC`, print CLI table + optional JSON file + `inspect view` hint | `--log-dir`, optional `--json-out` | Terminal summary, optional JSON |
| `bobp/eval/tasks/interval_merge.json` | Single co-located definition of task ID, plain-English prompt, and 30 test cases | Static package data | Loaded by `checks.py` & `workflow.py` |

### Exact Reuse from Existing Helpers (No Duplication)

| Helper | Source | Used By | Purpose |
|---|---|---|---|
| `SafeIOError` | `bobp/tools/_common.py:28` | `snapshot.py`, `checks.py`, `report.py` | Unified safe-I/O error type |
| `printable` | `bobp/tools/_common.py:32` | `__init__.py`, `snapshot.py`, `report.py` | Strip control chars before echoing repo-sourced paths/names |
| `check_dir_chain` | `bobp/tools/_common.py:85` | `snapshot.py`, `checks.py`, `report.py` | Refuse symlinks, Windows junctions (`is_junction`), and non-dir parents |
| `read_regular_strict` | `bobp/tools/_common.py:124` | `snapshot.py`, `checks.py`, `workflow.py` | `O_NOFOLLOW`/`O_NONBLOCK` regular-file bounded UTF-8 read (rejects `..`, symlinks, FIFOs/dirs, oversize, bad UTF-8) |
| `open_nofollow` | `bobp/tools/_common.py:219` | via `read_regular_strict` | Cross-platform symlink-safe open (including Windows `samestat`) |
| `write_text_safely` | `bobp/tools/_common.py:284` | `snapshot.py`, `checks.py`, `report.py` | Atomic temp-file + `replace_with_retry` write without following leaf symlinks |
| `find_project_root_or_none` | `bobp/tools/_common.py:329` | `__init__.py` | Locate repo root for default `build/` scratch and default `bobp/templates/` snapshot |
| `EXIT_CODES_EPILOG` | `bobp/tools/_common.py:195` | `__init__.py` | Standard `0` / `1` / `2` help epilog |
| `find_tool`, `missing_message` | `bobp/tools/_tools.py` | `snapshot.py` | Resolve `git` executable safely (`BOBP_GIT` > config > non-cwd `PATH`) |

*Note:* The 3 duplicate strict JSON parsers from the legacy code collapse to stdlib `json.loads` with one small helper (if duplicate-key rejection is needed for manifest/case files) in `snapshot.py` or `checks.py` — no separate helper module needed.

### Legacy Files & Dead References to Delete

- **Delete (7 flat modules):** `bobp/tools/persona_eval.py`, `persona_eval_benchmark.py`, `persona_eval_correctness.py`, `persona_eval_execution.py`, `persona_eval_sast.py`, `persona_eval_workflow.py`, `persona_eval_workspace.py`.
- **Delete (entire directory):** `bobp/tools/persona_eval_assets/` (`__init__.py`, `workflow_provider.py`, `benchmark_assertion.py`, `benchmark_driver.py`, `benchmark_cases.json`, `package.json`, 9,674-line `package-lock.json`).
- **Replace obsolete tests (9 files, 1,207 LOC):** Delete `tests/test_benchmark_*.py` and `tests/test_persona_eval_benchmark.py`; replace with 4 concise, behavior-focused files:
  - `tests/test_eval_snapshot.py` (Git/dir snapshots, 22-file allowlist, traversal/symlink/oversize refusal, atomic no-partial-output)
  - `tests/test_eval_checks.py` (30 `merge_intervals` cases, crash/timeout/output-cap/env-strip, 4-rule AST scanner + `null` on missing/bad source)
  - `tests/test_eval_workflow.py` (15 stages, repair loop, `mockllm/model` scenarios, `M × R × N` matrix via `eval_set`, missing usage → `null`, API error isolation)
  - `tests/test_eval_cli.py` (`setup`/`--help` without `inspect_ai`, missing-extra error, `persona-eval` unknown subcommand, `--allow-paid` gate, `0`/`1`/`2` exit codes, `SYNTHETIC` & `N/A` report formatting, bad log-dir errors)
- **Clean up references:** `bobp/cli.py` (swap `persona-eval` → `eval`), `pyproject.toml`, `MANIFEST.in`, `Makefile`, `bobp/tools/doctor.py` (lines 7 & 62 still mention `persona-eval`), and optionally `"promptfoo"` in `bobp/tools/_tools.py:KNOWN_TOOLS` (verify no other caller relies on it first).

---

## 4. Runtime Interaction & Critical Flows

### Flow A: End-to-End Evaluation (`bobp eval run` / `bobp eval demo`)
1. **CLI preflight (`__init__.py`):** Parse flags; validate config (`epochs >= 1`, unique snapshot labels, valid model format, valid scenario name, `--allow-paid` required for any non-mock model). Reject invalid input with exit `2` before importing `inspect_ai` or touching the network.
2. **Optional-extra check (`__init__.py`):** Check `importlib.util.find_spec("inspect_ai")`. If absent, print exact install instructions (`pip install 'bobp[evals]'` and `uv sync --extra evals`) to stderr and exit `1`. Zero auto-installs, zero network.
3. **Snapshot freeze (`snapshot.py`):** Capture each requested Git revision or local `bobp/templates/` directory into immutable in-memory records (22 files, per-file + aggregate SHA-256). Refuse unsafe paths, missing files, or bad Git refs with no partial output written.
4. **Matrix execution (`workflow.py`):** Build one `inspect-ai` `Task` per snapshot (or one parameterized `Task` dataset labeled with `revision_id` and `snapshot_sha256` — Neo confirms cleanest `.eval` grouping in installed `inspect-ai` `0.3.298+`). Schedule across `models` with `epochs=N` via `inspect_ai.eval_set(..., log_dir=<dir>)`.
5. **15-stage fixed workflow (inside solver):** Execute sequentially using the attempt's frozen snapshot text:
   `bob/start → cypher/story → smith/story-review → morpheus/design → smith/design-review → switch/threat → mouse/plan → neo/implementation → trin/correctness → switch/security → morpheus/review → smith/uat → tank/conformance → oracle/archive → bob/final`.
   - At `neo/implementation`, extract candidate `solution.py` source.
   - At `trin/correctness`, invoke `checks.check_candidate()` (`python -I -S`, all 30 cases).
   - At `switch/security`, invoke `checks.scan_source()` (4-rule AST scanner) **once** per candidate revision (skip re-scanning the same source hash; never triple-scan).
   - If `morpheus/review` rejects and repairs remain (`< max_repairs`, default `2`), loop back to `neo/implementation` with review feedback, then re-run `trin/correctness` + `switch/security` + `morpheus/review`.
   - Record per-attempt metadata/scores: `correctness_status` (`PASS`/`FAIL`/`ERROR`), failing case IDs, `quality` (`0–100` or `None`), AST findings, `repair_count`, `synthetic` (`bool`), `failure_reason` (`str | None`), plus `inspect-ai`'s built-in `model_usage` / total tokens and `total_time`.
6. **Report (`report.py`):** Read `.eval` logs back from `<dir>` (single source of truth), print the terminal summary table (header + per-row `SYNTHETIC` tags for `mockllm/model`, `N/A` for unavailable metrics), write `--json-out` if requested, and print:
   `Inspect transcripts: inspect view --log-dir <dir>`

### Flow B: `bobp eval snapshot`
1. Validate unique `--label`, source (`--rev <git-ref>` or `--dir <abs-or-rel-path>`), and `--out <dir>` (must stay free of `..`/symlinks/junctions; default `build/eval-snapshots/<name>`).
2. Read the 22 allowlisted files via Git (`ls-tree`/`cat-file` with `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=os.devnull`, `GIT_NO_REPLACE_OBJECTS=1`, explicit `find_tool("git")`) or local directory via `read_regular_strict`.
3. Write `<out>/snapshot.json` atomically via `write_text_safely` (if validation fails for any file, nothing is written). Works without `bobp[evals]`.

### Flow C: Candidate Subprocess Check (`checks.check_candidate`)
1. Copy candidate `solution.py` into a fresh `TemporaryDirectory` under the run's scratch dir (under `build/`).
2. Run a tiny driver script (`python -I -S -c <inline_driver>` or temp `driver.py`) per case or batch with JSON on stdin, receiving JSON on stdout (`{"ok": bool, "result": ..., "error": str | None, "mutated": bool}`).
   - Clean env: `{k: v for k, v in os.environ.items() if k.upper() in {"SYSTEMROOT", "WINDIR"}}` (empty on POSIX).
   - File-backed `TemporaryFile` stdout/stderr, `timeout=5` (configurable), `OUTPUT_LIMIT = 65536` bytes.
   - `start_new_session=(os.name != "nt")`; on timeout or in `finally`: `os.killpg(pid, signal.SIGKILL)` on POSIX, `process.kill()` on Windows, then reap via `process.communicate()`.
   - Special Python-only malformed cases (`outer_tuple`, `inner_tuple`, `outer_generator`) are constructed inside the driver script itself from `case["input"]["kind"]` so they are not JSON-normalized into valid lists.
3. Compare returned result / `ValueError` / mutation flag against parent-side expected values from `tasks/interval_merge.json`. Return `PASS` (30/30), `FAIL` (with failing case IDs or `timeout`), or `ERROR` (candidate crash/missing/unsafe source).
4. Run `scan_source()` (4-rule AST: `dynamic-execution`, `shell-execution`, `unsafe-deserialization`, `bare-except`; 100 − 20×high − 5×medium, floored at 0; `MAX_SOURCE_BYTES = 128 KiB`, 20,000 AST node cap). Missing, unparseable, or oversized source returns `quality: None` (never `0` or `100`).

### `inspect-ai` Integration Notes (Neo to Confirm Against Installed `0.3.298+`)
Because API details in `inspect-ai` evolve quickly (and `evals` is unpinned), Neo must verify these 4 exact call shapes against the installed wheel before coding `workflow.py` and `report.py`:
1. `inspect_ai.eval_set(...)` exact parameters and return value `(success, logs)` — specifically how `epochs=N`, `log_dir`, `fail_on_error=False` (so one bad model/API failure does not abort the rest of the matrix), and `retry_attempts` behave.
2. How `mockllm/model` returns deterministic per-stage responses across the 15 stages (`custom_outputs` / `MockLLM` model args vs. a small `inspect_ai.model.ModelAPI` subclass or `model_args` callback). Ensure zero network calls and verify how missing-usage scenarios omit `ModelUsage` so tokens surface as `null`/`N/A`.
3. Exact `EvalLog` / `EvalSample` attribute paths in `inspect_ai.log.read_eval_log` / `list_eval_logs` for `stats.model_usage`, `total_tokens`, `total_time` (or `started_at`/`completed_at`), and sample `scores`/`metadata`.
4. Confirm `inspect view` default host binding is loopback (`127.0.0.1`) and verify the exact copy-pasteable CLI flag `--log-dir <dir>`.

---

## 5. Interface & Contract Specifications

### CLI Grammar (`bobp eval`) — Incorporates Smith Gate 1 Notes #1, #2, #4, #5, #6

Registered in `bobp/cli.py` as `"eval": "bobp.eval"`. Legacy `bobp persona-eval` is **removed** with no alias or shim (exits `1` as unknown subcommand; `bobp/cli.py` already prints the sorted subcommand list including `eval`).

| Command | Requires `bobp[evals]`? | Key Flags | Behavior |
|---|---|---|---|
| `bobp eval --help` | No (exit `0`) | `-h`, `--help` | Prints subcommands and `EXIT_CODES_EPILOG` |
| `bobp eval setup` | No (exit `0`) | — | Reports whether `inspect-ai` is installed and prints `pip install 'bobp[evals]'` and `uv sync --extra evals`; never installs or touches network |
| `bobp eval snapshot` | No | `--rev LABEL=REF` (repeatable), `--dir LABEL=PATH` (repeatable), `--out DIR` (default `build/eval-snapshots/<ts>`) | Captures 22-file allowlist, verifies digests, writes `snapshot.json` atomically |
| `bobp eval demo` | Yes | `--scenario NAME` (default `good`), `--snapshot DIR` (default: repo `bobp/templates/`), `--log-dir DIR` (default `build/eval-demo/<run-id>`), `--timeout SEC` (default `5`), `--json-out FILE` | Offline `mockllm/model` run, 0 network, no `--allow-paid`, prints `SYNTHETIC` summary + `inspect view` command |
| `bobp eval run` | Yes | `--models M1,M2,...` (required), `--rev LABEL=REF` / `--dir LABEL=PATH` / `--snapshot FILE` (at least 1 required), `--epochs N` (default `1`, `>= 1`), `--max-repairs K` (default `2`, `0..5`), `--timeout SEC` (default `5`), `--log-dir DIR` (default `build/eval-runs/<run-id>`), `--json-out FILE`, `--allow-paid` | Schedules `M × R × N` matrix via `eval_set`; non-mock models require `--allow-paid` before any network call |
| `bobp eval report` | Yes | `--log-dir DIR` (required), `--json-out FILE` | Reads `.eval` logs read-only, prints summary table (optional JSON) + `inspect view` command |

### Exit-Code Contract (Matches `bobp/tools/_common.py::EXIT_CODES_EPILOG`)
- **`0` (Success):** Help/setup printed, snapshot created, report rendered, or `demo`/`run` executed and wrote readable `.eval` logs + summary (even when an evaluated scenario's *benchmark* verdict is `FAIL` or `ERROR` — e.g. `demo --scenario wrong` completed successfully and measured `FAIL`).
- **`1` (Failure):** `bobp[evals]` missing on `demo`/`run`/`report`, missing/empty/corrupt `--log-dir`, missing `git`, unexpected runtime failure preventing logs from being written, or all matrix attempts failed to execute.
- **`2` (Invalid usage or confirmation required):** Unknown flags/scenario (prints valid scenario list), `epochs < 1`, duplicate revision labels, missing/invalid snapshot source or unsafe path (`..`/symlink/junction/oversize), malformed model ID, or non-mock model invoked without `--allow-paid`.

### Offline Demo Scenarios (`--scenario`)
Required deterministic set (matching `STORY-IEVAL-5` AC 2):
`good` (PASS), `repair` (1st review rejects → repair → PASS), `wrong` (FAIL with failing case IDs), `crash` (ERROR), `timeout` (FAIL/timeout), `exhausted` (hits `max_repairs`, final verdict recorded), `bad-json` (malformed model output → attempt failure), `truncated` (truncated output → attempt failure), `api-error` (simulated provider error → attempt failure), `missing-usage` (usage omitted → `tokens: N/A` / `null`, never `0`), `missing-scan` (unparseable/missing source → `quality: N/A` / `null`, never `0` or `100`).

### Snapshot Layout Contract (Smith Gate 1 Note #5)
Local-directory snapshots (`--dir LABEL=PATH`) and Git revisions (`--rev LABEL=REF`) expect the **packaged `bobp/templates/` layout** — the exact 22 UTF-8 regular files (each ≤ 128 KiB):
- `bobp/templates/root/AGENTS.md.txt`
- `bobp/templates/agents/skills/bob-protocol/SKILL.md.txt`
- For each of the 10 personas (`bob`/`prompt`, `cypher`/`pm`, `smith`/`user`, `morpheus`/`lead`, `switch`/`sec`, `mouse`/`sm`, `neo`/`swe`, `trin`/`qa`, `tank`/`devops`, `oracle`/`doc`):
  - `bobp/templates/agents/<persona>/PERSONA.md`
  - `bobp/templates/agents/skills/<role>/SKILL.md.txt`

*Installed project layouts (`.agents/skills/*/SKILL.md`, compiled `.claude/agents/*.md`) are intentionally rejected* because comparing raw templates against compiled outputs conflates template changes with install behavior. Any missing file fails closed with exit `2` and lists the **exact missing relative path(s)**.

### Plain-English `merge_intervals` Task Prompt (Smith Gate 1 Note #3)
Stored in `bobp/eval/tasks/interval_merge.json` (zero "endpoints" jargon):

```text
Write solution.py defining merge_intervals(items) using only the Python standard library.

Input rules:
- `items` must be a list of pairs, and each pair must be a list of exactly two integers `[start, end]`.
- Reject booleans (`True`/`False`), floats, strings, `None`, tuples, generators, or any other type with `ValueError`. Reject a generator immediately without consuming it.
- Reject any pair where `start > end` with `ValueError`.
- Never mutate the input list or its pairs, even when raising `ValueError`.

Merging rules:
- Return a new list of `[start, end]` integer pairs sorted by `start`.
- Merge overlapping intervals (for example, `[1, 4]` and `[2, 6]` -> `[[1, 6]]`) and touching intervals that share a boundary number (for example, `[1, 2]` and `[2, 3]` -> `[[1, 3]]`).
- Leave intervals with a gap between them separate (for example, `[1, 2]` and `[3, 4]` -> `[[1, 2], [3, 4]]`).
- Empty input `[]` returns `[]`. Negative integers (for example, `[-5, -2]`) and zero-length intervals where start equals end (for example, `[5, 5]`) are valid.

Any clear `ValueError` message is accepted.
```

### CLI Summary Output & JSON Schema (Smith Gate 1 Note #4)

Example terminal output for an offline demo run:
```text
bobp eval summary — log dir: build/eval-demo/20261220-120000  [SYNTHETIC — mockllm/model, not a live benchmark]

Model          Revision  Epoch  Correctness  Quality  Tokens  Time (s)  Notes
-------------  --------  -----  -----------  -------  ------  --------  -------------------
mockllm/model  local     1      PASS         100      285     0.84      SYNTHETIC
mockllm/model  local     1      FAIL         N/A      N/A     0.12      SYNTHETIC; missing-usage, missing-scan

Inspect transcripts: inspect view --log-dir build/eval-demo/20261220-120000
```

- When a run contains **any** `mockllm/model` row, the header displays `[SYNTHETIC — ...]`, and **every** mock row carries `SYNTHETIC` in `Notes` (never mixed silently with live rows).
- Unavailable metrics render as `N/A` in terminal tables and `null` in JSON (`--json-out`), never `0`, `100`, or `PASS`.
- Optional `--json-out` schema (`schema_version: 1`):
  `{schema_version, log_dir, synthetic_present, rows: [{model, revision, snapshot_sha256, epoch, synthetic, correctness, failing_cases, quality, ast_findings, total_tokens, elapsed_seconds, repairs, failure_reason}]}`.

---

## 6. Cross-Cutting Concepts & Resilience

### Failure Modes & Error Handling

| Failure Mode | Trigger / Condition | System Behavior | User / Client Impact | Blast Radius |
|---|---|---|---|---|
| `bobp[evals]` missing | `demo`/`run`/`report` without `inspect-ai` | `find_spec("inspect_ai")` returns `None`; no install, no network | Stderr prints `pip install 'bobp[evals]'` & `uv sync --extra evals`; exit `1` | Command exits immediately |
| Unpaid live invocation | Non-mock model without `--allow-paid` | Blocked in CLI preflight before `inspect_ai` call | Actionable stderr message naming `--allow-paid`; exit `2` | Zero API/network calls |
| Unsafe snapshot path | `..`, symlink, junction, FIFO/dir, >128 KiB, non-UTF-8 | Refused by `bobp/tools/_common.py`; nothing written | Error names exact rejected path; exit `2` | Zero partial snapshot |
| Missing template files | Bad `--dir` or `--rev` missing any of 22 paths | Validation fails before snapshot write | Error lists exact missing relative path(s); exit `2` | Zero partial snapshot |
| Unknown scenario / bad config | Invalid `--scenario`, `epochs < 1`, duplicate label | Rejected in preflight | Error lists valid values; exit `2` | Zero runs launched |
| Provider API / JSON / timeout error | Missing/bad key, HTTP error, malformed JSON, truncation | Caught inside attempt (`fail_on_error=False`); secret-free `failure_reason` saved | That attempt marked `ERROR` with `N/A` metrics; remaining matrix completes | Isolated to failed attempt |
| Candidate crash / wrong / timeout / runaway stdout | Candidate raises, fails case, loops > timeout, prints >64 KiB | Subprocess killed (process group on POSIX / `.kill()` on Windows), output capped | Attempt records `ERROR`/`FAIL`, failing case IDs or `timeout`; clean temp dir | Isolated to candidate subprocess |
| Bad/missing candidate AST source | Missing, non-UTF-8, syntax error, >128 KiB, >20k nodes | `scan_source()` catches error, returns `quality: None` | Shown as `N/A` / `null` (never `0` or `100`) | Single quality axis |
| Missing/corrupt `--log-dir` | Absent dir, no `.eval` files, unreadable log | `report.py` fails closed | Error names exact path problem; exit `1` | Zero report written |

### Security & Privacy (Switch Gate 2b Surface)
- **Credentials & secrets:** Provider keys (e.g., `ANTHROPIC_API_KEY`) stay in process environment only for `inspect-ai`'s provider client. Never passed to candidate subprocesses, never included in `bobp eval` CLI flags, reports, `.eval` metadata, or error messages.
- **Cost safety:** `--allow-paid` confirmation gate required for every non-mock model run (`exit 2` otherwise).
- **Subprocess isolation:** `python -I -S`, stripped environment (`SYSTEMROOT`/`WINDIR` only on Windows; empty on POSIX), temp dir under `build/`, bounded 64 KiB stdout/stderr, configurable timeout (default 5 s), process-group `SIGKILL` on POSIX / `.kill()` on Windows, `finally` cleanup.
- **Filesystem safety:** Reuses `bobp/tools/_common.py` (`check_dir_chain`, `read_regular_strict`, `write_text_safely`, `open_nofollow`, `printable`). Git snapshots use `find_tool("git")`, isolated Git env (`GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=os.devnull`, `GIT_NO_REPLACE_OBJECTS=1`), and regular-blob checks (`100644 blob`).
- **Local viewer:** `inspect view --log-dir <dir>` is printed only as a manual command (verify loopback binding in installed `inspect-ai`; never instruct binding `0.0.0.0`).
- **Dependency scanning:** Removing `bobp/tools/persona_eval_assets/package-lock.json` removes `security-scan-npm`; `security-scan-python` expands to `uv export --extra dev --extra evals --no-hashes --no-emit-project` so `inspect-ai` and its transitive Python deps are audited by `pip-audit`.
- **Known limitation:** The 4-rule AST scanner (`python-ast-v1`) is a narrow quality check on candidate `solution.py`, **not** a sandbox or repository-wide SAST tool.

---

## 7. Technical Stack & SDLC / Build Impact

* **Languages & Runtime:** Python `>=3.15,<4` only (Node.js/npm completely removed from evaluations).
* **Core Dependencies (`[project].dependencies`):** `Jinja2>=3.1` only.
* **Optional Extra (`[project.optional-dependencies].evals`):** `["inspect-ai"]` (unpinned, matching `[tool.uv] resolution = "highest"`; pre-verified `inspect-ai 0.3.298` resolves 100% binary wheels on Python 3.15 Linux `aarch64` + Windows `x86_64`).
* **Build-Environment Check (CRITICAL):**
  * Does this design change package extras, lockfile, packaging rules, Make targets, or security-scan gates? **Yes** (adds optional extra `evals`, removes npm eval lockfile, changes `Makefile` targets and `security-scan`).
  * **Flagged for Mouse → schedule Tank Phase 0 (`*devops sdlc`) BEFORE Neo implements `bobp/eval/`:**
    1. `pyproject.toml`: add `evals = ["inspect-ai"]` under `[project.optional-dependencies]`; replace `"tools/persona_eval_assets/*.json"` with `"eval/tasks/*.json"` in `[tool.setuptools.package-data]`; remove `tools/persona_eval_assets/node_modules/*` entries from `[tool.setuptools.exclude-package-data]`.
    2. `MANIFEST.in`: remove `prune bobp/tools/persona_eval_assets/node_modules`.
    3. `uv.lock`: regenerate (`uv lock`) and commit alongside `pyproject.toml` (verify wheel-only resolution for Linux `aarch64` + Windows `x86_64`).
    4. `Makefile`: replace `install-evals` → `eval-setup` (runs `bobp eval setup` under `--extra dev`) and `benchmark-eval` → `eval` (runs `bobp eval $(ARGS)` under `--extra dev --extra evals`); remove `security-scan-npm` from `.PHONY` and `security-scan`; update `security-scan-python` to export `--extra dev --extra evals`. (Clean rename matches "no backward compatibility" per Story Open Question 1.)
    5. `docs/SDLC.md` & `agents/PROJECT.md`: document `bobp[evals]`, `bobp eval`, updated `Makefile` targets, removal of Node/Promptfoo eval prerequisites, and updated `security-scan` scope. (`docs/BENCHMARK.md` update/archival coordinated with Oracle.)
    6. `bobp make build` gate: verify wheel and sdist contain `bobp/eval/` and `bobp/eval/tasks/interval_merge.json`, and contain zero `node_modules/`, zero Promptfoo manifest/lockfile, and zero `persona_eval*` files.

*All dependencies follow `docs/SDLC.md` Mechanism change class (Tank review + user agreement + clean-env check).*

---

## 8. Architectural Decisions (ADRs) & Technical Debt

### Decision Records (summaries — for Oracle to index in `docs/DECISIONS.md` if desired)
- **`ADR-IEVAL-1` — Adopt `inspect-ai` as optional `bobp[evals]` extra and delete Promptfoo/Node wrapper:** Promptfoo ran zero prompts/models/parallelism and cost 9,674 lines of npm lockfile + 503 LOC of Python-to-Node-to-Python glue. Native `inspect-ai` gives `eval_set`, `epochs=N`, `mockllm/model`, built-in token/time tracking, `.eval` logs, and `inspect view` while keeping core `bobp` at `Jinja2>=3.1` only. *Alternative rejected:* keeping Promptfoo as an optional adapter (unneeded second runtime).
- **`ADR-IEVAL-2` — Replace flat `bobp/tools/persona_eval*.py` with strict-DAG `bobp/eval/` package:** Eliminates circular/lazy self-imports, drops the empty `persona-eval` shell with no alias/shim, co-locates `tasks/interval_merge.json`, and reuses `bobp/tools/_common.py` instead of duplicating `safe_*` helpers. *Alternative rejected:* continuing the flat prefix convention in `bobp/tools/` (36+ files).
- **`ADR-IEVAL-3` — Plain `-I -S` subprocess correctness runner (no container/tamper ceremony):** Matches the local cross-platform benchmark threat model on Linux, macOS, and Windows without `bwrap`/Docker/WSL/`RLIMIT_NPROC`/`/usr/lib` hashing or `builtins`/`json` tamper nonces. Enforces clean env, 5 s timeout, 64 KiB output cap, and process-group kill / `.kill()`. *Alternative rejected:* containerizing candidate checks (blocked by WSL/Docker namespace `EPERM` and irrelevant to local dev).
- **`ADR-IEVAL-4` — Packaged `bobp/templates/` layout only for local-dir snapshots:** Keeps Git revisions and local-dir snapshots identical (same 22-file allowlist) and avoids conflating source template edits with `bobp update` compilation. *Alternative rejected:* accepting installed `.agents/`/`.claude/` layouts.
- **`ADR-IEVAL-5` — Unpinned `evals = ["inspect-ai"]` with committed `uv.lock`:** Follows repo's latest-by-default dependency policy (`[tool.uv] resolution = "highest"`); `uv.lock` keeps dev/CI reproducible while `pip install 'bobp[evals]'` gets latest compatible wheels. *Alternative rejected:* upper-bound pinning (creates drift and manual bump churn).
- **`ADR-IEVAL-6` — Single-pass checks & `.eval` logs as source of truth:** AST SAST runs once per candidate source hash inside the workflow, and `report.py` reads `.eval` logs directly instead of maintaining a parallel wrapper JSON format or re-hashing/re-scanning 3 times.

### Acknowledged Technical Debt & Trade-offs
- **Unpinned `inspect-ai` API drift:** Future `inspect-ai` releases could change `eval_set`/`mockllm`/log fields. Accepted per owner's latest-by-default policy; mitigated by `uv.lock` and concise offline tests in `tests/test_eval_workflow.py` + `tests/test_eval_cli.py`.
- **Fixed 15-stage workflow (not autonomous CLI agents):** Evaluates guided prompt/protocol behavior across 10 personas, not native Claude Code / Codex CLI tool-use loops (tracked as future follow-up sprint outside scope).
- **Local subprocess is not a hostile-code sandbox:** Acceptable for local maintainer benchmarks of `merge_intervals`; documented explicitly so it is never misrepresented as container isolation.
- **No paid live API run in this sprint:** Live provider wiring is gated by `--allow-paid` and verified structurally/config-wise only until the owner authorizes a paid run.

---

## Self-Check (`ARCH` Rubric)

- `BOUND`: Explicit trust boundaries (revision data, provider API, candidate subprocess, `inspect view` loopback), strict-DAG `bobp/eval/` component table, exact `_common.py` reuse.
- `FLOW`: Flows A (`run`/`demo`), B (`snapshot`), and C (`check_candidate`) traced step-by-step plus `inspect-ai` verification checklist.
- `FAIL`: 9 failure modes mapped with trigger, behavior, exit code (`0`/`1`/`2`), and blast radius.
- `USER`: All 6 Smith Gate 1 polish notes addressed (`setup`/`--help` exit `0` without extra, 5 concrete verbs + exit codes, plain-English prompt without "endpoints", `N/A`/`null` + header/row `SYNTHETIC` + `inspect view` hint, `bobp/templates/` snapshot contract with missing relative paths, clean `persona-eval` drop).
- `DECS`: `ADR-IEVAL-1`..`6` documented with rejected alternatives and explicit trade-offs.
- `FEAS`: Tank Phase 0 explicitly flagged with exact `pyproject.toml`, `MANIFEST.in`, `uv.lock`, `Makefile`, `docs/SDLC.md`, `agents/PROJECT.md`, and `bobp make build` items; Switch Gate 2b threat surface explicitly scoped.
