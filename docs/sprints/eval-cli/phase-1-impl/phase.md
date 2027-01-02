# Phase 1 — CLI Harness Runner Implementation

Replace `inspect-ai` orchestration with the KISS workspace + CLI harness runner and offline stub tests.

## Ordering & Constraints

- Prerequisites: `ECLI-0.1` and `ECLI-0.2` complete.
- Keep `bobp/eval/checks.py` unchanged; zero `inspect_ai` imports anywhere in `bobp/` or `tests/`.
- Subprocess invocations must use `shell=False`, validated paths under `build/`, and store/log zero API keys.
- Gate to Phase 2: focused `test_eval_*.py` suites pass offline with stub CLI commands and `--dry-run`.
