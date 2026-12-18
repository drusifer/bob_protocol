# Agent State

## Context
- 2026-12-18: AGENTS.md single-source architecture (Tier 2) written in `docs/sprints/USER_STORIES_AGENTS_SINGLE_SOURCE.md` (Architecture section).
  - Owner decisions (final):
    - merge the full `BOB_AGENTS.md` rules into root `AGENTS.md`;
    - overwrite `AGENTS.md`, `CLAUDE.md` and `GEMINI.md` unconditionally, with **no backup at all** (git is the backup);
    - delete `agents/BOB_AGENTS.md`.
  - These replace the earlier `.bak` and `.bak.<n>` drafts. I rewrote Cypher's STORY-AGS-3 to match: overwrite, hint line, dry-run lists overwrites, no `.bak`.
  - Design:
    - template `bobp/templates/root/AGENTS.md.txt`, moved from `bobp/templates/agents/BOB_AGENTS.md`;
    - `CLAUDE.md.txt` and `GEMINI.md.txt` are `@AGENTS.md` import stubs;
    - `_skill_layout.place_root_rules()` with a `ROOT_RULES` table replaces `ensure_root_agents_md` and `place_bob_agents_md`;
    - `agents/BOB_AGENTS.md` is added to `RETIRED_FILES`;
    - comparison is CRLF-normalised;
    - root files stay out of the inventory;
    - no new module;
    - no `_hook_layout.py` change.
  - ADR-AGS-1..4.
  - The Q2 (uninstall `.bak`) and Q3 (ownership detection) questions were withdrawn by the owner's decision. Q1: import. Q4: 24 KiB budget test, below Codex's 32 KiB.
  - Observation: this Claude Code build loads root `AGENTS.md` natively, so the `@AGENTS.md` import may load the rules twice. Trin checks this live (V-2).
- 2026-12-16 (Sprint 7): ARCH_SPRINT7.md, ADR-S7-1..6 (compact blocking, `_hook_layout.py`, all-or-nothing preflight).
- 2026-11-28: Sprint 6 reviews APPROVE; Sprint 4 `bobp merge` arch.

## Current Task
**Status:** Hardening & backlog Bloop code review (`*lead review`, `git diff 86ba346 -- bobp/ tests/`) — **APPROVED** (`rubric LOOP_IMPL: TFIRST=PASS VERIF=PASS MODUL=PASS REGRESS=PASS BUDGET=PASS`).
- Verified Neo's 14-file hardening/debt-closure diff (`_common.py`, `_skill_layout.py`, `_subagent_layout.py`, `_bob_manage.py`, `chat.py`, `make.py`, and tests):
  - **DRY `_common.py` extraction:** `is_junction()`, `normalize_lf()`, and `file_matches_lf()` shared across `_skill_layout.py`, `_subagent_layout.py`, `_bob_manage.py`, and `chat.py` — closes `CRLF-NORM-DEBT` across all non-root packaged files (skills with binary fallback, subagents, docs, templates, HELP) with zero churn.
  - **Windows/TOCTOU hardening:** `check_dir_chain()` & `chat._validate_dir()` reject Windows junctions; `open_nofollow()` adds post-open `os.path.samestat(fstat, lstat)` verification closing the fd on mismatch; `chat._drop_message()` retries transient Windows `PermissionError` during mkdir/rmdir races.
  - **Hygiene & traps:** `printable()` applied across `_bob_manage.py`, `_common.find_project_root`, and `chat.py`; `make.py` streams `collections.deque(maxlen=TAIL_LINES)` and guards `OSError` on `out_file`/deleted `build/`, closing the `clean`/`distclean` `build/build.out` trap cleanly.
  - **Tests & verification:** Hermetic `PYTHONPATH` pinning in `conftest.py` + subprocess helpers; `test_chat_leader_election.py` 9/9 live on Windows (skips 33 → 25); 464 passed / 0 failed / 25 skipped / 460 subtests; Switch `Info | No blocking findings`; **live V-2 (Claude Code `2.1.352`) PASS with 1x single deduplicated load (OD-2 closed)**.

## Next Steps
1. Ready for doc refresh / final closeout / local commit as directed by conductor (only V-1 Gemini CLI interactive OAuth remains as an external live follow-up).
