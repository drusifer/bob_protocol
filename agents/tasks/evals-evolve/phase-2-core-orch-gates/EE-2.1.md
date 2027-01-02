- [x] **EE-2.1:** Execute `*qa uat` for `phase-1-core-orch` (`EE-1.1`..`1.3`): verify `_tools.py` `uvx` non-cwd lookup, `trace_annotate.py` (5 existing + 2 new rules, FIFO/symlink rejection, HTML/JS escaping, `MAKE_PIPE_RE` 50k ReDoS), `workspace.py` (Bob vs zero-`bobp` `--control`, `permissions.deny` anchors, `0o700`/`0o600` canary isolation, `ECLI-3.2` carry-forwards, `codex`/`gemini` fail-closed guards), and `orchestrator.py` (rule validation, unknown/recursive `$VAR`, overlapping-branch 50k ReDoS, timeout/blocker kill, snapshot symlink/junction skip, `orchestration_log.jsonl`).
  (*Owner: Trin | Level: L2 | Trace: STORY-EE-1..3; Switch Checks #1, #2, #4, #5, #8, #9 | Verification: `uv run bobp make test-q ARGS="-k 'trace_annotate or _tools or eval_checks or eval_workspace or orchestrator'"` passes offline and report saved under `agents/trin/`*)

```bobp-handoff
{"version": 2, "loop": "phase-2", "kind": "qa", "step": "1 - Phase 1 UAT",
 "output": "agents/trin/EE-2.1-uat.md with PASS/FAIL per Phase 1 criterion",
 "next": "EE-2.2 (Switch)"}
```

## Result
PASS — `D1` (JSON-quoted + midpoint/200k secret redaction) and `D2` (5 ReDoS repros + 10 variants rejected exit `2`) closed; `73 passed, 133 subtests passed in 2.44s`, `bobp diff .` clean (`D3` deferred to `EE-3.3`). Report: `agents/trin/EE-2.1-uat.md`.
