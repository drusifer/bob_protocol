# Security Review: EVAL Enhancements design Gate 2b

> SUPERSEDED: owner now requires extending existing Promptfoo pipeline. The design verdict below applies only to the retired separate-runner proposal and does not clear the revised design. Retain boundary checks as reusable review input; revised architecture requires a fresh gate.

- **Verdict:** No blocking findings (design only)
- **Date / reviewer:** 2026-12-18 / Switch
- **Target and version:** docs/sprints/ARCH_EVAL_ENHANCEMENTS.md, Gate 2 revision 1; USER_STORIES_EVAL_ENHANCEMENTS.md STORY-EVAL-1..5
- **Assurance level:** L2 standard design review: untrusted candidate execution and paid API credentials warrant explicit isolation and evidence boundaries. This is not implementation certification.
- **Findings:** 0 new blocking findings; inherited scan coverage limitations below.
- **Related work:** EVAL sprint design gate, after Smith approval.

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Mouse | Plan approved design with its implementation verification requirements | Next planning stage |
| Tank | Document supported bubblewrap/runtime checks and benchmark target; retain inherited secret-scan gaps | Phase 0 |
| Neo | Implement bounded safe I/O, no-tools transport, immutable records and fail-closed isolation as designed | Implementation |
| Trin | Independently verify boundaries and failure cases below | QA gate |
| Switch | Review actual implementation and scan results | Phase security gate |

## Scope and Threat Model

Reviewed snapshots, immutable storage, evidence ingestion, accounting, narrow AST SAST, fixed scheduler, credentials and candidate isolation. No implementation, tests, scanner execution or paid requests were authorized for this design gate. Assets are host files and credentials, independent expectations, evidence integrity, API budget and truthful comparisons. Trusted parent owns checks and scheduling; Git blobs, model output, candidate source and external bundles remain untrusted.

STRIDE analysis covers spoofed imported evidence/provider identity, tampered snapshots and gate records, repudiated/replaced attempts, credential disclosure, resource exhaustion and host privilege escape. All six categories apply. Method informed by [Microsoft STRIDE](https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats) and [OWASP Agentic Applications 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/).

## Method and Coverage

Manual design and approved-story review; read sec practices/scan setup and risk registry. Registry has no accepted risks. Read hook and Makefile; core.hooksPath is .githooks. Existing hook scans staged content; current aggregate secrets target scans history and lacks the skill's explicit uncommitted/staged aggregate passes and ignore-allow override. This inherited coverage gap is referred to Tank, not treated as evidence of clean new code. No scanner was run: this is a threat-model assignment before implementation. Python/runtime, bubblewrap isolation and API behavior remain unverified; planned AST scanning is candidate-only and does not close repository SAST gaps.

## Area Checklist

| Area | Result |
|---|---|
| Input handling and injection | Pass design: bounded schemas, fixed source slot, no shell strings or model paths; reject unsafe Git names and blob modes |
| Authentication and sessions | Pass design: API key only in trusted transport; explicit paid opt-in and fixed HTTPS endpoint |
| Authorization and access control | Pass design: parent scheduling, no model tools or permission escalation, independent gates |
| Secrets and cryptography | Pass design: no environment/credentials in fixtures or reports; identities provide provenance, not external attestation |
| Data protection and privacy | Pass design: minimized provider records; only selected snapshots and task artifacts transmitted |
| Error handling and logging | Pass design: bounded sanitized failures; missing usage is unknown; no request headers or raw exceptions containing credentials |
| Dependencies and supply chain | Pass design: snapshots are data only; no historical install/import; explicit trusted runtime paths; no new package dependencies |
| Configuration, build, and CI | Pass design: Tank Phase 0 and offline defaults; inherited secrets/SAST gaps disclosed |
| Files, processes, and network | Pass design: safe exclusive writes, reject links/junctions/special files; bubblewrap namespaces, private mounts, resource caps and no network |
| Business logic and abuse cases | Pass design: immutable attempts, linked completed invocations, source-change-sensitive gates, cohort boundaries and synthetic separation |

## Findings

| ID | Title | Severity | Status | Owner |
|---|---|---|---|---|
| — | No new design findings | — | — | — |

## Root Causes and Recommendations

Architecture supplies appropriate controls; carry these concrete checks into implementation verification:

1. Reject option-like revision inputs and unsafe tree modes; use argument vectors and bounded Git output/time. Verify snapshot content and fixed evaluator fingerprints at consumption, not just preparation. Immutability is application-level, not protection against the host owner.
2. Bound nesting, record counts and source/response sizes as well as byte totals; reject duplicate JSON keys, nonfinite/negative usage and conflicting records. Imported evidence remains explicitly unauthenticated and must never silently become locally verified evidence.
3. Compute eligibility from closed invocation inventory and current source identity. Prevent final gates from referring to obsolete source, overlapping aggregate usage or different clock domains. Escape Markdown/control characters in all diagnostics and reports.
4. Ensure HTTP errors, redirects, environment proxy handling and malformed responses cannot expose the API key. Preserve only allowlisted response metadata. Snapshot text can redirect model behavior but cannot grant tools or replace independent checks.
5. Bubblewrap must clear inherited environment, close unintended file descriptors, isolate PID/network/mount namespaces, mount only required read-only runtime files and use private writable scratch. Enforce child process/resource/output limits and teardown the whole group. Merely finding the executable is insufficient: preflight namespace/runtime availability before spend. No host execution fallback.
6. AST scanning does not authorize execution and cannot establish comprehensive security. Handle recursion/parse/resource failures as unavailable; preserve rule limitations and raw findings. Supported-platform live isolation probes are required before claiming actual local correctness, while Windows reports unsupported honestly.

## Sign-off

- **Re-review needed:** Yes, actual implementation and any changed trust boundary.
- **Risk acceptance:** None.
- **Verification:** Design rubric self-check PASS; execution tests/scans pending implementation. No paid calls, installs or code edits performed.

SAST: Python: GAP, design-only review; planned narrow candidate AST rules are not a repository SAST pass.

security gate (design): No blocking findings

Severity: Info | Verdict: No blocking findings | Owner: Mouse
