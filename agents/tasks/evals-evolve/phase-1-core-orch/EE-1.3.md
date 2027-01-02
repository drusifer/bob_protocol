- [x] **EE-1.3:** Create `bobp/eval/orchestrator.py`: strict JSON expect-style rule-table engine (`schema_version: 1`, `REPLY` | `CLEAR_AND_UNPACK` | `NEXT_ACT` | `STOP` | `FAIL`), `Transport` `Protocol` seam, AST-level ReDoS validator (nested/adjacent quantifiers, overlapping alternation `(a|aa)+`, unanchored `.*`/`[^\n]*`, backrefs, inline flags, variable-width lookarounds, flags allowlist `{"i","m"}`), 64+64 KiB head+tail match window, `G2-P5` single-pass `$VAR` allowlist (`$ACT1_PROMPT`, `$ACT2_PROMPT`, `$RUN_ID`; unknown `$VAR` exit `2`), bounded `max_turns`/turn/session timeouts with `killpg(SIGKILL)`/`.kill()`, `followlinks=False`/`is_junction`/`open_nofollow`/`fstat S_ISREG` capped Act 1/2 snapshotting, and `0o600` `orchestration_log.jsonl` (hashed `session_id` + `reply`). Add alarm-guarded 50k-char ReDoS and offline orchestrator tests.
  (*Owner: Neo | Level: L3 | Trace: STORY-EE-2 AC 1–7; ADR-EE-2; Switch Checks #4, #5; G2-P5 | Verification: `uv run bobp make test-q ARGS="-k orchestrator"` passes offline with zero hangs or skips on ReDoS cases*)

```bobp-handoff
{"version": 2, "loop": "phase-1", "kind": "impl", "step": "3 - expect-style orchestrator & snapshotting",
 "output": "bobp/eval/orchestrator.py and offline unit/ReDoS/snapshot tests",
 "next": "EE-2.1 (Trin)"}
```

## Result
PASS — Created `bobp/eval/orchestrator.py` (AST ReDoS validator, 64+64 KiB head+tail window, `G2-P5` single-pass `$VAR`, bounded turns/timeouts, symlink/junction-safe Act 1/2 snapshots, `0o600` `orchestration_log.jsonl`); `7 passed, 28 subtests` (`0.64s`, `build/build.out`).
