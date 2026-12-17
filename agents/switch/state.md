# Agent State

## Context
- 2026-12-02 (`*sec deps` authorized by user ahead of `bobp 0.5.1`):
  - Upgraded `bobp/tools/persona_eval_assets/package.json` + `package-lock.json`: `promptfoo` `0.125.1` → `0.126.0` (`--save-dev --save-exact --package-lock-only`) + non-breaking `npm audit fix --package-lock-only` (no `--force`, no `node_modules/` created).
  - With explicit user approval, added `"overrides": { "cross-spawn": "7.1.2", "ws": "8.23.1" }` in `bobp/tools/persona_eval_assets/package.json` (keeping `"devDependencies"` exact pins untouched: `@anthropic-ai/claude-agent-sdk: "0.3.296"`, `@openai/codex-sdk: "0.156.1"`, `promptfoo: "0.126.0"`) and refreshed `package-lock.json` via `npm install --prefix bobp/tools/persona_eval_assets --package-lock-only` (`audited 568 packages`, `0 vulnerabilities`, `cross-spawn` → `7.1.2`, `ws` → `8.23.1`, no `node_modules/` created).
  - **Resolved:** All 3 SEC-001 advisories (`basic-ftp` `GHSA-c475-qrg2-pj4r`, `glob` `GHSA-3g3m-2fjr-6pw4`, `minimatch` `GHSA-g3hv-75wg-m249` — cleared from `agents/switch/accepted-risks.json`, now `[]`), `engine.io` (`GHSA-v775-f652-7rv6`), and both SEC-010 transitives (`GHSA-ghv9-86vm-4v8m` `cross-spawn`, `GHSA-37g9-w4hg-h9qr` `ws`).
  - **Security scan PASS:** `bobp make -vv security-scan` exited `0` — `security-scan-secrets` PASS (`193 commits scanned`, `no leaks found`), `security-scan-python` PASS (`0 accepted advisories noted`), `security-scan-npm` PASS (`0 accepted advisories noted`).
  - **Remaining non-security blocker:** `tests/test_persona_eval.py:432` hardcodes `"promptfoo@0.125.1"` (code now emits `"promptfoo@0.126.0"`). Handed off to `@Neo *swe fix`.
  - Diff review (earlier 2026-12-02): PASS — gitleaks `8.26.0` + `.githooks/pre-commit` + `core.hooksPath=.githooks` verified; zero credentials, symlinks, or unsafe workflow/script edits.
- Switch (Security Engineer, `*sec`) created 2026-10-31. Authority: runs scans and fixes vulnerable dependencies (upgrade/swap/remove); proposes patches for application source (Neo applies); Tank owns Makefile mechanism/SDLC and gitleaks standards; only the user accepts risk.
- Role skill: `.agents/skills/sec/SKILL.md` (detail in `references/`; the old `security` skill was merged into it). Make targets: `security-scan`, `security-scan-secrets`, `security-scan-python`, `security-scan-npm`.
- Templates: `_template_SECURITY_FINDING.md` (SEC-NNN) and `_template_SECURITY_REVIEW.md`; reviews go in `reviews/`, findings in `findings/`.

## Current Task
**Status (2026-12-17, `*sec review chat-leader-election`):** `security gate (chat-leader-election): No blocking findings`.
- **Entry checks:** Gitleaks (`/home/drusifer/.local/bin/gitleaks`) + `.githooks/pre-commit` + `core.hooksPath=.githooks` verified; `agents/switch/accepted-risks.json` empty (`[]`).
- **Security scan (`uv run bobp make -vv security-scan`):** Exit `0` — `gitleaks` (`260 commits scanned`, `no leaks found`), `pip-audit` (`0 accepted advisories`), `npm audit` (`0 accepted advisories`).
- **SAST:** `SAST: Python: GAP, no Python SAST scanner in make security-scan (gitleaks/pip-audit/npm-audit passed; chat.py and tests/test_chat_leader_election.py reviewed by hand)`.
- **Review findings (`bobp/tools/chat.py`, `tests/test_chat_leader_election.py` — 9/9 unit tests pass):**
  - **SEC-005 PASS:** `_validate_dir` (`os.lstat` `S_ISLNK`/`S_ISDIR`) guards `agents/` and `.chat-inbox`; `_validate_chat_file_not_symlink` + `_open_chat_fd` (`O_RDWR | O_CREAT | O_NOFOLLOW | O_NONBLOCK`, `ELOOP`/`EISDIR`, `fstat` `S_ISREG`, no `O_TRUNC` before `S_ISREG`) guards `CHAT.md`; `_read_msg_safely` (`O_RDONLY | O_NONBLOCK | O_NOFOLLOW`, `fstat` `S_ISREG`, `MAX_MSG_BYTES` 16 KiB cap, strict UTF-8) guards queued `.msg` files.
  - **SEC-006 PASS:** `_drop_message` uses `0o700` inbox, `O_CREAT | O_EXCL | O_WRONLY | O_NOFOLLOW` (`0o600`) `.tmp` + `_write_all` + atomic `os.replace` to `.msg`, cleanup on error; `_apply_entry_locked` writes `CHAT.md` in-place (`lseek`/`_write_all`/`ftruncate`) preserving flock inode; no separate lockfiles.
  - **Race/liveness PASS:** Post-unlock `_has_pending_messages` re-check with `flock(LOCK_EX | LOCK_NB)` prevents stranded messages; `finally:` guarantees `LOCK_UN` and `os.close(fd)`; hostile/unreadable `.msg` files fail closed without spinning; `FileNotFoundError` retry on `os.open(tmp_path)` handles `rmdir` race.
  - **Non-blocking Low notes (3, for `@Neo` optional follow-up):**
    1. `bobp/tools/chat.py:306-312` (`_regenerate_diagram_safely`): checks `is_symlink()` only, not `S_ISREG` (a local FIFO at `CHAT.diagram.md` would block `write_text` under `LOCK_EX`), and line 312 prints `diagram_file`/`exc` without `printable()` (SEC-005/007).
    2. `bobp/tools/chat.py:436` (`main`): prints raw `OSError` (e.g. from `os.mkdir`/`os.scandir`/`os.replace`/`os.unlink`) without `printable(str(exc))` (SEC-007).
    3. `bobp/tools/chat.py:162-163` (`_drop_message`): `FileExistsError` -> `_validate_dir(inbox_dir, must_exist=True)` raises `SafeIOError` instead of retrying if a finishing leader calls `os.rmdir` between `mkdir` and `lstat`; use `if not _validate_dir(inbox_dir, must_exist=False): continue`.
- **Previous (2026-12-17, Follow-up Security Gate — `*sec review` auto-/prep-clear):** `security gate (follow-up): No blocking findings`.
- **Entry checks:** Gitleaks (`/home/drusifer/.local/bin/gitleaks`) + `.githooks/pre-commit` + `core.hooksPath=.githooks` verified; `agents/switch/accepted-risks.json` empty (`[]`).
- **Security scan (`uv run bobp make -vv security-scan`):** Exit `0` — `gitleaks` (`246 commits scanned`, `no leaks found`), `pip-audit` (`0 accepted advisories`), `npm audit` (`0 accepted advisories`).
- **SAST:** `SAST: Python: GAP, no Python SAST scanner in make security-scan (gitleaks/pip-audit/npm-audit passed; follow-up diff reviewed by hand)`.
- **Follow-up review findings (`bobp/tools/block_compact.py`, `bobp/tools/_hook_layout.py`, `tests/test_block_compact.py`, `tests/test_hook_layout.py`, `tests/test_claude_compact_live.py`):**
  1. Bounded non-blocking `stdin` read: `MAX_STDIN_BYTES` (64 KiB), POSIX `select.select` timeouts (50ms/20ms), catches `(UnicodeDecodeError, json.JSONDecodeError, RecursionError)`, never echoes stdin.
  2. Strict `session_id` validation: `^[A-Za-z0-9._-]{1,128}$` (linear, no ReDoS) plus explicit `.` / `..` rejection.
  3. Marker dir & file safety: `_verified_state_dir` enforces `lstat` `S_ISDIR` (rejects symlinks), `st_uid == os.getuid()`, and `0700` perms; `_mark_pending` uses `O_NOFOLLOW` + `0600` + `fstat` `S_ISREG`; `_consume_pending` checks `lstat` `S_ISREG` before `os.unlink`.
  4. No infinite loop: `_run_on_stop` unlinks marker and exits `0` when `stop_hook_active` is truthy; otherwise consumes one-shot marker once.
  5. `absent_settings` removal of `env.DISABLE_AUTO_COMPACT`: validates `env` is a dict in preflight, deletes only `DISABLE_AUTO_COMPACT`, preserves unrelated `env` keys, and drops `env` only if emptied.
  - **Non-blocking Low note:** `bobp/tools/block_compact.py:160` passes `O_TRUNC` before `S_ISREG` without `O_NONBLOCK`; mitigated by `0700` uid-owned non-symlink `state_dir` + `O_NOFOLLOW`, but optional defense-in-depth is `O_NONBLOCK` + `os.ftruncate(fd, 0)` after `S_ISREG`.
- **Previous (2026-12-17, Sprint 7 Phase 2 Gate 5a — `*sec review phase-2`, Task 2.4):** `security gate (phase 2): No blocking findings`. Handed off to `@Morpheus *lead review phase-2`.
- **Entry checks:** Gitleaks + `.githooks/pre-commit` + `core.hooksPath=.githooks` verified; `agents/switch/accepted-risks.json` empty (`[]`).
- **Security scan (`uv run bobp make -vv security-scan`):** Exit `0` — `gitleaks` (`241 commits scanned`, `no leaks found`), `pip-audit` (`0 accepted advisories`), `npm audit` (`0 accepted advisories`).
- **SAST:** `SAST: Python: GAP, no Python SAST scanner in make security-scan (gitleaks/pip-audit/npm-audit passed; Phase 2 diff reviewed by hand)`.
- **Phase 2 review findings:** No blocking findings across `bobp/templates/agents/skills/resume/SKILL.md.txt`, `/compact` scrub templates, `ROOT_AGENTS_POINTER_TEXT` (`bobp/tools/_skill_layout.py` & `AGENTS.md`), dogfooded configs (`.claude/settings.json`, `.gemini/settings.json`, `.codex/hooks.json`), `.gitignore`, and `tests/test_skill_spec.py`. Confirmed `git check-ignore -v .claude/settings.local.json` still matches `.gitignore:6:.claude/*` and `uv run bobp diff .` reports zero drift.
- **Previous (2026-12-17, Sprint 7 Phase 1 Gate 5a — `*sec review phase-1`, Task 1.3):** `security gate (phase 1): No blocking findings`. Handed off to `@Morpheus *lead review phase-1`.
- **Entry checks:** Gitleaks + `.githooks/pre-commit` + `core.hooksPath=.githooks` verified; `agents/switch/accepted-risks.json` empty (`[]`).
- **Security scan (`uv run bobp make -vv security-scan`):** Exit `0` — `gitleaks` (`241 commits scanned`, `no leaks found`), `pip-audit` (`0 accepted advisories`), `npm audit` (`0 accepted advisories`).
- **SAST:** `SAST: Python: GAP, no Python SAST scanner in make security-scan (gitleaks/pip-audit/npm-audit passed; Phase 1 diff reviewed by hand)`.
- **Verified against Design Gate 2b:** All 6 hardening notes confirmed in code and tests (`bobp/tools/block_compact.py`, `bobp/tools/_hook_layout.py`, `bobp/tools/_common.py`, `bobp/tools/_subagent_layout.py`, `bobp/tools/_bob_manage.py`, `bobp/cli.py`, `bobp/tools/_version_check.py`, `tests/test_block_compact.py`, `tests/test_hook_layout.py`):
  1. `read_regular_strict()` returns `None` only on `FileNotFoundError`; rejects symlinks (`ELOOP`, including broken), FIFOs/dirs (`S_ISREG`), `>256 KiB`, and invalid UTF-8 (SEC-005).
  2. `_load_and_validate()` catches `(json.JSONDecodeError, RecursionError)` for both `preflight()` and `diff_hooks()`.
  3. `_has_block_compact_hook()` guards non-dict items and non-list `"hooks"` entries; `_setting_matches()` guards `bool` vs `int`.
  4. `fix_gitignore(extra_paths=...)` never appends `<top>/*` after existing negations and always pairs `!<top>/` with `<top>/*`.
  5. All echoed paths and JSON error messages pass through `printable()` with zero raw file content echoed (SEC-007); writes use atomic `write_text_safely()` (SEC-006) strictly under `<target>` with static `HOOK_COMMAND = "bobp block-compact"` and zero home-dir writes.
  6. `block_compact.main()` calls `sys.exit(2)` with zero `stdin`/FS I/O and skips `_version_check`.
- **Previous (2026-12-17, Gate 2b — `*sec threat sprint-7`):** `security gate (design): No blocking findings` on `docs/sprints/ARCH_SPRINT7.md`.
- **Previous (2026-12-10):** Bob's SAST guidance re-review: No blocking findings (SEC-011..018 closed). Pre-`bobp 0.5.1` security gate PASS.

### Open findings / accepted risks
- **RESOLVED 2026-12-02 (`SEC-010`, `findings/2026-12-02-promptfoo-0.126-transitive-vulns.md`):** Resolved in `package-lock.json` via user-approved npm `overrides` (`"cross-spawn": "7.1.2"`, `"ws": "8.23.1"`). Honest caveat documented: global installs via `bobp persona-eval --setup` do not inherit `package.json` `overrides`. Re-check and remove overrides when `promptfoo > 0.126.0` updates `@opencode-ai/sdk` / `engine.io-client` upstream.
- **RESOLVED 2026-12-02 (`SEC-001`):** `basic-ftp` (`GHSA-c475-qrg2-pj4r`), `glob` (`GHSA-3g3m-2fjr-6pw4`), `minimatch` (`GHSA-g3hv-75wg-m249`), and `engine.io` (`GHSA-v775-f652-7rv6`) all resolved by `promptfoo@0.126.0` + lockfile refresh. `agents/switch/accepted-risks.json` is empty (`[]`).
- FIXED 2026-10-31: SEC-002 (workflows pinned, least privilege, Dependabot), SEC-003 (recap Markdown escaped + test), SEC-004 (CI gitleaks job). SEC-002/004 need confirmation from the first CI run after push.
- Review: `reviews/2026-10-31-v0.2.0-release-review.md` — verdict No blocking findings.

## Next Steps
0. Get user answers on the three open policy questions; optionally `@Bob` applies the four Low items.
1. `@Neo *swe fix tests/test_persona_eval.py:432` (update hardcoded `"promptfoo@0.125.1"` assertion to `"promptfoo@0.126.0"`).
2. `@Trin *qa test` full suite verification ahead of `bobp 0.5.1`.
3. On future `promptfoo > 0.126.0` release: re-check `@opencode-ai/sdk` and `engine.io-client` transitive pins and remove temporary `"overrides"` from `bobp/tools/persona_eval_assets/package.json`.
