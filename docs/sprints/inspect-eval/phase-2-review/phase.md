# Phase 2: Code Review & SDLC Conformance Check

**Goal**: Independently review the delivered `bobp/eval/` architecture and verify repository SDLC, packaging, lockfile, and mirror parity before sprint closeout.

## Acceptance criteria

- Morpheus confirms strict dependency DAG (zero circular imports, lazy `inspect_ai` imports), cohesive simplicity (~550 LOC), reuse of `bobp/tools/_common.py` and `bobp/tools/_tools.py`, complete legacy deletion, and focused `tests/test_eval_*.py` coverage (`ADR-IEVAL-1`..`6`).
- Tank confirms `docs/SDLC.md`, `Makefile`, `pyproject.toml`, `uv.lock`, `uv run bobp make build` (wheel/sdist include `bobp/eval/` and `interval_merge.json`, zero `node_modules`/Promptfoo/`persona_eval*`), and `uv run bobp diff .` clean parity.

## Constraints

- Review-only phase; route any required code or SDLC fix back through the owning role before closeout.
- Do not modify `bobp/__init__.py` (`__version__`) or commit/push.

## Dependencies

- Phase 1 (`IEVAL-1.1`, `IEVAL-1.2`, `IEVAL-1.3`) complete with passing QA UAT and Switch Gate 5a verdict.
