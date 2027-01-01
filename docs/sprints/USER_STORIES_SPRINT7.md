# Sprint 7 User Stories: Multi-Harness Compact Blocking & `/prep-clear` → `/clear` → `/resume`

> **Sprint record (2027-01-01).** For current project behavior, see the [protocol guide](../../agents/docs/BOB_PROTOCOL.md) and [SDLC](../SDLC.md).

*   **Branch**: none — per `docs/SDLC.md` §6, work lands on `main` and is committed only when the owner directs
*   **Source**: the owner, 2026-12-16 (`agents/CHAT.md`: "Stop harnesses from compacting (breaks skills/kills thread); instead run /prep-clear, /clear, and resume skill when context gets low." and "/sprint multi-harness compact blocking - use the hooks - keep it DRY")
*   **Status**: Draft — awaiting Smith Gate 1

## Goal

Prevent AI coding harnesses (Claude Code, Gemini CLI, and OpenAI Codex CLI) from silently compacting or compressing conversation context — which degrades loaded Bob Protocol skills and breaks active work threads — by wiring all three harnesses through a single DRY Bob Protocol hook command. At the same time, make `/prep-clear` → `/clear` → `/resume` the clear, fast, standard low-context recovery workflow by shipping a dedicated `resume` skill and removing `/compact` recommendations across all protocol skills and documentation.

## Assumptions made for the owner

1. The single DRY hook command is exposed as a `bobp` CLI subcommand (exact subcommand name finalized in Morpheus's architecture step, e.g., `bobp block-compact`) so no extra shell scripts or runtime dependencies are needed in target projects.
2. Project-local harness configuration files (`.claude/settings.json`, `.gemini/settings.json`, `.codex/hooks.json`) are managed non-destructively by `bobp install` and `bobp update` (preserving all existing user settings and hooks) rather than overwritten wholesale.
3. Because OpenAI Codex CLI requires users to explicitly trust project hooks via `/hooks` and does not provide a universal config flag to disable auto-compaction, `bobp` configures `.codex/hooks.json` and surfaces the `/hooks` trust requirement in user-facing output/docs.
4. `bobp` remains pure Python stdlib (`>=3.10,<4`) with no new runtime dependencies or Make targets.

---

## STORY-CMP-1: Single DRY compact-blocking hook command
**Owner:** Neo

**As a** developer using Bob Protocol across Claude Code, Gemini CLI, or OpenAI Codex CLI,
**I want** a single `bobp` CLI hook command that blocks compaction with a clear directive to run `/prep-clear` → `/clear` → `/resume`,
**so that** all three harnesses share one consistent, maintainable emergency brake instead of duplicated scripts or messages.

### Acceptance Criteria
1. Running the compact-blocking `bobp` subcommand writes a clear, single-purpose directive to `stderr` stating that compaction is disabled by Bob Protocol and instructing the user/agent to run `/prep-clear`, then `/clear`, then `/resume`, and exits with code `2`.
2. Normal hook invocation writes nothing to `stdout` (so harness hook output parsers are never polluted) and performs zero file writes or workspace modifications.
3. Invoking the subcommand with `--help` or `-h` is side-effect-free, prints usage and exit codes (`0` for help, `2` for compact block), and exits with code `0`.
4. **Failure / hostile-input path (`@Switch`):**
   - If the harness pipes hook payload data on `stdin` (empty, valid JSON, malformed bytes, or large input), the command does not hang, does not execute or interpolate `stdin` content, and still exits with code `2` and the fixed `stderr` directive.
   - The command does not fail or hang if invoked outside a Bob Protocol project or if `agents/.bobp-inventory` is missing, a symlink, or a FIFO (no blocking reads or symlink traversal).

---

## STORY-CMP-2: Non-destructive multi-harness hook & settings wiring in `bobp install`, `update`, and `diff`
**Owner:** Neo
**Depends on:** STORY-CMP-1

**As a** project maintainer installing or updating Bob Protocol with `bobp`,
**I want** `bobp install` and `bobp update` to configure project-local compact-blocking hooks and settings for Claude Code, Gemini CLI, and OpenAI Codex CLI without clobbering my existing settings,
**so that** every supported harness blocks or brakes compaction out of the box while keeping my custom project configuration intact.

### Acceptance Criteria
1. `bobp install <dir>` and `bobp update <dir>` configure all three project-local harness files to call the single DRY command from `STORY-CMP-1`:
   - **Claude Code** (`.claude/settings.json`): registers a `PreCompact` hook invoking the DRY command and sets `"env": {"DISABLE_AUTO_COMPACT": "1"}`.
   - **Gemini CLI** (`.gemini/settings.json`): registers a `PreCompress` hook invoking the DRY command and sets `"model": {"compressionThreshold": 0.99}`.
   - **OpenAI Codex CLI** (`.codex/hooks.json`): registers a `PreCompact` hook invoking the DRY command.
2. **Non-destructive merge:** When any of `.claude/settings.json`, `.gemini/settings.json`, or `.codex/hooks.json` already exists with user-defined keys, environment variables, model settings, or other hooks (including other `PreCompact`/`PreCompress` hooks), `bobp install` and `bobp update` add or update only the Bob Protocol entries and preserve all unrelated user settings and hooks verbatim.
3. **Idempotency, `--dry-run`, and `diff`:**
   - Running `bobp update <dir>` a second time does not duplicate hook entries and reports no changes.
   - Running `bobp update --dry-run <dir>` previews the planned harness hook/setting additions or updates and writes zero files.
   - Running `bobp diff <dir>` reports drift when any of the three project-local harness files is missing or lacks the expected Bob Protocol hook/setting entries, and reports clean after `bobp update <dir>`.
4. **`.gitignore` compatibility:** When a root `.gitignore` ignores `.claude`, `.codex`, or `.gemini`, `bobp install`/`bobp update` ensures the managed hook/settings files are un-ignored alongside existing subagent un-ignore rules (respecting `--dry-run` and never modifying a symlinked `.gitignore`).
5. **Codex trust notice:** `bobp install`/`bobp update` output (and docs) notes that OpenAI Codex CLI requires the user to trust project hooks via `/hooks`.
6. **Failure / hostile-tree path (`@Switch`):**
   - If an existing `.claude/settings.json`, `.gemini/settings.json`, or `.codex/hooks.json` contains malformed JSON or an unexpected non-object root, `bobp` refuses to overwrite it, emits an actionable error naming the file and problem, and leaves the user's file untouched.
   - If `.claude`, `.codex`, `.gemini`, `.gitignore`, or any target settings/hooks file is a symlink or non-regular file (such as a FIFO), `bobp` never follows the symlink or blocks on the FIFO (per `docs/LESSONS.md` SEC-005), reports a clear warning/error, and leaves the target untouched.
   - Zero files are read from or written to outside `<dir>` (never touches `~/.claude`, `~/.codex`, or `~/.gemini`).

---

## STORY-CMP-3: First-class standalone `resume` skill (`/resume`)
**Owner:** Bob (skill content), Neo (packaging & spec tests)

**As a** user who has just run `/prep-clear` and `/clear` to reset a low-context session,
**I want** a dedicated `/resume` skill that immediately restores the last active persona's checkpoint without fresh-session greetings or startup overhead,
**so that** I can pick up in-flight work cleanly in seconds after clearing context.

### Acceptance Criteria
1. A new packaged skill exists at `bobp/templates/agents/skills/resume/SKILL.md.txt` and is installed to `.agents/skills/resume/SKILL.md` by `bobp install` and `bobp update` (bringing the packaged skill catalog from 35 to 36 skills).
2. The `resume` skill passes all Agent Skills specification checks (`tests/test_skill_spec.py`), including valid frontmatter (`name: resume`, concise trigger-phrased `description` ≤1,024 chars, `compatibility`) and line/token budgets.
3. The `resume` skill defines a fast, deterministic cold-start recovery procedure:
   - Reads the tail of `agents/CHAT.md` to locate the latest checkpoint or active handoff, and reads `agents/PROJECT.md`.
   - Identifies the last active persona and loads `agents/<persona>/state.md` (`## Context`, `## Current Task`, `## Next Steps`).
   - Posts a concise resume log entry to `agents/CHAT.md` and resumes directly from `## Next Steps` — explicitly skipping fresh-session greetings, quick-reference cards, and full test runs.
4. **DRY integration with `AGENTS.md` and `init`:**
   - `bobp/templates/AGENTS.md` (and synced root `AGENTS.md`) instructs harnesses/agents that starting a cleared session with `/resume` or `*resume` invokes `.agents/skills/resume/SKILL.md` directly instead of full `init`.
   - `bobp/templates/agents/skills/init/SKILL.md.txt` (and synced `.agents/skills/init/SKILL.md`) delegates Mode B / `*resume` to the `resume` skill rather than duplicating cold-start recovery instructions.
5. **Failure / empty-state path:** If `agents/CHAT.md` or the referenced `agents/<persona>/state.md` is missing, unreadable, or has no prior checkpoint/pending handoff, the `resume` skill instructs the agent to report clearly that no checkpoint was found and hand off to `init` (or ask the user for direction) rather than guessing or auto-executing stale work.

---

## STORY-CMP-4: Scrub `/compact`, enforce `/prep-clear` → `/clear` → `/resume`, and dogfood cleanly
**Owner:** Bob (skills & protocol docs), Oracle (docs), Tank (`docs/SDLC.md` §7)
**Depends on:** STORY-CMP-1, STORY-CMP-2, STORY-CMP-3

**As a** user or AI persona working in a Bob Protocol project,
**I want** all packaged skills and protocol documentation to standardize on `/prep-clear` → `/clear` → `/resume`, warn against `/compact`, and proactively alert me when context gets low,
**so that** neither agents nor users accidentally trigger compaction and this repository dogfoods the exact shipped behavior cleanly.

### Acceptance Criteria
1. Packaged templates (`bobp/templates/`) for `prep-clear`, `init`, `bob-protocol`, `bloop`, `prompt`, `BOB_AGENTS.md`, and `WALKTHROUGH.md` are updated so that:
   - All recommendations to run `/compact` (or `*prep-compact`) are removed.
   - Compaction is explicitly called out as disabled/harmful to loaded skills, with `/prep-clear` → `/clear` → `/resume` documented as the required replacement.
   - Agents are instructed to proactively warn the user when context is getting low so the user can run `/prep-clear`, then `/clear`, then `/resume`.
   - `prep-clear` checkpoint messages and lifecycle diagram direct the user to run `/clear` and resume via `/resume`.
2. **SDLC parity (`@Tank`):** `docs/SDLC.md` §7 is updated to reflect the 36 packaged skills (including `resume`) and the non-destructive project-local harness hook/settings management in `bobp install`/`update`/`diff`.
3. **Dogfooding & drift parity:** Running `uv run bobp update .` updates this repository's `.claude/settings.json`, `.gemini/settings.json`, `.codex/hooks.json`, `.agents/skills/resume/SKILL.md`, `AGENTS.md`, and all synced skills/docs cleanly; `uv run bobp diff .` reports zero drift; `bobp make test` and `bobp make lint` pass.
4. **Failure / regression guard:** An automated test fails if any active packaged skill or protocol doc recommends `/compact` as a workflow (warnings/prohibitions against compaction are permitted) or if `bobp diff .` detects drift between packaged templates and installed copies.

---

## Out of Scope
- Editing home-directory or global harness configuration files (`~/.claude`, `~/.codex`, `~/.gemini`).
- Automatically invoking `/clear` from a hook or skill (`/clear` is a user-only TUI command).
- Automatically trusting Codex project hooks (Codex requires user action via `/hooks`).
- Adding new Python or Node runtime dependencies, Make targets, or external services.
- Git commits, version bumps (`bobp/__init__.py`), tags, or PyPI releases without explicit owner direction.

## Open Questions
1. None — all product scope and harness-specific constraints were confirmed by the owner on 2026-12-16; exact CLI subcommand name and JSON merge details are deferred to Morpheus's architecture step.
