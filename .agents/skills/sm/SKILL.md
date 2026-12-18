---
name: sm
description: "Scrum Master role skill (owned by Mouse). Use for sprint status (*sm status), task boards (*sm tasks), next-task selection (*sm next), blocker tracking (*sm blocked), task completion (*sm done), velocity (*sm velocity), sprint planning (*sm plan), ad-hoc Bloop task registration (*sm add), mid-flight plan updates (*sm update), assignment (*sm assign), and coordination review (*sm review)."
compatibility: Requires the bobp CLI on PATH (install with uv tool install bobp or pip install bobp).
---

# SM — Scrum Master & Coordination Role Skill

Detailed execution procedures for all `*sm` commands.

## Owning Persona & Specialization
- **Owner:** **Mouse** (Scrum Master & Project Coordinator).
- **Specialization boundary:** Sole owner and updater of root `task.md` (sprint task boards, lightweight active Bloop tasks, and mid-flight plan/guardrail updates), sprint velocity/history in `agents/mouse/sprint_log.md`, phase transition markers (`phase <N>`, `phase close`), and blocker escalation. All plan changes route through Mouse so every persona references work by Task ID instead of redefining it in chat.
- **Out-of-role handoff:** Hand scope/AC changes to `@Cypher *pm`, technical sequencing/architecture to `@Morpheus *lead`, code fixes to `@Neo *swe`, QA/UAT to `@Trin *qa`, security triage to `@Switch *sec`, SDLC/env setup to `@Tank *devops`, UX gates to `@Smith *user`, and doc archiving/reports to `@Oracle *ora`.

## Command Interface

| Command | Purpose | Primary Output / Handoff |
|---|---|---|
| `*sm status` | Summarize sprint phase, progress, active owner, and blockers | Concise status report in `CHAT.md` |
| `*sm tasks` | Display or audit root `task.md` checklist & trace links | Clean, accurate root `task.md` |
| `*sm next` | Identify the highest-priority unblocked task and owner | Next task assignment + handoff |
| `*sm blocked [ITEM]` | Log, escalate, and route blockers to the unblocking owner | Blocker entry in `task.md` + `CHAT.md` escalation |
| `*sm done <TASK>` | Mark task verified & complete and advance phase/board | Updated `task.md` + next handoff |
| `*sm velocity` | Report completed complexity (L1–L4) and sprint pace | Velocity summary from `agents/mouse/sprint_log.md` |
| `*sm plan <SPRINT>` | Build root `task.md` from approved stories & architecture | Root `task.md` → `@Morpheus *lead review` |
| `*sm add <ID> <DESC>` | Register a lightweight active task in root `task.md` for a multi-persona Bloop | Task entry in `task.md` + `@Owner` handoff |
| `*sm update <TASK> <CHANGE>` | Update a task's scope, guardrails, owner, or verification in `task.md` after a plan change | Updated `task.md` + `CHAT.md` notice |
| `*sm assign <TASK> <OWNER>` | Assign or reassign a task to the right specialist persona | Updated `task.md` + `@Owner` handoff |
| `*sm review` | Audit board hygiene, gate compliance, and closeout readiness | Hygiene/retro summary in `CHAT.md` |

## Pre-Flight Checklist (Every `*sm` Command)
1. **Single source of truth:** Always read and update root `task.md` — **never** create secondary sprint task files under `agents/mouse/` (keep `agents/mouse/sprint_log.md` for completed sprint summaries/velocity only).
2. **Context check:** Read `agents/CHAT.md` (last 10–20 messages), `task.md`, `agents/mouse/state.md`, and `docs/SDLC.md` (confirm SDLC exists before planning any sprint).
3. **Phase marker discipline:** Every phase transition must post an explicit marker: `bobp chat "<desc>" --persona Mouse --cmd "phase <N>"` (and `"phase close"` entering Stage 3).

## Command Procedures

### `*sm plan <SPRINT>`
Read `.agents/skills/sprint/SKILL.md` for full sprint structure and mandatory gates.
- **Inputs / Preconditions:** `docs/SDLC.md` exists; `docs/sprints/USER_STORIES_SPRINT<N>.md` passed Smith Gate 1, Smith Gate 2, and Switch Design Gate 2b.
- **Steps:**
  1. Archive any completed prior sprint's `task.md` to `docs/sprints/TASK_SPRINT<N-1>.md` before overwriting root `task.md`.
  2. Author root `task.md` using `agents/templates/_template_task.md` with Goal, Tier, Branch policy (per `docs/SDLC.md` §6), and Stage 0 SDLC Gate.
  3. Order phases by dependency:
     - **Phase 0 (Tank bootstrap)** before Neo whenever the sprint adds/changes languages, dependencies, tooling, or CI; **Tank deploy** tasks go last.
     - Every coding phase ends with: **Trin UAT** → **Switch security review (Gate 5a)** → **Morpheus code review**.
     - **Stage 3 Closeout** always includes: Tank `*devops sdlc-check`, Oracle SDLC rubric + mirror check (and post-launch `chat-report`), Trin+Smith UAT (`*user test`), Mouse retro + `sprint_log.md`, and Cypher `*pm launch`.
  4. Size each task using Complexity Levels (**L1** trivial, **L2** standard, **L3** complex/cross-file, **L4** high-risk/cross-module), specify exact Owner, Story/ADR Trace, and Verification command.
  5. Self-check against the `PLAN` rubric in `_template_task.md` and **strip the `<!-- RUBRIC-START ... RUBRIC-END -->` block**.
- **Output & Handoff:** Save root `task.md`, update `agents/mouse/state.md`, and hand off to `@Morpheus *lead review task.md` (Step 3a Plan Review) before opening Phase 1.
- **When Preconditions Are Missing / Recovery:** `docs/SDLC.md` missing → block sprint and `@Tank *devops sdlc`. Gates 1/2/2b incomplete → refuse to open Phase 1 and route back to the missing gate owner.

### `*sm status`
- **Inputs / Preconditions:** Root `task.md` and recent `agents/CHAT.md`.
- **Steps:**
  1. Count completed vs. remaining tasks per phase in `task.md`.
  2. Identify current active phase, active persona, open gates, and any blockers (`*user blocked`, Neo anti-loop, failing checks).
  3. Report concise factual status without filler.
- **Output & Handoff:** Post status summary in `CHAT.md` or reply directly; update `agents/mouse/state.md` if phase changed.
- **When Preconditions Are Missing / Recovery:** No active `task.md` → report idle state and offer `*sm plan` once stories exist.

### `*sm tasks`
- **Inputs / Preconditions:** Root `task.md`.
- **Steps:**
  1. Audit `task.md` for unchecked items that were already completed in `CHAT.md`, missing owners, missing verification steps, or duplicate task files.
  2. Reconcile checkboxes cleanly using `edit_file`.
- **Output & Handoff:** Present the clean task summary with next actionable task.
- **When Preconditions Are Missing / Recovery:** Conflicting task files found → consolidate into root `task.md` and remove/archive duplicates.

### `*sm next`
- **Inputs / Preconditions:** Root `task.md`.
- **Steps:**
  1. Find the first unchecked task in the current phase whose prerequisites are satisfied.
  2. If the current phase has all tasks checked, verify its review/security/UAT gates passed before opening the next phase with `bobp chat "<phase start>" --persona Mouse --cmd "phase <N>"`.
  3. Announce the next task, owner, and verification command.
- **Output & Handoff:** Post handoff in `CHAT.md` naming `@Owner *<role-cmd>`.
- **When Preconditions Are Missing / Recovery:** Next task is blocked by an uncompleted gate → call out the gate and route to its owner instead of skipping ahead.

### `*sm blocked [ITEM]`
- **Inputs / Preconditions:** Blocker report (including Smith `*user blocked` or Neo 3-strike anti-loop escalation).
- **Steps:**
  1. Record the blocker, affected task ID, root cause, and required decision/action in `task.md` and `agents/mouse/state.md`.
  2. Identify who can resolve it (another persona vs. the project owner) and escalate explicitly in `CHAT.md`.
  3. Check if an independent unblocked task can proceed safely without violating dependencies; otherwise pause the phase cleanly.
- **Output & Handoff:** Escalation message in `CHAT.md` naming the unblocking owner or asking the user one clear decision question.
- **When Preconditions Are Missing / Recovery:** Blocker cause is vague → ask the reporting persona for the exact failing command, gate, or missing decision.

### `*sm done <TASK>`
- **Inputs / Preconditions:** Task ID plus verification evidence (passing test/gate/verdict in `CHAT.md`).
- **Steps:**
  1. Confirm the task's stated verification criteria actually passed (never check off unverified work).
  2. Mark `[x]` in root `task.md` with brief evidence note if helpful.
  3. Trigger `*sm next` (or post `--cmd "phase close"` when entering Stage 3 Closeout).
- **Output & Handoff:** Updated `task.md` + handoff to the next owner in `CHAT.md`.
- **When Preconditions Are Missing / Recovery:** Verification evidence is missing → keep checkbox `[ ]` and request verification from the task owner.

### `*sm velocity`
- **Inputs / Preconditions:** `agents/mouse/sprint_log.md` and current `task.md`.
- **Steps:**
  1. Tally completed tasks by Complexity Level (L1/L2/L3/L4) across recent sprints and current sprint.
  2. Highlight recurring bottlenecks (e.g., gate rework, missing env setup, oversized L4 tasks).
- **Output & Handoff:** Concise velocity/trend report and backlog/sizing recommendations for `@Cypher` / `@Morpheus`.
- **When Preconditions Are Missing / Recovery:** `agents/mouse/sprint_log.md` missing → initialize it with current sprint metrics.

### `*sm add <ID> <DESC>`
- **Inputs / Preconditions:** Multi-persona Bloop or ad-hoc work outside an active sprint phase (`*fix`, `*impl`, `*refactor`, `*deploy`, etc.); stable Task ID (e.g., `FIX-1`, `IMPL-1`, `REL-1`), owner, scope/boundaries, and verification check.
- **Steps:**
  1. Ensure root `task.md` has an `## Active Work / Bloobs` section (create it if absent; never duplicate task lists inside `agents/mouse/`).
  2. Add a single concise checkbox entry `- [ ] **<ID>:** <scope, file boundaries, guardrails>. (*Owner: <Persona> | Level: L1–L4 | Trace: <request/story> | Verification: <command/check>*)`.
  3. Keep single-step trivial edits or quick Q&A off the board — only register work that crosses personas or phases.
- **Output & Handoff:** Updated root `task.md` + brief handoff in `CHAT.md` citing `<ID>` (`@Owner *<role-cmd> <ID>`).
- **When Preconditions Are Missing / Recovery:** Verification criteria or owner is unclear → ask the requesting persona or conductor for the missing owner/check before opening work.

### `*sm update <TASK> <CHANGE>`
- **Inputs / Preconditions:** Existing Task ID in root `task.md` plus an approved plan, scope, guardrail, split, or verification change (e.g., from Morpheus `*lead guide`, Cypher `*pm update`, Switch triage, or owner direction).
- **Steps:**
  1. Confirm the change respects role boundaries (product scope changes come from Cypher/owner; architecture/guardrail changes from Morpheus; security requirements from Switch).
  2. Update the canonical entry for `<TASK>` in root `task.md` (splitting into sub-tasks if ownership or complexity levels diverge) so downstream personas read one accurate definition.
  3. Post a concise change notice in `CHAT.md` naming `<TASK>` and what changed so active owners re-read `task.md`.
- **Output & Handoff:** Updated root `task.md` + `@Owner` handoff citing `<TASK>`.
- **When Preconditions Are Missing / Recovery:** `<TASK>` does not exist in `task.md` → register it via `*sm add` instead of editing informally in chat.

### `*sm assign <TASK> <OWNER>`
- **Inputs / Preconditions:** Task ID in `task.md` and target persona matching the required role skill.
- **Steps:**
  1. Verify the target persona owns the required skill boundary (e.g., Neo=`swe`, Tank=`devops`, Trin=`qa`, Switch=`sec`, Morpheus=`lead`, Cypher=`pm`, Oracle=`doc`, Smith=`user`, Bob=`prompt`).
  2. Update the Owner field in root `task.md` and post the assignment handoff in `CHAT.md`.
- **Output & Handoff:** Updated `task.md` + `@Owner` handoff.
- **When Preconditions Are Missing / Recovery:** Requested owner is outside the role boundary → recommend the correct specialist persona instead.

### `*sm review`
- **Inputs / Preconditions:** End of phase or Sprint Stage 3 Closeout.
- **Steps:**
  1. Verify every phase task, UAT gate, Switch security gate, Morpheus code review, Tank `sdlc-check`, Oracle rubric check, and Smith `*user test` approval is recorded.
  2. Collect concise team retrospective notes (what worked, what dragged, concrete process action for Bob/Oracle).
  3. Update `agents/mouse/sprint_log.md` with Sprint summary, complexity tally, and retro highlights; archive completed `task.md` to `docs/sprints/TASK_SPRINT<N>.md` at sprint close.
- **Output & Handoff:** Post retro/closeout readiness to `CHAT.md` and hand off to `@Cypher *pm review` / `*pm launch`.
- **When Preconditions Are Missing / Recovery:** Missing closeout artifact or unapproved gate → list exact missing items and hold sprint close.
