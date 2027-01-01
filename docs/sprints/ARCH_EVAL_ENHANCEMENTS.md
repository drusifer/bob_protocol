# Architecture Document: EVAL Enhancements

> **Sprint record (2027-01-01).** For the current evaluation runner, see the [CLI guide](../../agents/docs/PERSONA_EVALUATION.md).

- **Status:** Design gates approved per task board; EVAL-10 code review approved for supported scope, Linux acceptance and conformance remain open
- **Author:** Morpheus
- **Last Updated:** 2026-12-19
- **Scope:** STORY-EVAL-1..5; working offline capability with explicit live prerequisites

## 1. Executive Summary & System Overview

Extend the existing `bobp persona-eval` / Promptfoo pipeline with a benchmark mode. It prepares revision × model matrices, runs a fixed team workflow through a shipped Promptfoo Python provider, independently checks candidate programs, runs real static analysis, and reports eligible axes. The provider uses Anthropic Messages for its explicit persona calls and injected mock responses offline. Both modes execute through Promptfoo; there is no second runner or independently maintained pipeline. This is a controlled API persona-workflow benchmark, not a claim about native Claude Code/Codex autonomous harness performance. This revision incorporates the owner's explicit Promptfoo reuse direction and supersedes the separate-runner decision.

## 2. System Context & Boundaries

Trusted fixed evaluator owns task specification, hidden expectations, scanner, event validation, report logic and output storage. Agent snapshots are data, never imported Python or executed install scripts. Candidate source and imported evidence are untrusted. Agents receive only their disposable project, task brief and snapshot; they cannot write evaluator inputs or raw evidence. Independent candidate execution requires an OS isolation adapter. Unsupported isolation produces unavailable correctness, not a host-process fallback.

Use a bounded pure-Python interval-merging task: `merge_intervals(items)` returns sorted disjoint intervals, merges touching endpoints, accepts integer endpoints, rejects reversed/malformed intervals with ValueError, and never mutates input. Fixed examples and a deterministic reference oracle cover empty, duplicates, negative endpoints, touching and overlapping intervals, invalid values, and input preservation. Trin owns independent expectations. This small task makes a complete pipeline tractable; it does not measure general engineering ability.

Fixed task contract clarification (EVAL-P, before EVAL-2): `items` must be a Python list whose elements are lists of exactly two integers. Endpoints require `type(value) is int`; booleans are invalid. Outer/inner tuples, generators, strings, null/None, noninteger endpoints and reversed intervals raise `ValueError`, without coercion and without changing any input, including on error. Return a list of two-integer lists, sorted by start, with overlapping or equal-touching endpoints merged. Negative and zero-length intervals are valid; integer adjacency across a gap does not merge. Empty input returns `[]`. No exact error-message text, returned-object identity, or fresh-allocation requirement is imposed. These container/value rules belong in the frozen task brief and independent tests; JSON driver validation must not mask candidate validation failures, so protected malformed-type cases must construct the relevant Python values inside the fixed driver.

## 3. Component & Container Architecture

| Component | Responsibility | Inputs | Outputs |
|---|---|---|---|
| `bobp/tools/persona_eval.py` | existing CLI, prerequisite selection and Promptfoo dispatch | benchmark action/manifest | configs and existing runner output |
| `bobp/tools/persona_eval_benchmark.py` | benchmark configuration, snapshots and evidence validation | bounded JSON and snapshots | immutable run records |
| `bobp/tools/persona_eval_workspace.py` | existing workspace/report infrastructure with versioned benchmark writers | Promptfoo report and raw run evidence | nullable metrics and matrix summaries |
| fixed fixture/adapter assets | task, reference fixture, deliberately faulty fixtures, event examples | explicit demo selection | synthetic evidence and candidate files |
| correctness adapter | compare candidate responses to protected expectations | candidate source, cases | pass/fail/error/unsupported |
| AST SAST scanner | analyze Python without execution | candidate source | versioned findings and score |
| `bobp/tools/persona_eval_assets/workflow_provider.py` | Promptfoo call_api provider; fixed scheduling and API capture | provider config, snapshots, model/settings | Promptfoo response and events-v1 |
| benchmark Python assertion | independent outcome/eligibility validation in Promptfoo | validated evidence and candidate identity | Promptfoo assertion verdict |

Preserve existing suite semantics while extending this pipeline: current `run_suite` and `build_config` remain the persona/Jev path; benchmark configuration uses the shared `_execute_promptfoo` and workspace primitives. Its fixture builder uses immutable snapshots rather than `install_local_bobp` from the running checkout. Add explicitly versioned nullable benchmark metrics to the existing workspace module instead of feeding benchmark records through `timing_from_result`'s legacy zero defaults. Do not break existing 12 suite schemas, names, baselines or reports.

## 4. Runtime Interaction & Critical Flows

1. Prepare validates the manifest, resolves local Git revisions to full commit IDs, and reads only an explicit allowlist of root protocol/persona/skill/template blobs using Git object reads. Reject symlinks, submodules, unsupported layouts, missing files, oversize files and unsafe names. Do not checkout or execute historical code. Store selected content and SHA-256 identities. Allow content-addressed snapshot directories for offline examples with the same checks.
2. Freeze evaluator/task/tests/scanner/rules/workflow/settings source fingerprints and packaged dependency lock at preparation. Freeze installed Node, collector Python, Promptfoo/bridges and separate checker Python/bubblewrap/mounted-runtime identities on the first run before dispatch; revalidate before consumption and reject drift on subsequent attempts. Unsupported checker identity remains explicit and cannot authorize live dispatch. Runtime identity participates in report cohorts. This two-stage freeze is accepted by EVAL-ADR-6 below and keeps prepare/report free of runtime execution. Store immutable manifest and snapshots under `build/persona-eval/benchmark-workspace/iteration-N/`; use existing workspace allocation and never overwrite. Cartesian product versions × named model configurations × repeats yields unique run IDs before execution.
3. Benchmark `run --adapter offline` builds a Promptfoo configuration referencing the workflow Python provider with deterministic mock HTTP responses. `run --adapter anthropic --allow-paid` uses the same provider with explicit models and ANTHROPIC_API_KEY. Each cell/repeat is one complete Promptfoo provider invocation with unique evidence directory. Reuse `_execute_promptfoo` with `--no-cache`; disable automatic retries and fix concurrency to one for comparable host conditions. `ingest` remains optional replay of the same evidence contract, not an alternative runner. No manifest-supplied shell commands execute.
4. Collect every invocation and final gate; then run independent correctness and SAST against the preserved candidate. The offline pipeline must demonstrate good, incorrect, crash/timeout, missing usage, missing scan, incomplete gate, duplicates and mismatched fingerprint cases. Isolation tests can use mocked adapters everywhere; genuine candidate execution is supported only where the isolation adapter is available and must be distinguished from mocks.
5. Report replays preserved evidence deterministically. Failed attempts stay visible. No automatic retry or replacement; an explicit retry gets a new attempt ID.

The fixed workflow includes conductor Bob, Cypher story, Smith story review, Morpheus design, Smith design review, Switch threat review, Mouse planning, Neo implementation, Trin correctness, Switch security, Morpheus review, Smith UAT, Tank conformance, Oracle archive and Bob final completion. Rework loops and all additional spawned agents are included. Gate completion requires linked invocation-completion records and ordered gate events; text assertions in CHAT alone do not suffice. Final completion cannot precede pending child completion or the last source change and required reviews.

### Shipped Promptfoo provider (owner-directed integration revision)

Implement `call_api(prompt, options, context)` in the packaged provider. Config references only harness-produced immutable run paths and approved settings. Provider writes events and candidate artifacts, returning output containing the run identity and evidence digest. Return Promptfoo tokenUsage only when complete; per-invocation sidecar records remain authoritative and are never added again to the aggregate. The benchmark assertion resolves only the expected run directory from trusted config, checks identity/digests and independent correctness/SAST/lifecycle results, and produces a standard Promptfoo verdict. Summary writer consumes the standard Promptfoo report plus versioned raw evidence; missing report/provider error preserves an errored attempt. Promptfoo's outer latency includes wrapper overhead and is secondary to the collector monotonic workflow duration. See [Promptfoo Python provider interface](https://www.promptfoo.dev/docs/providers/python/).

The fixed Python scheduler calls the Anthropic Messages HTTPS endpoint via stdlib transport with a pinned API-version header. Use non-streaming responses, no tool definitions, no arbitrary API base URL, no redirects, no automatic HTTP retries. Each call is an individually identified persona invocation containing that revision's complete selected persona/role/protocol content, the fixed stage instruction, task and bounded prior artifacts. Reject oversize context rather than truncate agent definitions. Every actual request, including conductor and review calls, gets usage and model records directly from the provider response. The scheduler itself uses no unmetered model calls.

Personas return strict JSON: artifact text, verdict and findings; Neo additionally returns `candidate_source` for the single fixed `solution.py` slot. Parent validates sizes/schema and writes only that slot; no model-specified paths, shell commands, tools or uncontrolled nested agents. Bob's calls establish the work and close it; the scheduler enforces dependencies. The benchmark intentionally fixes workflow scheduling rather than measuring autonomous delegation decisions. Every stage sees relevant accumulated artifacts and current source. Trin receives independent correctness results; Switch receives actual scanner findings. Reviewer `reject` triggers at most two fixed Neo repair cycles, followed by the full affected test/security/review/UAT sequence. Exhaustion retains failed status. Model messages cannot bypass independent checks, authorize tools or mark skipped stages complete.

Start the collector's monotonic clock before Bob's initial request. Include all planning, API latency, candidate checks, reviews, repairs and closing calls through Bob's final response. Correctness/SAST are refreshed after each candidate edit; their in-workflow duration belongs in elapsed time. Final report serialization time is separate. Limit total calls, per-call output tokens, response bytes, wall time and repairs in the frozen manifest; validate the provider model/settings allowlist before spend. No implicit model default or selected historical revision. Provider errors, malformed output and truncated responses stop the attempt with captured usage where available; request timeout with unavailable usage makes measurement incomplete.

Offline tests inject HTTP transport responses into this exact execution path: complete team run, review rejection/repair, API failure, missing usage, unsupported model/settings, invalid JSON, truncated output and deadline exhaustion. Spy transport verifies all stage requests use the correct snapshots/model overrides; no actual network or credentials are needed. A Linux sandbox test independently proves known-correct/incorrect/crashing candidate behavior; other platforms test honest unsupported handling.

Anthropic input usage categories are additive: uncached input + cache creation + cache read + output, without also adding nested cache-duration subtotals. Preserve the raw response usage; absent fields remain unknown unless the pinned provider contract explicitly defines omission as zero. See [provider cache accounting](https://platform.claude.com/docs/en/build-with-claude/prompt-caching). Requested model and response model are distinct; response identity is reported as provider-reported, not proof of model weights. The implementation documents its supported settings subset and rejects other providers instead of pretending native SDK telemetry is complete.

## 5. Interface & Contract Specifications

Integrated CLI: `uv run bobp persona-eval --benchmark prepare --manifest PATH`, `--benchmark run --experiment PATH --adapter offline`, `--benchmark run --experiment PATH --adapter anthropic --allow-paid`, and `--benchmark report --experiment PATH`. Optional `--benchmark ingest --experiment PATH --bundle PATH` only normalizes preserved evidence. Add `--benchmark` to the existing mutually exclusive action group and reject irrelevant legacy flags rather than silently ignoring them. Tank exposes the same entrypoint through `uv run bobp make benchmark-eval ARGS="..."`; no standalone tools runner. A documented demo manifest works without credentials through real Promptfoo. Exit 0 means action completed; 1 means evaluated failure/ineligible run; 2 means invalid input or missing prerequisites. Reports show paths and reasons; JSON is canonical, Markdown is readable output.

Manifest v1 specifies snapshot identities, named provider/model/settings configurations and optional persona overrides, positive repeats, fixed task/workflow, adapter, timeout and output limits. Reject unknown schema versions and nonfinite/invalid numbers. Requested model is mandatory; effective model is separately reported or unknown. A fixed fingerprint mismatch creates an incomparable cohort with a named reason. Agent/model dimensions remain explicit; within-model revision comparisons require identical configuration.

Events-v1 records run ID, unique event ID, invocation ID, parent ID, persona, event type, model identity, timestamp and source-record reference. Usage records also include provider semantic version, input/cache-read/cache-write/output and coverage (leaf or aggregate). Normalize exactly one authoritative usage record per invocation; deduplicate identical IDs, reject conflicting duplicates, and exclude parent aggregates covering counted children. For providers whose input includes cache, subtract known cache quantities before adding separate cache categories; unknown semantics or missing invocation usage makes total unknown. Keep raw quantities and normalization rule. No inferred zeros. Invocation inventory must close and account for every child, including rework and optional personas.

Elapsed time is one monotonic collector duration from first workflow invocation to final completion after all children; overlapping work is not summed. Imported clocks require a shared clock-domain identity and valid endpoints; otherwise elapsed is unavailable. Scanner/correctness postprocessing time is recorded separately. Trace references and fingerprints accompany every axis; evidence authenticity for external imports is declared, not cryptographically attested.

Eligibility requires independent correctness pass, workflow complete, actual SAST available, complete token/time accounting and matching fixed cohort. Report all attempts, eligibility reasons, successful/attempted counts, per-axis sample counts, values and min/median/max. One sample explicitly has no variability evidence. Rank eligible live runs only within comparable cohorts, independently by quality descending and tokens/time ascending. Synthetic rows are separate, never live rankings. No combined score.

## 6. Cross-Cutting Concepts & Resilience

Real SAST v1 is a deliberately narrow stdlib AST scanner: fixed rule IDs flag dynamic `eval`/`exec`, subprocess shell execution, unsafe deserialization calls and bare exception handlers. Findings retain rule, severity, relative path, line and evidence; document syntax-based detection limits and lack of full dataflow/alias coverage. Quality = max(0, 100 - 20×high - 5×medium - low), per distinct rule/location finding. Preserve raw findings, scanner source/version and rules fingerprint. Syntax errors, unsupported files, missing source or scanner errors yield unavailable quality. A clean result means zero findings under these rules, never comprehensive security assurance. Test actual source fixtures with and without findings; secret/dependency scans are not substitutes.

Candidate execution adapter: Linux bubblewrap with isolated namespaces, no network, read-only interpreter/runtime and candidate mounts, private temporary filesystem, no home/credentials/repository mounts, fixed driver, subprocess timeout, process/resource/output caps and process-group termination. The parent retains expected results; candidate receives only test inputs. Explicit trusted executable paths, no shell command strings. Windows without this supported isolation can prepare, scan, ingest and report but cannot claim locally executed candidate correctness; report unsupported. Imported externally verified correctness must identify collector/environment and remains imported evidence, not a local verification claim.

Bound every JSON/source/output read, reject path traversal, links/junctions and special files, use safe writes under a resolved build root and atomic exclusive creation. Never copy environment or credentials into reports. Raw provider records must be minimized/redacted at collection; arbitrary transcripts are not needed. Timeout/crash and malformed evidence preserve a bounded error record. Preflight failures occur before external execution/spend. No live calls occur automatically.

## 7. Technical Stack & SDLC / Build Impact

Python stdlib implementation and existing pinned Promptfoo/Node assets; pytest for offline tests; no new Python package or npm dependency. Extend prerequisite routing so benchmark runs require Node/Promptfoo but not Jev/TypeSafe or unused SDKs. Prepare/report need neither provider credentials nor Promptfoo execution. Existing suite prerequisites remain unchanged. **New mechanisms:** benchmark mode/target, packaged provider and assertion, immutable snapshots, nullable benchmark report schema, AST SAST and optional Linux bubblewrap isolation. **Tank Phase 0 required** for Make/SDLC integration and tool/version checks. No global installs. Tests must exercise the actual pinned Promptfoo invoking the mock provider and Python assertion, not only mocked `_execute_promptfoo`; detect missing runtime prerequisites and retain the limitation explicitly. Package smoke verifies provider/fixtures inclusion. The scanner is narrow and independently reviewed; it is not a Bandit/Semgrep claim.

Live path this sprint is the shipped Anthropic API collector, exercised offline through its mock transport. A real matrix needs selected revisions/models, ANTHROPIC_API_KEY, explicit --allow-paid and the supported candidate isolation environment. Preflight all before sending requests. This adds an external API mechanism for Tank/Switch review but no new package dependency. Existing SDK integrations are deliberately unchanged; their autonomous nested telemetry is not reused. Working collector, offline execution/ingestion/reporting and actual static scanning are mandatory deliverables. Native Claude Code/Codex harness benchmarking remains unsupported and explicitly labeled.

## 8. Architectural Decisions (ADRs) & Technical Debt

- **EVAL-ADR-1 (owner-directed replacement):** Extend persona-eval/Promptfoo rather than add a second pipeline. Share CLI dispatch, `_execute_promptfoo`, pinned assets and workspace allocation/report infrastructure. Benchmark-specific snapshot and nullable metric contracts coexist with unchanged legacy suites. No standalone repo runner remains in scope.
- **EVAL-ADR-2:** Snapshot only agent data; fixed evaluator never comes from the compared revision. Unsupported historical layouts fail explicitly rather than silently substituting current content.
- **EVAL-ADR-3 (revised after Smith Gate 2 rejection):** Ship a fixed Anthropic API persona scheduler with direct per-request capture and injected mock transport. This provides a usable real matrix path while bounding telemetry and tool safety; imported evidence remains optional. Native agent SDK autonomy is outside this fixed harness and must not be implied in conclusions.
- **EVAL-ADR-4:** Narrow real AST scanning enables credential-free reproducibility with no new package; richer scanners can become separately fingerprinted adapters later.
- **EVAL-ADR-5:** Linux isolation is the initial candidate execution boundary; portable offline tests cover unsupported platforms without pretending sandbox execution occurred.

Self-check: ARCH BOUND=PASS FLOW=PASS FAIL=PASS USER=PASS DECS=PASS FEAS=PASS. Design gates are recorded in the task board. EVAL-10 approves supported code architecture only; full Linux/security acceptance and Tank conformance remain required.

### EVAL-ADR-6: Freeze installed runtimes at first run

- **Status:** Accepted for architecture, 2026-12-19; no Linux execution or sprint-close approval.
- **Decider:** Morpheus, EVAL-10.
- **Consulted:** Trin EVAL-8 and Switch EVAL-9 independent reviews.
- **Related:** EVAL-ADR-1/2/5; STORY-EVAL-1 AC3–5; closed SEC-025 code finding.

#### Context and decision drivers

The original section 4.2 required an executable version at preparation while section 7 allowed prepare/report without runtime execution. Installed runtime discovery belongs to the execution host, including the checker interpreter distinct from collector Python. The invariant is fixed, complete execution provenance before dispatch and comparison, not forcing Node or Linux tools onto preparation-only hosts.

#### Considered options

| Option | Benefit | Cost / disposition |
|---|---|---|
| Probe and freeze every runtime at preparation | One freeze point | Requires execution-host tools for preparation and prevents runtime-free preparation; rejected |
| Freeze source/lock at prepare, installed runtime at first run | Preserves portable preparation while fixing actual execution identity | Prepared experiment is not execution-ready until runtime capture; selected |
| Refresh runtime silently for each attempt | Easy upgrades | Mixes conditions inside one experiment; rejected |

#### Decision and consequences

Accept the delivered two-stage freeze. `run_experiment` exclusively creates `runtime.json` before the first dispatch and rejects later inequality; `execute` freshly compares the complete runtime before dispatch. Checker guards additionally require complete available identity and namespace preflight at live setup/provider/collector/request boundaries, and recheck identity before candidate cases. Executed correctness must bind the frozen checker identity. Reports include fixed/runtime/model identity in cohorts and reject dispatch mismatch. Unsupported/null checker records permit offline reporting, never paid execution or eligible correctness.

No runtime change is silently adopted: prepare a new experiment after drift. First-run capture need not mean the attempt subsequently succeeds; failures remain retained. Reports do not execute runtime probes and rely on preserved local evidence, not authenticated external attestations. Fingerprints detect ordinary drift, not privileged concurrent replacement. Repeated mounted-tree hashing and preflight add unmeasured Linux overhead; elapsed workflow time includes in-workflow checks, and any optimization must preserve these boundaries.

#### Verification and acceptance limits

EVAL-10 inspected source boundaries, independent SEC-025 unavailable/traversal regressions, runtime drift/missing-identity tests, and retained final-source logs: 16 focused passes; 111 benchmark passes/25 skips; 606 full-suite passes/51 skips/464 subtests; separate actual pinned Promptfoo smoke 1 pass. All twelve source/asset fingerprints match its preserved experiment. No tests were repeated. Genuine Linux checker execution, containment and hashing/preflight cost remain unverified after the recorded namespace EPERM. Windows clean-copy conformance failed separately and remains Tank-owned. See [EVAL-10 review](../../agents/morpheus/EVAL-10-review.md).

DECISION self-check: WHY=PASS OPTS=PASS CONS=PASS STATE=PASS.
