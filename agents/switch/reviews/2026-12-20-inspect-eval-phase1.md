# Security Review: `bobp/eval/` Powered by `inspect-ai` (Phase 1 Gate 5a)

- **Verdict:** No blocking findings
- **Date / reviewer:** 2026-12-20 / Switch
- **Target and version:** Uncommitted Sprint `INSPECT_EVAL` Phase 0/1 (`IEVAL-0.1`, `IEVAL-1.1`, `IEVAL-1.2` / D1 fix) on base `bobp 0.7.1`, optional `inspect-ai==0.3.298`
- **Assurance level:** L2 standard — handles optional paid provider API credentials (`ANTHROPIC_API_KEY`), reads untrusted Git refs/local directories, executes LLM-generated Python code in a local plain `python -I -S` subprocess, and introduces optional `bobp[evals]` (`inspect-ai`) with transitive wheels.
- **Findings:** 0 blocking (Critical 0, High 0, Medium 0); 2 Low non-blocking notes, 2 Info non-blocking notes
- **Related work:** [2026-12-20-inspect-eval-design.md](file:///home/drusifer/Projects/bob_protocol/agents/switch/reviews/2026-12-20-inspect-eval-design.md) (Gate 2b), [IEVAL-1.2-uat.md](file:///home/drusifer/Projects/bob_protocol/agents/trin/IEVAL-1.2-uat.md) (Trin UAT PASS), `docs/sprints/ARCH_INSPECT_EVAL.md`

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Morpheus | Execute `*lead review IEVAL-2.1` (Phase 2 code & architectural review) | Immediately (Gate 5a cleared) |
| Tank | Evaluate restoring `--locked` on `Makefile` `PY`/`install`/`eval-setup`/`test`/`test-q`/`security-scan-python` targets (note N2) alongside the `--extra evals` test note from Trin | `IEVAL-2.2` (Phase 2) |
| Neo | Optionally pass `dir=tmp_dir` (or `dir=scratch_root`) to `tempfile.TemporaryFile()` in `bobp/eval/checks.py:305` (note N1, matches Trin's observation) | Next code pass (non-blocking) |
| Oracle / Bob | Optionally clean up stale `bobp persona-eval` / `promptfoo` references in packaged skills/docs (note N4) | Phase 2/3 docs pass (non-blocking) |

## Scope and Threat Model

- **In scope (reviewed line-by-line):**
  - New package: `bobp/eval/__init__.py`, `bobp/eval/snapshot.py`, `bobp/eval/checks.py`, `bobp/eval/workflow.py`, `bobp/eval/report.py`
  - Modified code & manifests: `bobp/cli.py`, `bobp/tools/doctor.py`, `bobp/tools/_tools.py`, `Makefile`, `pyproject.toml`, `MANIFEST.in`, `.githooks/pre-commit`
  - New tests: `tests/test_eval_checks.py`, `tests/test_eval_cli.py`, `tests/test_eval_snapshot.py`, `tests/test_eval_workflow.py`
  - Deletions confirmed absent on disk: all `bobp/tools/persona_eval*.py`, `bobp/tools/persona_eval_assets/` (incl. `package-lock.json`), `tools/eval_runtime.py`, and legacy benchmark tests (`tests/test_benchmark_*.py`, `tests/test_persona_eval*.py`)
- **Out of scope:** Unrelated `bobp/tools/` modules, `tools/mermaid_validate/`, live paid API calls (none run), and Sprint Phase 2/3 docs.
- **User's accepted design decisions (respected; not reopened):**
  1. Plain `python -I -S` subprocess candidate execution (no `bwrap`/Docker/tamper-nonce).
  2. Unpinned `evals = ["inspect-ai"]` in `pyproject.toml` with committed `uv.lock`.
  3. Clean break with no Promptfoo/Node/`package-lock.json` or `bobp persona-eval` alias/shim.
- **Entry checks & runtime verification:**
  - Gitleaks: `/home/drusifer/.local/bin/gitleaks` v`8.26.0`, `.githooks/pre-commit` executable (`-rwxrwxr-x`), `git config --get core.hooksPath` = `.githooks`.
  - Pre-commit hook untouched: `exec gitleaks git --pre-commit --staged --redact --no-banner` (zero ignores/allowlists).
  - Risk acceptances: `agents/switch/accepted-risks.json` has `"accepted": []`.
  - `uv run bobp make -vv security-scan`: **EXIT 0** (`build/build.out`):
    - `security-scan-secrets`: `gitleaks detect --source . --no-banner` — `302 commits scanned` (`46.22 MB`, `7.52s`), `no leaks found`.
    - `security-scan-python`: `uv export --extra dev --extra evals --no-hashes --no-emit-project` -> `tools/audit_gate.py` (`pip-audit` via `/home/drusifer/.local/bin/uvx`) — `audit gate passed at level 'high' (0 accepted advisories noted)` across all 88 exported Python packages including `inspect-ai==0.3.298` and transitives.
  - Supplementary untracked/modified secret check (`gitleaks dir` on scratch copy of all 11 changed paths/dirs under `build/`): `157.33 KB`, `no leaks found`, exit 0.
  - Runtime checks against installed `inspect-ai 0.3.298`:
    - `inspect_ai._view.view.DEFAULT_SERVER_HOST` = `'127.0.0.1'`; `inspect_ai._cli.view.view_command` `--host` default = `'127.0.0.1'`.
    - `inspect_ai.log._recorders.eval` uses `zipfile.ZipFile` + `json`/`ijson`; zero `pickle` imports in `read_eval_log` or `_recorders/eval.py`.
    - `import bobp.eval` loads zero `inspect_ai` modules (strictly lazy).
- **SAST coverage:** `Python: GAP, no Python SAST scanner in make security-scan (all Phase 0/1 Python files reviewed by hand); Makefile/sh: GAP, no scanner in make security-scan (Makefile diff reviewed by hand); JS: GAP, no scanner in make security-scan (no JS changes in diff)`
- **Pre-existing gaps (unchanged):** No Python/JS/Makefile SAST scanner in `make security-scan`; `tools/mermaid_validate/` has no npm lockfile; `gitleaks detect` scans committed Git history only (covered for this diff via ad-hoc `gitleaks dir` above).

## Gate 2b Checklist Verification (#1–#8)

| # | Check | Status | Evidence |
|---|---|---|---|
| 1 | Provider credential hygiene (CWE-200 / CWE-532) | PASS | No CLI key flags in `bobp/eval/__init__.py`; `_clean_env()` (`checks.py:239-242`) strips all env vars on POSIX (`SYSTEMROOT`/`WINDIR` only on Windows); `sanitize_failure_reason()` (`workflow.py:124-135`) redacts `*_API_KEY`/`*_TOKEN`/`*_SECRET`/`*_PASSWORD` env values + `sk-`/`ghp_`/`AKIA` tokens and runs `printable(..., limit=160)`; `test_no_secret_in_eval_log_and_no_env_model_override` checks all `.eval` zip members. |
| 2 | Strict `--allow-paid` gate (CWE-863 / LLM10) | PASS | `is_mock_model()` (`workflow.py:96-98`) uses exact `model == "mockllm/model"`; `validate_models()` checks every comma-separated entry; `eval_set(..., model=validated_models, ...)` (`workflow.py:467`) blocks `INSPECT_EVAL_MODEL` injection; `demo` pins `MOCK_MODEL` + `allow_paid=False`; deterministic scorer only; `setup`/missing-extra perform zero installs/network calls; `bobp/cli.py:97-100` propagates int exit codes (bool-safe). |
| 3 | Candidate subprocess hardening (CWE-400 / CWE-78 / CWE-94) | PASS (note N1) | `checks.py:309-318` uses `[sys.executable, "-I", "-S", "-c", _INLINE_DRIVER, str(sol_path)]`, `shell=False`, `_clean_env()`, `start_new_session=True` on POSIX; `_terminate()` runs `os.killpg(..., SIGKILL)` in `finally:` (Windows direct-PID `.kill()` documented); `validate_timeout()` rejects `bool`/`NaN`/`inf`/`<=0`/`>60`; `MAX_SOURCE_BYTES=128 KiB`, `MAX_OUTPUT_BYTES=64 KiB` polled every 20 ms + `read(MAX_OUTPUT_BYTES + 1)`; `json.loads` catches `(ValueError, RecursionError, UnicodeDecodeError)`; `_INLINE_DRIVER` rejects `bool` via `type(...) is not int`. |
| 4 | Snapshot & path safety (CWE-22 / CWE-59 / CWE-61 / CWE-88) | PASS (note N3) | `validate_git_ref()` rejects leading `-`, control chars, whitespace; `capture_git()` resolves via `git rev-parse --verify --end-of-options <ref>^{commit}`, validates `_HEX_SHA_RE`, passes SHA to `ls-tree -r -z` / `cat-file blob`, enforces `100644 blob`, isolates Git env, sets 15 s timeout, uses `_tools.find_tool("git")`; `validate_path_chain()` checks `..` and `check_dir_chain()` across `--dir`/`--out`/`--log-dir`/`--json-out` parents; `write_text_safely()` replaces symlinks atomically without following; `printable()` covers repo-sourced labels, refs, paths, and errors. |
| 5 | `inspect view` loopback & copy-paste safety (CWE-200 / CWE-78) | PASS | Verified `DEFAULT_SERVER_HOST == '127.0.0.1'` and CLI `--host` default `'127.0.0.1'` in `inspect-ai 0.3.298`; `_inspect_view_needs_host_flag()` fails closed by adding `--host 127.0.0.1 ` if non-loopback or missing; `_quote_path()` applies `printable(..., limit=512)` + `shlex.quote` (POSIX) / `subprocess.list2cmdline` (Windows). |
| 6 | `.eval` log safety (CWE-502) | PASS | Verified `inspect_ai.log._recorders.eval` uses `zipfile.ZipFile` + `json`/`ijson` (zero `pickle`); `read_eval_report()` calls `validate_path_chain()`, `list_eval_logs(..., formats=["eval"], recursive=False)`, and `printable()` on all rendered strings; `workflow.py:208` `json.loads` is inside `try/except Exception` catching `RecursionError`. |
| 7 | Zero agentic tools & bounded retries (LLM06 / ASI02 / LLM10) | PASS | Zero `inspect_ai.tool` imports; `sandbox=None` on both `Task` and `eval_set`; `MAX_RETRY_ATTEMPTS = 1` (`retry_wait=0.0`); `validate_max_repairs()` enforces `0..5` (rejects `bool`); all `inspect_ai` imports verified lazy; core `[project].dependencies` stays `["Jinja2>=3.1"]` only. |
| 8 | Dependency scan parity & secret gate continuity | PASS (note N2) | `security-scan-npm` removed from `Makefile` `.PHONY`/`security-scan` in lockstep with `package-lock.json` deletion; `security-scan-python` exports `--extra dev --extra evals`; `security-scan-secrets` and `.githooks/pre-commit` intact; `uv run bobp make -vv security-scan` exited 0 (0 leaks, 0 accepted advisories). |

## Non-Blocking Observations

| ID | Location | Severity | Summary & Suggested Action | Owner |
|---|---|---|---|---|
| N1 | `bobp/eval/checks.py:305` | Low | `tempfile.TemporaryFile()` omits `dir=scratch_root` (Trin's observation). On POSIX this creates an unnamed unlinked `0600` inode (no CWE-377/symlink race), so it is not a security blocker, but stdout/stderr temp files land in OS temp (`/tmp` / `%TEMP%`) rather than project-local `build/`, briefly exposing tmpfs during the 20 ms polling window. Suggested fix: `tempfile.TemporaryFile(dir=tmp_dir)` (or `dir=scratch_root`). | Neo |
| N2 | `Makefile` (lines 111, 169, 172, 175, 181, 184, 248) | Low | Phase 0 removed `--locked` from `PY`, `install`, `eval-setup`, `test`, `test-q`, and `security-scan-python` (and `test`/`test-q` omit `--extra evals`, as noted by Trin). Without `--locked`, `uv` can silently re-resolve `uv.lock` instead of failing closed on manifest/lockfile drift. Evaluate restoring `--locked` in `IEVAL-2.2`. | Tank |
| N3 | `bobp/eval/snapshot.py:173-186` | Info | `_run_git()` buffers full `stdout` via `proc.communicate()` before checking `len(stdout) > max_bytes`, rather than streaming capped at `max_bytes + 1`. Acceptable for local developer repos; optional refinement. | Neo |
| N4 | `bobp/templates/agents/skills/{prompt,qa,judge}/SKILL.md.txt`, `bobp/templates/agents/skills/sec/references/dependencies.md`, `bobp/templates/agents/docs/PERSONA_EVALUATION.md`, `tests/test_skill_spec.py:26` | Info | Stale `bobp persona-eval` / `promptfoo` text references remain in packaged docs/skills (zero runtime/CLI impact). Cleanup candidate for Phase 2/3. | Oracle / Bob |

## Sign-off

- **Note on `.venv` state:** Running `uv run bobp make security-scan` triggers `install` (`uv sync --extra dev`), which leaves `.venv` synced without `evals` until `uv run --extra evals` or `bobp make eval` runs (expected per current `Makefile`).
- **Re-review needed:** Only if Phase 2/3 modifies `bobp/eval/`, `Makefile`, `pyproject.toml`, or `uv.lock`.
- **Risk acceptance:** None required.

SAST: Python: GAP, no Python SAST scanner in make security-scan (all Phase 0/1 Python files reviewed by hand); Makefile/sh: GAP, no scanner in make security-scan (Makefile diff reviewed by hand); JS: GAP, no scanner in make security-scan (no JS changes in diff)
security gate (phase 1): No blocking findings
Severity: Low | Verdict: No blocking findings | Owner: Morpheus
