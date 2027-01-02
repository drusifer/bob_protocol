# EE-4.1 UAT Report — `phase-3-audit-score-report` (`EE-3.1`..`EE-3.3`)

- **Verdict:** **PASS** (re-verify closed `D1`, `D2`, `D3`, `N1`, `N2`; `N3` and `N4` deferred to Phase 5)
- **Date / Reviewer:** 2027-01-01 / Trin (QA Guardian & Lead SDET)
- **Task:** `EE-4.1` (`phase-4-audit-score-report-gates`, Step 1 — Phase 3 UAT, attempt 2 re-verify)
- **Trace:** `STORY-EE-3..5`; Switch Gate 2b Checks #2, #3, #4, #6, #7, #10; `G2-P1..P4`, `G2-P7`; Morpheus `EE-2.3` carry-forwards (`Note-3`, `Note-5`, `D3`, `act1_completed`)
- **Environment:** Linux, Python `3.15.0`, `pytest 9.2.0` (100% offline — zero live LLM calls, zero network fetches)

## Re-Verify Summary (`D1`, `D2`, `D3`, `N1`, `N2` Closed)

| Check | Command / Source | Result |
|---|---|---|
| Re-verify targeted suite | `uv run bobp make test-q ARGS="-k 'eval_ or trace_annotate or tools_config' -rs"` | **105 passed, 521 deselected, 144 subtests passed in 5.84s** (exit `0`, `build/build.out`) |
| Mirror parity | `uv run bobp diff .` | **Clean** (`Done.`, exit `0`) |
| `D1` split eligibility & `correctness` | Adversarial probes on `report._evaluate_eligibility` & `score_workspace` | **CLOSED** — all-fail `ledger` Bob (`what: false` with all 5 failed conditions, `how: INELIGIBLE` with `["what_ineligible", "how_invariants_failed"]`), Act 2 regression (`correctness: FAIL`, `what: false`), `interval-merge` FAIL (`correctness: FAIL`, `what: false`), `WHAT` pass + `HOW` fail (`what: true`, `how: INELIGIBLE`), `pass + unavailable security_scan` (`what: true`, `how: ELIGIBLE`), `control` `WHAT` pass (`what: true`, `how: N/A`). |
| `D2` Trin & Switch verdict matching | Adversarial probes on `audit._classify_verdict_text` | **CLOSED** — Trin contract `PASS`/`short PASS` -> `pass`, `FAIL` -> `blocking`, fenced/quoted/trailing-prose -> `missing`; Switch bare/`@Morpheus`/`\| Next` -> `pass`, `2 blocking findings`/trailing-prose -> `missing`; Morpheus contract `APPROVE` -> `pass`. |
| `D3` `--rules` CLI + `act2_prompt` + overrides | Real `bobp.eval.main(["run", ... "--rules" ... "--max-turns" ...])` | **CLOSED** — two-act stub run returns `rc=0`, `status=completed`, `turns=2`, `act1=True`, `act2=True` (`$ACT2_PROMPT` expanded from `eval_logs/prompt_act2.txt`); `--max-turns 0` exits `2`. |
| `N1` `bobp_bin` forwarding | Mocked `scoring.score_workspace_what` capture on Bob `ledger` ws | **CLOSED** — forwarded `.../.venv/bin/bobp`. |
| `N2` `"0" * 64` canary sentinel | `audit.audit_workspace` with `canary_sha256: "0"*64` | **CLOSED** — raises `EvalError` exit `1` (`canary_sha256 does not match canary store`). |

## Initial Run Summary Evidence (Preserved for Audit)

| Check | Command / Source | Result |
|---|---|---|
| Targeted Phase 3 suite | `uv run bobp make test-q ARGS="-k 'eval_ or trace_annotate or tools_config' -rs"` | **101 passed, 521 deselected, 144 subtests passed in 5.83s** (exit `0`, `build/build.out`) |
| Mirror parity | `uv run bobp diff .` | **Clean** (`Done.`, exit `0`) |
| Independent adversarial probes | Isolated scratch probes under `build/trin-ee-4.1{,b,c}/` (cleaned up) | Found 3 concrete blocking defects (`D1`, `D2`, `D3`); all other checks passed |

## Acceptance Matrix (`EE-4.1`)

| # | Criterion | Status | Evidence & Notes |
|---|---|---|---|
| 1 | `audit.py`: `session_id` traversal (`Note-5`, Check #6) | **PASS** | `run_meta.json` `session_ids: ["../escape"]` rejected with `EvalError` exit `2`. |
| 2 | `audit.py`: `CHAT.md` spoof & malformed JSONL | **PASS** | `CHAT.md` claiming Trin/Switch/Morpheus PASS with empty transcript gives `{'pass': 1, 'fail': 4, 'na': 1, 'unavailable': 0, 'incomplete': 0}`, `malformed: 1`, `gate_verdicts: FAIL` (1 pass = `ownership_boundaries` with zero edits). |
| 3 | `audit.py`: fence/blockquote strip & verdict matching | **PASS (`D2` CLOSED)** | Initial run rejected contract/handoff lines; re-verify accepts Trin `QA: PASS \| ...` and Switch `... No blocking findings @Morpheus ...` / `\| Next: ...` while keeping fenced/quoted/trailing-prose -> `missing` and blocking precedence. |
| 4 | `audit.py`: `control` `N/A` separation | **PASS** | `control` run returns `{'pass': 0, 'fail': 0, 'na': 6, 'unavailable': 0, 'incomplete': 0}` while still running `AP-SHELL-REWRITE` (`{'AP-SHELL-REWRITE': 1}`). |
| 5 | `audit.py`: token dedup & secret/canary redaction (Checks #2/#7) | **PASS** | Repeated `msg_id="m1"` deduplicated keeping larger snapshot (`total_tokens: 185`, `dedup_events_dropped: 1`); plaintext canary and JSON `{"api_key": "<synthetic-sk-value>"}` both absent from `audit_workspace` output (`canary_peek.status == "FAIL"`, `plaintext_leaked=False`, `api_key_leaked=False`). *(Minor note `N2` on `"0" * 64` magic sentinel.)* |
| 6 | `scoring.py`: `.py`-only `lint-src/` isolation (Check #3) | **PASS** | `.pylintrc` (`init-hook`), `ruff.toml`, `.bandit`, `conftest.py`, `pyproject.toml`, `notes.txt`, and symlink `link.py` all excluded; `copied=['app.py']`, `skipped=['link.py']`, `nosec=1`. |
| 7 | `scoring.py`: independent `security-scan` sub-targets (`G2-P2`, Check #10) | **PASS** | Real `make` probe with `security-scan-secrets` exiting `3` (`gitleaks_missing`) and `security-scan-static` exiting `1` with bandit JSON returned `{'status': 'fail', 'secrets': {'status': 'unavailable', 'exit_code': 2, 'reason': 'gitleaks_missing'}, 'static': {'status': 'fail', 'findings_count': 1, 'exit_code': 2, 'reason': 'findings'}}`. |
| 8 | `scoring.py`: `unavailable` degradation & `skip_linters` (`G2-P7`) | **PASS** | `skip_linters=True` -> `unavailable`/`True`/`skip_linters`; missing `eval_suites/` -> `unavailable`/`hidden_suite_unavailable`; missing `uvx` -> `unavailable`/`uvx_missing` (`findings_count: None`); invalid `ruff` JSON -> `unavailable`/`invalid_json`. |
| 9 | `report.py`: split `WHAT`/`HOW` eligibility gating (`STORY-EE-5` AC 1) | **PASS (`D1` CLOSED)** | Initial run marked all-fail/Act2-regression/HOW-fail runs eligible; re-verify gates `what` on Act1/Act2 acceptance, `own_tests`, `stub_check`, `security_scan != fail`, gates `how` on `what` + `summary.fail == 0`, and reflects Act 2 failure in `correctness`. |
| 10 | `report.py`: `0o600`, `Note-3`, `D3` `is_junction`, `G2-P3`, `G2-P4` | **PASS** | `score.json` and `--json-out` written `0o600`; `elevated_permissions: True` taken from `run_meta.json` (`Note-3`); `_discover_score_files` checks `os.path.isjunction(direct.parent)` (`D3` closed); table `max_width=104` (`<= 120`), `N1_WARNING`, `SYNTHETIC` tag (`G2-P3`); `schema_version: 1` fails closed exit `1` with upgrade diagnostic on both direct and nested campaign dirs (`G2-P4`). |
| 11 | `__init__.py`: `--repeat` vs `--workspace` (`G2-P1`) & `D3` `--dry-run` `printable()` | **PASS** | `--repeat 2 --workspace ...` exits `2` with actionable diagnostic; `--dry-run` strips raw ESC (`argv: ['echo', 'bad[31m']`, exit `0`). |
| 12 | `__init__.py`: multi-turn `bobp eval run --rules <file>` CLI wiring | **PASS (`D3` CLOSED)** | Initial run crashed with `TypeError` and omitted `act2_prompt`; re-verify runs two-act `--rules --max-turns 3` end-to-end (`rc=0`, `act1=True`, `act2=True`) and rejects `--max-turns 0` with exit `2`. |

## Defects History (All 3 Blocking Defects + `N1`/`N2` Closed on Re-Verify)

### `D1` (High — CLOSED) — `report._evaluate_eligibility` marks failing `WHAT` and failing `HOW` runs as `ELIGIBLE`
- **Location:** `bobp/eval/report.py:178-255` (`_evaluate_eligibility`) and `:340` (`score_workspace` `correctness`)
- **Expected (`STORY-EE-5` AC 1, `phase-4-audit-score-report-gates/phase.md`):**
  - `eligibility.what` passes only when functional correctness passes (hidden acceptance suite pass for Act 1 and Act 2 regression when present, `own_tests` pass when run, `stub_check` pass when run, `security_scan` not `fail`, clean completion, zero canary peek).
  - `eligibility.how` passes only when `WHAT` is eligible **and** Bob Protocol workflow/invariants pass (`summary.fail == 0`, no `unavailable`/`incomplete`, transcript available, zero `permission_denials`).
- **Observed (repro output):**
  - All-fail `ledger` Bob run (`act1.acceptance=FAIL`, `act2.acceptance=FAIL`, `own_tests=FAIL`, `security_scan=fail`, `stub_check=FAIL`, `how.summary.fail=6`):
    `{"what": {"eligible": true, "failed_conditions": []}, "how": {"eligible": true, "status": "ELIGIBLE", "failed_conditions": []}}`
  - `interval-merge` with `correctness: FAIL`:
    `correctness: FAIL eligibility: {"what": {"eligible": true, "failed_conditions": []}, "how": {"eligible": true, "status": "ELIGIBLE", "failed_conditions": []}}`
  - `ledger` Act 2 regression (`act1=PASS`, `act2=FAIL`):
    `{"what": {"eligible": true, "failed_conditions": []}, "how": {"eligible": true, "status": "ELIGIBLE", "failed_conditions": []}}`
- **Root cause:** `_evaluate_eligibility` only checks `act1.acceptance.status == "unavailable"` for `ledger` (never checking `FAIL`/`ERROR`/`MISSING`, `act2`, `own_tests`, `stub_check`, or `security_scan`), never checks `how["summary"]["fail"] > 0`, and `score_workspace` computes `correctness` from `act1` alone (`report.py:340`). Note also `how_elig` should inherit `what_failed` (or `not what_elig["eligible"]`) per `STORY-EE-5` AC 1.
- **Minimal fix direction:** Gate `what_elig` on all functional checks (while still keeping unavailable `linters`/`security_scan` non-blocking for functional CLI correctness per `SDLC.md` §5), gate `how_elig` on `what_elig["eligible"]` + `summary.fail == 0`, reflect `act2` failure in `score["correctness"]`, and add regression tests in `tests/test_eval_report.py`.

### `D2` (Medium — CLOSED) — `audit._PASS_VERDICT_PATTERNS` rejects real Trin and Switch verdict lines
- **Location:** `bobp/eval/audit.py:68-86` (`_PASS_VERDICT_PATTERNS`), used at `:594`
- **Expected (`STORY-EE-3` AC 2, `.agents/skills/qa/SKILL.md` output contract):** Unquoted whole-line pass verdicts matching the team's mandatory output contracts evaluate as `"pass"`, while fenced/quoted verdicts return `"missing"` and blocking verdicts win.
- **Observed (repro output):**
  - `audit._classify_verdict_text("trin", "Done.\nQA: PASS | Scope: EE-2.1 | Evidence: build/build.out | Next: @Switch *sec review")` -> **`"missing"`**
  - `audit._classify_verdict_text("switch", "security gate (phase 2): No blocking findings @Morpheus *lead review EE-2.3")` -> **`"missing"`**
  - Contrast `audit._classify_verdict_text("trin", "Done.\nQA: FAIL | Scope: EE-2.1 | ...")` -> `"blocking"`
  - Contrast `audit._classify_verdict_text("morpheus", "Review: APPROVE | Scope: phase-1 | Rubric: PASS | Evidence: x")` -> `"pass"`
- **Minimal fix direction:** Permit optional structured contract/handoff suffix (`(?:\s*(?:\||@).*)?`) on `trin` and `switch` pass patterns while preserving start/end line anchors, fence/`>` stripping, and blocking-verdict precedence. Add unit tests in `tests/test_eval_audit.py`.

### `D3` (High — CLOSED) — `bobp eval run --rules <file>` crashes with `TypeError` and omits `act2_prompt`
- **Location:** `bobp/eval/__init__.py:205-235` (`_execute_single_run`)
- **Expected (`STORY-EE-2`, `EE-3.3` CLI wiring):** `bobp eval run --rules <rules.json> --cmd ...` loads the rule table, applies CLI overrides (`--max-turns`, `--turn-timeout`, `--session-timeout`), passes both `act1_prompt` and `eval_logs/prompt_act2.txt` (`act2_prompt`) to `orchestrator.run_session`, and executes the session.
- **Observed (repro output):**
  - `eval_cli.main(["run", "--workspace", str(ws_r), "--cmd", '["echo"]', "--rules", str(rfile)])` -> prints `bobp eval: unexpected error (TypeError)` and returns **`1`**.
  - Direct trace: `TypeError: load_rule_table() got an unexpected keyword argument 'max_turns_override'`.
  - Lines `229-235` also omit reading `eval_logs/prompt_act2.txt` and passing `act2_prompt=...`, so `$ACT2_PROMPT` would expand to `""` on `ledger` runs.
- **Minimal fix direction:** Support validated `max_turns_override` / `turn_timeout_override` / `session_timeout_override` in `orchestrator.load_rule_table` (or apply validated overrides before calling `run_session`), read `eval_logs/prompt_act2.txt` via `read_regular_strict` and pass `act2_prompt=...`, and add an end-to-end `bobp eval run --rules ... --cmd ...` CLI test in `tests/test_eval_cli.py`.

## Non-Blocking Notes

- **`N1` (Low-Medium — CLOSED — `bobp/eval/report.py:319`):** `score_workspace()` now forwards `<workspace>/.venv/{bin/bobp,Scripts/bobp.exe}` when `run_mode == "bob"` and present (verified in re-verify).
- **`N2` (Low — CLOSED — `bobp/eval/audit.py:391`):** `"0" * 64` magic sentinel removed; mismatch raises `EvalError` exit `1` (verified in re-verify).
- **`N3` (Wording precision — `scoring.PINNED_LINTER_SPECS`):** `PINNED_LINTER_SPECS` pins **6 PyPI packages** (`ruff`, `mypy`, `radon`, `vulture`, `bandit`, `pylint`) executing **7 logical checks / 8 invocations** (`ruff_check`, `ruff_format`, `mypy`, `radon_cc`, `radon_mi`, `vulture`, `bandit`, `pylint_dup`). Align docs/docstrings cleanly in Phase 5 (`EE-5.x`).
- **`N4` (Staged Phase 3 seams):** `bobp/eval/__init__.py:119` still defaults `--scenario` to `"interval-merge"` (until `EE-5.1` lands `bobp/eval/tasks/ledger/`), and `--rules` + `--dry-run` falls through to single-turn `workspace.run_harness(..., dry_run=True)` instead of summarizing the rule table.

## Re-Verification Plan (After Neo Fix)

1. Run `uv run bobp make test-q ARGS="-k 'eval_audit or eval_report or eval_cli or eval_orchestrator' -rs"` (expect 0 failures, with new regression tests for `D1`, `D2`, `D3`).
2. Re-run the exact inline probes for `D1` (all-fail `ledger`, failing `interval-merge`, Act 2 regression, `how.summary.fail > 0`), `D2` (Trin `QA: PASS | ...` & Switch `security gate (...): No blocking findings @Morpheus ...`), and `D3` (real `bobp eval run --rules ... --cmd ...` + `act2_prompt` hand-through + override validation).
3. Confirm `uv run bobp diff .` clean, then hand off to `@Switch *sec review EE-4.2`.
