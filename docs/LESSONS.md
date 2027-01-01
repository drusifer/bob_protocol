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
Sprint 2 added a per-project version stamp, `agents/.bobp-version`, which commands read before running. Today the version lives in `agents/.bobp-inventory`. The design promised the check would never read stdin or block. All feature tests and the first UAT passed.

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

## [2026-12-20] Propagate integer return codes in CLI dispatchers and test via `cli.main()`

> **Tags:** #CLI #Testing #Trin #Neo

### Context
Sprint `INSPECT_EVAL` replaced `bobp persona-eval` with `bobp.eval`, whose `main()` returns integer exit codes (`0`, `1`, `2`) instead of calling `sys.exit(...)`. Unit tests in `tests/test_eval_cli.py` initially called `bobp.eval.main(args)` directly.

### Observation and Cause
Trin's Phase 1 UAT (`IEVAL-1.2`, defect `D1`) discovered that **every** `bobp eval` error (including `--allow-paid` refusal, bad flags, missing `bobp[evals]`, missing `--log-dir`, leading-dash Git ref, traversal, and symlink refusal) exited `0` on the real CLI. Confirmed cause: `bobp/cli.py:96-100` called `module.main()` and discarded its return value, always returning `0`, because older `bobp/tools/*.py` modules returned `None` and raised `SystemExit`.

### Rule
When registering a subcommand module in `bobp/cli.py`, capture `rc = module.main()` and return `rc if isinstance(rc, int) and not isinstance(rc, bool) else 0` so both `SystemExit`-based and `int`-returning modules preserve exit codes. Always include at least one test invoking `bobp.cli.main([...])` (or the real `bobp` subprocess) for exit codes `0`, `1`, and `2`, rather than calling only the submodule's `main()`.

### Evidence and Scope
- **References:** `bobp/cli.py:97-100`, `tests/test_eval_cli.py` (`test_bobp_cli_main_propagates_eval_exit_codes_0_1_2`), `agents/trin/IEVAL-1.2-uat.md` (`D1`)
- **Applies when:** adding or migrating any `bobp` CLI subcommand module or refactoring a command from `sys.exit()` to returning `int`.

## [2026-12-20] Pass `--inexact` to `uv sync` so core targets preserve optional extras

> **Tags:** #Build #DevOps #uv #Tank #Morpheus

### Context
Sprint `INSPECT_EVAL` moved `inspect-ai` into the optional extra `bobp[evals]` while keeping `Makefile` `install`, `test`, `test-q`, `build`, and `security-scan-python` scoped to `--extra dev` so core clones do not force optional packages.

### Observation and Cause
Running `bobp make test` silently uninstalled `inspect-ai` and its 77–78 transitive packages, causing the 6 `inspect_ai`-backed tests in `tests/test_eval_{workflow,cli}.py` to skip silently. Confirmed cause: in `uv 0.13.0`, `uv sync` defaults to **exact** sync (removing packages outside the named extras), whereas `uv run` defaults to **inexact** sync.

### Rule
When a project uses optional extras and `Makefile` targets share a base `install` target, invoke `uv sync --inexact --extra dev` (not bare `uv sync --extra dev`) so base targets preserve already-installed optional extras without forcing them on fresh clones. Check `-rs` skip counts in test output when optional-extra tests exist.

### Evidence and Scope
- **References:** `Makefile:168-169`, `docs/SDLC.md` §3 & §10, `agents/morpheus/IEVAL-2.1-review.md` (`M8`), `agents/tank/IEVAL-2.2-sdlc-check.md`
- **Applies when:** configuring `uv sync` in `Makefile` or CI alongside optional `[project.optional-dependencies]` extras.

## [2026-12-20] Verify optional-dependency wheels and `mockllm` behavior on the target runtime

> **Tags:** #Dependencies #Evaluation #Python315 #Tank #Morpheus

### Context
The retired implementation, documented in the [Sprint INSPECT_EVAL architecture](sprints/ARCH_INSPECT_EVAL.md), introduced unpinned optional `evals = ["inspect-ai"]` on Python `>=3.15,<4` and built 11 deterministic offline scenarios using `inspect-ai`'s `mockllm/model`.

### Observation and Cause
Two runtime checks proved critical: (1) on Python 3.15, Tank verified `uv lock` resolved `inspect-ai==0.3.298` across 89 packages with **0 sdist-only** entries (100% binary wheels); (2) in `inspect-ai 0.3.298`, `mockllm/model` still populates token counts even when `custom_outputs` returns `ModelOutput(..., usage=None)`. Consequently, `missing-usage` short-circuits `total_tokens = None` via `meta["missing_usage"]` in that implementation rather than exercising a genuinely absent `model_usage` dict from `mockllm`.

### Rule
Before committing to a new optional dependency on a bleeding-edge Python version (such as 3.15), run `uv lock` and verify wheel availability (0 unexpected sdist-only builds). When testing telemetry-absence paths against a library's built-in mock (`mockllm/model`), inspect what the mock actually emits and add a focused unit test exercising the real empty/missing input (e.g., `_tokens_from_usage({})` / `read_eval_report()`) instead of relying solely on a scenario metadata flag.

### Evidence and Scope
- **References:** `docs/SDLC.md` §4 & footer, `agents/tank/state.md` (`IEVAL-0.1`), `agents/morpheus/IEVAL-2.1-review.md` (`M1`)
- **Applies when:** adding unpinned optional packages on new Python minor releases or building offline test doubles around third-party evaluation libraries (`inspect-ai`).
