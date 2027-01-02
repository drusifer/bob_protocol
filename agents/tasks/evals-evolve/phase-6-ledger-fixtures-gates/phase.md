# Phase 6: Phase 5 Gate Trio (Full Offline QA, Security & Review)

**Goal**: Run the full offline test suite, build/archive check, final security scan, and consolidated architecture review before Stage 3 Closeout.

## Acceptance criteria

- Full `uv run bobp make test` passes offline; `uv run bobp make build` wheel/sdist include `bobp/eval/tasks/ledger/` and exclude `eval_suites/` (`OQ-6` Option B), `build/`, `.venv/`, `tests/` (wheel), and any dep beyond `Jinja2>=3.1`; live offline CLI `--dry-run` & `--cmd` stub smokes pass for `ledger` (Bob + `--control`) and `interval-merge`.
- Switch Gate 5a posts `security gate (phase 6): No blocking findings` after `uv run bobp make security-scan`, verifying zero hidden-suite/canary/credential leaks and consolidated Check #1–#10 sign-off.
- Morpheus confirms full `STORY-EE-1`..`6` / `ARCH_EVALS_EVOLVE.md` conformance and Stage 3 readiness.

## Constraints

- Serialize `bobp make` calls. Zero live LLM calls or commits.

## Dependencies

- `phase-5-ledger-fixtures-docs` (`EE-5.1`, `EE-5.2`) complete.
