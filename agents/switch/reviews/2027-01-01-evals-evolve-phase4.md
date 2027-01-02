# Security Review: `evals-evolve` — `phase-3-audit-score-report` Gate 5a (`EE-4.2`)

- **Verdict:** No blocking findings
- **Date / reviewer:** 2027-01-01 / Switch
- **Target and version:** Uncommitted `evals-evolve` Phase 3 diff (`EE-3.1`..`EE-3.3`, plus `D1`/`D2`/`D3`/`N1`/`N2` fixes, repo base `bobp 0.9.2`, branch `main`): `bobp/eval/audit.py`, `bobp/eval/scoring.py`, `bobp/eval/report.py`, `bobp/eval/__init__.py`, `bobp/eval/orchestrator.py` (`load_rule_table` override validation), and tests (`tests/test_eval_{audit,scoring,report,cli}.py`).
- **Assurance level:** L2 standard — parses untrusted main/subagent JSONL transcripts, loads external `.evaluator/` canary tokens, runs 6 `uvx`-backed static-analysis packages (7 logical checks / 8 invocations), executes repo-only hidden CLI acceptance `pytest` and agent-authored `own_tests`/`stub_check` subprocesses, redacts secrets/canaries, and produces `0o600` `score.json` v2 and cohort reports. Not L3 because live CLI harnesses run under user-session trust (`ADR-ECLI-3`).
- **Findings:** 0 blocking (0 Critical, 0 High, 0 Medium); 7 non-blocking Low/Info hardening notes and deferred `N3`/`N4` documented below (no standalone `_template_SECURITY_FINDING.md` files required).
- **Related work:** `agents/switch/reviews/2027-01-01-evals-evolve-design.md` (Gate 2b Checks #2, #3, #4, #6, #7, #10), `agents/switch/reviews/2027-01-01-evals-evolve-phase2.md` (`Note-3`, `Note-5`, `D3`), `agents/trin/EE-4.1-uat.md` (**PASS**, `D1`–`D3`, `N1`–`N2` closed).

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Morpheus | Execute `EE-4.3` (`*lead review EE-4.3`) architecture/DAG/schema review for `phase-3-audit-score-report` | Immediately (Gate 5a cleared) |
| Neo | Resolve deferred `N3` (6 PyPI packages / 7 logical checks / 8 invocations wording) and `N4` (`--scenario` default `"ledger"` + `--rules --dry-run` summary) in Phase 5; optionally address minor Notes A–G below during polish | Phase 5 / next polish pass |
| Switch | Run Phase 5/6 Gate 5a covering `bobp/eval/tasks/ledger/` (incl. `workspace_Makefile.in` `--no-git` scope, `--ignore-nosec`, non-`PATH` probes), repo-only `eval_suites/ledger/hidden/`, and offline fixture secret hygiene | Phase 6 gate |
| Tank | Track pre-existing `security-scan-secrets` `--ignore-gitleaks-allow` / untracked-file coverage and `security-scan-sast` gap | Before release / next SDLC update |

## Scope and Threat Model

- **In scope:** Full manual line-by-line audit of `bobp/eval/audit.py`, `bobp/eval/scoring.py`, `bobp/eval/report.py`, `bobp/eval/__init__.py`, and `bobp/eval/orchestrator.py:690-770` against Design Gate 2b Checks #2, #3, #4 (`D3` + `stub-check`), #6 (`Note-5`), #7, #10, and `Note-3` (`elevated_permissions` from `run_meta.json`); `uv run bobp make -vv security-scan`; verification of untouched `bobp/tools/_hook_layout.py` and `bobp/__init__.py`; zero back-imports from `bobp/tools/` into `bobp.eval`; manual dangerous-symbol and secret-literal checks over new/modified Phase 3 code and tests.
- **Out of scope:** `bobp/eval/tasks/ledger/workspace_Makefile.in` and `eval_suites/ledger/hidden/` (not yet added; land in Phase 5 and audited in Phase 6 Gate 5a), live/paid LLM runs, and Windows runtime execution (reviewed statically).
- **Assets worth protecting:** Host credentials (`*_API_KEY`/`*_TOKEN`/`*_SECRET`, `SSH_AUTH_SOCK`, `~/.claude/projects/`), host execution integrity during `bobp eval score` (preventing `.pylintrc` `init-hook` / `load-plugins`, `mypy` plugins, or `ruff`/`bandit`/`vulture` suppression configs), `.evaluator/` plaintext canary confidentiality, `score.json` v2 / cohort provenance integrity, and terminal output integrity.
- **Entry points and trust boundaries:** CLI flags (`--transcript-dir`, `--tes-file`, `--suite-dir`, `--rules`, `--max-turns`, `--turn-timeout`, `--session-timeout`, `--repeat`, `--workspace`, `--dir`, `--json-out`, `--skip-linters`, `--offline`), `run_meta.json["session_ids"]`, main/subagent JSONL transcripts, agent-authored `.py`/dotfiles/`tests/`/`Makefile` in snapshots and workspaces, `uvx` linter subprocesses, hidden `pytest` subprocesses, and `score.json` files read back by `report`.
- **Threats considered (`STRIDE` + matched standards from `sec/references/practices.md`):**
  - *STRIDE — Spoofing / Tampering:* `CHAT.md` self-claims spoofing execution; fenced/quoted verdicts spoofing gate pass; `"0" * 64` magic canary bypass (`N2` closed); `eval_meta.json` `canary_store_path` redirection; `session_id` path traversal (`Note-5` closed); `.pylintrc`/`ruff.toml`/`.bandit`/`# nosec` linter subversion (`lint-src/` isolation); `elevated_permissions` cohort spoofing (`Note-3` closed).
  - *STRIDE — Information disclosure / Terminal injection:* Plaintext canary or API keys leaking into `score.json`/reports (`redact_secrets` before truncation + `[REDACTED_CANARY]`); `0o644` file exposure (`0o700`/`0o600` on `score.json` and `--json-out`); control chars in `--dry-run` `argv` (`D3` closed); unrelated `~/.claude/projects/` session reads.
  - *STRIDE — Denial of service:* Planted symlinks/junctions/FIFOs in transcripts, `lint-src/`, `stub-check/`, and `_discover_score_files` (`D3` closed); unbounded reads (`16 MiB`/file, `64 MiB`/run, `256 KiB` TES, `1 MiB` meta); runaway subprocesses (`_run_bounded` timeout + `killpg(SIGKILL)`/`.kill()` + 64 KiB stream cap).
  - *STRIDE — Elevation of privilege / Supply chain:* Untrusted `.pylintrc` `init-hook` code execution during `score` (neutralized); host env leaking into `uvx`/hidden `pytest`/`own_tests`/`stub_check` (`_minimal_env` allowlist); `OQ-1` pinned `uvx` specs (`6` PyPI packages) + `--offline`; `OQ-6` Option B repo-only hidden suite; `SEC-019` non-cwd `find_tool("uvx")`.
  - *Standards applied:* **STRIDE**; **OWASP ASVS 5.0.0 (L2)**; **CWE Top 25 (2025)** (`CWE-22`, `CWE-59`/`61`, `CWE-78`/`88`, `CWE-94`, `CWE-117`, `CWE-200`/`532`, `CWE-276`, `CWE-400`/`770`, `CWE-427`); **SLSA 1.2** (`OQ-1` pinned specs, `OQ-6`, `uv.lock` 11 pkgs); **OWASP GenAI LLM Top 10 2026 & Agentic Top 10 2026** (LLM01/ASI01, LLM05, LLM06/ASI02, LLM10); **NIST SSDF SP 800-218 v1.1** (PW.7).
  - *Not applicable:* **OWASP Top 10:2025** web/API controls (local CLI tool, no server); **OWASP CI/CD** (zero `.github/workflows/` edits).

## Method and Coverage

- **Reviewed by:** Full manual line-by-line inspection of `bobp/eval/audit.py` (1,704 lines), `bobp/eval/scoring.py` (1,135 lines), `bobp/eval/report.py` (737 lines), `bobp/eval/__init__.py` (411 lines), and `bobp/eval/orchestrator.py:690-770`, plus review of `agents/trin/EE-4.1-uat.md`.
- **Mandatory entry checks:**
  - `gitleaks` at `/home/drusifer/.local/bin/gitleaks` (`8.26.0`); `.githooks/pre-commit` executable (`-rwxrwxr-x`, runs `gitleaks git --pre-commit --staged --redact --no-banner`); `git config --get core.hooksPath` = `.githooks`.
  - `agents/switch/accepted-risks.json` = `[]` (zero active risk acceptances, zero expiries).
- **Tool results:**
  - `uv run bobp make -vv security-scan` → **EXIT 0**:
    - `gitleaks detect --source . --no-banner`: `346 commits scanned. scanned ~57337453 bytes (57.34 MB) in 7.65s. no leaks found`
    - `pip-audit` via `tools/audit_gate.py --ecosystem python --requirements build/requirements-audit.txt --accepted agents/switch/accepted-risks.json --uvx "/home/drusifer/.local/bin/uvx"`: `Resolved 11 packages`, `audit gate passed at level 'high' (0 accepted advisories noted).`
  - Invariant checks (exit `0`):
    - `git diff --stat -- bobp/tools/_hook_layout.py bobp/__init__.py` → empty (0 lines changed; note `bobp/eval/orchestrator.py` is untracked `??`, inspected directly at `:690-770`).
    - `grep -rnE "bobp\.eval" bobp/tools/` → `NONE` (zero back-imports).
    - Dangerous-symbol grep (`shell=True`, `os.system`, `os.popen`, `eval(`, `exec(`, `pickle`, `yaml.load`) across `audit.py`, `scoring.py`, `report.py`, `__init__.py` → `NONE`.
    - Secret-literal grep across Phase 3 modules and tests → only synthetic test strings in `tests/test_eval_{audit,scoring,report}.py` (`sk-ant-...` / `sk-ant-secret`).
  - Test evidence reused (no code changed since `EE-4.1`): Trin `EE-4.1` re-verify **PASS** (`105 passed, 521 deselected, 144 subtests passed in 5.84s`, `uv run bobp diff .` clean; `D1`, `D2`, `D3`, `N1`, `N2` closed).
- **SAST coverage:**
  - `Python: GAP, no Python SAST scanner in make security-scan (audit.py, scoring.py, report.py, __init__.py, orchestrator.py:690-770 reviewed manually)`
  - `Makefile/sh: GAP, no Makefile/shell scanner in make security-scan (unchanged since EE-2.2)`
  - `JS/ESM: GAP, no JS SAST scanner in make security-scan (unchanged in Phase 3)`
- **Not covered:**
  - Working-tree secret scanning of untracked/modified files by `gitleaks` (pre-existing `security-scan-secrets` gap vs `scan-setup.md`; mitigated here by manual secret-prefix grep over Phase 3 code/tests, no real secrets found).
  - Phase 5 deliverables (`bobp/eval/tasks/ledger/*`, `eval_suites/ledger/hidden/*`, offline fixture suite) and live/Windows runtime checks.

## Area Checklist

| Area | What to check | Result |
|---|---|---|
| Input handling and injection | `shell=False` everywhere; `repr(str(stub_dir))` in `stub-check`; `validate_linter_pins` rejects leading `-`/whitespace/control chars; `load_rule_table` overrides validated via `_validate_positive_{int,float}`; `printable()` on `--dry-run` `argv` (`__init__.py:254-257`, `D3` closed); `--` before linter targets | Pass (Note-C Info on `entrypoint` backslash; Note-F Info on `timing.clock`) |
| Authentication and sessions | Zero API-key reading/forwarding/storing; `validate_session_id` enforced on every ID in `run_meta.json["session_ids"]` (`Note-5` closed); only run's own session transcripts opened (never unrelated `~/.claude/projects/` sessions) | Pass |
| Authorization and access control | `bobp/tools/_hook_layout.py` untouched; `D1` split `WHAT`/`HOW` eligibility gates enforced; `control` `HOW` = `N/A`; `elevated_permissions` sourced from `run_meta.json` (`Note-3` closed) and hashed into `cohort_id` | Pass |
| Secrets and cryptography | `gitleaks` 346 commits/0 leaks; deterministic canary path (never from `eval_meta.json`); `"0" * 64` sentinel removed (`N2` closed); `redact_secrets` before truncation + `[REDACTED_CANARY]` across `audit.py` and `report.py`; `canary_peek` scans `tool_input`, `assistant_text`, `tool_result` across conductor + subagents | Pass (Note-A Low on empty/non-str `meta_sha`) |
| Data protection and privacy | `score.json` and `--json-out` written `0o600`; `scratch_root` dirs `0o700`; `permission_denials`, `anti_patterns`, `tes_file`, and `report` rows sanitized via `_clean_excerpt`/`_sanitize_value` | Pass (Note-B Info `lint-src` `chmod` after write) |
| Error handling and logging | `schema_version: 1` fails closed exit `1` with upgrade hint (`G2-P4`); `unavailable`/`null` degradation on missing `uvx`/suite/invalid JSON; `--repeat > 1 --workspace` exits `2` (`G2-P1`); `skip_linters` provenance (`G2-P7`); `D2` fence/blockquote stripping + blocking precedence | Pass (Note-G Info `"offline"` substring match) |
| Dependencies and supply chain | Core `Jinja2>=3.1` only, dev `pytest`/`build` only; `uv.lock` 11 pkgs; `pip-audit` high PASS (0 accepted); `PINNED_LINTER_SPECS` pins 6 PyPI packages with `--offline` support (`OQ-1`); `SEC-019` `find_tool("uvx")`; `OQ-6` Option B `resolve_hidden_suite_dir` | Pass (`N3` wording precision -> Phase 5) |
| Configuration, build, and CI | Zero `bobp.eval` back-imports in `bobp/tools/`; zero `Makefile`/`pyproject.toml`/CI edits in Phase 3; `bobp make test` stays 100% offline | Pass |
| Files, processes, and network | `lint-src/` `.py`-only copy (excludes dotfiles, `.pylintrc`/`mypy.ini`/`pyproject.toml`/`ruff.toml`/`.bandit`/`setup.cfg`/`conftest.py`, leading `-`, symlinks/junctions) + `ruff --isolated`, `pylint --rcfile=<devnull>`, `mypy --config-file <devnull>`, `bandit -c <eval_cfg> --ignore-nosec` + stripped `_minimal_env`; `own_tests`, `hidden_acceptance` (`-I`), `stub_check` (`-I`) stripped env + timeout + `killpg` + 64 KiB cap; `is_junction(direct.parent)` (`D3` closed); transcript `open_nofollow | O_NONBLOCK | S_ISREG` + caps | Pass (Notes D, E Info) |
| Business logic and abuse cases | Token dedup by `(session_id, msg_id)` keeping largest snapshot; `CHAT.md` spoof rejected; `tes: null` unless `--tes-file`; `N1` `bobp_bin` forwarding closed; zero composite / `token × time` score | Pass (`N4` deferred to Phase 5) |

## Findings

| ID | Title | Severity | Status | Owner |
|---|---|---|---|---|
| No findings | — | — | — | — |

*Zero blocking (Critical/High/Medium) findings. Checks #2, #3, #4 (`D3` + `stub-check`), #6 (`Note-5`), #7, #10, and `Note-3` are all implemented and verified. Non-blocking polish notes below:*

## Root Causes and Recommendations

- **Note-A (Low — `bobp/eval/audit.py:389-391`):** `_load_canary_context` checks `if isinstance(meta_sha, str) and meta_sha:` before comparing `eval_meta["canary_sha256"]` against `canary.json`. If `eval_meta.json` holds `""` or a non-string under `"canary_sha256"`, the cross-check is skipped (internal `canary.json` self-hash still runs). Prefer `if "canary_sha256" in eval_meta and data.get("canary_sha256") != meta_sha: raise EvalError(..., exit_code=1)`.
- **Note-B (Info — `bobp/eval/scoring.py:338-341`):** `_copy_regular_tree` writes copied `.py` files with `target.write_bytes(data)` followed by `os.chmod(target, 0o600)`. Mitigated by freshly created `0o700` parent dirs; optional defense-in-depth is `os.open(..., O_CREAT | O_EXCL | O_NOFOLLOW, 0o600)` + `fchmod(0o600)` before writing. Also `_minimal_env` (`scoring.py:118`) filters empty/`.`/relative `PATH` entries; optionally drop `os.path.resolve(p) == Path.cwd().resolve()` for full `safe_which` symmetry.
- **Note-C (Info — `bobp/eval/scoring.py:913`):** `run_do_nothing_stub_check` validates `entrypoint` against `..`, leading `-`, and absolute paths; optionally also reject `"\\"` and assert `stub_path.resolve().is_relative_to(stub_dir.resolve())`.
- **Note-D (Info — `bobp/eval/scoring.py:1058,1117` & `report.py:390`):** Validate `scratch_root` via `checks.validate_path_chain` before `shutil.rmtree(scratch_root)` in `finally` blocks (protects against a tampered symlinked `eval_logs/`).
- **Note-E (Info — `bobp/eval/__init__.py:67-70`):** `_discover_repeat_workspaces` checks `islink`/`isjunction` on `entry` and `islink` on `meta`; add `not os.path.isjunction(meta.parent)` and `not os.path.isjunction(meta)` for parity with `report.py:_discover_score_files`.
- **Note-F (Info — `bobp/eval/report.py:478-479` & `audit.py:846`):** `score_workspace` passes `tokens` and `timing` (including `run_meta.get("clock")`) without `_sanitize_value` until `read_eval_report` re-reads them; wrap `timing["clock"]` in `_sanitize_text(..., limit=32)` for immediate `score.json` hygiene.
- **Note-G (Info — `bobp/eval/scoring.py:389-390`):** `"offline" in stderr.lower() and rc not in (0,)` could misclassify a legitimate finding whose stderr contains `"offline"` as `unavailable`/`offline_cache_miss` (safe fail-closed direction, never falsely passes).
- **Deferred items (`N3`, `N4` — Phase 5):** Align 6 PyPI packages / 7 logical checks / 8 invocations wording (`N3`), switch default `--scenario` to `"ledger"` once `bobp/eval/tasks/ledger/` lands, and add `--rules --dry-run` summary output (`N4`).
- **Pre-existing repo scan gaps (Tank):** `security-scan-secrets` omits `--ignore-gitleaks-allow` and working-tree/staged scans, and `security-scan-sast` is absent (`Python`/`Makefile`/`JS` GAP).

## Sign-off

- **Re-review needed:** Yes — Phase 6 Gate 5a (`workspace_Makefile.in`, `bobp/eval/tasks/ledger/*`, `eval_suites/ledger/hidden/*`, offline fixture suite secret hygiene, plus verification of `N3`/`N4` and optional Notes A–G).
- **Risk acceptance:** None required (`agents/switch/accepted-risks.json` is empty).
- **Verification:** `uv run bobp make -vv security-scan` EXIT 0 (`gitleaks` 346 commits / 0 leaks; `pip-audit` high over 11 pkgs / 0 accepted); `EE-4.1` Trin re-verify **PASS** (`105 passed, 144 subtests passed in 5.84s`, `D1`–`D3`, `N1`–`N2` closed); `uv run bobp diff .` clean; 0 lines changed in `_hook_layout.py` & `bobp/__init__.py`; 0 `bobp.eval` back-imports; dangerous-symbol and secret-literal checks clean.

SAST: Python: GAP, no Python SAST scanner in make security-scan (audit.py, scoring.py, report.py, __init__.py, orchestrator.py:690-770 reviewed manually); Makefile/sh: GAP, no Makefile/shell scanner in make security-scan (unchanged since EE-2.2); JS/ESM: GAP, no JS SAST scanner in make security-scan (unchanged in Phase 3)
security gate (phase 4): No blocking findings
Severity: Low | Verdict: No blocking findings | Owner: Morpheus
