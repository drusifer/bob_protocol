# Sprint EVAL_CLI: KISS CLI Harness Evaluation Runner

- **Goal**: Drop `inspect-ai` (`bobp[evals]`) and replace `bobp/eval/{workflow,snapshot}.py` with a minimal, zero-extra-dependency CLI harness runner (`bobp/eval/workspace.py`) that sets up an isolated `build/eval` workspace (installing `bobp` and running `bobp install .`), invokes real subscription-backed CLI harnesses (`claude`, `codex`, `gemini` headless) or an offline argv `--cmd` stub, and scores/reports runs via simplified `report.py` and unchanged `checks.py`.
- **Tier**: Tier 2 (Pivot / Maintenance)
- **Branch**: `sprint-inspect-eval`
- **Architecture**: `docs/sprints/ARCH_EVAL_CLI.md` (`ADR-ECLI-1`..`4`, superseding `docs/sprints/ARCH_INSPECT_EVAL.md`)
- **Prior Sprint**: Archived at `docs/sprints/inspect-eval/` (all 9 `IEVAL-*` tasks `[x]`)

## Rules binding every task

- Always invoke `uv run bobp` (never bare `bobp`); run project targets through `uv run bobp make <target>`.
- Core `[project].dependencies` stays `Jinja2>=3.1` only; zero `evals` optional extra and zero `inspect-ai` anywhere in `pyproject.toml`, `uv.lock`, `.venv`, or `bobp/eval/`.
- Real CLI harnesses (`claude`, `codex`, `gemini` headless) run on the user's personal subscription — never require, store, or log API keys.
- All automated verification uses `--dry-run` or argv `--cmd` offline stubs; no paid/live LLM invocations during automated test runs.
- Keep all eval workspaces, scratch files, logs, and reports under project-local `build/`, never `/tmp`.
- Reuse `bobp/eval/checks.py` unchanged and reuse `bobp/tools/_common.py` / `bobp/tools/_tools.py` safe helpers; do not duplicate `safe_*` logic.
- Edit packaged templates under `bobp/templates/` first, then sync with `uv run bobp update .` and verify with `uv run bobp diff .`.
- Do not touch `agents/tasks/backlog/` (9 `[ ]` items), `tools/mermaid_validate/`, `bobp/__init__.py` (`__version__`), or `agents/.bobp-inventory`.
- Do not commit, bump version, tag, or push without explicit user direction.
- Gate order: Phase 0 (`ECLI-0.1`, `ECLI-0.2`) -> Phase 1 (`ECLI-1.1`) -> Phase 2 (`ECLI-2.1`, `ECLI-2.2`) -> Phase 3 (`ECLI-3.1`, `ECLI-3.2`).
