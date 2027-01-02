# Security Review: `evals-evolve` — `phase-5-ledger-fixtures-docs` Gate 5a & Consolidated Checks #1–#10 (`EE-6.2`)

- **Verdict:** No blocking findings
- **Date / reviewer:** 2027-01-02 / Switch (re-verify closing `SEC-029`; initial review 2027-01-01)
- **Target and version:** Uncommitted `evals-evolve` Phase 5 deliverables (`EE-5.1`, `EE-5.2`, `EE-6.1` `D1`–`D3` fixes), `SEC-029` remediation (`tests/test_trace_annotate.py`, `agents/trin/`, `Makefile`, `.githooks/pre-commit`, `docs/SDLC.md`), and full consolidated Design Gate 2b Check #1–#10 sign-off (repo base `bobp 0.9.2`, branch `main`): `bobp/eval/tasks/ledger/*`, `eval_suites/ledger/hidden/*`, `tests/test_eval_fixtures.py`, `bobp/eval/scoring.py`, `bobp/eval/audit.py` (`Note-A`), `bobp/eval/scenarios.py` & `bobp/eval/__init__.py` (`N4`), `bobp/eval/workspace.py`, `dist/bobp-0.9.2-{py3-none-any.whl,tar.gz}`, `Makefile`, `.githooks/pre-commit`, `pyproject.toml`, `MANIFEST.in`, `bobp/tools/_tools.py`, and `docs/SDLC.md`.
- **Assurance level:** L2 standard — final pre-close security gate for the zero-extra Two-Act CLI evaluation harness (`bobp/eval/`), hidden black-box acceptance suite (`OQ-6` Option B), ephemeral workspace `Makefile` (`--no-git` scoped), `uvx` linter runner, and distribution archives. Not L3 because live CLI harnesses run under user-session trust (`ADR-ECLI-3`).
- **Findings:** 1 total: Critical 0, High 0 open (1 closed: [SEC-029](file:///home/drusifer/Projects/bob_protocol/agents/switch/findings/2027-01-01-gitleaks-hard-block-t3-checkpoints.md) — working-tree synthetic literals removed + owner-approved `gitleaks git` Mechanism scope; `bobp make security-scan` exit `0`), Medium 0, Low 0, Info 0 (plus non-blocking Info scope/residual notes below; **zero** open security defects in Phase 5 `ledger` assets, `eval_suites/`, `scoring.py`, `audit.py`, or `bobp-0.9.2` archives).
- **Related work:** `agents/switch/reviews/2027-01-01-evals-evolve-design.md` (Design Gate 2b Checks #1–#10), `agents/switch/reviews/2027-01-01-evals-evolve-phase2.md` (`EE-2.2`), `agents/switch/reviews/2027-01-01-evals-evolve-phase4.md` (`EE-4.2`), `agents/trin/EE-6.1-uat.md` (**PASS**, attempt 3 of 3 owner-authorized after Oracle `*ora ask`, `D1`–`D3` closed), `agents/switch/findings/2027-01-01-gitleaks-hard-block-t3-checkpoints.md` (`SEC-029`).

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Morpheus | Execute `EE-6.3` (`*lead review EE-6.3`) final architecture/code review for `evals-evolve` | Immediately (Gate 5a cleared) |
| Tank | Optionally remove stale `dist/bobp-0.7.{0,1}*` before release, clean stale `EE-1.1` wording in `Makefile:181` `eval:` help comment, and track pre-existing `security-scan-sast` gap | Before release / next SDLC update |
| Owner / Trin | Execute first live smokes when authorized (`Note-1` Claude `2.1.358` `//<repo_root>/**`, Check #9 `codex exec resume` `-c sandbox_mode`, `gemini --list-sessions`, Windows `.\` Bandit `-x` & `LOCALAPPDATA`) | First live evaluation matrix / Windows check |

## Scope and Threat Model

- **In scope:**
  - Full read of `bobp/eval/tasks/ledger/{brief.json,rules_bob.json,rules_control.json,workspace_Makefile.in}`, `eval_suites/ledger/hidden/{canary.json,test_act1_acceptance.py,test_act2_acceptance.py}`, `tests/test_eval_fixtures.py`, `bobp/eval/scoring.py` (1,249 lines), `bobp/eval/__init__.py`, and targeted inspection of `bobp/eval/audit.py` (`Note-A`), `bobp/eval/scenarios.py` (`N4`), `bobp/eval/workspace.py` (`permissions.deny` + `_claude_abs_glob`).
  - Diff inspection of `Makefile`, `pyproject.toml`, `MANIFEST.in`, `bobp/tools/_tools.py`, and zero-diff verification of `bobp/tools/_hook_layout.py`, `bobp/tools/make.py`, `bobp/__init__.py`.
  - Archive inspection of `dist/bobp-0.9.2-py3-none-any.whl` and `dist/bobp-0.9.2.tar.gz`.
  - `uv run bobp make -vv security-scan` (failed exit `2`, diagnosed via `--redact` gitleaks reports) and standalone `uv run bobp make -vv security-scan-python` (exit `0`).
  - Consolidated Gate 2b Check #1–#10 verification.
- **Out of scope:** Live/paid LLM runs (none executed), Windows runtime execution of `.\` Bandit `-x` prefixes and `LOCALAPPDATA` env stripping (reviewed statically only), mutating git refs/history, and editing product/test/task files.
- **Assets worth protecting:** Host credentials and git-history secret-gate integrity; `bobp-0.9.2` wheel/sdist confidentiality (`OQ-6` Option B: zero `eval_suites/`/`hidden/`/`canary`); evaluator integrity during `scoring.py` `BANDIT_OUT`, `lint-src/`, and hidden acceptance subprocesses; `evals-evolve` fixture hygiene (`STORY-EE-6` AC 7: zero real credentials/transcripts/endpoints).
- **Entry points and trust boundaries:** `workspace_Makefile.in` Make variables (`PYTHON`, `UVX`, `GITLEAKS`, `UVX_OFFLINE`, `BANDIT_OUT`), `scoring.py` `_make_tool_overrides()` and `BANDIT_OUT` file lifecycle, hidden `pytest` subprocess (`-I`), candidate `ledger.py` CLI subprocess (`-I`), offline fixture suite (`tests/test_eval_fixtures.py`), distribution archives, and local git refs scanned by `gitleaks detect`.
- **Threats considered (`STRIDE` + matched standards from `sec/references/practices.md`):**
  - *STRIDE — Information disclosure / Repudiation:* Secret-like literals in repo working tree and T3 checkpoint refs (`SEC-029`); hidden suite or canary leaking into wheel/sdist (`OQ-6` Option B — clean); real creds/transcripts in offline fixtures (clean).
  - *STRIDE — Tampering / Elevation of privilege:* Symlink/junction attack on `eval_logs/check-scratch/bandit_static.json` (`D3` Option A — mitigated via `validate_path_chain`, `islink`/`is_junction`/`S_ISREG` pre-unlink, `read_regular_strict`, `finally:` cleanup); `eval_meta.json` empty/non-string `canary_sha256` bypass (`Note-A` — closed); `gitleaks --no-git` creeping into repo `Makefile` (clean — zero `--no-git`); ambient `PATH` lookup in `workspace_Makefile.in` (clean — fixed standard paths).
  - *Standards applied:* **STRIDE**; **OWASP ASVS 5.0.0 (L2)**; **CWE Top 25 (2025)** (`CWE-22`, `CWE-59`/`61`, `CWE-78`/`88`, `CWE-94`, `CWE-200`/`532`, `CWE-276`, `CWE-427`, `CWE-798`); **SLSA 1.2** (`OQ-1`, `OQ-6` wheel integrity, `uv.lock` 11 pkgs); **OWASP GenAI LLM Top 10 2026 & Agentic Top 10 2026** (LLM05, LLM06/ASI02, LLM10); **NIST SSDF SP 800-218 v1.1** (PW.7).
  - *Not applicable:* **OWASP Top 10:2025** web/API controls (local CLI); **OWASP CI/CD** (no `.github/workflows/` changes).

## Method and Coverage

- **Reviewed by:** Manual read-only inspection of all Phase 5 files, `scoring.py`, `audit.py` (`Note-A`), `workspace.py` (`permissions.deny`), `scenarios.py`/`__init__.py` (`N4`), `Makefile`/`pyproject.toml`/`MANIFEST.in`/`_tools.py` diffs, `dist/bobp-0.9.2*` archives via `zipfile`/`tarfile`, and `agents/trin/EE-6.1-uat.md`.
- **Mandatory entry checks (re-verified 2027-01-02):**
  - `gitleaks 8.26.0` at `/home/drusifer/.local/bin/gitleaks`; `.githooks/pre-commit` executable (`-rwxrwxr-x`, now runs `gitleaks git --pre-commit --staged --redact --no-banner --ignore-gitleaks-allow`); `git config --get core.hooksPath` = `.githooks`.
  - `agents/switch/accepted-risks.json` = `[]` (zero acceptances, zero expiries).
  - Zero `.gitleaksignore` file; zero `gitleaks:allow` directives in source/tests (grep matched only prose documenting absence); zero `--no-git` in repo `Makefile`.
- **Tool results (re-verify 2027-01-02):**
  - `uv run bobp make -vv security-scan` → **EXIT 0**:
    - `gitleaks git --log-opts=HEAD --redact --no-banner --ignore-gitleaks-allow .` → `138 commits scanned` (`9.41 MB`), `no leaks found`.
    - `gitleaks git --pre-commit --redact --no-banner --ignore-gitleaks-allow .` → `1 commits scanned` (`285.38 KB`), `no leaks found`.
    - `gitleaks git --pre-commit --staged --redact --no-banner --ignore-gitleaks-allow .` → `0 commits scanned` (`0` bytes), `no leaks found`.
    - `pip-audit` via `tools/audit_gate.py --ecosystem python --requirements build/requirements-audit.txt --accepted agents/switch/accepted-risks.json --uvx "/home/drusifer/.local/bin/uvx"` → `Resolved 11 packages`, `audit gate passed at level 'high' (0 accepted advisories noted).`
  - `/home/drusifer/.local/bin/gitleaks dir --redact --no-banner .` → **EXIT 0** (`54.60 MB`, `no leaks found`).
  - `tests/test_trace_annotate.py:333-370` verified using runtime `_lit(...)` assembly (no constant-folded `.pyc` literals); `git diff -- Makefile .githooks/pre-commit docs/SDLC.md` verified (exact owner-approved scope, `N3` and `D3` synced, `--ignore-gitleaks-allow` added to `.githooks/pre-commit` and `Makefile`).
  - Reused Neo verification: `uv run bobp make test-q ARGS="-k test_trace_annotate -rs"` → `12 passed, 633 deselected, 36 subtests passed in 0.46s`.
  - Structural & archive checks (all exit `0`):
    - `git diff --stat -- bobp/tools/_hook_layout.py bobp/tools/make.py bobp/__init__.py` → empty (0 lines changed).
    - `grep -rnE "bobp\.eval" bobp/tools/` → `NONE`.
    - `grep -n -- "--no-git" Makefile` → `ZERO --no-git in repo Makefile`.
    - `cmp -s bobp/tools/trace_rules.json agents/tools/trace_rules.json` → `BYTE-IDENTICAL`.
    - `grep -rnE "https?://|/home/|C:\\\\Users|Bearer |sk-|sk_|AKIA|ghp_|xoxb-|api_key|client_secret"` over `bobp/eval/tasks/ledger`, `eval_suites/ledger/hidden` (`.py`/`.json`), `tests/test_eval_fixtures.py` → `NONE` (only `.pyc` binary match).
    - `dist/bobp-0.9.2-py3-none-any.whl`: `161` entries, `forbidden=[]` (zero `eval_suites`/`hidden`/`canary`/`.venv`/`build`/`tests`), `eval/tasks/interval_merge.json` + all 4 `eval/tasks/ledger/*` present, `Requires-Python: <4,>=3.15`, `Requires-Dist: Jinja2>=3.1`, `pytest; extra == "dev"`, `build; extra == "dev"`.
    - `dist/bobp-0.9.2.tar.gz`: `270` entries, `forbidden=[]` (zero `eval_suites`/`hidden`/`canary`/`.venv`/`build`), all `eval/tasks/ledger/*` present, pre-existing `39` `tests/` entries.
  - Reused test evidence (no code modified since `EE-6.1`): `agents/trin/EE-6.1-uat.md` **PASS** (`124 passed, 144 subtests passed in 30.90s`; full suite `630 passed, 12 skipped, 610 subtests` excluding pre-existing host `mise` shim at `tests/test_windows_portability.py:628`; `uv run bobp diff .` clean).
- **SAST coverage:**
  - `Python: GAP, no Python SAST scanner in make security-scan (Phase 5 files, scoring.py, audit.py Note-A, scenarios.py/init N4, and eval_suites/*.py reviewed manually)`
  - `Makefile/sh: GAP, no Makefile/shell scanner in make security-scan (repo Makefile diff and workspace_Makefile.in reviewed manually)`
  - `JS/ESM: GAP, no JS SAST scanner in make security-scan (unchanged in this sprint)`
- **Not covered:** Windows runtime execution of `workspace_Makefile.in` `.\` Bandit `-x` exclusions and `scoring._minimal_env` without `LOCALAPPDATA`; live `claude 2.1.358` `//<repo_root>/**` smoke (`Note-1`), live `codex exec resume` `-c sandbox_mode` smoke (Check #9), and live `gemini --list-sessions` smoke.

## Area Checklist

| Area | What to check | Result |
|---|---|---|
| Input handling and injection | `shell=False` in `scoring.py` and `eval_suites/ledger/hidden/*.py`; `validate_linter_pins`; `N4` `--rules --dry-run` sanitized via `printable()` (`__init__.py:272-284`); `BANDIT_OUT` double-quoted shell expansion noted (Info) | Pass |
| Authentication and sessions | Zero API keys read/stored/forwarded; `validate_session_id` enforced (`EE-4.2`); run-scoped transcript discovery | Pass |
| Authorization and access control | Core `_hook_layout.py` untouched; `workspace.py:290-326` tightened `permissions.deny`; `elevated_permissions` in `cohort_id` (`Note-3`) | Pass (live smoke `Note-1` pending) |
| Secrets and cryptography | `uv run bobp make -vv security-scan` **PASS (exit 0)**: `HEAD` (138 commits) + unstaged (1) + staged (0) all `0` leaks with `--ignore-gitleaks-allow`; `gitleaks dir --redact --no-banner .` **PASS (54.60 MB, 0 leaks)**; `SEC-029` **Closed**; zero `.gitleaksignore`/`gitleaks:allow`/`--no-git`; `canary.json` `0o600` & `Note-A` closed | Pass (`SEC-029` Closed) |
| Data protection and privacy | `redact_secrets` before truncation + `[REDACTED_CANARY]`; `test_11` verifies zero canary/sentinel leakage; `0o700`/`0o600` on `.evaluator/` and `score.json` | Pass |
| Error handling and logging | `D2` hidden Act 1/2 stderr assertions prevent false-pass on missing `ledger.py`; `unavailable`/`null` degradation; `test_14` unknown `--scenario` exits `2` | Pass |
| Dependencies and supply chain | Core `Jinja2>=3.1` + dev `pytest`/`build` only; `uv.lock` 11 pkgs; `pip-audit` high PASS (0 accepted); `SEC-019` `KNOWN_TOOLS["uvx"]`; `OQ-1` pinned `run_linters`; `OQ-6` Option B archives verified | Pass (`N3` doc wording note) |
| Configuration, build, and CI | `Makefile` repo `security-scan-secrets` strictly git-aware (zero `--no-git`); `MANIFEST.in` `prune eval_suites`; `pyproject.toml` `eval/tasks/**/*`; `bobp/tools/make.py` & `bobp/__init__.py` untouched; zero `bobp.eval` back-imports; `trace_rules.json` byte-identical | Pass |
| Files, processes, and network | `eval_suites/ledger/hidden/*.py` run candidate via `sys.executable -I`, stripped env, `stdin=DEVNULL`, `timeout=5s`; `scoring.py` `D3` `BANDIT_OUT` `validate_path_chain` + `islink`/`is_junction`/`S_ISREG` + `read_regular_strict` + `finally:` cleanup; `lint-src/` `.py`-only isolation | Pass |
| Business logic and abuse cases | `test_01`–`test_14` cover all 13 `STORY-EE-6` AC 2 offline classes + unknown scenario; `DEFAULT_SCENARIO = "ledger"` (`N4`) with `interval-merge` preserved; zero composite / `token × time` score | Pass |

## Consolidated Design Gate 2b Checks #1–#10 Sign-off

| Check | Requirement | Status | Evidence / Residual |
|---|---|---|---|
| #1 | Tightened `OQ-5` `permissions.deny`, `_hook_layout.py` unchanged, `elevated_permissions` provenance | **PASS (code)** | `_hook_layout.py` 0 diff lines; `workspace.py:290-326`; `Note-3` closed in `EE-4.2`. Residual: `Note-1` live Claude `//<repo_root>/**` smoke & `Note-2` Info (`Edit/Write` `~/.codex`, `~/.gemini`). |
| #2 | Canary store `secrets.token_hex(16)`, `0o700`/`0o600`, deterministic path, no sentinel bypass | **PASS** | `N2` (`"0"*64`) closed in `EE-4.2`; `Note-A` closed in `EE-5.1` (`audit.py:389-392`). |
| #3 | `uvx` linter `lint-src/` isolation, isolated configs, stripped env, `OQ-1` pins + `--offline`, `SEC-019` `"uvx"` | **PASS** | `bobp/tools/_tools.py:48`; `scoring.py:55-64,528-595`; `N3` synced in `docs/SDLC.md` by Tank. |
| #4 | Snapshot, `stub-check`, `report`, `BANDIT_OUT` symlink/junction/TOCTOU & caps | **PASS** | `EE-2.2`, `EE-4.2` (`D3`), `EE-6.2` (`scoring.py:824-945` `BANDIT_OUT` `validate_path_chain` + `read_regular_strict` + cleanup). Residual Info: `Note-C`/`D`/`E`, `BANDIT_OUT` shell quoting in `workspace_Makefile.in`, Windows `LOCALAPPDATA`. |
| #5 | AST-level ReDoS validator & single-pass `$VAR` expansion (`G2-P5`) | **PASS** | `EE-2.2` (`D2` closed). Residual Low: `Note-4` (`x[a-z]+\s+[a-z]+z`). |
| #6 | Transcript discovery, `validate_session_id`, `open_nofollow` + caps | **PASS** | `EE-4.2` (`Note-5` closed). |
| #7 | Redact-before-truncate, `[REDACTED_CANARY]`, `0o600` outputs, `printable()` | **PASS** | Runtime redaction & `canary_peek` pass (`EE-2.2` `D1`, `EE-4.2`, `test_11`); `SEC-029` closed via runtime `_lit(...)` assembly + redacted Trin reports + `gitleaks dir` & `bobp make security-scan` exit `0`. |
| #8 | `trace_annotate.py` hardening (`MAKE_PIPE_RE`, safe I/O, HTML autoescape) | **PASS** | `EE-2.2`. Residual: `Note-6` Low (`$(sed -i)`/backticks/`tee`), `Note-7` Info. |
| #9 | `codex exec resume` `-c sandbox_mode` fail-closed & `gemini` `--list-sessions` | **PASS (code)** | `EE-2.2`. Residual: first owner-triggered live smoke pending. |
| #10 | Independent `security-scan-secrets`/`static`, ephemeral `--no-git` vs repo git-aware (`G2-P2`) | **PASS** | Repo `Makefile` has zero `--no-git`; `workspace_Makefile.in` uses fixed non-`PATH` probes, `./`/`.\` Bandit `-x`, exit `3` missing-tool sentinels, independent invocations in `scoring.py:810-954`. Residual Info: `workspace_Makefile.in` runs unpinned `uvx bandit` without `--ignore-nosec` (unlike `run_linters`); Windows `.\` unexecuted on Linux. |

## Findings

| ID | Title | Severity | Status | Owner |
|---|---|---|---|---|
| [SEC-029](file:///home/drusifer/Projects/bob_protocol/agents/switch/findings/2027-01-01-gitleaks-hard-block-t3-checkpoints.md) | `bobp make security-scan` blocked by 114 gitleaks findings from synthetic redaction fixtures in working tree and T3 checkpoint refs | High | Closed (2027-01-02) | Morpheus |

## Root Causes and Recommendations

- **Closed blocker (`SEC-029`):** Resolved by (1) Neo refactoring `tests/test_trace_annotate.py:333-370` to assemble synthetic literals at runtime via `_lit(...)` (zero `.pyc` constant folding), (2) Trin redacting verbatim synthetic literals from `agents/trin/{EE-2.1-uat.md,EE-4.1-uat.md,state.md}`, (3) removing stale ignored `build/briefs/handoff-trin-EE-{4.1,6.1}.md`, and (4) the owner-approved 2027-01-01 `docs/SDLC.md` §6 Mechanism change scoping repo `security-scan-secrets` to `gitleaks git` over `HEAD` + unstaged + staged changes with `--ignore-gitleaks-allow` (also added to `.githooks/pre-commit`). Zero `.gitleaksignore`, zero `gitleaks:allow`, zero `--no-git` in repo `Makefile`, `.git/refs/t3/*` untouched.
- **Non-blocking Info notes (Phase 5 & re-verify):**
  1. **Untracked files & non-`HEAD` refs scope (Info):** `gitleaks git --pre-commit` scans tracked unstaged and staged changes; untracked (`??`) files are caught upon staging / `.githooks/pre-commit` (and verified clean right now via `gitleaks dir --redact --no-banner .`). Unrelated branches, tags, remotes, and local `refs/t3/*` checkpoints are outside `--log-opts=HEAD` per the owner-approved `docs/SDLC.md` §6 Mechanism decision. (This change also closes the pre-existing `--ignore-gitleaks-allow` and tracked working-tree gap!)
  2. `workspace_Makefile.in:39,45`: `$(BANDIT_OUT)` is double-quoted in `/bin/sh` and `cmd.exe`; safe under normal `build/eval/<run>/` paths, though rejecting `"`, `$`, `` ` ``, or `\` in `bandit_out` before invoking Make adds defense-in-depth against odd workspace names (note workspace `Makefile` itself is already agent-editable under `ADR-ECLI-3`).
  3. `workspace_Makefile.in:39,45`: `security-scan-static` runs unpinned `uvx bandit` without `--ignore-nosec` (distinct from `scoring.py:run_linters`, which uses pinned `bandit==1.9.2`, `lint-src/`, `-c bandit.yaml`, and `--ignore-nosec`).
  4. `scoring.py:100`: `_SAFE_ENV_KEYS` omits `LOCALAPPDATA`; verify `uvx`/`gitleaks` behavior and `.\` Bandit `-x` exclusions on a real Windows host.
  5. `Makefile:181`: `eval:` help comment still mentions `(EE-1.1 adds ...)`; cosmetic cleanup only (`N3` in `docs/SDLC.md` is now synced by Tank).
  6. Stale `dist/bobp-0.7.{0,1}*` artifacts remain in `dist/` (clean before release).
  7. Pre-existing repo gap (Tank): `security-scan-sast` is absent (`Python`/`Makefile`/`JS` GAP).
  8. Previously tracked non-blocking notes (`Note-1`..`Note-7`, `Note-B`..`Note-G`, including Low `Note-4`/`Note-6`) remain unchanged from `EE-2.2`/`EE-4.2` (`Note-A` is **closed**).

## Sign-off

- **Re-review needed:** No — `SEC-029` is closed and Gate 5a is cleared; proceed to `@Morpheus *lead review EE-6.3`. Re-review only if `bobp/eval/`, `Makefile`, `.githooks/`, `pyproject.toml`, or `uv.lock` changes before release.
- **Risk acceptance:** None (`agents/switch/accepted-risks.json` is empty).
- **Verification:** `uv run bobp make -vv security-scan` **EXIT 0** (`HEAD` 138 commits / unstaged 1 / staged 0 all `0` leaks + `pip-audit` high over `11` pkgs / `0` accepted); `gitleaks dir --redact --no-banner .` **EXIT 0** (`54.60 MB` / `0` leaks); `bobp-0.9.2` wheel (`161`) / sdist (`270`) clean (`forbidden=[]`); `_hook_layout.py`, `make.py`, `bobp/__init__.py` untouched; `0` `bobp.eval` back-imports; `Makefile` zero `--no-git`; `trace_rules.json` byte-identical; `.githooks/pre-commit` executable with `--ignore-gitleaks-allow`; Trin `EE-6.1` **PASS** and Neo `test_trace_annotate` (`12p/36sub`) reused.

SAST: Python: GAP, no Python SAST scanner in make security-scan (Phase 5 files, scoring.py, audit.py Note-A, scenarios.py/init N4, tests/test_trace_annotate.py, and eval_suites/*.py reviewed manually); Makefile/sh: GAP, no Makefile/shell scanner in make security-scan (repo Makefile diff, .githooks/pre-commit, and workspace_Makefile.in reviewed manually); JS/ESM: GAP, no JS SAST scanner in make security-scan (unchanged in this sprint)
security gate (phase 6): No blocking findings
Severity: Info | Verdict: No blocking findings | Owner: Morpheus
