# Architecture Document: `bobp/eval/` — Real Workspaces & Subscription CLI Harnesses

*   **Status**: Implemented. The [verification report](../../agents/trin/ECLI-3.1-uat.md) and [security review](../../agents/switch/reviews/2026-12-20-eval-cli.md) record the December 2026 results.
*   **Author**: Morpheus (Tech Lead / Architect)
*   **Last Updated**: 2026-12-20
*   **Scope**: Sprint `EVAL_CLI` Architecture (supersedes [ARCH_INSPECT_EVAL.md](ARCH_INSPECT_EVAL.md))
*   **Owner Decisions (2026-12-20)**:
    *   Drop `inspect-ai` and the optional `bobp[evals]` extra completely.
    *   *"KISS — create a `build/eval` folder, pip install bobp there, run `bobp install .` so all the bobp files are installed. Then use LLM to run a `/sprint` cycle in the eval folder."*
    *   Use the real CLI harnesses (`claude`, `codex`, `gemini`) with the user's existing personal subscription logins — no API-key injection.

---

## 1. Executive Summary & System Overview

Replace the `inspect-ai` runner (`workflow.py`) and 22-file prompt-only snapshotter (`snapshot.py`) with a minimal, zero-extra-dependency **`bobp/eval/`** harness (4 Python modules + 1 JSON task file) that:

1. Creates a real isolated workspace under `build/eval/<run>/` with its own `.venv`, installs `bobp` (from a local checkout or Git revision), and runs `bobp install .` so the agent operates on the full installed protocol — hooks, skills, personas, templates, and rules.
2. Runs a real headless CLI harness (`claude`, `codex`, or `gemini`) inside that workspace using the user's existing subscription login (the CLI selects its own authentication).
3. Scores the resulting workspace deterministically using the unchanged `bobp/eval/checks.py` (`merge_intervals` isolated `-I -S` subprocess check + 4-rule AST scan) plus real on-disk protocol artifacts (`agents/CHAT.md`, `task.md` / `agents/tasks/`, `run_meta.json`).
4. Aggregates `score.json` files into a clean CLI table and optional JSON report.

### Goals
- **Zero external evaluation dependencies:** Stdlib + `bobp.tools._common` / `_tools` only. Core `pyproject.toml` stays `Jinja2>=3.1` only; dev stays `pytest`, `build` only; **no optional `evals` extra**.
- **Test the real installed product:** Running `bobp install .` in `build/eval/<run>/` exercises compiled subagents, skills, root rules, hooks, and CLI behavior — not raw template text extracted into a synthetic prompt.
- **Test real agent harnesses:** Measures real `claude`, `codex`, and `gemini` subscription sessions instead of a simulated 15-stage loop over `mockllm/model`.
- **Reuse hardened scoring unchanged:** `bobp/eval/checks.py` stays behaviorally identical (30-case `merge_intervals` runner in `python -I -S` + 4-rule AST scanner + `dir=tmp_dir` scratch containment).
- **Honest metrics:** Unknown values stay `None` / `N/A` (never fabricated `0`, `100`, or `PASS`). Token counts are `None` / `N/A` unless parsed directly from CLI JSON output.

### Non-Goals
- No `inspect-ai`, `bobp[evals]`, `.eval` zip logs, or `inspect view` server.
- No API-key management, paid SDK clients, or `--allow-paid` billing layer (personal subscription logins belong to the user's installed CLIs).
- No 22-file allowlist template snapshot (`snapshot.py`) or synthetic 15-stage `workflow.py` simulation.
- No hostile-code OS/container sandbox around real CLI harnesses (they run with the user's normal interactive trust inside `build/eval/<run>/`).
- No backward compatibility for `bobp eval demo` or `bobp eval snapshot`.

---

## 2. System Context & Boundaries

```mermaid
flowchart LR
    User["Maintainer / User"] -->|"bobp eval &lt;cmd&gt;"| CLI["bobp/eval/ (__init__.py)"]
    CLI -->|"prepare: venv + install + bobp install ."| WS["build/eval/&lt;run&gt;/<br/>(real workspace)"]
    Local["Local Repo or<br/>Git Revision"] -->|"git archive (data) or path"| CLI
    CLI -->|"run: shell=False, cwd=workspace"| Harness["Real CLI Harness<br/>(claude | codex | gemini)<br/>existing subscription login"]
    Harness -->|"edits files, chats, tasks"| WS
    Harness -->|"stdout / stderr / JSON"| Logs["&lt;workspace&gt;/eval_logs/<br/>eval_meta.json, run_meta.json,<br/>stdout, stderr, score.json"]
    CLI -->|"score: python -I -S<br/>(clean env, 5s, 64 KiB)"| Sub["Candidate Subprocess<br/>(solution.py)"]
    WS -->|"solution.py + CHAT.md + tasks"| Score["report.py (score &amp; report)"]
    Logs --> Score
    Score -->|"table + --json-out"| User
```

### Trust & Security Boundaries
1. **CLI harness execution (user's own OS/subscription trust):** `claude`, `codex`, and `gemini` run as subprocesses (`shell=False`, `cwd=workspace`) under the user's normal OS user and existing interactive subscription login, matching normal interactive use inside `build/eval/<run>/`. The subprocess inherits exported variables, including any credentials they contain. Bobp captures the child’s stdout and stderr directly.
2. **Candidate scoring boundary (hardened, unchanged):** `bobp/eval/checks.py` continues to score generated `solution.py` inside a fresh `python -I -S` subprocess with stripped env (`SYSTEMROOT`/`WINDIR` only on Windows; empty on POSIX), `dir=tmp_dir` scratch containment under `build/`, 64 KiB stdout/stderr cap, configurable timeout (default 5 s), and process-group `SIGKILL` on POSIX / `.kill()` on Windows. It remains a **local benchmark harness**, not a hostile-code sandbox.
3. **Path & log hygiene:** `bobp/tools/_common.py` (`check_dir_chain`, `write_text_safely`, `printable`, `SafeIOError`) plus `validate_path_chain` guard user-supplied workspace/output/report paths against `..`, symlinks, Windows junctions, and control-character injection in terminal output.
4. **Git revision source:** When `--rev <ref>` is supplied to `prepare`, `bobp` exports source files using `find_tool("git")` and `git archive` (isolated Git config env, `shell=False`) into a temp directory under `build/eval/` — never switching branches or touching the caller's checkout.

---

## 3. Component & Container Architecture

### Package Layout (`bobp/eval/` — 4 modules + 1 task JSON, strictly acyclic)

```text
bobp/eval/
├── __init__.py                # Argparse CLI (setup/prepare/run/score/report), allow_abbrev=False, exit 0/1/2
├── workspace.py               # prepare (venv + pip/uv install + bobp install .) + run (claude/codex/gemini/--cmd/--dry-run)
├── checks.py                  # Unchanged 30-case -I -S runner + 4-rule AST scan + dir=tmp_dir (+ 5 tiny helpers from snapshot.py)
├── report.py                  # score (checks + on-disk CHAT/task/run_meta -> score.json) + report (aggregate table & --json-out)
└── tasks/
    └── interval_merge.json    # Plain-English merge_intervals prompt + 30 test cases (unchanged)
```

### Strict Dependency DAG (arrows mean "imports")

```mermaid
flowchart TD
    Init["__init__.py (CLI)"] --> Workspace["workspace.py"]
    Init --> Report["report.py"]
    Init --> Checks["checks.py"]
    Init --> Common["bobp/tools/_common.py"]
    Workspace --> Checks
    Workspace --> Common
    Workspace --> Tools["bobp/tools/_tools.py"]
    Report --> Checks
    Report --> Common
    Checks --> Common
```

- **Zero circular imports.** Zero external packages beyond stdlib and `bobp.tools.{_common,_tools}`.
- **Relocated micro-helpers (no extra file):** Currently `checks.py` imports 5 tiny helpers from `snapshot.py` (`SnapshotError`, `canonical_json`, `load_json_strict`, `sha256_text`, `validate_path_chain`; ~35 LOC total). When `snapshot.py` is deleted, move them into `checks.py` (renaming `SnapshotError` → `EvalError` if desired, or keeping a clean error class in `checks.py`) so `workspace.py` and `report.py` import them directly without adding a helper module.

### Component Inventory

| Component | Responsibility | Inputs | Outputs |
|---|---|---|---|
| `bobp/eval/__init__.py` | `argparse` CLI (`allow_abbrev=False`) for `setup`, `prepare`, `run`, `score`, `report`; `EXIT_CODES_EPILOG`; exit codes `0`/`1`/`2` | CLI flags | Stdout/stderr, exit code |
| `bobp/eval/workspace.py` | Create `build/eval/<run>/`, provision isolated `.venv`, install `bobp` (local path or `git archive` ref) via `uv pip install` or `python -m pip`, run `bobp install .`, write `eval_meta.json`; launch `claude`/`codex`/`gemini` headless (or `--cmd` stub / `--dry-run`) with `shell=False` and capture stdout/stderr/transcript/`run_meta.json` | `--dir`/`--rev`, `--harness`, `--prompt`, `--model`, `--timeout`, `--dry-run`, `--cmd` | Installed workspace + `eval_logs/{eval_meta.json,run_meta.json,stdout.log,stderr.log}` |
| `bobp/eval/checks.py` | **Unchanged** behavior: load `tasks/interval_merge.json`, run candidate `solution.py` against all 30 cases in `python -I -S` subprocess with `dir=tmp_dir`, run 4-rule AST scanner (`python-ast-v1`) | Candidate source text, scratch dir, timeout | Structured correctness + quality dicts |
| `bobp/eval/report.py` | `score`: run `checks.py` on produced `solution.py`, collect real on-disk protocol metrics (`agents/CHAT.md` message count, `task.md`/`agents/tasks/` counts, `run_meta.json` elapsed & exit code, optional parsed CLI JSON tokens else `None`), write `eval_logs/score.json` (`schema_version: 1`). `report`: aggregate all `score.json` under `--dir` into aligned CLI table + optional `--json-out` | Workspace path (`score`) or parent `--dir` (`report`), optional `--json-out` | `score.json`, aligned terminal table, optional JSON file with `Wrote JSON report:` footer |
| `bobp/eval/tasks/interval_merge.json` | **Unchanged** task prompt and 30 test cases | Static package data | Loaded by `checks.py` & default prompt helper |

### Files to Remove
- `bobp/eval/workflow.py` (15-stage `inspect-ai` solver & `mockllm/model` harness)
- `bobp/eval/snapshot.py` (22-file allowlist template snapshotter; after moving its 5 tiny helpers into `checks.py`)
- `tests/test_eval_workflow.py`
- `tests/test_eval_snapshot.py`

### Tests to Keep / Add
- Keep `tests/test_eval_checks.py` (update only the import if `SnapshotError` is renamed to `EvalError`).
- Add `tests/test_eval_workspace.py` (offline tests for `prepare` layout/metadata, `claude`/`codex`/`gemini` argv builders, `--dry-run`, `--cmd` stub execution, `run_meta.json` capture, timeout kill, path refusal, zero API-key env injection).
- Update `tests/test_eval_cli.py` (for `setup`, `prepare`, `run`, `score`, `report`, `allow_abbrev=False`, exit codes `0`/`1`/`2`, `score.json` `schema_version: 1`, `N/A`/`null` honesty, and `Wrote JSON report:` footer).

---

## 4. Runtime Interaction & Critical Flows

### Flow A: End-to-End Evaluation (`prepare` → `run` → `score` → `report`)
1. **`bobp eval setup`:** Probe `claude`, `codex`, `gemini`, `uv`, and `git` via `bobp/tools/_tools.py::find_tool(...)` and print availability plus install/login reminders. Read-only, never touches network, exit `0`.
2. **`bobp eval prepare` (`workspace.py`):**
   - Validate target directory (`build/eval/<run>/` by default, must not already be populated unless empty/new) via `validate_path_chain`.
   - Create `eval_logs/` and an isolated `.venv` inside the workspace (`uv venv` if `uv` is found, else `sys.executable -m venv`).
   - Install `bobp` into `.venv`:
     - Local path (`--source <dir>`, default repo root): `uv pip install --python <venv_py> <source>` (or `<venv_py> -m pip install <source>` when `uv` is absent).
     - Git revision (`--rev <ref>`): export via `git archive` (isolated Git env, `shell=False`) into a temp dir under `build/eval/`, install from that extracted dir, then clean up temp export (record exact resolved commit SHA).
   - Run `<venv_bobp> install .` with `cwd=workspace` (`shell=False`) so all packaged rules, skills, personas, templates, and hooks are actually installed.
   - Copy/record the prompt task text (default: `tasks/interval_merge.json` prompt) or `--prompt-file` and write `eval_logs/eval_meta.json` (`schema_version: 1`, `run_id`, `workspace`, `source_kind`, `source_ref`/`resolved_sha`, `bobp_version`, `created_at`).
3. **`bobp eval run` (`workspace.py`):**
   - Read `eval_logs/eval_meta.json`, validate workspace path and harness (`claude`, `codex`, `gemini`, or explicit `--cmd` argv override for offline tests).
   - Build exact argv for the selected harness (using live host CLI flags):
     - **`claude`:** `claude -p <prompt> --output-format json` (+ `--permission-mode <mode>` if specified, default `bypassPermissions` or user-configured; `--model <m>` if specified).
     - **`codex`:** `codex exec --json -C <workspace> --skip-git-repo-check -o <eval_logs/last_message.txt>` (+ `-s <sandbox>` if specified, `--model <m>` if specified) `<prompt>`.
     - **`gemini`:** `gemini -p <prompt> -o json --skip-trust` (+ `--approval-mode <mode>` if specified, `--model <m>` if specified).
     - **`--cmd`:** explicit argv list (for deterministic offline stub tests; `shell=False`, no shell expansion).
   - With `--dry-run`, print the exact argv and `cwd` without executing and exit `0`.
   - Execute with `shell=False`, `cwd=workspace`, inheriting the caller’s environment so the CLI can use its configured authentication. Enforce `--timeout` (default e.g. `600 s`) with process-group `SIGKILL` on POSIX / `.kill()` on Windows.
   - Capture raw `stdout.log`, `stderr.log`, any harness transcript/last-message output, and write `eval_logs/run_meta.json` (`schema_version: 1`, `harness`, `argv_redacted` — prompt omitted or hashed/truncated if huge, `exit_code`, `timed_out`, `elapsed_seconds`, `started_at`, `completed_at`, `tokens` parsed only if clearly present in JSON output else `None`).
4. **`bobp eval score` (`report.py`):**
   - Locate produced `solution.py` (default `<workspace>/solution.py` or `--solution <path>`, validated inside workspace or safe path).
   - If present and readable, invoke `checks.check_candidate()` (`-I -S`, 30 cases, `dir=tmp_dir` under `eval_logs/` or `build/`) and `checks.scan_source()` (4-rule AST scan). Missing/unparseable source yields honest `correctness: "MISSING"`/`"ERROR"` and `quality: None`.
   - Read real on-disk protocol artifacts:
     - `agents/CHAT.md`: count timestamped message blocks (matches `[<small>...` or `bobp chat` header pattern; `0` if file exists and empty, `None` if absent).
     - `task.md` / `agents/tasks/`: count task items / task markdown files (`None` if absent).
     - `eval_logs/run_meta.json`: `elapsed_seconds`, `exit_code`, `timed_out`, `harness`, `tokens` (`None` if absent/unparsed).
   - Write `<workspace>/eval_logs/score.json` (`schema_version: 1`) atomically via `write_text_safely`.
5. **`bobp eval report` (`report.py`):**
   - Discover all `score.json` files directly under `<dir>/*/eval_logs/score.json` (and `<dir>/eval_logs/score.json` if `<dir>` is a single workspace), validating each path with `validate_path_chain` and strict JSON parsing (`schema_version == 1`).
   - Print aligned terminal table (preserving `N/A` for any `None` metric; passing all repo/log strings through `printable()`).
   - If `--json-out <file>` is given, write aggregated JSON atomically via `write_text_safely` and print `Wrote JSON report: <path>` on the final line.

### Live Host CLI Facts (Verified 2026-12-20)
| Harness | Installed Path | Headless & Output Flags | Notes |
|---|---|---|---|
| `claude` | `/home/drusifer/.local/bin/claude` | `-p/--print`, `--output-format text\|json\|stream-json`, `--permission-mode` | Uses user's existing subscription login |
| `codex` | `/usr/bin/codex` | `codex exec`, `--json`, `-C/--cd`, `--skip-git-repo-check`, `-o/--output-last-message`, `-s/--sandbox` | Uses user's existing subscription login |
| `gemini` | `/usr/bin/gemini` | `-p/--prompt`, `-o/--output-format text\|json\|stream-json`, `--approval-mode`, `--skip-trust` | Uses user's existing subscription login |

*Note:* Permission/approval/sandbox flags default conservatively and are configurable explicitly by the user on `bobp eval run` — Neo should confirm exact accepted enum values in each installed CLI's `--help` before hardcoding defaults.

---

## 5. Interface & Contract Specifications

### CLI Grammar (`bobp eval`, `allow_abbrev=False`)

| Command | Key Flags | Behavior |
|---|---|---|
| `bobp eval --help` | `-h`, `--help` | Prints subcommands and `EXIT_CODES_EPILOG` (exit `0`) |
| `bobp eval setup` | — | Probes `claude`, `codex`, `gemini`, `uv`, `git` and prints readiness/login hints (exit `0`) |
| `bobp eval prepare` | `--dir PATH` (default `build/eval/<run-id>`), `--source PATH` (default repo root) OR `--rev REF`, `--label NAME` | Creates isolated `.venv`, installs `bobp`, runs `bobp install .`, writes `eval_logs/eval_meta.json` |
| `bobp eval run` | `--workspace PATH` (required), `--harness {claude,codex,gemini}` OR `--cmd ARGV...`, `--prompt TEXT` / `--prompt-file PATH`, `--model NAME`, `--permission-mode MODE` / `--sandbox MODE` / `--approval-mode MODE`, `--timeout SEC`, `--dry-run` | Launches CLI headless in workspace (`shell=False`), captures logs + `run_meta.json` |
| `bobp eval score` | `--workspace PATH` (required), `--solution PATH` (default `solution.py`), `--timeout SEC` (default `5`) | Runs `checks.py` + collects `CHAT.md`/task/`run_meta.json` counts, writes `eval_logs/score.json` |
| `bobp eval report` | `--dir PATH` (required), `--json-out FILE` | Aggregates `score.json` files, prints aligned table, optional `--json-out` with `Wrote JSON report:` footer |

### Exit-Code Contract (`EXIT_CODES_EPILOG`)
- **`0` (Success):** Command completed cleanly (`setup`, `--dry-run`, `prepare`, `run` finished even if agent didn't solve task, `score` wrote `score.json` even if correctness is `FAIL`/`MISSING`, `report` rendered table/JSON).
- **`1` (Failure):** Runtime failure — missing harness/tool (`uv`, `git`, `claude`, `codex`, `gemini`), `pip`/`bobp install .` failure, harness timed out or exited non-zero preventing completion, missing/corrupt `eval_meta.json` or `score.json`, or zero `score.json` files found under `--dir`.
- **`2` (Invalid usage):** Bad flags (including abbreviated flags rejected by `allow_abbrev=False`), mutually exclusive flags (`--source` + `--rev`, `--harness` + `--cmd`), unsafe path (`..`, symlink, junction), invalid Git ref, or non-empty target dir when creating a workspace.

### Output Schemas (`schema_version: 1`)
- **`eval_logs/eval_meta.json`:** `{schema_version, run_id, label, workspace, source_kind, source, resolved_sha, bobp_version, installer, created_at}`
- **`eval_logs/run_meta.json`:** `{schema_version, harness, model, exit_code, timed_out, elapsed_seconds, started_at, completed_at, tokens, stdout_log, stderr_log, last_message}`
- **`eval_logs/score.json`:** `{schema_version, run_id, label, harness, model, correctness, failing_cases, quality, ast_findings, chat_messages, task_count, elapsed_seconds, exit_code, timed_out, tokens, notes}`
- **Report terminal table:**
  ```text
  Run            Harness  Model    Correctness  Quality  Chat  Tasks  Tokens  Time (s)  Notes
  -------------  -------  -------  -----------  -------  ----  -----  ------  --------  -----
  20261220-1400  claude   default  PASS         100      18    6      N/A     142.30    -
  ```
  When `--json-out` is passed, the last stdout line is `Wrote JSON report: <path>`.

---

## 6. Cross-Cutting Concepts & Resilience

### Failure Modes & Error Handling

| Failure Mode | Trigger / Condition | System Behavior | User / Client Impact | Blast Radius |
|---|---|---|---|---|
| Missing harness or tool | `claude`/`codex`/`gemini`/`git` not found | `find_tool` returns `None`; fail before running | Clear stderr message naming missing binary; exit `1` | No partial run |
| Workspace install failure | `venv` creation, `pip`/`uv pip install`, or `bobp install .` returns non-zero | Abort `prepare`, retain captured stderr for diagnosis | Error message + log path; exit `1` | Isolated to `build/eval/<run>/` |
| Unsafe path or ref | `..`, symlink, junction, bad Git ref, or both `--source` & `--rev` | Rejected by `validate_path_chain` / preflight | Exact rejected path/flag on stderr; exit `2` | Zero side effects |
| Harness crash / timeout | CLI exits non-zero or exceeds `--timeout` | Kill process group (POSIX) / `.kill()` (Windows); still write `run_meta.json` with `timed_out`/`exit_code` | Stderr summary; exit `1` (artifacts retained for `score`/`report`) | Isolated to workspace |
| Missing or bad `solution.py` | Agent didn't write `solution.py`, syntax error, crash, timeout | `checks.py` returns `MISSING`/`ERROR`/`FAIL` and `quality: None` | Honest `N/A`/`null` in `score.json` and table; `score` exits `0` | Single run row |
| Unparseable CLI JSON tokens | CLI outputs plain text or unknown JSON schema | Leave `tokens: None` (never fabricate `0`) | Displays `N/A` in table, `null` in JSON | Single metric |
| Empty/corrupt `--dir` on `report` | Missing dir, no `score.json`, bad `schema_version` | Fail closed | Clear path/schema diagnostic; exit `1` | No JSON report written |

### Security & Privacy
- **Authentication and logs:** The CLI manages authentication. The caller controls the inherited environment. Raw child output and recorded arguments can contain sensitive values.
- **Process execution:** All subprocesses use `shell=False` and list argv.
- **Scoring isolation:** `checks.py` preserves `-I -S`, stripped env, `dir=tmp_dir` scratch containment, 64 KiB output cap, and process-group kill.
- **Path & output hygiene:** Reuses `bobp/tools/_common.py` (`check_dir_chain`, `write_text_safely`, `printable`, `SafeIOError`) and `validate_path_chain`.

---

## 7. Technical Stack & SDLC / Build Impact

* **Languages & Runtime:** Python `>=3.15,<4` only (stdlib + existing `bobp.tools.{_common,_tools}`).
* **Core Dependencies (`[project].dependencies`):** `Jinja2>=3.1` only.
* **Dev Dependencies (`[project.optional-dependencies].dev`):** `pytest`, `build` only.
* **Optional Extras:** **None** (`evals = ["inspect-ai"]` is being removed by Tank).
* **Build-Environment Check:** Tank is currently updating `pyproject.toml`, regenerating `uv.lock`, and updating `Makefile` / `docs/SDLC.md` to drop `inspect-ai` and `bobp[evals]`. Coordinate final `Makefile` `eval` target wiring (`setup`/`prepare`/`run`/`score`/`report`, removing `--extra evals` and `eval-setup` hint mentioning `inspect-ai`) with Tank.
* **Package data:** Keep `eval/tasks/*.json` in `[tool.setuptools.package-data]` so `tasks/interval_merge.json` remains packaged inside the wheel/sdist.

---

## 8. Architectural Decisions (ADRs) & Technical Debt

### Decision Records
- **`ADR-ECLI-1` — Drop `inspect-ai` and `bobp[evals]`:** `inspect-ai` forced an optional dependency tree, API-key billing model, and a synthetic 15-stage loop that did not match real developer usage on personal CLI subscriptions. Dropping it restores zero extra dependencies (`Jinja2>=3.1` core only) and removes `workflow.py`. *Alternative rejected:* keeping `inspect-ai` as an adapter alongside CLI harnesses (two runners for one small tool).
- **`ADR-ECLI-2` — Real `build/eval/<run>/` install (`bobp install .`) replaces 22-file `snapshot.py`:** Installing `bobp` into an isolated `.venv` and running `bobp install .` tests the real packaged product (compiled subagents, skills, hooks, root rules, CLI) instead of raw prompt-only template slices. *Alternative rejected:* keeping `snapshot.py` as a second mode (dead complexity and drift from actual installs).
- **`ADR-ECLI-3` — Real subscription CLIs (`claude`/`codex`/`gemini`) via `shell=False`, no API-key injection:** Launches the user's already-authenticated CLI binaries directly in `build/eval/<run>/`, capturing raw stdout/stderr/transcript/`run_meta.json`, with `--dry-run` and argv `--cmd` for deterministic offline stub tests. Zero credentials read or stored by `bobp`. *Alternative rejected:* API-key SDK wrappers (incompatible with personal subscriptions).
- **`ADR-ECLI-4` — Reuse `checks.py` unchanged + honest `N/A`/`null` metrics:** Preserves the already-reviewed 30-case `merge_intervals` `-I -S` subprocess check, 4-rule AST scan, and `dir=tmp_dir` scratch containment, relocating the 5 tiny `snapshot.py` helpers into `checks.py` (~35 LOC). Reports real on-disk protocol artifacts (`CHAT.md`, tasks, elapsed, exit code) and leaves unparsed tokens as `None`/`N/A`. *Alternative rejected:* rewriting the scorer or estimating tokens heuristically.

### Acknowledged Technical Debt & Trade-offs
- **CLI flag/output drift:** `claude`, `codex`, and `gemini` CLIs evolve their headless JSON output formats. Mitigated by isolating each harness argv builder in `workspace.py`, supporting `--cmd` overrides, and degrading unparsed tokens cleanly to `None`/`N/A`.
- **Non-hermetic live runs:** Live subscription runs depend on model availability, latency, and user login state. Mitigated by full offline testability via `--dry-run` and `--cmd` stub scripts.
- **No container sandbox around harnesses:** Matches normal interactive CLI trust inside `build/eval/<run>/`; only `checks.py` scoring of generated `solution.py` uses the hardened `-I -S` subprocess.
- **Build-time `pip` vs `uv`:** `prepare` prefers `uv venv`/`uv pip install` when `uv` is available and falls back to `python -m venv`/`python -m pip` (exact install behavior verified in Tank/Neo tests).

### Open Technical Risks (for Mouse Task Breakdown)
1. **Exact CLI enum defaults:** Confirm exact non-interactive flags/values for `claude --permission-mode`, `codex exec -s`, and `gemini --approval-mode` against the installed CLIs (and keep them user-overridable on `bobp eval run`).
2. **Installing `bobp` offline in `prepare`:** Local `uv pip install` / `python -m pip install` on a clean `.venv` needs cached build deps (`setuptools`) or `--no-build-isolation` when offline; decide/test behavior in `tests/test_eval_workspace.py`.
3. **Helper relocation when deleting `snapshot.py`:** Move the 5 helpers (`SnapshotError` → `EvalError`, `canonical_json`, `load_json_strict`, `sha256_text`, `validate_path_chain`) before removing `snapshot.py`, keeping `tests/test_eval_checks.py` green.
4. **Protocol metric parsing:** Keep `agents/CHAT.md` and `task.md`/`agents/tasks/` counters minimal and format-tolerant (both legacy single-file `task.md` and `bobp-board` folder layout) so scoring never breaks on ordinary agent formatting.
5. **Stdin vs argv prompt length & Windows quoting:** Large prompts on Windows `cmd.exe` / `CreateProcess` hit command-line length limits; Neo should verify whether each CLI accepts prompt via stdin or flag and document the choice.
