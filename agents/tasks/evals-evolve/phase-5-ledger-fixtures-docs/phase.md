# Phase 5: Two-Act `ledger` Scenario, Hidden Suite & Offline Fixtures

**Goal**: Deliver the agent-visible Two-Act `ledger` benchmark definitions, evaluator-only hidden acceptance suite (`OQ-6` Option B), and deterministic offline tests covering all 13 `STORY-EE-6` classes.

## Acceptance criteria

- `bobp/eval/tasks/ledger/` contains `brief.json`, `rules_bob.json`, `rules_control.json`, and `workspace_Makefile.in` (fixed non-`PATH` `PYTHON`/`UVX`/`GITLEAKS`, independent `security-scan-secrets`/`static` `exit 3` sentinels, `gitleaks --no-git` ephemeral-only); `--scenario interval-merge` stays functional (`STORY-EE-1`, `STORY-EE-4`).
- `eval_suites/ledger/hidden/` contains `test_act1_acceptance.py`, `test_act2_acceptance.py`, and `canary.json` outside wheel/sdist (`OQ-6` Option B default), resolving via repo root or `--suite-dir` and failing closed when absent.
- Offline fixture tests cover all 13 failure/pass classes in `STORY-EE-6` AC 2, label every fixture/report `SYNTHETIC`/offline, verify unknown `--scenario` exit `2` listing valid options, and run cleanly offline inside `bobp make test`.

## Constraints

- Zero credentials, real user transcripts, or unapproved external endpoints in committed fixtures or docs.
- Never copy `hidden/` or expected answers into eval workspaces.

## Dependencies

- `phase-4-audit-score-report-gates` (`EE-4.1`, `EE-4.2`, `EE-4.3`) passed.
