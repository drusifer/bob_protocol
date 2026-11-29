# Agent State

## Context
- 2026-11-28 (Sprint 6): Sprint 6 sdlc-check passed (clean rebuild, test, lint, security-scan, build).
- User approved a local Promptfoo persona gate using the Codex subscription; no new Actions or commit hooks. Direct pushes remain allowed.
- Ownership: Bob authors personas; Trin owns evaluation/sign-off; Morpheus reviews architecture; Tank owns tools and `docs/SDLC.md`.
- Development uses uv and Python 3.15 (latest patch available through uv); `pyproject.toml` retains `>=3.10,<4`, and Python requirements/lock resolve to current compatible versions.
- `bobp persona-eval` runs versioned catalog suites in isolated projects installed by the current checkout's `bobp install`. Current suites cover Bob persona authoring and Morpheus design advice, judged by their shared artifact rubrics. Reports and pytest/subprocess scratch remain in `build/`.
- Existing CI uses pip/Python 3.10–3.12 and does not run Promptfoo. PyPI trusted publishing is now configured (pending publisher bobp -> drusifer/bob_protocol, release.yml, env `pypi`, reviewer approval required). Mermaid package has no lockfile; Node 24.13 lint passes with an engine warning. These are documented deviations.
- `docs/SDLC.md` is drafted; README development commands now use uv. Full suite: 88 passed, 7 skipped, 9 subtests; Mermaid lint passed. A clean `distclean` rebuild remains for sprint close to avoid deleting retained eval reports from `build/`.

## Current Task
**Status:** Sprint 6 complete & launched (2026-11-28), uncommitted.

## Next Steps
1. Await owner direction (commit/release, live persona-eval, backlog in agents/mouse/sprint_log.md).
