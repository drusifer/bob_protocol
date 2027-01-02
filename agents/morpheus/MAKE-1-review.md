# MAKE-1 Architecture & Code Review — Per-Persona `bobp make` Logs & `chat.py` Simplification

- **Date:** 2027-01-02
- **Reviewer:** Morpheus (Tech Lead & Architecture Authority)
- **Task:** `MAKE-1` (`*lead review MAKE-1`, standalone L2 backlog implementation)
- **Trace:** `agents/tasks/backlog/MAKE-1.md` (owner approval 2027-01-01; follow-up from `evals-evolve` `EE-6.1` `D3` truncation friction); `docs/SDLC.md` §§3, 7, 9
- **Verdict:** **APPROVE** → ready for Mouse to close `MAKE-1` (non-blocking follow-up polish noted below)

Review: APPROVE | Scope: MAKE-1 | Rubric: LOOP_IMPL: TFIRST=PASS VERIF=PASS MODUL=PASS REGRESS=PASS BUDGET=PASS | Evidence: bobp/tools/{make,chat,trace_annotate}.py, bobp/tools/trace_rules.json, .gitignore, .ignore, bobp/templates/agents/skills/{make,bob-tools,make-discover}/SKILL.md.txt, docs/SDLC.md, tests/{test_make_capture,test_chat_leader_election,test_windows_portability}.py, agents/trin/MAKE-1-uat.md, agents/switch/reviews/2027-01-01-make-1.md

## Upstream Gate Evidence (Reused — Read-Only Review)

- **Trin `MAKE-1` QA (`agents/trin/MAKE-1-uat.md`):** **PASS** (0 defects; `675 passed, 12 skipped, 1 deselected, 610 subtests passed in 66.36s` excl. pre-existing host `mise` shim at `tests/test_windows_portability.py:628`; live `CHAT.md` immutability, `.gitignore`, `rg` via `.ignore`, symlink/FIFO/ReDoS/output-cap, `clean` preservation, and `chat.py` append-only probes all PASS; `uv run bobp diff .` clean).
- **Switch `MAKE-1` Gate 5a (`agents/switch/reviews/2027-01-01-make-1.md`):** **`security gate (MAKE-1): No blocking findings`** (`Severity: Low`; `uv run bobp make -p switch -vv security-scan` exit `0`, `HEAD` `138` / unstaged `1` / staged `0` all `0` leaks, `pip-audit` high PASS over `11` pkgs / `0` accepted; `agents/CHAT.md` SHA-256 & mtime unchanged; non-blocking `Note-M1` Low and `Note-M2`..`M6` Info).
- **Independent checks run in `MAKE-1` review (read-only):** Full read of `bobp/tools/make.py` (`797` LOC), `git diff` of `bobp/tools/chat.py` (`421` LOC), `.gitignore`, root `.ignore`, `bobp/tools/trace_rules.json`, `bobp/tools/trace_annotate.py` `BUILTIN_RULES`, skill templates (`make`, `bob-tools`, `make-discover`), `docs/SDLC.md` `MAKE-1` hunks, `test_chat_leader_election.py`, `test_windows_portability.py`, and `test_make_capture.py` coverage; zero `bobp.eval` imports in `bobp/tools/`; zero `is_make_build` refs in `bobp/`; `trace_rules.json` and all 3 skill mirrors byte-equal; `make.tail(` callers checked. No edits, builds, Make runs, or tests executed.

## `LOOP_IMPL` Rubric Breakdown

| Criterion | Grade | Evidence & Rationale |
|---|---|---|
| `TFIRST` | PASS | `tests/test_make_capture.py` (`+353` net diff, `13` tests) covers persona isolation, `clean` preservation, invalid slugs/flags, `--tail`/`--grep` bounds, ReDoS rejection, 50k-line/output cap, symlink/FIFO rejection, and `.gitignore`/`.ignore`. `tests/test_chat_leader_election.py:293-313` asserts removal of all 3 hack symbols and append-only `build` posts. `tests/test_windows_portability.py:456-473` asserts no `CHAT.md` creation on `clean`. |
| `VERIF` | PASS | Trin `MAKE-1` QA **PASS** (`675p/12s/610sub`, 0 defects); Switch Gate 5a **`No blocking findings`** (`security-scan` exit `0`, `CHAT.md` SHA-256 unchanged); `bobp diff .` clean. |
| `MODUL` | PASS | Zero `bobp.eval` imports in `bobp/tools/`; `make.py` imports only stdlib + `_common` + `_tools` (zero dependency on `chat.py` or `chat_diagram.py`); `chat.py` cleanly simplified (`is_make_build`, `entry_is_make_build`, `last_entry_is_make_build`, `overwrite_last_make_build`, `allow_replace_make_build` removed); `make.tail(path, n)` compatibility preserved (`make.py:336-360`). |
| `REGRESS` | PASS | `make.tail()` callers (`test_make_capture.py:358`, `test_windows_portability.py:420`) preserved with stronger `open_nofollow | O_NONBLOCK | S_ISREG` checks; fallback `build/build.out` preserved when `-p` omitted; `clean`/`distclean` stays memory-only leaving existing persona logs intact; `bobp/tools/_hook_layout.py` and `bobp/__init__.py` untouched; `trace_rules.json` and 3 skill mirrors byte-equal. |
| `BUDGET` | PASS | Zero new dependencies (stdlib `re._parser`, `unicodedata`, `collections.deque` only); `chat.py` shrinks cleanly; `.gitignore:36` and root `.ignore:2` are 1-line surgical additions narrowly scoped to `agents/*/build.out`. |

## Architecture Verification Details

1. **Zero `bobp.eval` coupling & clean package boundary:** `grep -rnE "bobp\.eval" bobp/tools/` returned `none`. `bobp/tools/make.py` (`:72-77`) depends solely on `_common` and `_tools`.
2. **`bobp/tools/chat.py` simplification:** Removing the `is_make_build` overwrite path (`chat.py` deleted hunks at old `:55-75`, `:312-330`, `:384-391`, `:458-462`) eliminates a fragile string-sniffing special case from `_apply_entry_locked` and restores pure append-only Drop-and-Drain semantics. Zero references remain in `bobp/`.
3. **Safe-I/O & `tail()` compatibility:** `_open_log_for_write` (`make.py:226-262`) runs `check_dir_chain` (`:228,238`), creates dirs, opens with `O_NOFOLLOW | O_NONBLOCK | O_BINARY` and mode `0o666` (`:250`, no `O_TRUNC`), checks `S_ISREG(os.fstat(fd).st_mode)`, then calls `os.ftruncate(fd, 0)` (`:257`). `_read_log_bytes` (`:302-333`) and legacy `tail(path, n)` (`:336-360`) share `_read_fd_bounded` (`:265-299`) with `MAX_TAIL_READ_BYTES` (`2 MiB`) and `MAX_GREP_READ_BYTES` (`10 MiB`).
4. **Ignore, rule, skill, and SDLC parity:**
   - `.gitignore:36` (`agents/*/build.out`) + tracked root `.ignore:2` (`!agents/*/build.out`): zero secret-ignore weakening.
   - `bobp/tools/trace_rules.json` vs `agents/tools/trace_rules.json`: `BYTE-EQUAL`; `bobp/tools/trace_annotate.py:60-96` `BUILTIN_RULES` aligned (`AP-MAKE-BYPASS`, `AP-MAKE-PIPE`).
   - `bobp/templates/agents/skills/{make,bob-tools,make-discover}/SKILL.md.txt` vs `.agents/skills/*/SKILL.md`: all 3 `BYTE-EQUAL`.
   - `docs/SDLC.md:188,200,216`: accurately synced by Tank.
5. **Non-blocking disposition of `Note-M1` / `Note-M2` (do NOT block `MAKE-1`):**
   - **`Note-M1` (Low — `bobp/tools/make.py:172-180`):** `_validate_regex_seq` allows overlapping `sre_parse.BRANCH` alternatives inside `in_repeat` (e.g. `(a|aa)+$` ran `0.2525s` on `len=29` in Switch's probe). Because `--grep` is local-only over logs with `MAX_SCAN_LINE_LEN = 4096` and `-F` literal mode exists, treat as **follow-up polish** (reject multi-branch `BRANCH` when `in_repeat=True`, plus a `SIGALRM` regression test).
   - **`Note-M2` (Info — `bobp/tools/make.py:773,790`):** End-of-run 10-line `tail_buf` prints `decoded` lines without `_sanitize_output()` (pre-existing behavior; `--tail`/`--grep` already sanitize). Clean **follow-up polish** for full `SEC-007` parity.
   - **DRY observation (Info — future only):** `make.py:124-210` maintains a compact AST ReDoS validator separate from `bobp/eval/orchestrator.py` (correctly avoiding any `bobp.eval` import). If a third tool ever needs AST ReDoS checks, promote a shared helper into `bobp/tools/_common.py` — no churn warranted now.
   - **`Note-M3`..`M6` (Info):** `0o666` umask-respecting log mode (`:250`), bounded dir-create TOCTOU before `S_ISREG` (`:228-257`), legacy `tail()` signature without parent `check_dir_chain` (`:336`), `\n` + truncation notice (`32_807` total chars), and `-vvvv` passthrough to `make` — all acceptable as-is.

## Carry-Forward Notes

- **Mouse closeout:** `agents/tasks/backlog/MAKE-1.md` can be marked complete / moved per board conventions (`*sm done`).
- **Follow-up polish (non-blocking):** `Note-M1` (`make.py:172-180` reject overlapping `BRANCH` in `in_repeat` + test) and `Note-M2` (`make.py:773,790` apply `_sanitize_output()` to `tail_buf` lines).
- **Pre-existing unrelated items:** `tests/test_windows_portability.py:628` host `mise` node shim; Tank `security-scan-sast` gap (`Python`/`Makefile`/`JS`); native Windows `clean`/`distclean` postconditions (`3` skips on Linux).
