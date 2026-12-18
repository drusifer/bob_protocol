# SEC-020: `~/.config/bobp/config.yaml` has no integrity checks and `doctor --save` pins paths from squattable directories

- **Severity:** Medium — the config is a persistent pointer to executables bobp will run, but changing it needs the user's own file access, or a shared/squattable directory on a multi-user host.
- **Status:** Closed (Fixed 2026-12-18)
- **Verdict:** No blocking findings (re-verified 2026-12-18: `load_config()` opens with `open_nofollow` + `O_NONBLOCK`, enforces `fstat` `S_ISREG`, bounded `64 KiB` read from `fd`, and POSIX owner/mode check `st_uid != geteuid() or st_mode & 0o022` with stderr warning; `save_config()` enforces `0o700` new dir, `0o600` file, and rejects newlines/control chars/relative paths on all merged entries; `C:/ProgramData/chocolatey/bin` removed from `_candidate_dirs()`; `doctor --save` prints `key -> path` and requires `[y/N]` confirmation unless `--yes`)
- **Date / author:** 2026-12-18 / Switch
- **Affected:** `bobp/tools/_tools.py:67-92` (`load_config`, `save_config`), `:149-161` (`_candidate_dirs`), `bobp/tools/doctor.py:208-212` (`--save`)
- **Class / reference:** CWE-732 (incorrect permission assignment), CWE-276, CWE-73 (external control of file name), CWE-93 (newline injection in config); STRIDE: Tampering, Elevation of privilege

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Neo | ~~Add owner/mode validation on load, `0700` dir and `0600` file on save, reject control characters and newlines in saved values, and show the exact paths with a y/N confirmation before `--save` writes~~ Done (`bobp/tools/_tools.py`, `bobp/tools/doctor.py`) | Closed 2026-12-18 |
| Tank | ~~Decide the Windows candidate list: drop `C:/ProgramData/chocolatey/bin` unless the directory is Administrators-owned, or discover only through PATH~~ Dropped from `_candidate_dirs()` (covered by `test_candidate_dirs_never_includes_chocolatey`) | Closed 2026-12-18 |
| Trin | ~~Tests: group/world-writable or foreign-owned config is ignored on POSIX; value with newline is refused~~ Verified (`tests/test_tools_config.py`, `tests/test_windows_portability.py`) | Closed 2026-12-18 |

## Evidence

- **Reproduce / detect:** Read `_tools.py` (config path, `load_config` uses `os.lstat` then `Path.read_text`; `save_config` goes through `write_text_safely`, which keeps the umask default, typically 0644, or 0664 under umask 002). `_candidate_dirs()` includes `~/.local/bin`, `~/.cargo/bin`, `~/.nvm/...`, `%APPDATA%\npm`, and `C:/ProgramData/chocolatey/bin`.
- **Observed:** No owner or mode check, no `0600`; the size cap (64 KiB) is checked on `lstat` but `read_text` re-reads unbounded and without `O_NONBLOCK` (a swap to a FIFO between the two calls would block; same-user only). A symlinked config file is silently ignored (breaks dotfile managers such as stow, with no message). `save_config` writes `value` single-quoted with only `'` doubled, so a value containing a newline would add a second key line.
- **Confidence:** Medium. Squatting `C:\ProgramData\chocolatey\bin` depends on Chocolatey not being installed and on default ProgramData ACLs; not tested.

## Impact and Reachability

Whoever can edit the config (the user, a group member under a permissive umask, or a process that ran as the user) controls which `make`, `git`, `node`, `npm`, `promptfoo` and `uv` bobp launches, in every project. That is no more than PATH or `~/.bashrc` allow, so severity stays Medium. On a shared Windows host an unprivileged user can pre-create `C:\ProgramData\chocolatey\bin\git.exe`; another user who runs `bobp doctor --save` would pin it.

## Recommendation

- **Fix:** On POSIX, `load_config` returns `{}` (with one warning line) when `st_uid != os.geteuid()` or `st_mode & 0o022`; `save_config` creates the directory with mode `0o700` and `os.chmod(path, 0o600)` after writing; reject saved values with control characters (`printable(v) != v`) or a newline. Make `doctor --save` print the `name -> path` list and ask before writing. Optionally warn when a resolved executable's parent directory is world-writable.
- **Verify:** Tests above; `bobp doctor --save` then `ls -l` shows `-rw-------`.
- **Alternatives rejected:** Ignoring the config entirely (loses the stated no-PATH use case).

## Risk Acceptance

Not accepted
