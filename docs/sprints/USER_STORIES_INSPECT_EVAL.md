# Sprint User Stories: `bobp/eval/` Powered by `inspect-ai`

> **Sprint record (2027-01-01).** For the current evaluation runner, see the [CLI guide](../../agents/docs/PERSONA_EVALUATION.md).

*   **Branch**: `sprint-inspect-eval`
*   **Source**: User request in session 2026-12-20 (`/sprint impl new eval arch`), following Morpheus's read-only audit (`agents/morpheus/eval-architecture-audit.md`) and user decisions on dropping Promptfoo, latest-by-default dependencies, no backward compatibility, and simplifying candidate correctness checks.
*   **Tier**: Tier 1 (Major — replaces the evaluation subsystem, CLI surface, and optional dependency architecture)
*   **Status**: Draft — awaiting Smith Gate 1

## Goal

Replace the flat `bobp/tools/persona_eval*.py` modules and Node/Promptfoo/Python wrapper sandwich with a small, cohesive Python-only `bobp/eval/` package powered by `inspect-ai` under the optional `bobp[evals]` extra. When this sprint is done, maintainers can compare Bob Protocol revisions across models and repeats using a single `bobp eval` CLI with zero Node.js/npm prerequisite, run fast credential-free demos and automated tests offline via `mockllm/model`, and inspect correctness, code quality, token usage, and elapsed time locally via `inspect view` and a concise CLI summary — while keeping the core `bobp` install lightweight (`Jinja2>=3.1` only).

## Assumptions made for the owner

1. **CLI name:** The new CLI command is `bobp eval` and the legacy `bobp persona-eval` subcommand is removed with no alias or backward-compatibility shim (consistent with the owner's "no backward compatibility" directive).
2. **Legacy experiment data:** Reading or replaying historical Promptfoo experiment directories and reports is not supported; existing historical artifacts under `docs/sprints/` remain untouched as read-only records.
3. **One-time setup command:** `bobp eval` provides a setup/help option that prints install instructions (`pip install 'bobp[evals]'` / `uv sync --extra evals`) without installing anything itself.
4. **AST quality scoring formula:** The existing 4-rule Python AST SAST rubric (`dynamic-execution`, `shell-execution`, `unsafe-deserialization`, `bare-except`; starting at 100, −20 per high, −5 per medium, floored at 0) is preserved unchanged as a narrow candidate quality signal, not a repository-wide security scan.
5. **Default task:** The benchmark continues to use `merge_intervals` (30 test cases) as its built-in coding task, with the prompt rewritten in plain English (avoiding awkward "endpoints" jargon).
6. **Makefile / SDLC transition:** `install-evals` and `benchmark-eval` are updated to invoke `bobp eval` (or replaced with clean `eval` equivalents), `security-scan-npm` is removed or scoped out because the npm lockfile is deleted, and `security-scan-python` audits `--extra evals` alongside `--extra dev`. Tank owns the exact target naming in `docs/SDLC.md`.

---

## STORY-IEVAL-1: Lightweight Core Package, Optional `bobp[evals]` Extra & Legacy Removal

**Owner:** Neo (with `@Tank` and `@Switch` cross-cutting gates)

**As a** Bob Protocol user or maintainer,
**I want** core `bobp` to install with only `Jinja2>=3.1`, evaluations to live cleanly in `bobp/eval/` behind the optional `bobp[evals]` extra (`inspect-ai`, unpinned), and the Promptfoo/Node/flat `persona_eval_*` files to be removed,
**so that** standard installs stay fast and minimal with zero Node.js/npm requirement for evaluations, and the codebase has one small, maintainable Python eval subsystem.

### Acceptance Criteria
1. Core `pyproject.toml` runtime dependencies list only `Jinja2>=3.1` (no `inspect-ai`, no Node/npm packages, and no dead `typesafe-sdk`).
2. `[project.optional-dependencies].evals` declares `inspect-ai` unpinned (latest compatible version policy; resolves on Python 3.15 for Linux `aarch64` and Windows `x86_64` from prebuilt wheels) and `@Tank` confirms `uv.lock` is updated and committed to git.
3. Promptfoo, `bobp/tools/persona_eval_assets/package.json`, the 9,674-line `package-lock.json`, the `workflow_provider.py` and `benchmark_assertion.py` shims, and all flat `bobp/tools/persona_eval*.py` files are deleted, and no evaluation path invokes Node.js, npm, or Promptfoo.
4. `bobp/eval/` replaces the deleted flat files, reuses shared helpers from `bobp/tools/_common.py` rather than duplicating path/I/O/root-discovery helpers, and exposes the single CLI entry point `bobp eval` (with `bobp persona-eval` removed).
5. Running any `bobp eval` evaluation action when `bobp[evals]` is not installed never attempts to install packages or reach the network; it exits non-zero immediately with an actionable message showing `pip install 'bobp[evals]'` and `uv sync --extra evals`.
6. Running retired `bobp persona-eval` exits non-zero as an unknown subcommand and directs the user to available subcommands including `eval`.
7. `@Tank` — `bobp make build` produces a wheel and sdist that include `bobp/eval/` data files and contain zero `node_modules/`, zero Promptfoo manifests/lockfiles, and zero deleted `persona_eval*` modules; `Makefile` and `docs/SDLC.md` reflect the new `bobp[evals]` extra and drop the deleted Promptfoo lockfile/setup references.
8. `@Switch` — `bobp make security-scan` succeeds without referencing the deleted `bobp/tools/persona_eval_assets` lockfile, and Python dependency auditing covers the `evals` extra (`--extra evals`) alongside `--extra dev`.

---

## STORY-IEVAL-2: Snapshot Bob Protocol Revisions for Reproducible Comparison

**Owner:** Neo (depends on STORY-IEVAL-1; `@Switch` boundary review)

**As a** protocol maintainer comparing prompt and skill changes,
**I want** to snapshot the 10 personas, their role skills, `AGENTS.md`, and `bob-protocol` skill from explicit Git revisions or local directories before running an evaluation,
**so that** every run measures the exact template contents I specified and records traceable identity for each revision.

### Acceptance Criteria
1. Given a valid Git revision (commit SHA, branch, or tag) or a local directory containing the required Bob Protocol template files, `bobp eval` captures the 10 personas, their role skills, `AGENTS.md`, and `bob-protocol` skill as immutable snapshot data with recorded content digests.
2. Snapshot creation accepts multiple revisions in a single run specification so a baseline and one or more candidate revisions can be compared side by side.
3. Snapshots never execute code from a captured revision or modify the working tree, Git HEAD, or source directory.
4. `@Switch` — Snapshot reads and writes reuse `bobp/tools/_common.py` safe-I/O protections and refuse parent traversal (`..`), symlinks/junctions, non-regular files, and oversized inputs with a clear non-zero error naming the rejected path, leaving no partial snapshot output behind.
5. Supplying an empty revision list, duplicate revision labels, an unknown Git revision, or a directory missing required template files fails closed with a non-zero exit and an error naming the invalid or missing revision/file.

---

## STORY-IEVAL-3: Run Multi-Model × Revision × Repeat 15-Stage Workflow Evaluations

**Owner:** Neo (depends on STORY-IEVAL-1 and STORY-IEVAL-2; `@Switch` safety review)

**As a** protocol maintainer evaluating how well Bob Protocol guides LLMs,
**I want** to execute the 15-stage workflow across the 10 personas for a matrix of models × template revisions × repeat counts using `inspect-ai` (`eval_set` + `epochs=N`),
**so that** I can compare prompt/protocol revisions reliably across models and account for model variance with repeated trials.

### Acceptance Criteria
1. Running `bobp eval` with a matrix of $M$ models, $R$ template revisions, and $N$ repeats (`epochs=N`) schedules and executes all $M \times R \times N$ workflow attempts via `inspect-ai`'s `eval_set`, keeping each attempt isolated and labeled with its model, revision, and epoch.
2. Each workflow attempt runs the 15 sequential stages across the 10 personas using that attempt's frozen snapshot text and bounded repair iterations when a review stage rejects the candidate implementation (stopping once the configured repair limit is reached).
3. Live (non-mock) model runs require explicit authorization (e.g., `--allow-paid`) and valid provider credentials; invoking a live model without explicit authorization exits non-zero before making any network or API call.
4. `@Switch` — If a model call fails due to missing/invalid credentials, HTTP/API error, timeout, malformed JSON, or truncated output, the attempt fails cleanly without crashing the remaining matrix attempts, never leaks API keys or secrets into logs/reports, and records the failure reason for that attempt.
5. Invalid run configurations (e.g., non-positive epoch count, unknown model identifier format, missing snapshot input, or invalid option combinations) are rejected before launching any evaluation with exit code 2 (or clear non-zero usage error) and an actionable stderr message.

---

## STORY-IEVAL-4: Fast, Cross-Platform Candidate Correctness & Quality Scoring

**Owner:** Neo (depends on STORY-IEVAL-1; `@Switch` subprocess boundary review)

**As a** maintainer reviewing evaluation results on Linux, macOS, or Windows,
**I want** each candidate `merge_intervals` solution to be described in plain English, verified in a fast isolated Python subprocess (`-I -S`), and scored by the 4-rule AST quality scanner,
**so that** correctness works identically across platforms with zero container/namespace blockers and produces clear, debuggable pass/fail and quality signals.

### Acceptance Criteria
1. The built-in `merge_intervals` task prompt describes all behavioral and validation requirements (lists of two-integer `[start, end]` pairs with `start <= end`, no `bool`, merging overlaps and touching intervals, leaving gaps separate, empty input, negatives, zero-length intervals, no input mutation, rejecting generators without consuming them, `ValueError` on invalid input, stdlib only) in plain English without awkward "endpoints" jargon.
2. Candidate execution runs inside an isolated Python subprocess (`-I -S`, clean minimal environment, configurable timeout, bounded stdout) on Linux, macOS, and Windows — with no `bwrap`, no Docker/WSL, no `/usr/lib` hashing, no `RLIMIT_NPROC`, and no `builtins`/`json` tamper snapshot or completion nonce ceremony.
3. All 30 `merge_intervals` test cases are evaluated: a correct implementation passes the correctness gate, a wrong implementation fails with failing case ID(s), a crashing implementation fails with its error classification, and an infinite-loop/slow implementation terminates cleanly at the timeout and fails the gate.
4. The 4-rule AST scanner (`dynamic-execution`, `shell-execution`, `unsafe-deserialization`, `bare-except`) evaluates candidate `solution.py` exactly once per attempt, computing a 0–100 quality score (100 minus 20 per high and 5 per medium finding, floored at 0) with findings pointing to rule, severity, line, and snippet; missing, unparseable, or oversized source yields an unavailable (`null`) quality score rather than `0` or `100`.
5. `@Switch` — Candidate execution never passes provider credentials or parent environment variables to the subprocess, caps stdout so runaway output cannot exhaust memory, and cleans up timed-out child processes before returning.

---

## STORY-IEVAL-5: Offline Credential-Free Demo & Deterministic Verification

**Owner:** Neo (depends on STORY-IEVAL-1, STORY-IEVAL-3, and STORY-IEVAL-4)

**As a** developer or CI/local tester without API keys,
**I want** to run an offline end-to-end evaluation demo and automated tests using `inspect-ai`'s `mockllm/model`,
**so that** I can verify the full `bobp eval` pipeline in seconds at $0 cost with zero network access.

### Acceptance Criteria
1. Running `bobp eval` in demo/offline mode uses `inspect-ai`'s `mockllm/model`, makes zero external network calls, requires zero API keys or `--allow-paid`, and completes a full 15-stage workflow attempt against real snapshot data, subprocess correctness checking, and AST quality scoring.
2. Offline scenarios deterministically cover at least: passing (`good`), repair-then-pass (`repair`), wrong output (`wrong`), candidate crash (`crash`), candidate timeout (`timeout`), exhausted repair limit (`exhausted`), and malformed/missing model output or missing usage accounting.
3. Each offline failure scenario yields the expected observable gate verdict (e.g., `good` and `repair` pass correctness; `wrong`, `crash`, and `timeout` fail correctness; missing usage leaves token count unavailable rather than `0`), and runs clearly report that they used synthetic/mock output so they cannot be confused with live model benchmarks.
4. Offline runs write their outputs and logs under project-local scratch (`build/` or the user-specified output directory), never under `/tmp` or outside the requested path.
5. Requesting an unknown offline scenario name fails immediately with a non-zero exit listing the valid scenario names.

---

## STORY-IEVAL-6: Inspectable Reports & CLI Summary (`inspect view` + Metrics)

**Owner:** Neo (depends on STORY-IEVAL-3, STORY-IEVAL-4, and STORY-IEVAL-5)

**As a** protocol maintainer reviewing evaluation results,
**I want** every evaluation run to save standard `inspect-ai` logs viewable locally with `inspect view` and print a concise CLI summary of correctness, quality, total tokens, and elapsed time,
**so that** I can compare revisions and models at a glance in the terminal and drill into individual stage transcripts offline in the browser when needed.

### Acceptance Criteria
1. Every completed `bobp eval` run writes standard `inspect-ai` evaluation log files into the run's output directory (defaulting under `build/`), and running `inspect view --log-dir <dir>` opens those logs locally offline without modifying them.
2. The CLI prints (and optionally writes) a structured summary grouped by model, revision, and epoch showing all four metrics: **correctness** (pass/fail gate), **quality** (0–100 score), **total tokens**, and **elapsed time** (seconds).
3. Missing, failed, or unknown measurements (e.g., missing provider token usage, unparseable candidate source for SAST, or aborted run) are displayed as unavailable (`null` / `N/A`), never coerced to `0` or counted as passing.
4. Synthetic/mock (`mockllm/model`) rows are explicitly labeled as offline/synthetic and kept visibly distinct from live model rows in both the CLI summary and output metadata.
5. Running the summary/report command against a missing, empty, or corrupted log directory fails cleanly with a non-zero exit and an actionable message identifying the path problem.

---

## Out of Scope

- **Live paid API evaluation runs during this sprint:** No `ANTHROPIC_API_KEY` or other paid provider credits will be spent; live provider wiring is verified structurally/config-wise and kept gated behind `--allow-paid`.
- **OS/container sandboxing (`bwrap`, Docker, WSL namespaces):** Intentionally dropped for local cross-platform benchmark execution; candidate execution uses isolated Python `-I -S` subprocesses only.
- **Native autonomous Claude Code / Codex CLI harness bridge:** Evaluating real autonomous CLI agent sessions is a future follow-up sprint, not part of the fixed 15-stage `inspect-ai` workflow.
- **Backward compatibility for `bobp persona-eval` or legacy Promptfoo logs:** Dropped per owner direction.
- **Version bumps or PyPI releases:** `bobp/__version__` and publishing require separate explicit user authorization.
- **Unrelated backlog tasks or broader `bobp/tools/` reorganization:** Do not modify `DOCTOR-1`, `SDLC-1`, `STATE-1`, or unrelated modules under `bobp/tools/`.
- **Mermaid validator Node/npm tooling:** `tools/mermaid_validate/` is separate dev-only lint tooling and stays untouched.
- **Repository-wide SAST:** The 4-rule AST scanner applies only to candidate `solution.py` output during evaluations.

## Open Questions

1. **Makefile target names (`@Tank` / owner):** Should `Makefile` rename `benchmark-eval` / `install-evals` to `eval` / `eval-setup` (dropping legacy names cleanly), or keep `benchmark-eval`? *Assumed until answered:* clean rename matching "no backward compatibility" (finalized in architecture/SDLC step).
2. **Legacy `docs/BENCHMARK.md` disposition (`@Oracle` / owner):** Replace `docs/BENCHMARK.md` in place with `bobp eval` + `inspect view` docs, or archive it under `docs/sprints/` and write a fresh short `docs/BENCHMARK.md`? *Assumed until answered:* update `docs/BENCHMARK.md` to reflect `bobp eval` and keep sprint history in `docs/sprints/`.
3. **Default model matrix for future live runs (owner):** Which live models and historical Git revisions will be used for the first paid comparison run after this sprint? *Assumed until answered:* not needed for this sprint; matrix is user-supplied at runtime.
