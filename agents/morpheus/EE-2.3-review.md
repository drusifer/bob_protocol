# EE-2.3 Architecture & Code Review — `phase-1-core-orch` (`EE-1.1`..`EE-1.3`)

- **Date:** 2027-01-02
- **Reviewer:** Morpheus (Tech Lead & Architecture Authority)
- **Task:** `EE-2.3` (`phase-2-core-orch-gates`, Step 3 — Phase 1 architecture & code review)
- **Trace:** `ARCH_EVALS_EVOLVE.md` §§3–5; `ADR-EE-1`, `ADR-EE-2`, `ADR-EE-7`; `G2-P5`, `G2-P6`; Switch Gate 2b Checks #1, #2, #4, #5, #8, #9; `ECLI-3.2`
- **Verdict:** **APPROVE** → ready for Phase 3 (`EE-3.1`..`EE-3.3`)

Review: APPROVE | Scope: phase-1-core-orch (EE-1.1..1.3) | Rubric: LOOP_IMPL: TFIRST=PASS VERIF=PASS MODUL=PASS REGRESS=PASS BUDGET=PASS | Evidence: bobp/eval/{checks,scenarios,orchestrator,workspace}.py, bobp/tools/{_tools,trace_annotate}.py, agents/trin/EE-2.1-uat.md, agents/switch/reviews/2027-01-01-evals-evolve-phase2.md

## Upstream Gate Evidence (Reused — Zero Code Changes Since `EE-2.1`)

- **Trin `EE-2.1` re-verify (`agents/trin/EE-2.1-uat.md`):** **PASS** (`73 passed, 521 deselected, 133 subtests passed in 2.44s`; `D1` JSON-quoted/midpoint redaction and `D2` quadratic ReDoS closed; `uv run bobp diff .` clean; 8/8 real binaries probed on `bobp eval setup`).
- **Switch `EE-2.2` Gate 5a (`agents/switch/reviews/2027-01-01-evals-evolve-phase2.md`):** **`security gate (phase 2): No blocking findings`** (`uv run bobp make -vv security-scan` EXIT `0`, `gitleaks` 346 commits / 0 leaks, `pip-audit` 11 pkgs / 0 accepted advisories; zero blocking findings).
- **Independent checks run in `EE-2.3`:** AST import check across `bobp/eval/*.py` and `bobp/tools/{trace_annotate,_tools}.py`, `git diff` inspection on `checks.py`/`_tools.py`/`pyproject.toml`/`MANIFEST.in`/`Makefile`, protected-file diff check, `trace_rules.json` byte-parity check, and line-level review of `scenarios.py`, `orchestrator.py`, `workspace.py`, and `trace_annotate.py`. No tests, builds, or product-code edits executed.

## `LOOP_IMPL` Rubric Breakdown

| Criterion | Grade | Evidence & Rationale |
|---|---|---|
| `TFIRST` | PASS | Dedicated regression suites landed alongside Phase 1 (`tests/test_trace_annotate.py`, `tests/test_eval_scenarios.py`, `tests/test_eval_orchestrator.py`, plus updates to `test_eval_checks.py`, `test_eval_workspace.py`, `test_tools_config.py`), including `D1`/`D2` adversarial regressions. |
| `VERIF` | PASS | Trin `EE-2.1` re-verify `73 passed, 133 subtests passed in 2.44s`; Switch `EE-2.2` `security-scan` EXIT `0`; `bobp diff .` clean; `bobp/tools/trace_rules.json` byte-identical to `agents/tools/trace_rules.json`. |
| `MODUL` | PASS | Strictly acyclic DAG verified by AST inspection: `checks -> _common`; `scenarios -> checks, _common`; `orchestrator -> checks, _common` (uses structural `Transport` `Protocol` at `orchestrator.py:92`, zero `workspace`/`scenarios` imports); `workspace -> checks, scenarios, _tools, _common`; `trace_annotate -> _common` only (zero back-imports into `bobp.eval`); `_tools -> _common` only (`"uvx": ("uvx",)` at `_tools.py:48`). |
| `REGRESS` | PASS | `bobp/eval/checks.py` diff adds only `load_meta_json` (`:69-103`) — `merge_intervals` `-I -S` runner, `python-ast-v1` scan, `EvalError`/`SnapshotError`, and helpers remain intact. Protected files (`bobp/tools/_hook_layout.py`, `bobp/__init__.py`, `bobp/eval/__init__.py`, `bobp/eval/report.py`) have 0 changed lines. |
| `BUDGET` | PASS | Core `pyproject.toml` stays `Jinja2>=3.1` + dev `pytest`/`build` only; `package-data` expanded to `"eval/tasks/**/*"`; `MANIFEST.in` adds `prune eval_suites` (`OQ-6` Option B); repo `Makefile` `security-scan-secrets` stays git-aware (zero `--no-git`); zero unplanned deps. |

## Verified Contract Checks

- **`G2-P5` (`orchestrator.py:47,531-565`):** `ALLOWED_TEMPLATE_VARS = frozenset({"ACT1_PROMPT", "ACT2_PROMPT", "RUN_ID"})`; rejects braced `${...}` and unknown `$VAR` with exit `2`; supports `$$` escape; expands in a single non-recursive pass via `_VAR_TOKEN_RE.sub`.
- **`G2-P6` (`workspace.py:75,84,93`):** Defaults match spec (`claude`: `acceptEdits`, `codex`: `workspace-write`, `gemini`: `default`). Elevated modes (`bypassPermissions`, `danger-full-access`, `yolo`) are opt-in only and flagged in `CLITransport.elevated_permissions` (`workspace.py:1632`).
- **`ADR-EE-1` / `ADR-EE-2` / `ADR-EE-7`:** Pluggable `Transport` `Protocol` seam (`CLITransport`, `CmdStubTransport`), `codex exec resume` fails closed on non-zero exit with `codex_resume_sandbox: "unverified_override"` (`workspace.py:1289,1638`), `gemini` rejects bare `"latest"` (`workspace.py:123`) and diffs `--list-sessions`, external `0o700`/`0o600` `secrets.token_hex(16)` canary store with deterministic path (`scenarios.py:92-160`), and zero-`bobp` `--control` mode (`workspace.py:959-962,287`).
- **Exit-code & error contracts:** Validation failures raise `EvalError(..., exit_code=2)`; runtime/missing-asset/corrupt-meta failures raise `EvalError(..., exit_code=1)`.

## Architectural Assessment of Switch Notes 1–5 & `D3` (Action Routing)

| Item | Disposition | Architectural Rationale & Target |
|---|---|---|
| **Note-1** (`workspace.py:296-301` `//<repo_root>/**` deny glob vs default `<repo_root>/build/eval/<run>/` workspace) | **Defer to live smoke (pre-live-matrix gate)** | Because Claude Code evaluates `deny` above `allow`, `//<repo_root>/**` may block reads/edits inside default `build/eval/<run>/` workspaces if matched after path resolution. Do **not** guess or weaken `deny` blindly; verify immediately on the first owner-triggered live Claude smoke (`ARCH_EVALS_EVOLVE.md:377`). If blocked, narrow to explicit parent subtrees (`//<repo_root>/{bobp,agents,docs,tests,tools,eval_suites}/**` plus top-level repo files like `Makefile`/`pyproject.toml`/`task.md`). Does not block offline Phase 3. |
| **Note-2** (`workspace.py:322-323` `Edit/Write(~/.codex/**, ~/.gemini/**)`) | **Defer (optional polish)** | Non-blocking parity tweak alongside `~/.ssh`, `~/.aws`, `~/.config`, `~/.claude`. Apply on next `workspace.py` edit; no standalone churn needed now. |
| **Note-3** (`eval_meta.json:1066,1084` hardcodes `elevated_permissions: False`) | **Fold into `EE-3.3` (required)** | `prepare` does not know the runtime harness/permission flags chosen later in `run`. `report.py` v2 (`EE-3.3`) **must** read `run_meta.json["elevated_permissions"]` (`orchestrator.py:1150`, `workspace.py:1866`) when populating `score.json["evaluator_fingerprint"]` and computing `cohort_id`. |
| **Note-4** (`orchestrator.py` `x[a-z]+\s+[a-z]+z` unanchored prefix-overlap ReDoS) | **Defer (low-severity polish)** | Rule tables are evaluator-owned JSON, not untrusted workspace input. Smallest fix on next `orchestrator.py` touch: reject unanchored `MAXREPEAT` whose charset overlaps the recorded mandatory prefix charset (or require `^`/`\A` for multi-repeat rules). |
| **Note-5** (`orchestrator.py:1012-1015` stores `result.session_id` unvalidated) | **Fold into `EE-3.1` (required)** | `CLITransport`/`CmdStubTransport` validate `session_id`, but injected `Transport` doubles or edited `run_meta.json` files can bypass them. `audit.py` (`EE-3.1`) **must** re-validate every `session_id` against `^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$` (rejecting `.`, `..`, `/`, `\`, `"latest"`) and confine resolved paths strictly under `~/.claude/projects/<slug>/` (Check #6). |
| **`D3`** (`bobp/eval/__init__.py:222` `argv!r`, `bobp/eval/report.py:247` `is_junction(direct.parent)`) | **Already in `EE-3.3`** | Neither file was modified in Phase 1; both fixes remain assigned to `EE-3.3`. |

## Additional Architectural Notes for Phase 3

1. **Eligibility must not trust `status == "completed"` alone:** In `orchestrator.py:1022-1065`, an unmatched `permission_denied` falling through to `default_action="STOP"` records `status: "completed"` with `act1_completed: False`, `act2_completed: False`, and `permission_denials_count: 1`. In `EE-3.3` (`report.py` v2), gate `eligibility.what` and `eligibility.how` on `act1_completed`, `act2_completed`, `stop_reason`, and `permission_denials_count`.
2. **Staged Phase 1 defaults (`workspace.py:886`, `SCHEMA_VERSION = 1`):** Intentionally kept for v1 `report.py` compatibility during Phase 1. Flip default `--scenario` to `ledger` and unify on `score.json` `schema_version: 2` cleanly across `EE-3.3` and `EE-5.1` (preserving `--scenario interval-merge` and `checks.py`).
3. **Cohesion / DRY watchpoint:** `workspace.py` is now `1,882` lines (cleanly modularized and acyclic); keep Phase 3 logic strictly in `audit.py`, `scoring.py`, and `report.py` (no further growth in `workspace.py`). `orchestrator.terminate_process_group` (`orchestrator.py:763`) and `workspace._terminate_proc` duplicate POSIX `killpg`/Windows `.kill()` cleanup — minor non-blocking DRY cleanup candidate for a future refactor backlog item, no churn needed now.
4. **Phase 1/3 fixture note:** `bobp/eval/tasks/ledger/*` and `eval_suites/ledger/hidden/*` arrive in `EE-5.1`; continue using `tmp_path` synthetic fixtures in Phase 3 unit tests so Phases 3–4 verify independently.
