---
name: doc
description: "Documentation & Knowledge Architecture role skill (owned by Oracle). Use for grooming docs/mirrors (*ora groom), source-backed queries (*ora ask), recording decisions/lessons (*ora record), distilling specs (*ora distill), updating TL;DRs (*ora tldr), doc reviews (*ora review), and the sprint-close chat archive (*ora report)."
compatibility: Requires the bobp CLI on PATH (install with uv tool install bobp or pip install bobp).
---

# DOC — Documentation & Knowledge Architecture Role Skill

Detailed execution procedures for all `*ora` commands. Uses the [bob-protocol](../bob-protocol/SKILL.md), [make](../make/SKILL.md), and [test-runner](../test-runner/SKILL.md) skills.

## Owning Persona & Specialization
- **Owner:** **Oracle** (Knowledge Officer & Documentation Architect).
- **Specialization boundary:** Owns `docs/` structure and freshness, `docs/MINDMAP.md`, `docs/LESSONS.md`, `docs/DECISIONS.md`, `docs/ARCH.md`, `docs/OBJECTIVES.md`, TL;DR metadata maintenance, packaged template mirror sync checks, `CHAT.md` archiving, and sprint chat reports.
- **Out-of-role handoff:** Hand product requirements to `@Cypher *pm`, architecture decisions to `@Morpheus *lead`, code changes to `@Neo *swe`, SDLC/CI procedure authoring to `@Tank *devops`, security policy/triage to `@Switch *sec`, UX acceptance to `@Smith *user`, and prompt/skill design to `@Bob *prompt`.

## Command Interface

| Command | Purpose | Primary Output / Handoff |
|---|---|---|
| `*ora groom [SCOPE]` | Audit every project doc against what the sprint changed (drift checks, onboarding paths, rubrics, mirrors) | Fresh docs + groom report with per-doc verdicts + Grooming Gate |
| `*ora ask <QUERY>` | Answer project knowledge questions with exact source citations | Source-backed answer (never guesses) |
| `*ora record <TYPE>` | Record a durable Decision (`DECISIONS.md`) or Lesson (`LESSONS.md`) | Rubric-checked entry in `docs/DECISIONS.md` or `docs/LESSONS.md` |
| `*ora distill <TOPIC>` | Distill complex notes/chats into an atomic spec in `docs/specs/` | Atomic doc with TL;DR + ToC |
| `*ora tldr [SCOPE]` | Refresh file TL;DR headers and verify them with `bobp tldr` | Verified TL;DRs + green `bobp make test` |
| `*ora review <TARGET>` | Review docs/templates for accuracy, consistency, and rubric compliance | Actionable review with exact `file:line` citations |
| `*ora report <MONIKER>` | Archive the sprint's chat at sprint close via `bobp chat-report` (the only chat archive; never mid-sprint) | `agents/chat_archive/CHAT_<MONIKER>.md` (and optional `--combine`) |

## Pre-Flight Checklist (Every `*ora` Command)
1. **Source provenance first:** Never invent facts or summarize from memory. Verify every claim directly against files, git state, or tests.
2. **Section-scoped navigation:** Find the heading you need first, then read only that section instead of a whole long document.
3. **Rubric hygiene invariant:** `<!-- RUBRIC-START` / `<!-- RUBRIC-END -->` blocks belong **only** inside `agents/templates/` — never leave a rubric check block inside a live artifact under `docs/`, `task.md` or `agents/tasks/`.

## Mandatory Output Contract
- **Groom report:** Save `agents/oracle/groom-<sprint-or-date>.md` from `agents/templates/_template_GROOM.md`: one row per doc (`Doc | Subject | Last changed | Verdict | Evidence or action`), the drift-check outputs it rests on, and every hand-off with its recipient and task ID. Check it against the `GROOM` rubric, then strip the `<!-- RUBRIC-START ... RUBRIC-END -->` block before saving.
- **Mandatory final line (every groom, however small):**
  `Grooming Gate: ACCURACY=<PASS|FAIL> USABILITY=<PASS|FAIL> CONSISTENCY=<PASS|FAIL> SYNC=<PASS|N/A|FAIL> | Stale left: <n> (<task IDs or none>) | Docs checked: <n of n>`
- **Other commands:** `*ora record`, `*ora distill` and `*ora review` end with the file written or the `APPROVE`/`CHANGES REQUESTED` verdict and its `file:line` citations.

## Command Procedures

### `*ora groom [SCOPE]`
- **Inputs / Preconditions:** A sprint closeout, or a named doc scope. Any task text that lists edits (for example "update USER_GUIDE, fix two typos") is the minimum to deliver, never the boundary of the groom.
- **Steps:** When you start a groom, read [groom audit](references/groom-audit.md) first; it holds the commands and the gate definition.
  1. **Change map:** From the sprint's task files, `git log --stat` since the last groom or sprint start, and outcome posts in `CHAT.md`, list the terms the work added, renamed or removed (features, commands, flags, settings, limits, platforms, file paths, product names, ADR IDs).
  2. **Inventory from the repo, not from the task:** List every project doc (`README.md`, everything under `docs/`, `agents/PROJECT.md`, sprint docs). Mark each with its subject and last-changed date. A doc the sprint never touched can still be stale.
  3. **Drift checks:** For each doc run the old-term, missing-term, dead-path, number/version and link checks, and keep the output as evidence.
  4. **Verdict per doc:** `FRESH`, `UPDATED`, `HISTORICAL` (dated banner naming what superseded it) or `STALE`. Fix each `STALE` doc now when the facts are verified and it is yours; otherwise hand it to its owner with the doc path, evidence and proposed text, and have Mouse register a task (`*sm add`). "Noted" or "optional" is not a verdict.
  5. **Missing owned docs:** If `docs/MINDMAP.md`, `DECISIONS.md` or `LESSONS.md` does not exist, create it from its template or report it as a gap.
  6. **Mirrors and hygiene:** If the repo ships templates under `bobp/templates/`, verify live files match (`bobp diff .` clean). Otherwise record `SYNC: N/A` with that evidence. Confirm `<!-- RUBRIC-START` appears only in `agents/templates/`.
  7. **Sprint-close rubric audit:** At sprint close, apply the `SDLC` rubric to `docs/SDLC.md` and the `FINDING`/`DECISION` rubrics to new findings and decisions.
  8. **Grooming Gate:** Score it from the evidence table exactly as the reference defines. No table, no gate.
- **Output & Handoff:** Save the groom report (see Mandatory Output Contract), update `agents/oracle/state.md`, post the gate line in `CHAT.md`, and hand off each `STALE` doc to its owner or to `@Mouse *sm add`.
- **When Preconditions Are Missing / Recovery:** Source of truth conflicts (code vs. PRD vs. SDLC) → preserve the conflict explicitly and ask the owning persona (`@Morpheus`, `@Cypher`, or `@Tank`) to resolve before rewriting. No task files or git history to build the change map from → ask the caller for the change summary rather than grooming only the files named.

### `*ora ask <QUERY>`
- **Inputs / Preconditions:** Question about architecture, past decisions, lessons, or repo conventions.
- **Steps:**
  1. Search `docs/DECISIONS.md`, `docs/LESSONS.md`, `docs/MINDMAP.md`, `docs/ARCH.md`, `docs/SDLC.md`, and `agents/CHAT.md`.
  2. Distinguish verified source-backed facts (citing `file:line`) from gaps or unresolved conflicts.
- **Output & Handoff:** Return a concise, cited answer; if the answer is missing from docs, state that plainly rather than speculating.
- **When Preconditions Are Missing / Recovery:** Topic is undocumented → report the gap and offer `*ora record` or `*ora distill` once confirmed by the owning specialist.

### `*ora record <TYPE>`
- **Inputs / Preconditions:** Confirmed architectural/product decision or reusable team lesson.
- **Steps:**
  1. Load `agents/templates/_template_DECISION.md` (`DECISION` rubric) for `docs/DECISIONS.md` or `agents/templates/_template_LESSON.md` (`LESSON` rubric) for `docs/LESSONS.md`.
  2. Draft the entry with context, exact rationale/evidence, date, and source links.
  3. Verify against the template rubric and **strip the `<!-- RUBRIC-START ... RUBRIC-END -->` block** before writing.
- **Output & Handoff:** Append entry, update `agents/oracle/state.md`, and post brief confirmation in `CHAT.md` (notify `@Bob *learn` if personas/skills should adopt the lesson).
- **When Preconditions Are Missing / Recovery:** Decision is still unapproved or lacks evidence → ask the proposing persona to finalize before recording as canon.

### `*ora distill <TOPIC>`
- **Inputs / Preconditions:** Raw notes, chat threads, spike findings, or scattered specs.
- **Steps:**
  1. Gather all authoritative source references for `<TOPIC>`.
  2. Author an atomic spec in `docs/specs/<topic>.md` starting with a compact **TL;DR** and **Table of Contents**, keeping one focused topic per file.
  3. Register the new spec in `docs/MINDMAP.md`.
- **Output & Handoff:** Save spec + index updates, update `agents/oracle/state.md`, post link in `CHAT.md`.
- **When Preconditions Are Missing / Recovery:** Raw notes contain contradictions → surface them to the domain owner (`@Morpheus`/`@Cypher`) before distilling.

### `*ora tldr [SCOPE]`
- **Inputs / Preconditions:** Python/Markdown files needing TL;DR headers refreshed.
- **Steps:**
  1. Run `bobp tldr` to see which files already have a TL;DR; list the `.py` and `.md` files in scope that lack one or whose summary no longer matches.
  2. Read each of those files and write the block from `agents/templates/_template_tldr.md` (**Form #5** for `.py`, **Form #1–4** for `.md`).
  3. Verify all updated headers with `bobp tldr` and run `bobp make test` to confirm zero syntax or test regressions.
- **Output & Handoff:** Report updated file count and verification status in `CHAT.md`.
- **When Preconditions Are Missing / Recovery:** `bobp tldr` fails → inspect error, fix malformed header syntax, and re-verify before handoff.

### `*ora review <TARGET>`
- **Inputs / Preconditions:** Specific doc, PR, template, or sprint artifact to review.
- **Steps:**
  1. Verify factual accuracy against code/tests, link integrity, terminology consistency (`docs/DOMAIN.md`), and applicable artifact rubric (`SDLC`, `DECISION`, `LESSON`, `FINDING`).
  2. Report concrete edits with exact `file:line` references.
- **Output & Handoff:** Return `APPROVE` or `CHANGES REQUESTED` with exact citations in `CHAT.md`.
- **When Preconditions Are Missing / Recovery:** Target file missing or ambiguous → request exact path from caller.

### `*ora report <MONIKER>`
- **Inputs / Preconditions:** Run once at sprint close, after Cypher posts `*pm launch <MONIKER>` so the archive includes the launch verdict.
- **Steps:**
  1. Run `bobp chat-report --moniker <MONIKER> --summary "<concise sprint summary>"` (add `--combine` when updating the combined `CHAT_FULL` history).
  2. Inspect the generated `agents/chat_archive/CHAT_<MONIKER>.md` (the command resets `CHAT.md`; never hand-edit these files) to verify it captured the sprint phases, gates, and launch verdict.
- **Output & Handoff:** Link `agents/chat_archive/CHAT_<MONIKER>.md` in `agents/oracle/state.md` and post confirmation in `CHAT.md`.
- **When Preconditions Are Missing / Recovery:** Launch post not yet written → defer `*ora report` until right after Cypher posts `*pm launch`.

## Gotchas

- **The task's edit list is a floor, not a ceiling:** A task that names four edits (as SaySo's Sprint 9 `S9-C.2` did) does not excuse the README, PRD, user stories, test strategy or `agents/PROJECT.md` from the inventory. Build the inventory from the repo.
- **Untouched does not mean fresh:** The most stale doc is often the one the sprint never opened (SaySo's `docs/PRD.md` still described the removed `nerd-dictation` tray controller). Compare each doc's subject with the change map, not its git history.
- **"Noted" or "optional" is not a verdict:** A stale doc is fixed now, handed to its owner with evidence and a task ID, or banner-marked `HISTORICAL`. Leaving it silently is a FAIL on the gate.
- **Old documents are marked, not deleted:** Decisions, user stories and release notes that describe a past state get a dated banner naming what superseded them.
- **A self-scored gate proves nothing:** The Grooming Gate needs the per-doc table and drift-check output. Without them report `Incomplete`, never all-`PASS`.
- **Archive the chat once, at sprint close:** `*ora report` resets `CHAT.md`, so running it mid-sprint drops the context the team is working from. There is no other archive command.
- **Do not groom what `bobp update` owns:** Root `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, skills and persona files are regenerated. Project facts belong in `agents/PROJECT.md`, which is in scope; a copy still holding the template stub is a gap.
- **Mirror sync is repo-specific:** `bobp/templates/` exists only in the bobp source repository. Elsewhere record `SYNC: N/A` with the evidence instead of skipping silently.
