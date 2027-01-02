# MAKE-1 UAT & Verification Report

- **Task:** `MAKE-1` (`*qa verify MAKE-1`)
- **Persona:** Trin (QA Guardian & Lead SDET)
- **Date:** 2027-01-01
- **Verdict:** **PASS** (0 defects; 100% of required checks and independent adversarial probes green)
- **Offline Guarantee:** 100% offline — zero live LLM calls, zero network fetches, zero commits/pushes/tags/version bumps, zero edits to product/test/`Makefile`/`SDLC.md`/task files.

---

## 1. Full Offline Regression Suite (via `bobp make -p trin`)

| Check | Command | Result |
|---|---|---|
| Full offline suite (excl. pre-existing host `mise` shim) | `uv run bobp make -p trin test-q ARGS="-k 'not test_on_path_enforces_posix_x_ok_and_skips_relative_and_cwd_entries' -rs"` | **PASS** — `675 passed, 12 skipped, 1 deselected, 610 subtests passed in 66.36s` (`exit 0`, log captured to `agents/trin/build.out`) |
| Skip breakdown (`-rs`) | Expected platform/env skips only | `1` Windows mapped-section truncation (`test_chat_diagram.py:441`), `2` missing optional `mermaid_render/node_modules` (`test_chat_report.py:414,431`), `2` opt-in `BOBP_LIVE_CLAUDE_COMPACT=1` (`test_claude_compact_live.py:211,314`), `3` native Windows cleanup (`test_make_capture.py:419`), `4` missing `_winapi` (`test_task_board.py:251`) |
| Pre-existing host note | `tests/test_windows_portability.py:628` (`mise` node shim) | Excluded per task scope; host `mise` config untouched |
| Mirror & rule parity | `uv run bobp diff .` & `cmp bobp/tools/trace_rules.json agents/tools/trace_rules.json` | **PASS** — zero drift (`Done.`), `TRACE_RULES_EQ: OK` |

---

## 2. Live CLI, `CHAT.md` Non-Mutation, `.gitignore`, and `rg` Probes

| # | Check | Result |
|---|---|---|
| 1 | `agents/CHAT.md` unchanged across `uv run bobp make -p trin help` | **PASS** — `size=113115`, `mtime_ns=1798865118700025550` identical before and after; byte-for-byte unchanged (`exit 0`) |
| 2 | `agents/trin/build.out` created | **PASS** — regular file, `2188` bytes after `help` |
| 3 | `uv run bobp make -p trin --tail 5` | **PASS** — `exit 0`, header + 5 lines (`6` lines total) |
| 4 | `uv run bobp make -p trin --grep security-scan` | **PASS** — `exit 0`, `=== grep: 3 match(es) in .../agents/trin/build.out ===` |
| 5 | `uv run bobp make -p trin --grep ZZZ_NO_MATCH_999` | **PASS** — `exit 0`, `=== grep: 0 matches in .../agents/trin/build.out ===` |
| 6 | `git check-ignore -v agents/trin/build.out` | **PASS** — `.gitignore:36:agents/*/build.out	agents/trin/build.out` |
| 7 | `/usr/bin/rg -n "security-scan" agents/trin` | **PASS** — `.ignore` (`!agents/*/build.out`) keeps `agents/trin/build.out` searchable (3 hits: lines `17`, `19`, `20`; 1 hit in `agents/trin/state.md`) |

---

## 3. Independent Adversarial Probes (Isolated Temp Dir, Cleaned Up)

| # | Probe | Result |
|---|---|---|
| 1 | Invalid persona names (`../evil`, `con`, `COM1`, `Neo!`, `""`) | **PASS** — all 5 exit `2` |
| 2 | Invalid flag combos & unsafe regexes (`--tail 5 test`, `-v --tail 5`, `-i` alone, `--tail 0`, `--tail 501`, `--grep foo --context 11`, `--grep foo --max-matches 201`, `--grep ""`, `--grep "(a+)+$"`, `--grep "a+b+"`, `--grep "([a-z]+)?c"`, `--grep "(a)\1"`) | **PASS** — all 12 exit `2` |
| 3 | Symlinked `build.out` (write, `--tail 5`, `--grep`) and symlinked `agents/<persona>` dir | **PASS** — all 4 exit `1`; outside target file intact (`DO_NOT_TOUCH`) |
| 4 | FIFO `build.out` (write, `--tail 5`, `--grep`) under `SIGALRM` (5s) | **PASS** — all 3 exit `1` cleanly without hanging |
| 5 | ReDoS / long-line stress (`50k` `'a'` + `'!'` lines under `SIGALRM`) | **PASS** — `--grep a+` finished in `0.113s`; `--grep "^a+a+$"` rejected exit `2` (`adjacent variable-length quantifiers`); `--grep "^a+!$"` exit `0` (`0 matches`); `--grep "(a+)+$" -F` exit `0` |
| 6 | Output cap (`MAX_OUTPUT_CHARS = 32_768`) on `--grep --max-matches 200` and `--tail 500` | **PASS** — both emit `32768` content chars + newline (`32769`) + truncation notice (`32807` total chars) |
| 7 | `clean` target preserves existing `agents/<persona>/build.out` | **PASS** — reported memory-only, `PRESERVE_ME_LINE` untouched |
| 8 | `chat.py` append-only for consecutive `persona="make", cmd="build"` posts & hack removal | **PASS** — both entries appended (`first` & `second` preserved); `grep` confirmed zero `is_make_build`/`entry_is_make_build`/`last_entry_is_make_build` definitions in `bobp/` (`hasattr` all `False`) |

---

## 4. Non-Blocking FYI Notes for Switch (`MAKE-1` Security Review)

- `_emit_bounded` adds a newline after slicing mid-line at `32_768` chars, then appends the 38-char truncation notice (`32_807` total chars).
- `_open_log_for_write` opens `build.out` with `0o666` (umask-respecting; build logs are non-secret — confirm acceptable for Switch).
- `bobp/tools/make.py` stops parsing wrapper flags on `-vvvv` and passes `-vvvv` through to `make` (expected behavior; stops at first non-wrapper token).
- Native Windows `clean/distclean` cleanup postconditions (`3` skips) remain unexecuted on Linux.

---

## 5. Verdict

**PASS** — zero blocking or non-blocking defects found. Handing off to `@Switch *sec review MAKE-1`.

---

## 6. Polish Re-Verify (`Note-M1` & `Note-M2`, 2027-01-02) — **PASS**

| Check | Result |
|---|---|
| `uv run bobp make -p trin test-q ARGS="-k '(make_capture or windows_portability) and not test_on_path_enforces_posix_x_ok_and_skips_relative_and_cwd_entries' -rs"` | **PASS** — `96 passed, 3 skipped, 596 deselected in 1.11s` (`exit 0`; 3 native Windows cleanup skips at `test_make_capture.py:463`) |
| `Note-M1` live (`(a\|aa)+$`, `(ab\|a)+$`, `(a\|a?)+$`) | **PASS** — all 3 rejected `exit 2` (`alternation inside a repeated group is not allowed (use -F for literal text).`) |
| `Note-M1` live (`error\|fail`, `(foo\|bar)?`) | **PASS** — both `exit 0` (`2 match(es)` and `3 match(es)`) |
| `Note-M2` live (end-of-run tail ANSI/NUL/BEL strip preserving `\t`) | **PASS** — `RED\tTABNULBEL` emitted with zero `\x1b`, `\x00`, or `\x07` bytes |

**Polish Verdict:** **PASS** — handing off to `@Switch *sec review MAKE-1 polish`.

