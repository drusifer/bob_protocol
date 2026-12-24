# IEVAL-1.2 UAT Report — Phase 1 (`bobp/eval/` Powered by `inspect-ai`)

- **Persona:** Trin (QA Guardian / Lead SDET)
- **Date:** 2026-12-20
- **Task:** `IEVAL-1.2` (`*qa uat phase-1`)
- **Verdict:** **PASS** (re-verified after Neo fixed `D1`: `bobp/cli.py:97-100` now propagates `module.main()` integer return codes, `tests/test_eval_cli.py` `7 passed / 8 subtests`, real CLI exits `0`/`1`/`2` verified)
- **Next step:** `@Switch *sec review IEVAL-1.3`. Also flag `Makefile` `--extra evals` gap to Tank (`IEVAL-2.2`).

## Summary Matrix

| Criterion | Expected | Observed | Verdict |
|---|---|---|---|
| `tests/test_eval_*.py` with `--extra dev --extra evals` | All 4 suites pass, 0 skipped (all 6 `inspect_ai`-backed tests run) | **31 passed, 0 skipped, 0 failed, 38 subtests passed** in 11.38s (`inspect-ai 0.3.298`) | PASS |
| Baseline `bobp make test` (`build/build.out`) | Existing suite green (note `--extra evals` gap) | **529 passed, 18 skipped, 494 subtests passed** in 33.83s (Neo run; `inspect_ai` uninstalled by `Makefile`'s `--extra dev`) | PASS (with Tank flag) |
| Real CLI exit codes (`0`/`1`/`2`) | Exit `1` on missing extra / missing `.eval` dir; exit `2` on paid-model block, bad flags, leading-dash ref, traversal, symlink | **Re-verified PASS** after `D1` fix: `setup=0`, `help=0`, `report_missing_dir=1`, `paid_blocked=2`, `substr_blocked=2`, `dash_ref=2`, `bare_eval=2`, `traversal=2`, `persona_eval=1`, `cli.main` missing-extra `demo`/`report=1` (`bobp/cli.py:97-100`) | PASS (`D1` closed) |
| Missing `inspect_ai` behavior (`setup`, `--help`, `demo --help`, `demo`/`run`/`report`) | Zero auto-install/network; `--help`/`setup` exit `0`; `demo`/`run`/`report` exit `1` with install commands | Monkeypatched `find_spec` confirms `inspect_ai` never loaded; `cli.main(['eval', 'setup']) -> 0`, `['eval', 'demo'] -> 1`, `['eval', 'report', ...] -> 1` with manual install commands | PASS (`D1` closed) |
| Retired `bobp persona-eval` | Exit `1`, unknown subcommand, lists `eval` | Exit `1`, `bobp: unknown subcommand 'persona-eval'`, lists `eval` | PASS |
| Legacy deletion & stale refs | Zero `persona_eval*`, `persona_eval_assets/`, `test_benchmark_*`, `test_persona_eval*`, or stale refs in `cli.py`/`doctor.py`/`_tools.py` | All absent; grep returned 0 matches | PASS |
| Core dependency minimalism | `pyproject.toml` core `Jinja2>=3.1` only; unpinned `evals = ["inspect-ai"]` | Confirmed in `pyproject.toml:19-25` | PASS |
| Lazy `inspect_ai` imports & helper reuse | Zero top-level `inspect_ai` imports; reuses `_common.py` and `_tools.py` | Confirmed via grep + monkeypatch (`'inspect_ai' in sys.modules == False`); reuses `_common` and `_tools` | PASS |
| All 11 offline `mockllm/model` CLI `demo` scenarios | Deterministic verdicts, `SYNTHETIC` header + per-row label, `N/A`/`null` distinct from `0`/`FAIL` | All 11 executed live via `uv run --no-sync bobp eval demo` under `build/trin-ie12-uat/` (see table below) | PASS |
| `bobp eval report` + JSON export | Matches `demo`, `schema_version: 1`, `N/A`/`null` honest metrics | Verified on `logs-missing-usage`, `json-good.json`, `json-missing-usage.json`, `json-missing-scan.json`, `json-timeout.json` | PASS |
| Plain-English `merge_intervals` prompt | Zero `"endpoints"` jargon in prompt; 30 cases | Confirmed in `bobp/eval/tasks/interval_merge.json` (30 cases; prompt uses "pair `[start, end]`", "boundary number", "gap") | PASS |
| `inspect view` loopback default & hint quoting | Loopback default verified on `0.3.298`; spaces quoted in hint | `DEFAULT_SERVER_HOST == '127.0.0.1'`; `inspect view --help` confirms non-loopback requires auth or `--unsafe-allow-unauthenticated`; hint quotes `'build/trin-ie12-uat/run dir with space'` | PASS |
| Security regression assertions (behavior) | Env-strip, exact `--allow-paid`, leading-dash Git ref, traversal/symlink refusal, timeout/output cap, redaction, `sandbox=None` | All guards enforced in unit/integration tests and live CLI output + exit codes (`2` on paid block / dash ref / traversal / symlink) | PASS |

## Closed Defect (`D1`)

### D1 — `bobp/cli.py` swallowed `bobp.eval.main()` exit codes (**CLOSED — re-verified PASS**)

- **Fix verified (2026-12-20, Neo attempt 1):** `bobp/cli.py:97-100` now captures `rc = module.main()` and returns `rc if isinstance(rc, int) and not isinstance(rc, bool) else 0`. Added `test_bobp_cli_main_propagates_eval_exit_codes_0_1_2` in `tests/test_eval_cli.py`.
- **Re-verification evidence:**
  - `uv run --extra dev --extra evals pytest --basetemp=build/pytest-eval tests/test_eval_cli.py -q -rs` → **7 passed, 8 subtests passed in 3.21s** (0 skipped).
  - Live `uv run --no-sync bobp eval ...` subprocess checks: `setup=0`, `--help=0`, `report --log-dir .../does-not-exist=1`, `run --models anthropic/claude-sonnet-4-0=2`, `run --models anthropic/mockllm/model=2`, `run --rev bad=-HEAD=2`, bare `bobp eval=2`, `snapshot --dir trav=bobp/templates/../templates=2`, `bobp persona-eval=1`.
  - `bobp.cli.main` with `inspect_ai` hidden via `find_spec` monkeypatch: `['eval', 'setup'] -> 0`, `['eval', 'demo'] -> 1`, `['eval', 'report', ...] -> 1`.
  - *(Original failure preserved below for history.)*

- **Location:** `bobp/cli.py:96-100`
  ```python
  try:
      module.main()
  finally:
      sys.argv = prev_argv
  return 0
  ```
- **Root cause:** Every `bobp/tools/*.py` module returns `None` and raises `SystemExit` via `sys.exit(...)`, whereas `bobp/eval/__init__.py:180` returns `int` (`0`, `1`, or `2`). `tests/test_eval_cli.py` called `eval_cli.main(args)` directly, so it never exercised `bobp.cli.main(["eval", ...])` or the `bobp` binary.
- **Repro evidence (live CLI & `cli.main`):**
  - `uv run --no-sync bobp eval run --models anthropic/claude-sonnet-4-0 --dir local=bobp/templates` → stderr refusal, **exit `0`** (expected `2`)
  - `uv run --no-sync bobp eval run --models anthropic/mockllm/model --dir local=bobp/templates` → stderr refusal, **exit `0`** (expected `2`)
  - `uv run --no-sync bobp eval run --models mockllm/model --rev bad=-HEAD` → stderr `Invalid Git ref '-HEAD'.`, **exit `0`** (expected `2`)
  - `uv run --no-sync bobp eval snapshot --dir sym=build/trin-ie12-uat/sym-templates --out ...` → stderr symlink refusal, **exit `0`** (expected `2`)
  - `uv run --no-sync bobp eval snapshot --dir trav=bobp/templates/../templates --out ...` → stderr `..` refusal, **exit `0`** (expected `2`)
  - `uv run --no-sync bobp eval report --log-dir build/trin-ie12-uat/does-not-exist` → stderr `does not exist.`, **exit `0`** (expected `1`)
  - `cli.main(['eval', 'demo'])` with `inspect_ai` hidden → **exit `0`** (expected `1`)
  - `cli.main(['eval'])` → **exit `0`** (expected `2`)
- **Recommended fix:** Return `rc = module.main(); return rc if isinstance(rc, int) else 0` in `bobp/cli.py` (preserving existing `SystemExit`-based tools), and add real `cli.main(["eval", ...])` / subprocess exit-code regression tests (`0`, `1`, `2`) in `tests/test_eval_cli.py`.

## Live Offline `mockllm/model` CLI Matrix (`build/trin-ie12-uat/`)

All 11 scenarios ran offline via `uv run --no-sync bobp eval demo --scenario <s>`:

| Scenario | Correctness | Quality | Tokens | Time (s) | Key Notes |
|---|---|---|---|---|---|
| `good` | `PASS` | `100` | `16600` | `0.78` | `SYNTHETIC; scenario=good` |
| `repair` | `PASS` | `100` | `26076` | `0.85` | `SYNTHETIC; scenario=repair; repairs=1` |
| `wrong` | `FAIL` | `100` | `16698` | `0.80` | `failing=touch,transitive,point_bridge,late_bridge,+1` |
| `crash` | `FAIL` | `100` | `14899` | `0.78` | `failing=empty,single,unordered,touch,+26` |
| `timeout` (`--timeout 0.5`) | `FAIL` | `100` | `14271` | `1.30` | `SYNTHETIC; scenario=timeout; timeout` |
| `exhausted` | `FAIL` | `100` | `37536` | `0.88` | `repairs=2; failing=touch,transitive,point_bridge,late_bridge,+1` |
| `bad-json` | `ERROR` | `N/A` | `6036` | `0.80` | `JSONDecodeError...; no-scan` |
| `truncated` | `ERROR` | `N/A` | `6060` | `0.72` | `ValueError: truncated: model output hit token limit; no-scan` |
| `api-error` | `ERROR` | `N/A` | `4762` | `0.77` | `RuntimeError: simulated provider API error; no-scan` |
| `missing-usage` | `PASS` | `100` | `N/A` | `0.77` | `SYNTHETIC; scenario=missing-usage; no-usage` (JSON `total_tokens: null`) |
| `missing-scan` | `ERROR` | `N/A` | `14188` | `0.81` | `exit 1; no-scan` (JSON `quality: null`) |

Every output printed `[SYNTHETIC — mockllm/model, not a live benchmark]` in the header, `SYNTHETIC` in the row Notes, and a copy-pasteable `inspect view --log-dir <dir>` hint. `bobp eval report --log-dir build/trin-ie12-uat/logs-missing-usage` matched `demo` output identically.

## Non-Blocking Notes & Cross-Role Flags

1. **Tank (`IEVAL-2.2`) — `Makefile` `--extra evals` gap (confirmed live):** `Makefile:169` (`install`), `181` (`test`), and `184` (`test-q`) pass `--extra dev` without `--extra evals`. Before our eval test run, `importlib.util.find_spec('inspect_ai')` was `False` because Neo's `bobp make test` uninstalled all 78 `evals` packages (`build/build.out` shows the uninstall list). Running `uv run --extra dev --extra evals pytest` reinstalled 78 packages in 102ms from cache. Consider updating `test`/`test-q` or adding a dedicated `test-evals` target and documenting in `docs/SDLC.md`.
2. **Code size & quality (`bobp/eval/`, 1,888 LOC):** `__init__.py` (313), `snapshot.py` (385), `checks.py` (432), `workflow.py` (477), `report.py` (245), `tasks/interval_merge.json` (36). Larger than the ARCH ~550 LOC estimate, but clean, strict-DAG, well-factored, lazy-imported, and easily testable. Minor duplication of `_reject_dups` JSON hook in `checks.py:139` vs `snapshot.load_json_strict` (acceptable to keep both as independent leaf modules).
3. **Minor temp-dir hygiene (`bobp/eval/checks.py:305`):** `tempfile.TemporaryFile()` omits `dir=scratch_root`, so POSIX uses unlinked anonymous files in `/tmp` (auto-removed on close, never visible on disk). Easy optional change to `dir=tmp_dir` or `dir=scratch_root`.
4. **Observation on bare `bobp eval run --models mockllm/model` (without `--scenario`):** Returns `ERROR` / `JSONDecodeError` because `mockllm/model`'s default unconfigured text is not JSON (expected; `demo` attaches `custom_outputs`). Worth a note in docs/UX if Smith checks `run` directly.
5. **`.venv` state after UAT:** `.venv` currently has `--extra dev --extra evals` (`inspect-ai 0.3.298`) installed. Temporary symlink `build/trin-ie12-uat/sym-templates` was removed; evidence logs/JSON remain under `build/trin-ie12-uat/`.
