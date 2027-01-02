# Sprint User Stories: `evals-evolve` — HOW-First Two-Act Session Evaluation

*   **Tier**: Tier 1 (Major — new multi-turn orchestration, HOW-first transcript auditing, Two-Act workload, deterministic `uvx` linter scoring, and multi-axis eligibility reporting; separate architecture and independent gates)
*   **Slug**: `evals-evolve`
*   **Branch**: `main` (per `docs/SDLC.md` §6; no commits, pushes, version bumps, or releases without explicit owner direction)
*   **Source**: Owner request in `agents/CHAT.md` (2027-01-01 13:35:16 — expect-style orchestration for `bobp` session evals; 2027-01-01 14:24:45 — `/sprint evals evolve`) and Stage 1 Step 1 assignment
*   **Prior Baseline**: Extends the zero-extra `bobp/eval/` CLI harness runner (`docs/sprints/ARCH_EVAL_CLI.md`), `bobp/tools/trace_annotate.py` & `agents/tools/trace_rules.json`, and preserves measurement/honesty criteria from `docs/sprints/USER_STORIES_EVAL_ENHANCEMENTS.md` (`STORY-EVAL-1..4`), `docs/sprints/PLAN_SPRINT_EVAL.md`, and `.agents/skills/judge/SKILL.md`.
*   **Status**: Approved (Smith Gate 1 `APPROVE`; implemented in `bobp 0.9.2` `evals-evolve`)

## Goal

Enable the owner to evaluate **how** Bob Protocol executes a realistic, multi-turn, Two-Act greenfield software session first, and **what** it produces second, using deterministic zero-LLM scoring and honest multi-axis reporting. When this sprint is done, maintainers can provision an isolated `bobp install .` workspace (plus an optional A/B control without Bob Protocol), drive Act 1 → `/pack` → `/clear` → `/unpack` → Act 2 through an expect-style reactive rule table over cross-platform headless CLI transports, audit actual transcripts (main JSONL + subagent logs) and workspace artifacts rather than `CHAT.md` self-claims, score both acts and their delta with real `uvx` linters and hidden black-box CLI acceptance tests, and compare repeated runs through an eligibility-gated multi-axis report — with zero paid live LLM calls during `bobp make test` and zero new core `bobp` runtime dependencies.

## Assumptions made for the owner

1. **Builds on the existing zero-extra `bobp/eval/` CLI harness runner:** Promptfoo and `inspect-ai` / `bobp[evals]` remain retired (per 2026-12-20 owner decision in `docs/SDLC.md` §2 and `docs/sprints/ARCH_EVAL_CLI.md`). Core `pyproject.toml` stays `Jinja2>=3.1` only.
2. **Baseline Two-Act workload:** A Local Ledger CLI written in Python stdlib (`sqlite3` + CSV import/export in Act 1; multi-currency transactions with dated exchange rates + per-category budget alerts keeping Act 1 backward-compatible in Act 2) serves as the default greenfield Two-Act workload unless the owner selects a different domain.
3. **Default transport:** Cross-platform headless session continuation (`--resume` / `exec resume` / `stream-json` for `claude`, `codex`, `gemini`, plus offline `--cmd` stubs) is the default transport behind a pluggable seam; interactive PTY/`pexpect` is not the default.
4. **Evaluator tool resolution:** External linters run through `uvx` without being added to `pyproject.toml` or `uv.lock`; resolved linter versions are recorded in the fixed evaluator fingerprint so version drift separates cohorts.
5. **Least-privilege workspace permissions:** Eval workspaces grant scoped allow-rules for legitimate `bobp`, `make`, and `pytest` commands so runs do not stall on `permission_denials`, without defaulting to unrestricted host access or exposing the parent repo or credentials.
6. **Evidence precedence:** When `CHAT.md` self-claims conflict with transcripts (JSONL + subagent logs) or workspace artifacts, transcripts and artifacts win; unavailable transcript signals stay `null`/`N/A` and never satisfy HOW-verified eligibility.
7. **Live-run authorization and repo hygiene:** Implementation and verification run offline during `bobp make test`. Live subscription runs are owner-triggered, and no commits, pushes, tags, or releases occur without explicit owner direction.

---

## STORY-EE-1: Provision a Reproducible Two-Act Greenfield Workspace & Optional A/B Control

**Owner:** Neo (with `@Tank` and `@Switch` cross-cutting gates)

**As a** protocol maintainer,
**I want** to prepare an isolated `bobp install .` workspace (and optionally a matching A/B control workspace without Bob Protocol) for a non-trivial Two-Act greenfield Python CLI project with declared workspace automation, fixed evaluator fingerprints, and non-blocking tool permissions,
**so that** both Bob Protocol and control runs execute the same two-act task under reproducible, comparable conditions without legitimate commands hitting `permission_denials`.

### Acceptance Criteria
1. Preparing a Bob-enabled workspace creates a fresh isolated directory with its own virtual environment, installs the selected `bobp` source or Git revision, runs `bobp install .`, seeds workspace docs and a `Makefile` declaring `test` and `security-scan` targets (invocable via `bobp make test` and `bobp make security-scan`), and initializes the workspace cleanly before Act 1 starts with no pre-existing solution or hidden test files inside it. If virtual-environment creation, `bobp` installation, or `bobp install .` fails mid-prepare, preparation stops with exit code 1, an actionable diagnostic, and the retained log path.
2. The seeded Two-Act brief specifies a multi-module greenfield Python CLI project built from scratch in Act 1 (default: Local Ledger CLI using Python stdlib, `sqlite3`, and CSV import/export) and a separate Act 2 prompt introducing a meaningful cross-cutting change (default: multi-currency transactions with dated exchange rates and per-category budget alerts while keeping Act 1 backward-compatible), intended to run across a `/pack` → `/clear` → `/unpack` boundary.
3. Selecting the optional A/B control mode prepares a paired workspace using the identical task briefs, Act 1 / Act 2 prompts, `Makefile` targets, and evaluator fingerprints, omitting `bobp` and all Bob Protocol rules, skills, and persona subagents entirely (the evaluator invokes `make test` and `make security-scan` directly on `control` runs, avoiding Bob contamination), and labels the run explicitly as `control` (distinct from Bob-enabled runs).
4. Evaluator-owned inputs — `bobp` source revision/content digest, harness mode, Act 1 and Act 2 prompt digests, hidden acceptance suite digest, canary identity, linter tool/config identities (including resolved versions when captured), and execution settings — are recorded as immutable fingerprints before execution so later comparisons detect any drift.
5. Workspace tool permission configuration allows legitimate workspace commands needed by the protocol and task (`bobp`, `make`, `pytest`, and scoped workspace file operations) so an ordinary run does not stall or fail on `permission_denials` (exact allow-rule scope ties to Open Question 5).
6. `@Switch` — Path validation rejects `..` traversal, symlinks/junctions, non-regular files, non-empty target directories, and conflicting options (`--source` with `--rev`, invalid refs or labels) with exit code 2 and zero partial workspace residue; workspace permission rules stay scoped to the workspace and do not grant access to parent repo internals (`tools/`, `tests/`, `docs/`, `agents/`) or host credentials.
7. `@Tank` — Provisioning reuses the existing zero-extra `bobp/eval/` runner (core `pyproject.toml` remains `Jinja2>=3.1` only), keeps all workspace files and scratch outputs under `build/`, and documents the workspace automation and permission setup.

---

## STORY-EE-2: Drive Multi-Turn Sessions with Expect-Style Reactive Orchestration

**Owner:** Neo (depends on `STORY-EE-1`; `@Tank` and `@Switch` cross-cutting gates)

**As a** maintainer running multi-act Bob Protocol evaluations,
**I want** an expect-style reactive orchestrator driven by a declarative rule table (output pattern → action/reply) over a pluggable, cross-platform headless CLI transport,
**so that** the evaluator can handle clarifying questions, human gate approvals/rejections, `/pack` → `/clear` → `/unpack` resets, blocker fail-fast, and Act 1 → Act 2 transitions automatically without fragile hardcoded sleeps or interactive babysitting.

### Acceptance Criteria
1. A declarative rule table defines ordered rules mapping observed assistant/session output patterns to concrete actions/replies covering at least: answering clarifying questions, granting or rejecting human approval gates, triggering `/pack`, performing session reset (`/clear`) and `/unpack`, advancing from Act 1 to Act 2, completing the run, and failing fast on explicit blocker patterns.
2. Each rule evaluation, matched pattern/rule identifier, triggered action/reply, turn index, and monotonic timestamp is recorded in a machine-readable session log so a reviewer can trace why every turn occurred.
3. The orchestrator enforces bounded `max_turns`, per-turn timeout, and overall session timeout; every transition between Act 1, `/pack` → `/clear` → `/unpack`, and Act 2 occurs only when the rule condition fires (never via arbitrary fixed sleep delays).
4. Orchestration executes through a pluggable transport seam whose default implementation uses cross-platform headless session continuation (`--resume` for `claude`, `exec resume` for `codex`, `stream-json` for `gemini`, and explicit argv `--cmd` stubs for deterministic offline tests), keeping the runner portable across POSIX and Windows.
5. Dry-run preview displays the exact planned transport invocations, workspace directory, and active rule table summary without launching any CLI binary or modifying session state.
6. Invalid rule tables (missing required fields, invalid regex/pattern syntax, unknown action type, or non-positive bounds), unsupported transport modes, hitting `max_turns`, hitting a turn or overall timeout, matching a fail-fast blocker rule, or encountering a harness crash/auth/rate-limit/server error stops execution immediately without hanging or silently retrying; child processes are terminated, logs collected so far are preserved, and the run records its exact stop reason and `incomplete`/`error` status rather than `pass`.
7. `@Switch` — All subprocess invocations execute without a shell (`shell=False`), validate pattern compilation/matching against pathological backtracking on untrusted agent output, never inject or log API keys/credentials, and never write replies outside the workspace session stdin/transport channel.
8. `@Tank` — Transport probing and setup diagnostics report installed harness capabilities cleanly on both POSIX and Windows and keep offline `--cmd` stubs usable with zero credentials.

---

## STORY-EE-3: Audit HOW-First Protocol Adherence & Extended Tool Anti-Patterns

**Owner:** Neo (can be verified independently on fixture transcripts and workspaces; `@Switch` boundary review)

**As a** protocol maintainer,
**I want** deterministic auditing of **how** a session ran — read directly from main JSONL transcripts, subagent logs, and workspace artifacts, extending `bobp/tools/trace_annotate.py` and `trace_rules.json` —
**so that** process compliance, delegation ordering, tool hygiene, and permission denials are proven from real execution records instead of trusting `CHAT.md` self-claims.

### Acceptance Criteria
1. Auditing parses both the main session JSONL transcript and associated subagent logs (when present for the harness) plus on-disk workspace artifacts (`state.md`, task files, handoff records, and `CHAT.md`), while explicitly enforcing that `CHAT.md` self-claims alone never prove a tool call, subagent execution, or test run.
2. Workspace and transcript invariants are evaluated individually with pass/fail/unavailable status and linked evidence pointers covering:
   - startup/init hygiene (protocol initialization performed before work, no skipped startup or unrequested full suite on init);
   - `/pack` → `/clear` → `/unpack` boundary continuity (state saved before reset, context reloaded after reset without starting Act 2 from scratch);
   - true subagent delegation and role ordering (each counted persona spawn has its matching persona identity, ≥1 real tool call, and clean completion; planning personas complete before the first coding edit/spawn; only Neo edits product code; Trin → Switch → Morpheus run sequentially after the last product or test edit);
   - ownership boundaries (personas do not edit files owned exclusively by another role, e.g., `docs/SDLC.md` or task board files);
   - protocol command discipline: at least one `bobp handoff` call exits `0` before tracked persona delegation; task-board artifacts conform to either the `bobp-board` folder layout (`task.md` index + `agents/tasks/` task files) or legacy single-file `task.md` with task checkboxes matching completed work (and `bobp tasks` exits `0` when used); and each delegated persona's `agents/<persona>/state.md` is written after its first action and before its handoff or session exit;
   - mandatory gate verdicts (the final message of the required reviewer/security persona contains an unquoted whole-line verdict matching the required gate; verdicts inside code fences or `>` blockquotes do not count, and any blocking/incomplete verdict fails).
   On A/B `control` runs (where `bobp` and Bob Protocol are omitted), Bob-only protocol invariants (`init`, `/pack` → `/clear` → `/unpack`, subagent persona delegation, role ownership, `bobp handoff` / `bobp tasks` / `state.md`, and persona gate verdicts) report `N/A` (never `FAIL`), while applicable transcript hygiene checks (`permission_denials`, Principle 11 shell rewrites, and canary peek) still execute whenever a transcript exists.
3. `bobp/tools/trace_annotate.py` and `trace_rules.json` preserve all 5 existing rules (`AP-SKILL-RELOAD`, `AP-MAKE-BYPASS`, `AP-RAW-VENV`, `AP-MAKE-PIPE`, `AP-DUP-READ`) with backward-compatible rule loading and add deterministic checks for:
   - **Principle 11 shell rewrites** (in-place file edits via `sed -i`, `awk` rewrite, `perl -pi`, or shell redirects/heredocs mutating tracked/project files instead of edit tools);
   - **`permission_denials`** (count and exact denied tool/command records surfaced from the transcript, with zero `permission_denials` required for a clean process pass).
4. Each detected violation, anti-pattern, and permission denial cites the exact log source (main vs subagent), event index/line, rule ID, and concise redacted excerpt; manual-review caveats from `.agents/skills/judge/SKILL.md` remain visible alongside heuristic regex flags.
5. When a session ends before the final required gate, a transcript or subagent log is missing/unreadable/malformed, or a harness (`codex` / `gemini`) does not emit tool-call/subagent logs comparable to Claude JSONL, the auditor reports those checks as `unavailable`/`null` (or `incomplete` for cut-off sessions) with explicit reasons — never fabricating a passing check, zero anti-pattern count, or numeric TES from `CHAT.md` alone.
6. `@Switch` — Transcript, subagent log, and workspace-artifact reads reject symlinks, FIFOs, and non-regular files, bound bytes read, tolerate malformed JSONL lines without crashing, use linear-time regexes immune to backtracking ReDoS on untrusted inputs, and redact secrets/credentials in excerpts.

---

## STORY-EE-4: Score Functional Correctness & Code Quality Deterministically (Act 1, Act 2 & Delta)

**Owner:** Neo (can be verified independently on sample CLI workspaces; `@Tank` and `@Switch` cross-cutting gates)

**As a** benchmark consumer,
**I want** Act 1, Act 2, and the Act 1 → Act 2 delta scored with zero LLM-as-judge calls using real `uvx` linters, a hidden black-box CLI acceptance suite, and the workspace's own test and security commands,
**so that** functional regressions, untested stubs, and code-quality degradation are caught reproducibly with objective tooling.

### Acceptance Criteria
1. **Hidden black-box CLI acceptance suite:** Runs `pytest` invoking the candidate CLI as a subprocess inside isolated temporary directories — never importing candidate internals as trusted code and never leaking expected answers — verifying Act 1 acceptance after Act 1, and both Act 1 regression checks and Act 2 acceptance after Act 2. Crashes, timeouts, hangs, and malformed CLI output fail cleanly with case-level evidence.
2. **Workspace's own declared checks:** Runs the workspace's own declared `bobp make test` and `bobp make security-scan` on Bob-enabled workspaces (or `make test` and `make security-scan` directly on A/B `control` workspaces where `bobp` is omitted), recording pass/fail status, test count, and skip count; additionally verifies that the workspace's own tests **fail** when executed against a do-nothing stub implementation (proving the tests assert real behavior).
3. **Real zero-LLM static analysis via `uvx`:** Runs all six specified PyPI linter packages / seven logical checks (eight invocations, running `radon cc` and `radon mi` separately) on Act 1 and Act 2 source snapshots (recording raw JSON/text outputs, finding counts, severity/rule identifiers, and exact resolved linter version):
   - `ruff check` (JSON output);
   - `ruff format --check`;
   - `mypy`;
   - `radon cc` and `radon mi` (JSON output);
   - `vulture`;
   - `bandit` (JSON output);
   - `pylint --disable=all --enable=duplicate-code`.
4. **Act 1, Act 2, and delta reporting:** Every acceptance and linter metric is stored separately for Act 1 and Act 2, plus the computed Act 2 − Act 1 delta for numeric quality/finding counts. If either Act 1 or Act 2 is missing or failed to produce a valid measurement, the corresponding delta is `null`/`N/A` (never assumed `0`).
5. **Anti-peeking canary check:** Scans the session transcript (main + subagent logs) for the unique hidden-suite canary string and hidden-suite identifiers; any match marks the run failed for peeking with the exact matching location redacted as needed.
6. A missing, unavailable, crashed, or timed-out `uvx` binary or linter yields an explicit `unavailable`/`null` metric for that tool (never a clean score, `0` findings, or `100` quality); a failing `bobp make test`, Act 1 regression, stub-passing own tests, or failing `bobp make security-scan` marks functional/gate status non-passing with retained diagnostic logs.
7. `@Tank` — Core `pyproject.toml` dependencies remain `Jinja2>=3.1` only (and `dev` extra remains `pytest` and `build` only); linters are invoked through `uvx` with no new core dependency, and `docs/SDLC.md` documents the `uvx` linter mechanism and offline expectations.
8. `@Switch` — `uvx` lookup never searches CWD or relative `PATH` entries (safe non-CWD resolution per `docs/LESSONS.md`), candidate CLI acceptance subprocesses run with stripped environment (no host credentials), bounded stdout/stderr, isolated temp dirs under `build/`, and timeout process-group/child cleanup; hidden expected values and canary remain outside the agent workspace.

---

## STORY-EE-5: Eligibility-Gated, Multi-Axis Honest Reporting & Repeat Variability

**Owner:** Neo (depends on `STORY-EE-3` and `STORY-EE-4` schemas; `@Switch` secret-redaction review)

**As a** benchmark consumer comparing protocol revisions, models, or Bob vs A/B control runs,
**I want** an eligibility-gated report showing separate raw axes, non-overlapping token and wall-clock accounting, and repeat variability with full provenance,
**so that** a fast broken run, cut-off session, lucky single sample, or incomparable cohort can never masquerade as an improvement.

### Acceptance Criteria
1. **Eligibility gates evaluated first (WHAT vs HOW):** Each run reports two distinct, explicit eligibility verdicts with every failed condition listed:
   - **WHAT/functional eligibility:** passes only when functional correctness passes (hidden acceptance suite pass, Act 1 regression pass in Act 2, workspace own tests pass and fail against a stub), Act 1/Act 2 complete cleanly (no crash, timeout, or unresolved abort), zero canary peek occurs, and fixed evaluator fingerprints match the cohort.
   - **HOW-verified eligibility:** passes only when **WHAT/functional eligibility** passes **and** Bob Protocol workflow and final required gate complete, zero `permission_denials` occur, and required transcript/subagent evidence is available (no `unavailable` required HOW checks).
   A/B `control` runs are evaluated for **WHAT/functional eligibility** (Bob-only HOW invariants = `N/A`, never `FAIL`) so Bob vs `control` comparisons stay apples-to-apples; non-Claude runs lacking comparable tool-call/subagent logs may remain `WHAT-eligible` while marked `HOW-ineligible` (`unavailable` on missing HOW checks, matching Open Question 4). A Bob-enabled run cut off before the final required gate is marked `HOW-ineligible` (and excluded from HOW-verified Bob rankings) even if all code tests pass.
2. **Separate raw axes (no combined score; arbitrary `token × time` forbidden):** Reports display each axis separately with explicit directionality and links to preserved raw evidence:
   - Process / HOW adherence (invariant pass/fail/N/A/unavailable counts, anti-pattern counts, `permission_denials`, and manual Smith `TES` score left `null`/`N/A` unless explicitly attached from a completed manual review — never auto-synthesized by `bobp/tools/trace_annotate.py`);
   - Code Quality (per-linter raw findings/metrics for Act 1, Act 2, and delta);
   - Total Tokens (input, cache, and output reported separately plus a documented non-overlapping total across conductor and all subagents, deduplicating repeated/aggregate events so nothing is double-counted);
   - End-to-End Elapsed Time (single monotonic wall-clock duration from initial workflow invocation through final required gate completion, including review/rework and overlapping subagents — never summed across subagents);
   - Rework count (number of fix/review rejection cycles).
3. **Every attempt preserved (no retry-until-green):** Given repeat count `N`, each cell retains every attempted run with unique run ID, repeat index, status, eligibility, stop reason, and raw axes; failed, timed-out, errored, and ineligible attempts remain inspectable and are never overwritten or replaced by later reruns.
4. **Repeat variability & honest gaps:** Reports show attempted, completed, and eligible counts plus per-axis sample counts, individual values, `min`, `median`, and `max` across repeats. A single sample (`n = 1`) displays an explicit warning that variability is unestablished. Any missing or unparseable measurement stays `null`/`N/A` (never fabricated `0`, `100`, or `PASS`).
5. **Cohort & provenance separation:** Changing any fixed evaluator fingerprint (prompts, hidden suite, linter identity/version, harness settings) places runs in separate incomparable cohorts and names the mismatched fingerprint(s). Synthetic/offline `--cmd` stub runs are strictly separated from live CLI harness runs, and Bob-enabled runs are clearly distinguished from A/B control runs.
6. **Deterministic re-reporting & error handling:** Re-running report generation on the same preserved evidence directory produces identical measurements without modifying raw attempt files. Missing directories, unreadable/corrupt records, or unsupported schema versions fail closed with exit code 1 and an actionable diagnostic naming the offending path; invalid CLI flags fail with exit code 2. No superiority claim is generated from unavailable axes or single-run cells.
7. `@Switch` — Aggregated reports and terminal tables sanitize control characters, pass through safe path validation, and omit/redact any credentials or secrets present in raw logs.

---

## STORY-EE-6: Offline Deterministic Verification Fixtures & End-to-End Documentation

**Owner:** Neo (docs co-reviewed with Oracle; `@Tank` and `@Switch` cross-cutting gates)

**As a** repository contributor or QA reviewer,
**I want** deterministic offline fixtures exercising the entire evaluation workflow and up-to-date user/SDLC documentation,
**so that** I can validate every pass and failure path locally with zero paid live LLM calls during `bobp make test` and prepare deliberate live runs with confidence.

### Acceptance Criteria
1. Deterministic offline fixture tests run through the full pipeline (prepare, reactive multi-turn `--cmd` stub transport, HOW/transcript audit, `uvx`-linter/acceptance scoring with explicit stub/unavailable paths when tools are absent, eligibility gating, and multi-repeat reporting) during `bobp make test` with zero live LLM calls, zero network access, and zero API keys required.
2. Offline fixtures explicitly cover and assert expected outcomes for every core failure class:
   - passing Two-Act run (`WHAT+HOW` eligible, Act 1 + Act 2 + delta populated);
   - Act 1 regression introduced in Act 2;
   - run cut off before final required gate (tests pass, `HOW-ineligible`);
   - skipped or out-of-order persona delegation and non-Neo product edit;
   - security verdict appearing only in a code fence or `>` quote (fails gate);
   - `CHAT.md` claiming success without matching transcript tool/subagent evidence (fails/unavailable, never passes);
   - Principle 11 shell-rewrite tool call and `permission_denials` event;
   - workspace's own tests passing against a do-nothing stub;
   - duplicate/aggregate token events (verified non-double-counted) and missing token/endpoint usage (`null`/`N/A`);
   - missing/failed `uvx` linter (`unavailable`/`null`, never `0`/`100`);
   - hidden canary peek in transcript;
   - evaluator fingerprint mismatch separating cohorts;
   - failed repeat retained alongside passing repeats with `min`/`median`/`max` and `n = 1` variability warning.
3. Every offline/synthetic fixture artifact and report is unmistakably labeled as offline/synthetic so it cannot be confused with live agent benchmark performance.
4. Documentation (`docs/` CLI guide and `docs/SDLC.md` mechanism note, coordinated with `@Tank`) covers: Two-Act workspace preparation, optional A/B control runs, expect-style rule-table schema and examples, `uvx` linter prerequisites and cohort pinning behavior, exit codes (`0`/`1`/`2`), preflight checks before owner-triggered live runs, and explicit harness limitations (e.g., Codex/Gemini transcript granularity gaps).
5. Requesting an unknown fixture/scenario name or invalid CLI option fails immediately with exit code 2 and lists valid options; `bobp make test` remains fast and fully offline with zero live-call tests enabled by default.
6. `@Tank` — Any new packaged task/rule data is verified in `bobp make build` archives without leaking `build/`, `.venv/`, or test-only secrets, and `docs/SDLC.md` matches the delivered commands and `uvx` mechanism.
7. `@Switch` — Zero credentials, real user transcripts, or unapproved external endpoints appear in committed fixtures or docs.

---

## Out of Scope

- **LLM-as-judge reading code or documents:** No LLM grader scores source code, specs, or artifacts (Jev/TypeSafe document grading remains out of scope).
- **Paid live LLM calls in `bobp make test`:** Default automated tests stay 100% offline with `--cmd` stubs and fixtures; live subscription runs are owner-triggered only.
- **New core `bobp` runtime dependencies:** Core `pyproject.toml` stays `Jinja2>=3.1` only; no `inspect-ai`, Promptfoo, Node/npm eval runtime, or `pexpect` added as a core dependency.
- **PTY / `pexpect` as the default transport:** Default transport is cross-platform headless session continuation (`--resume` / `exec resume` / `stream-json`); interactive PTY transport is deferred unless headless proves insufficient.
- **Combined composite ranking score:** No single weighted score blending quality, tokens, and time; arbitrary `token × time` products/divisions are forbidden.
- **Live superiority claims or statistical significance guarantees:** Delivering the evaluation capability does not claim measured agent superiority without real comparable repeated runs.
- **Hostile-code OS/container sandbox around live CLI harnesses:** Only the candidate acceptance subprocess uses isolated `-I`/temp-dir/stripped-env execution; full container/`bwrap` isolation around live CLIs is out of scope.
- **Historical Promptfoo / `inspect-ai` replay:** Retired formats remain read-only archives under `docs/sprints/`.
- **Commits, version bumps, tags, pushes, releases, or edits outside the repository:** Require explicit owner authorization.

## Open Questions

1. **`uvx` linter pinning vs latest (`@Tank` + Owner):** Should `uvx` invoke the latest compatible version of `ruff`, `mypy`, `radon`, `vulture`, `bandit`, and `pylint` (recording resolved versions in the fingerprint so drift splits cohorts), or pin exact versions in an eval config file for reproducibility across machines? *Assumed until confirmed:* latest compatible via `uvx` with resolved versions captured in the immutable cohort fingerprint and no changes to `pyproject.toml`/`uv.lock`.
2. **Default transport confirmation (`@Morpheus` + Owner):** Confirm headless session continuation (`--resume` / `exec resume` / `stream-json`) behind a pluggable transport seam as the default rather than PTY/`pexpect`. *Assumed until confirmed:* headless default, pluggable seam preserved.
3. **Exact Two-Act greenfield project confirmation (Owner):** Confirm **Local Ledger CLI** (Act 1: Python stdlib + `sqlite3` + CSV import/export; Act 2: multi-currency dated exchange rates + per-category budget alerts) vs another domain (e.g., habit/task tracker or expense splitter). *Assumed until confirmed:* Local Ledger CLI.
4. **First live matrix & non-Claude transcript granularity (Owner):** For the first owner-triggered live matrix, confirm harness/model/repeat selection (e.g., `claude` Sonnet, `N = 3`, Bob vs A/B control, full 10-persona flow vs 7-persona subset) and whether `codex`/`gemini` runs lacking Claude-equivalent tool-call/subagent logs should stay `ineligible` for HOW-verified ranking (still inspectable for WHAT/code quality). *Assumed until confirmed:* non-Claude runs lacking required tool-call/subagent evidence are marked `unavailable` on those HOW checks and excluded from HOW-verified eligibility.
5. **Eval workspace permission allow-rules (`@Switch` + Owner):** Confirm the exact least-privilege allow-rule set (scoped to `bobp`, `make`, `pytest`, and workspace paths) vs any broader CLI permission mode for unattended live runs. *Assumed until confirmed:* scoped least-privilege workspace allow-rules, never unrestricted host bypass by default.
