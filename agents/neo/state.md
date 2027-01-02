# Neo — Agent State

## Context
- Sprint `evals-evolve` complete (23/23 `[x]`, `LAUNCH-READY` for offline deterministic scope; `EE-8.1` retro posted).
- **`MAKE-1` (`*swe impl MAKE-1`) COMPLETE offline:**
  - `bobp/tools/make.py`: dropped `CHAT_MAX`/`build_chat_message()`/`post_chat()` completely (`bobp make` never touches `agents/CHAT.md` or `agents/CHAT.diagram.md`). Added strict `-p/--persona` validation (`\A[a-z][a-z0-9_-]{0,63}\Z`, rejecting Windows reserved device names) routing logs to `agents/<persona>/build.out` (fallback `build/build.out`; `clean`/`distclean` strictly memory-only leaving existing persona logs intact). Implemented SEC-005/006 safe I/O (`check_dir_chain`, `open_nofollow`, `S_ISREG` before `os.ftruncate(fd, 0)`, no `O_TRUNC`, `O_NONBLOCK`, `ELOOP`/`EISDIR`/`ENXIO` -> `SafeIOError`, bounded `2 MiB` tail / `10 MiB` grep reads). Added standalone inspect flags (`--tail [N]` `1..500`, `--grep PATTERN` with `-i`, `-F`, `-C`/`--context` `0..10`, `--max-matches` `1..200`, `--grep --tail N`), ReDoS-safe `re._parser` validation (`MAX_PATTERN_LEN=256`, `MAX_SCAN_LINE_LEN=4096`), ANSI+control sanitization keeping `\t`, `32_768`-char stdout cap, 0-match exit `0`, and wrapper-flag stop at first non-wrapper token. Updated TLDR and `_print_help()`. Zero imports from `bobp.eval`.
  - `bobp/tools/chat.py`: removed `is_make_build()`, `entry_is_make_build()`, `last_entry_is_make_build()`, `allow_replace_make_build`, and `overwrite_last_make_build`; `_apply_entry_locked(fd, entry_text)` always appends; `write_message(chat_file, formatted_line, *, regenerate_diagram=True)`.
  - `.gitignore`: appended `agents/*/build.out`; created tracked root `.ignore` with `!agents/*/build.out`.
  - Templates & trace rules updated and synced via `uv run bobp update .` (`0 added, 4 changed, 0 destroyed`): `bobp/templates/agents/skills/{make,bob-tools,make-discover}/SKILL.md.txt`, `bobp/tools/trace_rules.json`, `bobp/tools/trace_annotate.py` `BUILTIN_RULES`.
  - Tests updated: `tests/test_make_capture.py`, `tests/test_chat_leader_election.py`, `tests/test_windows_portability.py`.
- **`MAKE-1` `Note-M1` / `Note-M2` polish COMPLETE offline:**
  - `Note-M1` (`bobp/tools/make.py`): added `in_multi_repeat: bool = False` to `_validate_regex_seq` (set `in_multi_repeat or hi > 1` on repeats, threaded through `SUBPATTERN`/`BRANCH`/`ASSERT`/`ASSERT_NOT`, passed `False` from `_compile_grep_regex`) rejecting `BRANCH` with `len(av[1]) >= 2` when `in_multi_repeat` (blocks `(a|aa)+$`, `(a|ab)*!`, `(?:foo|foobar){2,10}`, `((a|aa)?)+` with exit `2`; keeps top-level `error|fail` and single-optional `(foo|bar)?` allowed).
  - `Note-M2` (`bobp/tools/make.py`): sanitized end-of-run summary tail via `tail_lines = [_sanitize_output(line) for line in tail_buf]` (strips ANSI and control chars, keeps `\t`).
  - `tests/test_make_capture.py`: added 4 alternation-in-repeat rejection cases, `test_grep_allows_top_level_and_single_optional_alternation`, and `test_run_summary_tail_sanitizes_ansi_and_controls_preserving_tab`.
- Zero commits, pushes, tags, version bumps, or edits to `bobp/tools/_hook_layout.py`, `bobp/tools/_bob_manage.py`, `bobp/tools/_subagent_layout.py`, `bobp/tools/chat_diagram.py`, `docs/SDLC.md`, `bobp/__init__.py`, or `.git/refs/t3/*`.

## Current Task
- **`MAKE-1` `Note-M1` / `Note-M2`:** COMPLETE (100% — reported to conductor and Trin).
- Verification:
  - `uv run bobp make -p neo test-q ARGS="-k '(make or chat or cli_help or windows_portability) and not test_on_path_enforces_posix_x_ok_and_skips_relative_and_cwd_entries' -rs"` → **`206 passed, 6 skipped, 483 deselected, 43 subtests passed in 21.06s`** (exit `0`, logged to `agents/neo/build.out`).
  - `git check-ignore -v agents/neo/build.out` → `.gitignore:36:agents/*/build.out	agents/neo/build.out` (exit `0`).
  - `/usr/bin/rg -n "210 passed" agents` → found `agents/neo/build.out:15` (exit `0`, root `.ignore` overrides `.gitignore`).
  - `uv run bobp make -p neo --tail 5` & `--grep "210 passed" -F` → exit `0`.

## Next Steps
1. Tank updates `docs/SDLC.md` (`*devops sdlc`) for per-persona `agents/<persona>/build.out`, root `.ignore`, `--tail`/`--grep`, and dropped `CHAT.md` build posting.
2. Trin QA & Switch security review (`MAKE-1`: safe I/O, persona slug validation, ReDoS validator).
3. Retained `evals-evolve` smoke dirs under `build/eval/`: `smoke-bob`, `smoke-control`, `neo-ee-6.1-fix`, `neo-ee-6.1-d3`.
