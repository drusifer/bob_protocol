- [x] **EE-6.1:** Execute `*qa uat` for `phase-5-ledger-fixtures-docs` (`EE-5.1`..`5.2`): run full offline `uv run bobp make test` and `uv run bobp make build` (verifying wheel/sdist contain `bobp/eval/tasks/ledger/`, exclude `eval_suites/` per `OQ-6` Option B, exclude `build/`/`.venv/`/wheel `tests/`, and declare `Jinja2>=3.1` only), plus offline CLI `--dry-run` and `--cmd` stub smokes on `ledger` (Bob + `--control`) and `interval-merge`. Confirm all 13 `STORY-EE-6` classes pass.
  (*Owner: Trin | Level: L2 | Trace: STORY-EE-1..6; OQ-6 | Verification: `uv run bobp make test` and `uv run bobp make build` exit `0`, archive inspection matches `OQ-6`, and report saved at `agents/trin/EE-6.1-uat.md`*)

```bobp-handoff
{"version": 2, "loop": "phase-6", "kind": "qa", "step": "1 - Phase 5 full offline QA & build check",
 "output": "agents/trin/EE-6.1-uat.md with full test, build archive, and CLI smoke evidence",
 "next": "EE-6.2 (Switch)"}
```

## Result
PASS — Attempt #3 (owner-authorized after Oracle consult): `D1`/`D2`/`D3` Option A closed (verified live on fresh `bob` + `ctl`); `124 passed, 521 deselected, 144 subtests` (`30.90s`), `bobp 0.9.2` wheel/sdist parity & `OQ-6` clean, `diff clean`. Report: `agents/trin/EE-6.1-uat.md`.
