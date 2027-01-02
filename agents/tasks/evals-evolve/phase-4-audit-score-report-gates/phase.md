# Phase 4: Phase 3 Gate Trio (UAT, Security & Architecture Review)

**Goal**: Independently verify `audit.py`, `scoring.py`, `report.py`, and `__init__.py` before building the Two-Act `ledger` suite and offline fixtures.

## Acceptance criteria

- Targeted offline tests pass for `session_id` traversal, `CHAT.md` spoof, fence/blockquote verdict fail, `control` `N/A`, token dedup, redaction before truncation, `.pylintrc` `init-hook` & `ruff`/`bandit` suppression neutralization, independent `security-scan` sub-targets, `unavailable` degradation, stub check, split eligibility, `--repeat` vs `--workspace` exit `2`, `schema_version: 1` diagnostic, `n=1` warning, `printable()` `--dry-run`, and `is_junction`.
- Switch Gate 5a posts `security gate (phase 4): No blocking findings` after `uv run bobp make security-scan` and verifying Checks #2, #3, #4 (`report.py`/`__init__.py`/stub-check), #6, #7, #10.
- Morpheus confirms acyclic DAG, `score.json` v2 fidelity, `G2-P1`..`G2-P4` & `G2-P7`, and zero `token × time`.

## Constraints

- Reviewers are distinct personas from Neo. Serialize `bobp make` calls; zero live LLM calls.

## Dependencies

- `phase-3-audit-score-report` (`EE-3.1`, `EE-3.2`, `EE-3.3`) complete.
