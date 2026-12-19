# Agent State

## Context
PACK 2026-12-19 (latest; supersedes all older notes below):
- User decision: the Python floor is now >=3.15,<4 (latest Python required). Per CHAT, Tank applied it (build and security-scan PASS, release.yml 3.12 to 3.15, full tests not run) and Neo removed the junction fallback and version shims (207 targeted pass, 4 skips). Handed off to Switch (`*sec` SEC-026 and release.yml) and Trin (`*qa test` after Neo); no verdict seen yet. Leftover 3.10/3.11 bits remain in tests (per Tank). Mouse did not verify these changes.
- Impact on board: SEC-026 is satisfied by os.path.isjunction alone; JUNC-1 (is_symlink-only guards) and SEC-028 remain open. Re-check JUNC-1 line numbers before assigning.
- Uncommitted: task-folders work plus Python-floor changes; Mouse's paths are task.md, agents/tasks/, agents/PROJECT.md, agents/mouse/state.md, docs/sprints/TASK_EVAL_FINAL.md. Run git status; preserve everything.

Older: Pack inventory 2026-12-19: shared workspace remains intentionally uncommitted. Preserve these observed paths; ignored build experiments/failures are additional protected evidence. No ownership transfer or cleanup permission:

```text
 M Makefile
 M README.md
 M agents/CHAT.diagram.md
 M agents/CHAT.md
 M agents/PROJECT.md
 M agents/bob/state.md
 M agents/cypher/state.md
 M agents/morpheus/state.md
 M agents/mouse/sprint_log.md
 M agents/mouse/state.md
 M agents/neo/state.md
 M agents/oracle/state.md
 M agents/smith/state.md
 M agents/switch/state.md
 M agents/tank/state.md
 M agents/trin/state.md
 M bobp/tools/make.py
 M bobp/tools/persona_eval.py
 M bobp/tools/persona_eval_assets/package-lock.json
 M bobp/tools/persona_eval_workspace.py
 M docs/LESSONS.md
 M docs/SDLC.md
 M task.md
?? agents/chat_archive/CHAT_EVAL_ENHANCEMENTS.diagram.md
?? agents/chat_archive/CHAT_EVAL_ENHANCEMENTS.md
?? agents/cypher/EVAL-15-disposition.md
?? agents/morpheus/EVAL-10-review.md
?? agents/morpheus/EVAL-A1R-review.md
?? agents/morpheus/EVAL-CR-review.md
?? agents/morpheus/EVAL-TR-review.md
?? agents/mouse/EVAL-14-gate-checklist.md
?? agents/mouse/EVAL-14-retro-preparation.md
?? agents/mouse/EVAL-14-retrospective.md
?? agents/neo/eval-a1f-result.md
?? agents/neo/eval-core.md
?? agents/neo/eval-integration.md
?? agents/neo/eval-sec025-round2.md
?? agents/neo/eval-sec025.md
?? agents/neo/eval-t-result.md
?? agents/neo/eval-w-result.md
?? agents/oracle/EVAL-12-grooming.md
?? agents/oracle/EVAL-16-checkpoint.md
?? agents/oracle/EVAL-16-preservation.json
?? agents/oracle/EVAL-16-summary.md
?? agents/oracle/eval-expected-behavior.md
?? agents/smith/EVAL-13-review.md
?? agents/switch/findings/2026-12-19-eval-checker-runtime-identity.md
?? agents/switch/findings/2026-12-19-eval-correctness-channel.md
?? agents/switch/reviews/2026-12-18-eval-design.md
?? agents/switch/reviews/2026-12-18-eval-promptfoo-design.md
?? agents/switch/reviews/2026-12-19-eval-a1-executor.md
?? agents/switch/reviews/2026-12-19-eval-clean-mechanism.md
?? agents/switch/reviews/2026-12-19-eval-phase1.md
?? agents/switch/reviews/2026-12-19-eval-phase2.md
?? agents/switch/reviews/2026-12-19-eval-t-fixture.md
?? agents/tank/eval-c-final-result.md
?? agents/tank/eval-c-result.md
?? agents/tank/eval-conformance-final-result.md
?? agents/tank/eval-conformance-p2-result.md
?? agents/tank/eval-conformance-postfixture-result.md
?? agents/tank/eval-conformance-prep.md
?? agents/tank/eval-conformance-result.md
?? agents/tank/eval-linux-probe.md
?? agents/tank/eval_conformance_snapshot.py
?? agents/trin/EVAL-4-review.md
?? agents/trin/EVAL-8-review.md
?? agents/trin/EVAL-8-sec025-review.md
?? agents/trin/EVAL-A1-review.md
?? agents/trin/EVAL-A1Q-review.md
?? agents/trin/EVAL-CQ-review.md
?? agents/trin/EVAL-TQ-review.md
?? bobp/tools/persona_eval_assets/benchmark_assertion.py
?? bobp/tools/persona_eval_assets/benchmark_cases.json
?? bobp/tools/persona_eval_assets/benchmark_driver.py
?? bobp/tools/persona_eval_assets/workflow_provider.py
?? bobp/tools/persona_eval_benchmark.py
?? bobp/tools/persona_eval_correctness.py
?? bobp/tools/persona_eval_execution.py
?? bobp/tools/persona_eval_sast.py
?? bobp/tools/persona_eval_workflow.py
?? docs/BENCHMARK.md
?? docs/sprints/ARCH_EVAL_ENHANCEMENTS.md
?? docs/sprints/TASK_EVAL_CHECKPOINT.md
?? docs/sprints/TASK_EVAL_CHECKPOINT_PRE_ORACLE.md
?? docs/sprints/TASK_PRE_EVAL_ENHANCEMENTS.md
?? docs/sprints/UAT_PLAN_EVAL_ENHANCEMENTS.md
?? docs/sprints/USER_STORIES_EVAL_ENHANCEMENTS.md
?? tests/fixtures/
?? tests/test_benchmark_a1_review.py
?? tests/test_benchmark_completion.py
?? tests/test_benchmark_distribution.py
?? tests/test_benchmark_integration.py
?? tests/test_benchmark_record_validation.py
?? tests/test_benchmark_runtime_identity.py
?? tests/test_benchmark_sec025_live.py
?? tests/test_benchmark_sec025_review.py
?? tests/test_benchmark_uat.py
?? tests/test_benchmark_workflow.py
?? tests/test_make_capture.py
?? tests/test_persona_eval_benchmark.py
?? tools/check_windows_clean.py
?? tools/eval_runtime.py
```

- Packed 2026-12-18 as Mouse. Root task.md is the single board; Mouse owns updates. HANDOFF-1..6 and INIT-1..6 are complete.
- Conductor reports commits 767fa9b and ba59b6d pushed to origin/main; clean before pack. Observed during parallel pack: agents/CHAT.diagram.md, agents/CHAT.md, agents/bob/state.md and agents/neo/state.md modified. This checkpoint adds Mouse state changes; preserve all pack artifacts.
- Handoff uses packaged full-source template and exact selected tasks with one bobp-handoff JSON fence: version 1, loops map, tasks map fields loop/step/output/next. Validation checks selected IDs and Owner/Level/Trace/Verification; TODO[...] is the explicit scaffold marker, literal JSON/HTML allowed, deep JSON fails cleanly.
- bobp init renders conductor/Bob initialization; bobp init <persona> renders persona-only entry. Shared source loader with handoff; no task board required. Full rules/role/state/project/optional SDLC and recent CHAT embedded. No dispatcher, writes, recursive initialization or tests on startup.
- Canonical templates live under bobp/templates; sync installed mirrors with uv run bobp update . and verify uv run bobp diff . Generated init/handoff stdout is consumed in full; already embedded sources satisfy loading.
- Sprint 8 archived at docs/sprints/TASK_SPRINT8.md. Deferred EVAL-E2E and LIVE-V1 Gemini OAuth remain historical backlog; do not reopen without user direction.

## Current Task
Task folders 3.1 complete (100%), 2026-12-19: board migrated to folder mode. `task.md` is the index (`sprint: null`); old board archived byte-identical at docs/sprints/TASK_EVAL_FINAL.md (sha256 19e2f74d...). agents/tasks/backlog/ holds EVAL-8, EVAL-9, EVAL-L, EVAL-E2E, LIVE-V1, SDLC-1 (Tank), SDLC-2 (Neo, after SDLC-1), JUNC-1 (Neo), SEC-028 (Neo, added after), UX-1 (Neo, Smith findings 2-5), STATE-1 (Bob, alongside SDLC-1), none started. Smith approved 3.2; finding 1 fixed (archive link removed from backlog/phase.md). Only EVAL-8/9/L carry handoff fences. `bobp tasks` exit 0; `bobp handoff tank EVAL-L` exit 0. agents/PROJECT.md updated. No commits. Task status now lives in task files, not task.md; older notes below about task.md are historical. Mouse status: Completed; no active work.

Historical: Final feasible checkpoint 2026-12-19: EVAL-14 complete with all seven required role retros, final checklist and docs/sprints/TASK_EVAL_CHECKPOINT.md. Oracle EVAL-12 final independent SDLC/grooming PASS; Tank EVAL-11 Windows source-copy PASS (666p/37skip/464sub;16 actual Promptfoo; build/package1pass;30534 protected entries unchanged); Smith13 scoped APPROVED. EVAL-7 delivered/reviewed and EVAL-10 scoped review complete. EVAL-8/9/L remain open for genuine Linux acceptance/coverage; EVAL-15 disposition complete (agents/cypher/EVAL-15-disposition.md): supported Windows/offline accepted, full acceptance HOLD. EVAL-16 checkpoint complete (agents/oracle/EVAL-16-checkpoint.md), 405 messages preserved and 106 selected hashes unchanged at generation. Mouse coordination/pack 100% complete; no active work. Full acceptance HOLD. Older notes below are historical and superseded, not current dispatches. No tests/Make/source edits performed by Mouse. Post-report authorized board/checklist/state reconciliation changes are later than Oracle's preservation manifest; do not reinterpret those historical hashes as current-file checks.
Latest EVAL-14 preparation: EVAL-11 marked supported Windows/source clean-copy PASS (Tank eval-conformance-p2-result.md):666p37skip464sub/16actualPromptfoo/build/package1pass/30534 protected unchanged. Oracle final12+retro active T3suffix62c73d4d; final14 still pending. Gate checklist EVAL-14-gate-checklist.md and docs/sprints/TASK_EVAL_CHECKPOINT_PRE_ORACLE.md prepared as nonfinal checkpoint. Linux cases/prereqs/evidence linked explicitly; BLOCKED, no full closure. No tests/source edits by Mouse.
Current authoritative update: EVAL-11 path-budget correction registered within Tank task: shorter absent NEW guarded basename (e.g. eval-conformance-p2), conservative downstream worker template/suffix preflight; no source/tests/guards weakened. Postfixture clean/install PASS, Git fixture PASS,650p16fail37skip464sub (all16 Promptfoo ENAMETOOLONG248/249); build unexecuted. Distinct first correction, failedcopy/evidence20800/Smith134+36/211 preserved. Six retro posts present (Mouse/Neo/Trin/Morpheus/Smith/Cypher), Oracle retro/finalgroom pending; no final14. Linux blocked; no tests/Make by Mouse.
Current authoritative EVAL-14 preparation (50%): full generated brief consumed; T/TQ/TS/TR verified complete, machine15/16 outputs corrected to disposition/checkpoint. Tank11 copy suffix010406a5-0060-4eb8-9fdf-9a79f6ac042a owns Make. Retro evidence prepared in EVAL-14-retro-preparation.md; six required domain posts missing (Neo/Trin/Morpheus/Oracle/Cypher/Smith); Mouse own coordination post prepared. Wait conformance/finalOracle12 before final14. Linux BLOCKED, no full close. Older entries below historical only.
Latest conformance: fresh11 clean/install PASS, full665p/1fail/37skip/464sub including11actualPromptfoo; distinct Git test fixture parent-history assumption fails. Registered EVAL-T Neo (next Make), TQ Trin, TS Switch, TR Morpheus then fresh11 NEW copy. Fixture-local Git only, no skip/root history/product widening. Preserve445-file copy/logs4077entries/Smith134+36/211inputs. Linux/SAST unchanged; no full close.
Latest EVAL-13: APPROVED supported Windows/offline after new affected probe (15 calls, provider/assertion/report, child100, null quality, Windows unsupported, synthetic excluded). Replay36 new files stable, original134 unchanged; historical cause UNKNOWN. Scoped13 done. Tank11 final NEW guarded copy dispatched owns Make. Remaining Oracle12 final SDLC rubric, Mouse14 retro, Cypher15 disposition only, Oracle16 checkpoint. Linux BLOCKED/full closure pending.
Latest verified A1 status: F/Q/S/R complete, Q PASS/S no blockers/R scoped APPROVE; 12 source hashes match, 134 files unchanged. Smith13 affected missing-scan probe dispatched in NEW experiment owns Make, then Tank11 NEW guarded copy. Historical cause UNKNOWN, failure retained. Linux acceptance blocked, no full close; scope unchanged. Prior delivery notes historical.
Latest A1F delivery: 35 focused passes/full652p51skip464sub; fresh actual missing-scan provider/assertion/report exit100; 134 files unchanged, package passed. Await A1Q/S/R independent reviews. Corrected erroneous checkbox leading plus characters for A1Q/S/R; no scope change.
Latest A1: triage complete; deterministic mutable-output disappearance race reproduced (1 red), exact historical discarded exception unknown. Wrapper default1 was not verified child exit. A1F Neo registered owns Make; A1Q Trin then A1S Switch/A1R Morpheus, then Smith13 affected probe and fresh11 snapshot. Narrow safe diagnostics/race fix only, preserve immutable checks and 134 Smith files/failures. Linux remains blocked; no full close. IDs ready.
Latest blocker: Smith13 13 CLI probes/replay 134 files unchanged, LESSON PASS; A1 missing-scan Promptfoo exit1/no promptfoo.json blocks full supported UAT despite correct null quality and retained provider/assertion evidence. EVAL-A1 registered Trin bounded evidence triage, targeted Make only if warranted, no unchanged retry. Hold fresh11 final snapshot until code-stability disposition. Neo correction only if warranted/registered. Linux acceptance separately blocked. Earlier Make ownership/status notes are historical.
Latest verified clean status: C/W/CQ/CS/CR complete; CQ PASS, CS no blockers, CR scoped APPROVE in agents/morpheus/EVAL-CR-review.md. Smith13 active UAT owns Make; fresh EVAL-11 waits for release and must use NEW guarded copy. Failed copy/root evidence preserved. Linux acceptance BLOCKED; no full close. Prior delivery notes below are historical.
Latest EVAL-W: delivered, not accepted; full 623p/51skip/464sub, disposable clean/distclean PASS, external-lock exit2, 2,184 protected files unchanged (agents/neo/eval-w-result.md). Tank EVAL-C helper capture/expected-success update dispatched, owns Make. Then combined CQ/CS/CR and fresh11. Smith actual UAT pending; Linux acceptance blocked. No accepted correction/full close implied.
Latest clean status: EVAL-C delivered 9 regression passes, 2,171 protected files unchanged; wrapper open build/build.out remains distinct blocker. EVAL-W Neo registered, next Make slot assigned; no root cleanup. Combined C/W EVAL-CQ (including Oracle UAT status/formula edits), CS, CR then fresh EVAL-11. Smith actual UAT can run after Neo releases slot independently of conformance. All failed evidence/copies preserved; Linux remains blocked.
Latest architecture status: Morpheus EVAL-10 APPROVE supported Windows/offline code/architecture; EVAL-ADR-6 accepts first-run runtime freeze. SEC-025 closed, no new blocking code finding. No whole-phase close. Smith EVAL-13 read-only preparation dispatched, actual probes pending slot; Tank EVAL-C retains Make. EVAL-C reviews/fresh EVAL-11 conformance and Linux acceptance remain open. Preserve independent acceptance boundaries.
Latest conformance status: EVAL-11 FAIL Windows RM_RF conditional-chain defect; root/evidence preserved. Registered first distinct tooling correction EVAL-C Tank (owns Make slot), then EVAL-CQ Trin, EVAL-CS Switch, EVAL-CR Morpheus, then fresh EVAL-11 new copy. No root clean/delete; validate absolute disposable paths within build, preserve failed snapshot/sentinels/logs. Independent docs/reviews continue, Linux acceptance stays BLOCKED. IDs/metadata ready for generated briefs.
Latest verified correction: Trin SEC-025 round 2 PASS both defects; 16 focused passes, full 606p/51skip/464sub and actual offline Promptfoo. Switch EVAL-9 final code/finding review dispatched. Tank EVAL-11 copy conformance owns Make slot; Oracle EVAL-12 docs conditionally delivered. Linux acceptance separately BLOCKED; no full close or whole-platform pass. Continue independent stages under authoritative exception; prior correction statuses below are historical.
Latest correction status: EVAL-8 SEC-025 recheck FAIL; EVAL-7 correction round 2 registered for unavailable-identity live dispatch/collection gates and silent mounted-inventory traversal errors. Three independent red regressions retained (3f/641 deselected). Neo owns next Make slot; Tank11 prepare-only until released. Then Trin recheck and Switch disposition. Linux EPERM remains separately blocked; prior acceptance is historical supported-scope evidence only. Ready for regenerated Neo EVAL-7 brief.
Authoritative latest disposition: continue feasible Windows/offline implementation, reviews, EVAL-11 conformance and EVAL-12 docs independently now. Trin owns Make slot; serialize tests. After code review, Smith13 supported-scope UAT/Mouse14 retro; Cypher15 acceptance-disposition only, Oracle16 checkpoint report. No full sprint close/launch/scope waiver. Linux acceptance BLOCKED by observed WSL Docker user-namespace EPERM; known-good/bad/crash/timeout/containment/checker identities unexecuted. Preserve exact evidence and ready-to-run commands/prerequisites. No globals/other-machine provisioning/sandbox weakening/unchanged probes.
Latest status: EVAL-9 Incomplete SEC-025 Medium; EVAL-7 must bind actual checker Python/bubblewrap identities to frozen runtime/cohort/checks, then EVAL-8 independent recheck and EVAL-9 re-review. EVAL-L registered Tank for reversible project-local container Linux validation via existing WSL/Docker; no host/global installs, privileged/security-disabled fallback, candidate credentials/network, or concurrent shared build wrappers. Provision independently; final validation after Neo correction. All prior evidence retained.
Latest verdict: EVAL-8 supported Windows/offline PASS, Linux executed-correctness acceptance BLOCKED (agents/trin/EVAL-8-review.md). Eight new checks including five actual Promptfoo scenarios passed; previous suite reused. EVAL-7 remains delivered, not fully accepted; EVAL-8 unchecked for Linux gap. EVAL-9 Switch dispatched. First-run runtime freeze and separate checker-runtime identity flagged for security/architecture disposition. Tank existing-local-Linux discovery is read-only, no installs/candidates. No blanket all-story completion.
Current phase: Phase 2 review. EVAL-7 delivered, not accepted; EVAL-8 fresh independent T3 Trin dispatched. No Phase 2 gate passed. Final suite 580p/45skip/464sub; comprehensive actual Promptfoo589p/34skip and final runtime portability smoke; wheel/sdist provider/assertion inclusion verified. Evidence agents/neo/eval-integration.md and docs/BENCHMARK.md. Linux execution unverified, synthetic Windows ineligible, repository SAST limitations and first-run runtime freeze variance retained for Morpheus. No scope change. Earlier entries below are historical.
Latest status: EVAL-3/4/5 complete; SEC-024 independently closed, Trin agreed-scope PASS and Switch No blocking findings. Focused 39 passed/8 Linux skips; full 534 passed/34 skipped/464 subtests. Unchanged passing scans reused. EVAL-6 dispatched Morpheus; Phase 2 not started. Linux execution and repository SAST limitations retained; arbitrary hostile introspection outside claim. Earlier entries below are historical evidence.
Current override: EVAL-3 correction 1 complete and EVAL-4 independent core PASS. Focused 34 passed/6 Linux skips; full 529 passed/32 skipped/464 subtests. Actual Linux execution remains unverified; no Windows host candidate execution or blanket adversarial-proof claim. EVAL-5 dispatched Switch; EVAL-6 remains gated. Earlier failure/delivery notes below are historical. No scope changes.
EVAL-3 delivered: focused 25 passed/4 Linux skips; full 520 passed/30 skipped/464 subtests. EVAL-4 dispatched Trin; Phase 1 remains awaiting independent EVAL-4/5/6 gates. No scope change.
Status: Phase 1 gates active; EVAL-3 delivered, EVAL-4 dispatched Trin. EVAL-0/EVAL-0R verified complete by Tank: clean npm ci retry, Promptfoo 0.126.0 version/help, Python provider/assertion bridge 1 passed/0 failed/0 errors. Evidence build/eval-briefs/EVAL-0-runtime-install-pass.out and EVAL-0-runtime-bridge-pass.out. EVAL-1/2 complete; generator non-consumption retained under strict list/nonmutation contract. No scope change.
- Authoritative integrated Promptfoo story/design and Switch design review approved. task.md holds EVAL-P and EVAL-0..16; historical board retained and archived at docs/sprints/TASK_PRE_EVAL_ENHANCEMENTS.md.
- Phase 0 Tank/Oracle/Trin precedes two bounded Neo increments, each with independent Trin/Switch/Morpheus gates; closeout Tank/Oracle/Smith/Mouse/Cypher/Oracle. No paid calls, commits, global changes or tests during planning.
- HANDOFF: 493 passed, 26 skipped, 462 subtests; Trin renewed PASS, Switch scans PASS/no blockers, Morpheus APPROVE, Smith 7 probes APPROVED.
- INIT: 501 passed, 26 skipped, 464 subtests; Trin functional PASS, Switch clear, Morpheus APPROVE, Smith 8 probes APPROVED; mirror/whitespace clean.
- Validation limits: TypeSafe behavior eval unavailable (key absent/no generated-init or handoff suite); Python/Jinja SAST unconfigured. No release/global install. Commits/push completed afterward per conductor update.
- EVAL-0 active; no correction loops reported. No tests/commit/push performed by Mouse.

## Next Steps
Latest: read recent agents/CHAT.md for Switch and Trin verdicts on the Python >=3.15 change, then run `uv run bobp tasks`. Await user direction on commit, SDLC-1 and STATE-1. 3.2 approved, no active assignment. Do not start any backlog item without user or conductor assignment; before assigning, add its `bobp-handoff` fence (SDLC-1/2, JUNC-1, EVAL-E2E, LIVE-V1 have none). Preserve uncommitted work.

Historical resume sequence (packed 2026-12-19):
1. Restore via /unpack, consume this state and recent agents/CHAT.md pointer; do not rerun startup tests or initiate agents from Mouse.
2. Read task.md current header, agents/mouse/EVAL-14-gate-checklist.md, agents/cypher/EVAL-15-disposition.md and agents/oracle/EVAL-16-checkpoint.md. Coordination tasks are complete; EVAL-L/8/9 alone remain open/BLOCKED. Full acceptance HOLD, no launch or scope waiver.
3. Preserve agents/chat_archive/CHAT_EVAL_ENHANCEMENTS.md and its diagram: all 405 prior messages retained. Do not rerun chat-report with EVAL_ENHANCEMENTS, force/combine or overwrite archive. Any future reporting requires a new assigned moniker. The refreshed TASK_EVAL_CHECKPOINT.md is post-report board reconciliation; original reporting hashes are point-in-time.
4. No automatic next execution. Await conductor/user authorization and changed Linux prerequisites. Exact cases, commands and dependencies are in EVAL-14-gate-checklist.md; observed namespace EPERM remains. Never repeat an unchanged probe or weaken isolation. No host/global installs, other-machine provisioning, paid calls, commits/push/releases or root cleanup.
5. If newly authorized work changes scope, Mouse updates canonical task.md before generated persona briefs; conductor dispatches independent Tank/Trin/Switch/Morpheus gates. No secondary assignments. Preserve all uncommitted files and ignored build evidence; no resets/staging/cleaning. Historical instructions below are superseded.
Latest priority: conductor regenerates Tank EVAL-11 brief for bounded path-budget correction; await new conformance evidence, Oracle retro/final EVAL-12 rubric, then finalize scoped EVAL-14 checkpoint only. Preserve all failed copies; no full-close claim.
Priority: obtain six role retro posts through conductor; await Tank11 current-copy evidence then Oracle12 final rubric. Reconcile only verified statuses, complete scoped retro/log/checkpoint archive after those inputs, then EVAL15 acceptance disposition and EVAL16 checkpoint report. Do not run tests, use Tank's Make slot or claim Linux/full closure. No nesting.
0. Await Tank EVAL-0 evidence; reconcile only verified completion, then Oracle EVAL-1 and Trin EVAL-2 via generated briefs. Execute listed dependencies in task.md; no historical-task reopening. EVAL-E2E deferral superseded by owner authorization. Preserve all history and pack edits.
1. Follow .agents/skills/unpack/SKILL.md on recovery; read recent agents/CHAT.md, agents/PROJECT.md, this state and task.md for newly authorized work.
2. Check git status --short; preserve concurrent persona state/chat checkpoints. Do not commit/push without authorization.
3. HANDOFF and INIT require no further implementation or unchanged tests. Await new work; register multi-persona tasks through Mouse, then use generated handoff briefs.
4. Preserve deferred backlog and validation limitations. Use /clear then /unpack, never /compact.
