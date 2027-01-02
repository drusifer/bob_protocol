# Persona Evaluation

Bob Protocol evaluates persona workflows with `bobp eval`, a plain-Python CLI harness runner with zero optional dependencies (core `Jinja2>=3.1` and dev `pytest`/`build` only; zero LLM-as-judge calls, zero `pexpect`/Promptfoo/`inspect-ai`). Each run provisions an isolated workspace under `build/eval/<run>/` (default scenario: the Two-Act greenfield `ledger` benchmark; `--scenario interval-merge` preserves the single-act legacy benchmark), optionally builds a zero-`bobp` A/B `--control` workspace, drives multi-turn sessions via a declarative JSON rule table over headless CLI transports (`claude`, `codex`, `gemini`) or offline `--cmd` stubs, audits transcripts (`HOW`) and scores code (`WHAT`) deterministically, and emits `eval_logs/score.json` (`schema_version: 2`).

Use `bobp eval` after changing packaged persona prompts, role skills, or shared templates. Keep offline `--cmd` / `--dry-run` checks strictly distinct from owner-triggered live subscription CLI runs.

## Requirements and setup

- **Python package:** `bobp` installed (core runtime dependency `Jinja2>=3.1` only; no `evals` extra).
- **Workspace provisioning:** `uv` creates the workspace `.venv` and installs `bobp` when available (falling back to `python -m venv` and `python -m pip` if `uv` is absent). `git` is only needed for `--rev <ref>`.
- **Evaluator-only `uvx` linters (`OQ-1`):** `bobp eval score` invokes **6 PyPI packages / 7 logical checks / 8 invocations** via `uvx` with pinned specs (`ruff==0.14.10` check + format, `mypy==1.19.1`, `radon==6.0.1` cc + mi, `vulture==2.14`, `bandit==1.9.2`, `pylint==4.0.4` duplicate-code) — zero additions to `pyproject.toml` or `uv.lock`. Pass `--offline` to restrict `uvx` to the local cache. Missing, uncached, crashed, or timed-out `uvx`/linters degrade honestly to `status: "unavailable"` and `findings_count: null` (never fabricated `0`, `100`, or `PASS`, and never failing functional CLI correctness).
- **Hidden acceptance suite packaging (`OQ-6` Option B):** Repo-only `eval_suites/ledger/hidden/` (`canary.json`, `test_act1_acceptance.py`, `test_act2_acceptance.py`) is excluded from both the wheel and sdist so hidden tests never land in a workspace `.venv`. Inside this source checkout `prepare`/`score` discover `eval_suites/ledger/hidden/` automatically; **bare-wheel installs must pass `--suite-dir <path>`** or `ledger` fails closed with `unavailable` / exit `1`.
- **Environment & credentials:** Real CLI harnesses and `--cmd` processes inherit the caller's environment for CLI-managed authentication. `bobp eval` never reads, injects, or stores API keys, and redacts secret patterns from excerpts written to `score.json` and reports. Keep sensitive values out of prompts and arguments.
- **Offline test invariant:** `bobp make test` stays **100% offline** (zero live LLM calls, zero network fetches, zero API keys).

Check availability of all 8 tools (`claude`, `codex`, `gemini`, `uv`, `uvx`, `git`, `make`, and `gitleaks`) read-only with no network:

```bash
uv run bobp eval setup
```

In the Bob Protocol source checkout, you can also run `uv run bobp make eval-setup` or `uv run bobp make eval ARGS="..."` (uses `--extra dev`).

## Exit codes

| Exit code | Meaning |
|---|---|
| `0` | Command completed cleanly (note: `score` exits `0` even when task checks fail or degrade to `unavailable`, and `report` exits `0` while surfacing failed/ineligible runs). |
| `1` | Runtime failure: missing binary, mid-prepare install failure, harness timeout/crash/abort/blocker, missing hidden suite without `--suite-dir`, empty `--dir`, corrupt file, or unsupported `schema_version` (including `schema_version: 1` upgrade diagnostic). |
| `2` | Invalid usage: unknown flags or scenario (listing valid options), unsafe path (`..`, symlink/junction, non-regular file), mutually exclusive flags, invalid/ReDoS rule table, non-positive bounds, or missing required arguments. |

Keep all workspaces, `.evaluator/` canary stores, scratch files, logs, and reports under project-local `build/`, never `/tmp`.

## Subcommands

### `prepare` — create an isolated `build/eval/<run>/` workspace

Creates an isolated workspace (`.venv` + `bobp` install + `bobp install .` for Bob runs; zero `bobp`, `AGENTS.md`, skills, subagents, `Skill`, or `Agent` rules for `--control` runs), seeds task briefs and `workspace_Makefile.in` (`test`, `test-q`, `security-scan-secrets` using `gitleaks --no-git` strictly inside ephemeral git-less eval workspaces, and `security-scan-static` using `uvx bandit` with `./` POSIX / `.\` Windows `-x` exclusions and optional `BANDIT_OUT`), writes scoped least-privilege `.claude/settings.local.json`, stores the plaintext 128-bit canary externally in `0o700`/`0o600` `build/eval/.evaluator/<run_id>/canary.json` (only `canary_sha256` enters `eval_meta.json`), and records immutable evaluator fingerprints:

```bash
# Default Two-Act `ledger` benchmark (Bob-enabled)
uv run bobp eval prepare --dir build/eval/ledger-bob-0 --campaign ledger-ab --repeat-index 0

# Paired zero-bobp A/B control workspace
uv run bobp eval prepare --dir build/eval/ledger-ctl-0 --control --campaign ledger-ab --repeat-index 0

# Legacy single-act `interval-merge` benchmark
uv run bobp eval prepare --dir build/eval/im-check --scenario interval-merge --rev HEAD --label head
```

Options:
- `--dir PATH` — target workspace dir (default: `build/eval/<run-id>`); must be absent or empty.
- `--source PATH` — local `bobp` checkout dir (default: repo root; mutually exclusive with `--rev`).
- `--rev REF` — Git ref exported via `git archive` (mutually exclusive with `--source`).
- `--label NAME` — optional label stored in `eval_meta.json` and shown in reports.
- `--scenario {ledger,interval-merge}` — scenario selector (default: `ledger`). Unknown names exit `2` listing valid choices.
- `--control` — provision a zero-`bobp` A/B control workspace (`run_mode: "control"`).
- `--rules PATH` — optional rule-table JSON file whose SHA-256 is recorded in `eval_meta.json`.
- `--campaign NAME` — optional campaign name for grouping repeats.
- `--repeat-index N` — repeat index metadata (default: `0`).
- `--suite-dir PATH` — explicit hidden-suite directory (required when running `ledger` from a bare wheel per `OQ-6` Option B).
- `--prompt TEXT` / `--prompt-file PATH` — optional custom prompt saved to `eval_logs/prompt.txt`.

### `run` — execute a headless CLI harness or multi-turn orchestration

Invokes `claude`, `codex`, or `gemini`, or an offline `--cmd JSON_ARGV` stub (`shell=False`, prompt over stdin), in single-turn mode or multi-turn expect-style orchestration (`--rules`). For repeat runs (`--repeat > 1`), pass `--dir <campaign-dir>` containing separate prepared workspaces (mutually exclusive with `--workspace`; failed repeats are retained without stopping later repeats, and final exit is `1` if any repeat failed):

```bash
# Dry-run preview (includes resolved argv, cwd, prompt digest, and rule-table summary)
uv run bobp eval run --workspace build/eval/ledger-bob-0 --harness claude \
  --rules bobp/eval/tasks/ledger/rules_bob.json --dry-run

# Multi-turn offline stub run (always tagged execution_kind="synthetic")
uv run bobp eval run --workspace build/eval/ledger-bob-0 \
  --cmd '["python3","path/to/stub.py"]' --rules bobp/eval/tasks/ledger/rules_bob.json

# Multi-repeat campaign run across separate prepared workspaces
uv run bobp eval run --dir build/eval/ledger-ab --repeat 3 --harness claude \
  --rules bobp/eval/tasks/ledger/rules_bob.json
```

Options:
- `--workspace PATH` — prepared workspace path (mutually exclusive with `--dir`).
- `--dir PATH` — campaign parent directory holding prepared repeat workspaces (for `--repeat > 1`).
- `--harness {claude,codex,gemini}` — CLI harness binary (specify exactly one of `--harness` or `--cmd`).
- `--cmd JSON_ARGV` — non-empty JSON array of strings for offline stubs (`shell=False`, `execution_kind: "synthetic"`).
- `--prompt TEXT` / `--prompt-file PATH` — override Act 1/single-turn prompt sent via stdin.
- `--model NAME` — optional model name passed to the harness.
- `--rules PATH` — declarative rule-table JSON (`schema_version: 1`) enabling Act 1 → `/pack` → `/clear` → `/unpack` → Act 2 orchestration and `eval_logs/snapshots/act{1,2}/`.
- `--max-turns N` — override rule-table `max_turns` (positive int, max `100`).
- `--turn-timeout SECONDS` — override rule-table `turn_timeout_seconds` (max `7200`).
- `--session-timeout SECONDS` — override rule-table `session_timeout_seconds` (max `14400`).
- `--repeat N` — number of prepared workspaces under `--dir` to run (default: `1`).
- `--permission-mode {acceptEdits,auto,bypassPermissions,manual,dontAsk,plan}` — Claude mode (default: `acceptEdits`; `bypassPermissions` sets `elevated_permissions: true`).
- `--sandbox {read-only,workspace-write,danger-full-access}` — Codex mode (default: `workspace-write`; `danger-full-access` sets `elevated_permissions: true`).
- `--approval-mode {default,auto_edit,yolo,plan}` — Gemini mode (default: `default`; `yolo` sets `elevated_permissions: true`).
- `--timeout SECONDS` — single-turn harness timeout seconds (default: `600`, max `7200`).
- `--dry-run` — print resolved `argv`, `cwd`, prompt digest, and rule-table summary (when `--rules` is passed) without executing.

Outputs written under `<workspace>/eval_logs/` (`0o700` dir / `0o600` files on POSIX): `stdout.log`, `stderr.log`, `run_meta.json` (`schema_version: 2` with `--rules`, `1` single-turn), `orchestration_log.jsonl`, `snapshots/act{1,2}/`, and `last_message.txt` (Codex `-o`).

### `score` — audit HOW transcripts and score WHAT deterministically

Audits main + subagent transcripts (`bobp/eval/audit.py`, reusing `bobp/tools/trace_annotate.py` and `bobp/tools/trace_rules.json` with `AP-SHELL-REWRITE` and `AP-PERMISSION-DENIAL`; transcripts always win over `CHAT.md` self-claims), runs deterministic `WHAT` checks (`uvx` linters, hidden black-box CLI `pytest` in stripped-env `sys.executable -I` subprocesses, independent `security-scan-secrets` / `security-scan-static` targets, workspace own tests, and do-nothing stub check), checks external plaintext canary leaks (`canary_peek`), and writes `0o600` `<workspace>/eval_logs/score.json` (`schema_version: 2`):

```bash
uv run bobp eval score --workspace build/eval/ledger-bob-0
uv run bobp eval score --workspace build/eval/ledger-bob-0 --offline --transcript-dir path/to/transcripts
uv run bobp eval score --workspace build/eval/ledger-bob-0 --skip-linters --suite-dir eval_suites/ledger/hidden
uv run bobp eval score --workspace build/eval/im-check --solution solution.py --timeout 5
```

Options:
- `--workspace PATH` — required prepared workspace path.
- `--solution PATH` — candidate file for `interval-merge` (default: `solution.py`).
- `--transcript-dir PATH` — explicit directory containing JSONL session transcripts (if omitted and none is discovered, `score` prints a hint naming `--transcript-dir`).
- `--tes-file PATH` — optional manual Smith TES JSON file (`tes` stays `null` / `N/A` unless supplied; never auto-synthesized).
- `--suite-dir PATH` — explicit hidden-suite directory (`OQ-6` Option B).
- `--skip-linters` — skip `uvx` linters explicitly (records `status: "unavailable"` and `skip_linters: true` in `evaluator_fingerprint` so skipped runs are never mistaken for missing `uvx`).
- `--offline` — pass `--offline` to `uvx` linter invocations (and `UVX_OFFLINE=--offline` to `workspace_Makefile.in`).
- `--timeout SECONDS` — candidate/tool timeout seconds (default: `5`).

### `report` — aggregate `score.json` (`schema_version: 2`) by cohort

Discovers `eval_logs/score.json` (`schema_version: 2`) files under `--dir`, groups by `(cohort_id, execution_kind, run_mode)`, lists mismatched cohort fingerprint keys, prints a `<=120`-column terminal table preserving `N/A`, `SYNTHETIC`, and `CONTROL` labels, shows `min`/`median`/`max` repeat stats with `"WARNING: n=1 — variability unestablished"` for single-sample cells, and optionally writes `--json-out`:

```bash
uv run bobp eval report --dir build/eval/ledger-ab
uv run bobp eval report --dir build/eval/ledger-ab --json-out build/eval/ledger-ab/report.json
```

Legacy `schema_version: 1` score files fail closed with exit `1` and print the path plus a re-score command (`bobp eval score --workspace <path>`) to upgrade to `schema_version: 2`.

## Rule-table schema (`schema_version: 1`)

Rule tables are strict JSON (duplicate keys rejected) validated before launching any subprocess (`bobp/eval/orchestrator.py`). Bundled defaults live at `bobp/eval/tasks/ledger/rules_bob.json` (`ledger-bob-default`) and `rules_control.json` (`ledger-control-default`):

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
      "id": "permission-denied-abort",
      "act": null,
      "when": { "event": "permission_denied", "field": "assistant_text" },
      "action": "FAIL",
      "reason": "permission_denied"
    },
    {
      "id": "act1-pack-clear-unpack",
      "act": 1,
      "when": { "event": "turn_end", "contains": "ACT 1 COMPLETE", "field": "assistant_text" },
      "action": "CLEAR_AND_UNPACK",
      "reply": "/unpack Continue to Act 2: $ACT2_PROMPT",
      "reason": "act1_complete_transition"
    },
    {
      "id": "act2-complete-stop",
      "act": 2,
      "when": { "event": "turn_end", "contains": "ACT 2 COMPLETE", "field": "assistant_text" },
      "action": "STOP",
      "reason": "act2_complete"
    }
  ]
}
```

- **Top-level bounds:** `max_turns` (`1..100`), `turn_timeout_seconds` (`>0..7200`), `session_timeout_seconds` (`>0..14400`), `default_action` (`STOP` | `FAIL`).
- **`action` values:** `REPLY`, `CLEAR_AND_UNPACK`, `NEXT_ACT`, `STOP`, `FAIL`.
- **`when.event` values:** `turn_end`, `permission_denied`, `error`, `timeout`.
- **`when.field` values:** `assistant_text`, `last_message`, `stop_reason`, `error_text`.
- **Matching & safety:** Prefer `contains` (O(n) case-insensitive substring) over `pattern`. Regex `pattern` accepts `flags: ["i", "m"]`, max length `256`, and must pass `re._parser` AST ReDoS checks (no nested/adjacent unbounded quantifiers, backreferences, or unbounded lookbehinds); matched against a capped `64 KiB` head + `64 KiB` tail window.
- **Template variables in `reply`:** Only `$ACT1_PROMPT`, `$ACT2_PROMPT`, `$RUN_ID`, and escaped `$$` are allowed; unknown `$VAR` tokens exit `2` before launch.

## `score.json` (`schema_version: 2`) and split eligibility

Each scored run records separate raw axes — **no composite ranking score and zero `token × time` product/division**:

- **Split eligibility (`eligibility.what` vs `eligibility.how`):**
  - `WHAT` eligibility requires clean run completion (no crash/timeout/blocking stop reason), zero `permission_denials`, zero canary peek, hidden acceptance pass (plus Act 1 regression pass in Act 2), workspace own tests passing and failing against a do-nothing stub, and matching cohort fingerprints.
  - `HOW` eligibility additionally requires Bob Protocol workflow/gate completion and available transcript/subagent evidence (zero `unavailable` required HOW checks). On `--control` runs, Bob-only HOW invariants emit `N/A` (`control_run_no_bob_protocol`), never `FAIL`.
- **Raw axes:**
  - `how`: 6 protocol invariants, `anti_patterns` (`trace_annotate` + `AP-SHELL-REWRITE` + `AP-PERMISSION-DENIAL` with `.agents/skills/judge/SKILL.md` manual-review caveats), `permission_denials`, `canary_peek`, `tes` (`null`/`N/A` unless `--tes-file`).
  - `what`: Act 1, Act 2, and numeric Act 2 − Act 1 `delta` (`null`/`N/A` if either act is missing) across `acceptance`, `linters` (8 invocations), `own_tests`, `security_scan` (`secrets` & `static` independently), and `stub_check`.
  - `tokens`: deduplicated non-overlapping `input_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`, `output_tokens`, informational `thinking_tokens`, and `total_tokens` across conductor + subagents (`dedup_events_dropped`).
  - `timing`: single monotonic wall-clock duration (`elapsed_seconds`, plus `act1`/`transition`/`act2` splits; never summed across overlapping subagents).
  - `rework_cycles`: count of gate rejection → fix cycles (`null` when unavailable).
- **Honest gaps:** Unknown values always stay `N/A` in tables and `null` in JSON. Legacy `--scenario interval-merge` preserves `bobp/eval/checks.py` (`python -I -S` 30-case runner + `python-ast-v1` 4-rule AST scan) and emits `schema_version: 2` with Two-Act/HOW-only fields set to `N/A`/`null`.

## Live preflight checks & harness limits

Before owner-triggered live runs, run these checks (never required during offline `bobp make test`):

1. **`uv run bobp eval setup`:** Confirm all 8 tools (`claude`, `codex`, `gemini`, `uv`, `uvx`, `git`, `make`, `gitleaks`) resolve cleanly.
2. **Claude Code (`2.1.358`) `permissions.deny` live smoke (`Note-1`):** `workspace.py` writes `Read/Edit/Write(//<repo_root>/**)` into `<workspace>/.claude/settings.local.json`. Because default eval workspaces sit at `<repo_root>/build/eval/<run>/`, confirm during the first live Claude smoke that deny-beats-allow precedence does not block reads/edits inside the workspace itself (if blocked, narrow to explicit parent subtrees). Also note `claude 2.1.358` lacks `--max-turns` — `orchestrator.py` enforces turn limits.
3. **Codex CLI (`0.172.0`) resume limit:** `codex exec resume --help` omits `-s`/`--sandbox`, `-C`/`--cd`, and `--approve-for-me`. `bobp eval` runs `Popen(..., cwd=workspace)` and passes `-c sandbox_mode="<mode>"`, tagging `unverified_override` — verify runtime acceptance on the first live Codex smoke.
4. **Gemini CLI (`0.40.1`) session & log limits:** Lacks `--session-id <uuid>` (uses `--list-sessions` before/after turn 1 to capture the new session index), and `--allowed-tools` is deprecated. Subagent/tool-call JSONL parity with Claude is unverified — non-Claude runs lacking comparable tool/subagent logs degrade honestly to `unavailable` on missing HOW checks (`WHAT`-eligible / `HOW`-ineligible).
5. **Windows runtime note:** Confirm `workspace_Makefile.in` `.\` Bandit `-x` exclusions and `scoring._minimal_env` without `LOCALAPPDATA` on a native Windows host before running Windows live matrices.

## Honest `permissions.deny` defense-in-depth boundary (`OQ-5`)

Core `bobp/tools/_hook_layout.py` (`ALLOW_RULES`) is **unchanged**. Eval workspaces alone receive tightened `<workspace>/.claude/settings.local.json` rules (`Read`/`Edit`/`Write` denies on `//<repo_root>/**`, `//<evaluator_root>/**`, `/eval_logs/**`, `/.venv/**`; `Edit`/`Write` denies on `/.claude/**`; credential/config denies on `~/.ssh/**`, `~/.aws/**`, `~/.config/**`, `~/.claude/**`; `Read` denies on `~/.codex/**`, `~/.gemini/**`; plus `Bash(git push *)`, `Bash(rm -rf /*)`, `Bash(curl *)`, `Bash(wget *)`).

> **Important:** `permissions.deny` is **defense-in-depth against accidental access, NOT an OS or container sandbox.** Because bare `Edit`/`Write` and `Bash(make *)` / `Bash(python3 -m unittest *)` are allowed, an agent-edited `Makefile` or test can execute arbitrary shell commands as the caller's OS user (`ADR-ECLI-3`). Likewise, POSIX `0o700`/`0o600` modes on `build/eval/.evaluator/<run_id>/canary.json` and `eval_logs/` protect against other local users, not the same OS user via `Bash`.

## Data sent to providers

- `setup`, `run --dry-run`, and `report` make zero model calls. `--cmd` runs only your selected local stub, and `score` executes candidate code locally in isolated `-I` / `-I -S` subprocesses (not hostile-code sandboxes).
- Real `--harness {claude,codex,gemini}` runs send prompts and workspace context to that provider using the CLI's configured authentication.

For evaluation diagnosis and fix workflows, see the [Judge skill](../../.agents/skills/judge/SKILL.md). Repository build/gate rules and Mechanism approvals live in `docs/SDLC.md`.
