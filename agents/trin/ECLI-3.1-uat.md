# ECLI-3.1 QA Verification & Offline Smoke Report

- **Date:** 2026-12-20
- **Persona:** Trin (QA Guardian / Lead SDET)
- **Task:** `ECLI-3.1` (Phase 3 — Verification & Security Gate)
- **Overall Verdict:** **PASS (`D1` CLOSED on re-verify)**
- **Make Slot:** Released (no background processes running)

## Re-verify (`D1` Closed — 2026-12-20)

After Neo's `D1` fix in `bobp/eval/workspace.py` (+9/-3 lines) and relative-path regression tests in `tests/test_eval_workspace.py` and `tests/test_eval_cli.py`:

| Check | Command | Result | Evidence |
|---|---|---|---|
| Focused eval tests | `uv run bobp make test-q ARGS="-k 'eval_workspace or eval_cli or eval_checks' -rs"` | **PASS** | `24 passed, 516 deselected, 37 subtests passed in 1.61s` (0 skipped, exit 0) |
| Relative-path `prepare` | `uv run bobp eval prepare --dir build/trin-ecli-3.1/ws-rel --source .` | **PASS** | Exit 0; `installer: uv`, `bobp: 0.7.1`, `ws-rel/.venv/bin/python` exists, **no** nested `ws-rel/build/`, `bobp install .` applied 105 files, valid `eval_logs/eval_meta.json` (`schema_version: 1`) |
| Relative-path `codex --dry-run` | `uv run bobp eval run --workspace build/trin-ecli-3.1/ws-rel --harness codex --dry-run` | **PASS** | Exit 0; `cwd`, `-C`, and `-o` are ALL absolute (`/home/drusifer/Projects/bob_protocol/build/trin-ecli-3.1/ws-rel` & `.../eval_logs/last_message.txt`) |
| Relative-path `score` | `uv run bobp eval score --workspace build/trin-ecli-3.1/ws-rel` | **PASS** | Exit 0; `correctness=MISSING`, `quality=N/A`/`null`, `chat=0`, `tasks=N/A`/`null` |
| Relative-path `report` | `uv run bobp eval report --dir build/trin-ecli-3.1/ws-rel --json-out build/trin-ecli-3.1/ws-rel-report.json` | **PASS** | Exit 0; table + `Wrote JSON report: build/trin-ecli-3.1/ws-rel-report.json` + valid `schema_version: 1` JSON (`null` not `0`) |
| Rebuilt wheel & sdist | `uv run bobp make build` + SHA-256 check | **PASS** | 13s (exit 0); `bobp-0.7.1` wheel (148 entries) & sdist (246 entries) byte-match working-tree `bobp/eval/workspace.py` (`2d73cdd135c464de`), 0 forbidden/legacy entries |

Unchanged initial evidence retained below (`bobp make test` 526p/12s/504sub in 32.66s; `bobp diff .` clean; `bobp eval setup` exit 0; `claude`/`gemini` `--dry-run` exit 0).

---

## Initial Run History (FAIL — `D1`, now closed)

## Summary Matrix

| Check | Command | Result | Evidence |
|---|---|---|---|
| Full test suite | `uv run bobp make test` | **PASS** | `526 passed, 12 skipped, 504 subtests passed in 32.66s` (exit 0) |
| Package build | `uv run bobp make build` | **PASS** | `bobp-0.7.1-py3-none-any.whl` (148 entries), `bobp-0.7.1.tar.gz` (246 entries), 13s (exit 0) |
| Wheel / sdist audit | Python `zipfile`/`tarfile` inspection | **PASS** | All 5 required `bobp/eval/` files present; zero legacy/forbidden files or `inspect-ai`; zero `tests/` in wheel |
| Mirror parity | `uv run bobp diff .` | **PASS** | Zero drift (exit 0) |
| Smoke: `setup` | `uv run bobp eval setup` | **PASS** | Exit 0; read-only probe of `claude`, `codex`, `gemini`, `uv`, `git` (all available via PATH, no network) |
| Smoke: `prepare` (relative `--dir`) | `uv run bobp eval prepare --dir build/trin-ecli-3.1/ws --source .` | **FAIL (`D1`)** | Exit 1; `uv venv` created `build/trin-ecli-3.1/ws/build/trin-ecli-3.1/ws/.venv` instead of `build/trin-ecli-3.1/ws/.venv` |
| Smoke: `prepare` (absolute `--dir` workaround) | `uv run bobp eval prepare --dir "$PWD/build/trin-ecli-3.1/ws-abs" --source "$PWD"` | **PASS** | Exit 0; `installer: uv`, `bobp: 0.7.1`, `bobp install .` applied 105 files, valid `eval_logs/eval_meta.json` (`schema_version: 1`) |
| Smoke: `run --dry-run` (`claude`, `codex`, `gemini`) | `uv run bobp eval run --workspace build/trin-ecli-3.1/ws-abs --harness <h> --dry-run` | **PASS (`codex` also hit by `D1`)** | Exit 0 for all 3; `claude`/`gemini` clean, `codex` emits relative `-C` & `-o` with relative `cwd` (see `D1`) |
| Smoke: `score` | `uv run bobp eval score --workspace build/trin-ecli-3.1/ws-abs` | **PASS** | Exit 0; `correctness=MISSING`, `quality=null`/`N/A`, `chat=0`, `task_count=null`/`N/A`, `tokens=null` |
| Smoke: `report` | `uv run bobp eval report --dir build/trin-ecli-3.1 --json-out build/trin-ecli-3.1/report.json` | **PASS** | Exit 0; aligned table + `Wrote JSON report:` footer + valid `schema_version: 1` JSON with `null` (not `0`) |

## Blocking Defect

### `D1` — Doubled relative workspace paths in `bobp/eval/workspace.py` (High / Blocking)

- **Observed failure:**
  ```text
  $ uv run bobp eval prepare --dir build/trin-ecli-3.1/ws --source .
  bobp eval: Failed to create workspace .venv via uv (see build/trin-ecli-3.1/ws/eval_logs/prepare.err).
  # exit 1
  ```
  `build/trin-ecli-3.1/ws/eval_logs/prepare.err`:
  ```text
  Using CPython 3.15.0
  Creating virtual environment at: build/trin-ecli-3.1/ws/.venv
  ```
  Actual created path: `build/trin-ecli-3.1/ws/build/trin-ecli-3.1/ws/.venv/bin/python` (because `cwd=workspace` is already `build/trin-ecli-3.1/ws`).
- **Locations:**
  1. `bobp/eval/workspace.py:375-448` (`_install_bobp`): passes relative `venv_dir`, `venv_py`, and `bobp_bin` to `uv venv`, `uv pip install`, `python -m venv`, `python -m pip install` while running with `cwd=workspace`.
  2. `bobp/eval/workspace.py:668,671` (`build_harness_argv`, `codex` branch) + `874` (`run_harness`): passes relative `-C str(workspace)` and `-o str(last_message_path)` to `codex exec` while running with `cwd=workspace`. Confirmed live via `--dry-run`:
     ```text
     dry-run harness: codex
     cwd: build/trin-ecli-3.1/ws-abs
     argv: ['/usr/bin/codex', 'exec', '--json', '-C', 'build/trin-ecli-3.1/ws-abs', '--skip-git-repo-check', '-o', 'build/trin-ecli-3.1/ws-abs/eval_logs/last_message.txt', '-s', 'workspace-write', '-']
     ```
- **Why tests missed it:** `tests/test_eval_workspace.py` mocked `_run_captured` and only used absolute `self.scratch / ...` paths.
- **Recommended fix (for Neo):** After `checks.validate_path_chain(...)` (so symlink/traversal checks run on the raw path first), resolve `workspace` / `target_dir` to an absolute `Path` before constructing `venv_dir`, `venv_py`, `bobp_bin`, `last_message_path`, `-C`, `-o`, and `cwd`. Add regression tests covering relative `--dir` on `prepare` and relative `--workspace` on `codex` `run`.

## Package Build Audit Details (`bobp 0.7.1`)

- **`dist/bobp-0.7.1-py3-none-any.whl` (148 entries):**
  - Present: `bobp/eval/__init__.py`, `bobp/eval/workspace.py`, `bobp/eval/checks.py`, `bobp/eval/report.py`, `bobp/eval/tasks/interval_merge.json`.
  - Absent (0 matches): `workflow.py`, `snapshot.py`, `persona_eval*`, `inspect_ai`, `inspect-ai`, `node_modules`, `promptfoo`, `eval_runtime`, `tests/`.
  - `bobp-0.7.1.dist-info/METADATA`: `Requires-Python: <4,>=3.15`, `Requires-Dist: Jinja2>=3.1`, `Provides-Extra: dev` (`pytest`, `build` only); zero `evals` extra or `inspect-ai`.
- **`dist/bobp-0.7.1.tar.gz` (246 entries):**
  - All 5 required `bobp/eval/` files present; 0 forbidden/legacy entries (pre-existing 30 `tests/` entries remain in sdist per `docs/SDLC.md` §7).
- **Non-blocking note:** Stale pre-existing `dist/bobp-0.7.0-py3-none-any.whl` and `dist/bobp-0.7.0.tar.gz` remain in `dist/` alongside `0.7.1` (do not confuse with the `0.7.1` build; Tank can clean before release).

## Offline Smoke Details (`build/trin-ecli-3.1/`)

- `ws-abs/eval_logs/prepare.err`: installed 3 packages only (`bobp==0.7.1`, `jinja2==3.1.6`, `markupsafe==3.0.4`) in 1.31s via `uv` using cached build tooling (zero `inspect-ai`, no `--no-build-isolation` fallback triggered).
- `ws-abs/eval_logs/prepare.log`: `bobp install .` completed cleanly (`Apply complete: 105 added, 0 changed, 0 destroyed.`).
- `ws-abs/eval_logs/score.json`: `schema_version: 1`, `correctness: "MISSING"`, `quality: null`, `chat_messages: 0`, `task_count: null`, `tokens: null`, `elapsed_seconds: null`, `exit_code: null`, `timed_out: null`, `notes: ["missing solution.py"]`.
- `report.json`: `schema_version: 1`, `dir: "build/trin-ecli-3.1"`, 1 row matching `score.json` with `null` (not `0`) for missing metrics.
- Table footer: `Wrote JSON report: build/trin-ecli-3.1/report.json`.

## Next Step

Handed off **PASS** to `@Switch *sec review ECLI-3.2` (initial `D1` finding closed; stale `dist/bobp-0.7.0-*` hygiene note remains non-blocking for Tank before release).
