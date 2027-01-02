# Sprint Launch & Acceptance Disposition — `evals-evolve` (`EE-8.2`)

- **Date:** 2027-01-02
- **Owner:** Cypher (Product Manager)
- **Task:** `EE-8.2` (`*pm launch evals-evolve`, Phase 8 Stage 3 Closeout Step 2)
- **Verdict:** **LAUNCH-READY — ACCEPTED FOR OFFLINE DETERMINISTIC SCOPE** *(owner-triggered live matrices/smokes, git commit/push, version bump/release/PyPI publish, stale `dist/` cleanup, and sprint archive remain explicit owner decisions)*
- **Branch / Base:** `main` (uncommitted working tree; `bobp/__init__.py` remains `__version__ = "0.9.2"`)
- **Prior Archive:** `docs/sprints/eval-cli/` (7/7 `ECLI-*` `[x]`)
- **Next Handoff:** `@Mouse` (paired closeout of `EE-8.1`/`EE-8.2`; hold archive until owner authorizes) and `@Oracle *ora report evals-evolve` (once owner authorizes sprint close/archive)

---

## 1. Executive Summary & Product Verdict (`*pm review`)

Sprint `evals-evolve` evolved the zero-extra `bobp/eval/` CLI harness runner from single-act `interval-merge` (`score.json` `schema_version: 1`) into a HOW-first, Two-Act greenfield `ledger` evaluator (`schema_version: 2`) with expect-style multi-turn orchestration, transcript/subagent HOW auditing, deterministic `uvx` linter scoring, zero-`bobp` A/B controls, and split `WHAT`/`HOW` eligibility reporting. All six user stories (`STORY-EE-1`..`6`) are verified across Phases 0–7 for **100% offline deterministic execution**, with zero open Critical/High/Medium security findings, zero new core/dev dependencies, and zero live LLM calls during `bobp make test`.

| Story | Outcome Summary | Verified Evidence (Phases 0–7) | Status |
|---|---|---|---|
| `STORY-EE-1` | Reproducible Two-Act `ledger` workspace (`bobp install .`), zero-`bobp` A/B `--control`, declared `Makefile`, immutable fingerprints, scoped `permissions.deny` (`OQ-5`) | `bobp/eval/tasks/ledger/{brief.json,rules_bob.json,rules_control.json,workspace_Makefile.in}`, `workspace.py`, `scenarios.py`; `_hook_layout.py` untouched; `EE-2.1` PASS, `EE-2.2` Clear, `EE-2.3` APPROVE, `EE-7.3` probes #4–#9 & #17 PASS (zero `bobp`/`Skill`/`Agent` in `--control`; hash-only canary in `eval_meta.json`, plaintext in `0700`/`0600` `.evaluator/`). | **VERIFIED (offline)** |
| `STORY-EE-2` | Expect-style declarative rule-table orchestrator over pluggable cross-platform headless transport (`claude`, `codex`, `gemini`, `--cmd` stubs) | `orchestrator.py` + `workspace.py` (`shell=False`, ReDoS validation rejecting `(a+)+$`, bounded `max_turns`/turn/session timeouts, `--dry-run`, `--rules`, `--repeat`, preserved turn logs); `EE-2.1` `D2` closed, `EE-2.2` Clear, `EE-2.3` APPROVE, `EE-7.3` probes #10 & #13–#16 PASS. *(Live continuation smokes open — §4.)* | **VERIFIED (offline)** |
| `STORY-EE-3` | HOW-first auditing from main JSONL + subagent logs + artifacts; `trace_annotate.py` & `trace_rules.json` (5 existing + Principle 11 shell rewrite + `permission_denials`) | `audit.py` (6 invariants, `control` `N/A`, dedup tokens, `[REDACTED_CANARY]`, `Note-A` closed), `bobp/tools/trace_annotate.py` + `trace_rules.json` byte-equal with `agents/tools/trace_rules.json` (`2667` B); `EE-4.1` `D1`/`D2` closed, `EE-4.2` Clear, `EE-4.3` APPROVE, `EE-6.3` APPROVE, `EE-7.1` parity PASS. | **VERIFIED (offline)** |
| `STORY-EE-4` | Zero-LLM deterministic scoring: repo-only hidden CLI acceptance (`OQ-6` Option B), own tests + stub check, 6 PyPI / 7 logical / 8 `uvx` linter invocations, independent `security-scan`, Act 1/2 & delta | `scoring.py` (isolated `lint-src/`, `SEC-019` `KNOWN_TOOLS["uvx"]`, `BANDIT_OUT` `D3` Option A, `PINNED_LINTER_SPECS` outside `pyproject.toml`/`uv.lock`), `eval_suites/ledger/hidden/` excluded from wheel/sdist, `workspace_Makefile.in` (`./`/`.\` Bandit `-x`, `gitleaks --no-git` strictly ephemeral); `EE-4.1`..`4.3`, `EE-6.1` (attempt #3 PASS), `EE-6.2` Clear, `EE-6.3` APPROVE, `EE-7.1` archive audit PASS. | **VERIFIED (offline)** |
| `STORY-EE-5` | Split `WHAT`/`HOW` eligibility gate, separate raw axes (no composite / `token × time`), `tes: null` unless manual Smith review, repeat `min`/`median`/`max` + `n=1` warning, cohort drift, `v1` fail-closed | `report.py` (`schema_version: 2`, zero composite keys, non-overlapping tokens, monotonic wall-clock, `[SYNTHETIC]`/`[CONTROL]` labels, `v1` upgrade diagnostic); `EE-4.1`..`4.3`, `EE-6.3` APPROVE, `EE-7.3` probes #11–#12 & #18 PASS (`max_cols=100`, `RAW_SCORES_UNCHANGED`). | **VERIFIED (offline)** |
| `STORY-EE-6` | 13-class deterministic offline fixtures in `bobp make test` + CLI user guide & `docs/SDLC.md` sync | `tests/test_eval_fixtures.py` (`test_01`–`test_13` + `test_14` exit `2`), `EE-7.1` `test-q` (`632p/12s/1d/610sub`), `EE-7.2` `ADR-EE-1`..`7`, `PERSONA_EVALUATION.md` (`20307` B, `diff` exit `0`), `PROJECT.md`, `ARCH_EVALS_EVOLVE.md` (Mermaid 2/2), `USER_STORIES_EVALS_EVOLVE.md` (`G2-P8`), `EE-7.3` probe #19 PASS. | **VERIFIED (offline)** |

*Note on scope:* Acceptance covers the delivered **offline deterministic capability**. Owner-triggered live CLI matrices, live smokes, and native Windows runtime checks remain explicitly unverified and listed in §4.

Product: launch-ready | Stories met: 6 of 6 | Gaps: none

---

## 2. Gate Sign-Off Trail (Phases 0–8)

| Stage / Phase | Owner | Artifact / Evidence | Verdict |
|---|---|---|---|
| Stage 1 Gate 1 (Stories) | Smith | `agents/smith/evals-evolve-gate1-review.md` (`STORIES` all `PASS` after re-check) | **APPROVE** |
| Stage 1 Gate 2 (Arch) | Smith | `agents/smith/evals-evolve-gate2-review.md` (`ARCH` all `PASS`) | **APPROVE** |
| Stage 1 Gate 2b (Design Sec) | Switch | `agents/switch/reviews/2027-01-01-evals-evolve-design.md` (Checks #1–#10 defined) | **No blocking findings** |
| Stage 1 Step 3a (Plan) | Morpheus | `agents/mouse/sprint_log.md` (`PLAN` all `PASS`; owner confirmed `OQ-1`..`6` & §6 Mechanism) | **APPROVE** |
| Phase 0 (`EE-0.1`, SDLC/Deps) | Tank | `docs/SDLC.md` Phase 0 footer (`uvx` Mechanism, `OQ-6` Option B, `Makefile`, `pyproject.toml`, `MANIFEST.in`) | **PASS** |
| Phase 1 (`EE-1.1`..`1.3`) | Neo | `_tools.py` `"uvx"`, `trace_annotate.py`/`trace_rules.json`, `scenarios.py`/`workspace.py`, `orchestrator.py` | **DONE** |
| Phase 2 (`EE-2.1` UAT) | Trin | `agents/trin/EE-2.1-uat.md` (`D1`/`D2` closed; `73p/521d/133sub`, `diff` clean) | **PASS** |
| Phase 2 (`EE-2.2` Gate 5a) | Switch | `agents/switch/reviews/2027-01-01-evals-evolve-phase2.md` | **No blocking findings** |
| Phase 2 (`EE-2.3` Review) | Morpheus | `agents/morpheus/EE-2.3-review.md` (`LOOP_IMPL`: all `PASS`) | **APPROVE** |
| Phase 3 (`EE-3.1`..`3.3`) | Neo | `audit.py`, `scoring.py`, `report.py` v2, `__init__.py` (`G2-P1`/`P3`/`P4`) | **DONE** |
| Phase 4 (`EE-4.1` UAT) | Trin | `agents/trin/EE-4.1-uat.md` (`D1`–`D3`, `N1`–`N2` closed; `105p/144sub`) | **PASS** |
| Phase 4 (`EE-4.2` Gate 5a) | Switch | `agents/switch/reviews/2027-01-01-evals-evolve-phase4.md` (0 blocking; 7 Low/Info notes) | **No blocking findings** |
| Phase 4 (`EE-4.3` Review) | Morpheus | `agents/morpheus/EE-4.3-review.md` (`LOOP_IMPL`: all `PASS`) | **APPROVE** |
| Phase 5 (`EE-5.1`..`5.2`) | Neo | `bobp/eval/tasks/ledger/*`, repo-only `eval_suites/ledger/hidden/`, 13-class `tests/test_eval_fixtures.py` | **DONE** |
| Phase 6 (`EE-6.1` UAT) | Trin | `agents/trin/EE-6.1-uat.md` (owner-authorized attempt #3; `D1`–`D3` Option A closed; `124p/521d/144sub`) | **PASS** |
| Phase 6 (`EE-6.2` Gate 5a) | Switch | `agents/switch/reviews/2027-01-01-evals-evolve-phase6.md` (`SEC-029` closed; Checks #1–#10 all `PASS`) | **No blocking findings** |
| Phase 6 (`EE-6.3` Review) | Morpheus | `agents/morpheus/EE-6.3-review.md` (`LOOP_IMPL`: all `PASS`; `8,136` / `9,402` LOC audit) | **APPROVE** |
| Phase 7 (`EE-7.1` SDLC Check) | Tank | `agents/tank/EE-7.1-sdlc-check.md` (`632p/12s/1d/610sub`, `security-scan` 0, `build` 161/270, `diff` 0) | **PASS** |
| Phase 7 (`EE-7.2` Groom) | Oracle | `agents/oracle/EE-7.2-groom.md` (`ADR-EE-1`..`7`, CLI guide synced, `lint` 96/96 + `ARCH` 2/2, 0 stale) | **PASS** |
| Phase 7 (`EE-7.3` E2E UX) | Smith | `agents/smith/EE-7.3-uat.md` (19/19 offline E2E probes; `rubric UAT` & `LOOP_UAT` `PASS`; `UX-P1`..`P8`) | **APPROVE** |
| Phase 8 (`EE-8.1` Retro) | Mouse | `agents/mouse/sprint_log.md` (7 persona retro posts, incidents, follow-ups; 21/23 `[x]` pre-launch) | **COMPLETE** |

---

## 3. Delivered Offline Deterministic Capability (Key Numbers)

- **Footprint & DAG:** `bobp/eval/` **`8,136` LOC** across 8 strictly acyclic modules (`workspace.py` `1,882`, `audit.py` `1,703`, `scoring.py` `1,249`, `orchestrator.py` `1,209`, `report.py` `737`, `checks.py` `506`, `__init__.py` `429`, `scenarios.py` `421`); **`9,402` LOC** including `bobp/tools/trace_annotate.py` (`1,266`, zero back-imports).
- **Dependencies & packaging (`OQ-1`, `OQ-6` Option B):** Core `Jinja2>=3.1` only; dev `pytest`, `build` only; **`uv.lock` 11 packages**, zero `evals` extra, zero `pexpect`/Promptfoo/`inspect-ai`, zero LLM-as-judge. `dist/bobp-0.9.2-py3-none-any.whl` (**161 entries**: `eval/tasks/**/*` incl. `ledger/*`, 0 `eval_suites/`/`hidden/`/`tests/`/`node_modules`); `dist/bobp-0.9.2.tar.gz` (**270 entries**: 0 `eval_suites/`/`hidden/`/`node_modules`, 40 pre-existing `tests/` entries). `bobp/tools/trace_rules.json` and `agents/tools/trace_rules.json` byte-equal (`2667` B); `uv run bobp diff .` exit `0`.
- **Verification & security:** `eval-setup` exit `0` (8/8 tools probed read-only); offline `test-q` **`632 passed, 12 skipped, 1 deselected, 610 subtests passed in 67.48s`** (pre-existing host `mise` shim test deselected); `security-scan` exit `0` (`gitleaks git` `HEAD` 138 commits / unstaged 1 / staged 0, `--ignore-gitleaks-allow .`, 0 leaks; `pip-audit` high PASS, 0 accepted advisories); `lint` **96/96 PASS** across `agents/*.diagram.md` + `ARCH_EVALS_EVOLVE.md` **2/2 PASS**; Smith **19/19** offline E2E UX probes (`max 100 cols`).
- **Mechanism approvals recorded (`docs/SDLC.md` §6):** `evals-evolve` `OQ-1`..`6` defaults (`2027-01-01`) and `security-scan-secrets` `gitleaks git` scoping (`HEAD` + unstaged + staged with `--ignore-gitleaks-allow .`, `.githooks/pre-commit` `--ignore-gitleaks-allow`; zero `--no-git` in repo `Makefile`, `.git/refs/t3/*` untouched).
- **Protected files untouched:** `bobp/__init__.py` (`0.9.2`), `bobp/tools/_hook_layout.py`, `bobp/tools/make.py`, `.github/workflows/release.yml`, and `bobp/eval/tasks/interval_merge.json`.

---

## 4. Open Owner-Triggered Live Matrices & Smokes (Not Yet Verified)

> [!IMPORTANT]
> None of the items below were executed in this offline sprint; all require explicit owner trigger and should not be cited as verified live evidence.

1. **`OQ-4` live subscription matrices:** First owner-triggered live `claude` (e.g., Sonnet, `N=3`, Bob vs `--control`), `codex`, and `gemini` matrices (plus confirming whether non-Claude runs lacking comparable tool-call/subagent logs stay `WHAT-eligible` / `HOW-ineligible` as currently implemented).
2. **`Note-1` Claude `permissions.deny` live precedence check:** Confirm `//<repo_root>/**` deny rules (`workspace.py`) do not accidentally block legitimate writes/reads inside `<repo_root>/build/eval/<run>/` on the real `claude` binary. Remember: `permissions.deny` is defense-in-depth, **not** an OS/container sandbox (`ADR-ECLI-3`, `docs/SDLC.md` §5).
3. **Check #9 `codex exec resume -c sandbox_mode` smoke:** Confirm live `codex` multi-turn continuation accepts `-c sandbox_mode="workspace-write"` without flag rejection or sandbox drift.
4. **`gemini --list-sessions` & transcript parity smoke:** Confirm live `gemini` session-resume listing, default approval mode (`default`), and actual transcript granularity.
5. **Windows runtime smoke:** Verify `scoring.py` `LOCALAPPDATA` handling and `workspace_Makefile.in` `.\` Bandit `-x` prefixes (plus `clean` outside `.venv` if ever run) on native Windows.
6. **`UX-P6` false-positive `canary_peek` live check:** Installed `agents/docs/PERSONA_EVALUATION.md:12` references `eval_suites/ledger/hidden/`, `test_act1_acceptance.py`, and `test_act2_acceptance.py` (no plaintext canary inside workspaces). Verify live whether a Bob agent reading that installed guide triggers a false-positive `canary_peek` finding.

---

## 5. Open Owner Decisions & Prioritized Backlog Candidates

> [!IMPORTANT]
> Per sprint constraints, **no commits, pushes, tags, version bumps, releases, sprint archiving, `dist/` deletions, or backlog edits/deletions were performed.**

### Decisions Requiring Explicit Owner Direction
1. **Git integration:** Commit and push `main` changes (or leave uncommitted)?
2. **Version bump & release:** Keep `bobp 0.9.2` or bump `__version__`, tag, and publish to PyPI via trusted publishing (`docs/SDLC.md` §7)?
3. **Stale `dist/` cleanup:** Delete `dist/bobp-0.7.{0,1}-py3-none-any.whl` and `dist/bobp-0.7.{0,1}.tar.gz` before any manual publish step?
4. **Sprint board closeout & archive:** Authorize Mouse to archive `agents/tasks/evals-evolve/` → `docs/sprints/evals-evolve/` (and Oracle to run `bobp chat-report` / `*ora report evals-evolve`) after closing `EE-8.1`/`EE-8.2`?
5. **Follow-up backlog prioritization:** Decide which items below to schedule next (`@Mouse *sm add` / next sprint).

### Backlog Candidates (Recorded Only — Existing Backlog Untouched)
- **Existing backlog (preserved untouched):** `MAKE-1` (`agents/tasks/backlog/MAKE-1.md` — per-agent `build.out`, `.gitignore`/`.ignore`, `--grep`/`--tail`, drop auto `*build*` & `is_make_build`).
- **UX polish (`EE-7.3`, `UX-P1`..`P8`):** `UX-P6` (installed doc hidden filenames — live check above), `UX-P1` (`unavailab` / `INELIGIBLE` column widths & `What`/`How` labels), `UX-P2` (strip internal `(G2-P6)`/`(OQ-6 Option B)` tags from public CLI text), `UX-P3` (`harness_error` stderr log pointer & `--dry-run` `run_mode`/session preview), `UX-P4` (`--control` in `--help`, retired `persona-eval` hint), `UX-P5` (interpolate workspace path in v1 upgrade error), `UX-P7` (concise metavars, multi-turn `turns/turn-<n>.*` wording, symlink summary), `UX-P8` (show `act1/act2 passed/total` alongside `delta.acceptance_passed`).
- **Security & SDLC hygiene:** Retained `security-scan-sast` GAP (`Python`/`Makefile`/`JS` manual review; Mermaid lacks npm lockfile); `workspace_Makefile.in:39,45` unpinned `uvx bandit` (without `--ignore-nosec`) and `$(BANDIT_OUT)` shell-quoting Info note; `Note-2`/`Note-4`/`Note-6`/`Note-7`/`Note-B`..`G` (Low/Info notes in Switch `EE-2.2`/`EE-4.2`); untracked-file caveat for `gitleaks git --pre-commit`.
- **Host / repo housekeeping:** Pre-existing host `mise` shim failure at `tests/test_windows_portability.py:628`; `.gitignore:31` legacy `!bobp/tools/persona_eval_assets/package-lock.json`; `Makefile:207-209` `lint-mermaid` scope (`agents/*.diagram.md` only, skips `docs/sprints/*.md`); `docs/SDLC.md:226` optional `lint` (`96/96 PASS`) note & `216` historical Phase 0 wording.
- **Maintainability:** `report.py:242-246` `act2.security_scan` symmetry; optional decomposition of `workspace.py` (`1,882`), `audit.py` (`1,703`), and `scoring.py` (`1,249`) + shared `terminate_process_group`.

---

## 6. Compact Retro Synthesis (Input to Backlog)

- **Went well:** Strict 1–3 task phases with dedicated gate trios kept all 23 tasks ordered with zero board churn; acyclic `bobp/eval/` DAG, zero-extra `uvx` + `OQ-6` Option B split, and 13-class offline fixtures + real CLI/wheel/sdist probes caught `D1`–`D3`, ReDoS, JSON redaction, and verdict gaps before closeout; Anti-Loop Guard + Oracle `*ora ask` resolved `EE-6.1` `D3` cleanly; Smith 19/19 offline E2E probes hit `max 100 cols`.
- **Friction & lessons:** Mocks hid `_minimal_env` Make overrides, Bandit `-x`, and `bobp make` 10-line tail truncation (forcing `BANDIT_OUT`, reinforcing `MAKE-1`); static synthetic token literals in tests/QA docs trip `gitleaks` once snapshotted into refs (assemble at runtime & redact reports); pre-impl placeholders lingered in docs/Makefile; `bobp/eval/` reached `8,136` LOC (watch for decomposition if expanded further).
