# UAT Plan: Sprint 7 — Multi-Harness Compact Blocking & `/prep-clear` → `/clear` → `/resume`

> **Sprint record (2027-01-01).** For current project behavior, see the [protocol guide](../../agents/docs/BOB_PROTOCOL.md) and [SDLC](../SDLC.md).

- **Stories / criteria:** `STORY-CMP-1..4`, [`docs/sprints/USER_STORIES_SPRINT7.md`](USER_STORIES_SPRINT7.md), [`docs/sprints/ARCH_SPRINT7.md`](ARCH_SPRINT7.md) (`ADR-S7-1..6`)
- **Environment and build:** `main` working tree (uncommitted), `bobp 0.5.3`, Python 3.15 (`uv`), Linux
- **Date / tester:** 2026-12-16, Trin (scripted & live CLI probes); handed off to Smith for Stage 3 CLI UX (`*user test sprint-7`)
- **Entry conditions:** Phase 1 and Phase 2 QA UAT, Switch security gates (Gate 5a), Morpheus code reviews, and Tank's clean-environment SDLC conformance check (`Task C.1`) all passed; all destructive/hostile probes run in isolated scratch directories (`build/uat_phase1/`, `pytest` `tmp_path`) with isolated `HOME`
- **Exit conditions:** Every in-scope acceptance criterion passes with recorded evidence; any remaining offline/interactive gaps or open issues are listed with impact and owner

## Scenarios

### UAT-1: `bobp block-compact` normal invocation, `--help`, and discoverability

- **Linked criterion:** `STORY-CMP-1` AC1, AC2, AC3; `ADR-S7-1`
- **Preconditions and data:** Clean working directory (no Bob Protocol files required); `.venv/bin/bobp` on `PATH`.
- **Steps:**
  1. Run `.venv/bin/bobp --help` and confirm `block-compact` appears under `subcommands:`.
  2. Run `.venv/bin/bobp block-compact --help` and check exit code, `stdout`, and `stderr`.
  3. Run `.venv/bin/bobp block-compact` in an empty scratch directory and capture `stdout`, `stderr`, exit code, and directory contents.
- **Expected observable outcome:** `bobp --help` lists `block-compact`. `bobp block-compact --help` exits `0`, prints usage and exit codes (`0` help, `2` compact block) to `stdout`, and makes no file writes. `bobp block-compact` exits `2`, writes 0 bytes to `stdout`, writes the fixed action-first `/prep-clear` → `/clear` → `/resume` directive to `stderr`, and leaves the directory empty.
- **Actual outcome:** `bobp --help` listed `block-compact`; `--help` exited `0` with usage + exit codes; normal invocation exited `2`, `stdout` was empty (`0` bytes), `stderr` emitted the fixed 5-line directive, and zero files were created.
- **Verdict:** PASS
- **Evidence / issue:** Phase 1 live CLI probe (`build/uat_phase1/`, cleaned up) and `tests/test_block_compact.py` (`20 passed` across `block_compact or hook_layout`).

### UAT-2: `bobp block-compact` hostile `stdin` and broken-inventory resilience (negative path)

- **Linked criterion:** `STORY-CMP-1` AC4; `ADR-S7-1`
- **Preconditions and data:** Isolated scratch directory outside a Bob Protocol project, plus a scratch directory containing a FIFO at `agents/.bobp-inventory` and a symlinked `agents/.bobp-inventory`.
- **Steps:**
  1. Pipe empty input, valid JSON, malformed bytes containing ANSI escape sequences, and a 1 MiB payload into `.venv/bin/bobp block-compact`.
  2. Invoke `.venv/bin/bobp block-compact` inside the scratch directory with a FIFO `agents/.bobp-inventory` (with no writer) under a 2-second timeout.
- **Expected observable outcome:** Command returns immediately (no hang), exits `2`, leaves `stdout` empty, emits only the fixed `stderr` directive without echoing/interpolating `stdin` or printing any version-check warning.
- **Actual outcome:** All inputs and the FIFO/symlink `agents/.bobp-inventory` cases returned immediately with exit `2`, empty `stdout`, and the exact fixed `stderr` directive.
- **Verdict:** PASS
- **Evidence / issue:** Phase 1 live CLI probe and `tests/test_block_compact.py`.

### UAT-3: Fresh `bobp install` multi-harness wiring, Codex notice, and home-directory boundary

- **Linked criterion:** `STORY-CMP-2` AC1, AC5, AC6 (home boundary); `ADR-S7-2`
- **Preconditions and data:** Empty scratch project `<dir>` and isolated `HOME=<tmp_home>` (empty).
- **Steps:**
  1. Run `HOME=<tmp_home> .venv/bin/bobp install <dir>`.
  2. Inspect `<dir>/.claude/settings.json`, `<dir>/.gemini/settings.json`, `<dir>/.codex/hooks.json`, `agents/.bobp-inventory`, command output, and `<tmp_home>`.
- **Expected observable outcome:** All three project-local harness files are created calling `bobp block-compact` (`.claude/settings.json`: `PreCompact` + `env.DISABLE_AUTO_COMPACT="1"`; `.gemini/settings.json`: `PreCompress` + `model.compressionThreshold=0.99`; `.codex/hooks.json`: `PreCompact`). The three user-shared files are excluded from `agents/.bobp-inventory`. Output prints the Codex `/hooks` trust notice once. `<tmp_home>` remains empty (zero global files created).
- **Actual outcome:** All three files created with exact expected JSON contracts; excluded from `agents/.bobp-inventory`; Codex `/hooks` notice printed once; `<tmp_home>` untouched.
- **Verdict:** PASS
- **Evidence / issue:** Phase 1 live CLI probe and `tests/test_hook_layout.py`.

### UAT-4: Non-destructive merge over existing user harness configs

- **Linked criterion:** `STORY-CMP-2` AC2; `ADR-S7-3`
- **Preconditions and data:** Scratch project `<dir>` pre-populated with custom `.claude/settings.json` (unrelated top-level keys, custom `env.FOO`, stale `env.DISABLE_AUTO_COMPACT="0"`, custom `PreCompact` hook + non-dict list item), `.gemini/settings.json` (custom `model.name`, stale `model.compressionThreshold=0.5`, custom `PreCompress` hook), and `.codex/hooks.json` (custom hook).
- **Steps:**
  1. Run `.venv/bin/bobp install <dir>` (and verify on `bobp update <dir>`).
  2. Parse all three JSON files and compare user entries against pre-run fixtures.
- **Expected observable outcome:** All unrelated user keys, sibling `env`/`model` keys, and existing hooks (including non-dict items) are preserved verbatim; Bob Protocol keys (`DISABLE_AUTO_COMPACT: "1"`, `compressionThreshold: 0.99`) and `bobp block-compact` hook groups are added/enforced.
- **Actual outcome:** All unrelated user keys, custom hooks, and non-dict list entries were preserved verbatim; stale Bob Protocol values were updated to `"1"` and `0.99` and `bobp block-compact` hooks were appended.
- **Verdict:** PASS
- **Evidence / issue:** Phase 1 live CLI probe and `tests/test_hook_layout.py`.

### UAT-5: Idempotency, `--dry-run` planned tense, Codex notice gating, and `bobp diff`

- **Linked criterion:** `STORY-CMP-2` AC3, AC5; `ADR-S7-3`
- **Preconditions and data:** Scratch project `<dir>` already installed via UAT-3.
- **Steps:**
  1. Run `.venv/bin/bobp update <dir>` a second time and capture output and file mtimes.
  2. Run `.venv/bin/bobp diff <dir>`.
  3. Delete `.codex/hooks.json` and lower `compressionThreshold` in `.gemini/settings.json`; run `.venv/bin/bobp diff <dir>`.
  4. Run `.venv/bin/bobp update --dry-run <dir>` and verify output tense and that files on disk remain unchanged.
  5. Run `.venv/bin/bobp update <dir>` and re-run `.venv/bin/bobp diff <dir>`.
- **Expected observable outcome:** Second `update` reports no changes, duplicates no hooks, does not rewrite compliant files, and suppresses the Codex notice on no-op. `diff` exits `0` when clean and reports missing/mismatched entries when drifted. `--dry-run` prints planned/future tense plus the Codex `/hooks` notice and writes zero files. Real `update` restores clean `diff`.
- **Actual outcome:** Idempotent no-op confirmed (zero rewrites, quiet Codex notice); `diff` accurately reported missing `.codex/hooks.json` and mismatched `compressionThreshold`; `--dry-run` used planned tense and left disk untouched; subsequent `update` restored exit-`0` clean `diff`.
- **Verdict:** PASS
- **Evidence / issue:** Phase 1 live CLI probe, Phase 2 dogfood `--dry-run` check, and `tests/test_hook_layout.py`.

### UAT-6: `.gitignore` un-ignore compatibility and symlinked `.gitignore` safety

- **Linked criterion:** `STORY-CMP-2` AC4, AC6 (`.gitignore` symlink); `ADR-S7-5`
- **Preconditions and data:** (a) Scratch project with root `.gitignore` containing `.claude/*` and `!.claude/agents/`; (b) scratch project with `.gitignore` as a symlink to an external file.
- **Steps:**
  1. On (a), run `.venv/bin/bobp update --dry-run <dir>` and confirm `.gitignore` is unchanged; then run `.venv/bin/bobp update <dir>` and inspect `.gitignore`.
  2. On (b), run `.venv/bin/bobp install <dir>` and inspect stdout/stderr and the symlink target.
- **Expected observable outcome:** On (a), `--dry-run` previews `!.claude/settings.json` without writing; real `update` appends minimal `!.claude/settings.json` without duplicating `.claude/*` or hiding existing files. On (b), `bobp` prints a warning and leaves the symlinked `.gitignore` target untouched.
- **Actual outcome:** Minimal `!.claude/settings.json` rule previewed in `--dry-run` and appended on real `update` (also verified on this repo's root `.gitignore`); symlinked `.gitignore` emitted a clear warning and left the target unmodified.
- **Verdict:** PASS
- **Evidence / issue:** Phase 1 live CLI probe, root `.gitignore` inspection, and `tests/test_hook_layout.py`.

### UAT-7: Hostile-tree & malformed-JSON fail-closed preflight (negative path)

- **Linked criterion:** `STORY-CMP-2` AC6; `ADR-S7-4`
- **Preconditions and data:** Separate isolated scratch projects each containing one defect: (a) malformed JSON in `.claude/settings.json`; (b) JSON array root `[]` in `.gemini/settings.json`; (c) symlinked `.codex/hooks.json` pointing outside `<dir>`; (d) symlinked `.claude` directory; (e) FIFO at `.codex/hooks.json`; (f) >256 KiB `.claude/settings.json`.
- **Steps:**
  1. Run `.venv/bin/bobp update <dir>` (and `bobp install <dir>`) on each defective scratch project under a 2-second timeout.
  2. Check exit code, `stderr`, and filesystem state (including sibling valid files and symlink targets).
- **Expected observable outcome:** Every case fails closed in preflight with exit `1`, no hang, an actionable sanitized `stderr` error naming the file and problem, and zero files modified anywhere in `<dir>` or symlink targets (all-or-nothing guarantee).
- **Actual outcome:** All six hostile/malformed fixtures failed immediately in preflight with exit `1`, clear actionable `stderr` messages, zero hangs, and zero writes to any file or symlink target.
- **Verdict:** PASS
- **Evidence / issue:** Phase 1 live CLI probe and `tests/test_hook_layout.py`.

### UAT-8: Standalone `resume` skill packaging, spec compliance, routing, and empty-checkpoint fallback

- **Linked criterion:** `STORY-CMP-3` AC1, AC2, AC3, AC4, AC5; `ADR-S7-6`
- **Preconditions and data:** Current repo checkout after `uv run bobp update .`.
- **Steps:**
  1. Count packaged skills in `bobp/templates/agents/skills/` and installed skills in `.agents/skills/`; verify `resume/SKILL.md.txt` and `.agents/skills/resume/SKILL.md` exist.
  2. Run `uv run bobp make test-q ARGS="-k 'skill_spec or skill_layout or role_migration'"`.
  3. Inspect `.agents/skills/resume/SKILL.md`, `AGENTS.md`, and `.agents/skills/init/SKILL.md` for cold-start recovery steps, direct `/resume`/`*resume` routing, Mode B delegation, and explicit empty-checkpoint fallback.
- **Expected observable outcome:** 34 packaged and 34 installed skills (verified baseline 33 → 34 per `ADR-S7-6`; note draft story text said 35 → 36 before baseline count was verified). All skill spec tests pass. `resume/SKILL.md` reads `agents/CHAT.md` tail + `agents/PROJECT.md` + `agents/<persona>/state.md`, logs `*resume`, skips greetings/cards/test runs, and explicitly falls back to `init`/asking the user when no checkpoint exists. `AGENTS.md` routes `/resume`/`*resume` directly to `resume`; `init` delegates Mode B to `resume`.
- **Actual outcome:** 34 packaged and 34 installed skills verified; `49 passed, 356 deselected, 338 subtests passed in 3.27s`; recovery steps, empty-checkpoint fallback, `AGENTS.md` routing, and `init` Mode B delegation all verified.
- **Verdict:** PASS
- **Evidence / issue:** Phase 2 UAT (`agents/trin/state.md`), `tests/test_skill_spec.py`, `tests/test_skill_layout.py`.

### UAT-9: `/compact` scrub across packaged templates and automated regression guard

- **Linked criterion:** `STORY-CMP-4` AC1, AC4
- **Preconditions and data:** Packaged templates under `bobp/templates/` and test suite.
- **Steps:**
  1. Search `bobp/templates/` for `*prep-compact` and `/compact`.
  2. Inspect `prep-clear`, `init`, `bob-protocol`, `bloop`, `prompt`, `BOB_AGENTS.md`, `WALKTHROUGH.md`, `sprint`, and `HELP.md` for proactive low-context warnings and standardized `/prep-clear` → `/clear` → `/resume` instructions.
  3. Verify the automated regression test in `tests/test_skill_spec.py` fails on `/compact` workflow recommendations while permitting explicit prohibitions/warnings.
- **Expected observable outcome:** Zero `*prep-compact` occurrences; every `/compact` mention is an explicit prohibition/warning; proactive low-context warnings and `/prep-clear` → `/clear` → `/resume` are consistent across all listed templates; automated regression guard passes.
- **Actual outcome:** `grep` confirmed zero `*prep-compact` references and all `/compact` occurrences are explicit prohibitions/warnings; proactive low-context guidance and `/prep-clear` → `/clear` → `/resume` standardized across all listed templates; regression test passes.
- **Verdict:** PASS
- **Evidence / issue:** Phase 2 UAT (`agents/trin/state.md`) and `tests/test_skill_spec.py`.

### UAT-10: Dogfooding, `docs/SDLC.md` §7 parity, full suite, lint, security scan, and zero drift

- **Linked criterion:** `STORY-CMP-4` AC2, AC3, AC4
- **Preconditions and data:** Clean-environment rebuild (`distclean` + `uv sync --python 3.15 --locked --extra dev`) on `main` working tree.
- **Steps:**
  1. Verify `docs/SDLC.md` §7 documents 34 packaged skills (including `resume`), `bobp block-compact`, and non-destructive multi-harness hook/settings management.
  2. Verify `.claude/settings.json`, `.gemini/settings.json`, `.codex/hooks.json`, and `.gitignore` in the repository root.
  3. Run `uv run bobp diff .`, `uv run bobp update . --dry-run`, `uv run bobp make test`, `uv run bobp make lint`, `uv run bobp make security-scan`, and `uv run bobp make build`.
- **Expected observable outcome:** `docs/SDLC.md` §7 matches shipped behavior; `bobp diff .` exits `0` (zero drift); `update . --dry-run` is a quiet no-op; full test suite, Mermaid lint, security scan, and package build all pass.
- **Actual outcome:** `docs/SDLC.md` §7 updated and verified; `bobp diff .` exited `0` (zero drift); `update . --dry-run` was a quiet no-op; `bobp make test` passed (`403 passed, 2 skipped, 435 subtests passed in 27.60s`); `bobp make lint`, `bobp make security-scan` (0 accepted advisories), and `bobp make build` (`bobp-0.5.3`) all passed.
- **Verdict:** PASS
- **Evidence / issue:** Phase 2 UAT (`agents/trin/state.md`) and Tank's clean-rebuild verification (`agents/tank/state.md`, `agents/CHAT.md`).

## Results and Handoff

- **Passed / failed / blocked:** 10 / 0 / 0 (`UAT-1` through `UAT-10` all PASS)
- **Open issues and impact:**
  1. **Interactive harness TUI hook execution not driven live** (Low; owner: Smith / project owner spot-check) — Automated/CLI UAT verified `bobp block-compact` directly and verified exact JSON schemas for `.claude/settings.json`, `.gemini/settings.json`, and `.codex/hooks.json`, but did not drive interactive Claude Code, Gemini CLI, or Codex CLI (`/hooks` trust flow) sessions to trigger live compaction.
  2. **Live paid `bobp persona-eval` not run** (Low; owner: project owner approval per `docs/SDLC.md` §5) — Offline skill spec, layout, and regression tests passed; live LLM behavioral eval of `resume` / `prep-clear` remains gated on explicit owner approval.
  3. **Python SAST gap in `make security-scan`** (Noted by Switch in Gate 5a; Low; owner: Switch/Tank backlog) — `gitleaks`, `pip-audit`, and `npm audit` all passed; Python diff was reviewed manually.
- **Overall verdict:** PASS for offline acceptance (`STORY-CMP-1..4` and `ADR-S7-1..6` verified with zero drift and zero test/lint/security regressions).
- **Handoff evidence:** `agents/trin/state.md`, `agents/tank/state.md`, and `agents/CHAT.md` handoff to `@Smith *user test sprint-7`.
