# SDLC Conformance Check — `EE-7.1` (`evals-evolve`, Stage 3 Closeout)

- **Date:** 2027-01-02 (host wall clock `2027-01-01 23:22–23:24` local)
- **Reviewer:** Tank (`*devops sdlc-check`)
- **Target:** `bobp 0.9.2` (uncommitted Sprint `evals-evolve`, post-Phase 6 `EE-6.1`/`EE-6.2`/`EE-6.3`)
- **Verdict:** **PASS** (bounded to offline primary-checkout gates without `bobp make clean`; open gaps and pre-existing caveats documented below)

## Conformance Summary

| Check | Result | Evidence |
|---|---|---|
| `Makefile:181` help text tidied | PASS | Removed stale `(EE-1.1 adds ...)` → `(incl. --scenario/--control/--rules/--repeat/--transcript-dir/--tes-file/--skip-linters/--json-out)`; `Makefile EE-1.1: 0` |
| `pyproject.toml` & `uv.lock` | PASS | `requires-python = ">=3.15,<4"`; core `['Jinja2>=3.1']` only; `optional-dependencies = {'dev': ['pytest', 'build']}` (zero `evals` extra); `package-data` includes `'eval/tasks/**/*'`; `uv.lock` has 11 packages (`bobp`, `build`, `colorama`, `iniconfig`, `jinja2`, `markupsafe`, `packaging`, `pluggy`, `pygments`, `pyproject-hooks`, `pytest`) |
| `Makefile` vs `docs/SDLC.md` §3 | PASS | All 20 `help`-documented targets match §3 (`build`, `clean`, `deploy-forgejo`, `deps`, `distclean`, `eval`, `eval-setup`, `help`, `install`, `install-hooks`, `lint`, `lint-mermaid`, `release`, `security-scan`, `security-scan-python`, `security-scan-secrets`, `system-install`, `test`, `test-q`, `test-windows-clean`); zero `--no-git` in `Makefile`; `security-scan-secrets` runs 3 `gitleaks git` invocations (`--log-opts=HEAD`, `--pre-commit`, `--pre-commit --staged`) with `--redact --no-banner --ignore-gitleaks-allow .` |
| `uv run bobp make -vv help` | PASS | Exit `0` (verified tidied `eval` and `eval-setup` lines in `build/build.out`) |
| `uv run bobp make -vv eval-setup` | PASS | Exit `0` — all 8 tools available (`claude` `/home/drusifer/.local/bin/claude`, `codex` `/usr/bin/codex`, `gemini` `/usr/bin/gemini`, `uv` `/home/drusifer/.local/bin/uv`, `uvx` `/home/drusifer/.local/bin/uvx`, `git` `/usr/bin/git`, `make` `/usr/bin/make`, `gitleaks` `/home/drusifer/.local/bin/gitleaks`) |
| `uv run bobp make -vv test-q ARGS="-k 'not test_on_path_enforces_posix_x_ok_and_skips_relative_and_cwd_entries' -rs"` | PASS (1 deselected) | Exit `0`: **`632 passed, 12 skipped, 1 deselected, 610 subtests passed in 67.48s (0:01:07)`** (12 skips: 1 Windows mmap, 2 missing `mermaid_render/node_modules`, 2 opt-in `BOBP_LIVE_CLAUDE_COMPACT=1`, 3 native Windows cleanup, 4 `_winapi`). Offline test invariant upheld (zero live LLM/network/API-key calls). |
| `uv run bobp make -vv security-scan` | PASS | Exit `0`: `HEAD` (`138 commits scanned`, `9.41 MB` in `1.59s`, `no leaks found`); unstaged `--pre-commit` (`1 commits scanned`, `290.99 KB` in `326ms`, `no leaks found`); staged `--pre-commit --staged` (`0 commits scanned`, `0` in `234ms`, `no leaks found`); `tools/audit_gate.py` `pip-audit` over `--extra dev` (`audit gate passed at level 'high' (0 accepted advisories noted).`) |
| `uv run bobp make -vv build` & `OQ-6` Option B archive audit | PASS | Exit `0`: built `dist/bobp-0.9.2-py3-none-any.whl` and `dist/bobp-0.9.2.tar.gz` (`setuptools==84.2.1`) |
| `uv run bobp diff .` | PASS | Exit `0` (clean; zero drift) |
| `trace_rules.json` mirror parity | PASS | `bobp/tools/trace_rules.json` and `agents/tools/trace_rules.json` byte-equal (`2667` bytes); wheel `bobp/tools/trace_rules.json` also byte-matches |
| Scratch files & `.gitignore` | PASS | Scratch dirs/logs stay under `build/` (`build/briefs`, `build/build.out`, `build/eval*`, `build/pytest*`, `build/requirements-audit.txt`, `build/switch-ee62-*`, `build/trin-*`); `git check-ignore -v` confirmed `.venv`, `node_modules/`, `build`, `dist`, and `.claude/settings.local.json` are ignored |
| Protected files & CI workflow | PASS | `git diff --stat -- bobp/__init__.py bobp/tools/_hook_layout.py bobp/tools/make.py .github/workflows/release.yml` is empty (all 4 untouched); `bobp/__init__.py` remains `__version__ = "0.9.2"`; `.github/workflows/release.yml` keeps read-only default `permissions:`, commit-SHA pinned actions, and `id-token: write` solely on `publish` |
| `docs/SDLC.md` §6 compliance | PASS | Mechanism approvals recorded (`evals-evolve` `OQ-1`..`OQ-6` and `security-scan-secrets` 2027-01-01); zero commits, pushes, tags, version bumps, or `.git/refs/t3/*` touches |

## Archive Hygiene (`OQ-6` Option B)

- **Wheel** `dist/bobp-0.9.2-py3-none-any.whl` (**161 entries**):
  - `eval_suites`: `[]`, `hidden`: `[]`, `tests`: `[]`, `node_modules`: `[]`
  - `eval/tasks`: `bobp/eval/tasks/interval_merge.json`, `bobp/eval/tasks/ledger/brief.json`, `bobp/eval/tasks/ledger/rules_bob.json`, `bobp/eval/tasks/ledger/rules_control.json`, `bobp/eval/tasks/ledger/workspace_Makefile.in`
  - `eval/*.py`: all 8 modules (`__init__.py`, `audit.py`, `checks.py`, `orchestrator.py`, `report.py`, `scenarios.py`, `scoring.py`, `workspace.py`)
  - `METADATA`: `Name: bobp`, `Version: 0.9.2`, `Requires-Python: <4,>=3.15`, `Requires-Dist: Jinja2>=3.1`, `Provides-Extra: dev`, `Requires-Dist: pytest; extra == "dev"`, `Requires-Dist: build; extra == "dev"`
- **Sdist** `dist/bobp-0.9.2.tar.gz` (**270 entries**):
  - `eval_suites`: `[]`, `hidden`: `[]`, `node_modules`: `[]`
  - `tests` entries: `40` (pre-existing sdist behavior documented in `docs/SDLC.md` §7; excluded from wheel)
  - `eval/tasks`: `interval_merge.json`, `ledger/`, and all 4 `ledger/*` files (`brief.json`, `rules_bob.json`, `rules_control.json`, `workspace_Makefile.in`)
  - `bobp/tools/trace_rules.json` present
- **Repo-only `eval_suites/ledger/hidden/`** (excluded from both archives): `canary.json`, `test_act1_acceptance.py`, `test_act2_acceptance.py`.

## Not Run / Retained Gaps & Pre-Release Flags

1. **`bobp make clean` NOT run on primary checkout:** Preserved `.venv/` and `build/` evidence per `EE-7.1` guardrail and `docs/SDLC.md` §9 (run `clean` only in a disposable copy or from outside the project `.venv`).
2. **`bobp make lint` (Mermaid) NOT run:** No Mermaid diagram source changes in `EE-7.1`; `bobp/tools/mermaid_render/node_modules` is absent on this checkout (2 tests skipped accordingly).
3. **Pre-existing host `mise` shim test deselected:** `tests/test_windows_portability.py::...::test_on_path_enforces_posix_x_ok_and_skips_relative_and_cwd_entries` was deselected via `-k` (host `mise` shim behavior — host `mise` config intentionally not edited).
4. **Retained `security-scan-sast` GAP:** No automated SAST scanner is configured in `bobp make security-scan` for `Python`, `Makefile/sh`, or `JS/ESM` (covered manually in Switch Gate 5a reviews; Mermaid tools have no npm lockfile).
5. **Untracked-file caveat for `gitleaks git --pre-commit`:** Unstaged working-tree scans inspect tracked diffs; brand-new untracked files are scanned upon staging (`--pre-commit --staged`) and commit via `.githooks/pre-commit`. Unrelated branches, tags, remotes, and local `refs/t3/*` checkpoints are excluded from `HEAD`-scoped repo scans.
6. **Stale archives in `dist/` (NOT deleted — flag before release):** `dist/bobp-0.7.0-py3-none-any.whl`, `dist/bobp-0.7.0.tar.gz`, `dist/bobp-0.7.1-py3-none-any.whl`, and `dist/bobp-0.7.1.tar.gz` remain alongside `0.9.2` archives in git-ignored `dist/`. Remove stale archives before any manual release/publish step (note `.github/workflows/release.yml` builds fresh on a clean runner).
7. **Minor non-blocking `.gitignore` cleanup note:** `.gitignore:31` still carries legacy `!bobp/tools/persona_eval_assets/package-lock.json` (harmless; candidate for a future housekeeping pass).
8. **Deferred owner items:** Live subscription eval runs (`claude`/`codex`/`gemini`), `codex exec resume -c sandbox_mode` runtime verification, `gemini --list-sessions` live smoke, and Windows `EE-7.1` execution were not run in this offline Linux conformance pass.
