# Security Review: `bobp/eval/` Powered by `inspect-ai` (Design Gate 2b)

- **Verdict:** No blocking findings
- **Date / reviewer:** 2026-12-20 / Switch
- **Target and version:** [ARCH_INSPECT_EVAL.md](file:///home/drusifer/Projects/bob_protocol/docs/sprints/ARCH_INSPECT_EVAL.md) (Draft — `STORY-IEVAL-1`..`6`, repo base `bobp 0.7.1`)
- **Assurance level:** L2 standard — handles optional paid provider API credentials (`ANTHROPIC_API_KEY`), reads untrusted Git revisions / local directories, runs LLM-generated Python code in a local subprocess, and adds an optional third-party dependency (`inspect-ai`) with transitive wheels. Not L3 because the user explicitly scoped candidate execution as a local developer benchmark harness rather than a hostile-code multi-tenant sandbox.
- **Findings:** 0 total: Critical 0, High 0, Medium 0, Low 0, Info 0 (design-level blockers: none; concrete Phase 0/1 verification checks listed below)
- **Related work:** `docs/sprints/USER_STORIES_INSPECT_EVAL.md`, `agents/smith/INSPECT_EVAL-gate1-review.md`, `agents/morpheus/eval-architecture-audit.md`, prior `agents/switch/reviews/2026-12-18-eval-promptfoo-design.md` (superseded by this redesign)

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Mouse | Run `*sm plan INSPECT_EVAL` scheduling Tank Phase 0 (SDLC/lockfile/`Makefile`/`security-scan` updates) before Neo Phase 1 (`bobp/eval/`) and carrying the Phase 0/1 checks below into task verification criteria | Immediately (Gate 2b cleared) |
| Tank | Expand `security-scan-python` to export `--extra dev --extra evals`, remove `security-scan-npm` together with `package-lock.json`, keep `security-scan-secrets` (`gitleaks`) and `.githooks/pre-commit` unchanged, commit `uv.lock`, and run `uv run bobp make security-scan` | Phase 0 (before Neo implements `bobp/eval/`) |
| Neo | Implement `bobp/eval/` enforcing the Phase 1 implementation hardening checks (credentials/redaction, strict `--allow-paid` model validation, subprocess cleanup/bounds, Git ref & path containment, `inspect view` loopback check + safe quoting, no `inspect-ai` agent tools/sandboxes, bounded `retry_attempts`) | Phase 1 |
| Trin | Add focused security regression tests covering the checks below (env-strip, non-mock `--allow-paid` bypass attempts, leading-dash Git ref, traversal/symlink/junction refusal, timeout/output cap, `N/A`/`SYNTHETIC` integrity, copy-paste hint quoting) | Phase 1 QA |
| Switch | Run Gate 5a `*sec review` on Phase 0/1 implementation diff, execute `uv run bobp make security-scan` (verifying `inspect-ai` transitive Python deps under `pip-audit`), and verify `inspect-ai 0.3.298+` `.eval` log contents and `inspect view` default host binding | Phase 1 exit (before sprint close) |

## Scope and Threat Model

- **In scope:** Architectural design in `docs/sprints/ARCH_INSPECT_EVAL.md` covering `bobp/eval/` (`__init__.py`, `snapshot.py`, `workflow.py`, `checks.py`, `report.py`, `tasks/interval_merge.json`), `bobp/cli.py` dispatch swap, `bobp/tools/_common.py` and `bobp/tools/_tools.py` reuse, `inspect-ai` optional extra `bobp[evals]`, `Makefile` `security-scan*` changes, and removal of `bobp/tools/persona_eval*.py` / `persona_eval_assets/` (including Promptfoo `package-lock.json`).
- **Out of scope:** Unrelated `bobp/tools/` modules, `tools/mermaid_validate/` (separate dev-only lint tool with documented no-lockfile gap), live paid API runs (none authorized in this sprint), and autonomous CLI agent harnesses.
- **User's accepted design decisions (respected; not reopened as findings):**
  1. Candidate `merge_intervals` checks use a plain isolated Python subprocess (`python -I -S`, clean env, 5 s timeout, 64 KiB stdout cap, process-group `SIGKILL` on POSIX / `.kill()` on Windows) — replacing `bwrap`/Docker/WSL/`/usr/lib` hashing/`RLIMIT_NPROC`/`builtins`+`json` tamper nonces.
  2. `evals = ["inspect-ai"]` is unpinned in `pyproject.toml` (matching `[tool.uv] resolution = "highest"`), with committed `uv.lock`, replacing Promptfoo/Node/`package-lock.json`.
  3. Clean break with no backward compatibility or shim for `bobp persona-eval` or legacy Promptfoo logs.
- **Assets worth protecting:**
  - Provider API credentials (e.g., `ANTHROPIC_API_KEY`) and ambient host environment variables.
  - User API budget (preventing accidental/unconfirmed paid model calls or runaway retries).
  - Developer workstation filesystem, process table, and terminal integrity (against symlink/junction traversal, runaway child processes/disk output, and ANSI/shell copy-paste injection).
  - Integrity and honesty of benchmark artifacts (`.eval` logs, `snapshot.json`, `SYNTHETIC` vs live provenance, `N/A`/`null` vs fabricated metrics).
  - Core `bobp` package supply chain (minimal runtime dependency surface: `Jinja2>=3.1` only).
- **Entry points and trust boundaries:**
  1. CLI flags and environment variables (`bobp eval`, `--models`, `--rev`, `--dir`, `--snapshot`, `--out`, `--log-dir`, `--json-out`, `--timeout`, `--max-repairs`, `--allow-paid`, `INSPECT_EVAL_MODEL`, `ANTHROPIC_API_KEY`).
  2. Revision sources (local `bobp/templates/` directory and local Git commits/tags/branches — untrusted data, 22-file allowlist, never executed or checked out).
  3. External model provider APIs via `inspect-ai` (HTTPS, gated by `--allow-paid` and env credentials).
  4. Candidate `solution.py` generated by an LLM (untrusted Python source executed only in `python -I -S` subprocess).
  5. `.eval` log directory read back by `bobp eval report` and `inspect view` (manual loopback web viewer).
- **Threats considered (STRIDE + GenAI/Agentic + Supply Chain):**
  - **Spoofing:** Non-mock model masquerading as mock to bypass `--allow-paid` (e.g., substring `"mock"` or `INSPECT_EVAL_MODEL` env fallback); synthetic `mockllm/model` rows presented as live benchmark results.
  - **Tampering:** Symlinks, Windows junctions, `..` traversal, FIFOs, or non-blob Git objects (`120000`, `160000`) during snapshot capture/writes; Git option injection via `--rev` values starting with `-`; candidate shadowing an inline/temp `driver.py`; crafted `.eval` logs or malformed JSON causing false `PASS`/`100`/`0`.
  - **Repudiation:** Missing `SYNTHETIC` markings or swallowed error reasons conflating failed/missing runs with valid measurements.
  - **Information disclosure:** `ANTHROPIC_API_KEY` or host env leaking into candidate subprocesses, `.eval` logs, `model_args`, JSON reports, CLI error messages, or `failure_reason`; `inspect view` binding `0.0.0.0` exposing logs/transcripts to the LAN.
  - **Denial of service:** Infinite loops or runaway stdout/stderr/disk writes from candidate code; orphaned grandchild processes after timeout; deeply nested JSON from candidate (`RecursionError`); huge Git blobs or oversized/non-UTF-8 source files; quadratic AST/regex work; unbounded `eval_set` API retries.
  - **Elevation of privilege / code execution:** Executing captured Git revision code; importing/executing candidate `solution.py` in the parent `bobp` process; attaching `inspect-ai` agent tools (`bash`/`python`) to the solver; shell command injection via `subprocess(..., shell=True)` or copy-pasted `inspect view --log-dir <dir>` hint; cwd binary hijacking for `git` (mitigated by `find_tool("git")` in `bobp/tools/_tools.py`).
  - **Assessed not applicable (with reason):** SQL injection (no database), multi-tenant auth/CSRF/session fixation (local single-user CLI; `inspect view` is loopback-only and manual), hostile-code kernel/container escape (explicitly excluded by accepted plain-subprocess decision for local `merge_intervals` benchmark).
- **Standards applied (`references/practices.md`):**
  - **STRIDE** — trust boundaries and abuse cases above.
  - **OWASP ASVS 5.0.0 (L2)** — credential handling, safe defaults, output encoding (`printable()`), error hygiene, subprocess/file safety.
  - **CWE Top 25 (2025)** — CWE-22 (path traversal), CWE-59/61 (symlinks/junctions), CWE-78/88 (command/argument injection), CWE-94 (code execution), CWE-200/532 (secret exposure in logs/errors), CWE-400 (resource exhaustion), CWE-427 (search path), CWE-502 (unsafe deserialization).
  - **SLSA 1.2** — dependency provenance via committed `uv.lock`, wheel-only check, and `pip-audit` over `--extra dev --extra evals`.
  - **OWASP GenAI LLM Top 10 2026 & OWASP Top 10 for Agentic Applications 2026** — prompt injection via captured template text (LLM01 / ASI01; contained by zero solver tools and no credentials in prompt), improper output handling of generated `solution.py` (LLM05; executed only in isolated subprocess), excessive agency (LLM06 / ASI02; fixed 15-stage loop with zero `inspect-ai` tools/sandboxes), unbounded consumption (LLM10; `--allow-paid`, bounded `max_repairs`, bounded `retry_attempts`).
  - **NIST SSDF v1.1** — design review prior to implementation (PW.1/PW.7), dependency scanning, and planned Phase 1 re-review.

## Method and Coverage

- **Reviewed by:** Manual read-only design review of `docs/sprints/ARCH_INSPECT_EVAL.md`, cross-checked against `bobp/tools/_common.py`, `bobp/tools/_tools.py` (lines 1–45), `bobp/tools/persona_eval_sast.py`, `bobp/cli.py`, `pyproject.toml`, `Makefile`, `tools/audit_gate.py` (lines 1–80), and `bobp/tools/persona_eval_assets/package.json`.
- **Mandatory entry checks:**
  - Gitleaks: `/home/drusifer/.local/bin/gitleaks` v`8.26.0`, `.githooks/pre-commit` executable, `git config --get core.hooksPath` = `.githooks`.
  - Risk acceptances: `agents/switch/accepted-risks.json` has `"accepted": []` (zero accepted risks, zero expiries).
- **Tool results:** `uv run bobp make security-scan` — **not run** during Design Gate 2b because no code, `pyproject.toml`, or `uv.lock` change exists yet; scheduled for Tank Phase 0 and Switch Phase 1 Gate 5a.
- **SAST coverage:** `Python: GAP, no Python SAST scanner in make security-scan (design-only review; manual review scheduled at Phase 1); JS/Makefile/sh: GAP, no scanner in make security-scan (pre-existing repo gap; Makefile diff reviewed at Phase 1)`.
- **Not covered:** Runtime behavior of `inspect-ai 0.3.298+` (not yet added to `pyproject.toml`/`uv.lock` in this repo), including exact `.eval` log serialization of `env`/`model_args`, `inspect_ai.log.read_eval_log` safety on untrusted logs, and `inspect view` default host binding. All three are tracked as explicit Phase 1 verification items below.

## Area Checklist

| Area | What to check | Result |
|---|---|---|
| Input handling and injection | 22-file allowlist, `read_regular_strict`, Git ref/option injection (`--rev` leading `-`, `--end-of-options`), `printable()`, `shell=False`, copy-paste quoting of `--log-dir`, bounded JSON parse | Pass (design) — verify checks #4, #5, #6 in Phase 1 |
| Authentication and sessions | Env-only provider keys, no CLI key flags, no persistent server started by `bobp eval` | Pass (design) — verify check #1 in Phase 1 |
| Authorization and access control | `--allow-paid` gate required for every non-mock model; zero `inspect-ai` agent tools or sandboxes; `demo` pinned to `mockllm/model` | Pass (design) — verify checks #2, #7 in Phase 1 |
| Secrets and cryptography | `ANTHROPIC_API_KEY` never in subprocess env, `.eval` logs, reports, or errors; SHA-256 snapshot digests; `gitleaks` + `.githooks/pre-commit` intact | Pass (design) — verify checks #1, #8 in Phase 0/1 |
| Data protection and privacy | Logs stay project-local under `build/` (gitignored); `inspect view` loopback-only; transcripts not served on `0.0.0.0` | Pass (design) — verify check #5 in Phase 1 |
| Error handling and logging | Secret-free `failure_reason`, `printable()` on repo-sourced names/paths/errors, `N/A`/`null` on unavailable metrics, `SYNTHETIC` tags in header and rows | Pass (design) — verify checks #1, #4 in Phase 1 |
| Dependencies and supply chain | Core stays `Jinja2>=3.1`; `evals = ["inspect-ai"]` optional & unpinned per accepted user decision; committed `uv.lock`; `security-scan-python` expanded to `--extra dev --extra evals`; `security-scan-npm` removed with `package-lock.json` | Pass (design) — verify check #8 in Phase 0 |
| Configuration, build, and CI | Safe defaults (`demo` offline, `--allow-paid` opt-in, `setup`/`--help` network-free); `bobp make build` excludes `node_modules/` and legacy `persona_eval*` | Pass (design) — verify check #8 in Phase 0 |
| Files, processes, and network | `bobp/tools/_common.py` `O_NOFOLLOW`/`S_ISREG`/`is_junction`/atomic writes; `python -I -S`, clean env, 5 s timeout, 64 KiB cap, temp dir under `build/`, `killpg`/`.kill()`, zero network on `demo`/`setup`/`snapshot` | Pass (design) — verify checks #3, #4 in Phase 1 |
| Business logic and abuse cases | Fixed 15-stage loop, bounded `max_repairs` (`0..5`) and `retry_attempts`, `mockllm/model` isolated from live rows, `persona-eval` cleanly dropped, prompt injection contained by zero solver tools | Pass (design) — verify checks #2, #7 in Phase 1 |

## Findings

| ID | Title | Severity | Status | Owner |
|---|---|---|---|---|
| No findings | — | — | — | — |

*No open High/Critical or architectural blockers were identified at Design Gate 2b. The `python_eval` / `eval_set` / optional `inspect-ai` surface does **not** introduce a High/Critical risk provided the Phase 0/1 checks below are implemented and verified at Gate 5a.*

## Root Causes and Recommendations

Because this architecture cleanly replaces the over-engineered Promptfoo/Node wrapper and reuses `bobp/tools/_common.py`, there are no structural flaws to remediate before planning. The remaining risks are standard implementation boundaries to verify in Phase 0 and Phase 1:

### Phase 0 Verification Checks (Tank — `*devops sdlc`)
8. **Dependency scan parity & secret gate continuity:** Expand `security-scan-python` to `uv export --extra dev --extra evals --no-hashes --no-emit-project` so `inspect-ai` and all transitive Python dependencies are audited by `pip-audit`; remove `security-scan-npm` from `.PHONY` and `security-scan` in lockstep with deleting `bobp/tools/persona_eval_assets/package-lock.json`; confirm `security-scan-secrets` (`gitleaks`) and `.githooks/pre-commit` remain untouched with zero ignores/allowlists; commit regenerated `uv.lock` and run `uv run bobp make security-scan` to surface any transitive advisories immediately. (Note: `tools/mermaid_validate/` remains a pre-existing documented no-lockfile gap.)

### Phase 1 Implementation Hardening Checks (Neo + Trin — verified at Switch Gate 5a)
1. **Provider credential hygiene (CWE-200 / CWE-532):** Confirm `ANTHROPIC_API_KEY` (and any `*_API_KEY`/`*_TOKEN`/`*_SECRET` env var) is never accepted via CLI flag, never inherited by the candidate subprocess, never embedded in `failure_reason` (log sanitized exception class / short redacted message only), and verified absent from `.eval` logs (`model_args`/metadata) in installed `inspect-ai 0.3.298+`.
2. **Strict `--allow-paid` gate (CWE-863 / LLM10):** Require exact allowlist match (e.g., `model == "mockllm/model"`, never `"mock" in model`) for *every* comma-separated entry in `--models`; always pass `model=` explicitly to `eval_set` so `INSPECT_EVAL_MODEL` cannot silently inject a paid model; hard-code `demo` to `mockllm/model`; confirm zero model-graded scorers exist; confirm `setup` and missing-extra paths perform zero installs/network calls.
3. **Candidate subprocess hardening (CWE-400 / CWE-78 / CWE-94):**
   - Pass `sys.executable` with `["-I", "-S", "-c", <inline_driver>, ...]` (avoids placing a writable `driver.py` beside candidate `solution.py`) and `shell=False`.
   - Use an explicit clean env allowlist (`{}` on POSIX; `SYSTEMROOT`/`WINDIR` only on Windows).
   - Guard `os.killpg(process.pid, signal.SIGKILL)` behind `start_new_session=True` succeeding, wrap in `try/except (ProcessLookupError, PermissionError)`, and run in `finally` to reap lingering POSIX grandchildren even after normal parent exit. Document honestly that Windows `process.kill()` terminates only the direct child PID (consistent with accepted plain-subprocess decision).
   - Validate `--timeout` is finite, positive, and bounded (reject `NaN`, `inf`, `<= 0` with exit `2`).
   - Bound candidate `solution.py` size (≤128 KiB UTF-8) before writing via `write_text_safely` into a fresh `TemporaryDirectory` under `build/`; bound `json.loads` of candidate output (handle `RecursionError`, `ValueError`, oversize >64 KiB) and mitigate runaway file-backed stdout/stderr growth within the timeout window (e.g., periodic size check or POSIX `RLIMIT_FSIZE`).
4. **Snapshot & path safety (CWE-22 / CWE-59 / CWE-61 / CWE-88):**
   - Validate `--rev` labels/refs before invoking Git: reject leading `-`, NUL, control chars, and whitespace; resolve refs via `git rev-parse --verify --end-of-options <ref>^{commit}` first, then pass the validated hex commit SHA to `git ls-tree`/`git cat-file` (never `--filters`).
   - Enforce regular blob mode (`100644 blob`), rejecting symlinks (`120000`), gitlinks (`160000`), and trees.
   - Isolate Git env (`GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=os.devnull`, `GIT_NO_REPLACE_OBJECTS=1`, `GIT_ATTR_NOSYSTEM=1`, `GIT_TERMINAL_PROMPT=0`, `LC_ALL=C`), bound `cat-file` output reads to 128 KiB + 1, and apply a timeout.
   - Validate user-supplied `--dir`, `--out`, `--log-dir`, and `--json-out` chains for symlinks/junctions (not just the static 22-file allowlist; note `_common.py::read_regular_strict` splits on `"/"` only, which is safe solely for trusted allowlist strings). Pass all repo-sourced labels, refs, paths, and error text through `printable()` (SEC-007).
5. **`inspect view` loopback & copy-paste safety (CWE-200 / CWE-78):** Confirm in installed `inspect-ai 0.3.298+` whether `inspect view` defaults to `127.0.0.1`; if it ever defaults to `0.0.0.0`, the printed command must explicitly include `--host 127.0.0.1`. Quote `<dir>` safely (`shlex.quote` on POSIX, safe quoting on Windows) and pass through `printable()` in the printed `inspect view --log-dir <dir>` hint.
6. **`.eval` log safety (CWE-502):** Confirm `inspect_ai.log.read_eval_log` reads zip/JSON (not pickle), validate `--log-dir` with `check_dir_chain`, and sanitize log-sourced strings with `printable()` before terminal rendering.
7. **Zero agentic tools & bounded retries (LLM06 / ASI02 / LLM10):** Attach **no** `inspect_ai.tool` tools and **no** `sandbox=` config to `Task`/`eval_set`; set an explicit small `retry_attempts` bound (e.g., `1`–`2`) on `eval_set` so live `--allow-paid` runs cannot multiply spend unexpectedly; confirm `max_repairs` is enforced in `0..5`.
   - *Subtle note on `inspect-ai` optional extra:* Keep `inspect-ai` strictly lazy-imported inside `workflow.py`/`report.py` runtime functions and absent from core `[project].dependencies` so standard `bobp` users carry zero extra attack surface.

## Sign-off

- **Re-review needed:** Yes — Phase 1 Gate 5a (`*sec review`) after Tank Phase 0 and Neo Phase 1 land, including live `uv run bobp make security-scan` and verification against installed `inspect-ai 0.3.298+`.
- **Risk acceptance:** None (user's architectural choices for plain `-I -S` subprocess and unpinned `bobp[evals]` with committed `uv.lock` are recorded above as accepted design scope, not open vulnerabilities).
- **Verification:** Pending implementation (design-only gate).

SAST: Python: GAP, no Python SAST scanner in make security-scan (design-only review; manual review scheduled at Phase 1); JS/Makefile/sh: GAP, no scanner in make security-scan (pre-existing repo gap)
security gate (design): No blocking findings
Severity: Info | Verdict: No blocking findings | Owner: Mouse
