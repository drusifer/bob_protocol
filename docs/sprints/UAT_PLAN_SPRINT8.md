# UAT Plan: Sprint 8 — `AGENTS.md` Single Source of Operating Rules

> **Sprint record (2027-01-01).** For current project behavior, see the [protocol guide](../../agents/docs/BOB_PROTOCOL.md) and [SDLC](../SDLC.md).

- **Stories / criteria:** `STORY-AGS-1` (AC 1–6), `STORY-AGS-2` (AC 1–5), `STORY-AGS-3` (AC 1–8), `STORY-AGS-4` (AC 1–6), `STORY-AGS-5` (AC 1–5), `ADR-AGS-1..6`, Smith R1–R5, and live harness checks V-1..V-3 (`docs/sprints/USER_STORIES_AGENTS_SINGLE_SOURCE.md`, `task.md` Tasks 1.2, 2.2, 3.2, C.3).
- **Environment and build:** Windows 11, Python 3.15 managed by `uv`, `uv run bobp` (working tree on `main`, dogfooded via `uv run bobp update .`), owner decisions confirmed (`OD-1 = (a)` warn-only no-op `check_overwrite_policy()`, `Q1 = yes` `@AGENTS.md` stubs); host CLIs `claude 2.1.352`, `codex-cli 0.179.0`, `gemini 0.33.0`.
- **Date / tester:** 2026-12-18 / Trin (QA Guardian & Lead SDET).
- **Entry conditions:** Phase 1 templates (`bobp/templates/root/{AGENTS,CLAUDE,GEMINI}.md.txt` + 18-template `BOB_AGENTS` scrub), Phase 2 generators/CLI (`_skill_layout.py`, `_bob_manage.py`, `bob_install.py`) + tests, and Phase 3 dogfood sync (`uv run bobp update .`) complete; allow-rules D1 and SEC-019/020/021 cleared QA.
- **Exit conditions:** All offline/automated scenarios (`UAT-1..UAT-8`) and full regression suite (`bobp make test`) PASS with 0 failures; live harness probes (`UAT-9..UAT-11`, V-1..V-3) executed non-destructively with honest PASS/BLOCKED verdicts and clear follow-up for any external environment blocks.

## Scenarios

### UAT-1: Packaged root rules template, `@AGENTS.md` stubs, zero `BOB_AGENTS`, size budget, and dogfood parity

- **Linked criterion:** `STORY-AGS-1` AC 1–4, `STORY-AGS-2` AC 1, `STORY-AGS-4` AC 2 & 4, `STORY-AGS-5` AC 4–5, `ADR-AGS-1`, Smith R4.
- **Preconditions and data:** Synced repository checkout (`uv run bobp update .` completed; no hand-edited installed artifacts).
- **Steps:**
  1. Inspect root `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, and `bobp/templates/root/{AGENTS,CLAUDE,GEMINI}.md.txt`.
  2. Verify all required sections (State Management Protocol, Shared Persona Baseline, The Team + Delegate to Persona Subagents, 10-persona table, Core Operational Principles 1–11), exact single occurrence of session-start (`bob-init`/`unpack`) and standing subagent request, zero `../` links, all relative links resolving from project root, trailing marker line `<!-- Installed by bobp and overwritten by \`bobp update\`. -->`, LF-only UTF-8 (no BOM), and byte size `< 24576` (`ROOT_RULES_BUDGET_BYTES`).
  3. Verify `CLAUDE.md` and `GEMINI.md` exact 3-part structure: one `@`-free plain sentence naming the harness and `agents/PROJECT.md`, blank line, `@AGENTS.md`, blank line, marker line.
  4. Scan `bobp/templates/`, `.agents/skills/`, `.claude/agents/`, `.codex/agents/`, `.gemini/agents/`, `agents/docs/`, `agents/templates/`, `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md` for `BOB_AGENTS`; confirm `agents/BOB_AGENTS.md` does not exist.
  5. Run `uv run bobp update . --dry-run` and `uv run bobp diff .`.
- **Expected observable outcome:** Every check passes; `AGENTS.md` `< 24 KiB`; zero `BOB_AGENTS` hits; `agents/BOB_AGENTS.md` absent; `update . --dry-run` prints `No changes.` (exit 0); `diff .` prints zero drift lines (exit 0).
- **Actual outcome:** All sections and Principles 1–11 present; session-start count = 1; standing subagent request count = 1; 0 broken links and 0 `../` links; ends with exact marker; LF-only UTF-8; `AGENTS.md` size = **12,160 bytes** (49.5% of 24 KiB budget / 37.1% of Codex 32 KiB limit); both stubs match 3-part order with `@`-free sentence 1; 0 `BOB_AGENTS` hits across all templates and installed copies; `agents/BOB_AGENTS.md` absent; `bobp update . --dry-run` → `No changes.` (exit 0); `bobp diff .` clean (exit 0).
- **Verdict:** PASS
- **Evidence / issue:** Automated probe `UAT-1` (`ags_uat.py`) + direct read of `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`.

### UAT-2: `bobp install --dry-run` (fresh dir, existing `agents/` guard, and overwrite preview)

- **Linked criterion:** `STORY-AGS-3` AC 5, `ADR-AGS-5`, Smith R1 & R3.
- **Preconditions and data:** Three isolated scratch directories under `build/trin_ags_uat/`: empty `u2_empty/`, `u2_has_agents/agents/`, and `u2_preexisting/` containing hand-written `AGENTS.md` and `CLAUDE.md`.
- **Steps:**
  1. Run `uv run bobp install --dry-run build/trin_ags_uat/u2_empty`.
  2. Run `uv run bobp install --dry-run build/trin_ags_uat/u2_has_agents`.
  3. Run `uv run bobp install --dry-run build/trin_ags_uat/u2_preexisting`.
- **Expected observable outcome:**
  1. Exit 0; banner says `previewing BobProtocol install`; last 3 action lines before `Plan:` are `+ AGENTS.md`, `+ CLAUDE.md`, `+ GEMINI.md`; no `Run \`bobp tldr\`` line; no overwrite notice; directory remains completely empty.
  2. Exit 1 with `already exists` on stderr; zero files written.
  3. Exit 0; prints `Will replace AGENTS.md, CLAUDE.md with the Bob Protocol rules.` and `Commit these files first, or copy out anything you want to keep, then move project facts to agents/PROJECT.md.` immediately after `Plan:` and before `.gitignore` and Codex notices; zero `git show` promise; original files untouched and `GEMINI.md` not created.
- **Actual outcome:** All three sub-checks matched expected behavior verbatim (`u2a=True`, `u2b=True`, `u2c=True`; `last3=['+ AGENTS.md', '+ CLAUDE.md', '+ GEMINI.md']`; zero writes in all 3 dirs).
- **Verdict:** PASS
- **Evidence / issue:** Automated probe `UAT-2` (`ags_uat.py`), scratch cleaned up.

### UAT-3: `bobp install` over hand-written `AGENTS.md` and `CLAUDE.md` (notice ordering, conditional recovery, zero `.bak`)

- **Linked criterion:** `STORY-AGS-3` AC 1–4 & 7–8, `STORY-AGS-4` AC 5, `ADR-AGS-2`, `ADR-AGS-6` (`OD-1 = (a)`), Smith R2 & R3.
- **Preconditions and data:** Isolated `build/trin_ags_uat/u3_overwrite/` containing hand-written `AGENTS.md`, `CLAUDE.md`, and a pre-existing `AGENTS.md.bak` (`preexisting backup\n`).
- **Steps:** Run `uv run bobp install build/trin_ags_uat/u3_overwrite`.
- **Expected observable outcome:** Exit 0; last 3 action lines before `Apply complete:` are `~ AGENTS.md`, `~ CLAUDE.md`, `+ GEMINI.md`; overwrite notice prints immediately after `Apply complete:` and before `Lines appended to .gitignore:` and `Note (Codex):`; names ONLY `AGENTS.md, CLAUDE.md` (not created `GEMINI.md`); includes `If it was committed, recover your previous text from git:  git show HEAD:AGENTS.md`, `Keep project facts in agents/PROJECT.md (bobp never rewrites it).`, and `Preview this next time with: bobp update <dir> --dry-run`; zero new `.bak` files created and pre-existing `AGENTS.md.bak` untouched; `agents/BOB_AGENTS.md` not created.
- **Actual outcome:** Exit 0; `last3=['~ AGENTS.md', '~ CLAUDE.md', '+ GEMINI.md']`; exact ordering `Apply complete:` < overwrite notice < `.gitignore` lines < `Note (Codex):`; exact conditional `git show HEAD:AGENTS.md` and `bobp update <dir> --dry-run` wording; `baks=['AGENTS.md.bak']` (pre-existing file intact, zero new backups); `agents/BOB_AGENTS.md` absent.
- **Verdict:** PASS
- **Evidence / issue:** Automated probe `UAT-3` (`ags_uat.py`), scratch cleaned up.

### UAT-4: `bobp update --dry-run` over a single hand-written root file

- **Linked criterion:** `STORY-AGS-3` AC 5 & 7, Smith R2 & R3.
- **Preconditions and data:** Installed scratch project `u3_overwrite/` with only `CLAUDE.md` modified to `edited claude\n`.
- **Steps:** Run `uv run bobp update --dry-run build/trin_ags_uat/u3_overwrite`.
- **Expected observable outcome:** Exit 0; prints `Will replace CLAUDE.md with the Bob Protocol rules.` (naming only `CLAUDE.md`) and `Commit these files first...`; zero `git show` claim; `CLAUDE.md` bytes unchanged.
- **Actual outcome:** Exit 0; exact notice naming only `CLAUDE.md`, zero `git show` claim, `CLAUDE.md` remained `edited claude\n`.
- **Verdict:** PASS
- **Evidence / issue:** Automated probe `UAT-4` (`ags_uat.py`), scratch cleaned up.

### UAT-5: Directory named `AGENTS.md` (negative path, skip + exit 0)

- **Linked criterion:** `STORY-AGS-1` AC 6, Architecture §4 & §6, Smith R5.
- **Preconditions and data:** Isolated `build/trin_ags_uat/u5_dir/` containing directory `AGENTS.md/keep.txt` (`stay\n`).
- **Steps:** Run `uv run bobp install build/trin_ags_uat/u5_dir`.
- **Expected observable outcome:** Exit 0; prints `! AGENTS.md  (is a directory; rules not installed — rename it and re-run bobp update)`; directory `AGENTS.md/` and `keep.txt` left untouched; `CLAUDE.md` and `GEMINI.md` installed normally.
- **Actual outcome:** Exit 0; exact skip message printed; `AGENTS.md/keep.txt` untouched; `CLAUDE.md` and `GEMINI.md` created as regular files.
- **Verdict:** PASS
- **Evidence / issue:** Automated probe `UAT-5` (`ags_uat.py`), scratch cleaned up.

### UAT-6: Symlinked `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md` (SEC-006 link replacement without touching targets)

- **Linked criterion:** `STORY-AGS-3` AC 6, Architecture §4 & §6 (SEC-006), `task.md` Task 2.2.
- **Preconditions and data:** Isolated `build/trin_ags_uat/u6_symlink/` with `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md` symlinked to files in sibling `u6_outside/secret_*.md`.
- **Steps:** Run `uv run bobp install build/trin_ags_uat/u6_symlink`.
- **Expected observable outcome:** Per `STORY-AGS-3` AC 6 and Architecture §6 (SEC-006), exit 0; all three symlinks are atomically replaced as links by regular LF UTF-8 files (`is_symlink() == False`); outside target files are never read or modified.
- **Actual outcome:** Exit 0; all three replaced with regular files (`is_symlink() == False`); all three outside target files retained exact original `SECRET <name>\n` content.
- **Verdict:** PASS
- **Evidence / issue:** Automated probe `UAT-6` (`ags_uat.py`), scratch cleaned up.

### UAT-7: Legacy project migration (`agents/BOB_AGENTS.md` removal + legacy `GEMINI.md` symlink)

- **Linked criterion:** `STORY-AGS-2` AC 5, `STORY-AGS-4` AC 1 & 6.
- **Preconditions and data:** Isolated `build/trin_ags_uat/u7_legacy/` with `agents/BOB_AGENTS.md` and symlink `GEMINI.md -> agents/BOB_AGENTS.md`.
- **Steps:** Run `uv run bobp update build/trin_ags_uat/u7_legacy`.
- **Expected observable outcome:** Exit 0; output lists `- agents/BOB_AGENTS.md`; `agents/BOB_AGENTS.md` deleted; `GEMINI.md` symlink replaced with real stub file (no dangling link); `AGENTS.md` and `CLAUDE.md` installed; zero `.bak` files.
- **Actual outcome:** Exit 0; `- agents/BOB_AGENTS.md` printed; `agents/BOB_AGENTS.md` deleted; `GEMINI.md` is a regular file matching packaged stub; `AGENTS.md` and `CLAUDE.md` match packaged templates; zero `.bak` files.
- **Verdict:** PASS
- **Evidence / issue:** Automated probe `UAT-7` (`ags_uat.py`), scratch cleaned up.

### UAT-8: CRLF checkout idempotency, repeat `bobp update` no-op, `bobp diff`, and full regression test suite

- **Linked criterion:** `STORY-AGS-5` AC 1–4, `ADR-AGS-4`.
- **Preconditions and data:** Fresh installed scratch project `build/trin_ags_uat/u8_crlf/` with `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md` converted to CRLF (`\r\n`), plus full repository checkout.
- **Steps:**
  1. Run `uv run bobp update build/trin_ags_uat/u8_crlf` and `uv run bobp diff build/trin_ags_uat/u8_crlf`.
  2. Run full test suite via `uv run bobp make test`.
- **Expected observable outcome:**
  1. `update` exits 0 with `No changes.` and zero overwrite notice; CRLF bytes left untouched; `diff` exits 0 with zero drift lines.
  2. Full `bobp make test` exits 0 with 0 failures.
- **Actual outcome:**
  1. `update` exited 0 (`No changes.`, no overwrite notice, CRLF bytes preserved); `diff` exited 0 with zero drift lines.
  2. `uv run bobp make test` exited 0: **448 passed, 0 failed, 33 skipped, 460 subtests passed** in 78.27s (`build/build.out`).
- **Verdict:** PASS
- **Evidence / issue:** Automated probe `UAT-8` (`ags_uat.py`) + `build/build.out` (CHAT.md 2026-12-18 03:22:50).

### UAT-9 (Live V-1): Gemini CLI `/memory show` loads operating rules via `@AGENTS.md`

- **Linked criterion:** `STORY-AGS-2` AC 3, Architecture §8 V-1.
- **Preconditions and data:** Synced repository root; Gemini CLI `0.33.0` (`C:\Users\drusi\AppData\Roaming\npm\gemini.cmd`).
- **Steps:** Run non-interactive read-only probe `"" | gemini.cmd -p "Without calling any tools or reading any files, quote Core Operational Principle 11 verbatim from your already-loaded GEMINI.md / project memory." --output-format json`.
- **Expected observable outcome:** Gemini CLI loads `GEMINI.md` → `@AGENTS.md` at session start and quotes Principle 11 without reading files.
- **Actual outcome:** Re-probed 2026-12-18 (post-reset pass): Gemini CLI `0.33.0` still prompts for interactive Google OAuth browser authorization (`Please visit the following URL to authorize the application ... Enter the authorization code:`) and cannot authenticate non-interactively in this headless shell. Stopped cleanly without bypassing auth. (Note: `GEMINI.md` matches the exact `@AGENTS.md` import spec, and the Antigravity host harness expanded `GEMINI.md` → `@AGENTS.md`.)
- **Verdict:** BLOCKED
- **Evidence / issue:** External environment/auth gap — interactive Google OAuth login required on this host. Owner follow-up: run `/memory show` in an authenticated Gemini CLI session and confirm Principle 11 appears.

### UAT-10 (Live V-2): Claude Code `/memory` loads operating rules via `@AGENTS.md` (single vs. double load / OD-2)

- **Linked criterion:** `STORY-AGS-2` AC 2, Architecture §2 & §8 V-2, `OD-2`.
- **Preconditions and data:** Synced repository root; Claude Code `2.1.352` (`C:\Users\drusi\.local\bin\claude.exe`); rate limit reset.
- **Steps:**
  1. Run zero-tool read-only probe `"" | claude -p --model haiku --tools "" --no-session-persistence --output-format json "..."` asking to quote Core Operational Principle 11 verbatim, check heading count, and list loaded instruction files.
  2. Run second zero-tool probe asking for exact `Contents of ...` headers and exact count of `Core Operational Principles (DRY)` across all loaded memory blocks.
- **Expected observable outcome:** Claude Code quotes Principle 11 verbatim without opening any file and reports load count (1 = PASS; 2 = open until owner decides `OD-2`).
- **Actual outcome:** Re-verified live 2026-12-18 after rate-limit reset (exit 0 on both probes, `claude-haiku-5-5`, zero tools, 1 turn each):
  1. Session `4d75bae7-b9a2-4bd5-9a72-28c3bf37c37a` (3.3s): quoted Core Operational Principle 11 verbatim (`"**Edit Files With Edit Tools, Not Shell Rewrites**: Change file contents with the harness's dedicated edit/write tools (e.g. Edit, Write), which are reviewable and fail loudly on a mismatch. Do not use \`sed -i\`, \`awk\`, \`perl -pi\`, or shell redirects/heredocs to modify files in place. Read-only use of these tools for inspection is fine."`) without reading any files; reported `# All Agents' General Instructions` count = **1**. (HTML marker comment `<!-- ... -->` is stripped by Claude Code's memory loader as expected.)
  2. Session `6bba732c-e53d-4238-ab8a-74207724da24` (2.58s): confirmed exact loaded headers `Contents of C:\Users\drusi\VSCode_Projects\BobProtocol\CLAUDE.md (project instructions, checked into the codebase):` and `Contents of C:\Users\drusi\VSCode_Projects\BobProtocol\AGENTS.md (project instructions, checked into the codebase):` with exact occurrence count of `Core Operational Principles (DRY)` = **1** (single deduplicated load; zero double-load overhead).
- **Verdict:** PASS
- **Evidence / issue:** Live Claude Code `2.1.352` sessions `4d75bae7-b9a2-4bd5-9a72-28c3bf37c37a` and `6bba732c-e53d-4238-ab8a-74207724da24` (`--tools ""`, 0 tool calls). **OD-2 resolved (PASS):** rules load exactly once (1x), so keeping the `CLAUDE.md` `@AGENTS.md` stub incurs zero double-load overhead.

### UAT-11 (Live V-3): Codex CLI loads root `AGENTS.md` without truncation

- **Linked criterion:** `STORY-AGS-1` AC 1, `STORY-AGS-2` AC 4, Architecture §8 V-3 & §9 Q4.
- **Preconditions and data:** Synced repository root (`AGENTS.md` = 12,160 bytes); OpenAI Codex CLI `0.179.0` (`C:\Users\drusi\AppData\Roaming\npm\codex.cmd`).
- **Steps:** Run read-only zero-tool probe `"" | codex.cmd exec -s read-only "Do not run any shell commands, do not read any files, and do not run bob-init. Strictly from your already-loaded AGENTS.md project instructions in context, answer in 2 lines: (1) Quote Core Operational Principle 11 verbatim. (2) Confirm whether the final marker comment 'Installed by bobp' is present at the end of AGENTS.md without truncation."`.
- **Expected observable outcome:** Codex CLI quotes Core Operational Principle 11 verbatim and confirms the trailing marker comment is present without truncation, using zero tool calls.
- **Actual outcome:** Exit 0 (`session id: 01a2883d-ab83-79d1-b74f-ec0fb5eda51a`, zero tool calls). Quoted verbatim: `11. **Edit Files With Edit Tools, Not Shell Rewrites**: Change file contents with the harness's dedicated edit/write tools (e.g. Edit, Write), which are reviewable and fail loudly on a mismatch. Do not use \`sed -i\`, \`awk\`, \`perl -pi\`, or shell redirects/heredocs to modify files in place. Read-only use of these tools for inspection is fine.` and confirmed: `Yes, the final marker is present without truncation: <!-- Installed by bobp and overwritten by \`bobp update\`. -->`.
- **Verdict:** PASS
- **Evidence / issue:** Live `codex-cli 0.179.0` execution transcript (`sandbox: read-only`, 0 tool calls).

## Results and Handoff

- **Passed / failed / blocked:** **10 PASS** (`UAT-1..UAT-8`, `UAT-10` / V-2, `UAT-11` / V-3) / **0 FAIL** / **1 BLOCKED** (`UAT-9` / V-1 Gemini CLI interactive OAuth). Full regression suite: **448 passed, 0 failed, 33 skipped, 460 subtests passed** (78.27s).
- **Open issues and impact:**
  - **V-1 (`UAT-9`, BLOCKED — env/auth, owner):** Gemini CLI `0.33.0` requires interactive Google OAuth sign-in on this host before `/memory show` can be verified live.
  - **V-2 (`UAT-10`, CLOSED — PASS):** Live Claude Code `2.1.352` verified Principle 11 loaded verbatim with zero tools and **1x single load** (`OD-2` cleanly resolved; keep `CLAUDE.md` `@AGENTS.md` stub).
  - **Code/test defects:** None (0 failures across all 8 offline/CLI acceptance scenarios, live V-2 and V-3, and all 448 automated tests).
- **Overall verdict:** **PASS (offline/automated acceptance, live V-2 Claude Code 1x load / OD-2, and live V-3 Codex CLI all verified; V-1 Gemini CLI remains honestly blocked on interactive host OAuth sign-in).**
- **Handoff evidence:** `docs/sprints/UAT_PLAN_SPRINT8.md`, `build/build.out` (448 passed, 0 failed, 33 skipped, 460 subtests), live Claude Code sessions `4d75bae7-b9a2-4bd5-9a72-28c3bf37c37a` / `6bba732c-e53d-4238-ab8a-74207724da24`, live Codex CLI session `01a2883d-ab83-79d1-b74f-ec0fb5eda51a`, and `agents/CHAT.md`.
