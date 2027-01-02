- [x] **EE-5.1:** Author agent-visible Two-Act `ledger` definitions under `bobp/eval/tasks/ledger/` (`brief.json`, `rules_bob.json`, `rules_control.json`, `workspace_Makefile.in` with fixed non-`PATH` `PYTHON`/`UVX`/`GITLEAKS` and independent `security-scan-secrets`/`static` exit-`3` sentinels, `gitleaks --no-git` strictly ephemeral-only) and evaluator-only hidden black-box CLI suite under `eval_suites/ledger/hidden/` (`test_act1_acceptance.py`, `test_act2_acceptance.py`, `canary.json` — defaulting to `OQ-6` Option B outside wheel/sdist, repo-root/`--suite-dir` lookup failing closed when absent). Preserve `--scenario interval-merge`.
  (*Owner: Neo | Level: L3 | Trace: STORY-EE-1 AC 2; STORY-EE-4 AC 1–2; ADR-EE-5; OQ-3/OQ-6; Switch Check #10 | Verification: `uv run bobp eval prepare --dir build/eval/smoke-bob --scenario ledger --source .` and `--control` succeed cleanly with zero hidden/canary files inside either workspace*)

```bobp-handoff
{"version": 2, "loop": "phase-5", "kind": "impl", "step": "1 - Two-Act ledger scenario & hidden suite",
 "output": "bobp/eval/tasks/ledger/* and eval_suites/ledger/hidden/* plus prepare smoke evidence",
 "next": "EE-5.2 (Neo)"}
```

## Result
PASS — Added `bobp/eval/tasks/ledger/*` + repo-only `eval_suites/ledger/hidden/*` (`OQ-6` Option B), flipped default `--scenario` to `ledger` + `--rules --dry-run` summary (`N4`), `N3` wording, audit `Note-A`, and `tests/test_eval_ledger_assets.py`; `108 passed, 144 subtests` (`9.64s`), `smoke-bob`/`smoke-control` clean (0 leaks, `0o600` canary), `diff clean`.
