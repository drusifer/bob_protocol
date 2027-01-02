- [x] **EE-3.1:** Create `bobp/eval/audit.py`: parse main + subagent JSONL transcripts and workspace artifacts (transcripts win over `CHAT.md`). Enforce Check #6 (`--transcript-dir`/`--tes-file` `validate_path_chain`, strict `session_id` regex `^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$`, project-slug confinement, `open_nofollow | O_NONBLOCK | S_ISREG`, `16 MiB`/file + `64 MiB`/run caps, malformed lines counted & skipped). Reuse `bobp.tools.trace_annotate`; evaluate 6 invariants (`N/A` on `control`, fence/blockquote-stripped whole-line gate verdicts, `bobp handoff`/task-board/`state.md` predicates). Implement deterministic `canary_peek` (Check #2), Check #7 secret redaction before truncation + `printable()`, `rework_cycles`, deduplicated non-overlapping tokens (`usage`/`iterations`/`modelUsage`), monotonic timing, manual-only `tes: null`, and `G2-P7` `--transcript-dir` hint.
  (*Owner: Neo | Level: L3 | Trace: STORY-EE-3 AC 1–6; STORY-EE-5 AC 2; ADR-EE-3; Switch Checks #2, #6, #7; G2-P7 | Verification: `uv run bobp make test-q ARGS="-k eval_audit"` passes offline covering traversal, spoof, quotes, dedup, redaction, and `control` `N/A`*)

```bobp-handoff
{"version": 2, "loop": "phase-3", "kind": "impl", "step": "1 - HOW-first transcript auditor",
 "output": "bobp/eval/audit.py and offline unit tests",
 "next": "EE-3.2 (Neo)"}
```

## Result
PASS — Added `bobp/eval/audit.py` + `tests/test_eval_audit.py` (`Note-5` `session_id` validation, Checks #2/#6/#7 redaction & `canary_peek`, `trace_annotate` reuse, 6 invariants, `control` `N/A`, token dedup, manual `tes: null`, `G2-P7` hint); `25 passed, 47 subtests` (`0.52s`, exit `0`).
