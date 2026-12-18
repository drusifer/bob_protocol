# Security Review: Windows+Linux portability diff (uncommitted, bobp 0.6.0 working tree)

- **Verdict:** **PASS (No blocking findings)** — re-reviewed 2026-12-18. Neo resolved SEC-019 (High), SEC-020 (Medium), and SEC-021 (Low) with regression tests (Trin `*qa uat`: 441 passed, 0 failed, 7/7 live probes), and full `uv run bobp make -vv security-scan` now passes on Windows with zero overrides (gitleaks, pip-audit, npm audit). Cleared for `@Morpheus *lead review`.
- **Date / reviewer:** 2026-12-18 / Switch
- **Target and version:** `git diff` of `bobp/`, `tests/`, `Makefile`, plus untracked `bobp/tools/_tools.py`, `bobp/tools/doctor.py`, `tests/conftest.py`, `tests/test_windows_portability.py`, `tests/test_tools_config.py`; base HEAD `65816ba`
- **Assurance level:** L2 standard — the diff changes how bobp opens project files from untrusted clones and which executables it launches.
- **Findings:** 3 filed — all **Closed 2026-12-18** (SEC-019 High, SEC-020 Medium, SEC-021 Low). Note 6 resolved; Low/Info notes 1–5 & 7–9 remain non-blocking.
- **Related work:** SEC-005/006/007 (safe I/O), `agents/switch/state.md` prior gates

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Neo | ~~Fix SEC-019, SEC-020, SEC-021~~ Done (`bobp/tools/_tools.py`, `bobp/tools/doctor.py`, `bobp/tools/chat.py`, regression tests) | Closed 2026-12-18 |
| Trin | ~~Verify regression tests & live cwd/`bobp doctor` probes~~ Done (`*qa uat`: 441 passed, 0 failed, 7/7 live probes); optional `PYTHONPATH` isolation guard (note 8) | Closed 2026-12-18 |
| Tank | ~~Note 6 (Windows security-scan)~~ Done; run `bobp make install-hooks` on this Windows checkout (`core.hooksPath` still unset) and track Linux `GITLEAKS` default (note 7) | Follow-up |
| Switch | ~~Re-review after the fix and re-run `bobp make security-scan`~~ Done 2026-12-18 (PASS, 0 leaks, 0 advisories) | Closed 2026-12-18 |
| Morpheus | Final tech lead review (`*lead review SEC-019 SEC-020 SEC-021`) | Next |

## Scope and Threat Model

- **In scope / out of scope:** All code listed above, the Makefile security-scan targets and `tools/audit_gate.py` as they interact with the diff. Out of scope: the ~150 generated `.agents/`, `.claude/`, `.codex/`, `.gemini/` and `agents/` files; `git diff -w` shows no semantic change in them (line-ending churn only), so use `git diff -w` for future reviews.
- **Assets worth protecting:** The user's account (code execution via launched tools), the integrity of `agents/CHAT.md`, files outside the project (symlink redirection), the config pointing at executables.
- **Entry points and trust boundaries:** A cloned repository (planted links, FIFOs, executables, Makefile), the user's config and `BOBP_*` environment (trusted), harness hook stdin (bounded, untrusted), package managers (trusted after user consent).
- **Threats considered:** Tampering and elevation of privilege via search-path and symlink/junction planting; repudiation via lost chat messages; denial of service via blocking reads; information disclosure via terminal escape output.

## Method and Coverage

- **Reviewed by:** Manual read of the whole diff and the new files; probes in the session scratchpad (dummy non-executable files, one directory junction); focused tests against the working tree: `PYTHONPATH=<repo> python -m unittest tests.test_windows_portability tests.test_tools_config tests.test_chat_leader_election tests.test_block_compact tests.test_hook_layout` gave 60 run, 8 skipped, 0 failed. Nothing was installed, deleted or run through WSL.
- **Tool results:** `bobp make -vv security-scan` failed at the first target: `"C:\Users\drusi/.local/bin/uv.exe" is not recognized` (uv is not installed on this host). No scanner result exists for gitleaks, pip-audit or npm audit. The Makefile fails closed, so this is a gap, not a pass. A manual pattern grep of the five new files for credentials found nothing. `git config core.hooksPath` is unset here (hook not active on this checkout).
- **SAST coverage:** Python: GAP (no Python SAST scanner in `make security-scan`; reviewed by hand). Node: not in the diff.
- **Not covered:** Linux runtime behaviour (this host is Windows; POSIX paths were reviewed, not executed), the real `doctor --install` flow (installers must not run), `msvcrt` behaviour on network and FAT file systems.

## Area Checklist

| Area | What to check | Result |
|---|---|---|
| Input handling and injection | Paths, argv, stdin | SEC-019, SEC-020 (newline in config value). `doctor` uses argv lists, no `shell=True`; no injection. |
| Authentication and sessions | n/a | N/A: none in diff |
| Authorization and access control | Least privilege | SEC-020 (config mode/owner); inbox `0700` and file `0600` have no effect on Windows (note 4) |
| Secrets and cryptography | Secrets in code | Pass: no secrets in new files |
| Data protection and privacy | Logging | Pass |
| Error handling and logging | Terminal hygiene | Note 9; `ensure_utf8_streams` uses `errors="replace"`, a safe choice |
| Dependencies and supply chain | Installs | Note 5 (`pip install uv` unpinned fallback); no new dependency |
| Configuration, build, and CI | Makefile, hooks | Notes 6, 7 |
| Files, processes, and network | Safe temp files, subprocess | SEC-019, SEC-021, notes 1-3 |
| Business logic and abuse cases | n/a | N/A |

## Findings

| ID | Title | Severity | Status | Owner |
|---|---|---|---|---|
| SEC-019 | cwd-relative tool resolution persisted by `doctor --save`; `doctor --install` runs bare manager names | High | Closed (Fixed 2026-12-18) | Neo |
| SEC-020 | Config has no owner/mode/value validation; candidate dirs squattable | Medium | Closed (Fixed 2026-12-18) | Neo |
| SEC-021 | Windows `_try_lock` maps every `OSError` to contention | Low | Closed (Fixed 2026-12-18) | Neo |

## Answers to the review questions

**(a) `open_nofollow` on Windows.** Acceptable for SEC-005/006 in this threat model, with Low-severity caveats. The attacker is a cloned repository, which can plant a link but cannot race the process, so lstat-then-open stops the real attack. Where it falls short:
1. Junctions are not caught. `os.lstat` reports a junction as a directory, so `chat._validate_dir()` accepted a junction (probe: `S_ISLNK False`, `isjunction True`, `_validate_dir` returned True) and `open_nofollow` opened a file through a junction directory component. Git cannot create junctions, so only a local actor can plant one: Low. Fix: have `_validate_dir` also test `os.path.isjunction`; add an `fstat` identity re-check after open.
2. `os.path.isjunction` is Python 3.12+. On 3.10/3.11 the `getattr` fallback silently returns False. Only leaf junctions are checked, and a file open never has a junction leaf, so the check does nothing useful; the directory case above is the one that matters. Info.
3. TOCTOU (lstat, then open): accepted. A post-open check (`os.path.samestat(os.fstat(fd), os.lstat(path))` and `S_ISREG`) would narrow it cheaply: Low.
4. Coverage: every `os.open` on a project path goes through `open_nofollow` (`_common`, `chat._open_chat_fd`, `_read_msg_safely`, `merge`, `_inventory`, `_old_makefiles`, `_skill_layout`, `_version_check`, `block_compact._mark_pending`). The remaining raw `os.open` calls are `O_CREAT|O_EXCL` temp files (`_common.write_text_safely`, `chat._drop_message`), which do not follow links on any platform. `chat_diagram.regenerate` now writes through `write_text_safely`, which closes the earlier FIFO/symlink-write note. Still unsafe by pattern, unchanged from before this diff: `Path.write_text`/`read_text` in `chat_report.archive`, `_bob_manage._copy_artifact_template`, `persona_eval` fixtures; `shutil.copyfile` in `persona_eval`.
5. `0o700`/`0o600` modes on `.chat-inbox` and `.msg` files are ignored on Windows; access follows the inherited ACL. In a project under a shared location (for example `C:\Projects`, where Authenticated Users often have Modify), another local user could drop `.msg` files and forge chat entries. Low, multi-user hosts only.

**(b) `_tools.py`.** See SEC-019 (High) and SEC-020 (Medium). Summary: planted-config risk from the repo is nil (the config lives in the home directory); the dangerous part is cwd-relative resolution and persistence. Perms are umask-default (0644 or 0664), no owner check, no `0600`. The size cap and `S_ISREG` checks are present and work (FIFO or oversized gives `{}`), but the re-read is not bounded. Fixed candidate directories on POSIX are reasonable; `~/.local/bin` and friends are user-writable (same trust as PATH). On Windows `C:\ProgramData\chocolatey\bin` can be squatted when Chocolatey is absent. `doctor --save` is safe on POSIX apart from the permission points; unsafe on Windows until SEC-019 is fixed.

**(c) `chat.py` / `_common`.** The `msvcrt` lock at `0x7FFFFFFF` works: one byte past any real CHAT.md offset, so no reader or writer collides; `LK_NBLCK` does not retry; the 12-way parallel test passed with LF-only output. Only issue is error mapping (SEC-021). `replace_with_retry`: bounded (12 attempts, about 3.3 s total), retries only `PermissionError`, Windows only, so it cannot mask a real denial for long and adds no new write-through path (`os.replace` replaces a link, never follows it). `ensure_utf8_streams`: safe, improves terminal hygiene; `errors="replace"` only changes unencodable output. Note: a symlinked destination in `write_text_safely` is replaced, not followed, which also replaces a dotfile-manager symlink at `config.yaml` (UX note for `@Smith`).

**(d) `doctor --install`.** It asks first: the default is no (`[y/N]`), a closed stdin raises `EOFError` and installs nothing, commands come from static tables, argv lists with no `shell=True`, and the prompt prints the exact command. `--yes` skips the prompt by design; only the user's own flag can set it, nothing in the config or environment can. It cannot be tricked into different package names. It can be tricked into running a different binary of the same name on Windows (bare `winget`/`scoop`/`choco` resolved from the cwd): SEC-019. `sudo` runs only when the command is shown and sudo itself asks for the password. `pipx install uv` / `pip install --user uv` are unpinned and unhashed (note 5).

**(e) `block_compact` stdin reader.** Sound. The daemon thread reads at most 64 KiB, the main loop times out at 50 ms then 20 ms, and the process exits through `sys.exit`; `test_unclosed_stdin_pipe_does_not_hang` passes. Late payload is dropped (fail-open: the stop hook then does nothing, compaction is still blocked), a functional trade-off, Info. On Windows the state directory under `%TEMP%` gets no owner or mode check (the POSIX `uid`/`0700` checks are skipped); safe while `%TEMP%` is per-user, Low if `TEMP` points at a shared directory.

## Notes (Low and Info)

1. Low: junction accepted by `_validate_dir` (see a.1).
2. Low: no post-open identity check on Windows (a.3).
3. Info: `isjunction` missing on Python 3.10/3.11 (a.2).
4. Low: Windows ACLs ignore `0700`/`0600` (a.5); `block_compact` state dir has no owner check on Windows.
5. Low: `doctor`'s `_uv_pip_command` installs `uv` from PyPI unpinned and without hashes (SLSA); prefer the platform package or the official installer, and say so in the prompt.
6. Medium (process): `make security-scan` cannot run on this Windows host, and even the secrets gate needs uv first (`NEED_GITLEAKS` runs through `$(PYX)`). It fails closed. `tools/audit_gate.py` calls bare `npm` and `uvx` (on Windows `npm` is `npm.cmd`, so `subprocess.run(["npm", ...])` raises), contradicting the new Makefile comment that it "locates npm itself". `accepted_file.read_text()` has no `encoding=`. Owner: Tank.
7. Medium (process): New Makefile defaults `GITLEAKS ?= /usr/local/bin/gitleaks` (Linux) differ from where this project's Linux scan used gitleaks (`/home/drusifer/.local/bin/gitleaks`), so the scan will fail closed on that machine unless `GITLEAKS=` is set; the pre-commit hook still uses PATH. Document in `docs/SDLC.md`. Owner: Tank.
8. Low: Subprocess tests run `python -m bobp...` with `cwd=<tmp>`, which imports the installed site-packages bobp 0.6.0 instead of the working tree when bobp is not installed editable (two tests failed that way until `PYTHONPATH` was set). They validate the wrong code unless the environment is `uv run`. Owner: Trin.
9. Low (carried over): `chat.py:_regenerate_diagram_safely` and `main` still print raw `OSError` text without `printable()` (SEC-007).

## Positive observations

`open_nofollow` is applied consistently; `write_text_safely` default newline is now `"\n"`; `chat_diagram.regenerate` is atomic and symlink-safe; `block_compact` keeps its bounded read, strict `session_id` regex and one-shot marker; `make.py` replaced `select` with reader threads and kept output decoding `errors='replace'`; the tool resolver reports a broken configured path instead of silently falling back to PATH; tests isolate `BOBP_CONFIG`.

## Re-review (2026-12-18 — SEC-019, SEC-020, SEC-021 fixes)

- **Scope inspected:** `bobp/tools/_tools.py`, `bobp/tools/doctor.py`, `bobp/tools/chat.py`, `tests/test_tools_config.py`, `tests/test_windows_portability.py`, plus mock updates in `tests/test_chat_report.py`, `tests/test_persona_eval.py`, `tests/test_persona_eval_runner.py`, and `tests/test_tldr.py`.
- **Entry checks:** `agents/switch/accepted-risks.json` is `[]` (no expiries); `git config --get core.hooksPath` is still unset on this Windows checkout (pre-commit hook inactive; run `uv run bobp make install-hooks`).
- **Security scan (`uv run bobp make -vv security-scan`, NO overrides): PASS (exit 0):**
  - `security-scan-secrets` (gitleaks): PASS (`172 commits scanned`, `no leaks found`).
  - `security-scan-python` (pip-audit): PASS (`audit gate passed at level 'high' (0 accepted advisories noted)`).
  - `security-scan-npm` (npm audit): PASS (`audit gate passed at level 'high' (0 accepted advisories noted)`).
- **Finding verification:**
  - **SEC-019 (High) — CLOSED:** `_tools.py::safe_which` walks `PATH` (and Windows `PATHEXT`) directly, skipping empty, `.`, relative, and resolved-cwd entries, and returns absolute paths only. `_usable()`, `resolve()`, `_is_safe_resolved_path()`, and `save_config()` refuse relative and cwd-parent paths (`broken-env`/`broken-config` never silently fall back to `PATH`). `doctor.py::_resolve_abs` + `install_command` resolve the package manager and `sudo` (and `pipx`) to absolute non-cwd paths, fail closed if missing, print the exact resolved path in the confirmation prompt, and guard `os.path.isabs(cmd[0])` before `subprocess.run`. Verified by unit tests and Trin's 7/7 live probes.
  - **SEC-020 (Medium) — CLOSED:** `load_config()` opens via `open_nofollow` (`O_RDONLY | O_NONBLOCK | O_NOFOLLOW | O_BINARY`), checks `fstat` `S_ISREG`, enforces POSIX `st_uid == os.geteuid()` and `(st_mode & 0o022) == 0` (warning to stderr and returning `{}` otherwise), and performs a bounded `64 KiB` read directly from the open `fd` (closing the TOCTOU/unbounded-read gap). `save_config()` validates every updated and merged entry against relative paths, `\n`/`\r`, and control chars (`printable`), creates missing parent dirs with `0o700`, and sets `0o600` on POSIX. `C:/ProgramData/chocolatey/bin` is removed from `_candidate_dirs()`. `doctor --save` prints `key -> path` entries and prompts `[y/N]` (aborting on `n` or `EOFError`) unless `--yes` is passed.
  - **SEC-021 (Low) — CLOSED:** `chat.py:_try_lock` maps only `errno.EACCES` and `errno.EDEADLOCK` to `BlockingIOError` and re-raises all other `OSError`s; regression tests confirm `EINVAL` propagates and `chat.main()` exits non-zero without printing `Appended to`.
- **Remaining non-blocking notes:**
  - Note 6 is **RESOLVED** (full `security-scan` passes on Windows with zero overrides).
  - Notes 1–5 & 7–9 remain non-blocking Low/Info (junction in `_validate_dir`/`check_dir_chain`, Windows post-open `samestat`, Python 3.10/3.11 `isjunction`, Windows ACLs ignoring `0700`/`0600`, `_uv_pip_command` unpinned PyPI fallback, Linux `GITLEAKS` default + Windows `core.hooksPath` unset, `PYTHONPATH` test isolation outside `uv run`, raw `OSError` in `chat.py` without `printable()`).
  - Additional Info polish: `_tools.py:134,159,225` and `doctor.py:257` use `os.path.isabs()` (on Python 3.10–3.12 Windows, `ntpath.isabs(r"\foo")` was `True`, whereas `Path(...).is_absolute()` is `False` across all supported versions; fixed in Python 3.13+). Not blocking.

SAST: Python: GAP, no Python SAST scanner in `make security-scan` (gitleaks 172 commits clean, pip-audit/npm-audit passed with 0 advisories; `_tools.py`, `doctor.py`, `chat.py` & tests reviewed by hand). Node: not in target.

security gate (portability diff): No blocking findings

Severity: Low | Verdict: No blocking findings | Owner: Neo (@Morpheus *lead review)
