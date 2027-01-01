# Sprint EVAL Enhancements User Stories

> **Sprint record (2027-01-01).** For the current evaluation runner, see the [CLI guide](../../agents/docs/PERSONA_EVALUATION.md).

- **Tier:** 1 — new benchmark capability; separate architecture and independent gates.
- **Branch:** Existing checkout; no commit, push, release, or global tool change authorized.
- **Source:** Owner's 2026-12-18 `/sprint EVAL Enhancements till done`, recorded in `agents/CHAT.md` and conductor assignment.
- **Status:** Draft — awaiting Smith Gate 1.

## Goal

Let the owner compare agent persona/skill/protocol revisions under identical evaluation conditions, across explicit model configurations. Correctness determines eligibility; code quality, total tokens and end-to-end time describe the tradeoffs. Deliver working benchmark tooling and offline verification, with truthful separation of live measurements from fixtures and missing evidence.

## Assumptions made for the owner

- Keep the existing 12 persona suites usable.
- Prefer separate raw axes and per-axis comparison over an optional combined score. No combined score is required this sprint.
- A bounded representative programming task can demonstrate the capability. The old Tetris proposal is reusable input, not a mandated runner or a seven-persona cutoff.
- Completion means implemented and independently validated capability; absence of selected historic revisions, model configuration, credentials or supported live isolation may prevent live benchmark measurements without blocking offline delivery. Such gaps must be explicit.

## Binding owner clarification

EVAL Enhancements must extend the **existing Promptfoo evaluation pipeline**. A separate, second evaluation pipeline is not an acceptable implementation. Architecture may extend its providers, assertions, evidence collection and reporting while preserving the criteria below. The owner authorized continued work through checkpoint/recovery to completion; this does not authorize commits, pushes, releases, global changes or external spend beyond the existing boundaries.

## STORY-EVAL-1: Define a reproducible comparison

**As a** protocol maintainer, **I want** to select agent revisions and model configurations against one fixed experiment, **so that** differences can be attributed to the declared dimensions.

### Acceptance Criteria
1. Given two selected agent revisions and two model configurations, preparing an experiment identifies all four version × configuration cells and a positive repeat count without making model calls.
2. Each cell records exact persona/skill/protocol source identity, immutable revision/content provenance, provider, exact requested model, effective model when available, settings and per-persona overrides for mixed assignments. Unknown effective identity is labeled unknown, never inferred as verified.
3. Harness, task, fixture, correctness tests, scanner implementation/version, rules/configuration and execution settings have preserved immutable fingerprints; agent revisions do not replace the fixed harness or tests.
4. Changing a fixed fingerprint makes results explicitly incomparable or places them in a separate cohort; the report names the mismatch. Changing model configuration creates a declared matrix dimension; a within-model agent-version comparison keeps that configuration identical.
5. Invalid revisions, missing required provenance and malformed configurations fail with actionable diagnostics before paid execution. @Switch: untrusted paths/configuration must not allow uncontrolled writes or execution. @Tank: review the evaluation mechanism and integration.

## STORY-EVAL-2: Establish correctness before ranking

**As a** benchmark consumer, **I want** independently checked outcomes, **so that** a fast incorrect result cannot win.

### Acceptance Criteria
1. A delivered runnable benchmark includes at least one specified programming task and independent correctness checks: a known-correct fixture passes, an incorrect implementation fails, and a crash/timeout is retained as non-passing evidence.
2. Correctness, required lifecycle/gate completion and measurement completeness are explicit statuses. Failed, incomplete, errored and unknown outcomes remain visible and are ineligible for a complete ranked comparison.
3. Candidate self-reported success cannot substitute for independent checks. @Switch: candidate execution and evaluator evidence have documented trust/isolation boundaries; unsupported safe execution fails clearly rather than silently disabling protection.
4. The required workflow and final gate are fixed before a run. A run cut off before that gate is incomplete even if its code passes tests.

## STORY-EVAL-3: Measure all three axes without hiding gaps

**As a** maintainer, **I want** transparent quality and resource measurements, **so that** efficiency improvements do not hide quality regressions or omitted work.

### Acceptance Criteria
1. A completed eligible run reports SAST-derived code-quality score (higher is better), total tokens (lower is better) and end-to-end elapsed time (lower is better), alongside correctness and eligibility.
2. Quality retains raw findings, severity/rule identifiers and scanner evidence; its documented fixed scoring rule yields reproducible scores. A missing, failed or unsupported SAST scan yields unavailable quality, never a clean score. Secret/dependency scans alone are not SAST quality evidence.
3. Token accounting includes conductor and every subagent across planning, implementation, reviews, rework and final required gate. Input, cache and output quantities remain separate, with provider semantics and a documented non-overlapping total; duplicate/aggregate events do not double count. Missing usage is unknown rather than zero.
4. Timing spans initial workflow invocation through completion of the final required gate, including review/rework and overlapping subagents; it is elapsed duration, not a sum of agent durations. Missing/invalid endpoints prevent a complete time claim.
5. Each aggregate links to preserved source records and identities; cost, when available, is secondary metadata with currency/pricing provenance. Any optional combined score exposes fixed normalization and weights; arbitrary token × time division is forbidden.

## STORY-EVAL-4: Inspect repetitions and failures honestly

**As a** benchmark consumer, **I want** repeated results with variability and provenance, **so that** one lucky run cannot masquerade as a reliable improvement.

### Acceptance Criteria
1. Given a declared repeat count, each cell preserves every attempted run with unique identity, repeat index, status and raw axes; failed attempts remain visible and are never replaced by retry-until-green results.
2. The report exposes successful/attempted counts and per-axis sample counts, individual values and variability (at least minimum, median and maximum); a single sample is explicitly insufficient to establish variability.
3. Incomparable cohorts and ineligible runs are labeled with reasons, excluded from misleading ranking, and remain inspectable. No overall superiority claim is made from unavailable axes.
4. Re-running reporting on the same preserved evidence yields the same measurements. Raw evidence is not overwritten by subsequent runs or summaries.

## STORY-EVAL-5: Use the capability offline and prepare live runs

**As a** repository contributor, **I want** documented commands and deterministic offline examples, **so that** I can validate the benchmark without credentials and prepare a real experiment deliberately.

### Acceptance Criteria
1. Documented commands exercise preparation, execution/ingestion of supported run evidence and reporting end-to-end with deterministic offline fixtures, including success, correctness failure, duplicate usage, missing SAST, incomplete lifecycle and fingerprint mismatch cases.
2. Offline fixture/synthetic evidence is labeled as such in artifacts and reports and cannot be presented as measured agent performance.
3. Live execution documents supported providers/adapters, required historic revision/model selection, credentials, isolation and resource bounds; preflight identifies missing prerequisites before spend. Unsupported providers or unavailable usage capture fail explicitly rather than fabricating measurements.
4. @Tank: project automation and SDLC document the supported workflow; normal tests remain offline. @Switch: no credentials appear in reports or copied fixtures, and failed evidence is preserved safely.
5. Existing persona-eval behavior remains compatible; independent Trin, Switch, Morpheus and Smith reviews record evidence and remaining live limitations before sprint close.
6. Preparation, benchmark execution and evidence/report integration extend the existing Promptfoo pipeline; independent review verifies that no second evaluation pipeline is introduced.

## Out of Scope

- A second evaluation pipeline independent of the existing Promptfoo pipeline.
- Claiming measured superiority without real comparable runs; exhaustive model/provider coverage or statistical significance guarantees.
- Automatic global installs, release/version changes, commits or pushes.
- Reopening completed HANDOFF/INIT implementation or discarding pack/state edits.
- Requiring Jev document-quality grades as a replacement for correctness or SAST.

## Open Questions

1. Which concrete historical revisions and live model configurations should the first paid matrix use? Owner selection remains pending; implement and validate offline capability independently. Architecture must provide a concrete supported adapter path and record any live blockers.
2. No material requirement blocks story/design work. Morpheus selects reversible runner, fixture, scoring and evidence-format details within these criteria; Tank owns mechanism changes.
