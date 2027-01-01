---
name: planning-steps
description: Per-step commands, checklists and handoff posts for sprint Stage 1 (Steps 1 to 3a and the Smith and Switch design gates). Use when running or reviewing sprint planning.
---

## Stage 1: Sprint Planning (step detail)

### Step 1 — Cypher: Stories + Acceptance Criteria
```
Cypher *pm story <sprint>
```
- Write the stories from `agents/templates/_template_USER_STORIES.md` (delete its rubric block)
- Define user stories with clear acceptance criteria
- Scope the sprint: what's in, what's out
- Self-check against the template's STORIES rubric before handing off
- Hand off to Smith for user review gate

**Handoff:**
```bash
bobp chat "Stories ready for user review. @Smith *user review <sprint>" --persona Cypher --cmd "pm handoff" --to Smith
```

### Gate 1 — Smith: User Story Review
```
Smith *user review <stories>
```
- Evaluate stories against HCI principles and user value
- Apply the STORIES rubric and report its verdict line (`rubric STORIES: OUT=A TEST=S ...`); any Weak rejects, naming the criterion and the fix — see `agents/templates/ARTIFACTS.md`
- Must post explicit approve or reject

```bash
# Approve → proceed to Morpheus
bobp chat "*user approve. Stories approved. @Morpheus *lead arch sprint" --persona Smith --cmd "user approve" --to Morpheus

# Reject → back to Cypher
bobp chat "*user reject REASON: <reason> | FIX: <fix>. @Cypher revise stories." --persona Smith --cmd "user reject" --to Cypher
```

### Step 2 — Morpheus: Architecture
```
Morpheus *lead arch sprint
```
- Write the architecture from `agents/templates/_template_ARCH.md` (delete its rubric block)
- Self-check against the template's ARCH rubric before handing off
- **Build-environment check:** read `docs/SDLC.md`. If the design adds a language, a new
  third-party dependency mechanism, a different package manager, a runtime version change, or a
  new standard make target, say so explicitly in the handoff — Mouse schedules it as a Tank
  Phase 0. Adding an ordinary dependency through the process the SDLC already describes is not a
  mechanism change.
- Record decisions via `@Oracle *ora record decision`
- Hand off to Smith for architecture review gate

**Handoff:**
```bash
bobp chat "Architecture complete. @Smith *user feedback <arch summary>" --persona Morpheus --cmd "lead handoff" --to Smith
```

### Gate 2 — Smith: Architecture Review
```
Smith *user feedback <arch>
```
- Evaluate architecture for UX impact (flag naming, output formats, breaking changes)
- Apply the ARCH rubric and report its verdict line (`rubric ARCH: BOUND=A FLOW=A FAIL=A USER=S DECS=A FEAS=A`); any Weak rejects, naming the criterion and the fix — see `agents/templates/ARTIFACTS.md`
- Must post explicit approve or reject

```bash
# Approve → proceed to Switch's security design gate
bobp chat "*user approve. Architecture approved. @Switch *sec threat sprint" --persona Smith --cmd "user approve" --to Switch

# Reject → back to Morpheus
bobp chat "*user reject REASON: <reason> | FIX: <fix>. @Morpheus revise arch." --persona Smith --cmd "user reject" --to Morpheus
```

### Gate 2b — Switch: Security Design Review
```
Switch *sec threat <sprint>
```
- Threat-model the approved architecture: assets, entry points, trust boundaries, abuse cases, and new dependencies, workflows, or secrets handling. Review the ADRs and `ARCH.md` against the Scope and Threat Model section of `agents/templates/_template_SECURITY_REVIEW.md`.
- Record any issue as a finding (`agents/templates/_template_SECURITY_FINDING.md`) with a Next Action table. Design-level fixes go back to Morpheus; Switch advises, Morpheus decides.
- **Depth scales with risk.** If the design adds no new input, data, dependency, permission, or pipeline surface, Switch posts a one-line quick pass that names what was checked and why nothing applies. Never skip the post.
- Post the verdict line `security gate (design): No blocking findings` or `Blocked SEC-NNN`. Any open High or Critical finding blocks the gate until it is fixed or the user accepts the risk.

```bash
# Clear → proceed to Mouse
bobp chat "Security design gate: No blocking findings. @Mouse *sm plan sprint" --persona Switch --cmd "sec handoff" --to Mouse

# Blocked → back to Morpheus
bobp chat "Security design gate: Blocked SEC-NNN. Next action in finding. @Morpheus revise arch." --persona Switch --cmd "sec reject" --to Morpheus
```

### Step 3 — Mouse: Phase Breakdown
```
Mouse *sm plan sprint
```
- Create `agents/tasks/<sprint>/` with `sprint.md`, a `phase.md` per phase and one file per task, then point the `task.md` index at it, using the `_template_task*.md`, `_template_sprint.md` and `_template_phase.md` templates (delete rubric blocks); see the `sm` skill
- Break sprint into phases of **1-3 tasks each** (no larger — context overflow risk)
- Give every coding phase a Switch security-review task after Trin's UAT and before Morpheus's review (Step 5a)
- Assign each executable task an L1–L4 complexity level using the task-template definitions. Base it on observable scope, dependencies, and uncertainty; use the lowest fitting level and split separable work with different levels. The level sets execution depth, not priority, duration, or persona rank.
- If Morpheus flagged a build-environment change, make it **Phase 0**, assigned to Tank
  (`*devops bootstrap` or `*devops sdlc`), before any Neo phase — Neo cannot build on an
  environment that does not exist yet. Deploy tasks, by contrast, stay last.
- Always include the close-out task "Tank `*devops sdlc-check`"
- Self-check against the template's PLAN rubric before handing off
- Record phases in `agents/mouse/sprint_log.md`
- Hand off to Morpheus for plan review

**Handoff:**
```bash
bobp chat "Sprint planned. Phases ready for review. @Morpheus *lead review sprint plan" --persona Mouse --cmd "sm handoff" --to Morpheus
```

### Step 3a — Morpheus: Sprint Plan Review
```
Morpheus *lead review sprint plan
```
- Verify phase breakdown aligns with architecture decisions
- Apply the PLAN rubric and report its verdict line (`rubric PLAN: SIZE=A GATE=A VERIF=A ALIGN=A OWNER=A LEVEL=A`); any Weak rejects, naming criterion and fix — see `agents/templates/ARTIFACTS.md`
- Approve or request adjustment to Mouse

**Handoff (approved):**
```bash
bobp chat "Sprint plan approved. Phase 1 ready. @Neo *swe impl phase-1" --persona Morpheus --cmd "lead handoff" --to Neo
```
