# Phase 0: Build Environment & Dependencies

**Goal**: Prepare `pyproject.toml`, `MANIFEST.in`, `uv.lock`, `.venv`, `Makefile`, `security-scan-python`, `docs/SDLC.md`, and `agents/PROJECT.md` for optional `bobp[evals]` (`inspect-ai`) and removal of Promptfoo/npm evals.

## Acceptance criteria

- `pyproject.toml` keeps core runtime deps at `Jinja2>=3.1` only and adds unpinned `[project.optional-dependencies].evals = ["inspect-ai"]` (`STORY-IEVAL-1` AC 1–2, `ADR-IEVAL-5`).
- `uv.lock` resolves `inspect-ai` cleanly from binary wheels on Python 3.15 (Linux `aarch64` and Windows `x86_64`) and is synced into `.venv` (`uv sync --extra dev --extra evals`).
- `pyproject.toml` replaces `tools/persona_eval_assets/*.json` with `eval/tasks/*.json` in package-data and removes `tools/persona_eval_assets/node_modules/*` excludes; `MANIFEST.in` removes `prune bobp/tools/persona_eval_assets/node_modules`.
- `Makefile` replaces `install-evals` -> `eval-setup` and `benchmark-eval` -> `eval`, removes `security-scan-npm` from `.PHONY` and `security-scan`, and expands `security-scan-python` to export `--extra dev --extra evals` (`STORY-IEVAL-1` AC 7–8, Switch Gate 2b check #8).
- `security-scan-secrets` (`gitleaks`) and `.githooks/pre-commit` remain unchanged with zero ignores/allowlists.
- `docs/SDLC.md` and `agents/PROJECT.md` reflect `bobp[evals]`, `bobp eval`, updated Make targets, and removal of Node/Promptfoo eval prerequisites.
- `uv run bobp make build` emits wheel/sdist with zero `node_modules` and `uv run bobp make security-scan-python` passes.

## Constraints

- Do NOT delete `bobp/tools/persona_eval_assets/` in Phase 0 (Neo deletes it alongside flat `persona_eval*.py` modules in Phase 1).
- Do not modify `bobp/` Python source, `tests/`, `tools/mermaid_validate/`, or `bobp/__init__.py`.
- Do not run `pip install` or `uv add` ad hoc outside `pyproject.toml`/`uv.lock`.

## Dependencies

- Design gates cleared: Smith Gate 2 (`APPROVE`) and Switch Gate 2b (`No blocking findings`).
