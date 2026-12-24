# Grooming Report: Sprint `INSPECT_EVAL` (`IEVAL-3.1`)

- **Date / Owner:** 2026-12-20 / Oracle (Knowledge Officer & Documentation Architect)
- **Task:** `IEVAL-3.1` (`*ora groom`, Phase 3 Step 1)
- **Verdict:** **PASS** (scoped per conductor boundary; packaged template edits flagged cleanly to Bob)
- **Next Gate:** `IEVAL-3.2` (`@Smith *user test IEVAL-3.2`)

---

## Summary of Changes Made

1. **Created [`docs/DECISIONS.md`](../../docs/DECISIONS.md):**
   - No canonical decision log existed in the repo (`find` confirmed only `agents/templates/_template_DECISION.md`).
   - Recorded `ADR-IEVAL-1`..`ADR-IEVAL-6` from `docs/sprints/ARCH_INSPECT_EVAL.md` using `_template_DECISION.md` structure (with rubric block stripped).
2. **Updated [`docs/BENCHMARK.md`](../../docs/BENCHMARK.md):**
   - Added a concise **Retired / Superseded (2026-12-20)** banner at the top pointing to `bobp/eval/`, `docs/sprints/ARCH_INSPECT_EVAL.md`, `docs/DECISIONS.md` (`ADR-IEVAL-1`..`6`), and `docs/SDLC.md` §§2–3.
   - Preserved all 2026-12-19 historical Promptfoo/EVAL evidence verbatim below the banner.
3. **Updated [`docs/LESSONS.md`](../../docs/LESSONS.md):**
   - Recorded three Sprint `INSPECT_EVAL` engineering lessons (with rubric block stripped):
     1. Propagate integer return codes in `bobp/cli.py` and test via `cli.main()` (`D1`).
     2. Pass `--inexact` to `uv sync` so core targets preserve optional extras (`M8`).
     3. Verify optional-dependency wheels on Python 3.15 (`inspect-ai==0.3.298`, 89 packages, 0 sdist-only) and actual `mockllm/model` token-usage behavior (`M1`).

---

## Files Intentionally NOT Modified (Boundaries Respected)

- `bobp/templates/` (Bob owns packaged templates; see follow-up table below)
- `tests/` (Neo owns tests; see follow-up table below)
- `bobp/` Python code, `Makefile`, `task.md`, `agents/tasks/`
- `docs/sprints/ARCH_INSPECT_EVAL.md` and historical sprint archives under `docs/sprints/` (note: Morpheus `M3` noted the `report.py -> snapshot.py` acyclic edge differs from the ARCH diagram — preserved untouched per Sprint closeout constraint)
- No commits, tags, version bumps, or pushes performed.

---

## Follow-Up List (Stale `bobp persona-eval` / `promptfoo` References & Deferred Notes)

Confirmed live via `git grep -n -E 'persona-eval|promptfoo|Promptfoo' bobp/templates/ tests/`:

### For Bob (`bobp/templates/` — then sync with `uv run bobp update .` + `uv run bobp diff .`)
| File | Lines | Stale Reference | Source Note |
|---|---|---|---|
| `bobp/templates/agents/docs/PERSONA_EVALUATION.md` | 3, 11, 18, 26–27, 44–45, 51–52, 58–59, 62, 66, 75, 81–84, 88, 92 | Full doc describes retired Promptfoo/TypeSafe Jev/`bobp persona-eval` runner | Switch N4 / `IEVAL-3.1` |
| `bobp/templates/agents/skills/judge/SKILL.md.txt` | 3, 10, 28, 30, 40, 46, 48, 50, 68 | Promptfoo/Jev workflow & `uv run bobp persona-eval` instructions | Switch N4 |
| `bobp/templates/agents/skills/prompt/SKILL.md.txt` | 13, 24, 56, 78, 82 | `bobp persona-eval` / `--list --json` references | Switch N4 |
| `bobp/templates/agents/skills/qa/SKILL.md.txt` | 47 | `bobp persona-eval <suite>` reference | Switch N4 |
| `bobp/templates/agents/skills/sec/references/dependencies.md` | 32 | Example mentions `"when promptfoo publishes a release that bumps glob"` | Switch N4 |

### For Neo (`tests/` & deferred non-blocking `bobp/eval/` notes)
| File | Lines | Note | Source Note |
|---|---|---|---|
| `tests/test_skill_spec.py` | 26 | Regex still lists `persona-eval` | Switch N4 / Morpheus M6 |
| `tests/test_tools_config.py` | 111, 120–123, 169 | Uses `"promptfoo"` as a generic nonexistent-tool fixture name (tests pass) | Morpheus M6 |
| `bobp/eval/workflow.py` / `report.py` | 191, 269 / 132–134 | Add direct unit test for `_tokens_from_usage({})` / absent `model_usage` without `meta["missing_usage"]` | Morpheus M1 |
| `bobp/eval/workflow.py` | 262, 351–355 | Simplify `is_mock_model` check (`M4`) and remove `scenario == "missing-scan"` branch (`M2`) | Morpheus M2, M4 |
| `bobp/eval/checks.py` | 305 | Pass `dir=tmp_dir` to `tempfile.TemporaryFile()` so anonymous stdout/stderr files live under `build/` | Trin #3 / Switch N1 / Morpheus M7 |
| `bobp/eval/snapshot.py` | 173–186 | Optional streaming cap in `_run_git()` | Switch N3 |
| `bobp/eval/{checks,snapshot,report}.py` | various | Optional DRY consolidation (`_digest`/`_canonical`/`_reject_dups`, `validate_path_chain`, `MOCK_MODEL`, top-level `stat`) | Morpheus M3 |

### For Cypher / Morpheus (Pre-Live Paid Benchmark Gate)
- **M5 (`bobp/eval/workflow.py:224-239`):** Before any `--allow-paid` comparative revision benchmark, inject the frozen 22 template file contents into `_build_stage_prompt()` (currently only label + 12-char SHA are included).
- **Trin UX Note #4:** Bare `bobp eval run --models mockllm/model` (without `--scenario`) returns `ERROR` / `JSONDecodeError` because `mockllm/model`'s default unconfigured text is not JSON (expected; `demo` attaches `custom_outputs`). Consider documenting clearly in UX/user docs when `PERSONA_EVALUATION.md` is updated by Bob.

### For Tank / Owner (Optional)
- **Sdist `tests/` inclusion (carried from `IEVAL-0.1`/`IEVAL-2.2`):** 32 pre-existing `tests/` files remain in sdist (excluded from wheel). Decide whether to add `prune tests` to `MANIFEST.in`.

---

## Grooming Gate Verdict

- **ACCURACY:** **PASS** — every claim traces directly to `ARCH_INSPECT_EVAL.md`, `IEVAL-1.2-uat.md`, `2026-12-20-inspect-eval-phase1.md`, `IEVAL-2.1-review.md`, `IEVAL-2.2-sdlc-check.md`, and live `git grep`.
- **USABILITY:** **PASS** — `docs/DECISIONS.md` provides indexed MADR entries; `docs/BENCHMARK.md` flags retirement above the fold; follow-ups are split cleanly by owner.
- **CONSISTENCY:** **PASS (with Bob follow-up)** — live `docs/` now aligns with `docs/SDLC.md` and `agents/PROJECT.md`; packaged `bobp/templates/` stale refs are explicitly queued for Bob rather than silently left undocumented.
- **SYNC:** **DEFERRED (by boundary)** — `bobp/templates/` was intentionally untouched per conductor delta; `uv run bobp diff .` clean from Tank `IEVAL-2.2`.
