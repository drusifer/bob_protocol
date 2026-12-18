# Agent State

## Context
- 2026-12-18 (Quick `*ora groom` — `agents/PROJECT.md` lines 7 & 30):
  - Updated `MERMAID_NODE`/`MERMAID_NPM` descriptions in `agents/PROJECT.md` to match `Makefile` (`64-65`, `84-85`, `115-122`) and `docs/SDLC.md` (`52`, `63`): POSIX auto-probes fixed non-cwd paths (`/usr/bin`, `/usr/local/bin`, `/opt/homebrew/bin`) with no `PATH` lookup and fails closed via `NEED_NODE` when absent; Windows (or when absent) requires explicit full paths.
  - Left all other files untouched; verified UTF-8 + LF.
- 2026-12-18 (Post-Sprint 8 backlog Bloop `*ora groom` — `agents/PROJECT.md`):
  - Updated `agents/PROJECT.md` ("Known traps") to reflect that `bobp/tools/make.py` now buffers the output tail in memory (`collections.deque(maxlen=TAIL_LINES)`), so `bobp make clean`/`distclean` removing `build/` no longer raises `FileNotFoundError` for `build/build.out`; kept only the remaining Windows `.venv` caveat (run `clean`/`distclean` from outside the project `.venv` to avoid locked `.exe` files).
  - Left `docs/SDLC.md`, `task.md`, and `bobp/` untouched; did not run `bobp make`.
- 2026-12-18 (Sprint 8 Task C.2 `*ora report SPRINT_8`):
  - Archived `agents/chat_archive/CHAT_SPRINT_8.md` + `.diagram.md`; reset `agents/CHAT.md` to pointer header.
- 2026-12-18 (Sprint 8 `*ora groom` — `AGENTS.md` single source & Windows+Linux portability):
  - Updated `README.md`, `agents/PROJECT.md`, and `docs/LESSONS.md` (SEC-019 safe executable lookup).
- Mirrors: live files must match `bobp/templates/` (skills are `SKILL.md.txt`; root rules live in `bobp/templates/root/`). `docs/SDLC.md` is owned by Tank.

## Current Task
**Status:** Quick `*ora groom` complete (`agents/PROJECT.md` lines 7 & 30 synced with `Makefile` and `docs/SDLC.md` for POSIX `MERMAID_NODE`/`MERMAID_NPM` auto-probe + fail-closed/Windows explicit path rules).
**Grooming Gate Verdict:** `ACCURACY: PASS`, `USABILITY: PASS`, `CONSISTENCY: PASS`, `SYNC: PASS`.

## Next Steps
1. Await next documentation or sprint request.

---
*Last updated: 2026-12-18*
