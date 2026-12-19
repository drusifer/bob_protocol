<!--
Sprint task board template. Owned by Mouse — see .agents/skills/sm/SKILL.md and the sprint skill.
Instantiated as root `task.md` (the single source of truth for sprint execution).
Remove this note and the check block when creating a real artifact; checks belong to templates.
Morpheus reviews this at Step 3a using the PLAN rubric.
-->
# Sprint TODO[N] Task Board: TODO[Short Title]

*   **Goal**: TODO[Two sentences summarizing the primary sprint delivery]
*   **Tier**: TODO[Tier 1 (Major) | Tier 2 (Minor/Fast-track)]
*   **Total Points** (optional): TODO[sum or omit]
*   **Branch**: `sprint-TODO[N]`
*   **Status**: Planning — awaiting Morpheus Step 3a Review

---

## Stage 0: SDLC Gate (Blocker)

- [ ] **Task 0.1:** Verify `docs/SDLC.md` exists and is current. (*Owner: Mouse | Level: L1 | Trace: N/A — sprint gate | Verification: `test -f docs/SDLC.md`*)

---

## Sprint Execution Phases

### Handoff loop metadata

Unfinished scaffold fields use reserved `TODO[...]` markers. Replace these before assignment. Validation recognizes these explicit markers; legitimate JSON, HTML, and f-string literals remain valid task content.

Before handoff, replace all scaffold placeholders and select the appropriate level (example levels are illustrative). Every selected task must have a unique exact checkbox ID, a nonempty concrete description, and exactly one metadata block with exactly one nonempty `Owner`, `Level`, `Trace`, and `Verification` field each. Owner must name a supported persona matching the handoff recipient. Level must be L1, L2, L3, or L4; an explanatory suffix is allowed. Unresolved required-field placeholders fail validation. `bobp handoff` checks selected tasks only, including their loop consistency, and reports the task and invalid field on stderr with no stdout on failure. These structural checks do not replace the PLAN review rubric.

Mouse maintains exactly one fenced `bobp-handoff` JSON object on this board. Each task selected by `bobp handoff` must have an exact-ID entry. Metadata records workflow position, not a second scope definition: keep `output` concise and retain acceptance criteria in the task and shared phase text. Update metadata when the workflow changes; never infer a stage from persona identity.

```bobp-handoff
{
  "version": 1,
  "loops": {"PHASE-1": {"kind": "impl"}},
  "tasks": {
    "Task 1.1": {"loop": "PHASE-1", "step": "1 - implementation", "output": "Implementation and test evidence", "next": "Task 1.2 QA"},
    "Task 0.1": {"loop": null, "step": "standalone", "output": "SDLC verification result", "next": null}
  }
}
```

Replace examples and add entries for every task before handing it off. `loops` maps loop IDs to `kind`, a safe installed skill identifier such as `impl` or `fix`. Each `tasks` entry requires `loop` (declared ID or null), nonempty `step` and `output`, and `next` (nonempty next-gate text or null). Standalone tasks explicitly use null loop and `step: "standalone"`. No duplicate JSON keys or metadata fences are allowed. Missing or invalid metadata blocks generation. The brief includes the full installed skill for each selected loop kind; standalone work needs no loop skill. The next gate names a return/handoff boundary, not permission to execute it.

### Task complexity levels

Assign every executable task one level during planning. The level describes the task's complexity
and scope, not urgency, duration, importance, or the owner's seniority. A persona may work at any
level; select the smallest level supported by the evidence. Levels guide execution depth, and higher
levels do not mean better performance.

| Level | Observable task characteristics | Expected execution shape |
|---|---|---|
| **L1 — bounded** | One clear deliverable; known pattern; one component or artifact; no unresolved dependency or design choice. | Complete the deliverable directly; make the smallest relevant check; report the result. |
| **L2 — multi-step** | Several connected steps or files within one bounded area; acceptance is clear; established patterns apply; limited dependencies. | Sequence the steps; verify the stated acceptance; mention any material assumption or dependency. |
| **L3 — cross-boundary** | Multiple components/personas, an external interface, meaningful ambiguity, or a consequential trade-off. | Resolve or record the boundary/trade-off; coordinate required owners; verify integration and relevant failure cases. |
| **L4 — systemic** | Broad or high-impact change spanning subsystems/teams, substantial uncertainty, migration, or difficult-to-reverse consequences. | Stage decisions and delivery; identify affected stakeholders and risks; define rollback/mitigation and evidence at each gate. |

Use the lowest level whose characteristics cover the task. If a task has separable parts at different
levels, split it. Do not inflate a level because a task is important or estimate its level from time.

<!-- Phase 0 is REQUIRED if Morpheus flagged a build-environment change (new language, package manager,
     dependency mechanism, or runtime change). Otherwise omit Phase 0. -->
### Phase 0: Build Environment (Conditional)
- [ ] **Task 0.2:** Bootstrap build environment & update `docs/SDLC.md`. (*Owner: Tank | Level: L2 | Trace: TODO[story/ADR or N/A — enabling work] | Verification: `bobp make install && bobp make test`*)

### Phase 1: TODO[First Vertical Slice / Component]
*Phase goal: TODO[One sentence on what this phase delivers]*
- [ ] **Task 1.1:** TODO[Write tests & implement core interface/logic]. (*Owner: Neo | Level: L2 | Trace: TODO[STORY-ID / ADR-ID] | Verification: `bobp make test`*)
- [ ] **Task 1.2:** TODO[Run UAT & verify phase acceptance criteria]. (*Owner: Trin | Level: L2 | Trace: TODO[STORY-ID / acceptance criterion] | Verification: UAT scenario verdict and evidence in `agents/CHAT.md`*)
- [ ] **Task 1.3:** TODO[Security review of the phase diff against the design threat model]. (*Owner: Switch | Level: L2 | Trace: TODO[STORY-ID / finding ID or N/A — quick pass] | Verification: `security gate (phase 1): ...` verdict line in `agents/CHAT.md`*)
- [ ] **Task 1.4:** TODO[Code review & architectural compliance check]. (*Owner: Morpheus | Level: L2 | Trace: TODO[STORY-ID / ADR-ID] | Verification: review checklist/result recorded in CHAT.md*)

### Phase 2: TODO[Second Vertical Slice / Integration]
*Phase goal: TODO[One sentence on what this phase delivers]*
- [ ] **Task 2.1:** TODO[Implementation task]. (*Owner: Neo | Level: L2 | Trace: TODO[STORY-ID / ADR-ID] | Verification: `TODO[exact verification command]`*)
- [ ] **Task 2.2:** TODO[UAT verification]. (*Owner: Trin | Level: L2 | Trace: TODO[STORY-ID / acceptance criterion] | Verification: UAT scenario verdict and evidence in `agents/CHAT.md`*)
- [ ] **Task 2.3:** TODO[Security review of the phase diff against the design threat model]. (*Owner: Switch | Level: L2 | Trace: TODO[STORY-ID / finding ID or N/A — quick pass] | Verification: `security gate (phase 2): ...` verdict line in `agents/CHAT.md`*)
- [ ] **Task 2.4:** TODO[Review & handoff]. (*Owner: Morpheus | Level: L2 | Trace: TODO[STORY-ID / ADR-ID] | Verification: review checklist/result recorded in CHAT.md*)

---

## Stage 3: Sprint Closeout

- [ ] **Task C.1:** SDLC conformance check. (*Owner: Tank | Level: L2 | Trace: N/A — closeout | Verification: `bobp make distclean && bobp make install && bobp make test`*)
- [ ] **Task C.2:** Document grooming, lesson archiving, and chat report. (*Owner: Oracle | Level: L2 | Trace: N/A — closeout | Verification: `bobp chat-report --moniker SPRINT_TODO[N] --summary "TODO[few-sentence sprint summary]"`*)
- [ ] **Task C.3:** End-to-end user usability testing & lesson review. (*Owner: Smith | Level: L2 | Trace: TODO[STORY-ID / acceptance criterion] | Verification: Smith acceptance verdict and evidence recorded in `agents/CHAT.md`*)
- [ ] **Task C.4:** Sprint retrospective & backlog grooming. (*Owner: TODO[one accountable owner] | Level: L2 | Trace: N/A — closeout | Verification: Retros posted in CHAT.md*)
- [ ] **Task C.5:** Sprint launch & release announcement. (*Owner: Cypher | Level: L2 | Trace: N/A — release decision | Verification: Cypher launch decision and announcement recorded in `agents/CHAT.md`*)

---

## Active Work / Bloobs (Outside Sprint Phases)

<!-- Lightweight multi-persona tasks (*fix, *impl, *refactor, *deploy) registered by Mouse via `*sm add` and updated via `*sm update` so briefs and CHAT.md handoffs cite stable Task IDs instead of redefining scope. -->
- [ ] **FIX-1:** TODO[Concise scope, file boundaries, and guardrails]. (*Owner: TODO[Persona] | Level: L1 | Trace: TODO[user request / defect] | Verification: `TODO[exact command or check]`*)

<!-- RUBRIC-START -->
## Check — PLAN

- [ ] **PASS** — `SIZE` (Are tasks partitioned into small, bounded phases?): Every phase contains 1–3 tasks; each task represents a focused, incremental increment.
- [ ] **PASS** — `GATE` (Are environmental bookends and conformance checks scheduled?): Phase 0 is assigned to Tank if Morpheus flagged build-env changes; sprint ends with Tank's `*devops sdlc-check` task.
- [ ] **PASS** — `VERIF` (Does every task specify an observable verification command?): Each task specifies an exact command (e.g. `bobp make test`, `via query ...`) or concrete inspection step.
- [ ] **PASS** — `ALIGN` (Do tasks implement the approved stories and architecture without creep?): Each implementation task names its parent story/decision; enabling and closeout work states why it has no story link.
- [ ] **PASS** — `OWNER` (Is every task assigned to the correct specialist persona?): Every task names one accountable owner, and the owner is responsible for the stated deliverable.
- [ ] **PASS** — `LEVEL` (Does each task have a justified complexity level?): Every executable task states L1–L4; its listed scope/dependencies/uncertainty match the level definition, and separable differently leveled work is split.
- [ ] **FAIL** — Any required PASS condition is unmet or unsupported; cite the missing evidence and smallest correction.
<!-- RUBRIC-END -->
