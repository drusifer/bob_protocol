# EVAL-14 gate checklist — final feasible checkpoint

2026-12-19. Not full closure. Root task.md is the sole task board; this report summarizes evidence without a second assignment list.

| Gate | Current disposition | Evidence |
|---|---|---|
| Planning/design/plan | Approved integrated Promptfoo scope | Story/ARCH and recorded Smith/Switch/Morpheus gates |
| Core phase | Scoped QA/security/review complete | EVAL-4/5/6, closed SEC-024 |
| Integrated Windows/offline | QA supported-scope pass, SEC-025 code closed, architecture approved under ADR-6 | Trin EVAL-8 and correction reports, Switch phase2 review, Morpheus EVAL-10 |
| Cleanup C/W and executor A1 | Independently reviewed corrections complete | CQ/CS/CR and A1Q/S/R reports |
| Hermetic Git fixture T | Independently reviewed, repository-root precondition retained | TQ/TS, Morpheus EVAL-TR |
| EVAL-13 usability/lesson | Supported Windows/offline APPROVED | Smith EVAL-13-review.md; original134/new36 replay stable |
| EVAL-11 conformance | Windows/source clean-copy PASS | Tank eval-conformance-p2-result.md; 666p/37skip/464sub;16 actual Promptfoo; build plus package1pass;30534 protected entries unchanged |
| EVAL-12 final grooming | Independent supported-scope PASS | Oracle EVAL-12-grooming.md first section: SDLC TRUE/WHOLE/CLEAN/CLASS/CHECK/GAPS PASS; grooming and mirror checks PASS |
| EVAL-14 retrospective | Complete for feasible checkpoint; all seven required posts | EVAL-14-retrospective.md and CHAT |
| EVAL-15 | Disposition complete: supported Windows/offline accepted; full acceptance HOLD | agents/cypher/EVAL-15-disposition.md; no launch or waiver |
| EVAL-16 | Checkpoint report complete; full acceptance HOLD | agents/oracle/EVAL-16-checkpoint.md; 405 messages preserved, 106 selected hashes unchanged at generation |
| Linux acceptance | BLOCKED, no waiver | Namespace EPERM; no executed correctness/containment proof |

Snapshot archive: docs/sprints/TASK_EVAL_CHECKPOINT.md (earlier PRE_ORACLE archive retained). All failed snapshots/attempts remain preserved; historical A1 exception cause UNKNOWN. No paid benchmark or superiority claim; candidate AST checks do not close repository SAST/uncommitted-secret gaps.

## Exact remaining Linux evidence

Actual known-good/bad/import-crash/timeout execution; driver tampering and stdout-forgery negatives; complete checker identity/revalidation; real host-sentinel/protected-expectation denial, network denial, bounded oversized output and no surviving descendants after normal/error/timeout. Retain build/eval-linux/preflight-namespace-denied.out (unshare user namespace EPERM).

Prerequisites and ready-to-run selections are preserved in agents/tank/eval-conformance-p2-result.md, section Linux acceptance remains BLOCKED: working unprivileged user/network/PID namespaces; trusted /usr/bin/bwrap and /usr/bin/python3 with standard library/mount identities; no candidate credentials/network; read-only inputs; resource/output/descendant controls; locked collector tools and verified Promptfoo. Selections alone include simulations/skips and do not prove containment. New environment/execution requires authorization; no unchanged probe or sandbox weakening.

## Authorized future Linux validation prerequisites and commands

Observed blocker: `unshare: unshare(0x10000000): Operation not permitted` in the unprivileged WSL/Docker namespace probe. Kernel versus container-policy cause is unresolved; this does not establish that all Linux hosts are unsupported. Do not repeat an unchanged probe, install host/global tools, provision another machine or weaken sandboxing under this checkpoint.

Before a newly authorized run, provide working unprivileged user/network/PID namespaces; trusted `/usr/bin/bwrap`, `/usr/bin/python3`, `/usr/lib/python*`, and read-only `/lib`/`/lib64`. Record actual checker versions/digests, mounted inventory and sandbox arguments separately from collector identity; both namespace preflight and available provenance must pass. Collector requires GNU make, locked uv/Python, Node >=22.22.0, Promptfoo 0.126.0 and absolute `BOBP_NODE`/`BOBP_PROMPTFOO`. Candidate execution must retain no credentials/network, read-only protected inputs and bounded resource/output/descendant handling.

From repository root only after those prerequisites and authorization change:

```text
uv run bobp make test-q ARGS="-k 'benchmark_real_linux_candidate or benchmark_linux_driver_spoof or benchmark_linux_stdout_forgery' -rs"
uv run bobp make test-q ARGS="-k 'benchmark_runtime_identity or sec025_review or sec025_live' -rs"
```

These selections include simulation and prerequisite-skipped cases; inspect outcomes individually. They do not replace independent Trin/Switch evidence for all remaining cases above, including UAT-9 containment. No such command was run by Mouse.

## Claim boundaries

Windows correctness remains unsupported/null and synthetic outcomes ineligible. Sixteen actual Promptfoo cases exercise the offline transport and retained provider/assertion/report path; they are not live model measurements. No paid matrix, model superiority or native SDK autonomy is demonstrated. The four-rule candidate AST scan is not repository-wide Python/Jinja/JavaScript/Make/cmd/sh SAST. Retained Git-history secret scanning does not cover all unstaged/untracked feature content. SEC-024/025 code closure and scoped reviews do not erase these coverage gaps. Disposable source-copy conformance is not fresh-machine or fresh-npm proof. Historical missing-scan exception remains UNKNOWN.

