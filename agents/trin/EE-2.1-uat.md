# EE-2.1 UAT Report — `phase-1-core-orch` (`EE-1.1`..`EE-1.3`)

- **Verdict:** **PASS** (re-verify closed `D1` and `D2`; `D3` deferred to `EE-3.3`)
- **Date / Reviewer:** 2027-01-01 / Trin (QA Guardian & Lead SDET)
- **Task:** `EE-2.1` (`phase-2-core-orch-gates`, Step 1 — Phase 1 UAT, attempt 2 re-verify)
- **Trace:** `STORY-EE-1..3`; Switch Gate 2b Checks #1, #2, #4, #5, #8, #9; `G2-P5`, `G2-P6`; `ECLI-3.2` carry-forwards
- **Environment:** Linux, Python `3.15.0`, `pytest 9.2.0` (100% offline — zero live LLM calls, zero network fetches)

## Re-Verify Summary (`D1` & `D2` Closed)

| Check | Command / Source | Result |
|---|---|---|
| Re-verify targeted suite | `uv run bobp make test-q ARGS="-k 'trace_annotate or eval_orchestrator or eval_checks or eval_scenarios or eval_workspace or eval_cli or tools_config' -rs"` | **73 passed, 521 deselected, 133 subtests passed in 2.44s** (exit `0`, `build/build.out`) |
| Mirror parity | `uv run bobp diff .` | **Clean** (`Done.`, exit `0`) |
| `D1` JSON-quoted & midpoint redaction | Adversarial probe on `trace_annotate.redact_secrets` | **CLOSED** — `{"api_key": [REDACTED]}`, `{"password": [REDACTED]}`, `{"access_token": [REDACTED]}`, `{"client_secret": [REDACTED]}`, `{"token": [REDACTED]}`, `{'api_key': [REDACTED]}`, `{"OPENAI_API_KEY": [REDACTED]}`, `{"nested": {"secret": [REDACTED]}}`; benign `{"total_tokens": 123}` and `{"prompt_tokens": 456}` untouched; midpoint >16 KiB `sk-ant-` (`redacted=True`, `len=16388`), midpoint JSON password (`redacted=True`, `len=16385`), 200k tail `sk-ant-` (`redacted=True`, `0.0328s`), 50k adversarial key (`0.0085s`). |
| `D2` quadratic/optional-wrapped ReDoS | Adversarial probe on `orchestrator.validate_regex_pattern` (`SIGALRM`) | **CLOSED** — all 5 reported repros (`a+(?:b+|c+)a+`, `(?:(?:a|b)+)?c`, `([a-z]+)?c`, `a+b+`, `a+b+c+`) plus 10 extra variants (`(\d+)+`, `(?:a*){0,1}b`, `(?:a{2,})?b`, `(a+){1,1}b`, `a{1,}b{1,}`, `a+foo+b`, `a+(?:b|c)+`, `(?i)(?:x+)+`, `(?:[a-z]+)?(?:[0-9]+)?z`, `foo\|a+b+`) rejected with exit `2`. Anchored/prefixed safe patterns (`^a+b+$` `0.0011s`, `^(foo\|bar)+` `0.0018s`, `\bact\s*1\s+(complete\|done)\b` `0.0008s`, `^ERROR:\s+\w+` with `flags=["m"]` `0.0002s`, `xa+b+` `0.0009s–0.0011s`, `xa+(?:b+\|c+)a+` `0.0027s`) remain allowed and fast on 50k chars. |

*Non-blocking notes carried forward:* `D3` (`ECLI-3.2` Note-4: `bobp/eval/__init__.py:222` `argv!r`, `bobp/eval/report.py:247` `is_junction(direct.parent)`) deferred to `EE-3.3`. Minor FYI for Switch Gate 5a (`trace_annotate.py:251-252`): for inputs >`MAX_REDACT_RAW_LEN` (256 KiB), trimming `head_pad[:half]` after padded redaction can slice a `[REDACTED]` marker itself without leaking the secret. Also `{"token": 12345}` redacts numeric `"token"` values while `total_tokens`/`prompt_tokens` stay intact.

## Initial Run Summary Evidence (Preserved for Audit)

| Check | Command / Source | Result |
|---|---|---|
| Targeted Phase 1 suite | `uv run bobp make test-q ARGS="-k 'trace_annotate or tools_config or _tools or eval_checks or eval_scenarios or eval_workspace or eval_orchestrator or orchestrator or eval_cli' -rs"` | **75 passed, 519 deselected, 154 subtests passed in 2.53s** (exit `0`, `build/build.out`) |
| Orchestrator verbose run | `uv run --python 3.15 --managed-python --extra dev pytest --basetemp=build/pytest-trin-ee21 tests/test_eval_orchestrator.py -vv -rs` | **7 passed, 28 subtests passed in 0.43s** (exit `0`; Neo's `uuuuuuuuuuuuuuuu` note confirmed harmless pytest subtest progress output) |
| Mirror parity | `uv run bobp diff .` | **Clean** (`Done.`, exit `0`) |
| Real CLI setup probe | `uv run bobp eval setup` | **Exit `0`** — all 8 real binaries resolved (`claude`, `codex`, `gemini`, `uv`, `uvx`, `git`, `make`, `gitleaks`) |
| Real CLI help probe | `uv run bobp trace-annotate --help` | **Exit `0`** |
| Protected files untouched | `git diff --stat -- bobp/tools/_hook_layout.py bobp/__init__.py bobp/eval/__init__.py bobp/eval/report.py` | **0 lines changed** (`_hook_layout.py`, `bobp/__init__.py`, `__init__.py`, `report.py` untouched) |

*Note on host baseline:* `tests/test_windows_portability.py:628` was flagged by Neo as an unrelated pre-existing host `mise` shim issue (`node` default unset) and was not re-run in this bounded Phase 1 UAT.

## Acceptance Matrix (`EE-2.1`)

| # | Criterion | Status | Evidence & Notes |
|---|---|---|---|
| 1 | `_tools.py` `uvx` non-cwd lookup (`SEC-019`) | **PASS** | `KNOWN_TOOLS["uvx"] == ("uvx",)`; real `_tools.resolve("uvx")` -> `('/home/drusifer/.local/bin/uvx', 'PATH')`; planted-cwd unit test passed. |
| 2 | `trace_annotate.py` 5 existing + 2 new rules & sync | **PASS** | `AP-SKILL-RELOAD`, `AP-MAKE-BYPASS`, `AP-RAW-VENV`, `AP-MAKE-PIPE`, `AP-DUP-READ`, `AP-SHELL-REWRITE`, `AP-PERMISSION-DENIAL` present; `bobp/tools/trace_rules.json` byte-identical to `agents/tools/trace_rules.json`; `uv run bobp diff .` clean; zero `bobp.eval` imports. |
| 3 | `trace_annotate.py` FIFO/symlink rejection | **PASS** | `load_rules`, `parse_session`, `find_project_dir`, `sessions_for_date` reject symlinks/FIFOs safely; `write_text_safely` atomically replaces symlink leaf without touching target (`real_content: KEEP`, `is_symlink after: False`). |
| 4 | `trace_annotate.py` HTML/JS escaping | **PASS** | `autoescape=True`, strict CSS `#hex` color validation, JS-string `onclick` escaping, safe `<script>` JSON encoding verified by `test_render_html_autoescapes_and_js_escapes_onclick`. |
| 5 | `trace_annotate.py` `MAKE_PIPE_RE` 50k ReDoS | **PASS** | Passed 50k-char adversarial inputs under 2s `SIGALRM` (0 skips). |
| 6 | `trace_annotate.py` secret redaction before truncation (Check #7/#8) | **PASS (`D1` CLOSED)** | Initial run failed on JSON-quoted keys and >16 KiB midpoint split. Re-verify confirms optional closing quote `["']?` + pre-cap redaction close both while keeping `total_tokens`/`prompt_tokens` intact. |
| 7 | `workspace.py` Bob vs zero-`bobp` `--control` | **PASS** | Control omits `.venv`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.agents`, `agents`, `task.md`, and `bobp`/`Skill`/`Agent` allow rules while keeping `Makefile`, `README.md`, `PROJECT_BRIEF.md`, and `Bash(make *)`. |
| 8 | `workspace.py` `OQ-5` `permissions.deny` anchors | **PASS** | Includes `//<repo_root>/**`, `//<evaluator_root>/**`, `/eval_logs/**`, `/.venv/**`, `Edit/Write(/.claude/**)`, `~/.ssh/**`, `~/.aws/**`, `~/.config/**`, `~/.claude/**`, `Read(~/.codex/**)`, `Read(~/.gemini/**)`, `Bash(git push *)`; core `bobp/tools/_hook_layout.py` untouched. |
| 9 | `0o700`/`0o600` canary isolation & `OQ-6` Option B (Check #2) | **PASS** | `secrets.token_hex(16)` (`^BOBP_CANARY_[0-9a-f]{32}$`), `0o700` dirs, `0o600` `canary.json` / `eval_logs/*` / `.claude/settings.local.json`; deterministic path (no `canary_store_path` in `eval_meta.json`); `resolve_hidden_suite_dir(..., required=True)` exits `1` when repo-only suite absent. `checks.load_meta_json` rejects bool/`3`/dup keys and accepts `(1, 2)`. |
| 10 | `ECLI-3.2` carry-forwards (Check #4) | **PASS (Notes 1–3) / OPEN (`D3` Note-4)** | Note-1 (`_read_stdout_for_tokens` `open_nofollow` + `fstat` symlink/FIFO safe), Note-2 (streaming `MAX_ARCHIVE_BYTES` abort), Note-3 (`--model` leading `-`/control-char rejection) all verified. Note-4 (`__init__.py:222`, `report.py:247`) remains open (untouched Phase 1 files; non-blocking). |
| 11 | `codex`/`gemini` fail-closed guards (Check #9) | **PASS** | `codex exec resume` keeps `-c sandbox_mode="<mode>"`, fails closed on non-zero exit (single call, no retry/bypass), records `codex_resume_sandbox: "unverified_override"`. `gemini` rejects bare `"latest"`, validates `session_id`, and uses `--list-sessions` diff. `G2-P6` defaults match (`acceptEdits`, `workspace-write`, `default`). |
| 12 | `orchestrator.py` rule validation & single-pass `$VAR` (`G2-P5`) | **PASS** | Strict JSON (dup keys/IDs rejected), bad bounds/action/event/field exit `2`, unknown/braced `$VAR` exit `2`, `$$` escape and single-pass non-recursive expansion verified. |
| 13 | `orchestrator.py` overlapping-branch & quadratic 50k ReDoS (Check #5) | **PASS (`D2` CLOSED)** | Initial run allowed 5 unanchored quadratic patterns that timed out on 20k–50k `'a'` chars. Re-verify rejects all 5 (plus 10 extra variants) with exit `2`, while keeping anchored/prefixed safe patterns allowed and fast (`<= 0.0027s`). |
| 14 | `orchestrator.py` timeout/blocker kill, snapshots, `orchestration_log.jsonl` | **PASS** | Real `CmdStubTransport` timeout kills child; blocker at tail of 160 KiB output fires; `snapshot_workspace` skips symlink dir + FIFO (`files_copied=1`, `skipped=['link_dir', 'pipe.fifo']`) and enforces caps; `0o600` `orchestration_log.jsonl` hashes `session_id` + `reply`. |

## Defects History (Both Blocking Defects Closed on Re-Verify)

### `D1` (Medium — CLOSED) — JSON-quoted secret keys bypass `trace_annotate.redact_secrets`
- **Location:** `bobp/tools/trace_annotate.py:198-201` (`_SECRET_PATTERNS`) and `:208` (`_cap_head_tail` before redaction)
- **Expected (`STORY-EE-3` AC 6, Switch Checks #7/#8):** Secrets in JSON/JSONL `tool_input` dicts and captured log excerpts are redacted **before** truncation.
- **Observed (repro run via `uv run --python 3.15 --managed-python --extra dev python`):**
  - `trace_annotate.redact_secrets('{"api_key": "<synthetic-sk-value>"}')` -> `'{"api_key": "<synthetic-sk-value>"}'` (**NOT redacted**)
  - `trace_annotate.redact_secrets('{"password": "<synthetic-pw>"}')` -> `'{"password": "<synthetic-pw>"}'` (**NOT redacted**)
  - `trace_annotate.redact_secrets('{"access_token": "<synthetic-tok>"}')` -> `'{"access_token": "<synthetic-tok>"}'` (**NOT redacted**)
  - `trace_annotate.redact_secrets('{"client_secret": "<synthetic-cs>"}')` -> `'{"client_secret": "<synthetic-cs>"}'` (**NOT redacted**)
  - `trace_annotate.redact_secrets('{"token": "<synthetic-tok>"}')` -> `'{"token": "<synthetic-tok>"}'` (**NOT redacted**)
  - *(Also observed)* `redact_secrets(("a" * 8185) + "<synthetic-anthropic-key>" + ("b" * 9000))` leaves the `<synthetic-anthropic-prefix>` present because `_cap_head_tail(text, 16384)` slices at byte/char 8192 before running `_SECRET_PATTERNS`.
- **Root cause:** Line 198 matches `(?:api_?key|access_?token|auth_?token|client_?secret|secret|password|passwd)[ \t]*[:=][ \t]*` with no optional closing quote (`["']?`) before `[:=]`, and omits standalone `"token"` keys (note: verify narrow false-positive impact if adding `token`, e.g., match quoted JSON key `"token"\s*:\s*"..."` or keep `api_key`/`password`/`access_token`/`client_secret`/`auth_token`/`secret`/`passwd` with optional closing quote).
- **Minimal fix direction:** Allow optional closing quote `["']?` before `[ \t]*[:=]` in `_SECRET_PATTERNS` (and redact a bounded raw copy or handle the midpoint overlap before head+tail slicing), plus add unit tests in `tests/test_trace_annotate.py` covering JSON-quoted keys (`"api_key"`, `"password"`, `"access_token"`, `"client_secret"`) and midpoint-boundary secrets.

### `D2` (Low-Medium — CLOSED) — Unanchored quadratic ReDoS patterns bypass `orchestrator.validate_regex_pattern`
- **Location:** `bobp/eval/orchestrator.py:397-420` (`_check_ast_redos`)
- **Expected (Switch Check #5, `CWE-1333`):** Rule-table regex validation rejects quadratic backtracking traps so untrusted output up to 128 KiB (`window_text`) cannot stall orchestration.
- **Observed (repro with `SIGALRM`, `1s`–`2s` limit, Python `3.15.0`):**
  - `validate_regex_pattern(r"a+(?:b+|c+)a+")` -> **ALLOWED**; `.search("a"*20000 + "!")` **TIMEOUT (>2s)**
  - `validate_regex_pattern(r"(?:(?:a|b)+)?c")` -> **ALLOWED**; `.search("a"*20000 + "!")` **TIMEOUT (>2s)**
  - `validate_regex_pattern(r"([a-z]+)?c")` -> **ALLOWED**; `.search("a"*50000 + "!")` **TIMEOUT (>1s)**
  - `validate_regex_pattern(r"a+b+")` -> **ALLOWED**; `.search("a"*50000 + "!")` **TIMEOUT (>1s)** (contrast anchored `^a+b+$`: `0.0010s`)
  - `validate_regex_pattern(r"a+b+c+")` -> **ALLOWED**; `.search("a"*50000 + "!")` **TIMEOUT (>1s)**
- **Root cause:**
  1. Line 397 checks `if max_c > 1 and in_repeat:` and propagates `in_repeat=(in_repeat or max_c > 1)`, so an optional wrapper `?` (`max_c == 1`) leaves `in_repeat=False` and admits `([a-z]+)?c` and `(?:(?:a|b)+)?c`.
  2. Unanchored patterns with multiple unbounded repeats (`MAXREPEAT`) trigger O(N^2) backtracking in CPython `re` even when their charsets are disjoint (`a+b+`, `a+(?:b+|c+)a+`).
- **Minimal fix direction:** Either (a) propagate `in_repeat` conservatively across optional wrappers (or reject unbounded repeats inside `?` when unanchored) and reject >1 unbounded repeat (`MAXREPEAT`) in an unanchored pattern (outside top-level `^`/`\A`), plus add alarm-guarded 50k mismatch tests for these exact patterns in `tests/test_eval_orchestrator.py`. *(Note: rule tables are evaluator-owned JSON, so runtime exploitability is lower than `D1`; still worth closing before Phase 2 Switch Gate 5a.)*

## Non-Blocking Notes & Observations

- **`D3` (Low/Info — `ECLI-3.2` Note-4 still open):** `bobp/eval/__init__.py:222` still prints `f"argv: {result['argv']!r}"` without `printable()`, and `bobp/eval/report.py:247` still omits `os.path.isjunction(direct.parent)` (neither file was modified in Phase 1).
- **Command substitution in `trace_annotate.classify_bash`:** `$(sed -i 's/a/b/' f.py)` and `` `sed -i 's/a/b/' f.py` `` return `[]` because `_scan_shell_tokens` treats them as ordinary words rather than nested command substitutions.
- **`parse_session` vs `permission_denials` seam:** `trace_annotate.annotate_events` flags `AP-PERMISSION-DENIAL` when `ev.get("permission_denied")` is truthy, while `parse_session` (`trace_annotate.py:654`) skips `type != "assistant"` so raw `result.permission_denials` records wait for Phase 3 `audit.py`.
- **`OQ-5` defense-in-depth note:** `workspace.py:319` matches Switch's `OQ-5` list verbatim (`Read(~/.codex/**)`, `Read(~/.gemini/**)`); adding `Edit`/`Write` denies on `~/.codex/**` and `~/.gemini/**` would align them with `~/.ssh`/`~/.aws`/`~/.config`/`~/.claude`.
- **Staged Phase 1 seam:** `workspace.py:886` temporarily keeps `prepare_workspace(..., scenario="interval-merge")` and `SCHEMA_VERSION = 1` for v1 `report.py` compatibility until Phases 3–5 land (`scenarios.DEFAULT_SCENARIO == "ledger"`, `load_eval_meta`/`load_run_meta` accept `(1, 2)`).
- **Gemini `--list-sessions` token regex:** `workspace.py:123` (`_GEMINI_SESSION_TOKEN_RE`) also matches ISO date tokens (e.g., `2027-01-02`), causing multi-token new lines to return `None` safely instead of guessing — confirm actual format on first owner-triggered live Gemini smoke.
- **Unmatched `permission_denied` + `default_action="STOP"`:** `orchestrator.py:1022` records `status: "completed"` with `stop_reason: "default_stop"`, `act1_completed: False`, `act2_completed: False`, `permission_denials_count: 1`. Downstream scorers must gate on `act1_completed`/`stop_reason`/`permission_denials_count` rather than `status` alone.
- **Pytest subtests stdout note:** Verified harmless — `pytest -vv tests/test_eval_orchestrator.py` prints `7 passed, 28 subtests passed in 0.43s` with no unexpected output.

## Re-Verification Plan (After Neo Fix)

1. Run `uv run bobp make test-q ARGS="-k 'trace_annotate or eval_orchestrator' -rs"` (expect 0 failures, new `D1`/`D2` regression tests passing under `SIGALRM`).
2. Re-run the exact inline JSON-redaction (`{"api_key": ...}`, `{"password": ...}`, `{"access_token": ...}`, `{"client_secret": ...}`, midpoint 16 KiB secret) and 5-pattern ReDoS probes.
3. Confirm `uv run bobp diff .` remains clean, then hand off to `@Switch *sec review EE-2.2`.
