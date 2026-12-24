- [x] **IEVAL-0.1:** Add unpinned `evals = ["inspect-ai"]` to `pyproject.toml` (keeping core deps at `Jinja2>=3.1` only), update `[tool.setuptools.package-data]` (`tools/persona_eval_assets/*.json` -> `eval/tasks/*.json`) and remove `tools/persona_eval_assets/node_modules/*` excludes, remove `prune bobp/tools/persona_eval_assets/node_modules` from `MANIFEST.in`, regenerate `uv.lock` and sync `.venv` (`uv sync --extra dev --extra evals`), update `Makefile` (`eval-setup`, `eval`; remove `install-evals`/`benchmark-eval`/`security-scan-npm`; expand `security-scan-python` to `uv export --extra dev --extra evals --no-hashes --no-emit-project`), keep `security-scan-secrets` (`gitleaks`) and `.githooks/pre-commit` unchanged, and update `docs/SDLC.md` + `agents/PROJECT.md`. Do NOT delete `bobp/tools/persona_eval_assets/` yet (Neo deletes it in Phase 1).
  (*Owner: Tank | Level: L2 | Trace: STORY-IEVAL-1 AC1,2,7,8; ADR-IEVAL-5; ARCH §7; Switch Gate 2b check #8 | Verification: `uv run bobp make build` emits wheel/sdist with zero `node_modules`, `uv run bobp make security-scan-python` passes, and `uv lock` + `docs/SDLC.md` + `agents/PROJECT.md` match*)

```bobp-handoff
{"version": 2, "loop": "phase-0", "kind": "sprint", "step": "1 - build environment & SDLC bootstrap",
 "output": "Updated pyproject.toml, MANIFEST.in, uv.lock, .venv, Makefile, docs/SDLC.md, agents/PROJECT.md with passing build and security-scan-python",
 "next": "IEVAL-1.1 (Neo)"}
```

## Result
PASS — Tank verified build, `security-scan-python`, `uv.lock`, and `docs/SDLC.md`/`agents/PROJECT.md` updates.
