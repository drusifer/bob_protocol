# EE-4.3 Architecture & Code Review — `phase-3-audit-score-report` (`EE-3.1`..`EE-3.3`)

- **Date:** 2027-01-02
- **Reviewer:** Morpheus (Tech Lead & Architecture Authority)
- **Task:** `EE-4.3` (`phase-4-audit-score-report-gates`, Step 3 — Phase 3 architecture & code review)
- **Trace:** `ARCH_EVALS_EVOLVE.md` §§3–5; `ADR-EE-3`, `ADR-EE-4`, `ADR-EE-6`; `G2-P1`..`G2-P4`, `G2-P7`; Switch Gate 2b Checks #2, #3, #4, #6, #7, #10; `EE-2.3` carry-forwards (`Note-3`, `Note-5`, `D3`, `act1_completed`)
- **Verdict:** **APPROVE** → ready for Phase 5 (`EE-5.1`..`EE-5.2`)

Review: APPROVE | Scope: phase-3-audit-score-report (EE-3.1..3.3) | Rubric: LOOP_IMPL: TFIRST=PASS VERIF=PASS MODUL=PASS REGRESS=PASS BUDGET=PASS | Evidence: bobp/eval/{audit,scoring,report,__init__}.py, agents/trin/EE-4.1-uat.md, agents/switch/reviews/2027-01-01-evals-evolve-phase4.md

## Upstream Gate Evidence (Reused — Zero Code Changes Since `EE-4.1`)

- **Trin `EE-4.1` re-verify (`agents/trin/EE-4.1-uat.md`):** **PASS** (`105 passed, 521 deselected, 144 subtests passed in 5.84s`; `D1`–`D3` and `N1`–`N2` closed; `uv run bobp diff .` clean; `max_width=104` ≤ 120 cols; `0o600` on `score.json` & `--json-out`).
- **Switch `EE-4.2` Gate 5a (`agents/switch/reviews/2027-01-01-evals-evolve-phase4.md`):** **`security gate (phase 4): No blocking findings`** (`uv run bobp make -vv security-scan` EXIT `0`, `gitleaks` 346 commits / 0 leaks, `pip-audit` 11 pkgs / 0 accepted advisories; zero blocking findings).
- **Independent checks run in `EE-4.3`:** AST import DAG scan across all 8 `bobp/eval/*.py` modules + `bobp/tools/trace_annotate.py`, module LOC audit, `git diff --stat` on protected files & `checks.py`, grep confirming zero composite / `token × time` scoring, and targeted source reads of `report.py`, `__init__.py`, `scoring.py`, and `audit.py`. No tests, builds, or product edits executed.

## `LOOP_IMPL` Rubric Breakdown

| Criterion | Grade | Evidence & Rationale |
|---|---|---|
| `TFIRST` | PASS | Dedicated unit/regression suites (`tests/test_eval_{audit,scoring,report,cli}.py`) cover `D1`–`D3`, `N1`–`N2`, traversal, spoof, redaction, `.pylintrc` `init-hook` neutralization, independent `security-scan`, stub checks, split eligibility, and v1 upgrade diagnostics. |
| `VERIF` | PASS | Trin `EE-4.1` re-verify `105 passed, 144 subtests passed in 5.84s`; Switch `EE-4.2` `security-scan` EXIT `0`; `bobp diff .` clean. |
| `MODUL` | PASS | Strictly acyclic 8-module DAG verified by AST parse (details below); clean composition root in `__init__.py`; zero `report`/`audit`/`scoring` imports of `workspace` or `orchestrator`; zero back-imports from `bobp/tools/`. (Candid LOC note below — non-blocking.) |
| `REGRESS` | PASS | `bobp/eval/checks.py` unchanged since Phase 1 (`+44/-1`, adding `load_meta_json` only); `bobp/eval/tasks/interval_merge.json`, `bobp/tools/_hook_layout.py`, and `bobp/__init__.py` untouched; `interval-merge` remains fully supported under v2 reporting. |
| `BUDGET` | PASS | Zero new dependencies (`Jinja2>=3.1` core, `pytest`/`build` dev only); `uvx` linters stay outside `pyproject.toml`/`uv.lock` (6 pinned PyPI specs in `scoring.py:46-53`); zero `composite` or `token × time` math (`report.py:6` docstring only). |

## Verified AST Dependency DAG (Zero Cycles)

- `bobp/eval/__init__.py` (composition root) → `checks`, `orchestrator`, `report`, `scenarios`, `workspace`, `_common`
- `bobp/eval/report.py` → `audit`, `checks`, `scoring`, `bobp.tools.trace_annotate` (`redact_secrets` reuse at `:24,54`), `_common` *(zero `workspace`/`orchestrator` imports)*
- `bobp/eval/audit.py` → `checks`, `scenarios`, `bobp.tools.trace_annotate`, `_common` *(zero `workspace`/`orchestrator`/`scoring`/`report` imports)*
- `bobp/eval/scoring.py` → `checks`, `scenarios`, `bobp.tools._tools.find_tool`, `_common` *(zero `workspace`/`orchestrator`/`audit`/`report` imports)*
- `bobp/eval/workspace.py` → `checks`, `scenarios`, `_tools`, `_common`
- `bobp/eval/orchestrator.py` → `checks`, `_common`
- `bobp/eval/scenarios.py` → `checks`, `_common`
- `bobp/eval/checks.py` → `_common`
- `bobp/tools/trace_annotate.py` → `_common` only *(zero back-imports into `bobp.eval`)*

*Minor doc-diagram sync note (`EE-7.2`):* `report.py` adds a clean, acyclic DRY edge to `bobp.tools.trace_annotate` (for `redact_secrets`); reflect that edge if updating the DAG diagram in `ARCH_EVALS_EVOLVE.md`.

## Verified Contracts (`score.json` v2, `G2-P1`..`P4`/`P7`, `EE-2.3` Carry-Forwards)

- **Split eligibility & `act1_completed` (`report.py:178-287`, `D1` closed):** Gates `eligibility.what` on `run_status`, `act1_completed`, `act2_completed`, `stop_reason`, `permission_denials`, `canary_peek`, Act 1/2 hidden acceptance, `own_tests`, `stub_check`, and `security_scan != "fail"` (unavailable linters/scans remain non-blocking). Gates `eligibility.how` on `what` + `transcript_available` + zero `fail`/`unavailable`/`incomplete` invariants (`control` → `status: "N/A"`, `eligible: None`). Never trusts `status == "completed"` alone.
- **`Note-3` (`report.py:332-335`):** Reads `run_meta["elevated_permissions"]` before falling back to `eval_meta`, feeding `cohort_id`.
- **`Note-5` (`audit.py:39-40`):** Strict `_SESSION_ID_RE` + `_DISALLOWED_SESSION_IDS` re-validation before transcript path lookup.
- **`D3` (`__init__.py:254-257`, `report.py:528-534`):** `printable()` applied to `--dry-run` `argv`; `os.path.isjunction(direct.parent)` enforced in `_discover_score_files`.
- **`G2-P1` (`__init__.py:332-360`):** `--repeat > 1` + `--workspace` exits `2`; failed repeat `k` retained while continuing `k+1`, final exit `1` if any errored.
- **`G2-P2` (`scoring.py:782`):** `security-scan-secrets` and `security-scan-static` execute independently.
- **`G2-P3` (`report.py:673-721`):** `<=120`-col cohort table with `[SYNTHETIC]`/`[CONTROL]`, `min/median/max`, and `N1_WARNING`.
- **`G2-P4` (`report.py:92-101`):** `schema_version: 1` fails closed with exit `1` and concrete re-score upgrade diagnostic.
- **`G2-P7` (`report.py:466,511`):** `skip_linters` and `offline` recorded in `evaluator_fingerprint`; `--transcript-dir` hint surfaced via `hints`.
- **Smart invariant detail (`audit.py:42-43`):** `morpheus` is intentionally omitted from `_PLANNING_PERSONAS` so Morpheus serving as both planner and final reviewer in `_REQUIRED_REVIEWERS` does not trigger a false ordering failure.

## Module Size / Modularity Honesty (Non-Blocking)

| Module | Lines | Assessment |
|---|---:|---|
| `bobp/eval/workspace.py` | 1,882 | Largest module (multi-turn transports + permissions + `prepare`). Acyclic and clean; keep further feature growth out. |
| `bobp/eval/audit.py` | 1,704 | Heavily hardened (safe JSONL, 6 invariants, dedup, redaction, canary). Future post-sprint polish could split transcript parsing from invariant rules. |
| `bobp/eval/orchestrator.py` | 1,209 | Dominated by AST ReDoS interval math & snapshot guards. Cohesive; optional DRY share of `terminate_process_group` with `workspace._terminate_proc`. |
| `bobp/eval/scoring.py` | 1,135 | 6 linter packages / 8 parsers + isolated `lint-src/` + hidden `pytest` + stub check. Clean; future polish could extract linter output parsers if expanded. |
| `bobp/eval/report.py` | 737 | Well-sized, readable. |
| `bobp/eval/checks.py` | 506 | Stable legacy core. |
| `bobp/eval/scenarios.py` | 421 | Concise registry + canary store. |
| `bobp/eval/__init__.py` | 411 | Clean composition root. |
| `bobp/tools/trace_annotate.py` | 1,266 | Includes embedded HTML template + safe lexer/redaction. Zero back-imports. |

*Total:* `8,005` LOC in `bobp/eval/` (`9,271` including `trace_annotate.py`). Size is justified by Gate 2b hardening, multi-harness parsing, and 8 linter invocations — **no pre-Phase-5 refactor churn** warranted; log optional post-sprint decomposition in retro (`EE-8.1`) if future sprints expand these modules.

## Routing Notes for Phase 5 & Closeout

- **`N3` (wording — Phase 5 / `EE-7.2`):** `scoring.PINNED_LINTER_SPECS` (`scoring.py:46-53`) pins **6 PyPI packages** (`ruff`, `mypy`, `radon`, `vulture`, `bandit`, `pylint`) executing **7 logical checks / 8 invocations** (`LINTER_KEYS`, `:54-63`). Align docstrings/docs (`docs/SDLC.md`, CLI guide, `ARCH_EVALS_EVOLVE.md` note if touched).
- **`N4` (required in Phase 5 — `EE-5.1`):** Once `bobp/eval/tasks/ledger/` lands, switch `bobp/eval/__init__.py:119` default `--scenario` from `"interval-merge"` to `"ledger"` (retaining `--scenario interval-merge`) and print a rule-table summary when `--rules` is combined with `--dry-run`.
- **Switch `Note-A`..`Note-G` (non-blocking):** `Note-A` (`audit.py:389-391` empty/non-str `eval_meta["canary_sha256"]` cross-check) is a clean 2-line opportunistic hardening if `audit.py` is touched; `Note-B`..`Note-G` remain Low/Info polish items (none block Phase 5).
- **Minor symmetry note (`report.py:242-246`):** `_evaluate_eligibility` checks `act1.security_scan.status == "fail"` only (both acts share the same `sec_scan` dict at `scoring.py:1084,1116` today); check both acts if `security_scan` ever diverges per act.
- **Phase 6 watchpoint:** `bobp/eval/tasks/ledger/workspace_Makefile.in` (`--no-git` ephemeral-only), `eval_suites/ledger/hidden/` (`OQ-6` Option B outside wheel/sdist), and 13-class offline fixtures (`EE-5.2`) get full build/archive + Gate 5a verification in `EE-6.1`..`EE-6.3`.
