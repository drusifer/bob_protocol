# Phase 7: Stage 3 Closeout — SDLC, Docs/ADRs & UX E2E

**Goal**: Confirm SDLC/build conformance, groom docs & ADRs (`ADR-EE-1`..`7` + `G2-P8`), and complete Smith's end-to-end offline UX verification.

## Acceptance criteria

- Tank `*devops sdlc-check` confirms `docs/SDLC.md`, `Makefile`, `pyproject.toml`, `uv.lock`, `bobp make test`, `security-scan`, `build`, and `bobp diff .` conform (`eval_suites/` excluded per `OQ-6`), updating the "Last verified" line.
- Oracle records `ADR-EE-1`..`7` in `docs/DECISIONS.md`, updates `PERSONA_EVALUATION.md` (template synced + `bobp diff .` clean), `agents/PROJECT.md`, `USER_STORIES_EVALS_EVOLVE.md` (`G2-P8`), and CLI guide docs, with `DECISION`/`SDLC` rubric verdicts.
- Smith executes `*user test` live offline E2E probes across `setup`/`prepare`/`run`/`score`/`report`/error paths and posts `rubric UAT` verdict.

## Constraints

- Tank runs `EE-7.1` before Oracle's `EE-7.2` SDLC rubric check. Do not run `bobp chat-report` until after Cypher launch if authorized.
- No commits, pushes, version bumps, or releases without explicit owner direction.

## Dependencies

- `phase-6-ledger-fixtures-gates` (`EE-6.1`, `EE-6.2`, `EE-6.3`) passed.
