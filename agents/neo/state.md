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
- **Status:** Handed off to Switch
- **Assigned to:** Neo
- **Started:** 2026-12-17
- **Description:** Implement stdlib-only Drop-and-Drain leader election in `bobp/tools/chat.py`, complete `init` → `bob-init` wiring in `bobp/tools/_skill_layout.py`, add concurrency/security/layout tests, and dogfood `bobp update .`.
- **Progress:** 100%.
  - `bobp/tools/chat.py`: implemented Drop-and-Drain leader election using atomic `.tmp` → `.msg` drop in `agents/.chat-inbox/` (`O_CREAT | O_EXCL | O_WRONLY | O_NOFOLLOW`, `0o600`, benign `FileNotFoundError` retry on inbox `rmdir`), single non-blocking `fcntl.flock(LOCK_EX | LOCK_NB)` election on `CHAT.md` (creating if missing, `O_NOFOLLOW` + `S_ISREG`), sorted drain + immediate `os.unlink`, single batch `CHAT.diagram.md` regeneration, empty inbox cleanup, post-unlock race guard, SEC-005 fail-closed symlink/size checks (`MAX_MSG_BYTES = 16 KiB`), in-place `make build` coalescing, and Windows fallback.
  - `bobp/tools/_skill_layout.py`: added `"init"` to `RETIRED_SKILLS` and updated `ROOT_AGENTS_POINTER_TEXT` to route to `.agents/skills/bob-init/SKILL.md` while keeping `/unpack` / `*unpack` / `*resume` routing to `.agents/skills/unpack/SKILL.md`.
  - Tests: added `tests/test_chat_leader_election.py` (10 concurrent subprocesses, orphan/crash recovery, non-blocking loser path, symlink/non-dir/oversized SEC-005 fail-closed cases, missing `CHAT.md` + `make build` replacement) and updated `tests/test_skill_spec.py` and `tests/test_skill_layout.py` for `bob-init`.
  - Verification: `uv run bobp update .` (1 added, 14 changed, 1 destroyed), `uv run bobp diff .` (zero drift), `uv run bobp make test` (417 passed, 4 skipped, 436 subtests passed), `uv run bobp make lint` (PASS).
- **Blockers:** None.

## Next Steps
- **Immediate next action:** Await `@Switch *sec review chat-leader-election` security review of `bobp/tools/chat.py` and `bobp/tools/_skill_layout.py`.
- **Waiting on:** Switch.
- **Planned work:** Address any security or code review findings if raised.

---
*Last updated: 2026-12-17*
