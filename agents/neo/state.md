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
- **INIT-1 COMPLETE:** Final full regression PASS **501 passed, 26 skipped, 464 subtests** (75.80s). Live help/persona renderer pass; no code changes after gate. Ready INIT-3 independent acceptance.
- **INIT-1 implementation (2026-12-18):** Added `bobp init [persona]` via `bob_init.py`; default Bob conductor vs explicit persona worker. Extracted shared `ROLES`, strict read helper and full startup loader to `_initialization.py`; handoff delegates unchanged source semantics. Bob owns init template/protocol. Tests: TDD red missing bob_init module; focused init/handoff **32 passed**; full suite session 53078 running after final tests/mirror sync. Live help and `uv run bobp init neo` PASS (~120592 chars). No task.md prerequisite, full contents, deterministic/no-write and failures tested. No commits/releases/global changes.
- **HANDOFF review correction 1 COMPLETE:** Final full suite PASS **493 passed, 26 skipped, 462 subtests** (77.76s). No code changes after test. Ready renewed Trin acceptance/Morpheus review. TODO-only docs synced by conductor; JSON RecursionError concise failure verified.
- **HANDOFF correction final convention:** Conductor requested no legacy syntax ambiguity; validator now reserves ONLY `TODO[...]`. All ordinary braces/tags/f-strings accepted including `{result}`, `{N}`, `<command>`. Required task IDs and loop references reject reserved markers too; kind already restricted to safe identifiers. Root synced matching docs. Final full suite session 27256 running.
- **HANDOFF-1 review correction 1:** Morpheus found generic placeholder validation rejects JSON/HTML. Replaced with reserved `TODO[...]` and explicit legacy scaffold token detection; Bob syncing task template convention. Added JSON/HTML/f-string positive tests, reserved-marker failures, deep JSON CLI error and portable RecursionError branch. Targeted red 4 failures then green **21 passed**. JSON recursion now becomes concise normal CLI validation error with empty stdout. Waiting Bob sync before final full regression.
- **HANDOFF-1 FINAL VALIDATION:** Implementation 100%; final `bobp make test` PASS: **486 passed, 26 skipped, 462 subtests** (73.24s). Ready for conductor to route HANDOFF-3 Trin acceptance; no further test run needed on unchanged files.
- **HANDOFF-1 (2026-12-18, implementation complete; final full suite running):** Added `bobp/tools/handoff.py`, dispatcher registration, `tests/test_handoff.py`. Uses Bob-owned packaged `handoff.md.j2`, complete safely bounded installed initialization sources, exact checkbox task selection excluding fenced examples, selected-task Owner/Level/Trace/Verification validation, board JSON loop metadata and full loop skill. CLI read-only, errors before stdout. TDD initial red missing module; structure extension red missing validator. Focused 12 passed before final boundary tests. Initial full suite before loop/structure extension 477 passed, 26 skipped, 462 subtests. Final run session 9477 awaiting completion. Live checkout command `uv run bobp handoff neo HANDOFF-1` succeeded (~127403 characters); global PATH bobp is older and lacks handoff. No commits/pushes. One loop-red run overlapped earlier full suite and hit shared pytest basetemp collision; do not run test wrappers concurrently.
- **Latest (2026-12-18, Step 1 `*swe fix` done — Linux compatibility after Windows port `ff61d85..HEAD`, handed to conductor / `@Trin *qa uat`):**
  1. `bobp/tools/_common.py`: added optional `mode: int | None = None` to `write_text_safely()` so POSIX creates temp files with `mode` and `fchmod`s before write/rename (zero `0664` window under `umask 0002`); Windows unchanged.
  2. `bobp/tools/_tools.py`: `save_config()` passes `mode=0o600 if _IS_POSIX else None`; `load_config()` keeps SEC-020 `0o022` check and adds actionable `Fix with: chmod 600 <quoted path>` hint; `safe_which()` strips quotes only on Windows and preserves symlinked `PATH` dirs while blocking both dir and leaf symlinks into CWD; `_candidate_dirs()` sorts NVM version dirs numerically descending (`v22 > v9`, safe non-numeric fallback) and adds POSIX `mise`, `asdf`, and `linuxbrew` dirs.
  3. `tools/audit_gate.py` (stdlib-only): mirrored `safe_which()` quote-stripping and symlinked-dir + dual dir/leaf CWD-rejection fixes in `resolve_tool()`.
  4. `bobp/tools/doctor.py`: added `"pacman": "uv"` and `"apk": "uv"` to `PACKAGES["uv"]`; `_uv_pip_command()` now returns `None` if `pip` spec is missing or non-venv PEP 668 `EXTERNALLY-MANAGED` is present; `_format_cmd()` uses `shlex.join(cmd)` on POSIX.
  5. `bobp/tools/mermaid_render/render.mjs`: enforced `X_OK` on POSIX (`isExecutable`), skipped non-absolute/CWD dirs and leaf symlinks into CWD in `onPath()`, exported helpers with `isMainModule()` CLI guard.
  6. Tests (`tests/test_tools_config.py`, `tests/test_audit_gate.py`, `tests/test_windows_portability.py`): fixed the 5 Linux test failures (`umask 0002` `chmod(0o600)`, hermetic `_candidate_dirs` mock, OS-native `_abs()`/root paths, and `pip`-mocked fallback) and added regression tests for all 5 code areas.
  7. Validation: `bobp make test-q ARGS="-k 'tools_config or windows_portability or audit_gate or permissions'"` -> **70 passed, 0 failed, 0 skipped, 10 subtests passed (2.76s)**; `node bobp/tools/mermaid_render/render.mjs` exits 2 with usage; zero CRLF; `Makefile`/`docs/SDLC.md` untouched (Tank's parallel ownership).
- **Earlier (2026-12-18, done, handed to `@Trin *qa uat`):**
  1. **`CRLF-NORM-DEBT` (`_common.py`, `_skill_layout.py`, `_subagent_layout.py`, `_bob_manage.py`):**
     - Added shared `normalize_lf()` and `file_matches_lf()` (`open_nofollow` + `O_NONBLOCK` + `O_BINARY` + `S_ISREG` + bounded read) in `_common.py`.
     - Extended CRLF-normalised comparison to skills (`_skill_matches` with binary fallback), `place_files`, subagents (`place_subagents`, `diff_subagents`), and `_bob_manage.diff` (keeping LF writes on create/replace); deduplicated root-rules helper.
  2. **`make.py` `clean` `build/build.out` `FileNotFoundError` trap:**
     - Maintained `collections.deque(maxlen=TAIL_LINES)` while streaming child output and used `list(tail_buf)` for post-run summary/chat instead of re-reading `build/build.out`; guarded `out_file.write/flush` and `tail()` against `OSError`.
  3. **Switch Low hardening notes (`_common.py`, `chat.py`, `_bob_manage.py`):**
     - Added `is_junction()` in `_common.py` and wired it into `check_dir_chain()` and `chat._validate_dir()`.
     - Added Windows post-open `os.path.samestat(os.fstat(fd), os.lstat(path))` + symlink/junction identity check in `_common.py::open_nofollow` (closing `fd` and raising `ELOOP` on mismatch or `lstat` `OSError`).
     - Added `printable()` sanitization to `_bob_manage.py` (`_require_dir`, `install`, `_update` headers/`Done.`, `pull`, `diff`), `chat.py::main` (`chat_file`), and `_common.py::find_project_root`.
     - Hardened `chat.py::_drop_message` mkdir/rmdir race (kept `FileExistsError` -> `_validate_dir` retry + added transient Windows `PermissionError` retry).
  4. **Windows `chat_leader_election` coverage & hermetic `PYTHONPATH`:**
     - Enabled all 9 tests in `tests/test_chat_leader_election.py` on Windows (cross-platform `chat._try_lock`/`_unlock`, symlink skip guard if unavailable) and pinned `PYTHONPATH=<repo root>` in `tests/conftest.py` + standalone `unittest` subprocess helpers (`test_chat_leader_election`, `test_windows_portability`, `test_hook_layout`, `test_subagent_layout`, `test_block_compact`).
  5. **TDD Red → Green validation (`uv run bobp make test-q`):**
     - Red: `MakeWrapperCleanTrapTests` failed with `FileNotFoundError` at `make.py:81`.
     - Green: `test_windows_portability` 28p, `test_chat_leader_election` 9p/0s (live on Windows!), `test_skill_layout` 15p/1s, `test_subagent_layout` 17p/1s/52sub, `test_bob_manage` 14p, `test_legacy_migration` 25p/1s/2sub, `test_hook_layout` 18p/1s/16sub, `test_block_compact` 12p/1s. `bobp diff .` zero drift; all edited files LF + UTF-8.
     - Follow-up mock fix (Trin regression sweep): updated `tests/test_tools_config.py::test_load_config_rejects_foreign_owner_or_group_world_writable_on_posix` to pass `st_ino=real_st.st_ino, st_dev=real_st.st_dev` on `fake_st` so `open_nofollow`'s new Windows `samestat` check passes before `load_config()` prints the POSIX owner/mode warning; `-k tools_config` -> 16 passed, 10 subtests (1.93s).
- **Earlier today (2026-12-18, done & verified):**
  - Packaging fix (`MANIFEST.in`, `pyproject.toml`): eliminated `node_modules` leak from 0.7.0 wheel/sdist (0 `node_modules`, all 3 `bobp/templates/root/*.txt` present).
  1. **Sprint 8 Tasks 2.1 + 3.1 (`AGENTS.md` Single Source of Operating Rules; OD-1=(a), Q1=yes `@AGENTS.md` stubs):**
     - `bobp/tools/_skill_layout.py`: added `ROOT_RULES` (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`), `ROOT_RULES_BUDGET_BYTES = 24 * 1024`, `ROOT_DIR_SKIP_NOTE`, `plan_root_rules()`, `check_overwrite_policy()` (no-op seam per OD-1=(a) / ADR-AGS-6), `place_root_rules()`, `root_rules_notice()`, `diff_root_rules()`, and CRLF-normalised bounded no-follow `_file_matches_lf()`; added `"agents/BOB_AGENTS.md"` to `RETIRED_FILES`; removed `BOB_AGENTS_MD`, `ROOT_AGENTS_POINTER_TEXT`, `place_bob_agents_md()`, `ensure_root_agents_md()`, and old exclusions.
     - `bobp/tools/_bob_manage.py` & `bobp/tools/bob_install.py`: wired `_preflight` (`plan_root_rules` + `check_overwrite_policy`), placed `place_root_rules` after `.gitignore` action append directly above totals (STORY-AGS-3 AC 3), printed `root_rules_notice` immediately after `Apply complete:` / `Plan:` before `.gitignore` and Codex note, added `bobp install --dry-run` (preserving `agents/` exit-1 guard and skipping `bobp tldr` hint on dry-run; ADR-AGS-5), updated `_bobp_written_files`, `pull` (`AGENTS.md`), and `diff` (`diff_root_rules`).
     - Morpheus cleanups: `pyproject.toml` `[tool.setuptools.packages.find] exclude = ["tests*", "*node_modules*"]`; replaced literal U+FEFF BOM with `"\ufeff"` in `bobp/tools/_hook_layout.py:297` and `tests/test_hook_layout.py:266`.
     - TDD Red -> Green tests updated/added in `tests/test_legacy_migration.py` (all §8.7 cases), `tests/test_permissions.py`, `tests/test_role_migration.py`, `tests/test_skill_spec.py` (zero-`BOB_AGENTS` guard + 24 KiB Codex size budget), `tests/test_bob_manage.py`, and `tests/test_cli_help.py`.
     - Dogfood sync: `uv run bobp update .` (2 added: `CLAUDE.md`, `GEMINI.md`; 39 changed incl. `AGENTS.md`, 30 subagents, 7 skills, `BOB_PROTOCOL.md`; 1 destroyed: `agents/BOB_AGENTS.md`), second `uv run bobp update .` -> `No changes.`, `uv run bobp diff .` -> zero drift, zero `BOB_AGENTS` in installed generated files, zero CRLF.
     - Targeted tests (`uv run bobp make test-q`): `test_legacy_migration` 25p/1s/2sub, `test_skill_spec` 21p/338sub, `test_skill_layout` 14p/1s, `test_permissions` 4s (POSIX-only), `test_role_migration` 15p/1s, `test_bob_manage` 13p, `test_cli_help` 10p/30sub, `test_hook_layout` 18p/1s/16sub.
     - Boundaries respected: did not edit `README.md`, `docs/SDLC.md`, or `agents/PROJECT.md`.
- **Earlier today (2026-12-18, done & verified):**
  - SEC-019/020/021 fixes (`_tools.py`, `doctor.py`, `chat.py`, `tests/test_tools_config.py`, `tests/test_windows_portability.py`) + stale `shutil.which` test mock cleanup (`test_chat_report.py`, `test_persona_eval.py`, `test_persona_eval_runner.py`, `test_tldr.py`): full suite green (441 passed, 0 failed, 33 skipped, 458 subtests).
  - Allow-rules D1+L1/L2 wrap-up and `tools/audit_gate.py` Windows `npm`/`uvx` resolution (Switch note 9): `-k audit_gate` 14 passed; live `security-scan-npm` PASS on Windows.
  - Traps: on Windows, `ARGS='-k "a or b"'` (double quotes inside) works; `test-q` already prepends `tests/` so always pass `-k <expr>`; `os.path.isabs("/a/b")` is `False` on Windows Python 3.13+.
- **Earlier status:** In Progress (2026-12-18): Windows portability fixes written but NOT validated through `bobp make`; Switch's review findings SEC-019/020/021 await the owner's go-ahead. (uv is now installed; `bobp make` runs.)
- **Assigned to:** Neo
- **Started:** 2026-12-17
- **Not validated:** `bobp make` cannot run on this machine (`uv` is not installed; the Makefile calls it, `bobp make help` fails with "uv.exe is not recognized"). The only test runs this session were raw `python -m pytest` with the scratchpad venv (full suite: 417 passed, 33 skipped, 438 subtests), which BOB_AGENTS.md forbids as a validation route. Treat all 2026-12-18 changes as unverified until run via `bobp make test-q` on a machine with uv.
- **Process slips to avoid repeating:** project files were edited with Python heredoc rewrites instead of the Edit tool; a `git stash push` / `pop` was done on `bobp/tools/chat_diagram.py` (restored, stash list empty); one failed `bobp make help` appended a make-build FAILED message to `agents/CHAT.md`.
- **Earlier task (2026-12-17):** Implement stdlib-only Drop-and-Drain leader election in `bobp/tools/chat.py`, complete `init` → `bob-init` wiring in `bobp/tools/_skill_layout.py`, add concurrency/security/layout tests, and dogfood `bobp update .`.
- **Earlier progress:** 100%.
  - `bobp/tools/chat.py`: implemented Drop-and-Drain leader election using atomic `.tmp` → `.msg` drop in `agents/.chat-inbox/` (`O_CREAT | O_EXCL | O_WRONLY | O_NOFOLLOW`, `0o600`, benign `FileNotFoundError` retry on inbox `rmdir`), single non-blocking `fcntl.flock(LOCK_EX | LOCK_NB)` election on `CHAT.md` (creating if missing, `O_NOFOLLOW` + `S_ISREG`), sorted drain + immediate `os.unlink`, single batch `CHAT.diagram.md` regeneration, empty inbox cleanup, post-unlock race guard, SEC-005 fail-closed symlink/size checks (`MAX_MSG_BYTES = 16 KiB`), in-place `make build` coalescing, and Windows fallback.
  - `bobp/tools/_skill_layout.py`: added `"init"` to `RETIRED_SKILLS` and updated `ROOT_AGENTS_POINTER_TEXT` to route to `.agents/skills/bob-init/SKILL.md` while keeping `/unpack` / `*unpack` / `*resume` routing to `.agents/skills/unpack/SKILL.md`.
  - Tests: added `tests/test_chat_leader_election.py` (10 concurrent subprocesses, orphan/crash recovery, non-blocking loser path, symlink/non-dir/oversized SEC-005 fail-closed cases, missing `CHAT.md` + `make build` replacement) and updated `tests/test_skill_spec.py` and `tests/test_skill_layout.py` for `bob-init`.
  - Verification: `uv run bobp update .` (1 added, 14 changed, 1 destroyed), `uv run bobp diff .` (zero drift), `uv run bobp make test` (417 passed, 4 skipped, 436 subtests passed), `uv run bobp make lint` (PASS).
- **Blockers:** None.

## Pending Windows fixes (2026-12-18, uncommitted, NOT validated via `bobp make`)
- `bobp/tools/mermaid_render/render.mjs`: run mermaid-cli as `node .../mermaid-cli/src/cli.js` (the `.bin/mmdc` shim is not spawnable on Windows) and find Chrome/Edge without `which`.
- `bobp/tools/chat_diagram.py` `regenerate()`: write via `write_text_safely` (temp + `replace_with_retry`) instead of in-place truncate; a mapped section on Windows makes truncation fail with `[Errno 22]`.
- `tests/test_chat_diagram.py`: two regression tests (temp-file cleanup; Windows mmap case).
- Blocked: `bobp make` cannot run here (uv missing); results so far came from raw pytest, which BOB_AGENTS.md forbids. Awaiting coordinator direction.

- Synced Bob's "Step 0" skill edit (2026-12-18): `bobp update .` changed only `.agents/skills/bob-init` and `.agents/skills/unpack`; `bobp diff .` shows zero drift; `git status --short` identical before and after (363 entries, both files were already modified).

## Next Steps
INIT-1: final full suite 501p/26s/464sub; await INIT-3 findings through conductor. Bob INIT-2 synced. Read updated board and generated handoff for subsequent work.
HANDOFF review correction: await renewed HANDOFF-3/HANDOFF-5 verdicts; latest validation 493p/26s/462sub. No unchanged reruns needed.
HANDOFF-1: final suite passed (486p/26s/462sub); await HANDOFF-3 Trin findings through conductor. Bob owns HANDOFF-2 templates/docs. Use `uv run bobp handoff` for checkout CLI. Do not repeat unchanged test gates.
Cold-start plan (assume zero memory):
1. Run `/unpack`, then read root `AGENTS.md`, this file, and the last ~20 messages of `agents/CHAT.md`.
1a. Linux compatibility `*swe fix` (Step 1) complete: `bobp/tools/_common.py`, `bobp/tools/_tools.py`, `bobp/tools/doctor.py`, `bobp/tools/mermaid_render/render.mjs`, `tools/audit_gate.py`, `tests/test_tools_config.py`, `tests/test_audit_gate.py`, `tests/test_windows_portability.py` updated and verified (`bobp make test-q`: 70 passed, 10 subtests).
1b. Earlier code & hardening backlog (`CRLF-NORM-DEBT`, `make.py` deque tail trap, junction + Windows `samestat`, `printable()`, `chat.py` mkdir/rmdir race, Windows `test_chat_leader_election` + hermetic `PYTHONPATH`): committed in `cc4842a`.
2. Files touched on 2026-12-18 (all uncommitted, LF, utf-8):
   - Backlog hardening: `bobp/tools/_common.py`, `bobp/tools/_skill_layout.py`, `bobp/tools/_subagent_layout.py`, `bobp/tools/_bob_manage.py`, `bobp/tools/make.py`, `bobp/tools/chat.py`, `tests/conftest.py`, `tests/test_skill_layout.py`, `tests/test_windows_portability.py`, `tests/test_chat_leader_election.py`, `tests/test_hook_layout.py`, `tests/test_subagent_layout.py`, `tests/test_block_compact.py`
   - Packaging: `MANIFEST.in`, `pyproject.toml`
   - Sprint 8 + SEC-019/020/021 + audit_gate + allow-rules + earlier Windows fixes.
3. Rules: LF only, utf-8 on every file op, Edit/Write tools only for file changes, no rm/rmdir experiments, no WSL, do not touch `Makefile`, `docs/SDLC.md`, `README.md`, or `agents/PROJECT.md` unless directed.
- **Waiting on:** `@Trin *qa uat` (and `@Switch` / `@Morpheus` review if scheduled).

---
*Last updated: 2026-12-18*
