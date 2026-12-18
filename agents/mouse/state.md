# Agent State

## Context
- 2026-12-18 (Post-Close Backlog Bloop & Live V-2 — `*sm done`): Updated root `task.md`, `docs/sprints/TASK_SPRINT8.md`, and `agents/mouse/sprint_log.md` to close `CRLF-NORM-DEBT` and `HARDENING-BLOOP` and record live **V-2 (Claude Code `2.1.352`) PASS / OD-2 CLOSED** (exact 1x deduplicated load of `AGENTS.md`, Principle 11 verbatim with `--tools ""`). Full suite now **464 passed, 0 failed, 25 skipped, 460 subtests** (Windows `test_chat_leader_election.py` 9/9 live, skips 33 → 25); Trin 4/4 probes PASS; Switch `No blocking findings` (`bobp make security-scan` PASS).
- 2026-12-18 (Sprint 8 Closeout — `0.7.0`): Completed Sprint 8 (`AGENTS.md` Single Source of Operating Rules + Windows/Linux portability & security hardening); archived board at `docs/sprints/TASK_SPRINT8.md` and chat at `agents/chat_archive/CHAT_SPRINT_8.md`.
- 2026-12-16 (Sprint 7): Complete & launched (`docs/sprints/TASK_SPRINT7.md`, `agents/chat_archive/CHAT_SPRINT_7.md`).

### Recent Decisions
- 2026-12-18: Marked `CRLF-NORM-DEBT` and `HARDENING-BLOOP` complete (`[x]`) in `task.md`, `docs/sprints/TASK_SPRINT8.md`, and `agents/mouse/sprint_log.md`; closed **OD-2** after live V-2 PASS; narrowed open Backlog to `LIVE-V1` (Gemini CLI OAuth `/memory show` owner spot-check) and deferred `EVAL-E2E`.

### Key Findings
- `file_matches_lf` / `normalize_lf` now covers non-root packaged files too, eliminating Windows `core.autocrlf` churn across `bobp update` / `bobp diff`.
- `make.py` deque tail fixes `clean`/`distclean` `build.out` `FileNotFoundError`; Windows junction + `open_nofollow` `samestat` + `printable()` + `_drop_message` race retries + hermetic `PYTHONPATH` all verified green (`464 passed, 25 skipped`, Switch `No blocking findings`).
- Live harness verification stands at **10 PASS / 0 FAIL / 1 BLOCKED** in `docs/sprints/UAT_PLAN_SPRINT8.md`: V-3 (Codex) PASS, V-2 (Claude Code 1x load) PASS, V-1 (Gemini CLI) pending user interactive Google OAuth.

### Important Notes
- Push, tagging, and PyPI release remain explicit owner decisions per `docs/SDLC.md` §6/§7 (after live `LIVE-V1` Gemini CLI OAuth spot-check).

## Current Task
**Status:** `*sm done` complete — `task.md`, `docs/sprints/TASK_SPRINT8.md`, `agents/mouse/sprint_log.md`, and `agents/mouse/state.md` updated for post-close backlog/hardening Bloop and live V-2 PASS / OD-2 CLOSED; update posted to `agents/CHAT.md`.

## Next Steps
1. Track remaining open Backlog items: `LIVE-V1` (owner Gemini CLI OAuth `/memory show` check before push/release) and deferred `EVAL-E2E`.
2. Carry forward open items into Sprint 9 planning when opened.
