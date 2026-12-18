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
**Status:** Linux Compatibility `*fix` Bloop code review (`*lead review`, Step 3) — **APPROVED** (`rubric LOOP_FIX: REPRO=S DIAG=S SURG=S NOSIDE=S GUARD=A`).
- Verified Neo's (`bobp/tools/{_common,_tools,doctor}.py`, `bobp/tools/mermaid_render/render.mjs`, `tools/audit_gate.py`, `tests/`) and Tank's (`Makefile`, `docs/SDLC.md`) non-overlapping diffs against all 6+6 Step 0 guardrails:
  - **DRY & atomic permissions:** `_common.write_text_safely(..., mode=...)` sets `open_mode` + `os.fchmod` before write and atomic `replace_with_retry`, eliminating the `save_config()` `0664` window under Linux `umask 0002` (SEC-020). `load_config()` adds sanitized `chmod 600` hint.
  - **SEC-019 symlink & stdlib boundaries:** `safe_which()` and stdlib-only `tools/audit_gate.py::resolve_tool()` strip quotes on Windows only, preserve symlinked `PATH` dirs (`~/.nvm/current/bin`), and reject both dir and leaf symlinks into `cwd`. `render.mjs` enforces `X_OK`, skips relative/cwd dirs and leaf cwd symlinks, and adds `isMainModule()` + named exports for unit testing.
  - **Linux doctor & discovery:** `_candidate_dirs()` sorts NVM semver numerically descending and adds `mise`/`asdf`/`linuxbrew`; `doctor.py` adds `pacman`/`apk` for `uv`, returns `None` when `pip` is missing or PEP 668 `EXTERNALLY-MANAGED`, and formats POSIX commands with `shlex.join`.
  - **Makefile & SDLC invariants:** POSIX fixed-path `$(wildcard ...)` probes keep canonical fallbacks (`MERMAID_NODE`/`MERMAID_NPM` have no fallback so `NEED_NODE` fails closed), zero ambient `PATH` lookup, Windows branch intact, `NEED_GITLEAKS` checks `isfile & X_OK`, `deps` skips gitleaks on POSIX, `$(MERMAID_STAMP)` uses order-only `| deps`, `UVX` passed via `--uvx` when present, `security-scan-npm` uses `$(PYX)`, and OS-aware `help` runs via fixed system `python3` before `uv` exists.
  - **Gates:** Trin PASS (`491 passed, 0 failed, 5 skipped, 460 subtests`, all Linux Make gates + simulated Windows `make -n`, 0 CRLF); Switch PASS (`Severity: Low | Verdict: No blocking findings`).
  - **Deferred Low backlog (non-blocking):** Switch's Low note (`os.path.normpath` vs `str(candidate)` / rejecting `".."` on `<symlink>/..` PATH entries), `_is_safe_resolved_path` `.resolve().parent` polish, and pre-existing `render.mjs` `mkdtempSync` temp config; plus closeout doc polish (`docs/SDLC.md` §9 pending-Trin clause + `agents/PROJECT.md` line 30 `MERMAID_NODE`/`MERMAID_NPM` note).
- Previous: Hardening & backlog Bloop code review (`git diff 86ba346 -- bobp/ tests/`) — **APPROVED** (`rubric LOOP_IMPL: TFIRST=PASS VERIF=PASS MODUL=PASS REGRESS=PASS BUDGET=PASS`; live V-2 PASS, OD-2 closed).

## Next Steps
1. Ready for closeout doc refresh (Tank/Oracle: `docs/SDLC.md` verification footer & `agents/PROJECT.md` `MERMAID_*` note) and local commit when directed by user.
2. Track deferred Low security polish (`str(candidate)` / reject `".."` in `safe_which`/`resolve_tool`, `_is_safe_resolved_path`, `render.mjs` `mkdtempSync`) in next maintenance batch.
