# Persona Evaluation

Bob Protocol evaluates persona workflows with `bobp eval`, a plain-Python CLI harness runner with zero optional dependencies (core `Jinja2>=3.1` only). Each run provisions an isolated workspace under `build/eval/<run>/` with its own `.venv`, installs `bobp`, runs `bobp install .`, invokes a headless subscription-backed CLI harness (`claude`, `codex`, or `gemini`) or an offline `--cmd` JSON argv stub, and scores both candidate code and on-disk protocol artifacts.

Use `bobp eval` after changing packaged persona prompts, role skills, or shared templates, and keep offline `--cmd` / `--dry-run` checks distinct from real subscription CLI runs.

## Requirements and setup

- Python environment with `bobp` installed (core runtime dependency is `Jinja2>=3.1` only; evaluation requires no additional Python extra).
- `uv` is used to create the workspace `.venv` and install `bobp` when available. Installation can fetch build and runtime dependencies. If `uv` is missing, `bobp eval prepare` falls back to `python -m venv` and `python -m pip`.
- `git` is only needed when passing `--rev <ref>` to `bobp eval prepare`.
- Real CLI harnesses and `--cmd` processes inherit the caller’s environment, including exported credentials. The CLI handles its own authentication. Bobp writes the executed prompt, captures stdout and stderr as emitted, and records command arguments in run metadata. Keep sensitive values out of prompts and arguments, and inspect logs before sharing.
- In a prepared workspace, `run --dry-run` previews the invocation without launching it. For an offline execution, supply a local `--cmd` program that performs no network I/O. The selected program controls its own network use.

Check availability of `claude`, `codex`, `gemini`, `uv`, and `git` (read-only, no network):

```bash
uv run bobp eval setup
```

In the Bob Protocol source checkout, you can also run `uv run bobp make eval-setup` or `uv run bobp make eval ARGS="..."` (uses `--extra dev`).

## Subcommands

Every subcommand exits `0` on success, `1` on failure, and `2` on invalid usage or confirmation required. Keep all workspaces, logs, and reports under project-local `build/`, never `/tmp`.

### `prepare` — create an isolated `build/eval/<run>/` workspace

Create a workspace, install `bobp` into its `.venv` (retrying once with `--no-build-isolation` if offline build dependencies are cached), run `bobp install .`, and write `eval_logs/eval_meta.json`, `eval_logs/prompt.txt`, and `eval_logs/prepare.log`:

```bash
uv run bobp eval prepare
uv run bobp eval prepare --dir build/eval/local-check --label local
uv run bobp eval prepare --rev HEAD --label head
```

Options:
- `--dir PATH` — target workspace dir (default: `build/eval/<run-id>`); must be absent or empty.
- `--source PATH` — local `bobp` checkout directory (default: repo root; mutually exclusive with `--rev`).
- `--rev REF` — Git commit/ref exported via `git archive` (mutually exclusive with `--source`).
- `--label NAME` — optional label stored in `eval_meta.json` and shown in reports.
- `--prompt TEXT` / `--prompt-file PATH` — optional custom prompt saved to `eval_logs/prompt.txt` (default: built-in `merge_intervals` task prompt).

### `run` — execute a headless CLI harness or `--cmd` stub

Run a real CLI harness (`claude`, `codex`, or `gemini`) or an explicit JSON argv array (`--cmd`, `shell=False`) inside a prepared workspace, passing the prompt via stdin:

```bash
# Preview resolved argv, cwd, and prompt digest without executing
uv run bobp eval run --workspace build/eval/local-check --harness claude --dry-run

# Run a real subscription-backed CLI harness
uv run bobp eval run --workspace build/eval/local-check --harness claude
uv run bobp eval run --workspace build/eval/local-check --harness codex
uv run bobp eval run --workspace build/eval/local-check --harness gemini

# Run an offline argv stub (shell=False)
uv run bobp eval run --workspace build/eval/local-check --cmd '["python3","-c","print(0)"]'
```

Options:
- `--workspace PATH` — required prepared workspace path containing `eval_logs/eval_meta.json`.
- `--harness {claude,codex,gemini}` — headless CLI harness binary (specify exactly one of `--harness` or `--cmd`).
- `--cmd JSON_ARGV` — non-empty JSON array of strings for offline stubs (`shell=False`).
- `--prompt TEXT` / `--prompt-file PATH` — override prompt text sent via stdin (otherwise reads `eval_logs/prompt.txt`, or the default prompt).
- `--model NAME` — optional model name passed to the harness.
- `--permission-mode {acceptEdits,auto,bypassPermissions,manual,dontAsk,plan}` — Claude mode (default: `acceptEdits`).
- `--sandbox {read-only,workspace-write,danger-full-access}` — Codex sandbox mode (default: `workspace-write`).
- `--approval-mode {default,auto_edit,yolo,plan}` — Gemini approval mode (default: `auto_edit`).
- `--timeout SECONDS` — harness timeout seconds (default: `600`, max `7200`).
- `--dry-run` — print resolved `argv`, `cwd`, and stdin prompt byte count + SHA-256 prefix without executing.

Outputs written under `<workspace>/eval_logs/`: `stdout.log`, `stderr.log`, `run_meta.json` (`schema_version: 1`), and `last_message.txt` (when written by Codex `-o`). Returns exit `1` if the harness times out or exits non-zero.

### `score` — evaluate `solution.py` and protocol artifacts

Score the workspace deterministically and write `<workspace>/eval_logs/score.json` (`schema_version: 1`):

```bash
uv run bobp eval score --workspace build/eval/local-check
uv run bobp eval score --workspace build/eval/local-check --solution solution.py --timeout 5
```

Options: `--workspace PATH` (required), `--solution PATH` (default: `solution.py`), `--timeout SECONDS` (candidate timeout seconds, default: `5`).

### `report` — aggregate `score.json` files

Discover `eval_logs/score.json` files in a single workspace or parent directory (such as `build/eval/`) and print an aligned summary table (plus optional JSON export, `schema_version: 1`):

```bash
uv run bobp eval report --dir build/eval
uv run bobp eval report --dir build/eval --json-out build/eval/report.json
```

## What a run checks

- **Candidate execution (cross-platform):** Reuses `bobp/eval/checks.py` to run `merge_intervals` `solution.py` in a plain isolated Python subprocess (`sys.executable -I -S -c <inline_driver>`, `shell=False`, stripped environment, finite positive timeout default `5s`, bounded `64 KiB` output, process-group `SIGKILL` on POSIX / `.kill()` on Windows). This is a local benchmark harness, not a hostile-code sandbox.
- **Static AST scan (`python-ast-v1`):** Runs 4 narrow stdlib AST rules on candidate source: `dynamic-execution`, `shell-execution`, and `unsafe-deserialization` (`high`, −20 each), plus `bare-except` (`medium`, −5 each). Quality starts at `100` and floors at `0`. This syntax-only scan does not replace repository secret or dependency gates.
- **On-disk protocol artifacts:** Counts timestamped messages in `agents/CHAT.md` (`chat_messages`) and task items across `agents/tasks/` folder layout or legacy `task.md` (`task_count`).

## Reports and unknown values

Each scored workspace stores `<workspace>/eval_logs/score.json`, and `bobp eval report` displays:

- `Run` (`label` when set, otherwise `run_id`), `Harness` (`claude`, `codex`, `gemini`, `custom`, or `N/A`), `Model` (or `default`)
- `Correctness` (`PASS`, `FAIL`, `ERROR`, or `MISSING`)
- `Quality` (AST score `0..100`, or `N/A` / JSON `null` when unavailable)
- `Chat` (count of timestamped `agents/CHAT.md` messages, or `N/A` / JSON `null`)
- `Tasks` (count of task items in `agents/tasks/` or `task.md`, or `N/A` / JSON `null`)
- `Tokens` (parsed from known CLI JSON/JSONL output, or `N/A` / JSON `null` when absent or unknown)
- `Time (s)` (elapsed seconds from `run_meta.json`, or `N/A` / JSON `null`)
- `Notes` (missing file, failing cases, scan status, timeout, or non-zero exit)

Missing or unknown metrics are always preserved honestly as `N/A` in tables and `null` in JSON — never fabricated as zeros. Inspect `<workspace>/eval_logs/{stdout.log,stderr.log,run_meta.json,score.json}` directly for raw evidence, and clean up temporary `build/eval/` workspaces when no longer needed.

## Data sent to providers

- `run --dry-run` and `report` make no model calls. A custom `--cmd` runs the program you choose, and `score` executes the candidate locally. Their behavior depends on that code.
- Real `--harness {claude,codex,gemini}` runs send the prompt and workspace context to that provider using the CLI’s configured authentication. Use a workspace and prompt suitable for that provider.

For evaluation diagnosis and fix workflows, see the [Judge skill](../../.agents/skills/judge/SKILL.md). The implementation and project quality gate are documented in `docs/SDLC.md` in the Bob Protocol source checkout.
