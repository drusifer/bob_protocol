# Sprint Launch & Retrospective Disposition — `INSPECT_EVAL` (`IEVAL-3.3`)

- **Date:** 2026-12-20
- **Owner:** Cypher (Product Manager)
- **Task:** `IEVAL-3.3` (`*pm launch INSPECT_EVAL`, Phase 3 Step 3)
- **Verdict:** **LAUNCH-READY — ACCEPTED FOR OFFLINE `mockllm/model` SCOPE** *(commit, version bump, tag, push, backlog disposition, and any live `--allow-paid` runs remain explicit owner decisions)*
- **Branch:** `sprint-inspect-eval` (uncommitted working tree; base `bobp 0.7.1` untouched)
- **Next Handoff:** `@Mouse *sm done INSPECT_EVAL`

---

## 1. Executive Summary & Product Verdict (`*pm review`)

Sprint `INSPECT_EVAL` replaced the flat `bobp/tools/persona_eval*.py` modules and Promptfoo/Node/npm wrapper sandwich with a cohesive, Python-only `bobp/eval/` package powered by `inspect-ai` under the optional `bobp[evals]` extra. All 6 user stories (`STORY-IEVAL-1`..`6`) are verified for offline `mockllm/model` execution, with zero open P0 defects and zero Critical/High/Medium security findings.

| Story | Summary | Key Verification Evidence | Status |
|---|---|---|---|
| `STORY-IEVAL-1` | Core `Jinja2>=3.1` only, optional unpinned `bobp[evals]` (`inspect-ai`), legacy Promptfoo/Node removal, `bobp eval` CLI | `pyproject.toml` core `Jinja2>=3.1` only; `evals = ["inspect-ai"]` (`inspect-ai==0.3.298` in `uv.lock`); `persona_eval*`/`persona_eval_assets`/`eval_runtime.py`/14 obsolete test files deleted; wheel 149 entries (0 legacy/tests/`node_modules`); `bobp persona-eval` exits `1` listing `eval`; `bobp eval setup` exits `0` with zero auto-install; `security-scan-python` audits `--extra dev --extra evals` (`IEVAL-0.1`, `IEVAL-1.2`, `IEVAL-1.3`, `IEVAL-2.2`, `IEVAL-3.2`). | **VERIFIED** |
| `STORY-IEVAL-2` | Reproducible snapshot capture from Git revisions or packaged `bobp/templates/` with safe-I/O checks | 22-file allowlist, `git rev-parse --verify --end-of-options`, SHA/mode `100644` validation, `_common.py`/`_tools.py` reuse, traversal/symlink/oversize refusal (`IEVAL-1.2`, `IEVAL-1.3`, `IEVAL-2.1`, `IEVAL-3.2`). | **VERIFIED** |
| `STORY-IEVAL-3` | Multi-model × revision × repeat (`epochs=N`) 15-stage workflow via `eval_set`, gated by `--allow-paid` | `eval_set` 2×2 matrix + single-scan spy tests pass; exact `mockllm/model` check blocks paid/substring models with exit `2` (`D1` closed); secret redaction verified in `.eval` zip members (`IEVAL-1.2`, `IEVAL-1.3`, `IEVAL-2.1`). *(Note: `M5` tracks injecting full frozen template text into `_build_stage_prompt()` before any live paid comparative run.)* | **VERIFIED (offline)** |
| `STORY-IEVAL-4` | Plain-English `merge_intervals` task, cross-platform `-I -S` subprocess check, 4-rule AST SAST (0–100) | 30 cases, zero `"endpoints"` jargon in user prompt; clean env, 5s timeout, 64 KiB output cap, process-group `SIGKILL` (POSIX) / `.kill()` (Windows); 4 AST rules, `null`/`N/A` on unavailable scan (`IEVAL-1.2`, `IEVAL-1.3`, `IEVAL-3.2`). | **VERIFIED** |
| `STORY-IEVAL-5` | Offline credential-free `mockllm/model` demo and deterministic tests under `build/` | All 11 offline `demo` scenarios pass live with `[SYNTHETIC — mockllm/model, not a live benchmark]` header + per-row `SYNTHETIC` labels; zero network/credentials; scratch confined to `build/` (`IEVAL-1.2`, `IEVAL-3.2`). | **VERIFIED** |
| `STORY-IEVAL-6` | Standard `.eval` logs viewable via loopback `inspect view` + CLI table & `schema_version: 1` JSON report | `bobp eval report` matches `demo` output; `N/A` (CLI) / `null` (JSON) distinct from `0`/`PASS`/`100`; `inspect view` default host verified `127.0.0.1` with safe path quoting (`IEVAL-1.2`, `IEVAL-1.3`, `IEVAL-3.2`). | **VERIFIED** |

---

## 2. Gate Sign-Off Trail

All mandatory Tier 1 gates passed in sequence:

| Stage / Gate | Owner | Artifact / Evidence | Verdict |
|---|---|---|---|
| Stage 1 Gate 1 (Stories) | Smith | `agents/smith/INSPECT_EVAL-gate1-review.md` (`rubric STORIES: OUT..DESIGN=PASS`) | **APPROVE** |
| Stage 1 Gate 2 (Architecture) | Smith | `agents/smith/INSPECT_EVAL-gate2-review.md` (`rubric ARCH: BOUND..FEAS=PASS`) | **APPROVE** |
| Stage 1 Gate 2b (Security Design) | Switch | `agents/switch/reviews/2026-12-20-inspect-eval-design.md` | **No blocking findings** |
| Stage 1 Step 3a (Sprint Plan) | Morpheus | `agents/CHAT.md` (`rubric PLAN: SIZE..LEVEL=PASS`) | **APPROVE** |
| Phase 0 (`IEVAL-0.1`, SDLC/Deps) | Tank | `docs/SDLC.md` Phase 0 footer (`uv.lock`, `Makefile`, `pyproject.toml`, `security-scan-python`) | **PASS** |
| Phase 1 (`IEVAL-1.1`, Impl + `D1` fix) | Neo | `bobp/eval/` (1,888 LOC) + `tests/test_eval_*.py` (771 LOC) + `bobp/cli.py` exit-code fix | **DONE** |
| Phase 1 (`IEVAL-1.2`, QA UAT) | Trin | `agents/trin/IEVAL-1.2-uat.md` (31p/0s/38sub; 11 mockllm demos; `D1` re-verified closed) | **PASS** |
| Phase 1 Gate 5a (`IEVAL-1.3`, Security) | Switch | `agents/switch/reviews/2026-12-20-inspect-eval-phase1.md` (Gate 2b #1–#8 PASS; 0 blocking; Low N1–N2, Info N3–N4) | **No blocking findings** |
| Phase 2 (`IEVAL-2.1`, Code/Arch Review) | Morpheus | `agents/morpheus/IEVAL-2.1-review.md` (`rubric LOOP_IMPL: TFIRST..BUDGET=A`; M1–M8 non-blocking) | **APPROVE** |
| Phase 2 (`IEVAL-2.2`, SDLC Check) | Tank | `agents/tank/IEVAL-2.2-sdlc-check.md` (M8 fixed with `--inexact`; `--locked` kept removed; wheel/sdist/diff PASS; `test-q` 14p/24sub/0s) | **PASS** |
| Phase 3 (`IEVAL-3.1`, Doc Grooming) | Oracle | `agents/oracle/IEVAL-3.1-grooming.md` (`docs/DECISIONS.md` ADR-IEVAL-1..6, `docs/BENCHMARK.md` retired banner, `docs/LESSONS.md` +3 lessons) | **PASS** |
| Phase 3 (`IEVAL-3.2`, Live E2E UX) | Smith | `agents/smith/IEVAL-3.2-ux-test.md` (17/17 live probes PASS; `LOOP_UAT: REALIS=S MATRIX=A ERGON=S DEFECT=A GOAL=S`; P1–P4 polish) | **APPROVE** |

---

## 3. Key Delivery Numbers

- **Legacy code removed:** **16,463 lines deleted** in Phase 1 audit (`IEVAL-2.1`: 8 `bobp/tools/persona_eval*.py` modules incl. Jev, entire `bobp/tools/persona_eval_assets/` incl. 9,674-line `package-lock.json`, `tools/eval_runtime.py`, `bwrap` checks, and 14 obsolete test files). *Full tracked-file `git diff --shortstat` at closeout (incl. Phase 2–3 doc edits): `91 files changed, 2,217 insertions(+), 16,736 deletions(-)` (untracked new `bobp/eval/`, `tests/test_eval_*.py`, and `docs/DECISIONS.md` are separate).*
- **New subsystem:** `bobp/eval/` **1,888 LOC** (1,852 Python + 36 JSON across 5 acyclic modules + `interval_merge.json`), zero top-level `inspect_ai` imports, reuses `_common.py` and `_tools.py`.
- **Dependencies:** Core `[project].dependencies` remains **`Jinja2>=3.1` only**. Optional `evals = ["inspect-ai"]` unpinned in `pyproject.toml`, locked to **`inspect-ai==0.3.298`** in `uv.lock` (89 locked packages, **0 sdist-only** — 100% binary wheels on Python 3.15 Linux `aarch64` + Windows `x86_64`).
- **Performance:** `bobp eval demo --scenario good` executes the 15-stage offline workflow in **~0.8s** (`0.78–0.80s` measured; **~4.0–4.3s** CLI cold-to-exit via `uv run bobp`).
- **Verification:** `bobp make test` baseline `529 passed, 18 skipped, 494 subtests` (before `M8` `--inexact` fix); eval suites `31 passed, 0 skipped, 38 subtests` (11.38s); post-`M8` `bobp make test-q` `14 passed, 24 subtests, 0 skipped` (7.76s, `inspect-ai 0.3.298` preserved); `bobp diff .` **0 drift**; wheel **149 entries** / sdist **248 entries**.
- **Security:** `gitleaks` scanned **302 commits, 0 leaks** (plus `gitleaks dir` diff scan: 0 leaks); `pip-audit` gate passed at level **`high`** across **88 exported Python packages** (incl. `inspect-ai==0.3.298`, **0 accepted advisories**). Known pre-existing SAST gap documented (no Python/JS/Makefile SAST scanner; manual review performed).

---

## 4. Sprint Retrospective (Compact)

### What Went Well
- **Clean architectural simplification:** Dropping Promptfoo/Node/`bwrap` eliminated 16,463+ legacy lines, the 9,674-line npm lockfile, cross-platform container blockers, and the `security-scan-npm` surface in one cohesive sprint.
- **Fast, honest feedback loops:** Offline `mockllm/model` enabled 11 deterministic scenarios in `<1s` each (plus 17 live UX probes by Smith) at $0 cost with strict `N/A`/`null` and `SYNTHETIC` labeling.
- **High-signal independent gates:** Every defect surfaced *before* closeout (`D1` in Trin UAT, `M8` in Morpheus review, `M5` flagged proactively ahead of future live paid runs).
- **Zero dependency bloat:** Core stays `Jinja2>=3.1`; `inspect-ai` resolves strictly from binary wheels on Python 3.15.

### What Slipped / Lessons Learned
- **`D1` (`bobp/cli.py` exit-code swallowing):** `bobp/cli.py` discarded `module.main()`'s integer return code (`0`/`1`/`2`), so every `bobp eval` error exited `0` on the real CLI because unit tests called `eval_cli.main()` directly. Fixed in attempt 1; lesson recorded in `docs/LESSONS.md`.
- **`M8` (`uv sync` exactness default):** Core `Makefile` `install` ran `uv sync --extra dev` without `--inexact`, silently uninstalling `inspect-ai` and skipping 6 eval tests during `bobp make test`. Fixed by Tank in `IEVAL-2.2` while preserving the user's `--locked` removal decision; lesson recorded in `docs/LESSONS.md`.
- **`M5` (pre-live prompt injection gap):** `_build_stage_prompt()` passes snapshot label + 12-char SHA rather than the captured 22 template file contents. Harmless for offline `mockllm/model` harness verification, but must be fixed before any comparative `--allow-paid` revision benchmark.
- **LOC estimate miss:** `bobp/eval/` landed at 1,888 LOC vs Morpheus's ~550 estimate (~3.4×), driven largely by Gate 2b hardening, argparse epilogs, and 11 offline mock scenarios. Clean and acyclic; ~120–160 LOC of DRY cleanup deferred (`M3`).

---

## 5. Superseded Backlog Items — Explicit Owner Decision Requested

> [!IMPORTANT]
> Per sprint rules, **no backlog files were edited or deleted**. Below are recommendations for the owner's decision (then `@Mouse *sm update` / archive as approved).

| Item ID | Prior Purpose (Pre-`INSPECT_EVAL`) | Status After Sprint `INSPECT_EVAL` | PM Recommendation |
|---|---|---|---|
| **`EVAL-L`** | Native Linux `bwrap` / `probe-eval-linux` / Docker namespace acceptance for legacy Promptfoo candidate runner | **Superseded** — `bwrap`, Docker/WSL route, and `probe-eval-linux` are deleted; `bobp/eval/` uses plain `python -I -S` subprocess cross-platform. | **Retire / Close** (preserve historical notes under `docs/sprints/` & `agents/tank/`). |
| **`EVAL-8`** | Independent Trin QA acceptance for legacy Promptfoo/EVAL (`bwrap`, Windows unsupported correctness) | **Superseded** — Legacy Promptfoo runner and `test_benchmark_*` suites are deleted; replaced by verified `IEVAL-1.2` UAT PASS. | **Retire / Close** |
| **`EVAL-9`** | Independent Switch security gate for legacy Promptfoo/`bwrap` / SEC-025 | **Superseded** — Legacy runner/sandbox deleted; replaced by verified `IEVAL-1.3` (`No blocking findings`, 88 packages incl. `inspect-ai==0.3.298`). | **Retire / Close** |
| **`DOCTOR-1`** | Extend `bobp doctor` to detect/remediate pinned Promptfoo `0.126.0` + Linux `bwrap`, **and** warn on shadowed/stale global `bobp` installs | **Partially superseded** — Promptfoo `0.126.0` and `bwrap` detection are obsolete; shadowed/stale global `bobp` detection remains useful. | **Trim scope** to shadowed/stale global `bobp` detection only (drop Promptfoo & `bwrap` checks). |

---

## 6. Non-Blocking Follow-Up Backlog Candidates (By Owner)

### Bob (`bobp/templates/` + `uv run bobp update .` / `diff .`)
- Clean stale `bobp persona-eval` / `promptfoo` / Jev references flagged in Switch `N4` and Oracle `IEVAL-3.1`:
  - `bobp/templates/agents/docs/PERSONA_EVALUATION.md` (document new `bobp eval` + bare `run --models mockllm/model` note from Trin #4)
  - `bobp/templates/agents/skills/judge/SKILL.md.txt`
  - `bobp/templates/agents/skills/prompt/SKILL.md.txt`
  - `bobp/templates/agents/skills/qa/SKILL.md.txt`
  - `bobp/templates/agents/skills/sec/references/dependencies.md`

### Neo (`bobp/eval/` & `tests/`)
- **`M5` (required before any `--allow-paid` comparative run):** Inject the 22 frozen template file contents into `_build_stage_prompt()` (`bobp/eval/workflow.py:224-239`) so live models execute under the evaluated revision's actual instructions.
- **UX Polish (`IEVAL-3.2`):**
  - `P1`: `report --json` vs `--json-out FILE` (`allow_abbrev=False` or add `--json` stdout output).
  - `P2`: Add `Wrote JSON report: <file>` confirmation line for `--json-out`.
  - `P3`: Avoid mid-path truncation on `snapshot --dir` missing-path errors and hint that only packaged `bobp/templates/` is supported.
- **Code & Test Hygiene (`IEVAL-2.1` / `IEVAL-1.3` / `IEVAL-1.2`):**
  - `M1`: Add unit test exercising `_tokens_from_usage({})` / absent `model_usage` without `meta["missing_usage"]`.
  - `M2`: Remove `scenario == "missing-scan"` branch inside solver (`workflow.py:351-355`).
  - `M3`: Optional DRY cleanup (`_digest`/`_canonical`/`_reject_dups`, `validate_path_chain`, `MOCK_MODEL`, top-level `stat`).
  - `M4`: Reuse `is_mock_model(str(model))` cleanly (`workflow.py:262`).
  - `M6`: Clean stale `persona-eval` regex in `tests/test_skill_spec.py:26` and `"promptfoo"` fixture string in `tests/test_tools_config.py`.
  - `M7` / `N1`: Pass `dir=tmp_dir` (or `scratch_root`) to `tempfile.TemporaryFile()` (`checks.py:305`).
  - `N3`: Optional streaming cap in `snapshot.py:173-186` `_run_git()`.

### Tank / Owner (Optional)
- **Sdist `tests/` inclusion:** Decide whether to add `prune tests` to `MANIFEST.in` (32 pre-existing `tests/` files remain in sdist; wheels exclude them).
- **Doc note (`P4` / Gate 2 #3):** Historical `docs/sprints/ARCH_INSPECT_EVAL.md` omits a dedicated `missing git` row in the failure-modes table and shows an older diagram edge for `report.py -> snapshot.py` (leave archive unchanged unless owner wants an addendum).

### Owner Decisions Required
1. **Backlog disposition:** Confirm retiring `EVAL-L`, `EVAL-8`, `EVAL-9` and trimming `DOCTOR-1` to shadowed/stale global `bobp` detection only.
2. **Git / Release:** Authorize committing `sprint-inspect-eval`, merging/pushing, and whether/when to bump `bobp/__version__` (`0.7.1`) for release (`docs/SDLC.md` §6/§7).
3. **Optional live paid matrix:** Decide if/when to schedule a follow-up sprint to implement `M5` and run an authorized `--allow-paid` comparative benchmark across revisions/models.
