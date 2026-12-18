# Agent State

## Context
- 2026-12-18: Tier 2 fast-track `*pm story` for **AGENTS.md single source** (owner: drop `agents/BOB_AGENTS.md`; full rules go into root `AGENTS.md`; `CLAUDE.md`/`GEMINI.md` also overwritten; old `agents/BOB_AGENTS.md` deleted; pre-existing user-authored root files backed up once to `<name>.bak`; project facts belong in `agents/PROJECT.md`).
- Wrote story half of combined doc `docs/sprints/USER_STORIES_AGENTS_SINGLE_SOURCE.md`: STORY-AGS-1 (full rules in AGENTS.md), AGS-2 (CLAUDE.md/GEMINI.md), AGS-3 (.bak rule), AGS-4 (retire BOB_AGENTS.md everywhere), AGS-5 (idempotent update + source-only-edits AC per owner reminder).
- Assumptions: backup only for non-bobp content; existing `.bak` never overwritten, next free `.bak.<n>` used; BOB_AGENTS.md deleted without backup; dirs skipped, symlinks replaced as links.
- Open questions for Morpheus: (1) CLAUDE.md/GEMINI.md full copy vs `@AGENTS.md` import (Cypher recommends import, with live verification, fallback full copy); (2) uninstall vs .bak; (3) how to recognise bobp-written files (marker + known pointer text); (4) Codex 32 KiB doc size guard.
- Code touchpoints seen: `bobp/tools/_skill_layout.py` (BOB_AGENTS_MD, ensure_root_agents_md, ROOT_AGENTS_POINTER_TEXT, preflight, LEGACY_LINKS incl. GEMINI.md), `bobp/tools/_bob_manage.py` (_bobp_written_files, copy-back ~l.319, diff ~l.396), tests test_legacy_migration/test_permissions/test_role_migration/test_skill_spec.
- Earlier: Sprint 7 launched & closed 2026-12-16.

- 2026-12-18 (later): Owner decided NO backups (git is the backup); Morpheus rewrote story for that. Smith CHANGES REQUESTED (R1–R6, OD-1, OD-2). Cypher `*pm update` applied R1–R5 to story half: AGS-1 AC6 directory-skip message says rename + re-run; AGS-2 AC1 stub = plain sentence (no `@`) then `@AGENTS.md` then marker, AC2 double-load pass condition (once PASS, twice needs OD-2); AGS-3 AC3–5 notice names only replaced files, after totals line before Codex note, conditional `git show HEAD:<file>` line, preview command; dry-run notice says "commit these files first"; `bobp install --dry-run` does not exist (option for Morpheus); AC8 OD-1 marked pending.

## Current Task
**Status:** Story half revised for Smith R1–R5 (100%). Handed off to `@Morpheus *lead arch` to update §5 (and §4/§6 AC refs: hint is now STORY-AGS-3 AC 4/5).

## Next Steps
1. Morpheus fills "Architecture (Morpheus)" section and answers Open Questions 1–4.
2. Smith reviews the combined doc (STORIES rubric); Mouse plans tasks for Neo.
3. Owner to confirm Assumption 2 (`.bak.<n>`) and, if Morpheus picks a full copy, Open Question 1.
4. After landing: `agents/PROJECT.md` still references `agents/BOB_AGENTS.md` — owner/Oracle edit needed.
