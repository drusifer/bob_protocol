- [x] **EE-1.2:** Add `bobp/eval/scenarios.py` (`ledger` default, `interval-merge` legacy, canary digest vs external store helpers) and `load_meta_json`/`load_json_strict` helpers in `bobp/eval/checks.py` (preserving `merge_intervals` `-I -S` & `python-ast-v1` untouched). Evolve `bobp/eval/workspace.py`: `setup` probe (`uvx`/`make`/`gitleaks`), `prepare` Bob vs zero-`bobp` `--control`, tightened `OQ-5` `permissions.allow`/`deny` (`//<repo_root>/**`, `//<evaluator_root>/**`, `/eval_logs/**`, `/.venv/**`, `/.claude/**`, `~/.codex/**`, `~/.gemini/**`, write denies; `_hook_layout.py` untouched), `elevated_permissions` + `permission_profile_sha`, `0o700` `.evaluator/` & `0o600` `secrets.token_hex(16)` `canary.json` + `eval_logs/` (deterministic canary path), `G2-P6` default modes (`acceptEdits`/`workspace-write`/`default`), multi-turn `Transport` (`claude 2.1.358`, `codex 0.172.0` fail-closed `-c sandbox_mode`, `gemini 0.40.1` `--list-sessions`, `--cmd`), and `ECLI-3.2` carry-forwards (`_read_stdout_for_tokens` `open_nofollow`+`fstat`, streaming `MAX_ARCHIVE_BYTES`, `--model` leading-`-`/control-char guard).
  (*Owner: Neo | Level: L3 | Trace: STORY-EE-1 AC 1–6; STORY-EE-2 AC 4, 8; ADR-EE-1/5/7; Switch Checks #1, #2, #4, #9; G2-P6; ECLI-3.2 | Verification: `uv run bobp make test-q ARGS="tests/test_eval_checks.py tests/test_eval_workspace.py"` passes offline*)

```bobp-handoff
{"version": 2, "loop": "phase-1", "kind": "impl", "step": "2 - scenarios, workspace & multi-turn transports",
 "output": "bobp/eval/scenarios.py, evolved workspace.py, checks.py strict JSON loader, and offline unit tests",
 "next": "EE-1.3 (Neo)"}
```

## Result
PASS — Added `scenarios.py` (`ledger` default, `OQ-6` Option B, `0o700`/`0o600` hex16 canary), `checks.load_meta_json`, and evolved `workspace.py` (`SETUP_TOOLS`, Bob/`--control`, `OQ-5` deny rules, `G2-P6` defaults, multi-turn transports, `ECLI-3.2` fixes); `35 passed, 53 subtests` (`2.10s`, `build/build.out`).
