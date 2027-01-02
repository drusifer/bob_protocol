# Phase 1: Foundation, Workspace Transports & Expect Orchestrator

**Goal**: Implement `"uvx"` tool lookup, hardened `trace_annotate.py`/`trace_rules.json`, Two-Act Bob/`control` workspace provisioning with multi-turn transports, and the ReDoS-safe expect-style orchestrator.

## Acceptance criteria

- `"uvx": ("uvx",)` added to `bobp/tools/_tools.py::KNOWN_TOOLS` (`SEC-019`); `trace_annotate.py` + `bobp/tools/trace_rules.json` preserve the 5 existing rules, add `AP-SHELL-REWRITE` & `AP-PERMISSION-DENIAL`, pass Switch Check #8 hardening, and sync cleanly to `agents/tools/trace_rules.json` (`STORY-EE-3` AC 3, 6).
- `bobp/eval/scenarios.py` + `workspace.py` support `ledger` (default) and `interval-merge` (`checks.py` intact), Bob vs zero-`bobp` `--control`, tightened `OQ-5` `permissions.allow`/`deny`, `0o700`/`0o600` `.evaluator/` `secrets.token_hex(16)` canary, `ECLI-3.2` carry-forwards, `G2-P6` default modes, and multi-turn `claude`/`codex`/`gemini`/`--cmd` transports (`STORY-EE-1`, `STORY-EE-2` AC 4, 8; Checks #1, #2, #4, #9).
- `bobp/eval/orchestrator.py` runs strict JSON rule tables with AST-level ReDoS validation, 64+64 KiB head+tail window, `G2-P5` single-pass `$VAR` allowlist, bounded turns/timeouts with `killpg`, symlink/junction-safe Act 1/2 snapshots, and `0o600` `orchestration_log.jsonl` (`STORY-EE-2`; Checks #4, #5).

## Constraints

- Zero circular imports; `trace_annotate.py` never imports from `bobp.eval`; `orchestrator.py` depends only on the `Transport` `Protocol`.
- Core `bobp/tools/_hook_layout.py` remains untouched. Zero live LLM calls or network access in tests.
- All scratch dirs, workspaces, and `.evaluator/` stores stay under `build/`.

## Dependencies

- `phase-0-build-env` (`EE-0.1`) complete.
