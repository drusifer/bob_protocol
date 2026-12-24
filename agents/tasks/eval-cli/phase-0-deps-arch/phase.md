# Phase 0 — Dependency Cleanup & Architecture

Remove the `inspect-ai` optional extra from project tooling and record the replacement architecture before implementation.

## Ordering & Constraints

- `ECLI-0.1` (Tank) and `ECLI-0.2` (Morpheus) touch disjoint files and may run concurrently.
- Gate to Phase 1: `docs/sprints/ARCH_EVAL_CLI.md` published and `pyproject.toml` / `uv.lock` / `.venv` / `Makefile` / `docs/SDLC.md` free of `inspect-ai`.
