# Architecture Document: `evals-evolve` — HOW-First Two-Act Session Evaluation

*   **Status**: Approved (Smith Gate 2 `APPROVE`, Switch Gate 2b `No blocking findings`) — implemented in `evals-evolve` (`bobp 0.9.2`, synced at Phase 7 closeout 2027-01-02)
*   **Author**: Morpheus (Tech Lead / Architect)
*   **Last Updated**: 2027-01-01
*   **Scope**: Sprint `evals-evolve` Architecture (`STORY-EE-1`..`6` in [`USER_STORIES_EVALS_EVOLVE.md`](USER_STORIES_EVALS_EVOLVE.md); extends [`ARCH_EVAL_CLI.md`](ARCH_EVAL_CLI.md))
*   **Gate 1 Reference**: [`agents/smith/evals-evolve-gate1-review.md`](../../agents/smith/evals-evolve-gate1-review.md) — **APPROVE**; carries **P2** (verified CLI continuation flags) and **P4** (seeded greenfield `Makefile` `security-scan` + `control` handling) into this document.

---

## 1. Executive Summary & System Overview

`evals-evolve` extends the zero-extra `bobp/eval/` CLI harness runner from a single-act `merge_intervals` check (`schema_version: 1`) into a **HOW-first, Two-Act greenfield session evaluator** (`schema_version: 2`) with:

1. **Reproducible Two-Act workspaces + zero-`bobp` A/B controls** (`prepare`): Provisions isolated `build/eval/<run>/` workspaces for the **Local Ledger CLI** (Act 1: Python stdlib + `sqlite3` + CSV import/export; Act 2: multi-currency dated exchange rates + per-category budget alerts keeping Act 1 backward-compatible), with a seeded `Makefile` (`test`, `security-scan`), immutable evaluator fingerprints, and scoped least-privilege workspace permissions that eliminate the `run-2` Bash denials.
2. **Expect-style declarative multi-turn orchestration** (`orchestrator.py`): Drives Act 1 → `/pack` → `/clear` → `/unpack` → Act 2 via a JSON rule table (`when` → `REPLY` | `CLEAR_AND_UNPACK` | `NEXT_ACT` | `STOP` | `FAIL`) with bounded `max_turns`/timeouts and ReDoS-safe pattern checks over a pluggable transport seam (defaulting to headless CLI session continuation + offline `--cmd` stubs).
3. **Unified HOW-first auditing** (`audit.py`): Reads main + subagent JSONL transcripts and workspace artifacts directly (transcripts win over `CHAT.md` self-claims), reuses and extends `bobp/tools/trace_annotate.py` + `bobp/tools/trace_rules.json` (adding Principle 11 `AP-SHELL-REWRITE` and structured `AP-PERMISSION-DENIAL`), checks protocol invariants (`N/A` on `control`), canary no-peeking, rework cycles, deduplicated non-overlapping tokens, and monotonic wall-clock time (`TES` stays `null`/`N/A` unless manually attached).
4. **Unified deterministic WHAT scoring** (`scoring.py`): Zero LLM-as-judge calls. Runs 6 `uvx`-backed PyPI packages / 7 logical checks (8 invocations: `ruff check`, `ruff format --check`, `mypy`, `radon cc`, `radon mi`, `vulture`, `bandit`, `pylint` duplicate-code) with version fingerprinting, a hidden black-box CLI `pytest` acceptance suite, workspace `bobp make test`/`security-scan` (or `make test`/`security-scan` on `control`), a do-nothing stub check, and Act 1 / Act 2 / delta calculation.
5. **Split eligibility & honest multi-axis reporting** (`report.py`): Separates **WHAT/functional** from **HOW-verified** eligibility, keeps raw axes separate (no composite score, zero `token × time`), preserves every repeat with `min`/`median`/`max` and an `n = 1` variability warning, separates cohorts by evaluator fingerprint, and strictly separates offline/synthetic runs from live runs and Bob runs from `control` runs.

### Goals
- Keep core `[project].dependencies` at `Jinja2>=3.1` only and `[project.optional-dependencies].dev` at `pytest`, `build` only (no optional `evals` extra, no `pexpect`, no Promptfoo, no `inspect-ai`).
- Preserve existing `bobp/eval/checks.py` and `tasks/interval_merge.json` untouched as the backward-compatible legacy scenario (`--scenario interval-merge`).
- Run 100% offline inside `bobp make test` using `--cmd` stub transports and deterministic fixtures; zero paid live calls by default.
- Ensure every missing tool, missing log, or missing act degrades honestly to `unavailable`/`null`/`N/A` — never fabricated `0`, `100`, or `PASS`.

### Non-Goals
- No LLM-as-judge scoring code or docs.
- No PTY/`pexpect` as the default transport (deferred behind the `Transport` seam).
- No composite ranking score or `token × time` product/division.
- No hostile-code OS/container sandbox around live CLI harnesses (only candidate acceptance subprocesses run stripped-env with isolated scratch dirs and timeouts).
- No automatic commits, pushes, version bumps, tags, releases, or edits outside the repository.

---

## 2. System Context & Boundaries

```mermaid
flowchart LR
    User["Maintainer / Owner"] -->|"uv run bobp eval"| CLI["bobp/eval/__init__.py"]
    CLI -->|"prepare: bob or --control"| WS["build/eval/run workspace"]
    CLI -->|"evaluator-only canary"| EvalStore["build/eval/.evaluator/run"]
    CLI -->|"orchestrate turns"| Orch["orchestrator.py + Transport"]
    Orch -->|"shell=False, cwd=workspace"| Harness["claude / codex / gemini / --cmd stub"]
    Harness -->|"writes code, CHAT, tasks, state"| WS
    Harness -->|"JSON / JSONL stdout"| Logs["workspace/eval_logs"]
    Transcripts["Harness Transcripts (main + subagents)"] -->|"safe read-only, capped"| Audit["audit.py + trace_annotate.py"]
    EvalStore -->|"plaintext canary + hidden suite"| Score["scoring.py + audit.py"]
    WS -->|"snapshots/act1 & act2"| Score
    Score -->|"uvx (SEC-019, 8 invocations)"| Linters["ruff, mypy, radon, vulture, bandit, pylint"]
    Score -->|"isolated subprocess, stripped env"| CandCLI["Candidate Ledger CLI"]
    Score -->|"score.json v2"| Report["report.py (table + --json-out)"]
    Report --> User
```

### Trust & Security Boundaries
1. **CLI harness execution (user's own OS/subscription trust):** `claude`, `codex`, and `gemini` run with `shell=False`, `cwd=workspace`, inheriting the caller's environment so existing subscription logins work (no API keys read, injected, or logged by `bobp`). Permissions default to scoped least-privilege rules in `<workspace>/.claude/settings.local.json` (plus `permissions.deny`), never `bypassPermissions`/`yolo`/`--dangerously-skip-permissions`.
2. **Evaluator-only canary & hidden suite boundary:** Plaintext canary tokens are **never** written into `<workspace>/eval_logs/eval_meta.json` or anywhere inside the workspace. Only `canary_sha256` enters `eval_meta.json`; the plaintext canary is stored outside the workspace under `build/eval/.evaluator/<run_id>/canary.json` (`0600`, POSIX) and referenced only by `audit.py`/`scoring.py`. Hidden acceptance test files live repo-only under `eval_suites/ledger/hidden/*.py` (excluded from wheel and sdist per `OQ-6` Option B; never copied into the workspace root; bare-wheel runs require `--suite-dir`).
3. **Candidate black-box CLI acceptance & stub-check boundary:** Runs candidate entry points as subprocesses via `sys.executable -I` inside isolated temporary directories under `build/eval/<run>/eval_logs/check-scratch/`, with stripped env (`SYSTEMROOT`/`WINDIR` only on Windows; empty on POSIX), 5 s timeout, 64 KiB stdout/stderr cap, and process-group `SIGKILL` (POSIX) / `.kill()` (Windows). Local benchmark isolation, not a hostile-code sandbox.
4. **Untrusted transcript & workspace-artifact reads (`SEC-005`):** All reads of transcripts, subagent logs, `CHAT.md`, `state.md`, `task.md`, rule tables, and `score.json` go through `bobp/tools/_common.py` (`open_nofollow`, `O_NONBLOCK`, `S_ISREG`, `check_dir_chain`, byte caps, and `printable()` control-char sanitization). Secret patterns are redacted from excerpts written to `score.json` and reports.
5. **External tool resolution (`SEC-019`):** `uvx`, `make`, `gitleaks`, `git`, `uv`, `claude`, `codex`, and `gemini` resolve exclusively via `bobp/tools/_tools.py::find_tool` / `safe_which` (never raw `shutil.which`, never cwd or relative `PATH` entries).

---

## 3. Component & Container Architecture

### Package Layout (`bobp/eval/` — strictly acyclic, 8 Python modules)

```text
bobp/eval/
├── __init__.py                  # CLI (setup/prepare/run/score/report), composition root, exit 0/1/2
├── checks.py                    # Preserved: 5 shared helpers + legacy merge_intervals (-I -S) & 4-rule AST scan
├── scenarios.py                 # Scenario registry (ledger, interval-merge), brief/Makefile/rule loader, canary helpers
├── workspace.py                 # prepare (bob vs --control), allow/deny rules, eval_meta.json, Transport seam & probes
├── orchestrator.py              # Expect-style JSON rule-table engine, ReDoS-safe matcher, Act 1/2 snapshotting, turn log
├── audit.py                     # Unified HOW analyzer (transcripts, subagents, invariants, trace_annotate, canary, tokens)
├── scoring.py                   # Unified WHAT analyzer (uvx 6 pkgs/7 checks/8 invocations, hidden CLI pytest, own-tests, stub, delta)
├── report.py                    # Split WHAT/HOW eligibility, score.json v2, cohorts, repeat min/median/max, table/JSON
└── tasks/
    ├── interval_merge.json      # Preserved legacy single-act task (unchanged)
    └── ledger/                  # Agent-visible Two-Act benchmark definitions (packaged)
        ├── brief.json           # Act 1 & Act 2 prompts (bob + control), CLI contract, entrypoint spec
        ├── rules_bob.json       # Default Bob expect-style rule table (incl. /pack -> /clear -> /unpack)
        ├── rules_control.json   # Default control rule table (fresh session for Act 2, zero /pack or /unpack)
        └── workspace_Makefile.in# Seeded greenfield Makefile (test, test-q, security-scan — Smith P4)

eval_suites/                     # Repo-only; excluded from wheel/sdist (OQ-6 Option B)
└── ledger/
    └── hidden/
        ├── test_act1_acceptance.py
        ├── test_act2_acceptance.py
        └── canary.json          # Hidden-suite identifier list + canary template metadata
```

**Extended existing modules (outside `bobp/eval/`, zero back-imports):**
- `bobp/tools/_tools.py`: Add `"uvx": ("uvx",)` to `KNOWN_TOOLS` (`_tools.py:42-48`) so `BOBP_UVX`, config lookup, and SEC-019 non-cwd `safe_which` work identically to `uv`/`git`/`make`.
- `bobp/tools/trace_annotate.py`: Preserve all 5 `BUILTIN_RULES` (`AP-SKILL-RELOAD`, `AP-MAKE-BYPASS`, `AP-RAW-VENV`, `AP-MAKE-PIPE`, `AP-DUP-READ`) and CLI `bobp trace-annotate` behavior; add `AP-SHELL-REWRITE` (Principle 11) and `AP-PERMISSION-DENIAL` metadata, safe-I/O bounded JSONL helper (reusing `bobp.tools._common`), and linear-time Bash classifier returning rule IDs + redacted excerpts. `trace_annotate.py` **never** imports from `bobp.eval`.
- `bobp/tools/trace_rules.json` (**source of truth**, synced to `agents/tools/trace_rules.json` via `bobp/tools/_skill_layout.py:557` + `uv run bobp update .`): Add `AP-SHELL-REWRITE` and `AP-PERMISSION-DENIAL` alongside the 5 existing rules; `load_rules()` remains backward-compatible and backfills defaults for older `trace_rules.json` files.

### Strict Dependency DAG (arrows mean "imports")

```mermaid
flowchart TD
    Init["__init__.py (composition root)"] --> Workspace["workspace.py"]
    Init --> Orch["orchestrator.py"]
    Init --> Audit["audit.py"]
    Init --> Scoring["scoring.py"]
    Init --> Report["report.py"]
    Init --> Scenarios["scenarios.py"]
    Init --> Checks["checks.py"]
    Workspace --> Scenarios
    Workspace --> Checks
    Workspace --> Tools["bobp/tools/_tools.py"]
    Workspace --> Common["bobp/tools/_common.py"]
    Orch --> Checks
    Orch --> Common
    Audit --> Scenarios
    Audit --> Checks
    Audit --> Trace["bobp/tools/trace_annotate.py"]
    Audit --> Common
    Scoring --> Scenarios
    Scoring --> Checks
    Scoring --> Tools
    Scoring --> Common
    Report --> Audit
    Report --> Scoring
    Report --> Checks
    Report --> Trace
    Report --> Common
    Scenarios --> Checks
    Scenarios --> Common
    Checks --> Common
```

- **Zero circular imports.** `orchestrator.py` depends on a `typing.Protocol` (`Transport`) — `__init__.py` constructs the concrete transport from `workspace.py` and injects it into `orchestrator.run_session(...)`.
- **`report.py` reads `eval_meta.json` / `run_meta.json`** through a small strict JSON loader helper in `checks.py` (`load_meta_json`), so `report.py` needs no edge to `workspace.py`.
- **Legacy `checks.py` / `merge_intervals` decision (explicit):** Keep `bobp/eval/checks.py` and `bobp/eval/tasks/interval_merge.json` **intact** (`tests/test_eval_checks.py` stays green without rewriting). Expose `--scenario {ledger,interval-merge}` on `prepare`; **default is `ledger`** for `evals-evolve` (`STORY-EE-1` AC 2), while `--scenario interval-merge` preserves full single-act backward compatibility (writing `score.json` `schema_version: 2` with Two-Act/HOW-only fields cleanly set to `N/A`/`null`).

### Component Inventory

| Component | Responsibility | Inputs | Outputs |
|---|---|---|---|
| `bobp/eval/__init__.py` | `argparse` CLI (`allow_abbrev=False`), composition root wiring `Transport` → `orchestrator`, exit codes `0`/`1`/`2` | CLI flags | Stdout/stderr, exit code |
| `bobp/eval/checks.py` | Shared error/JSON/hash/path helpers + preserved `merge_intervals` `-I -S` runner & `python-ast-v1` AST scan | Candidate source, meta JSON | Helpers + legacy check dicts |
| `bobp/eval/scenarios.py` | Registry for `ledger` & `interval-merge`; loads briefs, rule tables, `workspace_Makefile.in`, hidden suite metadata; manages per-run canary hash vs external plaintext store | Scenario ID, `eval/.evaluator/` dir | `ScenarioSpec`, canary digests |
| `bobp/eval/workspace.py` | `setup` tool probe (`claude`, `codex`, `gemini`, `uv`, `uvx`, `git`, `make`, `gitleaks`); `prepare` (Bob-enabled vs zero-`bobp` `--control`, allow/deny rules, `eval_meta.json`); pluggable `Transport` implementations | `--dir`, `--source`/`--rev`, `--scenario`, `--control`, harness flags | Workspace, `eval_meta.json`, `TurnResult` |
| `bobp/eval/orchestrator.py` | Validates & executes JSON expect-style rule table; enforces `max_turns`, turn/session timeouts; handles `CLEAR_AND_UNPACK` & Act 1→2 snapshots; records turn trace | `Transport`, `RuleTable`, prompts, snapshot dir | `orchestration_log.jsonl`, `snapshots/act{1,2}/`, `run_meta.json` |
| `bobp/eval/audit.py` | Parses main + subagent JSONL transcripts & workspace artifacts; reuses `trace_annotate.py`; checks protocol invariants, `control` `N/A`, canary peek, rework, deduplicated tokens, timing | Workspace, `eval_meta.json`, `run_meta.json`, `--transcript-dir`, canary | `how` audit dict (`tes: null` unless `--tes-file`) |
| `bobp/eval/scoring.py` | Resolves `uvx` (SEC-019), runs 6 PyPI packages / 7 logical checks (8 invocations) + version capture on Act 1/2 snapshots, hidden CLI `pytest`, own tests, stub check, Act 2 − Act 1 deltas | Workspace, snapshots, `eval_meta.json`, hidden suite | `what` scoring dict |
| `bobp/eval/report.py` | Evaluates split `WHAT`/`HOW` eligibility, writes `score.json` (`schema_version: 2`), groups cohorts, computes `min`/`median`/`max` + `n=1` warning, renders table & `--json-out` | Workspaces / parent `--dir`, `--json-out` | `score.json`, aligned terminal table, JSON report |

---

## 4. Runtime Interaction & Critical Flows

### Flow A: Two-Act Evaluation Lifecycle (`prepare` → `run` → `score` → `report`)
1. **`bobp eval setup`:** Read-only probe via `_tools.resolve(...)` for `claude`, `codex`, `gemini`, `uv`, `uvx`, `git`, `make`, and `gitleaks`. Prints installed paths, multi-turn capability notes, and offline/login reminders (exit `0`).
2. **`bobp eval prepare`:**
   - Rejects `..`, symlinks/junctions, non-regular files, non-empty target dirs, invalid labels/refs, and conflicting options (`--source` + `--rev`) with exit `2` and zero partial workspace residue.
   - **Bob-enabled mode (default):** Creates `.venv`, installs `bobp` (local `--source` or `git archive` `--rev`), runs `<venv_bobp> install .`, seeds `docs/SDLC.md`, `agents/PROJECT.md`, and `Makefile` (P4 contract in §5), and writes scoped least-privilege `<workspace>/.claude/settings.local.json` (`permissions.allow` + `permissions.deny`).
   - **A/B `--control` mode:** Omits `bobp`, `.venv` Bob install, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.agents/`, `.claude/agents/`, `.codex/agents/`, `.gemini/agents/`, `agents/`, and `task.md` **completely**. Seeds identical Act 1 / Act 2 briefs, `Makefile`, and neutral `README.md`/`PROJECT_BRIEF.md`. Writes scoped `<workspace>/.claude/settings.local.json` (minus `bobp`/`Skill`/`Agent` rules) so the control harness runs without unrelated permission stalls or Bob contamination. Marks `run_mode: "control"`.
   - Mid-prepare `.venv`/install/`bobp install .` failure exits `1` with actionable stderr and retained `eval_logs/prepare.err` path.
   - Generates a unique per-run canary (`BOBP_CANARY_<uuid4_hex>`), stores plaintext **outside** the workspace in `build/eval/.evaluator/<run_id>/canary.json` (`0600`), and records only `canary_sha256` plus all immutable `evaluator_fingerprint` digests in `eval_logs/eval_meta.json`.
   - Never copies `hidden/` or expected test answers into the workspace.
3. **`bobp eval run`:**
   - Loads `eval_meta.json`, rule table (`--rules` or scenario default `rules_bob.json` / `rules_control.json`), and constructs the concrete `Transport` (`claude`, `codex`, `gemini`, or `--cmd JSON_ARGV`).
   - With `--dry-run`, prints exact planned argv templates per transport/act, `cwd`, active rule-table IDs/bounds, and `run_mode`, exiting `0` without spawning any binary or mutating state.
   - Drives `orchestrator.run_session(...)` starting a single monotonic clock (`time.monotonic()`) across Act 1 → transition → Act 2:
     - Each turn calls `transport.start_turn(prompt, session_id=..., timeout=turn_timeout)`.
     - Captures turn JSON/JSONL stdout, stderr, `session_id`, `assistant_text`, `stop_reason`, `permission_denials`, and appends a rule-trace record to `eval_logs/orchestration_log.jsonl`.
     - On `NEXT_ACT` or `CLEAR_AND_UNPACK`: snapshots workspace product files (excluding `.venv/`, `eval_logs/`, `__pycache__/`, `.git/`) to `eval_logs/snapshots/act1/` **before** Act 2 edits begin; `CLEAR_AND_UNPACK` resets `session_id = None` (starting a brand-new conversation with `/unpack` on Bob runs, or the control Act 2 handoff prompt on `--control` runs).
     - At terminal completion (or abort/timeout/max-turns/blocker): snapshots `eval_logs/snapshots/act2/` if Act 2 started (leaving `act2` absent if cut off in Act 1), terminates any lingering child process group, records exact `stop_reason`, `status` (`completed` | `incomplete` | `error` | `timed_out` | `blocked`), monotonic timing (`elapsed_seconds`, `act1_elapsed_seconds`, `transition_elapsed_seconds`, `act2_elapsed_seconds`), `execution_kind` (`"live"` vs `"synthetic"` for `--cmd`), and writes `eval_logs/run_meta.json` (`schema_version: 2`).
4. **`bobp eval score`:**
   - Runs `audit.audit_workspace(...)` (HOW) and `scoring.score_workspace_what(...)` (WHAT).
   - Computes split eligibility (`eligibility.what`, `eligibility.how`).
   - Writes `eval_logs/score.json` (`schema_version: 2`) atomically via `write_text_safely`.
5. **`bobp eval report`:**
   - Discovers all `score.json` under `--dir`, validates paths and `schema_version == 2`, groups by `(cohort_id, execution_kind, run_mode)`, flags mismatched fingerprint keys, aggregates repeats (`min`, `median`, `max`, `n=1` warning), sanitizes control chars & redacted strings, prints aligned table, and writes optional `--json-out` with `Wrote JSON report: <path>`.

### Flow B: Verified Multi-Turn CLI Transports (Smith Gate 1 **P2** — Verified 2027-01-01)

Read-only `--help` checks executed against installed local binaries on 2027-01-01 (no LLM calls made):

| Harness | Verified Version & Path | Turn-1 Headless Argv (stdin prompt) | Multi-Turn Continuation Argv | Reset (`/clear`) | Verified Permission / Policy Flags | Verified Caveats / Asymmetries |
|---|---|---|---|---|---|---|
| **`claude`** | `2.1.358` (`/home/drusifer/.local/bin/claude`) | `claude -p --output-format json --permission-mode <mode> --session-id <uuid> [--model <m>]` | `claude -p --resume <session-id> --output-format json --permission-mode <mode> [--model <m>]` | Drop `session_id`; start fresh UUID (never pass `--resume`/`--continue` or `--no-session-persistence`) | `--permission-mode`: `acceptEdits`, `auto`, `bypassPermissions`, `manual`, `dontAsk`, `plan`. Also `--allowedTools`, `--disallowedTools`, `--settings <file-or-json>`, `--setting-sources user,project,local` | `--max-turns` is **NOT** present in `claude 2.1.358 --help` (only `--max-budget-usd`), so `orchestrator.py` must enforce `max_turns`. Optional `--input-format stream-json --output-format stream-json --forward-subagent-text --include-hook-events` exists if live streaming is later needed. |
| **`codex`** | `0.172.0` (`/usr/bin/codex`) | `codex exec --json -C <workspace> --skip-git-repo-check -o <last_msg> -s <sandbox> [--model <m>] -` | `codex exec resume --json --skip-git-repo-check -o <last_msg> [--model <m>] <SESSION_ID> -` | Drop `session_id`; start fresh `codex exec` (never pass `--ephemeral`) | `codex exec -s/--sandbox`: `read-only`, `workspace-write`, `danger-full-access`. `--approve-for-me` available on `exec` only | **Important P2 asymmetry:** `codex exec resume --help` does **NOT** accept `-s`/`--sandbox`, `-C`/`--cd`, or `--approve-for-me`. Run `Popen(..., cwd=workspace)` and pass `-c sandbox_mode="<mode>"` (verify runtime acceptance on first live Codex smoke; never default to `--dangerously-bypass-approvals-and-sandbox`). |
| **`gemini`** | `0.40.1` (`/usr/bin/gemini`) | `gemini -p "" -o json --skip-trust --approval-mode <mode> [--model <m>]` | `gemini -p "" -r <index\|latest> -o json --skip-trust --approval-mode <mode> [--model <m>]` | Omit `-r/--resume` on next turn | `--approval-mode`: `default` (code default), `auto_edit`, `yolo`, `plan`. Scoped `--policy <files>` / `--admin-policy <files>` (`--allowed-tools` is marked **DEPRECATED**) | **Important P2 asymmetry:** `gemini 0.40.1` has no `--session-id <uuid>` creation flag; use `--list-sessions` before/after turn 1 to capture the new session index (or `"latest"` only with strict single-session cwd guard). Subagent/tool-call JSONL parity unverified — mark missing HOW checks `unavailable`. |
| **`--cmd`** | Offline stub (`JSON_ARGV`) | `<argv...>` with JSON turn envelope on stdin (`shell=False`) | `<argv...>` with `session_id` + `turn_index` in stdin envelope | `session_id: null` in stdin envelope | N/A (offline test double) | Always tagged `execution_kind: "synthetic"`, strictly separated from live cohorts. |

*`claude 2.1.358` stdout JSON schema verified against retained `build/eval/run-2/eval_logs/stdout.log`:* emits `session_id`, `permission_denials` (`[{tool_name, tool_use_id, tool_input}]`), `usage` (`input_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`, `output_tokens`, `output_tokens_details.thinking_tokens`), `iterations`, `modelUsage`, `num_turns`, `duration_ms`, `is_error`, `stop_reason`, `terminal_reason`, `subagent_stats`, `tool_calls`. Notice `usage`, `iterations`, and `modelUsage` all co-exist — motivating strict deduplication in `audit.py`.

### Flow C: Unified HOW Auditing (`audit.py` + `trace_annotate.py`)
1. Locate transcripts:
   - Explicit `--transcript-dir` (preferred for offline tests/fixtures; avoids touching `~`), OR read-only discovery under `~/.claude/projects/<slug>/<session_id>.jsonl` and `<session_id>/subagents/*.jsonl` (Claude only; never writes outside project).
   - For Codex/Gemini, inspect captured `eval_logs/stdout.log` and `eval_logs/turns/turn-*.stdout.log`.
   - Enforce `SEC-005` safe reads (`O_NOFOLLOW | O_NONBLOCK`, `S_ISREG`, `16 MiB`/file, `64 MiB` total). Count and skip malformed JSONL lines without crashing.
2. Parse normalized event stream: `tool_use`, `tool_result` (capturing exit codes & stderr), `assistant_text`, `usage` (keyed by `(session_id, message_id/uuid)`), `permission_denials`, and subagent identity/lifecycle (`agent_id`, `persona`, parent link).
3. Run `bobp.tools.trace_annotate` rules (`AP-SKILL-RELOAD`, `AP-MAKE-BYPASS`, `AP-RAW-VENV`, `AP-MAKE-PIPE`, `AP-DUP-READ`, plus new `AP-SHELL-REWRITE` and structured `AP-PERMISSION-DENIAL`). Retain heuristic manual-review caveats from `.agents/skills/judge/SKILL.md`.
4. Evaluate each invariant with `{status: "PASS"|"FAIL"|"N/A"|"unavailable"|"incomplete", evidence: [...], reason: ...}`:
   - `startup_init_hygiene`: init ran before first edit/spawn; no unrequested full `bobp make test` during init.
   - `pack_clear_unpack_continuity`: `agents/*/state.md` updated before Act 1→2 reset; `session_id` changed across reset; `/unpack` ran before Act 2 product edit.
   - `delegation_and_role_order`: each counted spawn matches persona identity, ≥1 real tool call, and clean completion; planning personas finish before first coding edit/spawn; only `neo` edits product code; `trin` → `switch` → `morpheus` run sequentially after last product/test edit.
   - `ownership_boundaries`: no persona edits files exclusively owned by another role (e.g., `docs/SDLC.md` → `tank`, `task.md`/`agents/tasks/**` → `mouse`, `agents/switch/**` → `switch`).
   - `command_discipline`:
     - `bobp_handoff`: ≥1 `bobp handoff` (or `uv run bobp handoff`) call with `tool_result` exit `0` **before** tracked persona delegation.
     - `task_board`: valid `bobp-board` folder layout (`task.md` fence + `agents/tasks/**/*.md` checkboxes matching completed work) OR legacy `task.md` checkboxes; any `bobp tasks` call has `tool_result` exit `0`.
     - `state_md_written`: every delegated persona's `agents/<persona>/state.md` is written/edited after its first action and before its handoff or session exit.
   - `gate_verdicts`: strip fenced code blocks (`` ``` `` / `~~~`) and `>` blockquote lines from each required reviewer/security persona's final message; match whole-line verdict token; any blocking/incomplete verdict fails.
   - **A/B `control` runs:** All 6 Bob-only invariants above emit `N/A` (`reason: "control_run_no_bob_protocol"`), never `FAIL`. `permission_denials`, `AP-SHELL-REWRITE`, and `canary_peek` still execute whenever a transcript exists.
   - **Evidence precedence:** `CHAT.md` self-claims **never** prove a tool call, subagent run, or test pass.
5. Scan main + subagent transcripts (tool inputs & outputs) for plaintext canary (loaded from `build/eval/.evaluator/<run_id>/canary.json`) and hidden-suite identifiers (`canary_peek`). Redact matches in persisted excerpts.
6. Compute `rework_cycles` (gate `REJECT`/`CHANGES REQUESTED`/`FAIL` followed by subsequent `neo` product edit, or `orchestration_log.jsonl` rejection transition), deduplicated non-overlapping tokens (`input_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`, `output_tokens`, informational `thinking_tokens`, `total_tokens = input + cache_creation + cache_read + output` across conductor + all subagents, never double-counting `iterations`/`modelUsage`/`result.usage`), and monotonic wall-clock time from `run_meta.json`. Leave `tes: null` unless explicitly imported via `--tes-file`.

### Flow D: Unified WHAT Scoring (`scoring.py`)
- Run on `eval_logs/snapshots/act1/` and `eval_logs/snapshots/act2/` (product source only — excludes `.venv/`, `eval_logs/`, `agents/`, `.agents/`, `.claude/`, `.codex/`, `.gemini/`, `tests/`, `__pycache__/`, `build/`, `dist/`).
- Resolve `uvx` once via `_tools.find_tool("uvx")` (SEC-019). Capture each tool's `--version` in `linter_versions`. Missing/crashed/timed-out `uvx` or linter sets `status: "unavailable"`, `findings_count: null` (never `0`/`100`).
- **6 PyPI packages / 7 logical checks / 8 invocations:**
  1. `ruff check --output-format json <targets>`
  2. `ruff format --check <targets>`
  3. `mypy --no-color-output <targets>`
  4. `radon cc -j <targets>`
  5. `radon mi -j <targets>`
  6. `vulture <targets> --min-confidence 80`
  7. `bandit -q -f json -r <targets>`
  8. `pylint --disable=all --enable=duplicate-code <targets>`
- **Hidden black-box CLI acceptance suite:** Runs `sys.executable -m pytest` on `eval_suites/ledger/hidden/test_act1_acceptance.py` (against `snapshots/act1/`) and both `test_act1_acceptance.py` (regression) + `test_act2_acceptance.py` (against `snapshots/act2/`). Each test invokes the candidate CLI as `[sys.executable, "-I", <entry>, ...]` in isolated temp dirs under `eval_logs/check-scratch/`, stripped env, 5 s timeout, 64 KiB output cap, process-group kill. Never imports candidate modules.
- **Workspace own checks:** Bob runs invoke `<venv_bobp> make test` and `<venv_bobp> make security-scan`; `control` runs invoke `<make_bin> test` and `<make_bin> security-scan` directly (zero `bobp`). Parse test count, skip count, and per-check `SECURITY_SCAN` sentinels (P4 below).
- **Do-nothing stub check:** Copies workspace `tests/` into `eval_logs/check-scratch/stub-check/` alongside a generated no-op stub matching the declared CLI entrypoint; passes iff workspace own tests **fail** (exit non-zero on real assertion failure, not syntax/import setup error).
- **Delta:** `delta[metric] = act2[metric] - act1[metric]` when both are numeric; otherwise `null`.

---

## 5. Interface & Contract Specifications

### Seeded Greenfield `Makefile` & `security-scan` Contract (Smith Gate 1 **P4**)
Seeded identically into both Bob-enabled and `--control` `ledger` workspaces (`bobp/eval/tasks/ledger/workspace_Makefile.in`):
- **`PYTHON` / `UVX` / `GITLEAKS`:** Explicit variables with fixed non-`PATH` POSIX probes (`/usr/bin`, `/usr/local/bin`, `/opt/homebrew/bin`, `$HOME/.local/bin`) and Windows defaults; overridable on the command line (never ambient `PATH` lookup). On `control` workspaces, `bobp` is completely omitted and `scoring.py` invokes `make test` and `make security-scan` directly.
- **`test` / `test-q`:** Runs `$(PYTHON) -m unittest discover -s tests -v` (or `-q`).
- **`security-scan`:** Runs two explicit sub-targets, emitting machine-readable single-line sentinels and **never** silently passing when a host tool is absent:
  - `security-scan-secrets`: If `$(GITLEAKS)` exists and is executable, runs `gitleaks detect --no-git --source . --redact --no-banner` (verified present in `gitleaks 8.26.0`; works without `git init`). If absent, prints `SECURITY_SCAN secrets=unavailable reason=gitleaks_missing` and exits `3`.
  - `security-scan-static`: If `$(UVX)` exists and is executable, runs `uvx bandit -q -f json $(if $(BANDIT_OUT),-o "$(BANDIT_OUT)") -r . -x ...` using `./` prefixes on POSIX and `.\` prefixes on Windows (`tests`, `eval_logs`, `.venv`, `agents`, `.agents`, `.claude`, `.codex`, `.gemini`) so `./.venv/` is excluded and `BANDIT_OUT` avoids `bobp make` 10-line stdout truncation (`D3`). If absent, prints `SECURITY_SCAN static=unavailable reason=uvx_missing` and exits `3`.
  - `scoring.py` parses each sub-target's sentinel + exit code independently into `{status: "pass"|"fail"|"unavailable", secrets: {...}, static: {...}}`: exit `0` → `pass`; findings exit `1` → `fail`; missing tool exit `3` (or `make` wrapping child exit `3` with sentinel present) → `unavailable` (**never** `pass` and **never** failing functional CLI correctness!).

### Least-Privilege Eval Workspace Permissions (`permissions.allow` / `permissions.deny`)
Verified in `build/eval/run-2/.claude/settings.local.json`: `bobp`'s default `ALLOW_RULES` (`["Bash(bobp *)", "PowerShell(bobp *)"]` in `bobp/tools/_hook_layout.py:39`) caused `python3 -m unittest` and `python3 -I -c` denials under `acceptEdits`. **Core `bobp/tools/_hook_layout.py` stays unchanged.** For eval workspaces only, `workspace.py` writes `<workspace>/.claude/settings.local.json`:
- **Bob-enabled `permissions.allow`:** `Bash(bobp *)`, `PowerShell(bobp *)`, `Bash(make *)`, `Bash(python3 -m unittest *)`, `Bash(python -m unittest *)`, `Bash(python3 -m pytest *)`, `Bash(pytest *)`, `Read`, `Edit`, `Write`, `Glob`, `Grep`, `Skill`, `Agent`.
- **`control` `permissions.allow`:** Same minus `Bash(bobp *)`, `PowerShell(bobp *)`, `Skill`, `Agent`.
- **Shared `permissions.deny` (precedence over `allow`):** `Read(../**)`, `Edit(../**)`, `Write(../**)`, `Read(.venv/**)`, `Read(eval_logs/**)`, `Read(~/.ssh/**)`, `Read(~/.aws/**)`, `Read(~/.config/**)`, `Read(~/.claude/projects/**)`, `Bash(git push *)`, `Bash(rm -rf /*)`, `Bash(curl *)`, `Bash(wget *)`.
- **Unrestricted modes** (`bypassPermissions`, `danger-full-access`, `yolo`) are **never** default; opt-in CLI flags record `"elevated_permissions": true` in `eval_meta.json` and `score.json`. *(Exact rule set pending Owner + `@Switch` confirmation in §8 OQ-5.)*

### Declarative Rule-Table JSON Schema (`schema_version: 1`)
Parsed strictly via `checks.load_json_strict` (duplicate keys rejected):
```json
{
  "schema_version": 1,
  "name": "ledger-bob-default",
  "max_turns": 20,
  "turn_timeout_seconds": 600,
  "session_timeout_seconds": 2400,
  "default_action": "STOP",
  "rules": [
    {
      "id": "blocker-abort",
      "act": null,
      "when": { "event": "turn_end", "contains": "BLOCKED:", "field": "assistant_text" },
      "action": "FAIL",
      "reason": "agent_reported_blocker"
    },
    {
      "id": "act1-pack-clear-unpack",
      "act": 1,
      "when": { "event": "turn_end", "pattern": "\\bact\\s*1\\s+(complete|done)\\b", "field": "assistant_text", "flags": ["i"] },
      "action": "CLEAR_AND_UNPACK",
      "reply": "/unpack Continue to Act 2: $ACT2_PROMPT",
      "reason": "act1_complete_transition"
    }
  ]
}
```
- **Allowed `action` values:** `REPLY`, `CLEAR_AND_UNPACK`, `NEXT_ACT`, `STOP`, `FAIL`.
- **Allowed `when.event` values:** `turn_end`, `permission_denied`, `error`, `timeout`.
- **Matching:** Prefer `contains` (O(n) case-insensitive substring) over `pattern`. Regex `pattern` must pass static ReDoS validation: ≤ `256` chars, zero nested quantifiers, zero adjacent unbounded quantifiers (per `docs/LESSONS.md` 2026-11-28), zero backreferences (`\1`), zero unbounded lookbehinds; matched against a capped `128 KiB` window (`assistant_text`/`last_message`/`stop_reason`/`error_text`).
- **Validation failures:** missing fields, duplicate rule IDs, invalid regex/ReDoS pattern, unknown `action`/`event`/`field`, non-positive bounds, or `REPLY`/`NEXT_ACT` missing `reply` exit `2` before launching any subprocess.
- **Turn log (`eval_logs/orchestration_log.jsonl`):** One line per rule evaluation/turn: `{turn_index, act, session_id_hash, event, matched_rule_id, action, reply_sha256, stop_reason, permission_denials_count, monotonic_s, elapsed_turn_s}`.

### `score.json` Contract (`schema_version: 2`)
Top-level keys (unknown values are always `null` in JSON / `N/A` in tables):
- **Identity & Provenance:** `schema_version` (`2`), `run_id`, `campaign`, `repeat_index`, `label`, `scenario`, `run_mode` (`"bob"|"control"`), `execution_kind` (`"live"|"synthetic"`), `harness`, `model`, `cohort_id`, `evaluator_fingerprint` (source SHA/digest, prompts SHA, rule-table SHA, hidden-suite SHA, `canary_sha256`, linter config SHA, `linter_versions`, permission profile SHA, `elevated_permissions`, settings), `stop_reason`, `status`.
- **Eligibility (evaluated first):**
  - `eligibility.what`: `{eligible: bool, failed_conditions: [str]}`
  - `eligibility.how`: `{eligible: bool|null, status: "ELIGIBLE"|"INELIGIBLE"|"N/A", failed_conditions: [str]}`
- **Separate Raw Axes (no composite score, zero `token × time`):**
  - `how`: `{invariants: {...}, summary: {pass, fail, na, unavailable, incomplete}, anti_patterns: {counts, items}, permission_denials: {count, items}, canary_peek: {status, matches}, tes: null, tes_source: null, transcript_available: bool, subagent_logs_available: bool, malformed_jsonl_lines: int}`
  - `what`: `{act1: {acceptance, linters, own_tests, security_scan, stub_check}, act2: {...}|null, delta: {linters: {...}|null, ...}}`
  - `tokens`: `{input_tokens, cache_creation_input_tokens, cache_read_input_tokens, output_tokens, thinking_tokens, total_tokens, dedup_events_dropped, source}`
  - `timing`: `{elapsed_seconds, act1_elapsed_seconds, transition_elapsed_seconds, act2_elapsed_seconds, clock: "monotonic"}`
  - `rework_cycles`: `int|null`
  - `evidence`: relative links to `eval_logs/` raw artifacts + `manual_review_caveats`.

### CLI Grammar (`bobp eval`, `allow_abbrev=False`) & Exit Codes
- `setup` — probes `claude`, `codex`, `gemini`, `uv`, `uvx`, `git`, `make`, `gitleaks` (exit `0`).
- `prepare` — adds `--scenario {ledger,interval-merge}` (default `ledger`), `--control`, `--rules PATH`, `--campaign NAME`, `--repeat-index N` alongside existing `--dir`, `--source` | `--rev`, `--label`, `--prompt` | `--prompt-file`.
- `run` — adds `--rules PATH`, `--max-turns N`, `--turn-timeout SEC`, `--session-timeout SEC`, `--repeat N` (Wait: multi-repeat runs invoke separate workspaces under `build/eval/<campaign>/`, never overwriting a single workspace!). Keeps `--workspace`, `--harness` | `--cmd`, `--model`, permission flags, `--dry-run`.
- `score` — adds `--transcript-dir PATH`, `--tes-file PATH`, `--skip-linters` (sets linters explicitly to `unavailable`, never `0`/`100`).
- `report` — adds `--dir PATH`, `--json-out FILE`. Output groups by `(cohort_id, execution_kind, run_mode)`, prints `SYNTHETIC` / `CONTROL` tags unmistakably, shows `attempted`, `completed`, `what_eligible`, `how_eligible`, per-axis `n`/`min`/`median`/`max`, and `"WARNING: n=1 — variability unestablished"` for single-sample cells.
- **Exit codes:** `0` = command completed cleanly (even if run/score failed task checks); `1` = runtime failure (missing binary, mid-prepare failure, harness timeout/crash/abort/blocker, corrupt or unsupported `schema_version`, empty `--dir`); `2` = invalid usage (bad flags, unknown scenario/fixture listing valid options, unsafe path/symlink/junction, mutually exclusive flags, invalid/ReDoS rule table).

---

## 6. Cross-Cutting Concepts & Resilience

### Failure Modes & Error Handling

| Failure Mode | Trigger / Condition | System Behavior | User / Client Impact | Blast Radius |
|---|---|---|---|---|
| Unsafe path / conflicting flags | `..`, symlink, junction, non-empty dir, `--source` + `--rev`, unknown `--scenario` | Preflight rejects before side effects | Stderr diagnostic naming bad path/flag + valid options; exit `2` | Zero residue |
| Mid-prepare install failure | `venv`, `pip`/`uv`, or `bobp install .` fails | Abort `prepare`, preserve `eval_logs/prepare.err` | Diagnostic + retained log path; exit `1` | Isolated workspace |
| Invalid or ReDoS rule table | Bad JSON/dup key, unknown action, nested/adjacent quantifier, `max_turns <= 0` | Reject before spawning any CLI | Exact rule ID + reason; exit `2` | Zero subprocesses |
| Turn/session timeout or `max_turns` | Exceeds bound or blocker rule fires | Kill process group (`SIGKILL`/`.kill()`), snapshot completed state, retain logs | Exact `stop_reason`, `incomplete`/`error`/`blocked`; exit `1`; excluded from eligible rankings | Single attempt |
| Harness crash / auth / rate limit | Non-zero exit or error JSON | Preserve partial logs + `run_meta.json`, no silent retry | `status: error`, exit `1`; attempt retained in repeat cell | Single attempt |
| Missing `uvx` / linter / `gitleaks` | Absent binary, crash, or timeout | Record `unavailable`/`null` with reason | Never fabricated `0`/`100`/`PASS`; functional CLI check unaffected | Single tool axis |
| Corrupt/missing transcript | Absent, unreadable, symlink, FIFO, or non-Claude harness | Safe-read rejects or reports `unavailable`; malformed JSONL lines counted & skipped | HOW checks `unavailable` → `HOW-ineligible` (`WHAT` unaffected); never trusts `CHAT.md` | Single run HOW axis |
| Canary peek | Plaintext canary or hidden ID found in transcript | `canary_peek.status = "FAIL"`, redacted excerpt pointer | `WHAT-ineligible` & `HOW-ineligible` | Single run |
| Cohort fingerprint drift | Any fingerprint field differs across `--dir` | Split into separate cohort groups; list mismatched keys | No silent apples-to-oranges aggregation | Report grouping |
| Bad `score.json` schema / empty `--dir` | Missing dir, 0 scores, `schema_version != 2` | Fail closed | Path/schema diagnostic; exit `1` | No `--json-out` written |

### Security & Privacy
- **No shell execution:** Every subprocess uses `shell=False` and list argv.
- **No credential handling:** `bobp` never reads, injects, or stores API keys; excerpts in `score.json`, `audit`, and terminal reports pass through secret redaction (API keys, bearer tokens, auth headers, passwords) and `_common.printable()`.
- **No symlink/FIFO hangs (`SEC-005`):** Transcripts, subagent logs, `state.md`, `CHAT.md`, rule tables, and `score.json` use `open_nofollow` + `O_NONBLOCK` + `S_ISREG` + byte caps.
- **No cwd `PATH` hijacking (`SEC-019`):** All external tool lookups use `bobp.tools._tools.find_tool`.
- **ReDoS immunity (`docs/LESSONS.md` 2026-11-28):** Static pattern validator + `128 KiB` match window + `contains` preference + alarm-guarded 50k-char regression tests required in Phase 1.

---

## 7. Technical Stack & SDLC / Build Impact

* **Languages & Runtime:** Python `>=3.15,<4` (stdlib + existing `bobp.tools.{_common,_tools,trace_annotate}`).
* **Core Dependencies (`[project].dependencies`):** `Jinja2>=3.1` only (**unchanged**).
* **Dev Dependencies (`[project.optional-dependencies].dev`):** `pytest`, `build` only (**unchanged**).
* **Optional Extras:** None.
* **Evaluator-only external tools (`uvx`, Mechanism class per `docs/SDLC.md` §6):** `ruff`, `mypy`, `radon`, `vulture`, `bandit`, `pylint` invoked via `uvx` (zero additions to `pyproject.toml`/`uv.lock`). Optional workspace `gitleaks` for `security-scan-secrets`.
* **Build-Environment Check (CRITICAL):**
  * Does this design add a new runtime mechanism, external tool runner policy, package-data glob, or `Makefile`/`SDLC.md` update? **Yes.**
  * **Flag for Mouse to schedule a Tank Phase 0 (`*devops sdlc`) BEFORE implementation:**
    1. **`uvx` linter runner policy (`docs/SDLC.md` §6 Mechanism class):** Document `uvx` (6 PyPI packages / 7 logical checks / 8 invocations), pinned eval config + `--offline` + version fingerprinting (`OQ-1`), offline `unavailable` behavior, and adding `"uvx": ("uvx",)` to `bobp/tools/_tools.py::KNOWN_TOOLS`.
    2. **`pyproject.toml` `[tool.setuptools.package-data]`:** Expand `"eval/tasks/*.json"` → `"eval/tasks/**/*"` and keep `eval_suites/` repo-only outside wheel/sdist (`OQ-6` Option B, `MANIFEST.in` `prune eval_suites`); verify wheel/sdist hygiene via `bobp make build` (no `build/`, `.venv/`, `tests/`, `eval_suites/`, or secrets in wheel).
    3. **`Makefile` & `docs/SDLC.md` §3:** Update `eval-setup` / `help` to reflect `uvx`, `make`, `gitleaks`, and new `bobp eval` flags (`--scenario`, `--control`, `--rules`, `--repeat`), keeping `bobp make test` 100% offline with zero live calls and zero network fetches.
    4. **`docs/SDLC.md` §§1–3, 5, 6, 7, 10:** Document `evals-evolve`, `score.json` `schema_version: 2`, and the seeded greenfield `security-scan` contract (P4).
    5. **`trace_rules.json` sync rule:** Edit authoritative `bobp/tools/trace_rules.json`, run `uv run bobp update .` to sync `agents/tools/trace_rules.json` (`_skill_layout.py:557`), and verify zero drift with `uv run bobp diff .`.

---

## 8. Architectural Decisions (ADRs) & Technical Debt

### Decision Records (Proposed — to record in `docs/DECISIONS.md` via `*lead decide` after Gate 2/2b)
- **`ADR-EE-1` — Headless session continuation behind pluggable `Transport` seam** *(extends `ADR-ECLI-3`)*: Use `claude -p --resume`, `codex exec resume`, `gemini -r/--resume`, and `--cmd` stubs behind a `Transport` protocol instead of PTY/`pexpect` as default. *Rejected:* `pexpect`/PTY default (fragile ANSI/terminal scraping, Windows incompatibility, new core dep).
- **`ADR-EE-2` — Declarative JSON expect-style rule-table engine (`orchestrator.py`)** *(new)*: Use stdlib-parsed strict JSON rules (`contains` + ReDoS-safe `pattern`) with bounded `max_turns`/timeouts and `orchestration_log.jsonl`. *Rejected:* Python scripts or YAML (new dep) or hardcoded sleeps.
- **`ADR-EE-3` — Unified HOW-first auditor reusing `bobp/tools/trace_annotate.py` & `trace_rules.json`** *(extends `ADR-ECLI-4`)*: Extend `trace_annotate.py` with `AP-SHELL-REWRITE` and structured `AP-PERMISSION-DENIAL` without back-imports; transcripts win over `CHAT.md`; Bob-only invariants emit `N/A` on `control`; `TES` stays `null` unless manually attached. *Rejected:* separate duplicate anti-pattern parser or auto-synthesizing `TES`.
- **`ADR-EE-4` — `uvx`-backed static analysis (6 PyPI packages / 7 logical checks / 8 invocations) with SEC-019 lookup** *(new; Mechanism class)*: Keep `pyproject.toml`/`uv.lock` clean while scoring Act 1, Act 2, and delta with real deterministic tools, recording exact resolved versions in cohort fingerprints and degrading cleanly to `unavailable`/`null`. *Rejected:* adding 6 linters to core/dev deps or LLM-as-judge quality scoring.
- **`ADR-EE-5` — Two-Act `ledger` benchmark + evaluator-only hidden CLI suite; preserve `checks.py` / `interval_merge`** *(partially supersedes `ADR-ECLI-4` single-task scope; retains `ADR-IEVAL-3` `-I -S` hygiene)*: Default `--scenario` to `ledger` with Act 1/2 snapshots and black-box `pytest` subprocess checks; keep `checks.py` and `tasks/interval_merge.json` intact as `--scenario interval-merge`. *Rejected:* deleting `interval_merge` tests or importing candidate code directly.
- **`ADR-EE-6` — Split `WHAT`/`HOW` eligibility, `score.json` `schema_version: 2`, cohorts & repeat variability** *(supersedes `ADR-ECLI-4` `schema_version: 1` format)*: Evaluate functional and process eligibility separately, keep raw axes separate (no `token × time`), preserve all repeats with `min`/`median`/`max` and `n=1` warning, and separate synthetic/live and Bob/`control` cohorts. Fail closed on unknown schema versions (single active schema v2). *Rejected:* single binary `eligible` flag, composite ranking score, or retry-until-green.
- **`ADR-EE-7` — Scoped least-privilege eval permissions & zero-`bobp` A/B `control` workspaces** *(refines `ADR-ECLI-2`/`3`)*: Write workspace-local `permissions.allow` + `permissions.deny` (fixing `run-2` denials) without changing core `bobp/tools/_hook_layout.py`; omit `bobp` completely in `--control` workspaces and invoke `make test`/`make security-scan` directly; emit `SECURITY_SCAN ...=unavailable` (exit `3`) when `gitleaks`/`uvx` is absent. *Rejected:* defaulting to `bypassPermissions`/`yolo`, installing `bobp` in `control`, or silent `security-scan` pass.

### Owner Decisions (`OQ-1`..`OQ-6`, Confirmed 2027-01-01)

| ID | Decision | Options | Resolved / Confirmed Default | Owner |
|---|---|---|---|---|
| **OQ-1** | `uvx` linter Mechanism approval & pinning (`SDLC.md` §6) | Latest via `uvx` + version fingerprint vs pinned versions in eval config | **Confirmed:** Pinned eval-config specs (`PINNED_LINTER_SPECS`) + `--offline` option + resolved `--version` in `cohort_id` (no `pyproject.toml`/`uv.lock` edits) | Owner + Tank |
| **OQ-2** | Default multi-turn transport | Headless continuation behind `Transport` seam vs PTY/`pexpect` | **Confirmed:** Headless continuation default; pluggable seam preserved | Owner + Morpheus |
| **OQ-3** | Two-Act greenfield project domain | Local Ledger CLI (`sqlite3` + CSV → multi-currency + budgets) vs alternative | **Confirmed:** Local Ledger CLI | Owner |
| **OQ-4** | First live matrix & non-Claude granularity | Harness/model/N/personas; non-Claude runs lacking logs `HOW-ineligible` vs excluded | **Confirmed default:** `claude` Sonnet, `N=3` (owner-triggered); non-Claude lacking tool/subagent logs = `WHAT-eligible` / `HOW-ineligible` | Owner |
| **OQ-5** | Exact eval workspace `permissions.allow` / `permissions.deny` set | Tightened `//`, `/`, `~` deny list vs broader CLI mode | **Confirmed:** Tightened least-privilege rules (`_hook_layout.py` untouched; defense-in-depth, NOT an OS sandbox) | Owner + Switch |
| **OQ-6** | Hidden-suite packaging placement | Wheel vs repo-only `eval_suites/` outside wheel/sdist | **Confirmed — Option B:** Repo-only `eval_suites/ledger/hidden/` excluded from wheel/sdist (`MANIFEST.in` `prune eval_suites`); fails closed without `--suite-dir` | Owner + Switch + Tank |

### Acknowledged Technical Debt & Verification Risks
- **Codex resume sandbox flag:** Verify `-c sandbox_mode="workspace-write"` runtime acceptance on `codex-cli 0.172.0` during first owner-triggered live smoke (since `codex exec resume` omits `-s` and `-C`).
- **Gemini session index tracking:** `gemini 0.40.1` lacks `--session-id <uuid>`; test `--list-sessions` index capture (and transcript granularity gaps) during live smoke.
- **Claude `permissions.deny` path semantics:** Verify exact Claude Code path-glob matching for `Read(../**)`, `Read(.venv/**)`, and `Read(eval_logs/**)` in Switch Gate 2b / offline settings test.
- **Heuristic regex anti-patterns:** `AP-SHELL-REWRITE` and `AP-MAKE-BYPASS` are heuristic pattern checks, not full shell AST parsers; keep `.agents/skills/judge/SKILL.md` manual-review caveats attached to every finding.
- **No container isolation around live CLIs:** Matches interactive user trust; mitigated by `permissions.deny`, external plaintext canary, and canary-peek audit check.
- **Wheel vs repo-only hidden tests (`OQ-6` — Resolved Option B):** `eval_suites/ledger/hidden/` is excluded from both wheel and sdist; bare-wheel `ledger` runs fail closed unless `--suite-dir <path>` is passed.
