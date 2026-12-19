# Security Review: EVAL Promptfoo integration design Gate 2b

- **Verdict:** No blocking findings (design only; replaces superseded standalone design gate)
- **Date / reviewer:** 2026-12-18 / Switch
- **Target and version:** ARCH_EVAL_ENHANCEMENTS.md owner-directed Promptfoo integration revision, STORY-EVAL-1..5
- **Assurance level:** L2 standard design review because untrusted programs and paid API credentials cross process boundaries; no implementation assurance claimed.
- **Findings:** 0 blocking design findings; concrete implementation conditions below.
- **Related work:** Smith integrated Gate 2 approval; prior standalone verdict remains superseded.

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Mouse | Plan integrated architecture and preserve implementation conditions below | Next planning stage |
| Tank | Integrate benchmark automation/SDLC and runtime prerequisite checks | Phase 0 |
| Neo | Harden shared helper reuse for benchmark boundaries without changing legacy suite semantics | Implementation |
| Trin | Verify real pinned Promptfoo provider/assertion flow and negative boundary cases | QA |
| Switch | Review final implementation and run relevant security scans | Phase security gate |

## Scope and Threat Model

Reviewed final architecture and existing `_execute_promptfoo`, workspace allocation and legacy nullable-metric mismatch. Trusted packaged provider/assertion/evaluator execute code; historical snapshot files, candidate code, manifest values and imported events are data. Protected assets: host files, API credentials/budget, fixed expectations and trustworthy evidence. All STRIDE categories apply: spoofed evidence, tampered configs, overwritten attempts, secret leakage, exhaustion and candidate privilege escape. Runtime integration, implementation and paid execution remain outside this design gate.

## Method and Coverage

Manual review; prior entry checks found .githooks configured and no accepted risks. No tests or scans executed, as instructed before implementation. Earlier report records inherited secret-scan coverage gaps; those remain open coverage limitations rather than clean-scan claims. Standards: [Microsoft STRIDE](https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats), [OWASP agentic application guidance](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/). Checked [Promptfoo Python interface](https://www.promptfoo.dev/docs/providers/python/): custom call_api provider and separately trusted assertion are a valid integration boundary; pinned local-version behavior still needs an actual offline run.

## Area Checklist

| Area | Result |
|---|---|
| Input handling and injection | Pass design: strict bounded schemas, fixed provider/assertion/source slots; no manifest command execution |
| Authentication and sessions | Pass design: fixed HTTPS endpoint and explicit paid opt-in; trusted transport alone receives API key |
| Authorization and access control | Pass design: no model tools; scheduler and independent assertion own gates |
| Secrets and cryptography | Pass design: minimized/redacted records, no credential copying; imported identity not attested |
| Data protection and privacy | Pass design: only selected snapshot/task content transmitted; no arbitrary transcripts |
| Error handling and logging | Pass design: bounded failed attempts retained; usage absent on errors stays unknown |
| Dependencies and supply chain | Pass design: pinned existing assets plus actual executable identity; historical Git content never imported/executed |
| Configuration, build, and CI | Pass design: generated config only, no cache/retries, concurrency one and Phase 0 mechanism review |
| Files, processes, and network | Pass design: exclusive safe writes and constrained bubblewrap; unsupported isolation never falls back |
| Business logic and abuse cases | Pass design: source-linked gates, closed invocation inventory, no aggregate double-count, fixed cohorts |

## Findings

| ID | Title | Severity | Status | Owner |
|---|---|---|---|---|
| — | No blocking design findings | — | — | — |

## Root Causes and Recommendations

Architecture is suitable; the following are required applications of its existing security contracts, not an approval of current helpers unchanged:

1. `_execute_promptfoo` currently uses ordinary config writes, inherited environment and unbounded subprocess execution. Benchmark calls must enforce safe output/config paths, bounded process lifetime and full process-tree termination, explicit concurrency/retry settings, and controlled runtime environment. Resolve Windows command interpreter safely; generated arguments must not permit shell metacharacter interpretation. Protect Promptfoo's own database/cache/log location inside the workspace and suppress telemetry/report uploads. Keep the API key out of generated config and captured diagnostics; candidate environment must be cleared independently.
2. Existing workspace allocation provides exclusive final mkdir but does not itself establish a link/junction-safe directory chain. Validate all parent directories and every file read/write, reject special files, bound reads and reject overwrites. Fingerprints must cover actual provider/assertion/scanner and executable assets, not merely a declared lockfile. Verify fingerprints at consumption. Snapshot paths must never supply executable provider/assertion or template expressions.
3. Assertion must ignore output-supplied paths and independently bind expected run identity, candidate identity, sidecar content and current source checks. Treat Promptfoo success and model self-reports as insufficient. Provider state must not leak across cells if the runtime reuses Python workers; strict per-run contexts and exclusive directories are required. Missing provider/report output retains an errored attempt.
4. Never use legacy `timing_from_result` zero defaults for benchmark records. Sidecars are authoritative; Promptfoo aggregate usage is display-only and not added again. Validate counts, duplicates, parent coverage, finite nonnegative numbers, clock domains and final-gate order. Imported evidence remains declared external, separate from local checks; synthetic rows remain excluded from live rankings.
5. Bound JSON bytes/depth/count, AST work, API response bytes and total calls/time before and during execution. No redirects, endpoint overrides or implicit retries. Reject truncated/malformed model output; redact sensitive HTTP error data. Freeze model/settings allowlists before spend.
6. Bubblewrap capability preflight must prove usable namespaces before any paid call, not only executable presence. Clear environment and extraneous file descriptors; isolate PID/network/mounts, expose only required read-only runtime/candidate and private scratch; enforce process/memory/output/time limits and descendant teardown. Keep expected outputs in parent. No unsupported host fallback.
7. Narrow AST findings are genuine static checks but neither a safety authorization nor full security assurance. Unsupported syntax/scanner errors mean unavailable quality. Trin must run real pinned Promptfoo with mock API transport, asserting fixed provider/assertion invocation, failure propagation and no external calls. Supported Linux isolation requires real known-good/bad/crash checks before claiming executed correctness.

## Sign-off

- **Re-review needed:** Yes, final implementation and runtime evidence.
- **Risk acceptance:** None.
- **Verification:** Design rubric self-check PASS; actual provider, sandbox, API and helper hardening tests pending implementation. No paid calls/global changes/tests performed.

SAST: Python: GAP, design review only; planned candidate AST scanner does not close repository SAST gaps.

security gate (design): No blocking findings

Severity: Info | Verdict: No blocking findings | Owner: Mouse
