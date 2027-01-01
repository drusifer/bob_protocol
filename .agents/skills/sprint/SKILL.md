---
name: sprint
description: Sprint planning and execution container loop. Use when planning a sprint (*plan sprint), orchestrating SDLC verification and typed Work Loops on the task board, or executing sprint closeout (*sprint close).
compatibility: Requires the bobp CLI on PATH (install with uv tool install bobp or pip install bobp).
---

Sprint planning and execution container loop: orchestrates the sprint cadence from SDLC gate through work-loop execution to launch.

TLDR:
    Literature: Ken Schwaber & Jeff Sutherland (*The Scrum Guide*).
    Hierarchy: Third Planning Loop, consuming deliverables from Epic (`*plan epic`) and Story (`*plan story`) loops.
    Composition: Compiles stories into an ordered pipeline of typed Work Loops (*impl, *fix, *refactor, *spike, *uat, *deploy) on the task board.
    Between work loops: Proactively warn the user if context > 60% to run /pack → /clear → /unpack (never /compact).
    Sprint Close: Tank SDLC check → Oracle groom & report → Smith acceptance → Team retro → Cypher launch.

# Sprint — Planning & Cadence Container Loop

## Triggers

`*plan sprint`, `/sprint`, `*sprint close`, `*sprint retro`, `*sprint launch`

## Requires

`bob-protocol`, `bloop`, `chat`, `make`, `pack`, `unpack`, `epic`, `story`, `impl`, `fix`, `refactor`, `spike`, `uat`, `deploy`

## Overview

In the Bob Protocol SDLC hierarchy, the `sprint` loop serves as the **Execution Container**. It takes ready stories from the `story` planning loop, verifies SDLC governance ([docs/SDLC.md](../../../docs/SDLC.md)), structures the task board (`task.md` index plus `agents/tasks/`) as an ordered sequence of typed **Work Loops**, manages context budgeting (`pack` / `unpack`), and coordinates sprint close.

---

## Sprint Stages

```
Stage 0: SDLC Gate         → docs/SDLC.md verified by Tank (Blocker)
Stage 1: Sprint Planning   → Smith story gate → Morpheus arch → Smith + Switch design gates → Mouse structures the task board as typed Work Loops; Morpheus reviews
Stage 2: Work-Loop Execution → Sequential execution of Work Loops (*impl, *fix, *refactor, *spike, *uat, *deploy); each coding phase ends with a Switch security review
Stage 3: Sprint Close      → Tank SDLC check → Oracle groom → Smith UAT → Retro → Cypher launch
```

---

## Stage 0: SDLC Gate (blocker)

Before any story is written, check that `docs/SDLC.md` exists. It is Tank's definition of how
this project is built, tested, changed and released (see the `build-env` skill) — the source of
truth for change management. Every later step assumes it, and where this skill's generic steps
differ from what the SDLC says for this repository, follow the SDLC.

- **Present** → proceed to Stage 1.
- **Missing** → stop. Do not plan. Ask Tank to create it and wait for Tank's confirmation:

```bash
bobp chat "Sprint blocked: docs/SDLC.md is missing. @Tank *devops sdlc" --persona <Name> --cmd blocked --to Tank
```

This only checks that the document exists. Whether the project still matches it is checked at
close (Step 6a).

### Source control follows the SDLC

How a sprint uses git is defined by the project's `docs/SDLC.md` (change-management section),
not by this skill. Read it before the first change and apply it at three points:

- **Start** — if the SDLC calls for a sprint branch, create it before Cypher writes stories.
- **During** — commit as the SDLC says (who, how often, message convention), normally as each
  phase passes Morpheus's review. Mouse posts a phase marker to CHAT.md at the start of each
  phase: `bobp chat "<phase description>" --persona Mouse --cmd "phase <N>"`.
- **Close** — after Cypher's launch, integrate, version and tag as the SDLC says. Push only if
  the SDLC explicitly gives agents that right.

If the SDLC is silent on source control, do not commit; ask the user.

---

## Stage 1: Sprint Planning

Read [planning steps](references/planning-steps.md) when running or reviewing any Stage 1 step: it holds each step's command, checklist and handoff post.

- **Step 1 — Cypher** `*pm story <sprint>`: stories and acceptance criteria from `_template_USER_STORIES.md`, STORIES rubric self-check.
- **Gate 1 — Smith** `*user review <stories>`: STORIES rubric verdict line; any Weak rejects with criterion and fix. Explicit approve or reject.
- **Step 2 — Morpheus** `*lead arch sprint`: architecture from `_template_ARCH.md`, ARCH rubric self-check, build-environment check flagged for a Tank Phase 0.
- **Gate 2 — Smith** `*user feedback <arch>`: ARCH rubric verdict line. Explicit approve or reject.
- **Gate 2b — Switch** `*sec threat <sprint>`: verdict line `security gate (design): No blocking findings` or `Blocked SEC-NNN`. Depth scales with risk; never skip the post. An open High or Critical finding blocks the gate.
- **Step 3 — Mouse** `*sm plan sprint`: phases of 1-3 tasks, L1-L4 levels, Tank Phase 0 when flagged, a Switch review after Trin's UAT in every coding phase, and the close-out task "Tank `*devops sdlc-check`".
- **Step 3a — Morpheus** `*lead review sprint plan`: PLAN rubric verdict line. Approval hands Phase 1 to Neo.

---

## Stage 2: Phase Bloop

Repeat for each phase until all phases complete. Read [phase steps](references/phase-steps.md) when running or reviewing any Stage 2 step: it holds each step's command, checklist and handoff posts.

- **Step 4 — Neo** `*swe impl <phase N>`: TDD, scoped to this phase only.
- **Step 5 — Trin** `*qa uat <phase N>`: acceptance criteria from the UAT plan. Pass → Switch; fail → Neo `*swe fix`.
- **Step 5a — Switch** `*sec review <phase N>`: `bobp make security-scan` plus the `SAST:` line, then `security gate (phase N): No blocking findings`, `Blocked SEC-NNN`, or `Incomplete (<gap>)` (does not clear the gate). After a fix, Trin re-runs UAT and Switch re-reviews; two failed rounds → Oracle, then the user.
- **Step 6 — Morpheus** `*lead review <phase N>`: pass → next phase, or Tank on the last phase; fail → Neo `*swe fix`. If Neo fails after one retry, the Anti-Loop Protocol applies (Oracle consult plus user escalation).

---

Read [sprint close](references/sprint-close.md) when all phases have passed review and you are closing a sprint.

## Quick Reference

| Step | Persona | Command | Gate |
|------|---------|---------|------|
| 0 | (starter) | check `docs/SDLC.md` exists | Missing → `@Tank *devops sdlc`, blocked until written |
| 1 | Cypher | `*pm story <sprint>` | → Smith `*user review` |
| 1a | Smith | `*user approve` / `*user reject` | Must approve to proceed |
| 2 | Morpheus | `*lead arch sprint` | → Smith `*user feedback` |
| 2a | Smith | `*user approve` / `*user reject` | Must approve to proceed |
| 2b | Switch | `*sec threat <sprint>` | Clear → Mouse; Blocked → Morpheus revises |
| 3 | Mouse | `*sm plan sprint` | → Morpheus `*lead review sprint plan` |
| 3a | Morpheus | `*lead review sprint plan` | Approve to start phase Bloop |
| 4 | Neo | `*swe impl <phase N>` | → Trin UAT |
| 5 | Trin | `*qa uat <phase N>` | → Switch security review |
| 5a | Switch | `*sec review <phase N>` | Clear → Morpheus; Blocked → Neo `*swe fix`; Incomplete → user |
| 6 | Morpheus | `*lead review <phase N>` | Pass → next phase or Tank |
| 6a | Tank | `*devops sdlc-check` | Pass → Oracle; regression → fix Bloop |
| 7 | Oracle | `*ora groom` | → Smith testing |
| 8 | Smith | `*user test` + `*user feedback` | Pass → retro; bug → fix Bloop |
| 9 | All | `*sprint retro` | Feed backlog to Cypher |
| 10 | Cypher | `*pm launch <sprint>` | Sprint complete |

---

## Rules

- **Short phases**: 1-3 tasks each. Large phases cause context overflow.
- **No skipping gates**: Smith's gates after steps 1 and 2, Switch's design gate (2b), and Switch's review after every coding phase (5a) are mandatory. Never auto-proceed. A gate may be a one-line quick pass when nothing security-relevant changed, but the verdict line must be posted.
- **SDLC bookends**: no planning without `docs/SDLC.md` (Stage 0); no close without Tank's `*devops sdlc-check` (Step 6a). Only Tank edits the SDLC.
- **Fix Bloop scope**: Fix Bloop targets the failing phase only — never restart the full sprint.
- **State saves**: Every persona saves state before every handoff (see bob-protocol State Management).
- **Chat first**: Post the handoff `bobp chat` call BEFORE switching. The next persona reads CHAT.md on entry.
- **Retro is required**: Step 9 is not optional. Retro output is the input to the next sprint's backlog.

---

Read [loop rubric](references/loop-rubric.md) when evaluating the sprint process.

## Gotchas

- **SDLC wins on source control:** Never assume a sprint branch or auto-commit; follow `docs/SDLC.md` §6 (some repos forbid committing or pushing without explicit owner authorization).
- **Mandatory gates cannot be skipped:** Smith Gates 1 & 2, Switch Design Gate 2b, Switch Phase Gate 5a (even as a one-line quick pass), and Tank's SDLC bookends are non-negotiable.
- **Per-phase chat sections require phase markers:** `bobp chat-report` only splits archived diagrams into phase sections (with a close-out listing the tasks finished in the phase) when Mouse posts `--cmd "phase <N>"` markers at each phase start. Handoff breaks inside the diagram do not need markers.
