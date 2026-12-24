# Phase 3: Sprint Closeout

**Goal**: Record ADRs and groom stale benchmark docs, run live E2E UX verification, and deliver the sprint retrospective/launch disposition with superseded backlog items flagged for user decision.

## Acceptance criteria

- `ADR-IEVAL-1`..`6` are recorded in project decisions/docs and stale references in `docs/BENCHMARK.md` and `bobp/templates/agents/docs/PERSONA_EVALUATION.md` are updated/retired (any out-of-scope packaged skill template changes in `judge`/`prompt` are flagged explicitly to Bob rather than broadened silently).
- Smith runs live E2E UX verification of `bobp eval --help`, `setup`, `demo`, `report`, `N/A`/`SYNTHETIC` labels, `inspect view` hint, and `bobp persona-eval` error message.
- Cypher posts the sprint retro/launch disposition noting superseded backlog items (`EVAL-L`, `EVAL-8`, `EVAL-9`, `DOCTOR-1`) for explicit user decision without committing, pushing, or deleting backlog files unprompted.

## Constraints

- Keep closeout tightly scoped; do not run paid API benchmarks, bump `__version__`, commit, or push.
- Preserve historical sprint archives under `docs/sprints/` unchanged.

## Dependencies

- Phase 2 (`IEVAL-2.1`, `IEVAL-2.2`) complete with approvals.
