# Smith Gate 2 Review — `ARCH_EVALS_EVOLVE.md`

- **Date:** 2027-01-01
- **Reviewer:** Smith (HCI Expert & UX Advocate)
- **Target:** `docs/sprints/ARCH_EVALS_EVOLVE.md` (covers `STORY-EE-1`..`6`; extends `ARCH_EVAL_CLI.md`)
- **Rubric:** `ARCH` (`agents/templates/_template_ARCH.md`)
- **Verdict:** **APPROVE** (`*user approve`) → handoff to `@Switch *sec threat evals-evolve`

UX: APPROVE | Gate: 2 | rubric ARCH: BOUND=PASS FLOW=PASS FAIL=PASS USER=PASS DECS=PASS FEAS=PASS | Evidence: docs/sprints/ARCH_EVALS_EVOLVE.md:173-183,222-304,319-340

## Gate 1 Carry-Over Closure Check

| Item | Status | Verified Location & Notes |
| :--- | :--- | :--- |
| **P2** (verify installed CLI multi-turn continuation flags) | **CLOSED** | `ARCH_EVALS_EVOLVE.md:173-183` — verified read-only `--help` for `claude 2.1.358` (`--resume`, `--session-id`, no `--max-turns`), `codex 0.172.0` (`exec resume` omits `-s`/`-C`/`--approve-for-me`; flagged for live smoke verification with `-c sandbox_mode`), `gemini 0.40.1` (`-r <index\|latest>`, no `--session-id`, `--allowed-tools` deprecated), plus `--cmd` stub. Also verified `claude 2.1.358` JSON schema against `build/eval/run-2/eval_logs/stdout.log`. |
| **P4** (seeded greenfield `Makefile` `security-scan` + missing-prereq `unavailable`) | **CLOSED** | `ARCH_EVALS_EVOLVE.md:222-230` — explicit non-`PATH` `PYTHON`/`UVX`/`GITLEAKS` vars, `bobp`-free `control` runs, `security-scan-secrets` (`gitleaks 8.26.0` `--no-git` confirmed locally), `security-scan-static` (`uvx bandit`), exit `3` + `SECURITY_SCAN ...=unavailable` sentinels so missing tools never falsely pass or fail functional correctness. See **G2-P2** below for running sub-targets independently. |

## Rubric Breakdown

| Criterion | Score | Evidence & Rationale |
| :--- | :--- | :--- |
| `BOUND` | PASS | Context diagram and 5 explicit trust/security boundaries (`:35-63`); strictly acyclic 8-module `bobp/eval/` DAG (`__init__.py` composition root, `Transport` protocol, `load_meta_json` avoiding `report`→`workspace`, zero back-imports from `trace_annotate.py`); external plaintext canary isolated in `build/eval/.evaluator/<run_id>/canary.json` (`0600`) and `hidden/` never copied into workspace root (`OQ-6` flagged for Switch Gate 2b). Spot-checked cited repo lines: `bobp/tools/_tools.py:42-48`, `bobp/tools/_hook_layout.py:37`, `bobp/tools/_skill_layout.py:557`, `bobp/tools/trace_rules.json` (all exist and match). |
| `FLOW` | PASS | All 4 critical flows are step-by-step traceable: Flow A (`prepare`→`run`→`score`→`report`, incl. `control` vs Bob & Act 1/Act 2 snapshots), Flow B (verified multi-turn CLI transports & reset behavior), Flow C (unified HOW auditing + `control` `N/A` + deduplicated tokens + monotonic time), and Flow D (unified WHAT scoring, 7 tools / 8 invocations, hidden CLI `pytest`, stub check, delta). |
| `FAIL` | PASS | 10 failure modes tabulated (`:290-303`) with exact trigger, behavior, exit code (`0`/`1`/`2`), user impact, and blast radius — unsafe paths/conflicts (`2`, zero residue), mid-prepare fail (`1`, `prepare.err`), invalid/ReDoS rules (`2`, zero subprocesses), timeout/`max_turns`/blocker (`1`, kill + retain), crash/auth/rate-limit (`1`, no retry), missing `uvx`/linter/`gitleaks` (`unavailable`/`null`), corrupt/missing transcript (`unavailable`, never trusts `CHAT.md`), canary peek (`WHAT`+`HOW` ineligible), cohort drift (split groups), bad `score.json` schema/empty `--dir` (`1`, no `--json-out`). |
| `USER` | PASS | Every user-facing surface (`setup`, `prepare`, `run`, `score`, `report`, seeded `Makefile`, allow/deny settings, rule-table JSON, `score.json` v2, exit codes `0`/`1`/`2`) has observable behavior linked to `STORY-EE-1`..`6`. `N/A`/`null` honesty, `SYNTHETIC`/`CONTROL` labels, `WHAT` vs `HOW` split eligibility, manual-only `TES: null`, `n=1` variability warning, and zero `token × time` are preserved throughout. Non-blocking UX polish **G2-P1**..**G2-P8** recorded below. |
| `DECS` | PASS | 7 ADRs (`ADR-EE-1`..`7`) document drivers, alternatives rejected, and lineage to `ADR-ECLI-*`/`ADR-IEVAL-3`, paired with 6 Open Owner Decisions (`OQ-1`..`6`) and 6 explicit verification risks (`:332-380`). |
| `FEAS` | PASS | Core deps remain `Jinja2>=3.1`, dev deps `pytest`/`build`, zero optional extras, zero `pexpect`/Promptfoo/`inspect-ai`. Build-Environment Check explicitly answers **Yes** (`:315-322`) with 5 concrete Tank Phase 0 (`*devops sdlc`) items covering `uvx` policy, `pyproject.toml` `package-data`, `Makefile`/`eval-setup`, `docs/SDLC.md`, and `bobp/tools/trace_rules.json` → `agents/tools/trace_rules.json` sync. |

## Non-Blocking Implementation Polish Notes (`G2-P1`..`G2-P8`)

- **G2-P1 (`:282` — resolve `--repeat N` vs `--workspace` draft note):** Clean up the inline `(Wait: ...)` parenthetical before Neo implements. Explicitly specify whether `--repeat > 1` is mutually exclusive with `--workspace` (exit `2`, requiring `--campaign` to create `build/eval/<campaign>/rep-<k>/`) or whether `--repeat` moves to a separate campaign command/flag, and state that a failed/errored repeat `k` is retained without stopping repeat `k+1` (final exit `1` if any repeat errored).
- **G2-P2 (`:228-230` — P4 `security-scan` sub-target isolation):** Invoke `security-scan-secrets` and `security-scan-static` **independently** inside `scoring.py` (otherwise `make security-scan` exiting `3` on missing `gitleaks` stops before `security-scan-static` runs). Also map `bandit` findings (exit `1`) → `fail` while mapping `uvx`/offline-cache/network errors or invalid JSON → `unavailable` (never `fail`).
- **G2-P3 (`:284` — illustrative `report` terminal table):** Add a compact sample table (as in `ARCH_EVAL_CLI.md:196-200`) showing cohort header, `SYNTHETIC`/`CONTROL` tags, `WHAT-ELIG`/`HOW-ELIG`, Act 1/Act 2/Delta, `n`/`min`/`median`/`max`, and `"WARNING: n=1 — variability unestablished"` verified to stay readable at ≤120 columns.
- **G2-P4 (`:303` — `schema_version: 1` upgrade/diagnostic message):** Existing workspaces such as `build/eval/run-2/` hold `schema_version: 1` scores. On fail-closed exit `1`, print the path, found version `1` vs expected `2`, and a concrete next step (re-score that workspace or pass `--dir <campaign-subdir>`).
- **G2-P5 (`:241-262` — rule-table `$VAR` placeholder validation):** Enumerate allowed placeholders (e.g., `$ACT1_PROMPT`, `$ACT2_PROMPT`, `$RUN_ID`) and reject unknown `$VAR` tokens (plus `$$` escape if needed) during validation (exit `2`), preventing typos like `$ACT_2_PROMPT` from being sent verbatim to an LLM.
- **G2-P6 (`:173-179`, `:232-237` — explicit default permission enum strings):** State the exact default mode per harness in §5 (`claude`: `acceptEdits`, `codex`: `workspace-write`, `gemini`: `default` or `auto_edit`) so `--help` and `--dry-run` are unambiguous.
- **G2-P7 (`:283` — `--skip-linters` provenance & `--transcript-dir` hint):** Record `skip_linters: true` in `evaluator_fingerprint` (and `notes`) so intentionally skipped linters are never mistaken for missing `uvx`, and print a `score` stdout hint naming `--transcript-dir <path>` when no transcript is discovered.
- **G2-P8 (carry-forward cosmetic & `OQ-6`):** `USER_STORIES_EVALS_EVOLVE.md:8` still says `Draft — awaiting Smith Gate 1` and `:154` says `eligible` (meaning `WHAT+HOW eligible`). Ensure Switch Gate 2b resolves `OQ-6` (`hidden/` inside wheel vs repo-only `eval_suites/`) before Tank finalizes `pyproject.toml` `package-data`.
