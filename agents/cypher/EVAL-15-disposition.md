# EVAL-15 acceptance disposition — 2026-12-19

**Verdict: supported Windows/offline capability accepted within its reviewed scope; full acceptance HOLD.** Linux correctness and containment remain BLOCKED. This completes an acceptance-disposition report, not launch or sprint closure. No acceptance criterion is waived.

## Story disposition

| Story | Implementation delivered | Acceptance and remaining limits |
|---|---|---|
| STORY-EVAL-1 | Explicit revision/model/repeat matrix, immutable source/task/scanner provenance, validation and cohorts in the existing pipeline | Supported offline preparation/provenance accepted under Trin and Morpheus reviews. ADR-6 explicitly accepts source freeze at preparation and executable freeze before first run, with revalidation. Genuine Linux checker identity/revalidation remains unverified; no historic revision/model comparison was measured live. |
| STORY-EVAL-2 | Fixed task, independent checker adapter, lifecycle/eligibility statuses and explicit unsupported-platform behavior | PARTIAL/BLOCKED: Windows unsupported/null and failed/incomplete visibility accepted. AC1 actual known-good pass, incorrect fail, crash/timeout retention and AC3 genuine Linux isolation require the evidence below. Simulations and unsupported Windows outcomes do not meet those executed-correctness criteria. |
| STORY-EVAL-3 | Versioned four-rule AST quality evidence/scoring, nullable usage/time, non-overlapping accounting and source-linked aggregates | Supported offline accounting/scanner/error behavior accepted. No completed eligible live run demonstrates all three measured axes; unknown values remain null. Candidate AST coverage is narrow and is not repository-wide SAST. Full eligible-run acceptance depends on genuine correctness and live prerequisites; no performance conclusion. |
| STORY-EVAL-4 | Retained attempts, repeat identities, per-axis counts/minimum/median/maximum, cohort separation and deterministic replay | Supported offline reporting/replay accepted, including preserved failed attempts and Smith replay evidence. Synthetic repeats do not establish real model variability or comparative superiority. No live statistical result is claimed. |
| STORY-EVAL-5 | Documented prepare/run/report, actual pinned Promptfoo offline provider/assertion integration, live prerequisite checks, package assets and preserved legacy path | Supported Windows/offline workflow, documentation and source-copy conformance accepted. AC3/4 safe live execution/containment remains blocked; AC5 reviews record limitations rather than grant full security acceptance. AC6 shared-pipeline requirement independently reviewed. No paid/live benchmark or native SDK autonomy measurement. |

## Evidence used

- [Tank final conformance](../tank/eval-conformance-p2-result.md): clean/install/full tests/build/package PASS in a new guarded source copy; 666 passed, 37 skipped, 464 subtests; separate package regression 1 passed. All sixteen actual Promptfoo cases retained provider evidence, assertion and report with completed executor and verified child status 100. These expected synthetic/negative/unsupported results are not live-model successes. Source-copy verification reused local tools/cache and is not fresh-machine or fresh-npm provisioning proof.
- [Oracle final grooming](../oracle/EVAL-12-grooming.md), first section: independent SDLC and grooming PASS for supported Windows source-copy scope; supersedes historical conditional sections. [Mouse gate checklist](../mouse/EVAL-14-gate-checklist.md) records Smith EVAL-13 supported-scope approval, Trin/ Switch/Morpheus scoped reviews and independent correction gates. SEC-024/025 code closure does not close Linux acceptance.
- [Mouse retrospective](../mouse/EVAL-14-retrospective.md) includes all seven required role contributions. [Checkpoint archive](../../docs/sprints/TASK_EVAL_CHECKPOINT.md) preserves the final feasible board snapshot; root task.md remains authoritative. Dated Draft story headers do not supersede recorded planning approvals.
- Tank records 30,534 protected entries, Smith original134/new36 files and 211 source inputs unchanged. Earlier failures remain preserved. The historical missing-scan exception cause remains UNKNOWN. No tests or Make commands were run for this disposition.

## Exact blocked Linux acceptance

The tested unprivileged WSL/Docker route returned `unshare: unshare(0x10000000): Operation not permitted`; retain `build/eval-linux/preflight-namespace-denied.out`. Kernel versus container-policy cause is unresolved. This is not a claim that every Linux host is unsupported.

Outstanding evidence: actual known-good/bad/import-crash/timeout candidate outcomes; driver-tampering and stdout-forgery negatives; complete checker identity and revalidation; UAT-9 host-sentinel/protected-expectation access denial, network denial, bounded oversized output and no surviving descendants after normal/error/timeout. Windows host execution must not substitute for safe isolation.

A newly authorized environment needs working unprivileged user/network/PID namespaces, trusted `/usr/bin/bwrap`, `/usr/bin/python3`, `/usr/lib/python*`, read-only `/lib` and `/lib64` where present. Record checker versions/digests, full mounted-runtime inventory and sandbox arguments separately from collector identity. Preflight and complete available provenance must both pass; candidate credentials/network remain absent, inputs read-only, resources/output bounded and descendant cleanup enforced. Collector requires GNU make, locked uv/Python, Node >=22.22.0, verified Promptfoo 0.126.0 and absolute `BOBP_NODE`/`BOBP_PROMPTFOO`.

Tank's linked final report preserves the exact `benchmark_real_linux_candidate`/driver-spoof/stdout-forgery and runtime-identity/SEC-025 test selections. They include simulations/skips and cannot alone establish all containment cases. Independent Trin and Switch evidence remains required. No unchanged probe, host/global install, new machine provisioning or weakened sandbox is authorized here.

Live measurements additionally need owner-selected revisions/models, credentials, explicit paid authorization and bounded settings. None occurred. Repository Python/Jinja/JavaScript/Make/shell SAST and unstaged/untracked secret coverage gaps remain explicit alongside the retained dependency/history scan evidence.

## Prioritized retrospective recommendations

1. Resolve outstanding Linux acceptance in an authorized capable environment before full acceptance; preserve all safety/provenance requirements and independent gates.
2. Move hermetic no-.git source-copy and downstream path-budget checks earlier, preventing the late fixture and worker-path failures seen here.
3. Require real provider/assertion/report artifacts plus verified child status in early CLI integration checks; track skipped cases by prerequisite.
4. Add a concise executor/child/eligibility legend with next actions and maintain one dated current checkpoint linking immutable history and ADR-6. Validate generated handoff parsing.
5. Measure Linux inventory/preflight cost only after supported execution is available; optimize only with evidence and without weakening drift checks.

These are backlog recommendations for Mouse, not new assignments or scope changes. Oracle EVAL-16 should report this feasible checkpoint and exact blockers; no launch, full closure, commit, push, version or publication action.
