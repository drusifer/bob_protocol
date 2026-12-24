# SDLC & Build Conformance Check: `bobp/eval/` (`IEVAL-2.2`)

- **Verdict:** **PASS** (all checks green; pre-existing sdist `tests/` inclusion noted honestly)
- **Date / Owner:** 2026-12-20 / Tank (DevOps Engineer)
- **Task:** `IEVAL-2.2` (`*devops sdlc-check`, Phase 2 Step 2)
- **Trace:** `STORY-IEVAL-1` AC2, AC7; `docs/SDLC.md` §10
- **Root Make slot:** Released upon handoff

---

## Changes Applied (`M8` + Active-Doc Parity)

1. **`Makefile` (M8 fix — `--inexact` on `install`):**
   - Verified `uv 0.13.0` behavior: `uv sync` defaults to **exact** sync (removes extraneous packages unless `--inexact` is passed), while `uv run` defaults to **inexact** sync (it does not accept `--inexact` and does not uninstall extras unless `--exact` is passed).
   - Updated `install:` (`Makefile:168-169`) from `uv sync $(UV_PY) --extra dev` to `uv sync $(UV_PY) --inexact --extra dev` (and updated its help description).
   - Kept `--locked` **removed** per explicit 2026-12-20 user latest-by-default decision (Switch N2 NOT reverted).
   - Because `test`, `test-q`, `build`, and `security-scan-python` depend on `install`, adding `--inexact` ensures none of them silently uninstall `inspect-ai` when `bobp[evals]` is installed, while core-only fresh clones still install only `dev` without forcing `inspect-ai`.
2. **`docs/SDLC.md`:**
   - Updated §3 `install` and `test`/`test-q` rows and §10 conformance command for `--inexact --extra dev` and explicit no-`--locked` latest-by-default policy.
   - Marked retired legacy subsections in §4 (2026-12-19 Promptfoo checkpoint), §5 (`bwrap` / `EVAL-L` / `probe-eval-linux`), §9 (Promptfoo/TypeSafe and `bobp persona-eval`), and §10 (disposable EVAL exception) unambiguously as **Historical (retired 2026-12-20)** audit context — zero stale legacy commands remain presented as active instructions.
   - Prepended `Phase 2 (IEVAL-2.2)` verification footer.
3. **`agents/PROJECT.md`:**
   - Updated `bobp make install` command row (`--inexact --extra dev`), replaced `persona-eval reports/workspaces` with `bobp eval reports/workspaces`, and replaced the stale active Promptfoo/TypeSafe/`bwrap` bullet under `Known traps` with the retired-notice pointing to `bobp/eval/` (`inspect-ai`) and historical `docs/BENCHMARK.md`.

---

## Verification Evidence

| Check | Command / Inspection | Result |
|---|---|---|
| **Mirror parity** | `uv run bobp diff .` | **PASS** — zero drift |
| **Build archives** | `uv run bobp make build` | **PASS** (exit 0) — `bobp-0.7.1-py3-none-any.whl` and `bobp-0.7.1.tar.gz` built |
| **Wheel contents** | `zipfile` over `dist/bobp-0.7.1-py3-none-any.whl` | **149 entries**; `bobp/eval/{__init__,checks,report,snapshot,workflow}.py` + `bobp/eval/tasks/interval_merge.json` **present**; `persona_eval*`: **0**, `node_modules`: **0**, `promptfoo`: **0**, `eval_runtime`: **0**, `tests/`: **0**; METADATA: `Requires-Python: <4,>=3.15`, `Requires-Dist: Jinja2>=3.1`, `Provides-Extra: dev` (`pytest`, `build`), `Provides-Extra: evals` (`inspect-ai`) |
| **Sdist contents** | `tarfile` over `dist/bobp-0.7.1.tar.gz` | **248 entries**; `bobp/eval/{__init__,checks,report,snapshot,workflow}.py` + `bobp/eval/tasks/interval_merge.json` **present**; `persona_eval*`: **0**, `node_modules`: **0**, `promptfoo`: **0**, `eval_runtime`: **0**; **Note:** pre-existing `tests/` directory (**32 entries**) remains in sdist (`MANIFEST.in` has no `prune tests`, already documented in `docs/SDLC.md` §7) |
| **`inspect-ai` preserved across `build`** | `uv run --python 3.15 --managed-python --no-sync python -c "import inspect_ai; ..."` | **PASS** — `inspect_ai 0.3.298` intact after `bobp make build` |
| **Eval tests via `bobp make test-q`** | `uv run bobp make test-q ARGS="-k 'test_eval_workflow or test_eval_cli' -rs"` | **PASS** (exit 0) — **`14 passed, 534 deselected, 24 subtests passed in 7.76s`**, **0 skipped** (all 6 `inspect_ai`-backed tests ran) |
| **`pyproject.toml` / `uv.lock` / LF parity** | Read-only check script | **PASS** — all 6 files LF-only (`CR=0`); `uv.lock` locks `inspect-ai == 0.3.298` with `typesafe-sdk`/`promptfoo`/`persona-eval`/`persona_eval` all `False`; `Makefile` has zero `--locked` |

---

## Manifest & Lockfile Alignment

- `pyproject.toml`: core `dependencies = ["Jinja2>=3.1"]`, `evals = ["inspect-ai"]`, `dev = ["pytest", "build"]`, `package-data` includes `eval/tasks/*.json`, `packages.find` excludes `tests*` / `*node_modules*`.
- `MANIFEST.in`: prunes `bobp/tools/mermaid_render/node_modules`, excludes `__pycache__ *.pyc *.pyo */node_modules/*` (no `prune tests`; pre-existing sdist `tests/` noted honestly).
- `Makefile`: `install` (`--inexact --extra dev`), `eval-setup`, `eval`, `test`, `test-q`, `build`, `security-scan-python` (`--extra dev --extra evals`), `security-scan-secrets` (`gitleaks`), `install-hooks` intact; zero `--locked`, zero `install-evals`/`benchmark-eval`/`security-scan-npm`/`probe-eval-linux`.
- `uv.lock`: `inspect-ai 0.3.298`, zero Promptfoo/TypeSafe/legacy packages.
- `.github/workflows/release.yml`, `.githooks/pre-commit`, `bobp/__init__.py` (`__version__`), `task.md`, and `agents/tasks/` untouched; no commit/push performed.

---

## Notes for Follow-Up

- **Optional owner decision (carried from Phase 0):** whether to add `prune tests` to `MANIFEST.in` to exclude the 32 pre-existing `tests/` files from the sdist (already excluded from wheels).
- **Non-blocking `IEVAL-2.1` / `IEVAL-1.3` items outside Tank scope:** M1–M7 (Neo/Oracle/Bob) and M5 (inject frozen template contents into `_build_stage_prompt` before any live `--allow-paid` comparative benchmark).
- **Next gate:** `IEVAL-3.1` (`@Oracle *ora groom`).
