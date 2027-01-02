# EE-6.3 Architecture & Code Review — `phase-5-ledger-fixtures-docs` (`EE-5.1`..`EE-5.2`)

- **Date:** 2027-01-02
- **Reviewer:** Morpheus (Tech Lead & Architecture Authority)
- **Task:** `EE-6.3` (`phase-6-ledger-fixtures-gates`, Step 3 — Phase 5 final architecture review)
- **Trace:** `STORY-EE-1`..`6`; `ARCH_EVALS_EVOLVE.md`; `ADR-EE-1`..`7`; `OQ-1`/`OQ-3`/`OQ-5`/`OQ-6` (Option B); Switch Gate 2b Checks #1–#10; `EE-4.3` carry-forwards (`N3`, `N4`, `Note-A`)
- **Verdict:** **APPROVE** → ready for Phase 6 close (Mouse) and Stage 3 Closeout (`EE-7.1` Tank)

Review: APPROVE | Scope: phase-5-ledger-fixtures-docs (EE-5.1..5.2) | Rubric: LOOP_IMPL: TFIRST=PASS VERIF=PASS MODUL=PASS REGRESS=PASS BUDGET=PASS | Evidence: bobp/eval/tasks/ledger/*, eval_suites/ledger/hidden/*, tests/test_eval_fixtures.py, bobp/eval/{scoring,audit,scenarios,__init__}.py, tests/test_trace_annotate.py, Makefile, .githooks/pre-commit, docs/SDLC.md, agents/trin/EE-6.1-uat.md, agents/switch/reviews/2027-01-01-evals-evolve-phase6.md

## Upstream Gate Evidence (Reused — Zero Code Changes Since `EE-6.1` / `SEC-029` Re-Verify)

- **Trin `EE-6.1` UAT (`agents/trin/EE-6.1-uat.md`):** **PASS** on owner-authorized attempt #3 of 3 (`124 passed, 521 deselected, 144 subtests passed in 30.90s`; prior full suite `630 passed, 12 skipped, 1 deselected, 610 subtests passed in 64.73s` excluding pre-existing host `mise` shim failure at `tests/test_windows_portability.py:628`; `D1`, `D2`, `D3` Option A closed; `bobp-0.9.2` wheel `161` / sdist `270` entries clean with zero `eval_suites/`/`hidden/`/`tests/` in wheel; `uv run bobp diff .` clean).
- **Switch `EE-6.2` Gate 5a (`agents/switch/reviews/2027-01-01-evals-evolve-phase6.md`):** **`security gate (phase 6): No blocking findings`** (`Severity: Info`; `SEC-029` closed 2027-01-02; `uv run bobp make -vv security-scan` exit `0` — `HEAD` `138` commits / unstaged `1` / staged `0` all `0` leaks with `--ignore-gitleaks-allow`, `pip-audit` high PASS over `11` pkgs / `0` accepted; `gitleaks dir --redact --no-banner .` `54.60 MB` / `0` leaks; consolidated Design Gate 2b Checks #1–#10 all **PASS**).
- **Independent checks run in `EE-6.3` (read-only):** Inspected `bobp/eval/tasks/ledger/*`, `eval_suites/ledger/hidden/*`, `tests/test_eval_fixtures.py`, targeted edits in `bobp/eval/{scoring,audit,scenarios,__init__,workspace,report}.py` and `tests/test_trace_annotate.py`, `git diff -- Makefile .githooks/pre-commit pyproject.toml MANIFEST.in bobp/tools/_tools.py`, `git diff --stat` on protected files, `cmp` parity on `trace_rules.json`, AST submodule import DAG + reverse-import scan, `wc -l` module LOC audit, composite/`token × time` grep, and `TODO[`/marker check. No tests, builds, Make targets, or edits executed.

## `LOOP_IMPL` Rubric Breakdown

| Criterion | Grade | Evidence & Rationale |
|---|---|---|
| `TFIRST` | PASS | `tests/test_eval_fixtures.py` (`515` LOC) covers all 13 `STORY-EE-6` AC 2 offline classes (`test_01`–`test_13`) plus `test_14` unknown `--scenario` exit `2`. `tests/test_eval_scenarios.py:98-104` covers `OQ-6` fail-closed `required=True`. `tests/test_eval_scoring.py:547` covers unavailable hidden suite honesty. `tests/test_trace_annotate.py:333-384` uses runtime `_lit(...)` assembly (zero `.pyc` constant-folded literals). |
| `VERIF` | PASS | Trin `EE-6.1` attempt #3 **PASS** (`124p/144sub`; full suite `630p/12s/610sub` excl. pre-existing host `mise` shim); Switch `EE-6.2` Gate 5a **`No blocking findings`** (`security-scan` exit `0`, `SEC-029` Closed); `bobp diff .` clean; `bobp-0.9.2` wheel/sdist byte-verified. |
| `MODUL` | PASS | Strictly acyclic 8-module `bobp/eval/` DAG + `bobp/tools/trace_annotate.py` verified via AST parse. Sole external importer of `bobp.eval` is lazy CLI dispatch `bobp/cli.py:31`. Zero back-imports from `bobp/tools/`. Clean `OQ-6` Option B split (`bobp/eval/tasks/ledger/` packaged; `eval_suites/ledger/hidden/` repo-only). (Candid LOC note below — non-blocking.) |
| `REGRESS` | PASS | Protected files untouched (`0` diff lines in `bobp/tools/_hook_layout.py`, `bobp/tools/make.py`, `bobp/__init__.py`, `bobp/eval/tasks/interval_merge.json`). `bobp/tools/trace_rules.json` and `agents/tools/trace_rules.json` are byte-equal. `--scenario interval-merge` preserved (`scenarios.py:31,326-359`). |
| `BUDGET` | PASS | Zero new dependencies (`Jinja2>=3.1` core; `pytest`/`build` dev only); `uvx` linters stay outside `pyproject.toml`/`uv.lock` (`6` pinned specs in `scoring.py:46-53`); zero composite or `token × time` scoring (`report.py:6` docstring only); zero `<!-- RUBRIC-` or `TODO[` markers under `bobp/eval/tasks/ledger/` or `eval_suites/ledger/`. |

## Verified AST Dependency DAG (Zero Cycles)

- `bobp/cli.py:31` (lazy CLI dispatch) → `"bobp.eval"`
- `bobp/eval/__init__.py` → `checks`, `orchestrator`, `report`, `scenarios`, `workspace`, `_common`
- `bobp/eval/report.py` → `audit`, `checks`, `scoring`, `bobp.tools.trace_annotate`, `_common` *(zero `workspace`/`orchestrator` imports)*
- `bobp/eval/audit.py` → `checks`, `scenarios`, `bobp.tools.trace_annotate`, `_common` *(zero `workspace`/`orchestrator`/`scoring`/`report` imports)*
- `bobp/eval/scoring.py` → `checks`, `scenarios`, `bobp.tools._tools.find_tool`, `_common` *(zero `workspace`/`orchestrator`/`audit`/`report` imports)*
- `bobp/eval/workspace.py` → `checks`, `scenarios`, `bobp.tools._tools`, `_common`
- `bobp/eval/orchestrator.py` → `checks`, `_common`
- `bobp/eval/scenarios.py` → `checks`, `_common`
- `bobp/eval/checks.py` → `_common`
- `bobp/tools/trace_annotate.py` → `._common` only *(zero back-imports into `bobp.eval`)*

## `STORY-EE-1`..`6` & `ARCH_EVALS_EVOLVE.md` Conformance

| Requirement | Status | Key Evidence |
|---|---|---|
| `STORY-EE-1` (Two-Act `ledger` + rule-table orchestrator) | PASS | `bobp/eval/tasks/ledger/{brief.json,rules_bob.json,rules_control.json,workspace_Makefile.in}`; separate Bob vs `control` prompts (`bobp make` vs `make`), `/unpack ` transition only on Bob; `max_turns: 20`, `turn_timeout: 600s`, `session_timeout: 2400s`, `default_action: "STOP"`; `N4` default `DEFAULT_SCENARIO = "ledger"` (`scenarios.py:30`, `__init__.py:122-123`) and sanitized `--rules --dry-run` summary (`__init__.py:272-284`). |
| `STORY-EE-2` (Unified **HOW** audit + `trace_rules.json`) | PASS | `bobp/eval/audit.py` (6 invariants, dedup tokens, `AP-SHELL-REWRITE`, `AP-PERMISSION-DENIAL`, `[REDACTED_CANARY]`); `Note-A` closed (`audit.py:389-392`); `trace_rules.json` byte-equal across `bobp/tools/` and `agents/tools/`. |
| `STORY-EE-3` (Unified **WHAT** scorer + `uvx` linters) | PASS | `bobp/eval/scoring.py` (`6` PyPI packages / `7` logical checks / `8` invocations, `N3` docstring at `:527`, `lint-src/` isolation, `SEC-019` `KNOWN_TOOLS["uvx"]` at `bobp/tools/_tools.py:48`); `D1` `_make_tool_overrides` (`:783-805`); `D3` Option A `BANDIT_OUT` symlink/junction/regular-file guards + `read_regular_strict` + `finally:` cleanup (`:824-954`); `workspace_Makefile.in:39,45` `./`/`.\` Bandit `-x`. |
| `STORY-EE-4` (Ephemeral `security-scan`, `control`, `OQ-6` Option B) | PASS | `workspace_Makefile.in` uses fixed non-`PATH` `PYTHON`/`UVX`/`GITLEAKS`, scopes `gitleaks detect --no-git` strictly to ephemeral git-less eval workspaces with exit `3` + `SECURITY_SCAN ...=unavailable` sentinels; repo `Makefile:261-265` strictly git-aware (zero `--no-git`); `pyproject.toml:52-53` (`eval/tasks/**/*`) + `MANIFEST.in:6` (`prune eval_suites`); `eval_suites/ledger/hidden/{canary.json,test_act1_acceptance.py,test_act2_acceptance.py}` run candidate exclusively via `sys.executable -I` with stripped env & `5s` timeout (`scoring.py:710-721`); `D2` stderr + `target.is_file()` checks (`test_act1_acceptance.py:19,65-71,94-97`; `test_act2_acceptance.py:19,43-46`). |
| `STORY-EE-5` (Split eligibility, cohorts, v2 schema) | PASS | `report.py:210-260` split eligibility (`what`/`how`, `control` `N/A`, zero composite / `token × time`); `test_01`–`test_06`, `test_11`–`test_13` verify eligibility, cohorts, `min`/`median`/`max`, `n=1` warning, `[SYNTHETIC]`/`[CONTROL]` markers, `<=120` col table, and canary redaction. |
| `STORY-EE-6` (13 offline fixture classes + hygiene) | PASS | `tests/test_eval_fixtures.py` (`test_01`–`test_13` + `test_14` unknown `--scenario` exit `2`); zero live LLM calls/network/API keys; zero hidden/canary leakage in `brief.json` or wheel/sdist; `SEC-029` closed (`tests/test_trace_annotate.py:333-384`, `Makefile:261-265`, `.githooks/pre-commit:12`). |

### `OQ-6` Option B Fail-Closed Discovery Nuance (Verified Accurate)

- **`scenarios.resolve_hidden_suite_dir(..., required=True)`** (`bobp/eval/scenarios.py:247-278`): fails closed with `EvalError(..., exit_code=1)` instructing `--suite-dir <path>` when `eval_suites/<scenario>/hidden/` is absent (`tests/test_eval_scenarios.py:98-104`).
- **`scoring.run_hidden_acceptance`** (`bobp/eval/scoring.py:654-671`): passes `required=False` so `score` emits an honest `score.json` record with `acceptance.status: "unavailable", reason: "hidden_suite_unavailable"`, which **`report._evaluate_eligibility`** (`bobp/eval/report.py:230-239`) marks **ineligible** (`hidden_suite_unavailable` / `act2_hidden_suite_unavailable`) — never silent `PASS`.
- **`workspace.prepare_workspace`** (`bobp/eval/workspace.py:929-935`): passes `require_hidden_suite=False`, allowing `prepare` to run from a wheel-only checkout without copying hidden tests; scoring refuses `PASS`/eligibility without `--suite-dir`.

## Module Size / Modularity Honesty (Non-Blocking)

| Module | Lines | Delta vs `EE-4.3` | Assessment |
|---|---:|---:|---|
| `bobp/eval/workspace.py` | 1,882 | 0 | Stable since `EE-4.3`. |
| `bobp/eval/audit.py` | 1,703 | -1 | `Note-A` tightened cleanly. |
| `bobp/eval/scoring.py` | 1,249 | +114 | `D1` `_make_tool_overrides` + `D3` `BANDIT_OUT` guards/cleanup. |
| `bobp/eval/orchestrator.py` | 1,209 | 0 | Stable since `EE-4.3`. |
| `bobp/eval/report.py` | 737 | 0 | Stable since `EE-4.3`. |
| `bobp/eval/checks.py` | 506 | 0 | Stable legacy core. |
| `bobp/eval/__init__.py` | 429 | +18 | `N4` `--rules --dry-run` summary & default `"ledger"`. |
| `bobp/eval/scenarios.py` | 421 | 0 | Concise registry + canary store. |
| `bobp/tools/trace_annotate.py` | 1,266 | 0 | Zero back-imports. |

*Total:* **`8,136` LOC** in `bobp/eval/` (**`9,402`** including `trace_annotate.py`). No pre-closeout refactor warranted; flag optional future decomposition of `workspace.py`, `audit.py`, and `scoring.py` (plus `terminate_process_group` DRY share) in `EE-8.1` retro.

## Stage 3 Closeout Readiness & Carry-Forward Notes (Phase 7/8)

Ready for Phase 6 close (Mouse) and Stage 3 Closeout (`EE-7.1` Tank → `EE-7.2` Oracle → `EE-7.3` Smith → `EE-8.1` Mouse → `EE-8.2` Cypher). Non-blocking carry-forwards:

- **`EE-7.1` (Tank `*devops sdlc-check`):**
  - Clean stale `(EE-1.1 adds ...)` comment in `Makefile:181` `eval:` help text.
  - Refresh `docs/SDLC.md` `Last verified` footer; note stale `dist/bobp-0.7.{0,1}*` archives before release.
  - Retain pre-existing `security-scan-sast` GAP (`Python`/`Makefile`/`JS` manual review) and document untracked-file scope of `gitleaks git --pre-commit` (caught on staging/`.githooks/pre-commit`).
- **`EE-7.2` (Oracle docs/ADRs):**
  - Sync `docs/sprints/ARCH_EVALS_EVOLVE.md`: add `report.py -> bobp.tools.trace_annotate` DAG edge (`report.py:24,54`), align `OQ-6` Option B (`eval_suites/ledger/hidden/`), and confirm `N3` (`6 PyPI packages / 7 logical checks / 8 invocations`).
  - Deliver `STORY-EE-6` AC 4 CLI guide and update `USER_STORIES_EVALS_EVOLVE.md:8,154` (`G2-P8`).
- **`EE-7.3` / `EE-8.1` / `EE-8.2` (closeout & backlog):**
  - Pre-live-matrix smokes pending (owner-triggered): `Note-1` (`workspace.py:296-301` `//<repo_root>/**` vs `build/eval/<run>/`), Check #9 (`codex exec resume -c sandbox_mode="workspace-write"`), `gemini --list-sessions`, and Windows runtime check (`scoring.py:100` `LOCALAPPDATA` + `workspace_Makefile.in:39` `.\` Bandit `-x`).
  - Pre-existing host failure: `tests/test_windows_portability.py:628` (`mise` node shim unset on host; unrelated to `evals-evolve`).
  - Backlog/polish: `MAKE-1` (`agents/tasks/backlog/MAKE-1.md`, per-agent `build.out`), `workspace_Makefile.in:39,45` unpinned `uvx bandit` without `--ignore-nosec` + `$(BANDIT_OUT)` shell-quoting Info note, `Note-2` (`Edit/Write` `~/.codex`, `~/.gemini`), `Note-4` (`x[a-z]+\s+[a-z]+z` Low ReDoS), `Note-6`/`Note-7` (`trace_annotate.py`), `Note-B`..`Note-G` (Low/Info), `report.py:242-246` `act2.security_scan` symmetry, minor `report.py` 1-char `INELIGIBLE` column pad (`<= 120`), and optional post-sprint decomposition of `workspace.py`/`audit.py`/`scoring.py` (`8,136` LOC) + `terminate_process_group` DRY share.
