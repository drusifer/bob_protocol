- [x] **ECLI-0.1:** Remove `evals = ["inspect-ai"]` from `pyproject.toml`, regenerate `uv.lock`, uninstall `inspect-ai` from `.venv`, and update `Makefile` (`eval-setup`, `eval`, `security-scan-python`) and `docs/SDLC.md` to reflect zero optional eval extra and the CLI harness runner workflow.
  (*Owner: Tank | Level: L2 | Trace: User decision 2026-12-20; ARCH_EVAL_CLI.md | Verification: `pyproject.toml` and `uv.lock` have zero `inspect-ai` refs, `uv run python -c "import inspect_ai"` fails in `.venv`, and `Makefile` + `docs/SDLC.md` reflect the CLI runner targets*)

```bobp-handoff
{"version": 2, "loop": "phase-0", "kind": "sprint", "step": "1 - dependency & SDLC cleanup",
 "output": "Updated pyproject.toml, uv.lock, .venv (inspect-ai removed), Makefile, and docs/SDLC.md",
 "next": "ECLI-1.1 (Neo)"}
```

## Result
PASS — `uv.lock` 89→11 (78 removed), 79 uninstalled from `.venv` incl. `inspect-ai==0.3.298` (`find_spec` None), `pyproject.toml`/`Makefile`/`docs/SDLC.md` updated, `bobp make help` PASS. Test & `security-scan-python` deferred to Phase 3 after `ECLI-1.1`.
