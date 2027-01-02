- [x] **EE-3.2:** Create `bobp/eval/scoring.py`: Check #3 `.py`-only regular-file copy into `eval_logs/check-scratch/lint-src/` (no dotfiles/symlinks/junctions/`conftest.py`), evaluator-owned isolated configs (`ruff --isolated`, `pylint --rcfile=<devnull>`, `mypy --config-file <devnull>`, `bandit -c <eval_cfg> --ignore-nosec` or separate `# nosec` count), stripped env, finite timeout, `killpg`, and SEC-019 `uvx` resolution (`OQ-1` pin/`--offline` support + `--version` capture). Implement 7 tools / 8 invocations (`ruff check`, `ruff format --check`, `mypy`, `radon cc`, `radon mi`, `vulture`, `bandit`, `pylint` duplicate-code), hidden black-box CLI `pytest` (`-I`, stripped env, 5 s, 64 KiB cap), `G2-P2`/Check #10 independent `security-scan-secrets` & `security-scan-static` (`bandit` findings → `fail`; `uvx`/offline/bad-JSON → `unavailable`; missing `gitleaks` exit `3` → `unavailable`), symlink-safe do-nothing stub check, Act 1/Act 2/delta (`null` if missing), and `G2-P7` `skip_linters: true` provenance.
  (*Owner: Neo | Level: L3 | Trace: STORY-EE-4 AC 1–8; ADR-EE-4/5; Switch Checks #3, #4, #10; G2-P2/G2-P7; OQ-1 | Verification: `uv run bobp make test-q ARGS="-k eval_scoring"` passes offline incl. `.pylintrc` `init-hook` neutralization, independent `security-scan`, `unavailable`, and stub check*)

```bobp-handoff
{"version": 2, "loop": "phase-3", "kind": "impl", "step": "2 - isolated WHAT scorer & delta engine",
 "output": "bobp/eval/scoring.py and offline unit tests",
 "next": "EE-3.3 (Neo)"}
```

## Result
PASS — Added `bobp/eval/scoring.py` + `tests/test_eval_scoring.py` (Check #3 `.py`-only `lint-src/`, 7-tool/8-invocation `uvx` w/ `OQ-1` pins & `--offline`, `OQ-6` hidden CLI `pytest`, Check #10 independent `security-scan`, stub check, Act 1/2/delta, `G2-P7` `skip_linters`); `17 passed, 10 subtests` (`4.04s`, exit `0`).
