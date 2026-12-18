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
**Status:** Sprint 8 code & architecture review (`*lead review sprint-8`, Tasks 1.4/2.4/3.4) — **APPROVED** (`rubric LOOP_IMPL: TFIRST=PASS VERIF=PASS MODUL=PASS REGRESS=PASS BUDGET=PASS`) + delegated closeout decision recorded.
- Sprint 8 verification (`bobp/templates/root/{AGENTS,CLAUDE,GEMINI}.md.txt`, `_skill_layout.py`, `_bob_manage.py`, `bob_install.py`, `pyproject.toml`, `tests/test_skill_spec.py`, `docs/sprints/UAT_PLAN_SPRINT8.md`):
  - `ADR-AGS-1..6` all satisfied cleanly: single 12,160 B `AGENTS.md.txt` (<24 KiB budget, 0 `../` links, all sections + Principles 1–11, single session-start & delegation paragraphs, trailing marker), exact 3-part `@AGENTS.md` stubs, zero `BOB_AGENTS` in templates/installed copies, `agents/BOB_AGENTS.md` retired via `RETIRED_FILES`, `_file_matches_lf` CRLF-normalised compare, `place_root_rules` last in `actions` (after `.gitignore`), `root_rules_notice` immediately after totals before `.gitignore`/Codex note, `bobp install --dry-run` keeping `agents/` exit-1 guard & skipping `tldr` hint, `check_overwrite_policy()` OD-1=(a) no-op seam in preflight.
  - Cleanup items verified: `pyproject.toml` `exclude = ["tests*", "*node_modules*"]`, `_hook_layout.py` `"\ufeff"` cleanup, `uv run bobp diff .` zero drift, 448p/0f/33s green, Switch `Severity: Info | Verdict: No blocking findings`.
- Delegated owner decision (`*lead decide`, V-1/V-2 & 0.7.0 closeout):
  - **APPROVE closing Sprint 8, bumping `bobp/__init__.py` to `0.7.0`, and committing locally (no push/PyPI release).**
  - All offline/CLI scenarios (`UAT-1..UAT-8`), full suite (448p), security gate, and live V-3 (Codex CLI) PASS; V-1 (Gemini interactive OAuth) and V-2 (Claude 429 until 5:20am) are pure external env blocks honestly recorded in `docs/sprints/UAT_PLAN_SPRINT8.md` as owner pre-push/pre-release live follow-up checks (including `OD-2` 1x vs. 2x load in Claude Code).

## Next Steps
1. Hand off to Stage 3 Closeout (`@Tank *devops sdlc-check`, `@Smith *user test`, `@Mouse *sprint retro` + archive `task.md`, `@Cypher *pm launch SPRINT_8`, bump `0.7.0`, local commit with explicit staged paths excluding `.Makefile.un~` / `Makefile~`).
2. When the owner returns (before pushing or running `bobp make release`), run live V-1 (`/memory show` in authenticated Gemini CLI) and V-2 (`/memory` in Claude Code after 5:20am reset to resolve `OD-2`).
