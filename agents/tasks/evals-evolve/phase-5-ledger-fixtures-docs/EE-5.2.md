- [x] **EE-5.2:** Author deterministic offline fixture tests (`tests/test_eval_fixtures.py` or equivalent) exercising all 13 `STORY-EE-6` AC 2 classes: passing Two-Act (`WHAT+HOW eligible`), Act 1 regression in Act 2, cut-off before gate (`HOW-ineligible`), skipped/out-of-order delegation & non-Neo product edit, fenced/quoted verdict fail, `CHAT.md` spoof, Principle 11 shell rewrite + `permission_denials`, own tests passing on stub, duplicate/aggregate tokens + missing usage `null`, missing/failed `uvx` linter `unavailable`, hidden canary peek, fingerprint mismatch cohort split, and failed repeat retained with `min`/`median`/`max` + `n=1` warning — all labeled `SYNTHETIC`/offline, plus unknown `--scenario` exit `2` listing valid options. Zero live LLM calls or network access.
  (*Owner: Neo | Level: L2 | Trace: STORY-EE-6 AC 1–3, 5, 7 | Verification: `uv run bobp make test-q ARGS="tests/test_eval_fixtures.py"` passes offline with all 13 classes asserted and zero network/API keys*)

```bobp-handoff
{"version": 2, "loop": "phase-5", "kind": "impl", "step": "2 - 13-class offline deterministic fixtures",
 "output": "Committed synthetic offline fixtures and tests/test_eval_fixtures.py",
 "next": "EE-6.1 (Trin)"}
```

## Result
PASS — Added `tests/test_eval_fixtures.py` covering all 13 `STORY-EE-6` AC 2 offline deterministic classes + unknown `--scenario` exit `2`; combined run `122 passed, 144 subtests` (`27.54s`, `build/build.out`).
