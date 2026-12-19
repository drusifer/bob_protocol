# EVAL feasible checkpoint archive — 2026-12-19

Point-in-time board copy after EVAL-16 reconciliation. Not a completed sprint: Linux acceptance BLOCKED; supported Windows/offline accepted, full acceptance HOLD. EVAL-15 disposition and EVAL-16 checkpoint reporting complete. This authorized later board update postdates Oracle's 106-file preservation manifest; that manifest remains historical. Root task.md remains authoritative. Earlier PRE_ORACLE snapshot and failed evidence retained.

# EVAL Enhancements — Active Sprint

**Goal:** Extend existing Promptfoo persona-eval pipeline for fixed-harness revision × model benchmarks with correctness eligibility and honest SAST/tokens/time axes.
**Tier:** 1. **Branch:** existing checkout; no commits, pushes, releases, global changes or unapproved paid calls.
**Status (2026-12-19 final feasible checkpoint):** Supported Windows/offline implementation, scoped architecture, conformance, documentation, UAT and retrospective complete. Linux executed-correctness acceptance remains BLOCKED; EVAL-8/9/L remain open. EVAL-15 disposition complete: supported Windows/offline accepted, full acceptance HOLD (agents/cypher/EVAL-15-disposition.md). EVAL-16 checkpoint report complete (agents/oracle/EVAL-16-checkpoint.md): 405 messages preserved, 106 selected hashes unchanged at report generation. No waiver, full sprint close, launch or paid-benchmark claim.

Current authority: agents/mouse/EVAL-14-gate-checklist.md and EVAL-14-retrospective.md supersede dated historical status/dispatch notes below, which preserve prior evidence. EVAL-11 PASS (666 passed/37 skipped/464 subtests; 16 actual Promptfoo cases; build/package pass), Oracle EVAL-12 final rubric PASS, Smith EVAL-13 supported-scope APPROVED. No Make execution active at this checkpoint. EVAL-7 checkbox records delivered/reviewed implementation and EVAL-10 scoped architecture approval, never Linux acceptance.
**Stage 0:** docs/SDLC.md exists and loaded. Smith integrated Gates 1/2 and Switch Gate 2b approved in CHAT; dated Draft headers are superseded by those verdicts.

Sources: docs/sprints/USER_STORIES_EVAL_ENHANCEMENTS.md; docs/sprints/ARCH_EVAL_ENHANCEMENTS.md; agents/switch/reviews/2026-12-18-eval-promptfoo-design.md. All acceptance criteria and seven security implementation conditions are binding. Old EVAL-E2E deferral is superseded by this authorization; native harness autonomy and Tetris remain outside scope. Historical HANDOFF/INIT remain complete; preserve all pack edits.

Execute in listed dependency order. Each coding increment contains one implementation task and ends with its separate Trin → Switch → Morpheus gate sequence; gate tasks are mandatory review boundaries. No downstream assignment before preceding verdict. Paid matrix requires explicit models/revisions/key/allow-paid and usable isolation; offline delivery proceeds independently. Missing actual Promptfoo runtime or Linux evidence must be disclosed and resolved or scoped honestly by reviewers. No retry-until-green; two failed correction attempts escalate per protocol.

## Stage 1: Plan review

- [x] **EVAL-P:** Review this plan against approved integrated architecture and PLAN rubric; approve before Phase 0. (*Owner: Morpheus | Level: L2 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: PLAN verdict in CHAT*) — APPROVED, PLAN all A, confirmed by conductor.

## Phase 0: Mechanism and independent expectations

- [x] **EVAL-0R:** Reconcile existing packaged eval npm manifest/lock using the package manager to repair npm ci missing entries (gaxios@7.3.1, google-logging-utils@1.2.0, https-proxy-agent@7.0.6, debug@4.4.3). Preserve direct pins and unrelated locked versions; no new dependencies, globals or broad upgrades. Keep failed evidence at build/eval-briefs/EVAL-0-runtime-install-failure.out. Coordinate a single clean npm ci through Tank's provisioning target; no concurrent installs. Hand back to Tank for EVAL-0 runtime validation, with changed lock covered by subsequent independent QA/security gates. (*Owner: Neo | Level: L2 | Trace: STORY-EVAL-5 AC1,4,6; EVAL-ADR-1; EVAL-0 prerequisite | Verification: minimal manifest/lock diff review and clean npm ci log through Tank target; local pinned Promptfoo version*)

- [x] **EVAL-0:** Initial benchmark mechanism/Make/SDLC work completed; prerequisite subwork reopened because actual pinned Promptfoo runtime is absent from PATH and local checks. Provision existing pinned eval npm assets into ignored project build/ runtime through a Make target, with Tank-owned SDLC/helper updates as needed. No new dependencies or global installation. Preserve previous failed outputs. (*Owner: Tank | Level: L2 | Trace: STORY-EVAL-5 AC1,4,6; EVAL-ADR-1 | Verification: uv run bobp make help, provisioning Make target log, actual local pinned Promptfoo version/help and documented mechanism verdict*)

Dependency exception authorized: EVAL-1/2 independent expectations may proceed alongside EVAL-0 provisioning. Once Neo finishes EVAL-0R lock changes, EVAL-3 may start while Tank alone performs installation/probing, because core mechanism work is ready and files are independent. EVAL-0R/EVAL-0 validation checkboxes remain open until their evidence is available. Local runtime must be ready before EVAL-7 validation; real offline Promptfoo integration remains mandatory and cannot be replaced by a mocked dispatcher pass. Other dependency gates are unchanged.

- [x] **EVAL-1:** Record independent interval-task expected behavior from approved architecture for Trin; no candidate implementation. (*Owner: Oracle | Level: L1 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: Expected-behavior record linked in CHAT*) — Oracle complete per conductor; Morpheus clarified ARCH section 2 contract.

Binding EVAL-2 contract (Morpheus ARCH section 2): outer and inner containers are lists only; exactly two strict int endpoints, excluding bool; result is list of pairs. Malformed/reversed intervals raise ValueError; no coercion or mutation. No exact error-message or object-identity requirement. Driver preserves Python-only invalid types so transport does not erase negative cases.

- [x] **EVAL-2:** Author protected independent interval cases/reference expectations and UAT plan before Neo starts; cover known-good/bad/crash, nonmutation and invalid input; establish offline Promptfoo and security-boundary negative checks. (*Owner: Trin | Level: L2 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: UAT rubric and expectation review recorded; no unchanged-code test run*) — Trin fixtures and UAT plan complete per conductor; no tests run. Generator non-consumption follows strict list/nonmutation contract and remains in fixture.

## Phase 1: Core implementation (EVAL-3), then independent gates

SEC-024 CLOSED independently: Trin agreed-scope PASS, Switch No blocking findings. Focused 39 passed/8 Linux skips; full 534 passed/34 skipped/464 subtests. Unchanged security scans reused; Linux execution and repository SAST limitations remain. Historical security correction round 1 (new finding after resolved QA correction, not a repeated failed fix): candidate stdout plus early exit can forge driver result. Switch-approved EVAL-3 scope: use a per-case parent-generated unpredictable completion nonce consumed by the driver before candidate import, retained in a captured private local and emitted only by the trusted final record. Parent requires the exact nonce and exactly one result record. Nonce must not be in argv, environment or retained candidate-accessible input. Add regressions: plausible stdout without nonce plus exit 0 fails; extra stdout plus legitimate final record fails. No Windows host candidate execution; arbitrary hostile introspection remains outside assurance claim. Re-run affected EVAL-4 QA then EVAL-5 security before EVAL-6; preserve passing security-scan evidence.

Correction round 1 (EVAL-3/4), resolved: focused 34 passed/6 Linux skips; full 529 passed/32 skipped/464 subtests. Trin independent core PASS; actual Linux execution remains unverified. Historical finding and correction scope: agents/trin/EVAL-4-review.md records two blockers. Harden driver observations against simple candidate monkeypatching of repr/type/json hiding mutation, invalid result types or errors; retain protected parent expectations and add Linux-isolated regression, never execute unsupported candidates on Windows host. This is conventional defensive hardening, not a blanket hostile-introspection guarantee. verify_experiment must semantically validate outer schema version, fixed TASK_BRIEF and exact expected Cartesian run inventory plus snapshot structure even when ordinary content hashes are recomputed. Trin's three independent regressions currently fail (3 failed/550 deselected). Preserve this evidence; fix then repeat affected QA and remaining security/review gates. No phase advancement on prior green tests.

- [x] **EVAL-3:** Implement integrated prepare/schema/snapshot provenance, bounded safe workspace primitives, independent correctness adapter and real AST scanner using EVAL-2 expectations; no separate runner. Add targeted tests first. Follow Switch design conditions 2,5,6,7. (*Owner: Neo | Level: L3 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: uv run bobp make test-q ARGS="-k benchmark" with known-good/bad/crash or explicit unsupported isolation*) — Delivered: focused 25 passed/4 Linux skips; full 520 passed/30 skipped/464 subtests. Independent EVAL-4/5/6 gates remain pending.

- [x] **EVAL-4:** Independently validate EVAL-3 boundaries, fixed fingerprints, snapshot data-only behavior, scanner and protected correctness; preserve unsupported-platform distinctions. (*Owner: Trin | Level: L2 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: Targeted changed-code test evidence and UAT verdict*)

- [x] **EVAL-5:** Review EVAL-3 against integrated design threat model and relevant scans; report actual SAST coverage and gaps. (*Owner: Switch | Level: L2 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: security gate (phase 1) verdict and uv run bobp make security-scan evidence*)

- [x] **EVAL-6:** Review EVAL-3 integration, independent checks and Phase 1 gate evidence before provider implementation. (*Owner: Morpheus | Level: L2 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: LOOP_IMPL approval in CHAT*)

## Phase 2: Promptfoo workflow and reports (EVAL-7), then independent gates

Latest architecture disposition: EVAL-10 APPROVE for supported Windows/offline code and architecture; first-run runtime freeze accepted as EVAL-ADR-6 in ARCH. SEC-025 code finding closed; no new blocking code finding. This is scoped approval, not whole-phase close or Linux execution acceptance. EVAL-13 Smith read-only usability/lesson-review preparation dispatched; actual probes await Make slot. Tank EVAL-C owns Make; correction reviews and fresh EVAL-11 conformance remain pending, as does Linux acceptance.

Latest correction disposition: Trin SEC-025 round 2 PASS on both defects. Evidence: 16 focused passes; full 606 passed/51 skipped/464 subtests; actual offline Promptfoo checked. Switch EVAL-9 final code/finding review dispatched. Linux executed-correctness remains BLOCKED independently; EVAL-8/9 checkboxes do not imply full Linux acceptance. Tank EVAL-11 executing copy conformance owns Make slot; Oracle EVAL-12 documentation conditionally delivered, pending final dispositions. Independent stages continue under the recorded exception; no full sprint close.

Historical EVAL-7 correction round 2 / EVAL-8 SEC-025 failure (resolved by independent recheck): agents/trin/EVAL-8-sec025-review.md records three independent failing regressions (3 failed/641 deselected), preserved at build/eval-briefs/EVAL-8-sec025-independent-red.out. Require complete available checker-runtime identity before paid dispatch and collection, including provider/workflow transport entry; matching unsupported/null identity plus successful namespace preflight is insufficient. Preserve unsupported offline operation. Mounted-runtime inventory must propagate traversal/scandir errors and reject incomplete inventories, never label a partial digest available. Neo fixes these two defects, then Trin independently rechecks and Switch re-reviews SEC-025. No paid/candidate execution occurred in regression reproduction. Linux EPERM remains a separate blocked acceptance item. Current Make owner is Tank EVAL-11 executing copy conformance; coordinate all further wrappers. No concurrent shared Make wrappers.

SEC-025 correction round 1, binding on EVAL-7/8/9: actual Linux checker Python and bubblewrap identities must be distinct from collector Python and included in frozen runtime/cohort. Follow agents/switch/findings/2026-12-19-eval-checker-runtime-identity.md and agents/switch/reviews/2026-12-19-eval-phase2.md. Capture explicit availability, adapter configuration/version, resolved paths, bounded executable digests/versions and mounted-runtime identity or stated scoped limitation; recheck before paid dispatch and candidate execution, bind actual identity to checks, reject executed records with missing/mismatched identity. Unsupported hosts retain explicit unsupported/null identities and working prepare/report. Trin independently checks drift of checker-only identities and missing-identity records, then Switch re-reviews. No acceptance of the omission; first-run freeze remains Morpheus disposition.

- [ ] **EVAL-L:** Provision and test genuine Linux checker using existing WSL/Docker in a disposable project-local container/image. Use Make automation and coordinate any new target; pinned container-local Python/bubblewrap/tool provisioning is permitted, no host/global installs. Existing Ubuntu WSL has mounted workspace, Docker and Python, but no bubblewrap. Preserve evidence; candidate runtime has no credentials/network. Never use privileged containers or security-disabled fallback; if kernel prevents sandboxing, record exact blocker without weakening protections. Cover known-good/bad/crash/timeout and containment; coordinate final validation with EVAL-7 correction. (*Owner: Tank | Level: L3 | Trace: STORY-EVAL-2 AC1,3; STORY-EVAL-5 AC3,4; EVAL-ADR-5; SEC-025 | Verification: Make provisioning/test logs, actual Linux checker identity, candidate and containment results or exact sandbox blocker*)

EVAL-L provisioning may proceed independently of Neo EVAL-7 source correction; final Linux validation uses corrected code. Avoid concurrent shared build wrappers or shared output paths. EVAL-8/9 must assess retained Linux evidence before complete acceptance.

Latest EVAL-8 verdict: supported Windows/offline PASS, Linux executed-correctness BLOCKED; see agents/trin/EVAL-8-review.md. Eight new checks passed, including five actual Promptfoo scenarios; prior suite evidence reused rather than added into one run total. EVAL-8 remains unchecked for blocked Linux acceptance. EVAL-9 security dispatched. First-run runtime freeze and separate Linux checker Python/bubblewrap identity require Switch/Morpheus disposition. Tank is discovering existing local Linux capability read-only, with no installations or candidate execution. No all-story completion or live correctness claim.

EVAL-7 delivery evidence (not acceptance): final suite 580 passed/45 skipped/464 subtests; comprehensive actual Promptfoo run 589 passed/34 skipped, followed by final runtime portability smoke. Packaged provider/assertion verified in wheel/sdist. References: agents/neo/eval-integration.md and docs/BENCHMARK.md. EVAL-7 stays unchecked pending independent acceptance; EVAL-8 fresh T3 Trin review dispatched. Linux execution remains unverified; synthetic Windows results remain ineligible. First-run runtime freeze variance is retained for Morpheus EVAL-10 review. No scope change or passed Phase 2 gate implied.

- [x] **EVAL-7:** Extend existing persona-eval CLI/_execute_promptfoo and workspace pipeline with packaged provider/assertion, fixed all-persona Anthropic scheduler and identical offline mock transport, bounded repairs, direct usage capture, lifecycle/time validation, nullable matrix reports and demo. Harden executor per Switch conditions 1-7; no second pipeline. Preserve all 12 legacy suites. Test source-linked gates, duplicates/missing evidence/cohorts and errors. Sync templates only if changed. (*Owner: Neo | Level: L3 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: uv run bobp make test-q ARGS="-k benchmark" then applicable full suite; actual pinned Promptfoo mock-provider/assertion run and package inclusion evidence*)

- [ ] **EVAL-8:** Verify all STORY-EVAL-1..5 AC independently, real pinned Promptfoo offline flow with no network, matrix/repeats/errors and legacy compatibility. Real Linux sandbox evidence required for executed-correctness claims; Windows unsupported is explicit. Record missing prerequisites as gaps, never fabricated passes. (*Owner: Trin | Level: L3 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: UAT verdict with full-suite evidence and actual Promptfoo run; no repeat unchanged suite*)

- [ ] **EVAL-9:** Review complete integrated implementation, executor environment/key redaction, safe filesystem/evidence, API budgets and candidate sandbox; run relevant scans, retain coverage gaps. (*Owner: Switch | Level: L3 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: security gate (phase 2) verdict; uv run bobp make security-scan; SAST line*)

- [x] **EVAL-10:** Review completed architecture compliance, shared Promptfoo path, evidence accounting, independent QA/security and scope. (*Owner: Morpheus | Level: L2 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: LOOP_IMPL approval in CHAT*)

## Stage 3: Feasible conformance and partial acceptance

Latest supported conformance checkpoint: EVAL-11 Windows/source clean-copy PASS in build/eval-conformance-p2; report agents/tank/eval-conformance-p2-result.md. Clean/offline install/full666p37skip464sub/build/package1pass; all16 actual Promptfoo scenarios retain provider/assertion/report and verified child100. 30,534 protected entries unchanged; 211 source inputs match and Smith134+36 stable. This is not fresh-machine/npm or Linux proof. Oracle final EVAL-12 review/retro active (T3 suffix62c73d4d); EVAL-14 preparation remains open. Gate checklist and checkpoint archive prepared, not a closed sprint. Exact Linux cases/prerequisites/commands remain in Tank's report; Linux BLOCKED and repository SAST/uncommitted-secret gaps retained.

Current EVAL-11 runbook correction (Tank-owned, first correction for this distinct failure): post-fixture copy clean/install PASS; suite 650 passed/16 failed/37 skipped/464 subtests. Reviewed Git fixture PASS. All 16 actual Promptfoo reports show mkdtemp ENAMETOOLONG at worker templates 248/249 characters; child100/report existence does not mean integration success. See agents/tank/eval-conformance-postfixture-result.md. Before another attempt, select an absent shorter NEW guarded basename such as build/eval-conformance-p2, and preflight a conservative maximum downstream worker path including nested test/attempt/temp segments and allocation suffix headroom. Record estimated lengths/budget before dispatch; exact OS threshold remains unestablished. No production/test/guard changes, skipped cases, relocation or overwrite of failed copy. Retain 20,800 protected entries, Smith134+36 and 211 source inputs. Tank owns this bounded EVAL-11 runbook/path-budget correction; normal coordinated Make execution only after preflight. This is not a third attempt at the same failure. Build/package remain unexecuted for the failed run; Linux acceptance BLOCKED.

EVAL-14 feedback reconciliation: six domain retrospectives are present in CHAT (Mouse, Neo, Trin, Morpheus, Smith, Cypher). Oracle retrospective/final grooming remain pending; EVAL-14 is not finalized before corrected conformance and final Oracle verdict. Common recommendations: early hermetic clean-copy smoke, provider/assertion/report/verified-child assertions, concise current status and an eligibility legend; genuine Linux evidence remains a prerequisite rather than an inferred pass.

Current EVAL-14 preparation checkpoint: EVAL-T/TQ/TS/TR verified complete; Morpheus scoped APPROVE in agents/morpheus/EVAL-TR-review.md retains repository-root precondition. Tank EVAL-11 active new copy suffix 010406a5-0060-4eb8-9fdf-9a79f6ac042a owns Make. EVAL-14 is preparation only, pending conformance and final Oracle EVAL-12 grooming. Required domain retro posts still needed from Neo, Trin, Morpheus, Oracle, Cypher and Smith; Mouse posts coordination retro now. Existing reports supply evidence, not substitute persona feedback. Linux acceptance remains BLOCKED; EVAL-15 disposition and EVAL-16 checkpoint cannot imply launch/full closure.

Latest EVAL-11 final-copy result: clean/install PASS; full suite 665 passed/1 failed/37 skipped/464 subtests, including 11 actual Promptfoo cases. Failure is a distinct Git test-fixture checkout-history assumption: no-.git nested copy discovers parent checkout with wrong relative pathspecs. See agents/tank/eval-conformance-final-result.md. No skipped-test workaround or product-contract widening. Preserve 445-file source copy, failed logs, 4,077 protected entries, Smith134+36 files and 211 unchanged source inputs. Fresh EVAL-11 remains open pending correction/reviews and another NEW copy.

- [x] **EVAL-T:** Make the real-Git snapshot test hermetic using a self-contained disposable Git fixture with allowlisted known template blobs and explicit fixture revision. Retain actual Git object reads, invalid-revision rejection and data-only expectations. Fixture-local Git history is authorized; no root commits, parent-history routing, copied root .git, hidden Git or test skipping. No production API widening; surface repository-root contract ambiguity to Morpheus. Neo owns next Make slot. (*Owner: Neo | Level: L2 | Trace: EVAL-11 final-copy failure; STORY-EVAL-1 AC2,5 | Verification: focused hermetic real-Git regression in root and no-.git nested context, preserving prior evidence*)
- [x] **EVAL-TQ:** Independently verify hermetic real-Git fixture and invalid-revision/data-only coverage without reliance on primary history; preserve all prior conformance evidence. (*Owner: Trin | Level: L2 | Trace: EVAL-T | Verification: independent focused regression verdict*)
- [x] **EVAL-TS:** Quick scoped security review of fixture-only Git history and containment; confirm no product boundary or repository history change. (*Owner: Switch | Level: L1 | Trace: EVAL-T | Verification: bounded security verdict*)
- [x] **EVAL-TR:** Review hermetic fixture and independent evidence; explicitly retain or clarify repository-root API contract without silent scope expansion, then allow fresh EVAL-11 snapshot. (*Owner: Morpheus | Level: L2 | Trace: EVAL-T; EVAL-11 | Verification: scoped review approval and contract disposition*)

Sequence: EVAL-T → EVAL-TQ → EVAL-TS → EVAL-TR → fresh EVAL-11 NEW guarded copy. Serialize Make wrappers; Neo owns next slot. Linux EPERM and SAST limits unchanged, no full-close claim.

Latest EVAL-13 disposition: APPROVED for supported Windows/offline scope after new affected probe. Actual 15-call workflow retained provider/assertion/report, completed child status 100, null quality, Windows correctness unsupported and synthetic exclusion. Replay: 36 new files stable, original 134 unchanged. Historical failure cause UNKNOWN. EVAL-13 marked complete only for this scoped acceptance. Tank EVAL-11 final NEW guarded copy dispatched and owns Make. Remaining: Oracle EVAL-12 final SDLC rubric, Mouse EVAL-14 retro, Cypher EVAL-15 acceptance disposition (no launch), Oracle EVAL-16 checkpoint report. Linux acceptance BLOCKED; full closure pending.

Latest A1 acceptance: A1F/Q/S/R verified complete; Trin Q PASS, Switch S no blocking findings, Morpheus R scoped APPROVE. Twelve source hashes match; all 134 preserved files unchanged. Smith EVAL-13 affected missing-scan probe dispatched in a NEW experiment and owns Make; then Tank EVAL-11 uses a NEW guarded copy. Historical failure cause remains UNKNOWN and prior attempt is preserved. Linux acceptance remains BLOCKED; no full close or scope change. Earlier delivery/status notes are historical.

Latest A1 disposition: triage complete, product executor defect reproduced with one deterministic red regression; see agents/trin/EVAL-A1-review.md. Historical dispatch exit_code 1 was a wrapper default after discarded exception, NOT confirmed Promptfoo exit 1. Exact historical exception/interleaving remains unknown. Earlier missing-scan evidence has actual child exit 100 and promptfoo.json. Preserve all 134 unchanged Smith files and failures. Fresh EVAL-11 snapshot remains held until final corrected code and reviews; Linux remains separately blocked.

- [x] **EVAL-A1F:** Fix transient file/directory disappearance races in mutable executor output monitoring without weakening budgets, link/reparse guards, permission-error propagation or immutable inventories. Retain allowlisted failure stage/category/class and numeric errno/winerror; distinguish executor status from actual child return code. No raw exception strings, environment or unrestricted child diagnostics; preserve secret-sentinel rejection. Add meaningful race/rejection/status regression and strengthen affected actual integration assertions. Neo owns Make slot; preserve retained failures. (*Owner: Neo | Level: L2 | Trace: EVAL-A1; STORY-EVAL-5 AC1,5,6 | Verification: targeted changed-code regressions and one new actual missing-scan case with provider/assertion/promptfoo.json plus verified child status*)
- [x] **EVAL-A1Q:** Independently verify EVAL-A1F file/directory disappearance handling, strict remaining failures and safe status diagnostics; verify new actual missing-scan evidence, preserve historical uncertainty. (*Owner: Trin | Level: L2 | Trace: EVAL-A1F | Verification: independent regression and actual integration verdict*)
- [x] **EVAL-A1S:** Review bounded executor correction for confidentiality, path/budget/failure-boundary preservation after EVAL-A1Q. (*Owner: Switch | Level: L2 | Trace: EVAL-A1F | Verification: security disposition with explicit coverage*)
- [x] **EVAL-A1R:** Review EVAL-A1F and independent QA/security evidence; determine final executor code stability for EVAL-11 snapshot and Smith affected-probe disposition. (*Owner: Morpheus | Level: L2 | Trace: EVAL-A1F | Verification: bounded code-review approval*)

Sequence: A1F → A1Q → A1S → A1R → Smith EVAL-13 affected probe/disposition and fresh EVAL-11 final snapshot. Coordinate all Make calls; no unchanged rerun or invented historical root cause.

A1F delivered, not accepted: 35 focused passes; full 652 passed/51 skipped/464 subtests; fresh actual missing-scan provider/assertion/report retained with child exit 100. All 134 preserved files unchanged; package verification passed. Independent A1Q/S/R reviews pending; no scope change.


Latest UAT status: Smith EVAL-13 completed 13 CLI probes and replay with 134 files unchanged; LESSON PASS. Supported prepare/report/null-axis/error/replay UX passed, but A1 blocks full supported integration acceptance. Missing-scan quality is correctly null; Promptfoo exited 1 with no promptfoo.json despite retained provider/assertion evidence. No retry or root cause claim. Fresh EVAL-11 final snapshot is held until triage establishes code stability; prior clean correction approvals remain valid. Linux acceptance remains separately BLOCKED.

- [x] **EVAL-A1:** Triage Smith missing-scan integration anomaly from agents/smith/EVAL-13-review.md and retained actual attempt/debug/provider/assertion logs; compare existing acceptance evidence to classify application defect versus harness/runtime failure. Preserve failed evidence, no unchanged retry. No implementation assigned; propose bounded Neo correction only if warranted. Root Make slot granted Trin only for a justified targeted new check; no paid/candidate calls. (*Owner: Trin | Level: L2 | Trace: EVAL-13-A1; STORY-EVAL-5 AC1,5,6 | Verification: evidence-linked root-cause/disposition report identifying whether code correction is required and fresh EVAL-11 snapshot may proceed*)

Latest combined correction acceptance: EVAL-C/EVAL-W/EVAL-CQ/EVAL-CS/EVAL-CR verified complete. Trin CQ PASS, Switch CS no blockers, Morpheus CR scoped APPROVE (agents/morpheus/EVAL-CR-review.md). Fresh EVAL-11 must use a NEW guarded copy after active Smith EVAL-13 releases Make. Preserve failed copy and primary workspace/evidence. Linux acceptance remains BLOCKED; these corrections do not close the sprint. Earlier delivery-status notes below are historical.

Latest EVAL-W status: delivered, not accepted; agents/neo/eval-w-result.md records full 623 passed/51 skipped/464 subtests, real disposable clean/distclean PASS, external-lock exit 2 and 2,184 protected files unchanged. Tank EVAL-C helper capture/clean-success expectation update dispatched and owns Make slot. Combined EVAL-CQ → EVAL-CS → EVAL-CR follows, then fresh EVAL-11 conformance. Smith actual UAT remains pending; Linux acceptance remains BLOCKED. EVAL-W checkbox stays open until independent acceptance.

EVAL-C delivered: nine meaningful regression checks pass; 2,171 protected files unchanged (agents/tank/eval-c-result.md). Two checks deliberately demonstrate wrapper-held build/build.out still blocks actual clean; they are negative checks, not clean conformance passes. New EVAL-W addresses this distinct blocker. CQ/CS/CR review combined C+W once, then fresh EVAL-11; retain all failed copies/evidence.

- [x] **EVAL-W:** Correct bobp/tools/make.py output lifecycle so clean/distclean do not hold an open file inside a cleanup target, while preserving streamed stdout and bounded error/output capture. Add meaningful regression for actual disposable clean/distclean postconditions and failure output, coordinating any Tank-owned fixture updates. No root clean/delete; verify resolved absolute fixture targets inside build and reject links/junctions. Preserve failed copies/logs and primary environment. Neo owns next Make slot. (*Owner: Neo | Level: L2 | Trace: EVAL-C report; EVAL-11 clean conformance | Verification: targeted wrapper regression and actual disposable cleanup postconditions/error capture with root preservation evidence*)

EVAL-CQ additionally owns Oracle EVAL-12 UAT-plan corrections: reconcile Open issues with EVAL-10/EVAL-ADR-6 supported Windows/offline approval and SEC-025 code closure, retaining actual Linux identity/correctness/containment unverified after EPERM plus clean-copy/remaining UX/full-phase gaps; retain owner-paid model/revision selection. UAT-5 scoring must be max(0,100−20H−5M), matching delivered scanner. See agents/oracle/EVAL-12-grooming.md. These documentation edits do not assert acceptance.

EVAL-W coordination requirement: tools/check_windows_clean.py currently expects actual clean/distclean to fail because of the diagnosed open-log bug. Tank may make a focused expectation update after Neo's fix, before EVAL-CQ, so these two checks require successful full cleanup postconditions. Preserve external-lock failure tests and failed historical evidence. The old expected bug is not a permanent contract; coordinate file ownership and Make slot, no concurrent helper edits.


EVAL-11 failed Windows clean postconditions; no subsequent install/test/build ran. See agents/tank/eval-conformance-result.md. Existing RM_RF ungrouped CMD conditional chain removes only the first directory despite exit 0; harmless echo probes confirm branch association. This is a distinct tooling defect, first correction, not another benchmark failure. Root build/.venv/evidence intact; preserve failed copy and logs unchanged.

- [x] **EVAL-C:** Correct Windows Makefile RM_RF conditional chaining and review deletion error propagation/open-log behavior. Add meaningful harmless command-shape and disposable-fixture regression proving all intended targets/postconditions, including failure signaling where applicable. Verify every resolved absolute fixture/cleanup path remains inside project build and is not a link/junction before deletion. No root clean/delete, manual cleanup of failed evidence or globals. Tank owns the root Make slot now. (*Owner: Tank | Level: L2 | Trace: EVAL-11 clean conformance defect; docs/SDLC.md | Verification: targeted regression through Make and retained disposable-fixture postconditions with root preservation checks*)
- [x] **EVAL-CQ:** Independently verify combined EVAL-C/EVAL-W Windows clean behavior, error handling and unchanged root evidence; use harmless or verified disposable paths only and coordinate Make slot. (*Owner: Trin | Level: L2 | Trace: EVAL-C; EVAL-11 | Verification: independent regression/postcondition verdict and preservation evidence*)
- [x] **EVAL-CS:** Independently review combined EVAL-C/EVAL-W destructive-path boundaries and error handling after EVAL-CQ; no root clean or widened deletion scope. (*Owner: Switch | Level: L2 | Trace: EVAL-C; EVAL-11 | Verification: security verdict on mechanism correction*)
- [x] **EVAL-CR:** Review combined EVAL-C/EVAL-W Windows clean mechanism and EVAL-CQ/EVAL-CS evidence before fresh EVAL-11 conformance; preserve Linux acceptance block. (*Owner: Morpheus | Level: L2 | Trace: EVAL-C; EVAL-11 | Verification: mechanism review approval in CHAT*)

Correction sequence: EVAL-C delivered → EVAL-W → combined EVAL-CQ → EVAL-CS → EVAL-CR → fresh EVAL-11 at a new reviewed copy path. Preserve build/eval-conformance/source and evidence, never overwrite or manually clear its failed sentinels. Serialize Make wrappers; Neo owns the next slot for EVAL-W. Smith actual UAT may run after Neo releases it, independently of clean conformance. Independent documentation/reviews may continue; Linux acceptance remains BLOCKED.

Authoritative dependency exception: EVAL-11 Tank conformance and EVAL-12 Oracle documentation may proceed independently of ongoing EVAL-8/9/10 reviews. Serialize all Make tests/build wrappers; Tank EVAL-11 currently owns the slot for copy conformance; other reviewers must coordinate before running wrappers. EVAL-13 supported-scope Smith UAT and EVAL-14 retro may proceed after code review. EVAL-15 is acceptance disposition only, EVAL-16 a checkpoint report; neither closes or launches the sprint. No global changes, other-machine provisioning, weakened sandbox, repeated unchanged probes or unsupported performance claims.

EVAL-L remains BLOCKED: observed `unshare(0x10000000): Operation not permitted` (EPERM) using existing WSL Ubuntu Docker route. Preserve agents/tank/eval-linux-probe.md and build/eval-linux/preflight-namespace-denied.out. Exact source (kernel versus container policy) undetermined. Outstanding: genuine known-good, known-bad, crash, timeout, containment and actual checker-identity validation against corrected SEC-025 code. Tank EVAL-11 and Oracle EVAL-12 must preserve ready-to-run Make command and environment prerequisites (usable unprivileged namespaces, pinned Linux checker Python/bubblewrap, fixed runtime identity, no candidate credentials/network). Existing diagnostic command `uv run bobp make probe-eval-linux` is evidence, not authorization to repeat unchanged. No candidate executed; install alone cannot resolve this EPERM.

- [x] **EVAL-11:** Perform SDLC conformance in disposable clean copy under build, preserving main workspace evidence and existing edits; use available external interpreter for clean, then install/test/applicable build gates. Document constraints without deleting active build or venv. Update SDLC only for delivered behavior. (*Owner: Tank | Level: L2 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: Clean-copy command log, package provider/fixture inspection, SDLC conformance verdict*)

- [x] **EVAL-12:** Groom README/project docs and lessons for delivered CLI, narrow SAST, synthetic/live distinction and prerequisites; check SDLC rubric and mirrors. (*Owner: Oracle | Level: L2 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: SDLC rubric, uv run bobp diff . and documented commands review*)

- [x] **EVAL-13:** Execute final user-facing UAT against Trin plan: prepare/offline/report, diagnostics, unknown axes, synthetic exclusion and no unsupported superiority claims. (*Owner: Smith | Level: L2 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: Independent UAT/UX acceptance evidence in CHAT*)

## Stage 3: Retro, acceptance disposition and checkpoint

- [x] **EVAL-14:** Reconcile verified tasks, retrospective and sprint_log; archive a checkpoint board with legacy history and outstanding Linux acceptance preserved. Do not mark sprint complete. (*Owner: Mouse | Level: L1 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: Verified gate checklist, retro and archived board*)

- [x] **EVAL-15:** Write an acceptance-disposition report separating supported Windows/offline results from blocked Linux cases. No launch, sprint close, scope waiver, publication or version action. (*Owner: Cypher | Level: L1 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: Partial acceptance and outstanding Linux disposition in CHAT*)

- [x] **EVAL-16:** Generate a checkpoint chat report preserving evidence links and explicit outstanding Linux acceptance. Do not imply launch or completion. (*Owner: Oracle | Level: L1 | Trace: STORY-EVAL-1..5; EVAL-ADR-1..5 | Verification: uv run bobp chat-report --moniker EVAL_ENHANCEMENTS*)

---

## Historical board (preserved)

# Sprint 8 Task Board: `AGENTS.md` Single Source of Operating Rules

*   **Goal**: Move the full Bob Protocol operating rules from `agents/BOB_AGENTS.md` into a single packaged root `AGENTS.md` template, install `@AGENTS.md` import stubs for `CLAUDE.md` and `GEMINI.md`, overwrite existing root files unconditionally with clear apply/dry-run notices (including `bobp install --dry-run`), and retire `agents/BOB_AGENTS.md`. Sync this repository strictly via `uv run bobp update .` with zero drift (`uv run bobp diff .`), full automated regression coverage, and live harness memory verification (V-1..V-3).
*   **Tier**: Tier 2 (Minor/Fast-track) — combined story + architecture in `docs/sprints/USER_STORIES_AGENTS_SINGLE_SOURCE.md`, approved by Smith 2026-12-18 (`rubric STORIES` & `rubric ARCH` all PASS; Sprint 7 archived at `docs/sprints/TASK_SPRINT7.md`).
*   **Branch**: none (`docs/SDLC.md` §6 — work lands on `main` and is committed only when directed by the owner)
*   **Status**: Complete & closed out 2026-12-18 (`bobp 0.7.0` local commit authorized by owner; **no push and no PyPI release**; post-close backlog/hardening Bloop & live **V-2 Claude Code** PASS / **OD-2** CLOSED verified — `464 passed, 0 failed, 25 skipped, 460 subtests`, Switch `No blocking findings`; only live **V-1 Gemini CLI OAuth** remains as owner pre-push/pre-release follow-up in `docs/sprints/UAT_PLAN_SPRINT8.md`; archived at `docs/sprints/TASK_SPRINT8.md`).

---

## Stage 0: SDLC Gate (Blocker)

- [x] **Task 0.1:** Verify `docs/SDLC.md` exists and is current. (*Owner: Mouse | Level: L1 — bounded single-file check | Trace: N/A — sprint gate | Verification: `git ls-files docs/SDLC.md`*) — verified 2026-12-18. Pure Python stdlib (`>=3.10,<4`), zero new dependencies, runtimes, or Make targets; Morpheus §7 `Build-environment check: No`, so no Tank Phase 0 is required.

---

## Sequencing & Owner Decision Gates (Resolved / Tracked)

- **Sequencing Gate (Phase 1 blocker — CLEARED 2026-12-18):** Neo's allow-rules D1 fix passed Trin `*qa verify`, Switch `*sec review`, and Morpheus `*lead review` (`APPROVED`), and SEC-019/020/021 closed (`441 passed`, Switch `No blocking findings`, Morpheus `APPROVED`) before Sprint 8 Phase 1 started.
- **Owner Decision OD-1 (RESOLVED — 2026-12-18):** Owner selected **(a)** — warn-only unconditional overwrite with `check_overwrite_policy()` as a no-op seam (`ADR-AGS-2`, `ADR-AGS-6`; no `git` subprocess, no `--force`).
- **Owner Decision Q1 & OD-2 (`@AGENTS.md` import & Claude Code V-2 — RESOLVED 2026-12-18):** Owner confirmed **Q1 = yes** (`@AGENTS.md` import counts as direct). Live **V-3 (Codex CLI)** PASSED and live **V-2 (Claude Code `2.1.352`)** PASSED (exact 1x deduplicated load of `AGENTS.md`, Principle 11 quoted verbatim with `--tools ""`), **closing OD-2** (keep `CLAUDE.md` stub, zero double-load). Only live **V-1 (Gemini CLI)** remains blocked pending interactive Google OAuth login (tracked in `docs/sprints/UAT_PLAN_SPRINT8.md` and `LIVE-V1` Backlog).
- **Owner Decision — Repo docs outside source-only list (APPROVED — 2026-12-18):** Owner approved updating `README.md`, `docs/SDLC.md`, and `agents/PROJECT.md` in Sprint 8 closeout (completed by Tank and Oracle).

---

## Sprint Execution Phases

### Phase 1: Packaged Root Rules Template, Stubs & `BOB_AGENTS` Template Scrub
*Phase goal: Create `bobp/templates/root/{AGENTS,CLAUDE,GEMINI}.md.txt` from `bobp/templates/agents/BOB_AGENTS.md` and rewrite every `BOB_AGENTS` reference across all 18 packaged templates — strictly source-only under `bobp/templates/`, without running `bobp update .` yet.*

- [x] **Task 1.1:** Author packaged root rules templates and scrub `BOB_AGENTS` across `bobp/templates/` (source-only; no installed files touched; started after allow-rules D1 cleared Trin verification):
  - Moved `bobp/templates/agents/BOB_AGENTS.md` to `bobp/templates/root/AGENTS.md.txt` (`12,160 B`, `< 24 KiB`, 0 `../` links, 24/24 links valid, LF+UTF-8).
  - Added `bobp/templates/root/CLAUDE.md.txt` and `bobp/templates/root/GEMINI.md.txt` (`@`-free sentence → `@AGENTS.md` → marker).
  - Updated all 18 `BOB_AGENTS` template references (0 remaining in `bobp/templates/`).
  (*Owner: Bob | Level: L2 — coordinated source-only template edits across 20 files following §8.1–3 | Trace: STORY-AGS-1 AC 1–4, STORY-AGS-2 AC 1, STORY-AGS-4 AC 2 & 4, STORY-AGS-5 AC 5, ADR-AGS-1 | Verification: `git status --short bobp/templates/`, zero `BOB_AGENTS` in `bobp/templates/`, zero `../` in `bobp/templates/root/AGENTS.md.txt`, `12,160 B < 24576`, LF UTF-8*)
- [x] **Task 1.2:** Verify Phase 1 templates: all sections and Principles 1–11 preserved, session-start and delegation once each, 24/24 root-relative links valid, exact 3-part stubs, zero `BOB_AGENTS` in `bobp/templates/`, source-only edits. (*Owner: Trin | Level: L1 — bounded static template verification | Trace: STORY-AGS-1 AC 1–4, STORY-AGS-2 AC 1, STORY-AGS-4 AC 2 & 4, STORY-AGS-5 AC 5 | Verification: UAT-1 PASS in `docs/sprints/UAT_PLAN_SPRINT8.md` and `agents/CHAT.md`*)
- [x] **Task 1.3:** Execute Phase 1 Security Gate 5a quick pass on `bobp/templates/` diff. (*Owner: Switch | Level: L1 — bounded template-only quick pass | Trace: STORY-AGS-1, STORY-AGS-4, Architecture §6 | Verification: `security gate (sprint 8): No blocking findings` in `agents/CHAT.md`*)
- [x] **Task 1.4:** Execute Phase 1 Review checking rules-text fidelity, link resolution, and `ADR-AGS-1` alignment. (*Owner: Morpheus | Level: L1 — bounded template diff review | Trace: STORY-AGS-1, STORY-AGS-2, STORY-AGS-4, ADR-AGS-1 | Verification: `Sprint 8 review (Tasks 1.4/2.4/3.4): APPROVED` in `agents/CHAT.md`*)

### Phase 2: Root Rules Generator, `bobp install --dry-run`, OD-1 Seam & Automated Tests
*Phase goal: Implement `plan_root_rules()`, `place_root_rules()`, `diff_root_rules()`, `root_rules_notice()`, `check_overwrite_policy()` (OD-1 seam), `bobp install --dry-run`, and `agents/BOB_AGENTS.md` retirement with full TDD test coverage (restoring green `bobp make test` after Phase 1).*

- [x] **Task 2.1:** Write TDD tests first, then implement generator and CLI changes (source-only; no hand-edits to installed files):
  - Implemented `ROOT_RULES`, `plan_root_rules()`, `place_root_rules()`, `diff_root_rules()`, `root_rules_notice()`, `check_overwrite_policy()` (`OD-1 = (a)` no-op seam), CRLF-normalised compare (`ADR-AGS-4`), and `"agents/BOB_AGENTS.md"` in `RETIRED_FILES` in `bobp/tools/_skill_layout.py`.
  - Wired `_preflight`, `_update` (`place_root_rules` after `.gitignore` action append before `render()`, `root_rules_notice` after totals before `.gitignore`/Codex note), `install(..., dry_run=...)` (preserving `agents/` exit-1 guard, skipping `bobp tldr` hint on dry run), `pull`, and `diff` in `bobp/tools/_bob_manage.py` & `bobp/tools/bob_install.py`; also applied Morpheus cleanups (`\ufeff` BOM literal; `pyproject.toml` + `MANIFEST.in` `node_modules` exclusion).
  - Updated `tests/test_legacy_migration.py`, `tests/test_permissions.py`, `tests/test_role_migration.py`, and `tests/test_skill_spec.py` (including stale-path & 24 KiB Codex size guards).
  (*Owner: Neo | Level: L3 — cross-module layout engine, CLI `--dry-run`, preflight OD-1 seam, `_bob_manage._update` ordering, and full migration/spec test suite | Trace: STORY-AGS-1 AC 5–6, STORY-AGS-2 AC 4–5, STORY-AGS-3 AC 1–8, STORY-AGS-4 AC 1–3 & 5–6, STORY-AGS-5 AC 1–3 & 5, ADR-AGS-1..6 | Verification: focused `bobp make test-q` suites green + full `bobp make test`: **448 passed, 0 failed, 33 skipped, 460 subtests** *)
- [x] **Task 2.2:** Run Phase 2 UAT in scratch repos under `build/` (8/8 CLI & filesystem probes PASS: `install --dry-run`, overwrite notice/order/0 `.bak`, `update --dry-run`, dir-skip + exit 0, symlink replace leaving target intact, legacy `BOB_AGENTS` + `GEMINI.md` removal, CRLF idempotency, repeat no-op). (*Owner: Trin | Level: L2 — multi-scenario CLI and filesystem acceptance verification | Trace: STORY-AGS-1 AC 5–6, STORY-AGS-2 AC 4–5, STORY-AGS-3 AC 1–8, STORY-AGS-4 AC 1 & 5–6, STORY-AGS-5 AC 1–3 | Verification: UAT-2..UAT-8 PASS in `docs/sprints/UAT_PLAN_SPRINT8.md` and `agents/CHAT.md`*)
- [x] **Task 2.3:** Execute Phase 2 Security Gate 5a diff review (SEC-005/006/007 verified; `OD-1 = (a)` no-op, zero `git` subprocess; `.githooks` active; `bobp make security-scan` PASS across gitleaks, pip-audit, npm-audit). (*Owner: Switch | Level: L2 — symlink/boundary diff review | Trace: STORY-AGS-3 AC 6 & 8, ADR-AGS-3, ADR-AGS-6, Architecture §6 | Verification: `security gate (sprint 8): No blocking findings` in `agents/CHAT.md`*)
- [x] **Task 2.4:** Execute Phase 2 Code Review checking `ADR-AGS-1..6`, clean module boundaries, and test coverage (`rubric LOOP_IMPL` all PASS). (*Owner: Morpheus | Level: L2 — cross-file architectural and code review | Trace: STORY-AGS-1..5, ADR-AGS-1..6 | Verification: `Sprint 8 review (Tasks 1.4/2.4/3.4): APPROVED` in `agents/CHAT.md`*)

### Phase 3: Repo Dogfood Sync & Live Harness Verification (V-1..V-3)
*Phase goal: Sync this repository cleanly via `uv run bobp update .` with zero drift, and verify real session-start memory loading across Gemini CLI, Claude Code (resolving OD-2), and Codex CLI.*

- [x] **Task 3.1:** Dogfood sync in this repository: `uv run bobp update .` created `CLAUDE.md` and `GEMINI.md`, replaced `AGENTS.md`, removed `agents/BOB_AGENTS.md`; repeat `uv run bobp update .` printed `No changes.`; `uv run bobp diff .` zero drift; zero `BOB_AGENTS` in installed artifacts; `bobp make test` **448 passed, 0 failed, 33 skipped, 460 subtests**. (*Owner: Neo | Level: L1 — bounded dogfood sync and full test run | Trace: STORY-AGS-4 AC 2–3, STORY-AGS-5 AC 1–5 | Verification: `uv run bobp update .` (x2), `uv run bobp diff .` clean, `bobp make test` green*)
- [x] **Task 3.2:** Run live harness verification **V-1..V-3** and Phase 3 UAT:
  - **V-3 (Codex CLI `0.179.0`):** **PASS** (zero tool calls; quoted Principle 11 verbatim and confirmed trailing `Installed by bobp` marker without truncation).
  - **V-1 (Gemini CLI `0.33.0`):** **BLOCKED (external env/auth)** — prompted for interactive Google OAuth; recorded in `docs/sprints/UAT_PLAN_SPRINT8.md` as owner pre-push/pre-release live follow-up.
  - **V-2 (Claude Code `2.1.352`):** **PASS (live re-verify 2026-12-18)** — after 5-hour rate-limit reset, zero-tool headless probes (`--tools ""`) quoted Principle 11 verbatim and confirmed exact 1x single deduplicated load of `AGENTS.md`, **closing OD-2** (keep `CLAUDE.md` stub, zero double-load).
  - Dogfood parity (`bobp diff .` clean) and source-only edit discipline verified PASS.
  (*Owner: Trin | Level: L2 — live verification across three harnesses with OD-2 gate | Trace: STORY-AGS-2 AC 2–4, STORY-AGS-5 AC 4–5, Architecture §8 V-1..V-3, Q1, OD-2 | Verification: UAT-1, UAT-9..11 recorded in `docs/sprints/UAT_PLAN_SPRINT8.md` and `agents/CHAT.md`*)
- [x] **Task 3.3:** Execute Phase 3 Security Gate 5a quick pass on dogfooded root files and `agents/BOB_AGENTS.md` removal. (*Owner: Switch | Level: L1 — bounded quick pass on synced artifacts | Trace: STORY-AGS-4, STORY-AGS-5 | Verification: `security gate (sprint 8): No blocking findings` in `agents/CHAT.md`*)
- [x] **Task 3.4:** Execute Phase 3 Review confirming dogfood parity, source-only compliance, and V-1/V-2 pre-push follow-up tracking; delegated approval to close Sprint 8, bump to `0.7.0`, and commit locally (no push/release). (*Owner: Morpheus | Level: L1 — bounded sync & live-verification review | Trace: STORY-AGS-2, STORY-AGS-5, ADR-AGS-1, OD-2 | Verification: `Sprint 8 review (Tasks 1.4/2.4/3.4): APPROVED` in `agents/CHAT.md`*)

---

## Stage 3: Sprint Closeout

- [x] **Task C.1:** Tank `*devops sdlc-check`: bumped `bobp/__init__.py` to `0.7.0`, updated `docs/SDLC.md` §7 & `Last verified`, enabled `.githooks/pre-commit` (`install-hooks`), ran `bobp update .`/`diff .` (0 drift), `bobp make test` (448p/0f/33s/460sub), `bobp make security-scan` (PASS), and `bobp make build` — wheel inspection caught 5 leaked katex `.py` files under `node_modules/`, fixed by Neo in `MANIFEST.in` & `pyproject.toml`, verified **0 `node_modules`** entries in `bobp-0.7.0` wheel (149 files) and sdist (251 entries). (*Owner: Tank | Level: L2 — clean-environment conformance check plus owner-approved SDLC §7 update | Trace: N/A — closeout | Verification: `bobp make test`, `bobp make security-scan`, `bobp make build`, wheel/sdist inspection*)
- [x] **Task C.2:** Oracle `*ora groom` PASS: updated `README.md`, `agents/PROJECT.md` (0 `BOB_AGENTS` refs), and `docs/LESSONS.md` (SEC-019 `safe_which`), verified LF+UTF-8, links, rubric hygiene, and `bobp diff .` clean; ready for `bobp chat-report --moniker SPRINT_8` immediately after Mouse retro & Cypher launch. (*Owner: Oracle | Level: L1 — bounded doc grooming, owner-approved doc sync, and sprint report | Trace: N/A — closeout | Verification: `*ora groom PASS` in `agents/CHAT.md` & post-close `bobp chat-report --moniker SPRINT_8`*)
- [x] **Task C.3:** Authored `docs/sprints/UAT_PLAN_SPRINT8.md` covering `STORY-AGS-1..5`, R1–R5 UX surfaces, and V-1..V-3 live checks. (*Owner: Trin | Level: L1 — bounded UAT plan authoring | Trace: STORY-AGS-1..5 | Verification: `docs/sprints/UAT_PLAN_SPRINT8.md` verified by Smith `rubric UAT` all PASS*)
- [x] **Task C.4:** Smith `*user test` + `*user approve` PASS: 6/6 live E2E CLI probes PASS (`install --help/--dry-run`, `CLAUDE.md` overwrite notice/placement/0 `.bak`, `update --dry-run` wording, `AGENTS.md` dir-skip + exit 0, repeat no-op, clean dogfood parity); `rubric UAT: COVER=PASS STEPS=PASS EVID=PASS FAIL=PASS DATA=PASS`. (*Owner: Smith | Level: L2 — multi-surface live E2E UX acceptance | Trace: STORY-AGS-1..5 | Verification: `*user approve` in `agents/CHAT.md`*)
- [x] **Task C.5:** Mouse `*sprint retro`: recorded Sprint 8 velocity (19 tasks: 1 L3, 7 L2, 11 L1) and retro highlights in `agents/mouse/sprint_log.md`, archived completed board to `docs/sprints/TASK_SPRINT8.md`, updated `agents/mouse/state.md`, and posted closeout summary to `agents/CHAT.md`. (*Owner: Mouse | Level: L1 — bounded retro and sprint log update | Trace: N/A — closeout | Verification: retro posted in `agents/CHAT.md`, `agents/mouse/sprint_log.md` and `docs/sprints/TASK_SPRINT8.md` updated*)
- [x] **Task C.6:** Sprint 8 closeout & local `0.7.0` commit authorization (per owner autonomous-completion directive and Morpheus delegated approval; **local commit only — push and PyPI release remain explicit owner actions** per `docs/SDLC.md` §6/§7, after V-1/V-2 live spot-checks). (*Owner: Cypher | Level: L1 — bounded release decision | Trace: N/A — release decision | Verification: closeout/launch recorded in `agents/CHAT.md`*)

---

## Backlog (outside Sprint 8)

## Active Work / Bloobs

### Handoff command (2026-12-18)

Final help verification: conductor set argparse `prog='bobp handoff'` and manually verified `uv run bobp handoff --help` shows the correct command usage instead of `python.exe handoff`. Display-only polish; no parser/behavior change or repeated suite run.

Status (2026-12-18): HANDOFF-1..6 complete. Final full suite: 493 passed, 26 skipped, 462 subtests; Trin renewed functional PASS; Switch no blocking findings and security scans PASS; Morpheus APPROVE after TODO-only placeholder and RecursionError corrections; Smith APPROVED 7 live CLI probes. HANDOFF-2 templates/docs synced with zero mirror drift. Residual validation limits: TypeSafe behavior evaluation unavailable (key absent and no generated-handoff suite); Python/Jinja SAST unconfigured. No release, commit or global installation performed.

Review correction (HANDOFF-1/3/5): narrow unresolved-placeholder detection to explicit scaffold markers, retaining rejection of canonical task-template placeholders while allowing legitimate JSON and HTML code literals in task descriptions, metadata fields and loop outputs. Add focused regression cases for both accepted literals and rejected scaffolds. Catch JSON `RecursionError` and report a concise normal validation error on stderr with nonzero exit and empty stdout; cover deeply nested JSON failure without a traceback. Neo corrects implementation, Trin verifies changed cases, and Morpheus re-reviews. Preserve existing loop metadata and task identities.

Task structure requirement (binding on HANDOFF-1/2/3): validate only selected tasks, so unrelated historical entries do not block a handoff. Require a unique exact checkbox Task ID, a nonempty actionable description, and exactly one metadata block with one nonempty `Owner`, `Level`, `Trace`, and `Verification` field each. Owner must be a supported persona and match the requested recipient; Level must be L1–L4 (an explanatory suffix is allowed as in this board). Reject unresolved template placeholders in required fields, missing/duplicate fields or metadata blocks, and invalid/inconsistent loop metadata. Description validation is deterministic presence/non-placeholder validation, not subjective quality or rubric grading. Failures identify the task and field on stderr, return nonzero, and emit no partial stdout. HANDOFF-3 covers these structural acceptance and failure cases, including historical unrelated malformed entries that must not block valid selected tasks.

Loop context requirement (binding on HANDOFF-1/2; acceptance coverage in HANDOFF-3): render the active loop, current step, expected output, and next gate for every selected task from explicit board metadata below. Keep positional CLI syntax unchanged. Never infer a loop or stage from persona identity. Validate malformed, duplicate, missing or inconsistent selected-task metadata before writing stdout; fail clearly rather than inventing a stage. HANDOFF-3 covers loop, standalone and invalid metadata cases, including multiple selected tasks.

Metadata convention: exactly one fenced `bobp-handoff` JSON object in the board, with `version: 1`, a `loops` map keyed by loop ID (each value has `kind`), and a `tasks` map keyed by exact Task ID. Each task value has `loop` (loop ID, or null for explicit standalone), `step` (nonempty text; `standalone` when loop is null), `output` (nonempty text), and `next` (nonempty next-gate text, or null for no next gate). Every selected task requires an entry; references must name declared loops. Arbitrary additional task IDs remain outside this Bloop until Mouse supplies their metadata. Metadata describes context, not authorization to execute a later gate.

For each active loop kind, also inline its full installed loop skill (`.agents/skills/<kind>/SKILL.md`, `impl` for this Bloop), without truncation or summary. Validate kind as a safe skill identifier and require the corresponding source; standalone tasks need no loop skill. HANDOFF-3 verifies this inclusion and missing-source failure.

```bobp-handoff
{
  "version": 1,
  "loops": {
    "HANDOFF": {
      "kind": "impl"
    },
    "INIT": {
      "kind": "impl"
    },
    "EVAL": {
      "kind": "sprint"
    }
  },
  "tasks": {
    "INIT-1": {
      "loop": "INIT",
      "step": "1 - Neo implementation",
      "output": "Init CLI and shared source loader with regression evidence",
      "next": "INIT-3 Trin acceptance after INIT-2"
    },
    "INIT-2": {
      "loop": "INIT",
      "step": "2 - Bob template and startup protocol",
      "output": "Packaged init template and synced startup documentation",
      "next": "INIT-3 Trin acceptance after INIT-1"
    },
    "INIT-3": {
      "loop": "INIT",
      "step": "3 - Trin acceptance",
      "output": "Independent init and handoff regression verdict",
      "next": "INIT-4 Switch security"
    },
    "INIT-4": {
      "loop": "INIT",
      "step": "4 - Switch security",
      "output": "Source loading security verdict",
      "next": "INIT-5 Morpheus review"
    },
    "INIT-5": {
      "loop": "INIT",
      "step": "5 - Morpheus review",
      "output": "Implementation and startup integration review",
      "next": "INIT-6 Smith UX"
    },
    "INIT-6": {
      "loop": "INIT",
      "step": "6 - Smith UX",
      "output": "Live init CLI usability verdict",
      "next": null
    },
    "HANDOFF-1": {
      "loop": "HANDOFF",
      "step": "1 - Neo implementation",
      "output": "CLI implementation and focused test evidence",
      "next": "HANDOFF-3 Trin acceptance after HANDOFF-2"
    },
    "HANDOFF-2": {
      "loop": "HANDOFF",
      "step": "2 - Bob protocol and template support",
      "output": "Packaged template, protocol instructions, documentation and synced mirrors",
      "next": "HANDOFF-3 Trin acceptance after HANDOFF-1"
    },
    "HANDOFF-3": {
      "loop": "HANDOFF",
      "step": "3 - Trin acceptance",
      "output": "Independent acceptance verdict and verification evidence",
      "next": "HANDOFF-4 Switch security"
    },
    "HANDOFF-4": {
      "loop": "HANDOFF",
      "step": "4 - Switch security",
      "output": "Security verdict and actionable findings",
      "next": "HANDOFF-5 Morpheus review"
    },
    "HANDOFF-5": {
      "loop": "HANDOFF",
      "step": "5 - Morpheus review",
      "output": "Integration approval or actionable review findings",
      "next": "HANDOFF-6 Smith CLI UX"
    },
    "HANDOFF-6": {
      "loop": "HANDOFF",
      "step": "6 - Smith CLI UX",
      "output": "Live CLI usability verdict and evidence",
      "next": null
    },
    "EVAL-P": {
      "loop": "EVAL",
      "step": "1 - Morpheus",
      "output": "PLAN verdict in CHAT",
      "next": "EVAL-0"
    },
    "EVAL-0R": {
      "loop": "EVAL",
      "step": "Phase 0 prerequisite lock repair",
      "output": "Minimal lock reconciliation and coordinated clean npm ci evidence",
      "next": "EVAL-0 Tank runtime validation"
    },
    "EVAL-0": {
      "loop": "EVAL",
      "step": "2 - Tank",
      "output": "uv run bobp make help and documented mechanism verdict",
      "next": "EVAL-1"
    },
    "EVAL-1": {
      "loop": "EVAL",
      "step": "3 - Oracle",
      "output": "Expected-behavior record linked in CHAT",
      "next": "EVAL-2"
    },
    "EVAL-2": {
      "loop": "EVAL",
      "step": "4 - Trin",
      "output": "UAT rubric and expectation review recorded; no unchanged-code test run",
      "next": "EVAL-3"
    },
    "EVAL-3": {
      "loop": "EVAL",
      "step": "5 - Neo",
      "output": "uv run bobp make test-q ARGS=\"-k benchmark\" with known-good/bad/crash or explicit unsupported isolation",
      "next": "EVAL-4"
    },
    "EVAL-4": {
      "loop": "EVAL",
      "step": "6 - Trin",
      "output": "Targeted changed-code test evidence and UAT verdict",
      "next": "EVAL-5"
    },
    "EVAL-5": {
      "loop": "EVAL",
      "step": "7 - Switch",
      "output": "security gate (phase 1) verdict and uv run bobp make security-scan evidence",
      "next": "EVAL-6"
    },
    "EVAL-6": {
      "loop": "EVAL",
      "step": "8 - Morpheus",
      "output": "LOOP_IMPL approval in CHAT",
      "next": "EVAL-7"
    },
    "EVAL-L": {
      "loop": "EVAL",
      "step": "Phase 2 Linux capability validation",
      "output": "Genuine Linux checker and containment evidence or exact sandbox blocker",
      "next": "EVAL-8 independent QA then EVAL-9 security"
    },
    "EVAL-W": {"loop": "EVAL", "step": "Clean wrapper lifecycle correction", "output": "Wrapper capture fix and disposable clean evidence", "next": "EVAL-CQ combined C/W QA"},
    "EVAL-C": {"loop": "EVAL", "step": "Conformance tooling correction", "output": "Windows clean correction and fixture regression", "next": "EVAL-W wrapper correction then combined EVAL-CQ"},
    "EVAL-CQ": {"loop": "EVAL", "step": "Conformance correction QA", "output": "Independent clean/postcondition verdict", "next": "EVAL-CS security"},
    "EVAL-CS": {"loop": "EVAL", "step": "Conformance correction security", "output": "Mechanism security verdict", "next": "EVAL-CR mechanism review"},
    "EVAL-CR": {"loop": "EVAL", "step": "Conformance correction review", "output": "Mechanism approval", "next": "EVAL-11 fresh clean-copy conformance"},
    "EVAL-A1": {"loop": "EVAL", "step": "Supported UAT anomaly triage", "output": "Evidence-linked anomaly classification and stability disposition", "next": "Conductor routes warranted correction or resumes EVAL-11/13"},
    "EVAL-A1F": {"loop": "EVAL", "step": "Executor anomaly correction", "output": "Race handling and safe failure diagnostics with regression evidence", "next": "EVAL-A1Q independent QA"},
    "EVAL-A1Q": {"loop": "EVAL", "step": "Executor correction QA", "output": "Independent correction and integration verdict", "next": "EVAL-A1S security"},
    "EVAL-A1S": {"loop": "EVAL", "step": "Executor correction security", "output": "Bounded security disposition", "next": "EVAL-A1R code review"},
    "EVAL-A1R": {"loop": "EVAL", "step": "Executor correction review", "output": "Code stability disposition", "next": "EVAL-13 affected probe and EVAL-11 fresh snapshot"},
    "EVAL-T": {"loop": "EVAL", "step": "Hermetic Git test fixture correction", "output": "Real-Git fixture correction and focused evidence", "next": "EVAL-TQ independent QA"},
    "EVAL-TQ": {"loop": "EVAL", "step": "Git fixture QA", "output": "Independent fixture verdict", "next": "EVAL-TS security"},
    "EVAL-TS": {"loop": "EVAL", "step": "Git fixture security scope", "output": "Quick scoped security verdict", "next": "EVAL-TR review"},
    "EVAL-TR": {"loop": "EVAL", "step": "Git fixture review", "output": "Fixture approval and root-contract disposition", "next": "EVAL-11 fresh NEW copy"},
    "EVAL-7": {
      "loop": "EVAL",
      "step": "9 - Neo",
      "output": "uv run bobp make test-q ARGS=\"-k benchmark\" then applicable full suite; actual pinned Promptfoo mock-provider/assertion run and package inclusion evidence",
      "next": "EVAL-8"
    },
    "EVAL-8": {
      "loop": "EVAL",
      "step": "10 - Trin",
      "output": "UAT verdict with full-suite evidence and actual Promptfoo run; no repeat unchanged suite",
      "next": "EVAL-9"
    },
    "EVAL-9": {
      "loop": "EVAL",
      "step": "11 - Switch",
      "output": "security gate (phase 2) verdict; uv run bobp make security-scan; SAST line",
      "next": "EVAL-10"
    },
    "EVAL-10": {
      "loop": "EVAL",
      "step": "12 - Morpheus",
      "output": "LOOP_IMPL approval in CHAT",
      "next": "EVAL-11"
    },
    "EVAL-11": {
      "loop": "EVAL",
      "step": "13 - Tank",
      "output": "Clean-copy command log, package provider/fixture inspection, SDLC conformance verdict",
      "next": "EVAL-12"
    },
    "EVAL-12": {
      "loop": "EVAL",
      "step": "14 - Oracle",
      "output": "SDLC rubric, uv run bobp diff . and documented commands review",
      "next": "EVAL-13"
    },
    "EVAL-13": {
      "loop": "EVAL",
      "step": "15 - Smith",
      "output": "Independent UAT/UX acceptance evidence in CHAT",
      "next": "EVAL-14"
    },
    "EVAL-14": {
      "loop": "EVAL",
      "step": "16 - Mouse",
      "output": "Verified gate checklist, retro and archived board",
      "next": "EVAL-15"
    },
    "EVAL-15": {
      "loop": "EVAL",
      "step": "17 - Cypher",
      "output": "Acceptance-disposition report in CHAT preserving blocked Linux criteria; no launch or full closure",
      "next": "EVAL-16"
    },
    "EVAL-16": {
      "loop": "EVAL",
      "step": "18 - Oracle",
      "output": "Checkpoint report via bobp chat-report with blocked Linux acceptance and no completion claim",
      "next": null
    }
  }
}
```

Template requirement (user clarification, binding on HANDOFF-1 and HANDOFF-2): store the handoff envelope and procedural brief in a packaged template. The CLI renders that template with the full initialization source contents and selected task definitions; do not implement the prompt as a large hard-coded Python string. Documentation and canonical instructions must reflect this template-based contract.

Trace for all HANDOFF tasks: user request for `bobp handoff <persona> <Task IDs>` whose stdout is passed verbatim as subagent input. Existing sprint and deferred backlog remain unchanged. No release, dependency, or harness-dispatch changes are included.

User clarification (binding on HANDOFF-1 and HANDOFF-2): the generated brief must inline the full initialization package so the receiving agent sees the rules directly: full contents of `AGENTS.md`, `bob-init`, `bob-protocol`, `agents/PROJECT.md`, `docs/SDLC.md` when present, the installed persona definition, its role skill, and its own state; include recent `agents/CHAT.md` context per initialization and the exact selected task definitions inline. Full initialization sources must not be truncated or summarized, and paths or instructions to read them are insufficient. Documentation must describe this full-content contract. The selected definitions are copied from the canonical board, not independently restated scope.

- [x] **HANDOFF-1:** Implement the CLI command and focused tests in `bobp/cli.py`, `bobp/tools/`, and `tests/`. Produce a deterministic, self-contained procedural brief grounded in the installed persona, role skill, protocol, project context and exact root `task.md` IDs. Include initialization, assigned-task execution, state-save and handoff requirements; retain task scope in its canonical board rather than inventing assignments. Support multiple exact IDs, including quoted IDs containing spaces; reject unknown/ambiguous IDs, invalid personas and missing required sources clearly with nonzero exit and no partial stdout. Stdout contains only the reusable brief; diagnostics go to stderr. Command performs no harness dispatch or project mutation. (*Owner: Neo | Level: L3 — new CLI and protocol interface | Trace: handoff user request | Verification: `bobp make test-q ARGS="-k handoff"`, deterministic repeat output and negative CLI probes*)
- [x] **HANDOFF-2:** Update canonical packaged delegation/protocol instructions and CLI documentation to require command stdout passed verbatim to persona subagents, including warm-agent resumes; preserve task-ID-only scope and existing persona lifecycle. Update relevant root/skill/help sources in `bobp/templates/` and README; sync installed mirrors using `uv run bobp update .`. Do not describe the CLI as dispatching agents. Coordinate final invocation contract with HANDOFF-1. (*Owner: Bob | Level: L2 — related canonical instructions and mirrors | Trace: handoff user request | Verification: `uv run bobp diff .` clean; inspect examples and delegation rules for consistent verbatim-output usage*)
- [x] **HANDOFF-3:** After HANDOFF-1 and HANDOFF-2, independently validate successful single/multiple-task briefs, exact matching versus prefix collisions, invalid/missing inputs with empty stdout, deterministic output, no writes/dispatch, installed-source grounding, and documented verbatim handoff behavior. Apply relevant SDLC checks without repeating unchanged tests; record evidence and any persona-eval limitation. (*Owner: Trin | Level: L2 — integrated command acceptance | Trace: HANDOFF-1/2 acceptance | Verification: recorded QA verdict with focused probes and applicable test evidence in `agents/CHAT.md`*)
- [x] **HANDOFF-4:** After HANDOFF-3, review input/path handling and source loading for safe read-only behavior and clear failure boundaries. (*Owner: Switch | Level: L2 — new CLI input boundary | Trace: HANDOFF-1 | Verification: security verdict in `agents/CHAT.md`*)
- [x] **HANDOFF-5:** After HANDOFF-4, independently review implementation and protocol integration; confirm acceptance criteria and no unintended changes to routing/role boundaries. (*Owner: Morpheus | Level: L2 — CLI/protocol review | Trace: HANDOFF-1/2 | Verification: approval or actionable findings in `agents/CHAT.md`*)

- [x] **HANDOFF-6:** After HANDOFF-5, perform the impl Step 3b UX check of the new CLI: inspect live help, a successful handoff brief, and representative invalid persona/task errors for understandable usage, clean reusable stdout, actionable stderr and appropriate exit behavior. Preserve implementation scope; no additional planning documents. (*Owner: Smith | Level: L1 — bounded CLI usability check | Trace: HANDOFF-1/2 and impl Step 3b | Verification: live command evidence and UX verdict recorded in `agents/CHAT.md`*)

## Existing backlog

### Initialization command (2026-12-18)

Status: INIT-1..6 complete. Final evidence: 501 passed, 26 skipped, 464 subtests; Trin functional PASS; Switch clear; Morpheus APPROVE; Smith APPROVED 8 live probes; mirror diff and whitespace checks clean. Residual validation limits unchanged: TypeSafe behavior evaluation unavailable (key absent/no generated-init or handoff suite), Python/Jinja SAST unconfigured. No commits, releases or global installations. Trace: user request to consume `bobp init` output rather than independently select startup files. Contract: `bobp init` renders conductor initialization as Bob; `bobp init <persona>` renders only that persona's initialization, without conductor adoption or nested agents. Optional positional persona follows handoff naming conventions. No task board or Task IDs are required. Render a packaged template with complete untruncated installed `AGENTS.md`, `bob-init`, `bob-protocol`, `agents/PROJECT.md`, `docs/SDLC.md` when present, selected persona definition, role skill and own state, plus recent CHAT context per startup. Share source-loading behavior with handoff. Command is a deterministic read-only renderer, never a dispatcher, test runner or setup mutator; no startup tests. Invalid arguments, missing required sources or unsafe/unreadable inputs fail concisely to stderr, nonzero, with no partial stdout. Generated content must not recursively tell its consumer to run the same init command again. Preserve the handoff interface and all completed HANDOFF work. No release, commit, global installation or dependency changes included.

- [x] **INIT-1:** Implement init CLI registration and renderer in `bobp/cli.py` and `bobp/tools/`, sharing full initialization source loading with handoff; add focused tests for conductor/persona modes, deterministic source completeness, no task-board prerequisite, failures with empty stdout, read-only behavior and handoff regressions. Coordinate template data contract with Bob. (*Owner: Neo | Level: L3 — new CLI/shared-loader boundary | Trace: init user request | Verification: `bobp make test-q ARGS="-k 'init or handoff'"` and live help/success/error probes*)
- [x] **INIT-2:** Author packaged init template and update canonical startup/delegation skills, root rules and help/docs to consume generated init output, including persona warm-boots. Preserve rapid startup, persona boundaries and unpack recovery behavior; avoid recursive invocation. Sync generated mirrors after canonical edits. (*Owner: Bob | Level: L2 — template and protocol integration | Trace: init user request | Verification: `uv run bobp diff .` clean and startup instructions inspected against CLI contract*)
- [x] **INIT-3:** After INIT-1/2, independently verify conductor and persona source completeness, deterministic/no-write rendering, invalid inputs and missing-source failures, no task-board dependency, startup recursion avoidance and unchanged handoff behavior. Record applicable test evidence and behavior-eval limitations. (*Owner: Trin | Level: L2 — integrated CLI acceptance | Trace: INIT-1/2 | Verification: QA verdict and focused/live probe evidence in CHAT*)
- [x] **INIT-4:** After INIT-3, review shared loader and CLI safety/error boundaries, source path handling and read-only guarantees. (*Owner: Switch | Level: L2 — shared source loading boundary | Trace: INIT-1 | Verification: security verdict and findings in CHAT*)
- [x] **INIT-5:** After INIT-4, independently review init/handoff sharing and protocol integration, including conductor/persona separation and avoiding startup recursion. (*Owner: Morpheus | Level: L2 — CLI/protocol integration | Trace: INIT-1/2 | Verification: approval or actionable review findings in CHAT*)
- [x] **INIT-6:** After INIT-5, inspect live init help, default conductor output, persona output and representative errors for usable invocation and clean output separation. (*Owner: Smith | Level: L1 — bounded CLI UX check | Trace: INIT-1/2 | Verification: live probes and UX verdict in CHAT*)

### Previously tracked backlog

- [ ] **EVAL-E2E — Deferred (2026-12-10):** Reconsider end-to-end sprint/performance evaluation when the user reopens it. Preserve the proposal in `docs/sprints/PLAN_SPRINT_EVAL.md`, including runtime/token cost concerns and baseline measurement ideas. Existing persona-level evaluations remain the current approach. No E2E implementation or live runs are authorized. (*Owner: Mouse — tracking | Resume condition: explicit user direction; no active sprint assignment*)
- [x] **CRLF-NORM-DEBT — Closed (2026-12-18, post-close Backlog Bloop):** Neo extended shared `file_matches_lf` / `normalize_lf` across non-root packaged files (skills, subagents, docs/templates, `diff`); Trin verified 4/4 isolated probes + full suite (**464 passed, 0 failed, 25 skipped, 460 subtests**); Switch security gate `No blocking findings`. (*Owner: Neo / Trin / Switch | Source: `docs/sprints/USER_STORIES_AGENTS_SINGLE_SOURCE.md` §10 Debt*)
- [x] **HARDENING-BLOOP — Closed (2026-12-18, post-close Backlog Bloop):** Completed portability & security hardening polish: `make.py` `clean`/`distclean` `build.out` deque tail fix; Windows junction guard in `check_dir_chain` + `_validate_dir`; Windows `open_nofollow` `samestat` check; `printable()` hygiene across `_bob_manage`/`chat`/`_common`; `chat` `_drop_message` `mkdir`/`rmdir` race retries; `test_chat_leader_election.py` 9/9 live on Windows (skips dropped 33 → 25); hermetic `PYTHONPATH` in `conftest.py` & subprocess tests. Verified green (**464 passed, 0 failed, 25 skipped, 460 subtests**) and Switch `No blocking findings` (`bobp make security-scan` PASS). (*Owner: Neo / Trin / Switch*)
- [ ] **LIVE-V1 — Owner Pre-Push / Pre-Release Spot-Check (2026-12-18):** Run live **V-1** (Gemini CLI `/memory show` after interactive Google OAuth sign-in) before pushing or releasing `0.7.0`. *(Note: **V-2** Claude Code `2.1.352` PASSED LIVE with exact 1x deduplicated load, Principle 11 verbatim with `--tools ""`, closing **OD-2**.)* (*Owner: Owner / Trin — tracking | Source: `docs/sprints/UAT_PLAN_SPRINT8.md` UAT-9*)
