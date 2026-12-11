# Agent State

## Context
- **Owner rules:**
  - Say what you will do before doing it; wait for approval on changes.
  - Touch nothing outside the project. Do not raise the owner's global Codex config.
  - No backward compatibility. `bobp update` behaves like a package install; only memory is preserved.
  - No copies; keep it DRY. Keep answers plain and not overcomplicated.
  - Do not rerun tests or scans already run. Do not hand-search for secrets; gitleaks (pre-commit hook, `bobp make security-scan`) does that.
  - No CI. The owner does not care about old Pythons or branch protection here.
- **Released:** `bobp 0.4.0` is on PyPI (release workflow run 46301972032 succeeded) and on GitHub. Commits `5ec06d7` (sprint 6 + installer + Claude eval target), `8cca6dd` (CI removed), `71de4d3` (bump). Released without rerunning tests, at the owner's direction.
- **Persona eval:** `--target claude` (2026-11-29): 10 of 11 passed; `bob-persona-authoring` failed one criterion Jev flagged for manual review. Codex target not run on this layout (usage limit). Reports in `build/persona-eval/claude/`.
- **Layout complaint (unresolved):** the owner says harness-specific entries should be symbolic references, not copies ("keep it dry... You've created a monster"; "I want one layout and only one"). Rejected: untracking installed files in this repo; then, after research, "No, don't do any of that" to personas-as-skills with `.claude/skills` links. Do not re-propose either.
- **Facts:** git tracks no symlinks. Up to 0.2.0 one real copy lived under `agents/` with harness symlinks; 0.3.0 switched to copies. This repo tracks installed output, so skills, templates and docs are in git twice, plus 30 generated persona files.
- **Standards research (official docs):** `.agents/skills/` is a convention read by Codex, Gemini CLI, Cursor, Copilot. Claude Code reads only `.claude/skills/` (follows symlinks) and reads `AGENTS.md` only without a `CLAUDE.md`. No standard exists for subagents/personas (`.claude/agents/*.md`, `.codex/agents/*.toml`, `.gemini/agents/*.md`).
- **Personas:** no special cases. Minor differences: `bob/` ships `HELP.md` (protocol-wide help); `oracle/` seeds `lessons.md`, `memory.md`; Switch has four sayings; Bob has no personality eval, Morpheus has two suites.

- **Recent fix (2026-12-02):** Removed brittle hardcoded npm eval package version assertions (`promptfoo@0.125.1`, `@openai/codex-sdk@0.156.1`) from `tests/test_persona_eval.py::test_global_runtime_error_lists_exact_install_command`; now asserts `npm install --global`, `promptfoo`, and `@openai/codex-sdk` without pinned version strings. Audited the rest of `tests/test_persona_eval.py` — no other hardcoded npm eval package versions found. `bobp make test-q ARGS="-k persona_eval"` passed (108 passed, 257 deselected in 2.48s). Uncommitted.

## Current Task
- **Status:** Handed off to Trin
- **Assigned to:** Neo
- **Started:** 2026-12-10
- **Description:** `*swe impl`: `bobp install`/`update` fix a root `.gitignore` that hides the generated subagents (user approved).
- **Progress:** 100%. Owner chose KISS: append `!.claude/`, `.claude/*`, `!.claude/agents/`, `!.claude/agents/**` (per hidden harness), never rewrite lines. `fix_gitignore` in `bobp/tools/_subagent_layout.py`. `bobp make test`: 380 passed, 2 skipped. Uncommitted.
- **Known limits:** only literal rules naming a harness dir are detected (not `.*`, `agents/`, `*.md`, nested/info-exclude/global excludes); appended `.claude/*` re-ignores other untracked files there and overrides earlier re-includes.
- **Blockers:** None.

## Next Steps
- **Immediate next action:** Await `@Trin *qa verify`, then owner direction on commit/release.
- **Waiting on:** Trin, Owner.
- **Planned work:** Only if asked:
  - Shipped instructions still say `$persona` invokes a persona in Codex, which no longer works.

---
*Last updated: 2026-12-10*
