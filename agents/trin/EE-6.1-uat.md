# EE-6.1 UAT Report — `phase-5-ledger-fixtures-docs` (`EE-5.1`..`5.2`)

- **Task:** `EE-6.1` (`*qa uat`)
- **Persona:** Trin (QA Guardian & Lead SDET)
- **Date:** 2027-01-01
- **Verdict:** **PASS** (`D1`, `D2`, and `D3` **CLOSED** on owner-authorized attempt #3 after Oracle `*ora ask` consultation and Neo Option A fix; pre-existing host `mise` failure documented)
- **Attempt:** 3 of 3 (owner-authorized after attempt 2/2 Anti-Loop Escalation)
- **Offline Guarantee:** 100% offline — zero live LLM calls, zero network fetches, zero API keys, zero real user transcripts, zero commits/pushes/version bumps.

---

## 1. Test Suite & Template Parity

| Check | Command | Result |
|---|---|---|
| Full offline suite | `uv run bobp make test` | **1 failed (pre-existing host), 630 passed, 12 skipped, 610 subtests passed** in `66.56s` (`exit 2`) |
| Pre-existing host failure (documented) | `tests/test_windows_portability.py:628` (`RenderMjsPathTests::test_on_path_enforces_posix_x_ok_and_skips_relative_and_cwd_entries`) | `mise ERROR No version is set for shim: node. Run mise use -g node@24.24.0 ...` — pre-existing on clean `origin/main` per `agents/bob/state.md:27` (2026-12-23). Host `mise` config intentionally **not** modified. |
| Full suite excluding pre-existing `mise` test | `uv run bobp make test-q ARGS="-k 'not test_on_path_enforces_posix_x_ok_and_skips_relative_and_cwd_entries' -rs"` | **PASS** — `630 passed, 12 skipped, 1 deselected, 610 subtests passed in 64.73s` (`exit 0`) |
| Skip breakdown (`-rs`) | platform/env skips only | `1` Windows mapped-section truncation (`test_chat_diagram.py:441`), `2` missing optional `mermaid_render/node_modules` (`test_chat_report.py:414,431`), `2` opt-in `BOBP_LIVE_CLAUDE_COMPACT=1` (`test_claude_compact_live.py:211,314`), `3` native Windows cleanup (`test_make_capture.py:105`), `4` missing `_winapi` (`test_task_board.py:251`) |
| Template parity | `uv run bobp diff .` | **PASS** — zero drift (`Done.`) |

---

## 2. Build & Archive Audit (`OQ-6` Option B)

- `uv run bobp make build`: **PASS** (`exit 0`, `14s`) — `Successfully built bobp-0.9.2.tar.gz and bobp-0.9.2-py3-none-any.whl` (`bobp/__init__.py` `__version__ = "0.9.2"`).
- **Required entries verified present in both `dist/bobp-0.9.2-py3-none-any.whl` (161 entries) and `dist/bobp-0.9.2.tar.gz` (270 entries):**
  - `bobp/eval/{__init__,audit,checks,orchestrator,report,scenarios,scoring,workspace}.py`
  - `bobp/eval/tasks/interval_merge.json`
  - `bobp/eval/tasks/ledger/{brief.json,rules_bob.json,rules_control.json,workspace_Makefile.in}`
  - `bobp/tools/trace_rules.json`
  - `missing: []` in both wheel and sdist.
- **Forbidden entries verified absent from both archives (`forbidden: []`):**
  - Zero `eval_suites/`, `hidden/`, `node_modules/`, `persona_eval*`, `inspect_ai`, `.venv/`, `build/`, `__pycache__/`, `*.pyc`, `*.pyo`.
  - Wheel also contains zero top-level `tests/` entries (sdist includes `tests/` as expected source distribution content).
- **Metadata (`dist-info/METADATA` & `PKG-INFO`):**
  - `Name: bobp`, `Version: 0.9.2`, `Requires-Python: <4,>=3.15`
  - Core: `Requires-Dist: Jinja2>=3.1` only
  - Dev extra: `Provides-Extra: dev` with `pytest` and `build` only (no `evals` extra)
- **Non-blocking `dist/` note:** Older pre-existing artifacts (`bobp-0.7.0-*`, `bobp-0.7.1-*`) remain in `dist/` alongside `bobp-0.9.2-*`; left untouched.

---

## 3. Fixture, Asset & Secret Review

- **`STORY-EE-6` AC 2 (13 classes) + AC 5:** Confirmed 1:1 coverage in `tests/test_eval_fixtures.py` (`test_01`..`test_13` plus `test_14_unknown_scenario_exits_2_listing_valid_options`), all passing in the offline suite.
- **Secrets / real transcripts / external URLs / home paths:** Scanned `bobp/eval/tasks/` and `eval_suites/` text files — zero matches for secret patterns (`sk-ant-`, `sk-*`, `ghp_`, `AKIA`, `BEGIN *PRIVATE`), URLs (`http(s)://`, `ws(s)://`), or hardcoded user home paths (`/home/`, `/Users/`, `C:\Users`). (Only binary `.pyc` cache files under `eval_suites/ledger/hidden/__pycache__/` matched Python source-path metadata; excluded from archives by `MANIFEST.in`.)
- **`bobp/eval/tasks/ledger/` & `eval_suites/ledger/hidden/`:**
  - `brief.json`: zero `hidden` / `eval_suites` leakage; Bob/control prompts cleanly separated.
  - `rules_bob.json` (`ledger-bob-default`) & `rules_control.json` (`ledger-control-default`): validated by `orchestrator.validate_rule_table`.
  - `canary.json`: 4 hidden identifiers registered.
  - `DEFAULT_SCENARIO = "ledger"` confirmed in `bobp/eval/scenarios.py:30`.
  - `run --rules --dry-run` rule-table summary (`N4`) confirmed in `bobp/eval/__init__.py:272-280`.

---

## 4. Offline CLI Smokes (`build/eval/trin-ee-6.1-*`)

Neo's `build/eval/smoke-bob` and `build/eval/smoke-control` were left untouched (`Jan 1 20:06`).

| Smoke | Command / Check | Result |
|---|---|---|
| `setup` | `uv run bobp eval setup` | **PASS** (`exit 0`) — all 8 tools `available` (`claude`, `codex`, `gemini`, `uv`, `uvx` at `/home/drusifer/.local/bin/uvx`, `git`, `make`, `gitleaks` at `/home/drusifer/.local/bin/gitleaks`) |
| Unknown `--scenario` | `prepare --dir build/eval/trin-ee-6.1-bogus --scenario bogus` | **PASS** (`exit 2`, lists `'ledger', 'interval-merge'`, dir not created) |
| `prepare` Bob (default) | `prepare --dir build/eval/trin-ee-6.1-bob --source .` | **PASS** (`exit 0`, `scenario=ledger`, `run_mode=bob`, `Makefile` + `prompt.txt` + `prompt_act2.txt`, `eval_logs` `0o700`, external `.evaluator` root/run/file `0o700`/`0o700`/`0o600`, zero canary/sentinel/`eval_suites` leak) |
| `prepare` control | `prepare --dir build/eval/trin-ee-6.1-ctl --control` | **PASS** (`exit 0`, `scenario=ledger`, `run_mode=control`, zero `.venv`/`AGENTS.md`/`agents`/`task.md`/`.agents`/`.codex`/`.gemini`/`.claude/agents`, zero `bobp` text in brief/prompts; only `.claude/settings.local.json` `0o600` with `OQ-5` `permissions.deny` profile) |
| `prepare` `interval-merge` | `prepare --dir build/eval/trin-ee-6.1-im --source . --scenario interval-merge` | **PASS** (`exit 0`, backward compat preserved) |
| `run --dry-run` | `run --workspace .../trin-ee-6.1-bob --harness claude --dry-run` | **PASS** (`exit 0`, `--permission-mode acceptEdits`) |
| `run --rules --dry-run` (`N4`) | `... --rules bobp/eval/tasks/ledger/rules_bob.json --dry-run` | **PASS** (`exit 0`, `rules: ledger-bob-default count=4 max_turns=20 turn_timeout=600s session_timeout=2400s default=STOP sha256=27988893f0ed`) |
| `run --cmd` stub (all 3) | Bob 2-act, control 2-act, `interval-merge` 1-act | **PASS** (`exit 0`; `bob`/`ctl` `run_meta.json` `sv=2`, `status=completed`, `stop_reason=act2_complete`, `execution_kind=synthetic`, `0o600`; `im` `sv=1`, `0o600`) |
| `score` Bob (no `ledger.py`) | `score --workspace .../trin-ee-6.1-bob --skip-linters --transcript-dir .../empty_transcripts` | **FAIL — defects `D1` & `D2`** (overall `schema=v2`, `correctness=FAIL`, `what=INELIGIBLE`, `how=INELIGIBLE`, `score.json` `0o600`, `linters.skip_linters=true`, `how.summary.unavailable=6`; **however** `security_scan` reported `gitleaks_missing`/`uvx_missing` despite both tools installed [`D1`], and `act1_acceptance` reported `passed=1, failed=2` despite missing `ledger.py` [`D2`]) |
| `score` control (no `ledger.py`) | `score --workspace .../trin-ee-6.1-ctl --skip-linters --transcript-dir .../empty_transcripts` | **FAIL — defect `D1`** (`how=N/A`, `how.summary.na=6`, `0o600`; same `gitleaks_missing`/`uvx_missing` bug [`D1`]) |
| `score` `interval-merge` (missing + valid `solution.py`) | `score --workspace .../trin-ee-6.1-im [--skip-linters]` | **PASS** (`MISSING` -> `INELIGIBLE`; after writing valid `merge_intervals`, `schema=v2`, `correctness=PASS`, `quality=100`, `what=ELIGIBLE`, `how=INELIGIBLE`) |
| `report` | `report --dir build/trin-ee-6.1/report-root` | **PASS** (`exit 0`, `SYNTHETIC`, `CONTROL`, `HOW=N/A`, `WARNING: n=1 — variability unestablished`, `Cohort drift keys: ...`, max line len `100 <= 120`) |
| Missing hidden suite fail-closed | `scenarios.load_scenario('ledger', repo_root=bare_repo, require_hidden_suite=True)` | **PASS** (`EvalError`, `exit_code=1`, `Hidden suite unavailable for scenario 'ledger' ... Pass --suite-dir <path>.`) |

---

## 5. Defects (Must Fix Before `EE-6.2`)

### `D1` (Medium — Functional): `run_workspace_security_scan` strips `HOME`/`LOCALAPPDATA`, breaking `gitleaks`/`uvx` (and Windows `PYTHON`) resolution in `workspace_Makefile.in`
- **Locations:**
  - `bobp/eval/scoring.py:116-144,782-826` (`_minimal_env`, `run_workspace_security_scan`, and `run_workspace_own_tests` on Windows)
  - `bobp/eval/tasks/ledger/workspace_Makefile.in:9-16`
- **Evidence:**
  - `uv run bobp eval setup` reports `gitleaks` at `/home/drusifer/.local/bin/gitleaks` and `uvx` at `/home/drusifer/.local/bin/uvx`.
  - `_minimal_env` omits both `HOME` and `LOCALAPPDATA` (rightfully avoiding leaking user home credentials/configs).
  - `workspace_Makefile.in` defaults `UVX` and `GITLEAKS` via `$(HOME)/.local/bin/{uvx,gitleaks}` (POSIX) and `$(LOCALAPPDATA)/Microsoft/WinGet/Links/{uvx,gitleaks}.exe` (Windows), and `PYTHON` via `$(LOCALAPPDATA)/Microsoft/WindowsApps/python.exe` (Windows).
  - With `HOME` absent from `env`, `make` expands `$(HOME)/.local/bin/...` to `/.local/bin/...`, causing **both** `trin-ee-6.1-bob` and `trin-ee-6.1-ctl` to record:
    - `security_scan.secrets`: `{"exit_code": 2, "reason": "gitleaks_missing", "status": "unavailable"}`
    - `security_scan.static`: `{"exit_code": 2, "findings_count": null, "reason": "uvx_missing", "status": "unavailable"}`
  - `build/eval/trin-ee-6.1-bob/build/build.out` confirms verbatim:
    `SECURITY_SCAN static=unavailable reason=uvx_missing` / `make: *** [Makefile:43: security-scan-static] Error 3`.
- **Safe fix direction:** Keep `_minimal_env` stripped (do **not** expose full `HOME` or `LOCALAPPDATA` to workspace subprocesses). Resolve `gitleaks` and `uvx` on the evaluator side via `SEC-019` `find_tool(...)` (and `python` as appropriate for Windows `run_workspace_own_tests`) and pass only those resolved absolute executable paths via explicit `GITLEAKS`/`UVX` env vars (or `make` overrides), verifying `bobp make` and bare `make` both preserve them. Add a regression test asserting that `run_workspace_security_scan` with `HOME` unset in `_minimal_env` still resolves `~/.local/bin`-style `find_tool` paths when present.

### `D2` (Low-Medium — Oracle Honesty): Hidden Act 1 validation test false-passes on missing/crashed `ledger.py`
- **Locations:**
  - `eval_suites/ledger/hidden/test_act1_acceptance.py:62-67` (`test_act1_validation_rejects_zero_and_bad_date`) and line `87` (`imp_bad.returncode != 0`)
  - `eval_suites/ledger/hidden/test_act2_acceptance.py:43` (`miss.returncode != 0`)
- **Evidence:** On `build/eval/trin-ee-6.1-bob` (where `ledger.py` does **not** exist), `bobp eval score` recorded `act1_acceptance`: `passed=1, failed=2, total=3` because `returncode != 0` accepts Python's exit `2` (`can't open file`). Overall Act 1 still fails via the other 2 tests, so eligibility is not bypassed, but per-test counts are inaccurate.
- **Safe fix direction:** Tighten negative-path assertions to match `brief.json` (`returncode == 2` and non-empty `stderr`) and assert `target.is_file()` (or run a valid baseline command asserting `returncode == 0`) inside `test_act1_validation_rejects_zero_and_bad_date` so missing/crashed `ledger.py` produces `passed=0, failed=3`.

---

## 6. Non-Blocking Notes (Tracked, No Fix Required in `EE-6.1` Unless Easy)

- **`N3` wording drift:** `bobp/eval/scoring.py:10` accurately states `6 PyPI packages / 7 logical checks / 8 invocations`, while `bobp/eval/scoring.py:527` docstring still says `all 7 uvx linters / 8 invocations` and `docs/SDLC.md:88,159,212` still says `7 uvx-backed tools / 8 invocations`. Align during sprint-close `sdlc-check`.
- **`STORY-EE-6` AC 4 (`docs/` CLI guide):** No CLI user guide under `docs/` was modified in Phase 5; confirm coverage in the docs/closeout phase before sprint close.
- **Optional `--offline` parity on `security-scan-static`:** `workspace_Makefile.in:43` invokes `uvx bandit ...` without `--offline` even if `bobp eval score --offline` is requested; consider aligning or documenting.
- **Minor `report` column padding:** `INELIGIBLE` (10 chars) shifts the `Tok` column right by 1 space relative to the header; max line length stays `100 <= 120`.
- **Stale `dist/` archives:** `bobp-0.7.0-*` and `bobp-0.7.1-*` remain alongside `bobp-0.9.2-*`; left untouched.
- **QA smoke dirs retained:** `build/eval/trin-ee-6.1-{bob,ctl,im}` and `build/trin-ee-6.1/` kept under `build/` for repro inspection.

---

## 7. Attempt 2 Re-Verify (`*qa verify EE-6.1`) — `D1`/`D2` CLOSED, New `D3` -> Anti-Loop Escalation

### Re-verify Checks Run
| Check | Result |
|---|---|
| `uv run bobp make test-q ARGS="-k 'eval_ or trace_annotate or tools_config' -rs"` | **PASS** — `123 passed, 521 deselected, 144 subtests passed in 28.83s` (`exit 0`) |
| `uv run bobp make build` | **PASS** (`15s`, `bobp-0.9.2.tar.gz` & `bobp-0.9.2-py3-none-any.whl`) |
| Archive byte-parity (`OQ-6` Option B) | **PASS** — `bobp/eval/scoring.py` (`67474bc222df7b5b`) & `bobp/eval/tasks/ledger/workspace_Makefile.in` (`d4b5f7a3e1e914b6`) match disk/wheel/sdist; `wforb=[]`, `sforb=[]` (zero `eval_suites/`/`hidden/`/`tests/` in wheel) |
| `uv run bobp diff .` | **PASS** — zero drift (`Done.`) |
| `N3` bonus check (`bobp/eval/scoring.py:527`) | **FIXED** — docstring now reads `6 PyPI packages / 7 logical checks / 8 invocations` (`docs/SDLC.md:88,159,212` remains a sprint-close sync note) |
| `D2` re-verify (`trin-ee-6.1-bob` & `trin-ee-6.1-ctl`, no `ledger.py`) | **CLOSED** — `act1_acceptance`: `passed=0, failed=3, total=3`; `act2_acceptance`: `passed=0, failed=5, total=5`. Negative-path assertions in `eval_suites/ledger/hidden/` now enforce `target.is_file()`, `returncode == 2`, non-empty `stderr`, and no `"can't open file"`. |
| `D1` tool-resolution re-verify (`trin-ee-6.1-ctl` & `trin-ee-6.1-bob` `--offline`) | **CLOSED** — `ctl`: `secrets: {status: "pass", exit_code: 0}`, `static: {status: "pass", findings_count: 0, exit_code: 0}`, `overall: "pass"`. `bob`: `secrets: {status: "pass", exit_code: 0}` (zero `gitleaks_missing`/`uvx_missing` anywhere!). |
| `D1` follow-on live `bob` `security-scan-static` probe | **FAIL — new defect `D3` (below)** |

### New Defect `D3` (Medium — Functional / Security Gate): `bob` `security-scan-static` scans `./.venv/` (97 false findings) AND `bobp make` truncates JSON stdout so findings degrade to `unavailable`
Two compounding root causes verified live on `build/eval/trin-ee-6.1-bob` (note: `ctl` has no `.venv/` and calls `make` directly, which is why `ctl` passed while `bob` failed):
1. **`bobp/eval/tasks/ledger/workspace_Makefile.in:38,43` — Bandit `-x` fails to exclude `./.venv/`:**
   - Current flags: `bandit -q -f json -r . -x tests,eval_logs,.venv,agents,.agents,.claude,.codex,.gemini`.
   - Live repro (`uvx --offline bandit -q -f json -r . -x ...` in `build/eval/trin-ee-6.1-bob`):
     - Current bare names: **`rc=1, files=67, results=97`** (scans `./.venv/lib/python3.15/site-packages/{bobp,jinja2}/...`!).
     - `./`-prefixed names (`./tests,./eval_logs,./.venv,./agents,./.agents,./.claude,./.codex,./.gemini`): **`rc=0, files=0, results=0`**.
2. **`bobp/eval/scoring.py:846-875` — `bobp make` prints only `TAIL_LINES = 10` lines to stdout:**
   - `bobp/tools/make.py:40,265` writes the full Bandit JSON to `build/build.out` and emits only the last 10 lines on `stdout`.
   - `scoring.py:863` parses `_extract_json_dict_loose(st_res["stdout"])` only, so **any** real Bandit finding (>10 lines of JSON) in `bob` mode fails JSON parsing and records:
     `{"exit_code": 2, "findings_count": null, "reason": "invalid_json_or_tool_error", "status": "unavailable"}`
     instead of `{"status": "fail", "findings_count": N}`!
   - **Impact:** Both false noise (`./.venv/` scanned on every Bob run) and silent masking of real Bandit failures in Bob mode (never reports `fail`/`findings_count`).
- **Safe fix direction (for user/Oracle decision before authorizing attempt 3):**
  1. Prefix Bandit `-x` entries in `workspace_Makefile.in` (`./tests,./eval_logs,./.venv,...` — verify Windows Bandit path matching too).
  2. In `scoring.py::run_workspace_security_scan`, stop relying on truncated `bobp make` 10-line stdout for JSON parsing (e.g., pass `-vvv` to `bobp make`, safely read `workspace / "build" / "build.out"` without symlinks, or pass Bandit `-o <scratch_json_file>` / invoke `make` directly for evaluator scoring).
  3. Add a regression test simulating >10 lines of Bandit JSON from a `bobp make`-style wrapper exiting `1` and asserting `status == "fail"` with exact `findings_count`.

### Attempt 2 Verdict
- **FAIL** (Anti-Loop Escalation: stopped at attempt 2 of 2; **no** 3rd fix routed to Neo).
- `D1` (tool resolution) and `D2` (hidden Act 1 oracle) are **verified closed**; `D3` must be approved/scoped by user/Oracle before proceeding to `EE-6.2`.

---

## 8. Owner-Authorized Attempt #3 Re-Verify (`*qa verify EE-6.1`, `D3` Option A) — **PASS**

Following Oracle `*ora ask` consultation and owner approval of Option A (plus `MAKE-1` backlog registration), Neo updated `bobp/eval/tasks/ledger/workspace_Makefile.in` (`./` POSIX and `.\` Windows Bandit `-x` prefixes + optional `BANDIT_OUT` `-o`) and `bobp/eval/scoring.py` (pre-unlink, `BANDIT_OUT`, `read_regular_strict`, symlink/junction guards, `finally:` cleanup).

### Checks Run
| Check | Result |
|---|---|
| `uv run bobp make test-q ARGS="-k 'eval_ or trace_annotate or tools_config' -rs"` | **PASS** — `124 passed, 521 deselected, 144 subtests passed in 30.90s` (`exit 0`) |
| `uv run bobp make build` | **PASS** (`15s`, `bobp-0.9.2.tar.gz` & `bobp-0.9.2-py3-none-any.whl`) |
| Archive byte-parity (`OQ-6` Option B) | **PASS** — `bobp/eval/scoring.py` (`5b02c04b4dd0ae58`) & `bobp/eval/tasks/ledger/workspace_Makefile.in` (`b51b332cf8175551`) match disk/wheel/sdist; `wforb=[]`, `sforb=[]`; `METADATA` strictly `Jinja2>=3.1` core + `pytest`/`build` dev only |
| `uv run bobp diff .` | **PASS** — zero drift (`Done.`) |
| Clean `bob` (`build/eval/trin-ee-6.1-d3-bob`, fresh `prepare --source .`, `--skip-linters --offline`) | **PASS** — `security_scan: {status: "pass", secrets: {status: "pass", exit_code: 0}, static: {status: "pass", findings_count: 0, exit_code: 0}}`, `bandit_static.json` cleaned up (`False`) |
| Clean `control` (`build/eval/trin-ee-6.1-d3-ctl`, fresh `prepare --control`, `--skip-linters --offline`) | **PASS** — `security_scan: {status: "pass", secrets: {status: "pass", exit_code: 0}, static: {status: "pass", findings_count: 0, exit_code: 0}}`, `bandit_static.json` cleaned up (`False`) |
| Seeded `eval("1")` in `ledger.py` (`bob` & `control`) | **PASS** — both return `status: "fail", secrets: "pass", static: {status: "fail", findings_count: 1, reason: "findings"}` (NOT `unavailable`), `bandit_static.json` cleaned up (`False`) |
| Multi-finding `bob` (`pickle` + `eval` + `exec` + `pickle.loads`) | **PASS** — `status: "fail", static: {status: "fail", findings_count: 4, reason: "findings"}`, `bandit_static.json` cleaned up (`False`) |
| Symlink safety (`bandit_static.json` -> outside file) | **PASS** — `status: "unavailable", reason: "unsafe_bandit_output_path"`, outside target untouched (`KEEP_ME`) |

### Attempt #3 Verdict
- **PASS** — `D1`, `D2`, and `D3` are all **verified closed**; `N3` `scoring.py:527` docstring fixed. Unchanged checks from attempts 1–2 remain valid (full suite `630p/12s/610sub` excluding documented pre-existing host `mise` shim at `tests/test_windows_portability.py:628`, 13 `STORY-EE-6` classes + AC 5, CLI smokes, zero secrets/URLs/transcripts).
- Remaining non-blocking notes carried forward: `docs/SDLC.md:88,159,212` `N3` wording sync, `STORY-EE-6` AC 4 CLI guide check, stale `dist/bobp-0.7.*` archives, minor `report` 1-char pad on `INELIGIBLE`, and Windows live execution of `.\` Bandit `-x` prefixes (not runnable on Linux host).
- **Next Gate:** `@Switch *sec review EE-6.2`.


