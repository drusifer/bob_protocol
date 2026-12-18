# QA Verify: bobp allow rules in .claude/settings.local.json

- **Date:** 2026-12-18
- **Command:** `*qa verify` (Neo handoff, uncommitted)
- **Scope:** `bobp/tools/_hook_layout.py::place_allow_rules`, the call in `bobp/tools/_bob_manage.py::_update`, `tests/test_hook_layout.py`, the BOB_PROTOCOL.md and README.md bullets.
- **Host:** Windows 11, `uv run bobp` (repo version), Python 3.15 managed by uv.

## Verdict: PASS (re-verified 2026-12-18; D1, L1, L2 resolved)

Initial verification on 2026-12-18 failed on D1 (`R4`: `.claude/settings.local.json` was not ensured git-ignored without global excludes). Neo fixed D1, L1, and L2; scoped re-verification passed all 8 requirements, focused test suites, and 10/10 real CLI/git probes.

## Requirement checks

| # | Requirement | Result | Evidence |
|---|---|---|---|
| R1 | Merges exactly `Bash(bobp *)` and `PowerShell(bobp *)` into `permissions.allow` | PASS | unit tests + probes |
| R2 | Writes `.claude/settings.local.json`, never `.claude/settings.json` | PASS | unit test asserts no settings.json; e2e asserts no `permissions` in settings.json |
| R3 | Not inventoried | PASS | e2e asserts `settings.local.json` not in `agents/.bobp-inventory` |
| R4 | Stays git-ignored | PASS | D1 fixed via `fix_gitignore(..., ignore_paths=(".claude/settings.local.json",))`; verified with empty `core.excludesFile` across 6 real CLI/git probes + unit/e2e tests |
| R5 | Invalid, unsafe or wrong-shaped file skipped with a message, left unchanged | PASS | probes below |
| R6 | Idempotent, byte-identical on rerun | PASS | unit tests, e2e `update` keeps bytes; probes rerun = `[]` |
| R7 | Hooks stay bare `bobp block-compact` / `--on-stop`; no `uv run` form or bobp-repo detection | PASS | grep of `bobp/`, `.claude/settings.json`, `.gemini/settings.json`, `.codex/hooks.json` finds none |
| R8 | Dogfood clean | PASS | `uv run bobp update . --dry-run`: "No changes"; `uv run bobp diff .` exit 0; repo `settings.local.json` holds exactly the two rules |

## Defect

**D1 (Medium): bobp creates a committable file on projects that do not already ignore it.**
bobp now creates `.claude/settings.local.json`, but never makes sure Git ignores it. It is ignored on this machine only because the user's global excludes file (`~/.config/git/ignore`, line 3: `**/.claude/settings.local.json`) covers it. Claude Code adds that line when *it* creates the file. bobp creating the file skips that step.

Repro (real CLI, `build/trin_probe_allow/cli_25141/`):
1. `git init` an empty dir (or one whose `.gitignore` is only `node_modules/`).
2. `uv run --project <repo> bobp install .` (exit 0, prints `+ .claude/settings.local.json`).
3. `git -c core.excludesFile=<empty file> status --porcelain --untracked-files=all .claude`

Expected: the file is ignored (README and BOB_PROTOCOL.md both call it "git-ignored").
Observed: `?? .claude/settings.local.json` (`check-ignore` reports it is not ignored). On a teammate's machine, in CI, or for a Codex/Gemini-only user, `git add .` would commit it.

The e2e test only checks that bobp adds no `!.claude/settings.local.json` negation, so it cannot catch this.
Suggested fix for Neo, decision for Morpheus: when the file is not already ignored, add `.claude/settings.local.json` to the project `.gitignore` through the existing `fix_gitignore` path, with the same symlink and size guards. If the owner prefers to rely on Claude Code's global ignore instead, change the README and BOB_PROTOCOL.md wording so they stop promising the file is git-ignored. Add a test that runs with an empty `core.excludesFile`.

## Edge-case probes (direct `place_allow_rules`, scratch projects under `build/trin_probe_allow/`)

| Case | Result | OK? |
|---|---|---|
| allow present but a string / `null` | skipped "'permissions.allow' is not a JSON array", unchanged | yes |
| permissions a list / `null` | skipped "'permissions' is not a JSON object", unchanged | yes |
| top level is a list | skipped, unchanged (unit test) | yes |
| invalid JSON / empty file / whitespace only | skipped "invalid JSON (line, col)", unchanged | yes (see L4) |
| invalid UTF-8 | skipped "not valid UTF-8", unchanged | yes |
| oversized (>256 KiB) | skipped "exceeds ... safety limit", unchanged | yes |
| UTF-8 BOM, compliant or partial | skipped "invalid JSON (line 1, col 1)", bytes (BOM included) unchanged | safe; see L1 |
| CRLF file, partial | rewritten with LF, rules added, other entries kept; rerun no-op | yes |
| CRLF file, already compliant | no action, CRLF bytes untouched | yes |
| symlinked `settings.local.json` | skipped "is a symlink", link and outside target unchanged | yes |
| symlinked `.claude/` dir | skipped "is a symlink; refusing to read through it", nothing written outside | yes |
| `.claude` is a regular file | skipped "exists and is not a directory" | yes |
| `settings.local.json` is a directory | skipped "not a regular file" | yes |
| deny already holds `Bash(bobp *)` | allow added beside deny, no message | see L2 |
| non-string allow items | kept verbatim, rules appended | yes |
| dry run, no `.claude/` | reports `create`, writes nothing | yes |

## Low-severity notes (not blocking)

- **L1:** A BOM-prefixed file gets the message "invalid JSON (line 1, col 1)", which is misleading. Windows PowerShell 5 `Out-File`/`Set-Content -Encoding UTF8` writes a BOM. Suggest naming the BOM in the message, or decoding with `utf-8-sig` and writing back without it.
- **L2:** When `permissions.deny` (or `ask`) already holds a bobp rule, the allow rule is added anyway. Deny wins in Claude Code, so the new rule does nothing, and nothing tells the user. Suggest a `note` action.
- **L3:** Python's `json` accepts `NaN`/`Infinity` and duplicate keys. A file containing them is rewritten rather than skipped. `NaN` is written back as-is, and a duplicated `permissions` key loses all but its last value. The input was already invalid for strict parsers, so impact is low.
- **L4:** An empty or whitespace-only file is skipped on every run. Treating it as `{}` would be friendlier. This is a design choice.
- **L5:** Non-ASCII values are re-escaped (`"café"` becomes `"café"`) because `ensure_ascii` is on by default. The meaning is unchanged; this is cosmetic.

## Test results

**Targeted** (`uv run bobp make test-q ARGS='-k "hook_layout or install or update"'`): 56 passed, 3 skipped, 396 deselected, 10 subtests passed, exit 0. Within that, `-k hook_layout`: 15 passed, 1 skipped (`test_hook_layout.py:377`, Windows has no FIFOs).

**Full suite, once** (`uv run bobp make test`, log `build/trin_fullsuite.out`): **422 passed, 0 failed, 33 skipped, 442 subtests passed** in 64.99s, exit 0.

- Failures from this change: none.
- Failures that predate it: none.
- Failures from the uncommitted portability work: none.

Skip reasons (31 of 33 listed from a targeted `-rs` run over the files that carry skip markers; the remaining 2 were outside that subset and were not listed):

- 14 skips: Windows has no FIFOs (`os.mkfifo`) or needs a POSIX primitive (`umask`/file modes). These are platform skips added by the portability work (`tests/conftest.py`), so they are expected on Windows.
- 8 skips: `test_chat_leader_election.py`, "requires POSIX fcntl". Expected on Windows. The Drop-and-Drain leader election in `bobp/tools/chat.py` therefore has no test coverage on Windows. Chat posting worked in this session.
- 6 skips: `test_chat_diagram_mermaid_syntax.py`, because `tools/mermaid_validate/node_modules` is missing. This is the local environment, not the code: the npm install has not been run on this checkout, so Mermaid validation is unverified on this host (affects `bobp make lint` too). Route to Tank.
- 2 skips: `test_claude_compact_live.py`, opt-in live tests (`BOBP_LIVE_CLAUDE_COMPACT` unset). Expected.
- 1 skip: `test_version_check.py:198`, "needs POSIX" (`/dev/stdin`). Expected.

Compared with the last Linux baseline (403 passed, 2 skipped): the larger skip count comes from platform and environment skips, not from failures.

---

## Re-verification (2026-12-18 — D1 + L1/L2 fix)

- **Scope inspected:** `bobp/tools/_hook_layout.py`, `bobp/tools/_subagent_layout.py`, `bobp/tools/_bob_manage.py`, `bobp/tools/_skill_layout.py`, `tests/test_hook_layout.py`, `README.md`, `agents/docs/BOB_PROTOCOL.md`, `.gitignore`.
- **Verdict:** **PASS** — D1 (Medium), L1, and L2 are resolved with regression tests and zero regressions.

### Defect & note closure

| ID | Status | Verification Evidence |
|---|---|---|
| **D1** (Medium) | **CLOSED** | `_bob_manage.py:256-270` passes `ignore_paths=(_hook_layout.LOCAL_SETTINGS_RELPATH,)` to `_subagent_layout.fix_gitignore`; `_subagent_layout.py:384-397,444-455,512-515` creates `.gitignore` if missing (respecting `dry_run`), skips symlink/non-regular/oversized `.gitignore` with warning, and appends `.claude/settings.local.json` only when `_ignored_by(rules_after, rel)` is false. Regression tests in `tests/test_hook_layout.py:295-324,585-612` include real `git -c core.excludesFile=<empty> status`. |
| **L1** (Low) | **CLOSED** | `_hook_layout.py:297-298` checks for UTF-8 BOM before `json.loads` and returns `skipped("has a UTF-8 BOM")` (`! .claude/settings.local.json  (has a UTF-8 BOM; left unchanged)`), leaving bytes untouched. Covered by `tests/test_hook_layout.py:266`. |
| **L2** (Low) | **CLOSED** | `_hook_layout.py:317-326,340` emits `Action("note", ...)` (`?` symbol in `_skill_layout.py:664`) whenever `permissions.deny` is a list containing a bobp rule, without incrementing add/change/destroy totals; note persists on compliant reruns alongside `No changes.`. Non-list `deny` values are safely ignored. Covered by `tests/test_hook_layout.py:282-293`. |
| **L3–L5** (Low) | **OPEN (non-blocking)** | Unchanged; remain non-blocking design/cosmetic notes. |
| **L6** (Low, new) | **OPEN (non-blocking)** | `_hook_layout.py:297` and `tests/test_hook_layout.py:266` embed a literal UTF-8 BOM (`\xef\xbb\xbf`) inside string quotes instead of the ASCII escape `"\ufeff"` (unlike `_subagent_layout.py:375`). Functionally identical at runtime; consider switching to `"\ufeff"` for editor/diff visibility. |

### Focused test results (`uv run bobp make test-q`)

- `-k hook_layout`: **18 passed, 1 skipped, 444 deselected, 16 subtests passed** in 3.54s (exit 0; 1 skip is POSIX FIFO on Windows).
- `-k subagent_layout`: **17 passed, 1 skipped, 445 deselected, 52 subtests passed** in 6.51s (exit 0).
- `-k bob_manage`: **12 passed, 451 deselected** in 8.03s (exit 0).
- Full 422-test suite not re-run (already green prior to this scoped 4-file fix).

### Real CLI & `git` probes (isolated `build/trin_reverify_allow/`, cleaned up after run)

All `git` checks ran with `-c core.excludesFile=<empty file>` (no global excludes):

| Probe | Result | Observed Evidence |
|---|---|---|
| D1-a Fresh `git init`, no `.gitignore` | PASS | `bobp install` creates `.gitignore` (`b'.claude/settings.local.json\n'`); `check-ignore -v` exit 0 (`.gitignore:1:.claude/settings.local.json`); `git status --porcelain --untracked-files=all .claude` shows `.claude/settings.json` and excludes `settings.local.json`; rerun `bobp update` prints `No changes.`. |
| D1-b Existing `.gitignore` (`node_modules/`, no trailing LF) | PASS | `bobp install` appends `\n.claude/settings.local.json\n`; `check-ignore -v` exit 0; `update --dry-run` prints `No changes.`. |
| D1-c Existing `.gitignore` with `!.claude/settings.local.json` negation | PASS | `bobp install` appends `.claude/settings.local.json` after negation; `check-ignore -v .claude/settings.local.json` exit 0 (`.gitignore:6`); plain `check-ignore .claude/settings.json` exit 1 and visible in `git status`. |
| D1-d Existing `.gitignore` with `.claude/` | PASS | `bobp install` appends `!.claude/`, `.claude/*`, `!.claude/agents/`, `!.claude/agents/**`, `!.claude/settings.json` with no redundant `settings.local.json` line; `check-ignore -v .claude/settings.local.json` exit 0 (`.gitignore:3:.claude/*`); `.claude/settings.json` visible. |
| D1-e `update --dry-run` without `.gitignore` | PASS | Prints `+ .gitignore` and `+ .claude/settings.local.json`; `.gitignore` not created on disk. |
| D1-f Symlinked `.gitignore` | PASS | Prints `Warning: .gitignore ...`; symlink and outside target (`keep-me\n`) left untouched. |
| L1 BOM `.claude/settings.local.json` | PASS | `bobp update` prints `! .claude/settings.local.json  (has a UTF-8 BOM; left unchanged)` (exit 0); BOM bytes untouched. |
| L2 `permissions.deny` holds `Bash(bobp *)` + non-list `deny` | PASS | First `update` prints `~ ...` + `? .claude/settings.local.json  (permissions.deny holds Bash(bobp *), which overrides the allow rule)` + `Apply complete: 0 added, 1 changed, 0 destroyed.`; rerun prints `? ...` + `No changes.`; string `deny` emits no `?` note and does not error. |
| Repo `.gitignore` with empty `core.excludesFile` | PASS | `git -c core.excludesFile=<empty> check-ignore -v .claude/settings.local.json` exit 0 (`.gitignore:6:.claude/*`). |
| Dogfood parity | PASS | `uv run bobp update . --dry-run` prints `No changes.` (exit 0); `uv run bobp diff .` clean (exit 0, zero drift). |
