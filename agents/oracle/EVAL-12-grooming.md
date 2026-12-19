# EVAL-12 documentation grooming — 2026-12-19

## Final independent reconciliation after EVAL-11 p2

This final section supersedes current-status language in both historical checkpoints
below; their failed evidence and owner requests remain preserved as history.
Reviewed Tank's p2 result, retained test command/returncode and manifest audit,
SDLC sections 4/5/9/10, benchmark guide and shared board constraints.
Windows source-copy conformance PASS: 666 passed/37 skipped/464 subtests;
package regression 1 passed. Tank records all sixteen actual provider/assertion/report
cases, 30,534 protected entries, Smith134/36 and 211 source inputs unchanged.
These counts are retained evidence, not a new Oracle test run or model measurement.

Independent rubric SDLC: TRUE PASS; WHOLE PASS; CLEAN PASS for documented supported
Windows source-copy scope; CLASS PASS; CHECK PASS; GAPS PASS. Sections 1–10 describe
the current tools, ordered setup, change owners and executable inspections. Section 4
records the new pass separately from failed attempts, and sections 5/9 retain Linux
EPERM, prerequisite commands, incomplete containment and security coverage gaps.
This documentation verdict does not clear Linux acceptance or authorize full close.

Grooming: ACCURACY PASS; USABILITY PASS; CONSISTENCY PASS for reconciled owned docs
and current SDLC disposition; SYNC PASS. Updated README's missed pending SEC-025
sentence, PROJECT and BENCHMARK's stale Windows status and the guide's Linux
selection to match Tank's inclusion of sec025_live. Existing LESSON remains accurate.

Tank-only optional footer replacement: replace `Oracle final rubric pending.` with
`Oracle EVAL-12 independent SDLC documentation rubric PASS for supported Windows
source-copy scope; Linux acceptance and security coverage gaps remain open.`
No SDLC edit was made. Mouse should reconcile stale board summaries; no task.md edit.

Final verification: `uv run bobp diff .` exit 0 with no drift. Read-only local
Markdown target, trailing-whitespace and live-rubric checks PASS across README,
PROJECT, BENCHMARK, LESSONS, this report and Oracle state. Retained p2 test output
confirms 666 passed/37 skipped/464 subtests in 271.92s; command metadata confirms
copy cwd and exit 0. No suite, build, probe or Make command was rerun.

EVAL-14 retrospective: late status reconciliation left contradictory pending labels
after code closure, while retained failed attempts helped diagnose distinct issues.
Recommend a single dated current checkpoint linking immutable historical evidence,
explicit separate executor/child/eligibility states, and early clean-copy path-budget
and hermetic-fixture checks. Keep first-run runtime freeze decisions linked at the
CLI guide. Route recommendations to Cypher; no new scope or architecture decision.

## Historical reconciliation after Smith EVAL-13 finding 1

This section supersedes pending SEC-025 and EVAL-10 status in the historical
checkpoint below. Oracle reconciled `docs/BENCHMARK.md`, `docs/LESSONS.md` and
`agents/PROJECT.md` against Trin's round-2 recheck, Switch's final EVAL-9 review,
Morpheus's EVAL-10 review and accepted EVAL-ADR-6. SEC-025 is code-closed;
supported Windows/offline architecture is approved, with installed runtimes
frozen before first execution, revalidated and included in cohorts. Historical
failed evidence is preserved. Genuine Linux correctness/containment remains
EPERM-blocked; repository security coverage gaps and Windows clean-copy
conformance remain outstanding. No phase/sprint close or paid evidence claimed.

LESSON self-check after reconciliation: WHEN/WHAT/RULE/CAUSE/PLACE PASS.
Independent Smith confirmation remains required. Edited-document ACCURACY and
USABILITY PASS; cross-document CONSISTENCY remains conditional on owner edits;
SDLC conformance is not cleared.

Read-only validation: `uv run --no-sync bobp diff .` exited 0 with no drift;
scoped tracked `git diff --check` exited 0. A five-document read-only check
covered BENCHMARK, LESSONS, PROJECT, this report and Oracle state (including
untracked files): no trailing whitespace, missing local Markdown targets or
live rubric blocks. The linked EVAL-ADR-6 heading exists. No tests or Make ran.

### Exact owner corrections for the conductor

Oracle did not edit Tank's SDLC or Trin's UAT plan. At this read-only checkpoint:

- **Tank, `docs/SDLC.md` section 4:** replace "Morpheus's EVAL-10 disposition of
  that timing variance remains pending." with "Morpheus EVAL-10 approves the
  supported Windows/offline code architecture; EVAL-ADR-6 accepts the two-stage
  freeze, with installed runtimes captured before first execution, revalidated
  at live boundaries and included in cohorts. Genuine Linux acceptance and
  Windows clean-copy conformance remain outstanding." Link
  `sprints/ARCH_EVAL_ENHANCEMENTS.md#eval-adr-6-freeze-installed-runtimes-at-first-run`
  and `../agents/morpheus/EVAL-10-review.md`.
- **Tank, section 10 last-conformance-attempt footer:** replace "architecture
  disposition and genuine Linux acceptance remain pending" with "supported
  Windows/offline architecture is approved under EVAL-10/EVAL-ADR-6; genuine
  Linux acceptance and fresh Windows clean-copy conformance remain pending".
  Preserve the dated failed attempt and later-gates-unexecuted evidence. The
  evolving Windows clean correction/held-log wording in section 9 remains Tank's
  responsibility; this documentation pass does not certify EVAL-C or EVAL-11.
- **Trin, UAT plan Open issues:** replace the pending-freeze/checker-review
  sentences with "Morpheus EVAL-10 approves supported Windows/offline architecture
  and accepts first-run runtime freezing under EVAL-ADR-6. SEC-025's code correction
  is independently closed after round-2 QA and Switch review; actual Linux checker
  identity, correctness and containment remain unverified after EPERM. Windows
  clean-copy conformance and remaining UX/full-phase gates are outstanding."
  Keep actual Linux proof unavailable and paid model/revision selection with owner.
- **Trin, UAT-5:** replace `max(0,100−20H−5M−L)` with
  `max(0,100−20H−5M)` to match the delivered high/medium scanner contract and guide.

## Historical initial grooming checkpoint (preserved)

Oracle completed the independent documentation increment authorized by Mouse
while Neo owns the Make/test slot. This is a conditional documentation handoff,
not Phase 2 acceptance, sprint close or launch.

## Delivered documentation

- `README.md`: visible supported Windows/offline versus blocked Linux checkpoint.
- `agents/PROJECT.md`: benchmark/local runtime commands, guide link and known traps.
- `docs/BENCHMARK.md`: preserved existing CLI/accounting/provenance material;
  added project-local provisioning, current independent evidence, pending SEC-025
  correction review, first-run freeze variance, exact narrow SAST scoring and
  raw-axis interpretation, Linux prerequisites/commands and uncovered containment.
- `docs/LESSONS.md`: template-shaped lesson separating runner integration,
  complete available provenance and genuine executed correctness.

Source review: CLI action registration in `bobp/tools/persona_eval.py`; Make
targets at `Makefile:179`; scanner `bobp/tools/persona_eval_sast.py`; runtime
configuration and inventory in `bobp/tools/persona_eval_correctness.py`; report
axes/rankings in `bobp/tools/persona_eval_workspace.py`; protected Linux tests in
`tests/test_persona_eval_benchmark.py` and `tests/test_benchmark_completion.py`;
identity tests in `tests/test_benchmark_runtime_identity.py` and
`tests/test_benchmark_sec025_review.py`. Existing source is under active correction;
documented correction status is deliberately pending independent verdict.

Evidence boundaries come from `agents/trin/EVAL-8-review.md`,
`agents/trin/EVAL-8-sec025-review.md`, `agents/tank/eval-linux-probe.md`, the active
board and `docs/sprints/UAT_PLAN_EVAL_ENHANCEMENTS.md`. No offline fixture is
represented as provider billing or model quality; no Windows candidate execution,
genuine Linux pass, paid run, superiority or complete acceptance is claimed.

## Verification performed

- `uv run bobp diff .`: exit 0, `Diffing BobProtocol template vs .` / `Done.` with
  no drift listed. No template/installed mirror changes were needed or made.
- `git diff --check -- README.md agents/PROJECT.md docs/LESSONS.md docs/BENCHMARK.md`:
  exit 0, no whitespace findings for tracked changes. BENCHMARK is pre-existing
  untracked work, preserved and extended; it is not included in ordinary git diff.
- Read-only local Markdown target check across the four documents: no missing
  local links. No live rubric blocks in those documents.
- Compared documented actions, scenarios, Make variables, SAST weights,
  candidate runtime paths and selected pytest names with source. Commands were
  reviewed, not executed; no Make, tests, installs, candidate/model/API calls,
  build, global changes, commits, pushes, releases or archive/reset operation.

LESSON self-check: WHEN/WHAT/RULE/CAUSE/PLACE PASS. The lesson distinguishes the
observed namespace denial from its undetermined kernel/container-policy cause.

## SDLC rubric review and owner handoff

Reviewed `docs/SDLC.md` against `agents/templates/_template_SDLC.md`. Tank owns
all SDLC edits; Oracle changed none. At this checkpoint:

| Criterion | Result | Evidence / smallest correction |
|---|---|---|
| TRUE | FAIL pending Tank | Section 3 benchmark-eval says actions being implemented; section 4 heading and provider-invocation wording remain pending despite retained actual Promptfoo evidence. Label Phase 0 statements historical and describe current delivered actions. |
| WHOLE | PASS | All ten lifecycle sections exist with owners and boundaries. |
| CLEAN | Conditional | General setup and local runtime commands exist. Genuine Linux setup is unverified and the only local route is blocked. Preserve exact checker prerequisites and selections from BENCHMARK; do not claim fresh Linux success or that package installation resolves EPERM. |
| CLASS | PASS | Routine/mechanism/release/emergency approvals, gates and recording obligations named. |
| CHECK | PASS for procedure | Section 10 gives commands/inspections; EVAL clean-copy exception preserves the primary evidence. EVAL-11 execution verdict remains pending Tank. |
| GAPS | FAIL pending Tank | EPERM and Linux nonexecution recorded, but current benchmark evidence and pending SEC-025 availability/traversal review need reconciliation with stale Phase 0 wording. Retain first-run freeze disposition and missing containment proof. |

Sent these gaps to the conductor via `bobp chat` at 01:01:46 for Tank EVAL-11.
Overall SDLC rubric is **not cleared** by Oracle. Grooming gate:
**ACCURACY PASS (edited documents, dated evidence); USABILITY PASS (commands and
limits); CONSISTENCY CONDITIONAL (Tank SDLC reconciliation); SYNC PASS**.

## Remaining role boundaries

The conductor should obtain Tank's revised SDLC/conformance evidence and route
any material guide changes back to Oracle for a bounded review. Trin/Switch own
SEC-025 acceptance and actual Linux checker/containment proof; Morpheus owns the
first-run runtime freeze variance. Smith EVAL-13 follows code-review disposition.
No claim that current checker selections exhaust UAT-9: host sentinel/protected
expectation access, network denial, output bound and descendant cleanup require
real evidence. EVAL-16 remains a separately assigned checkpoint report; no chat
archive or reset was performed here. Task-board changes remain Mouse-owned.
