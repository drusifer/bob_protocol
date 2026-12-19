# Engineering Lessons

## [2026-12-19] Separate runtime integration, provenance and executed correctness

> **Tags:** #Evaluation #Provenance #Isolation #Oracle

### Context
EVAL added a fixed API workflow to the existing Promptfoo evaluator. Windows
could run the real packaged provider/assertion with offline fixtures, while
candidate execution required a separate Linux bubblewrap checker.

### Observation and Cause
A passing pytest wrapper around real Promptfoo still preserved an assertion
with `pass:false` and `correctness unsupported`; it proved integration, not
candidate correctness. The WSL/Docker prerequisite probe then failed user
namespace creation with EPERM before any candidate execution. Its exact kernel
or container-policy cause remains undetermined. Independently, SEC-025 tests
showed that equal unsupported runtime records could pass an equality guard,
and default `os.walk` error suppression could produce an incomplete inventory.
These historical failures remain recorded. Trin's round-2 recheck passed and
[Switch's final review](../agents/switch/reviews/2026-12-19-eval-phase2.md) closed
SEC-025's code correction. Genuine Linux correctness/containment remains blocked
by the retained EPERM; code closure does not establish resolved Linux safety.

### Rule
Require available, complete checker provenance as well as equality and usable
isolation before live work. Test unreadable/traversal failure paths and reject
partial inventories. Report integration, synthetic workflow, executed correctness
and containment as separate evidence. Retain null metrics and blocked/skipped
cases; never convert a fixture pass or environment failure into full acceptance.
Record exact prerequisites and future commands without weakening sandbox policy.

### Evidence and Scope
- **References:** [EVAL-8 supported-scope evidence](../agents/trin/EVAL-8-review.md), [SEC-025 independent failures](../agents/trin/EVAL-8-sec025-review.md), [Linux prerequisite blocker](../agents/tank/eval-linux-probe.md), [benchmark guide](BENCHMARK.md).
- **Applies when:** evaluating generated code through a real runner whose transport, collector, checker and host capabilities have different trust and availability boundaries.

## [2026-11-01] Open repo-supplied files without following links or blocking

> **Tags:** #Security #CLI #Switch #Neo

### Context
Sprint 2 added a per-project version stamp, `agents/.bobp-version`, that every `bobp` subcommand reads before it runs. The design promised the check would never read stdin or block. All feature tests and the first UAT passed.

### Observation and Cause
Switch's phase security review found that a repository can ship the stamp as a symlink to `/dev/stdin`, or as a FIFO, and a plain `open().read()` then hangs every bobp command in that repo (reproduced: exit 124). Git stores symlinks, so a clone is enough. The happy-path tests could not see this because they only wrote regular files. Confirmed cause: the read trusted that the path was a regular file.

### Rule
When bobp reads a file whose location is fixed inside a project (stamps, config, markers), treat it as untrusted input: open it with `O_NOFOLLOW | O_NONBLOCK`, require a regular file with `fstat`, cap the bytes read, and treat anything else as "absent". Add a test for a symlink and a FIFO, guarded by an alarm so a regression fails instead of hanging the suite.

### Evidence and Scope
- **References:** `agents/switch/findings/2026-11-01-version-stamp-symlink-hang.md` (SEC-005), `bobp/tools/_version_check.py` `_read_stamp`, `tests/test_version_check.py`
- **Applies when:** any bobp code reads a file from a project directory that may have been cloned from elsewhere before the user has reviewed it.

## [2026-11-28] Avoid unanchored and adjacent quantifiers in regexes on untrusted files

> **Tags:** #Security #Regex #Switch #Neo

### Context
Sprint 4 replaced `bobp chat-merge` with `bobp merge` to parse and resolve conflicts across timestamped Markdown logs (`CHAT.md`, `LESSONS.md`, `DECISIONS.md`) inside potentially untrusted Git repositories. All functional tests and the 10 MiB bounded-read guard passed.

### Observation and Cause
Switch's Phase 1 security review measured two quadratic ReDoS bugs in `bobp/tools/merge.py` well within the 10 MiB cap: (1) `META_DATE_RE` (`:[ \t]*(?:\*\*)?[ \t]*`, SEC-008) collapsed into adjacent `[ \t]*[ \t]*` whenever `**` was absent (4.94s on 20k spaces); (2) `parse_blocks`'s unanchored `re.split(r"\n+(?:---\n+)?(?=...")` (SEC-009) retried `\n+` at every offset inside a blank-line run (9.61s on 20k newlines). Confirmed cause: Python's backtracking `re` engine exhibits $O(N^2)$ behavior whenever an optional group separates two identical character-class quantifiers or an unanchored `re.split` begins with a variable-length quantifier (`\n+`).

### Rule
When writing regexes that scan untrusted repository files (even with a size cap): fold trailing whitespace inside optional wrappers (`(?:\*\*[ \t]*)?` instead of `(?:\*\*)?[ \t]*`), anchor run-starting quantifiers with a negative lookbehind (`(?<!\n)\n+`), use `[ \t]` instead of `\s` on single-line patterns, and add an alarm-guarded regression test on a 50k-character mismatch input (such as `"a" + "\n" * 50_000 + "x"`).

### Evidence and Scope
- **References:** `bobp/tools/merge.py` (`META_DATE_RE`, `parse_blocks`), `tests/test_merge.py` (`test_meta_date_regex_is_linear_time_no_redos`)
- **Applies when:** adding or modifying any regex in `bobp` that runs over repository-supplied text or runs inside a Git hook/merge driver.

## 2026-11-28 — Never touch anything outside the project

Owner rule: bobp and agents working here change nothing outside the project directory (no home-folder or global tool configuration).

## [2026-12-17] Avoid built-in harness slash-command collisions when naming skills

> **Tags:** #Skills #ClaudeCode #UX #Oracle

### Context
Sprint 7 introduced a standalone cold-start recovery skill originally named `resume` (`/resume`) alongside `prep-clear` and `init` (`/init`).

### Observation and Cause
In Claude Code, `/resume` and `/init` are built-in harness slash commands that intercept user input before skill dispatch. Invoking `/resume` opened Claude Code's session picker instead of running the Bob Protocol skill. Confirmed cause: skill names collided with built-in CLI slash commands.

### Rule
Before naming a user-invoked skill, check built-in slash commands across supported harnesses (Claude Code, Codex, Gemini CLI) and choose collision-free names (for example `/bob-init`, `/pack`, and `/unpack`, keeping `*init`, `*prep-clear`, and `*resume` as legacy `*` aliases).

### Evidence and Scope
- **References:** `bobp/templates/agents/skills/bob-init/SKILL.md.txt`, `bobp/templates/agents/skills/pack/SKILL.md.txt`, `bobp/templates/agents/skills/unpack/SKILL.md.txt`, `tests/test_claude_compact_live.py`
- **Applies when:** adding or renaming any skill intended to be invoked as `/<skill-name>` across supported harnesses.

## [2026-12-17] Pair PreCompact exit 2 with a one-shot Stop hook so Claude auto-runs /pack

> **Tags:** #Hooks #ClaudeCode #Bobp #Neo

### Context
Sprint 7 implemented `bobp block-compact` as a Claude Code `PreCompact` hook to block auto-compaction and instruct Claude to run `/pack` → `/clear` → `/unpack`.

### Observation and Cause
Live E2E verification against the real `claude` CLI (`tests/test_claude_compact_live.py`) showed that `PreCompact:auto` exiting `2` blocks compaction (zero `compact_boundary`), but Claude Code does not surface `PreCompact` stderr to the model during an auto-compaction event, so Claude never ran `/pack` on its own. Confirmed cause: `PreCompact` stderr is surfaced on manual `/compact`, not injected as a model instruction on auto-compaction.

### Rule
When blocking `PreCompact:auto` in Claude Code, record a validated per-session one-shot pending marker (`session_id` validated, `0700` per-user temp dir, `O_NOFOLLOW`) using a bounded non-blocking stdin read, and pair it with a `Stop` hook (`bobp block-compact --on-stop`) that consumes the marker and emits `{"decision": "block", "reason": "..."}` on stdout—always checking `stop_hook_active` to clean up and exit `0` so the hook never loops.

### Evidence and Scope
- **References:** `bobp/tools/block_compact.py`, `.claude/settings.json`, `tests/test_claude_compact_live.py`
- **Applies when:** authoring Claude Code lifecycle hooks that require the model to run an automated recovery action after a blocked auto-event.

## [2026-12-18] Resolve external executables without searching CWD or relative PATH entries

> **Tags:** #Security #Windows #Portability #Switch #Neo

### Context
Windows+Linux portability work added runtime tool discovery (`bobp/tools/_tools.py`, `bobp/tools/doctor.py`) and cross-platform dependency audit execution (`tools/audit_gate.py`) for commands run inside user or cloned repositories.

### Observation and Cause
Security review (SEC-019 / CWE-427) flagged that raw `shutil.which` on Windows searches the current working directory before `PATH` and honors empty or relative `PATH` entries (such as `.`). Confirmed cause: resolving tools via `shutil.which` inside an untrusted repository checkout lets a repo-supplied binary (e.g., `git.exe`, `make.exe`, or `npm.cmd`) hijack execution.

### Rule
Never resolve external executables with raw `shutil.which` in project-facing CLI or audit tools. Use `bobp.tools._tools.safe_which` / `find_tool` (or `tools/audit_gate.py:resolve_tool`), which walks `PATH` (plus `PATHEXT` on Windows) directly, skips empty, `.`, relative, and resolved-CWD entries, and requires absolute paths—and mock `find_tool` rather than `shutil.which` in unit tests.

### Evidence and Scope
- **References:** `bobp/tools/_tools.py` (`safe_which`, `resolve`), `bobp/tools/doctor.py`, `tools/audit_gate.py` (`resolve_tool`), `tests/test_tools_config.py`, `tests/test_windows_portability.py`
- **Applies when:** adding or modifying any Python code that locates or executes external binaries (`git`, `make`, `uv`, `uvx`, `node`, `npm`, or package managers) from a project working directory on Windows or Linux.
