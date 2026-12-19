# EVAL-10 independent architecture/code review

2026-12-19 — Morpheus, fresh worker; generated handoff consumed in chunks, no re-init or nesting.

**APPROVE benchmark code architecture for the supported Windows/offline scope. No new blocking code finding.** Accept the first-run runtime-freeze variance through EVAL-ADR-6 in `docs/sprints/ARCH_EVAL_ENHANCEMENTS.md`. Full Phase 2 acceptance remains incomplete: genuine Linux correctness/containment is blocked by the recorded EPERM, repository SAST coverage remains absent, and Tank's separate Windows clean-copy conformance failed. This approval permits Smith's supported-scope EVAL-13 review through the conductor; it is no scope waiver, full sprint close or launch.

## Scope and evidence

Reviewed STORY-EVAL-1..5, current board constraints and ARCH; traced preparation, shared CLI/dispatch, packaged provider/assertion, workflow transport/validation, independent correctness/scanner and matrix writer. Read Trin EVAL-8 and SEC-025 round-2 reports, Switch final phase-2 review, Neo integration/correction ledgers, and Tank conformance failure. Existing Phase-1 decisions and ordinary-observation assurance remain intact.

Independently compared every source/asset entry in `build/eval-briefs/EVAL-7-sec025-round2-promptfoo-attempt/experiment.json`: all twelve match current bytes (benchmark, correctness, scanner, workspace, execution, workflow, CLI, provider, assertion, cases, driver and packaged lock). Runtime records Promptfoo 0.126.0, Node v25.0.0, collector Python 3.15.3, and explicitly unsupported/null checker execution identities.

Read retained logs, all under `build/eval-briefs/`:

| Evidence | Observed result |
|---|---|
| EVAL-7-sec025-round2-focused-pass.out | 16 passed / 641 deselected |
| EVAL-7-sec025-round2-benchmark-pass.out | 111 passed / 25 skipped / 521 deselected |
| EVAL-7-sec025-round2-full-pass.out | 606 passed / 51 skipped / 464 subtests |
| EVAL-7-sec025-round2-promptfoo-pass.out | Separate actual pinned Promptfoo smoke: 1 passed / 656 deselected |

These are separate runs, not additive totals. Trin's retained independent matrix, deadline, network-denial and five additional real Promptfoo scenario checks supplement them. Inspected their test assertions and Neo's recorded initial red-to-green ledger, including the preserved three independent SEC-025 failures. No test, Make wrapper, runtime probe or candidate was executed in this review. Prior distribution inclusion evidence is reused; no new package or clean-copy success is claimed.

## Architecture compliance

| Concern | Disposition |
|---|---|
| Shared pipeline / legacy compatibility | `persona_eval.main` adds the mutually exclusive benchmark branch before legacy Jev prerequisites; `_execute_promptfoo` delegates benchmark execution while retaining its existing default branch. Provider/assertion are packaged Promptfoo assets. Existing workspace allocation and report module are reused; no standalone CLI/runner. Twelve legacy suite contracts remain covered by the retained full regression. |
| Full revision × model × repeat matrix | `validate_manifest`, `_run_inventory`, `prepare` and `verify_experiment` enforce explicit models, bounded settings/overrides, exact Cartesian inventory, semantic task/schema and immutable data-only snapshots. Trin's 2×2×2 test observes eight planned runs and four cells. |
| Fixed provenance / runtime timing | Source, task, driver/cases, scanner/rules, workflow, limits and lock freeze at prepare. Installed runtimes freeze before first dispatch, are compared on later attempts and included in cohorts. Separate checker identity closes SEC-025; available identity, equality and preflight are distinct requirements. EVAL-ADR-6 explicitly supersedes prepare-time executable wording. |
| Correctness prerequisite | `validate_record` requires source-bound independent pass; `inspect_evidence` binds checks sidecar and frozen checker identity. Unsupported/error/fail remains ineligible even with model approvals or fast results. Actual Windows Promptfoo smoke proves integration with false assertion/unsupported correctness, not passing candidate execution. |
| Raw quality/tokens/time | Actual narrow AST scan retains rules/findings/identity and is rerun against retained final source during inspection. Null is preserved for missing/invalid axes, outside legacy zero-default helpers. Token categories are additive under the pinned contract, nested cache subtotals are not re-added, duplicate/conflicting/missing usage is handled explicitly. No combined score. |
| Complete lifecycle / rework | Fifteen stages cover all ten personas. Collector opens each call before transport and retains errors/known usage; at most two repairs rerun the affected five-stage sequence. Validator checks order, parent, closure, source continuity, repair causality and final gates. One monotonic span includes in-workflow checking and rework; incomplete lifecycle makes elapsed unavailable. Sidecars are authoritative, not Promptfoo aggregate tokens added twice. |
| Repetitions / cohorts / failures | Every attempt has a new iteration and failed evidence stays visible. Report retains raw axes, repeat IDs, attempted/successful counts and per-axis values/count/min/median/max, marking singleton variability insufficient. Fixed/runtime/model identity separates cohorts; mismatches exclude eligibility with reasons. Only eligible nonsynthetic rows enter per-axis live rankings. Trin verified a ninth failed attempt preserves prior bytes and deterministic report replay. |
| Boundaries / maintainability | Modules separate preparation, workflow, execution/evidence, independent checks, scanning and reporting without new dependencies. Lazy imports bridge the existing CLI/workspace cycle. The workflow collector and matrix writer are sizeable but cohesive and directly characterized; no speculative abstraction or refactor is needed for this gate. Narrow scanner, local evidence trust, no native autonomy claim and unsupported-host behavior are explicit. |

## Runtime-freeze decision

Accept the delivered two-stage design. Requiring all executable probes at prepare would contradict the credential/runtime-free preparation boundary. The material invariant is capture before execution and exclusion of differing execution conditions. `run_experiment` writes `runtime.json` exclusively; `execute` recaptures the complete identity; provider/collector/request and candidate boundaries validate separate checker identity. Live guards reject equal unsupported/null records and mounted traversal failures. Report cohorts include runtime identity and dispatch mismatch removes eligibility.

A prepared experiment is therefore not yet execution-ready. A runtime update requires a new experiment; replay uses recorded evidence without starting tools. This is drift detection, not external evidence authentication or protection from privileged races. The accepted variance changes timing of provenance acquisition, not comparison eligibility or Linux acceptance criteria. ARCH section 4.2 and EVAL-ADR-6 now state it directly. DECISION WHY/OPTS/CONS/STATE PASS.

## Open gates and nonblocking observations

- **Linux acceptance BLOCKED:** no genuine known-good/bad/crash/timeout, actual checker identity or host-file/network/descendant containment result. The existing WSL/Docker route returned namespace EPERM before candidate execution. Do not repeat an unchanged probe or weaken sandbox protections. Supported capability and independent Trin/Switch evidence remain required.
- **Tooling conformance FAIL, separate scope:** Tank's `agents/tank/eval-conformance-result.md` identifies Windows RM_RF conditional chaining: exit 0 with later deletion sentinels surviving. Parent is routing EVAL-C correction and independent reviews. Main build/.venv and evidence were preserved. No conformance approval from this review.
- **Security coverage limits:** Switch code review closes SEC-025 and finds no new blocker; phase security remains incomplete. Repository Python/JS/Make SAST and full worktree-secret coverage are gaps. Prior secret/dependency scans and narrow candidate AST scanning are not substitutes.
- **Performance observation, not a new defect:** complete mounted-runtime hashing and namespace probes repeat at live boundaries and per candidate case. Linux cost is unmeasured and can consume workflow budget. Measure once a supported host exists; do not cache away drift detection without a reviewed identity design.
- **Compatibility/maintainability:** replay rejects changed evaluator fingerprints rather than executing historical evaluator code. Preserve original reports and prepare anew after updates. Conservative model-configuration cohort hashing can split equivalent configurations with different IDs; it cannot create a false comparable ranking.

## Rubric and handoff

Scoped code review: `rubric LOOP_IMPL: TFIRST=A VERIF=A MODUL=A REGRESS=A BUDGET=A`, where VERIF applies only to the authorized supported Windows/offline code review and reused meaningful evidence. Full-phase VERIF is **not cleared**: Linux criteria remain unexecuted, security incomplete and conformance failed. No all-story completion claim follows this line.

Changed only this report, ARCH disposition, Morpheus state and CHAT/diagram. No application/tests, task board, Make/SDLC ownership, paid calls, global changes, commits, pushes or releases. Conductor should record the architecture disposition with Mouse, notify Oracle/Tank to reconcile pending-freeze prose, and dispatch Smith EVAL-13 for supported-scope UAT. Tank EVAL-C/EVAL-11 and Linux acceptance stay tracked independently.
