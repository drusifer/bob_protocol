- [x] **EE-2.2:** Execute Gate 5a `*sec review` for `phase-1-core-orch`: run `uv run bobp make security-scan` and audit the Phase 1 diff against Design Gate 2b Checks #1, #2, #4 (workspace/snapshot), #5, #8, #9 (`permissions.deny` anchors + unchanged `_hook_layout.py`, `.evaluator/` `0o700`/`0o600` + deterministic canary path, `ECLI-3.2` carry-forwards, AST ReDoS validator + single-pass `$VAR`, `trace_annotate.py` hardening, `codex exec resume` fail-closed & `gemini` `--list-sessions`). Record `SAST:` and `security gate (phase 2): ...` verdict under `agents/switch/reviews/`.
  (*Owner: Switch | Level: L2 | Trace: Switch Gate 2b Checks #1, #2, #4, #5, #8, #9; ECLI-3.2 | Verification: `uv run bobp make security-scan` exits `0` and `agents/switch/reviews/` records `security gate (phase 2): No blocking findings` (or blocking IDs)*)

```bobp-handoff
{"version": 2, "loop": "phase-2", "kind": "sec", "step": "2 - Phase 1 security review (Gate 5a)",
 "output": "agents/switch/reviews/ Phase 2 report and security gate verdict line",
 "next": "EE-2.3 (Morpheus)"}
```

## Result
`security gate (phase 2): No blocking findings` — `bobp make security-scan` exit `0` (346 commits / 0 leaks; `pip-audit` 11 pkgs / 0 accepted). Checks #1, #2, #4, #5, #8, #9 pass; `_hook_layout.py` untouched, `trace_rules` synced, 0 back-imports. Report: `agents/switch/reviews/2027-01-01-evals-evolve-phase2.md`.
