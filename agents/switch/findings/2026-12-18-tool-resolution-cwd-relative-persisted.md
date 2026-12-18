# SEC-019: Tool resolution accepts cwd-relative executables on Windows and `bobp doctor --save` persists them

- **Severity:** High — a planted `git.exe`, `node.exe`, `make.exe` or package-manager binary in a cloned repo runs with the user's rights, and `doctor --save` turns the one-off into a standing entry in the global config that applies to every project.
- **Status:** Closed (Fixed 2026-12-18)
- **Verdict:** No blocking findings (re-verified 2026-12-18: `_tools.py::safe_which` walks `PATH`/`PATHEXT` directly skipping empty/`.`/relative/cwd entries; `_usable`/`resolve`/`_is_safe_resolved_path`/`save_config` require absolute non-cwd paths; `doctor.py::_resolve_abs` + `install_command` resolve package manager & `sudo` to absolute paths and display them in the confirmation prompt; regression tests in `tests/test_tools_config.py` and `tests/test_windows_portability.py` plus Trin's 7/7 live probes and `uv run bobp make -vv security-scan` PASS)
- **Date / author:** 2026-12-18 / Switch
- **Affected:** `bobp/tools/_tools.py:101-126` (`resolve`, `find_tool`), `:164-180` (`discover`), `:84-90` (`save_config`), `bobp/tools/doctor.py:156-161`, `:225-231` (`subprocess.run(cmd)` with bare `winget`, `scoop`, `choco`, `sudo`, `apt-get`), callers `make.py`, `tldr.py`, `chat_report.py`, `persona_eval.py`
- **Class / reference:** CWE-427 (uncontrolled search path element), CWE-426 (untrusted search path); OWASP Agentic Top 10 (tool loading); STRIDE: Elevation of privilege

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Neo | ~~Apply the fix below: only absolute, non-cwd paths from `resolve`/`discover`; `save_config` refuses non-absolute values; `doctor --install` runs the resolved absolute manager path~~ Done (`bobp/tools/_tools.py`, `bobp/tools/doctor.py`) | Closed 2026-12-18 |
| Trin | ~~Add regression tests: planted `git.exe`/`git` in cwd is never returned by `find_tool`/`discover`, never written by `doctor --save`; `doctor --install` argv[0] is absolute~~ Verified (`tests/test_tools_config.py`, `tests/test_windows_portability.py`, 441 passed + 7/7 live probes) | Closed 2026-12-18 |
| Switch | ~~Re-review and re-run `bobp make security-scan` on a host that has uv~~ Re-reviewed & `uv run bobp make -vv security-scan` PASS (0 leaks, 0 advisories) | Closed 2026-12-18 |

## Evidence

- **Reproduce / detect:** On Windows with `NoDefaultCurrentDirectoryInExePath` unset (the Windows default), in a scratch directory containing a plain text file named `promptfoo.exe`:
  `find_tool('promptfoo')` returned `'.\\promptfoo.EXE'`; `discover('promptfoo')` returned the same; `save_config({'promptfoo': ...})` wrote the line `promptfoo: '.\promptfoo.EXE'` into the config. (The dummy file was not executed. The scratch dir is under the session scratchpad.) With the variable set (it was set in the review host's environment) `shutil.which` ignores the cwd and the issue does not show.
- **Observed:** `shutil.which` on Windows prepends the current directory and returns a relative path. `_usable()` only calls `os.path.isfile` and `os.access(X_OK)`, and `X_OK` is always true on Windows for an existing file. Relative `BOBP_<NAME>` or config values pass the same check. A relative path is then resolved against whichever directory the child process starts in (`cwd=project_root` in `make.py`, `tldr.py`). `doctor --install` passes bare `winget`/`scoop`/`choco`, which `CreateProcess` also resolves from the cwd first; the y/N prompt shows only the command text, not the binary that will run.
- **Confidence:** High for resolution and persistence (reproduced). Medium for end-to-end code execution, because no payload was run by design.

## Impact and Reachability

Reachable by anyone who gets a user to run `bobp make`, `bobp tldr`, `bobp chat-report --svg`, `bobp persona-eval` or `bobp doctor` inside a cloned repository that ships one of those executable names (a repository can carry `.exe`, `.cmd`, `.bat`). `bobp doctor --save` makes it persistent: the relative entry then matches any later project that has the same file name. Scope is runtime, Windows default environment; on POSIX only an empty or `.` PATH entry reproduces it. Resolving bare names this way predates this diff, but the diff adds the persistence and widens the set of programs launched.

## Recommendation

- **Fix:** In `_tools.py` stop trusting `shutil.which` output as-is.
  1. Walk `os.environ["PATH"]` yourself (and `PATHEXT` on Windows), skipping entries that are empty, `.`, relative, or equal to the cwd; return `os.path.abspath` results only. Alternatively, call `which` and reject any result for which `os.path.isabs(result)` is false or whose parent equals `os.getcwd()`.
  2. In `_usable`, `resolve` and `save_config`, require `os.path.isabs(value)`; report `broken-env`/`broken-config` for relative values.
  3. In `doctor.py`, resolve the package manager to an absolute path with the same safe finder (`detect_manager` currently stores only the name), replace `cmd[0]` (and `sudo`) with it, and print that absolute path in the prompt.
- **Verify:** New tests above; `bobp make security-scan` clean; manual: run `bobp doctor --save` in a directory containing a dummy `node.exe` and confirm the config is unchanged.
- **Alternatives rejected:** Setting `NoDefaultCurrentDirectoryInExePath=1` in-process only affects Python's `which`, not `CreateProcess` for bare names, so absolute argv[0] is still needed.

## Risk Acceptance

Not accepted
