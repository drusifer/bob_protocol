# Task Board: evals-evolve — HOW-First Two-Act Session Evaluation

Index only. Tasks are files under `agents/tasks/`; each task's checkbox in its own file is the only
completion status. Run `uv run bobp tasks` to print the board. Recipients read their assigned task files,
not this index or other tasks.

```bobp-board
{"version": 2, "sprint": "evals-evolve"}
```

## Phases

- `phase-0-build-env`: SDLC `uvx` Mechanism update, `Makefile` `eval-setup`/`help`, `pyproject.toml` `package-data` & `MANIFEST.in` (`OQ-6` Option B default)
- `phase-1-core-orch`: `"uvx"` tool registry, `trace_annotate.py`/`trace_rules.json` hardening, Two-Act Bob/`control` `workspace.py` + transports, and ReDoS-safe `orchestrator.py`
- `phase-2-core-orch-gates`: Phase 1 gate trio (Trin UAT → Switch Gate 5a → Morpheus review)
- `phase-3-audit-score-report`: Unified HOW `audit.py`, isolated `uvx`/hidden-CLI `scoring.py`, split-eligibility `score.json` v2 `report.py` & CLI wiring
- `phase-4-audit-score-report-gates`: Phase 3 gate trio (Trin UAT → Switch Gate 5a → Morpheus review)
- `phase-5-ledger-fixtures-docs`: Two-Act `ledger` scenario, repo-only `eval_suites/ledger/hidden/`, and 13-class deterministic offline fixtures
- `phase-6-ledger-fixtures-gates`: Phase 5 gate trio (full offline test/build QA → final Switch Gate 5a & archive check → Morpheus review)
- `phase-7-closeout-a`: Tank `*devops sdlc-check`, Oracle `*ora groom` (`ADR-EE-1`..`7`, `PERSONA_EVALUATION.md`, CLI guide, `G2-P8`), and Smith `*user test`
- `phase-8-closeout-b`: Mouse `*sprint retro` & `sprint_log.md`, and Cypher `*pm launch evals-evolve`
