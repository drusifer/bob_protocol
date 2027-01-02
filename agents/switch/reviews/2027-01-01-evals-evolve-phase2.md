# Security Review: `evals-evolve` — `phase-1-core-orch` Gate 5a (`EE-2.2`)

- **Verdict:** No blocking findings
- **Date / reviewer:** 2027-01-01 / Switch
- **Target and version:** Uncommitted `evals-evolve` Phase 0–1 diff (`EE-0.1`, `EE-1.1`..`EE-1.3`, repo base `bobp 0.9.2`, branch `main`): `bobp/tools/_tools.py`, `bobp/tools/trace_annotate.py`, `bobp/tools/trace_rules.json` (synced to `agents/tools/trace_rules.json`), `bobp/eval/checks.py`, `bobp/eval/scenarios.py`, `bobp/eval/workspace.py`, `bobp/eval/orchestrator.py`, `pyproject.toml`, `MANIFEST.in`, `Makefile`, and tests (`tests/test_{trace_annotate,eval_scenarios,eval_orchestrator,eval_checks,eval_workspace,tools_config}.py`).
- **Assurance level:** L2 standard — handles scoped eval workspace permissions, external `.evaluator/` canary secrets, multi-turn CLI harness dispatch (`claude`, `codex`, `gemini`, `--cmd` stubs), Act 1/2 workspace snapshotting, regex rule evaluation on up to 128 KiB output windows, and untrusted JSONL transcript parsing/HTML rendering. Not L3 because live CLI harnesses run under user-session trust (`ADR-ECLI-3`), not a container sandbox.
- **Findings:** 0 blocking (0 Critical, 0 High, 0 Medium); 7 non-blocking Low/Info hardening and carry-forward notes documented below (no standalone `_template_SECURITY_FINDING.md` files required).
- **Related work:** `agents/switch/reviews/2027-01-01-evals-evolve-design.md` (Design Gate 2b Checks #1, #2, #4, #5, #8, #9), `agents/trin/EE-2.1-uat.md` (**PASS**, `D1` & `D2` closed), `agents/switch/reviews/2026-12-20-eval-cli.md` (`ECLI-3.2`).

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Morpheus | Execute `EE-2.3` (`*lead review EE-2.3`) architecture/DAG review for `phase-1-core-orch` | Immediately (Gate 5a cleared) |
| Neo | Address deferred `D3` (`__init__.py:222` `printable()`, `report.py:247` `is_junction(direct.parent)`) in `EE-3.3`; optionally harden `orchestrator.py` overlapping-prefix `MAXREPEAT` (Note-4), `trace_annotate.py` `$(...)`/`tee` + Markdown `printable(f)` + `--out` chain (Notes 6–7), and `Edit`/`Write` denies on `~/.codex/**`, `~/.gemini/**` (Note-2) | Phase 3 / next polish pass |
| Audit / Report implementer (`EE-3.x`/`EE-4.x`) | Validate every `session_id` read from `run_meta.json["session_ids"]` before transcript path join (Note-5); compute `cohort_id` from `run_meta.json["elevated_permissions"]`, not `eval_meta.json` (Note-3) | Phase 3–5 implementation |
| Owner / Live smoke | Verify `Read/Edit/Write(//<repo_root>/**)` does not block reads/edits inside `build/eval/<run>/` on Claude Code `2.1.358` (Note-1), and verify `codex exec resume -c sandbox_mode` + `gemini --list-sessions` format | First owner-triggered live run |
| Tank | Track pre-existing `security-scan-secrets` `--ignore-gitleaks-allow` / untracked-file coverage and `security-scan-sast` gap | Before release / next SDLC update |

## Scope and Threat Model

- **In scope:** Full manual security audit of `EE-0.1` and `EE-1.1`..`EE-1.3` changes against Design Gate 2b Checks #1, #2, #4 (workspace/snapshot + `ECLI-3.2`), #5, #8, #9; `uv run bobp make -vv security-scan`; independent adversarial ReDoS and Bash-classifier probes; verification that `bobp/tools/_hook_layout.py`, `bobp/__init__.py`, `bobp/eval/__init__.py`, and `bobp/eval/report.py` are untouched; byte-parity check of `trace_rules.json`; back-import check on `trace_annotate.py`.
- **Out of scope:** Checks #3 (`scoring.py` `uvx` linter isolation), #6 (`audit.py` transcript discovery), #7 (`score.json`/report redaction), and #10 (`workspace_Makefile.in` independent `security-scan` sub-targets) — those modules land in Phases 3–5 and will be verified at their respective Gate 5a reviews. Live/paid CLI harness executions are out of scope (offline-only).
- **Assets worth protecting:** Host credentials (`~/.ssh`, `~/.aws`, `~/.config`, `~/.claude`, `~/.codex`, `~/.gemini`), parent repository integrity, `.evaluator/` canary store and repo-only hidden suite (`OQ-6` Option B), evaluator-owned `eval_logs/` and snapshots, terminal/HTML output integrity, and `bobp` core dependency surface (`Jinja2>=3.1` only).
- **Entry points and trust boundaries:** CLI flags (`--source`, `--rev`, `--dir`, `--label`, `--campaign`, `--rules`, `--suite-dir`, `--model`, `--permission-mode`, `--sandbox`, `--approval-mode`, `--cmd`), harness/stub stdout (`session_id`, `permission_denials`, assistant text up to 128 KiB head+tail), workspace files during Act 1/2 snapshotting, `git archive` tarballs, `trace_annotate.py` inputs (`--rules`, `--project`, `--out`, JSONL transcripts), and rule-table JSON files.
- **Threats considered (`STRIDE` + matched standards from `sec/references/practices.md`):**
  - *STRIDE — Spoofing / Tampering:* `bobp` rule/hook contamination (`_hook_layout.py` unchanged, `control` omits `bobp`/`Skill`/`Agent`); tampering with `eval_logs/` or `.claude/` via `permissions.deny`; forged `canary_store_path` in `eval_meta.json`; symlink/junction extraction or snapshotting; `git`/`--model`/`session_id` option or path injection.
  - *STRIDE — Information disclosure / Terminal & HTML injection:* Credential leakage in `trace_annotate.py` excerpts (`D1` JSON-quoted & midpoint checks); `0o644` world-readable `eval_logs/` files (closed with `0o700`/`0o600`); XSS via `HTML_TEMPLATE` (`autoescape=True`, strict hex color, JS `onclick` escaping); `orchestration_log.jsonl` hashing `session_id` & `reply`.
  - *STRIDE — Denial of service:* Quadratic/exponential ReDoS (`CWE-1333`) in `orchestrator.py` (`D2` + 22 sneaky adversarial patterns) and `trace_annotate.py` (`MAKE_PIPE_RE` possessive quantifiers); planted FIFOs/oversized files (`CWE-400`, `SEC-005`); streaming `MAX_ARCHIVE_BYTES` abort; runaway child process groups (`killpg(SIGKILL)`/`.kill()`).
  - *STRIDE — Elevation of privilege / Supply chain:* `uvx` non-cwd resolution (`SEC-019` / `CWE-427`); `OQ-6` Option B excluding `eval_suites/` from wheel/sdist; `codex exec resume` sandbox asymmetry (`ASI02`); `gemini` bare `"latest"` cross-talk.
  - *Standards applied:* **STRIDE**; **OWASP ASVS 5.0.0 (L2)**; **CWE Top 25 (2025)** (`CWE-22`, `CWE-59`/`61`, `CWE-78`/`88`, `CWE-79`, `CWE-200`/`532`, `CWE-276`, `CWE-367`, `CWE-400`/`770`, `CWE-427`, `CWE-1333`); **SLSA 1.2** (`OQ-6`, `uv.lock` 11 pkgs); **OWASP GenAI LLM Top 10 2026 & Agentic Top 10 2026** (LLM01/ASI01, LLM06/ASI02, LLM10); **NIST SSDF SP 800-218 v1.1** (PW.7).
  - *Not applicable:* **OWASP Top 10:2025** web/API controls (local CLI tool, no server); **OWASP CI/CD** (zero `.github/workflows/` changes).

## Method and Coverage

- **Reviewed by:** Line-by-line manual audit of `bobp/eval/scenarios.py`, `bobp/eval/orchestrator.py`, `bobp/eval/workspace.py`, `bobp/tools/trace_annotate.py`, `bobp/tools/trace_rules.json`, plus `git diff` of `bobp/tools/_tools.py`, `bobp/eval/checks.py`, `pyproject.toml`, `MANIFEST.in`, and `Makefile`, and review of `agents/trin/EE-2.1-uat.md`.
- **Mandatory entry checks:**
  - `gitleaks` at `/home/drusifer/.local/bin/gitleaks` (`8.26.0`); `.githooks/pre-commit` executable (`-rwxrwxr-x`, runs `gitleaks git --pre-commit --staged --redact --no-banner`); `git config --get core.hooksPath` = `.githooks`.
  - `agents/switch/accepted-risks.json` = `[]` (zero active risk acceptances, zero expiries).
- **Tool results:**
  - `uv run bobp make -vv security-scan` → **EXIT 0**:
    - `gitleaks detect --source . --no-banner`: `346 commits scanned. scanned ~57337453 bytes (57.34 MB) in 8.05s. no leaks found`
    - `pip-audit` via `tools/audit_gate.py --ecosystem python --requirements build/requirements-audit.txt --accepted agents/switch/accepted-risks.json --uvx "/home/drusifer/.local/bin/uvx"`: `Resolved 11 packages`, `audit gate passed at level 'high' (0 accepted advisories noted).`
  - Parity & invariant checks (exit `0`):
    - `cmp -s bobp/tools/trace_rules.json agents/tools/trace_rules.json` → `trace_rules: BYTE-IDENTICAL`
    - `grep -n "bobp\.eval" bobp/tools/trace_annotate.py` → `NONE` (zero back-imports)
    - `git diff --stat -- bobp/tools/_hook_layout.py bobp/__init__.py bobp/eval/__init__.py bobp/eval/report.py` → empty (0 lines changed)
    - Dangerous-pattern grep (`shell=True`, `os.system`, `os.popen`, `eval(`, `exec(`, `pickle`, `yaml.load`, elevated-mode literals) → only allowlist sets in `workspace.py:75,81,86,89,94,98` and static AST rule names in `checks.py:287,297,299`.
    - Secret-prefix grep over `bobp/` and new test files → only redaction regexes in `trace_annotate.py:210,215` and synthetic fixtures in `tests/test_trace_annotate.py:312,316,346,362,365`.
  - Independent `SIGALRM` ReDoS probe (22 adversarial patterns against `orchestrator.validate_regex_pattern`) → 16 rejected (incl. `(a|a)+$`, `(a|aa)+$`, `(\w|\d)+$`, `(?i)(a|A)+$`, `(?:[a-z]|[0-9a-f])+z`, `a{2,}a{2,}z`, `(?:ab|a)+z`, `^.*a.*b`, `^(?:a+)+z`, `^(a|aa)+z`, `x(?:a|a)+z`, `xa+a+z`, `(?<=a+)b`, `(a)\1`, `(?s).*`, `x[^z]*y`, `^a.*a.*z`), 5 fast (`<= 0.0023s`), **1 unanchored prefix-overlap quadratic allowed (`x[a-z]+\s+[a-z]+z`, Note-4)**.
  - Independent `trace_annotate.classify_bash` probe → confirmed `bobp make test | tail -n 5` → `['AP-MAKE-PIPE']`, `bobp make test || true` → `[]`, `bobp chat "sed -i foo > bar"` → `[]`, and confirmed Trin's FYI (`$(sed -i ...)`, backtick `` `sed -i ...` ``, `tee f.py` → `[]`, Note-6).
  - Test evidence reused (no code changed after `EE-2.1`): Trin `EE-2.1` re-verify **PASS** (`73 passed, 521 deselected, 133 subtests passed in 2.44s`, `uv run bobp diff .` clean).
- **SAST coverage:**
  - `Python: GAP, no Python SAST scanner in make security-scan (all changed/new Phase 1 modules reviewed manually)`
  - `Makefile/sh: GAP, no Makefile/shell scanner in make security-scan (Makefile diff reviewed manually; repo security-scan-secrets untouched and git-aware)`
  - `JS/ESM: GAP, no JS SAST scanner in make security-scan (unchanged in Phase 1)`
- **Not covered:**
  - Working-tree secret scanning of untracked/modified files by `gitleaks` (pre-existing `security-scan-secrets` gap vs `scan-setup.md`; mitigated here by manual secret-prefix grep over new/modified code and tests, no leaks found).
  - Live runtime behavior of `claude 2.1.358` `permissions.deny` `//<repo_root>/**` glob matching (Note-1), `codex 0.172.0` `-c sandbox_mode`, `gemini 0.40.1` `--list-sessions`, and Windows execution (reviewed statically).
  - Phases 3–5 modules (`audit.py`, `scoring.py`, `report.py` v2, `workspace_Makefile.in`, CLI wiring).

## Area Checklist

| Area | What to check | Result |
|---|---|---|
| Input handling and injection | `shell=False` everywhere; `validate_model_name` rejects leading `-`/control chars (`CWE-88`); `validate_git_ref` + `--end-of-options`; `G2-P5` single-pass `$VAR` allowlist (rejects unknown/`${braced}`); `trace_annotate.py` `MAKE_PIPE_RE` possessive quantifiers; `render_html` `autoescape=True` + `_safe_color` + `_js_str`/`_js_safe_json`; `orchestrator.py` AST ReDoS validator | Pass (Note-4 Low on `x[a-z]+\s+[a-z]+z`; Note-6 Low bash lexer; Note-7 Info Markdown/CLI hygiene) |
| Authentication and sessions | Zero API-key reading/forwarding/storing; `validate_session_id` enforced in `CLITransport`/`build_turn_argv`/`CmdStubTransport`; `gemini` rejects bare `"latest"` and diffs `--list-sessions` | Pass (Note-5 Info for Phase 3 `audit.py`) |
| Authorization and access control | `bobp/tools/_hook_layout.py` untouched; `control` omits `bobp`/`Skill`/`Agent`; `OQ-5` `permissions.deny` anchors applied; `codex exec resume` keeps `-c sandbox_mode` and tags `unverified_override` (no retry/bypass); elevated modes opt-in only | Pass (Note-1 Medium live-smoke check; Note-2 Info `~/.codex`/`~/.gemini` write denies; Note-3 Info `cohort_id` source) |
| Secrets and cryptography | `gitleaks` 346 commits/0 leaks; `secrets.token_hex(16)` (128-bit) canary; deterministic canary path (never from `eval_meta.json`); `canary_sha256` only in `eval_meta.json`; `D1` closed (JSON-quoted + midpoint redaction before truncation; `total_tokens`/`prompt_tokens` preserved) | Pass (Note-7a Info >256 KiB marker clip; pre-existing `gitleaks` untracked/ignore-allow gap) |
| Data protection and privacy | `0o700` dirs (`.evaluator/`, `<run_id>/`, `eval_logs/`, `turns/`, `snapshots/`) and `0o600` files (`canary.json`, `settings.local.json`, `prompt*.txt`, `eval_meta.json`, `run_meta.json`, `orchestration_log.jsonl`, snapshots); `orchestration_log.jsonl` hashes `session_id` + `reply` | Pass |
| Error handling and logging | `printable()` on errors/paths/excerpts; `load_meta_json` rejects bools, dup keys, unsupported schema versions; strict duplicate-key JSON loading everywhere | Pass (`D3` Note-4 `__init__.py:222` deferred to `EE-3.3`) |
| Dependencies and supply chain | Core `Jinja2>=3.1` only, dev `pytest`/`build` only; `uv.lock` 11 pkgs; `pip-audit` high PASS (0 accepted); `"uvx": ("uvx",)` added to `_tools.py::KNOWN_TOOLS` (`SEC-019`); `OQ-6` Option B (`pyproject.toml` `eval/tasks/**/*`, `MANIFEST.in` `prune eval_suites`, `resolve_hidden_suite_dir(..., required=True)` exits `1` when missing) | Pass |
| Configuration, build, and CI | Repo `Makefile` `security-scan-secrets` untouched and git-aware (zero `--no-git`); `trace_rules.json` byte-identical to `agents/tools/trace_rules.json`; `bobp make test` remains offline; zero CI workflow edits | Pass |
| Files, processes, and network | `snapshot_workspace` uses `followlinks=False`, `is_junction`, `lstat S_ISREG`, `open_nofollow | O_NONBLOCK | O_NOFOLLOW`, `O_CREAT | O_EXCL`, `fchmod(0o600)`, file/byte caps; `_read_stdout_for_tokens` closed TOCTOU (`ECLI-3.2` Note-1); `_run_captured_capped` streaming `MAX_ARCHIVE_BYTES` (`ECLI-3.2` Note-2); `trace_annotate.py` `load_rules`/`parse_session`/`find_project_dir`/`sessions_for_date` safe I/O + `lstat` + `write_text_safely`; `killpg(SIGKILL)`/`.kill()` cleanup | Pass (`D3` `report.py:247` deferred to `EE-3.3`) |
| Business logic and abuse cases | `D1` & `D2` closed with regression tests; `orchestrator.py` strictly acyclic (`Transport` `Protocol`); `trace_annotate.py` zero `bobp.eval` imports; head+tail 128 KiB match window catches tail markers | Pass |

## Findings

| ID | Title | Severity | Status | Owner |
|---|---|---|---|---|
| No findings | — | — | — | — |

*Zero blocking (Critical/High/Medium) code findings. All 6 Gate 2b checks assigned to Phase 1 (`#1`, `#2`, `#4`, `#5`, `#8`, `#9`) are implemented and verified. Non-blocking notes below are tracked for live smoke, Phase 3–5 implementation, and backlog polish:*

## Root Causes and Recommendations

- **Note-1 (Medium operational — live-smoke verification before live matrix):** `workspace.py:296-301` writes `Read/Edit/Write(//<repo_root>/**)` into `<workspace>/.claude/settings.local.json`. Because default eval workspaces sit at `<repo_root>/build/eval/<run>/`, Claude Code's `deny`-beats-`allow` precedence **may** block the agent from reading/editing files inside its own workspace if paths are matched after resolution. Confirm during the first owner-triggered live Claude smoke (`ARCH_EVALS_EVOLVE.md:377`); if blocked, narrow to explicit parent subtrees (`//<repo_root>/{bobp,agents,docs,tests,tools,eval_suites}/**`).
- **Note-2 (Info — `OQ-5` deny parity, confirming Trin FYI):** `workspace.py:322-323` denies `Read(~/.codex/**)` and `Read(~/.gemini/**)` without matching `Edit`/`Write` denies (unlike `~/.ssh`, `~/.aws`, `~/.config`, `~/.claude`). Add `Edit`/`Write` lines for full symmetry during Phase 3 or polish.
- **Note-3 (Info — Phase 4/5 handoff):** `eval_meta.json` records `elevated_permissions: False` (since `prepare` does not choose harness mode). Ensure `report.py` v2 builds `cohort_id` using `run_meta.json["elevated_permissions"]`, not `eval_meta.json`.
- **Note-4 (Low — ReDoS prefix-overlap edge case, `CWE-1333`):** `orchestrator.validate_regex_pattern(r"x[a-z]+\s+[a-z]+z")` is allowed and times out (>1 s) on `"x" * 20000 + "!"` because the unanchored literal prefix `x` overlaps the following unbounded repeat `[a-z]+`. Low severity because rule tables are evaluator-supplied JSON (not untrusted workspace files). Smallest fix: when `not anchored_start`, also reject any `MAXREPEAT` whose charset overlaps the mandatory prefix charset recorded for `seen_mandatory_prefix`, or require `^`/`\A` anchoring for multi-repeat rules.
- **Note-5 (Info — Phase 3 `audit.py` seam):** `orchestrator.run_session` stores `result.session_id` into `run_meta.json["session_ids"]` without calling `validate_session_id` (defended for `CLITransport`/`CmdStubTransport`, not arbitrary injected `Transport` doubles). Phase 3 `audit.py` must validate every `session_id` before joining `~/.claude/projects/<slug>/<session_id>.jsonl` (Check #6).
- **Note-6 (Low — `trace_annotate.py` Bash lexer coverage, confirming Trin FYI):** `classify_bash()` returns `[]` for `$(sed -i "s/a/b/" f.py)`, ``echo `sed -i s/a/b/ f.py` ``, and `echo hi | tee f.py`. Acceptable heuristic limit for `AP-SHELL-REWRITE` provided `.agents/skills/judge/SKILL.md` manual-review caveats remain attached; optional follow-up if needed.
- **Note-7 (Info — `trace_annotate.py` minor polish, confirming Trin FYI):** (a) `trace_annotate.py:251-252` `head_pad[:half]` / `tail_pad[-half:]` on inputs >`256 KiB` can slice an inserted `[REDACTED]` marker without leaking the secret; (b) `trace_annotate.py:1249` Markdown output interpolates `f` without `printable(f)` (relevant only for custom untrusted `--rules`); (c) `trace_annotate.py:1222` `--out` lacks a `..`/symlinked-parent check (leaf symlink is already replaced safely by `write_text_safely`).
- **Carry-forward `D3` (Info — `ECLI-3.2` Note-4, deferred to `EE-3.3`):** `bobp/eval/__init__.py:222` (`argv!r`) and `bobp/eval/report.py:247` (`is_junction(direct.parent)`) remain unchanged in Phase 1 and are already tracked in `EE-3.3`.
- **Pre-existing repo scan notes (Tank):** `security-scan-secrets` omits `--ignore-gitleaks-allow` and working-tree/staged scans, and `security-scan-sast` is absent (`Python`/`Makefile`/`JS` GAP).

## Sign-off

- **Re-review needed:** Yes — Gate 5a for Phases 3–5 (`audit.py`, `scoring.py` Check #3 `lint-src/` isolation, `report.py` Check #7 redaction & `cohort_id`, `workspace_Makefile.in` Check #10), plus verification of Notes 1–7 where applicable.
- **Risk acceptance:** None required (`agents/switch/accepted-risks.json` is empty).
- **Verification:** `uv run bobp make -vv security-scan` EXIT 0 (`gitleaks` 346 commits / 0 leaks; `pip-audit` high over 11 pkgs / 0 accepted); `EE-2.1` Trin re-verify **PASS** (`73 passed, 133 subtests passed in 2.44s`); `uv run bobp diff .` clean; byte-identical `trace_rules.json`; 0 back-imports; 0 lines changed in `_hook_layout.py`, `bobp/__init__.py`, `bobp/eval/__init__.py`, `bobp/eval/report.py`; independent `SIGALRM` ReDoS and `classify_bash` probes executed.

SAST: Python: GAP, no Python SAST scanner in make security-scan (all changed/new Phase 1 modules reviewed manually); Makefile/sh: GAP, no Makefile/shell scanner in make security-scan (Makefile diff reviewed manually); JS/ESM: GAP, no JS SAST scanner in make security-scan (unchanged in Phase 1)
security gate (phase 2): No blocking findings
Severity: Low | Verdict: No blocking findings | Owner: Morpheus
