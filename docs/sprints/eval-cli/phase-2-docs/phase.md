# Phase 2 — Template Docs, Mirrors & Decision Records

Update packaged eval docs/skills, sync dogfooding mirrors, and record the superseding ADRs and project facts.

## Ordering & Constraints

- Prerequisite: `ECLI-1.1` complete so CLI flags and subcommands match actual code.
- `ECLI-2.1` (Bob) and `ECLI-2.2` (Oracle) touch disjoint files and may run concurrently.
- Gate to Phase 3: `uv run bobp diff .` reports zero drift and `docs/DECISIONS.md` + `agents/PROJECT.md` match the shipped CLI.
