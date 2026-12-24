# Code & Architecture Review: `bobp/eval/` Powered by `inspect-ai` (`IEVAL-2.1`)

- **Verdict:** **APPROVE** (non-blocking findings M1–M8 logged below)
- **Date / Reviewer:** 2026-12-20 / Morpheus (Tech Lead / Architect)
- **Task:** `IEVAL-2.1` (`*lead review phase-1`, Stage 2 Step 6)
- **Rubric:** `rubric LOOP_IMPL: TFIRST=A VERIF=A MODUL=A REGRESS=A BUDGET=A` *(LOC note below)*
- **Prior Gates Cleared:**
  - `IEVAL-1.2` (Trin UAT): **PASS** (`D1` closed: `bobp/cli.py:97-100` propagates `int` exit codes, bool-safe; 31 passed / 38 subtests with `--extra evals`, 11 offline `mockllm/model` scenarios, loopback `127.0.0.1`).
  - `IEVAL-1.3` (Switch Gate 5a): **No blocking findings** (Low N1–N2, Info N3–N4; `security-scan` EXIT 0, 88 packages incl. `inspect-ai==0.3.298`, 0 leaks, 0 accepted advisories).
- **Review Scope (read-only):** `bobp/eval/` (`__init__.py`, `snapshot.py`, `checks.py`, `workflow.py`, `report.py`, `tasks/interval_merge.json`), `bobp/cli.py`, `bobp/tools/doctor.py`, `bobp/tools/_tools.py`, `Makefile`, `tests/test_eval_{snapshot,checks,workflow,cli}.py`, legacy deletion verification, and stale-reference grep. No product code, tests, `Makefile`, or board files edited.

---

## Checklist Summary (`ADR-IEVAL-1`..`6` & `ARCH_INSPECT_EVAL.md` §3–§4)

| Area | Status | Evidence |
|---|---|---|
| **Strict zero-cycle DAG** | **PASS** | AST import inspection confirms zero cycles and zero imports of `__init__.py`: `__init__.py` → `{checks, report, snapshot, workflow}` + `_common`; `workflow.py` → `checks` + `_common`; `report.py` → `snapshot` + `_common` (minor deviation from ARCH diagram, still strictly acyclic — see M3); `snapshot.py` → `_common`, `_tools`; `checks.py` → `_common`. |
| **Lazy `inspect_ai` boundary** | **PASS** | Zero top-level `inspect_ai` imports. All `inspect_ai` imports live inside runtime functions (`workflow.py:176,251-252,366,413-414`, `report.py:38,89`). `--help`, `setup`, and `snapshot` run without `bobp[evals]`. |
| **Helper reuse (`_common.py`, `_tools.py`)** | **PASS** | Reuses `SafeIOError`, `IS_WINDOWS`, `EXIT_CODES_EPILOG`, `check_dir_chain`, `find_project_root_or_none`, `printable`, `read_regular_strict`, `write_text_safely`, and `_tools.find_tool("git")` / `_tools.missing_message("git")`. Zero duplicated `safe_*` or `open_nofollow` code. (Minor non-`safe_*` duplication noted in M3.) |
| **Legacy deletion completeness** | **PASS** | `git diff --stat` confirms 57 files changed, **16,463 lines deleted**: all 8 `bobp/tools/persona_eval*.py` modules (incl. `persona_eval_jev.py`), entire `bobp/tools/persona_eval_assets/` (incl. 9,674-line `package-lock.json`), `tools/eval_runtime.py`, and all 14 obsolete test files (`tests/test_benchmark_*.py`, `tests/test_persona_eval*.py`). Zero residue on disk. |
| **`bobp/cli.py`, `doctor.py`, `_tools.py`** | **PASS** | `cli.py:31` registers `"eval": "bobp.eval"`, drops `"persona-eval"` (no alias/shim), and lines `97-100` propagate `int` return codes while ignoring `bool` (`D1` fixed). `doctor.py:7,62` and `_tools.py:1,47` remove `persona-eval` and `promptfoo` cleanly. |
| **Tests (`tests/test_eval_*.py`, 771 LOC)** | **PASS** | Focused, hermetic (all scratch under `build/`), covering 22-file allowlist, real Git + symlink blob refusal, traversal/oversize/bad-UTF-8/duplicate-key/tampered-digest, 30 cases + generator + mutation + crash/exit/timeout/output-cap + env-strip, 4 AST rules + unavailable cases, `eval_set` 2×2 matrix, single-scan spy, secret/env-override zip inspection, and `cli.main` exit-code `0`/`1`/`2` propagation. (Small test-fidelity note in M1.) |
| **LOC vs ~550 estimate** | **PASS (with candid note)** | Actual `bobp/eval/` is **1,852 Python LOC + 36 JSON = 1,888 LOC** (~3.4× my ~550 estimate). Detailed breakdown below. |

---

## Honest Assessment of the 1,888 LOC vs ~550 Estimate

My original ~550 LOC estimate in `ARCH_INSPECT_EVAL.md` underestimated readable, typed Python once Gate 2b security hardening and offline mock scaffolding were written out:

| Component | Actual LOC | ARCH Est. | Assessment |
|---|---:|---:|---|
| `bobp/eval/__init__.py` | 313 | ~105 | Justified (~100 lines verbose argparse/help/epilog + 3-way `--rev`/`--dir`/`--snapshot` parsing + clean `0`/`1`/`2` error mapping). |
| `bobp/eval/snapshot.py` | 385 | ~115 | Justified (~140 lines Gate 2b Git env/timeout/SHA/mode checks + `validate_path_chain` + full `load_snapshot_source` schema & digest re-verification). |
| `bobp/eval/checks.py` | 432 | ~125 | Mostly justified (`_INLINE_DRIVER` is 78 lines alone; `MAX_AST_NODES`, `validate_timeout`, `os.killpg` + Windows `.kill()`, bounded `TemporaryFile` polling loop). Minor duplication (~35 lines, M3) and verbose return dict literals. |
| `bobp/eval/workflow.py` | 477 | ~165 | Mostly justified (~90 lines inline reference solutions + 11 mock scenarios; `sanitize_failure_reason` redaction; `eval_set` wiring). Minor scenario special-casing (M1, M2). |
| `bobp/eval/report.py` | 245 | ~85 | Justified (loopback host check + cross-platform quoting, empty-sample fallback, `N/A` table alignment, atomic JSON export). |
| `tasks/interval_merge.json` | 36 | ~35 | Exact match. |
| **Total** | **1,888** | **~585** | **Realistic clean target is ~1,100–1,300 LOC, not ~550.** |

**Judgment:** Do **not** churn Phase 1 to hit an artificial 550 LOC line count. The code is flat, linear, readable, well-typed, zero-cycle, and replaced 16,463 deleted lines (incl. 9,674-line npm lockfile and 1,910+ LOC of Promptfoo wrapper). Only ~120–160 LOC is genuinely trimmable DRY duplication (M3), which belongs in a future hygiene pass, not blocking sprint closeout.

---

## Non-Blocking Findings & Flags

| ID | Severity | Location | Finding & Recommendation | Owner |
|---|---|---|---|---|
| **M1** | Low | `bobp/eval/workflow.py:191,269`, `bobp/eval/report.py:132-134` | `missing-usage` scenario short-circuits `total_tokens = None` via `meta["missing_usage"]` instead of testing genuinely absent `sample.model_usage` / `log.stats.model_usage` (because `inspect-ai 0.3.298` `mockllm` populates token counts even with `usage=None`). `_tokens_from_usage()` itself is implemented correctly to return `None` when empty/missing. Add a focused unit test exercising `read_eval_report()` / `_tokens_from_usage({})` without the scenario flag in a follow-up. | Neo (follow-up) |
| **M2** | Low | `bobp/eval/workflow.py:351-355` | `if scenario == "missing-scan" and last_scan is not None ...` branches on scenario name inside the solver. Unparseable source already produces `correctness="ERROR"` (`exit 1`) and `quality=None` naturally; only `failure_reason` differed. Remove the scenario check in a future cleanup so solver behavior never depends on scenario labels. | Neo (follow-up) |
| **M3** | Low | `bobp/eval/{checks,snapshot,report}.py` | Minor DRY / DAG-doc drift (still strictly acyclic): (a) `report.py:17` imports `SnapshotError, validate_path_chain` from `snapshot.py` (update `ARCH_INSPECT_EVAL.md` diagram edge at closeout/archive); (b) `checks.py:124-147` duplicates `_digest`/`_canonical`/`_reject_dups` from `snapshot.py:72-97`; (c) `checks.py:263-270` (`_ensure_scratch_dir`) duplicates `snapshot.py:115-133` (`validate_path_chain`); (d) `report.py:22` duplicates `MOCK_MODEL` from `workflow.py:19`; (e) `snapshot.py:328` has an inline `import stat as _stat`. Defer consolidation — zero functional or cycle risk. | Neo / Oracle |
| **M4** | Low | `bobp/eval/workflow.py:262` | `model.name == "model" and model.api == "mockllm" or str(model) == MOCK_MODEL` is valid (`and` binds tighter than `or`) but less clear than reusing `is_mock_model(str(model))` with explicit parentheses. | Neo (follow-up) |
| **M5** | Info *(important before live paid runs)* | `bobp/eval/workflow.py:224-239` | `_build_stage_prompt()` includes only `Snapshot: {label} ({sha[:12]})`, **not** the captured 22 template file contents (`AGENTS.md.txt`, `PERSONA.md`, role `SKILL.md.txt`). Fine for offline `mockllm/model` harness verification, but **before any `--allow-paid` comparative benchmark across revisions**, inject the relevant frozen template text into each stage prompt so real models actually run under the evaluated revision's instructions. | Cypher / Morpheus (pre-live sprint) |
| **M6** | Info | `tests/test_skill_spec.py:26`, `tests/test_tools_config.py:111,120-123,169` | Two harmless stale text references outside `bobp/eval/`: `test_skill_spec.py` regex still lists `persona-eval`, and `test_tools_config.py` uses `"promptfoo"` as a generic nonexistent-tool name (tests still pass). Matches Switch N4's packaged skill/doc text notes for optional Phase 2/3 cleanup. | Oracle / Bob |
| **M7** | Low | `bobp/eval/checks.py:305` | Confirms Trin's observation & Switch N1: `tempfile.TemporaryFile()` omits `dir=tmp_dir` (or `dir=scratch_root`), so POSIX anonymous stdout/stderr files sit in OS temp rather than project-local `build/`. Optional follow-up. | Neo |
| **M8** | **Flag for Tank (`IEVAL-2.2`)** | `Makefile:169,181,184` | **Two distinct items for `IEVAL-2.2`:** (1) **`--extra evals` uninstall:** `install` (`:169`), `test` (`:181`), and `test-q` (`:184`) run `--extra dev` without `--extra evals`, so running `uv run bobp make test` **uninstalls `inspect-ai`** and its 77 transitives, silently skipping the 6 `inspect_ai`-backed tests in `tests/test_eval_{workflow,cli}.py`. Tank should resolve or add a `test-evals` target and align `docs/SDLC.md`. (2) **`--locked` removal (Switch N2):** Removing `--locked` from `Makefile` was an **explicit user decision today** (latest-by-default) — **do NOT restore `--locked`**; simply confirm `docs/SDLC.md` documents it accurately. | Tank (`IEVAL-2.2`) |

---

## Reused Verification Evidence (No Tests Re-Run)

- `IEVAL-1.2` (`agents/trin/IEVAL-1.2-uat.md`): `tests/test_eval_*.py` with `--extra dev --extra evals` → **31 passed, 0 skipped, 38 subtests** (11.38s); post-`D1` `tests/test_eval_cli.py` → **7 passed, 8 subtests** (3.21s); real CLI exit codes `0`/`1`/`2`; 11 offline `mockllm/model` scenarios; `bobp make test` → **529 passed, 18 skipped, 494 subtests** (33.83s).
- `IEVAL-1.3` (`agents/switch/reviews/2026-12-20-inspect-eval-phase1.md`): `uv run bobp make -vv security-scan` → **EXIT 0** (302 commits, 0 leaks; 88 exported Python pkgs incl. `inspect-ai==0.3.298`, 0 accepted advisories); `gitleaks dir` diff check → 0 leaks; `inspect view` loopback `127.0.0.1`.
- Independent read-only checks performed during this review: `git status -s`, `git diff --stat`, `git diff bobp/tools/doctor.py bobp/tools/_tools.py Makefile`, `git grep` for stale refs, `wc -l`, directory listings of `bobp/tools/`, `bobp/eval/`, and `tests/`, and AST import-DAG extraction over `bobp/eval/*.py`.

---

## Verdict & Handoff

**APPROVE** `IEVAL-2.1` (`bobp/eval/` Phase 1 architecture & code review). Hand off to **Tank** for `IEVAL-2.2` (`*devops sdlc-check`) with explicit flags: resolve/decide `Makefile`'s `--extra dev` uninstalling `inspect-ai` during `test`/`test-q`, and preserve the user's explicit `--locked` removal decision (do **not** restore `--locked`).
