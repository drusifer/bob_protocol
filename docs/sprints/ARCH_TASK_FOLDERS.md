# Task folders: story and architecture (Tier 2)

Implemented. See the [current task board format](../../README.md#task-board) and the [board index](../../task.md).

## Story: STORY-TASK-1

As the owner, I want one folder per sprint phase and one file per task, so that each agent reads its assigned task and not the whole board.

- AC1: A brief holds the assigned task files, their sprint and phase context, and no other task.
- AC2: Each task's completion status is recorded in exactly one place.
- AC3: A project with a single-file `task.md` keeps working, and bobp never rewrites or deletes it.
- AC4: This repo's open work carries over and its history is archived unchanged.

## Layout

```text
task.md                      index only (Mouse)
agents/tasks/
  sprint-9/
    sprint.md                goal, tier, branch, rules binding every task
    phase-1-core/
      phase.md               phase goal, acceptance criteria, constraints, dependencies
      S9-1.1.md
      S9-1.2.md
    phase-9-closeout/
      phase.md
      S9-C.1.md
  adhoc/                     Bloop tasks: FIX-1.md
  backlog/                   unscheduled or blocked: EVAL-L.md
```

- A task ID is the file name without `.md`: `[A-Za-z0-9][A-Za-z0-9._-]{0,62}[A-Za-z0-9]`, no spaces, unique across the active sprint, `adhoc/` and `backlog/` (ignoring case).
- Sprint and phase folders: `[a-z0-9][a-z0-9-]{0,63}`. Phases are `phase-<n>-<slug>`, ordered by number.
- `phase.md` is required in phase folders and optional in `adhoc/` and `backlog/`.
- `agents/tasks/` rather than root `tasks/`, which many projects already use for code.

## Index and status

`task.md` holds the sprint title, a phase list with no checkboxes or status, and one fence:

```bobp-board
{"version": 2, "sprint": "sprint-9"}
```

`sprint` is `null` between sprints. The fence is what selects folder mode.

**Status lives only in the task file's checkbox** (`[ ]` or `[x]`). The index, `sprint.md` and `phase.md` carry none, so nothing can drift. A new read-only `bobp tasks` command prints the board from the files (phase, checkbox, ID, owner, title) and reports malformed or duplicate tasks.

No status narrative goes in any board file. That is what grew this board to 508 lines. Evidence and verdicts go to CHAT and persona reports; a task file may end with a `## Result` of at most five lines.

Size guidance (not enforced): `sprint.md` 60 lines, `phase.md` 40, task file 40. Acceptance criteria shared by an implementation task and its gates belong in `phase.md`, so reviewers get them without the implementer's file.

## Task file

````markdown
- [ ] **S9-1.1:** Resolve task files for handoff.
  Detail lines stay indented under the definition.
  (*Owner: Neo | Level: L2 | Trace: STORY-TASK-1 AC1 | Verification: `bobp make test-q ARGS="-k handoff"`*)

```bobp-handoff
{"version": 2, "loop": "phase-1", "kind": "impl", "step": "1 - implementation",
 "output": "code and test evidence", "next": "S9-1.2 QA"}
```
````

The definition line is unchanged, so `validate_task` is reused. A standalone task has `"loop": null`, `"step": "standalone"` and no `kind`. The file holds exactly one definition, whose ID equals the file name, and one fence. Backlog files need the fence only once assigned.

## `bobp handoff` changes

`bobp handoff <persona> <ids>` keeps its syntax.

1. Read `task.md`. With no `bobp-board` fence, run the current code path unchanged. With a malformed or duplicate fence, fail.
2. Resolve each ID by listing the active sprint's phase folders, `adhoc/` and `backlog/`, and matching file names. Zero or several matches fail. Archived sprints are never searched.
3. Validate each file (definition, owner, fence). Collect `sprint.md` (for sprint tasks) and each task's `phase.md`, once each.
4. Load the loop skill named by `kind`, as today.
5. Render. Any failure leaves stdout empty.

`handoff.md.j2` gets two branches. Folder mode prints "Sprint context", "Phase context" and "Assigned tasks" (whole files), states that this is all of the board the recipient needs, and tells them not to open the index or other task files. Legacy mode keeps today's text. Resolution and listing go in a new `bobp/tools/_task_board.py`, shared by `handoff` and `tasks`.

Out of scope: recent CHAT and persona state also enlarge briefs. Measure them after this lands.

## Compatibility (published package)

- `bobp install` and `update` do not create, move or edit `task.md` or `agents/tasks/`. A test pins this.
- A board without the fence works exactly as today. No flag day, no forced migration.
- The updated Mouse skill keeps using a legacy board. It converts only at a sprint boundary or when the user asks, and first copies the old board to `docs/sprints/`. Projects with no board start in folder mode.
- An older bobp reading a folder-mode index fails with "Unknown task ID", which is safe; the existing version notice points to `bobp update`.

## Sprint close (Mouse)

1. Move every unchecked task to `backlog/`, keeping its ID and adding any phase constraint it still needs.
2. Move checked `adhoc/` tasks into `<sprint>/adhoc/`.
3. Move the sprint folder to `docs/sprints/<sprint>/`.
4. Set the index `sprint` to `null`, then run `bobp chat-report` as today.

## Migrating this repo

1. Copy `task.md` verbatim to `docs/sprints/TASK_EVAL_FINAL.md` (all history, Sprint 8 and the old handoff fence included). Verify byte equality.
2. Create `agents/tasks/backlog/` with the five unchecked items: `EVAL-8`, `EVAL-9`, `EVAL-L`, `EVAL-E2E`, `LIVE-V1`.
3. `backlog/phase.md` carries what EVAL-8/9/L still need: the Linux EPERM block, no unchanged probe reruns, no weakened sandbox, and links to the EVAL architecture, security review and `agents/mouse/EVAL-14-gate-checklist.md`.
4. Replace `task.md` with the index, `"sprint": null`.

## Security

- Task IDs from the command line are never joined into a path. Validate the pattern, then match against a directory listing.
- The fence's `sprint` value and all folder and file names are untrusted (cloned repo): validate each against its pattern; `kind` keeps its current check.
- Before listing, `check_dir_chain` every directory (rejects symlinks and Windows junctions). A symlinked entry fails closed.
- Read with `read_regular_strict` (SEC-005: no-follow, regular files only) capped at 256 KiB per board file; cap each directory at 500 entries; depth is fixed, no recursion.
- Sanitize names and `bobp tasks` output with `printable()`. The path-check race remains the same accepted limit as elsewhere.

## Changes and tests

Code: `_task_board.py` (new), `handoff.py`, `tasks.py` (new), `cli.py`, `templates/handoff.md.j2`.

Sources under `bobp/templates/`, synced with `uv run bobp update .`:

- `agents/templates/`: `_template_task.md` becomes the index (keeps the PLAN rubric); new `_template_sprint.md`, `_template_phase.md`, `_template_task_item.md`; `ARTIFACTS.md`, `_template_PROJECT.md`, `_template_SDLC.md`.
- `.agents/skills/`: `sm` (main change), `sprint` and `references/loop-rubric.md`, `bloop`, `bob-protocol`, `chat`, `impl`, `lead`, `swe`, `qa`, `pm`, `doc`, `deploy`, `prompt`.
- `root/AGENTS.md.txt` (principle 6 and delegation text, within the 24 KiB budget).
- `agents/{mouse,cypher,smith}/PERSONA.md`, `agents/bob/HELP.md`, `agents/docs/{BOB_PROTOCOL,SHORTHAND_GUIDE,STARTUP,WALKTHROUGH}.md`.
- Not packaged: `README.md`, `agents/PROJECT.md`.

Tests: folder-mode brief holds only the assigned files and their context (other task text absent); duplicate, missing, traversal-shaped and case-colliding IDs; ID and file name mismatch; symlinked folder and file; bad board fence; empty stdout on failure; legacy board tests unchanged; `tasks` output; CLI help; new templates installed and packaged; `update` leaves boards alone.

Build environment: no new dependency, runtime or Make target. No Tank Phase 0.

## Decisions

- ADR-TASK-1: status only in the task file; the board view is derived. Rejected: checkboxes in the index too (drift).
- ADR-TASK-2: an explicit index fence selects the mode. Rejected: detecting the folder (ambiguous) and auto-migration (destroys boards).
- ADR-TASK-3: self-contained task files. Rejected: a central metadata map (the current source of bulk).

## Implementation plan

| Phase | Task | Owner |
|---|---|---|
| 1 CLI | 1.1 Board resolver, folder-mode handoff, template, `bobp tasks`, tests | Neo |
| 1 CLI | 1.2 Verify ACs and legacy behaviour | Trin |
| 1 CLI | 1.3 Path and symlink review | Switch |
| 2 Protocol | 2.1 Board templates, skills, root rules, docs; sync mirrors | Bob |
| 2 Protocol | 2.2 Verify mirrors, no stale single-board rules, install and package | Trin |
| 2 Protocol | 2.3 Review phases 1 and 2 | Morpheus |
| 3 Adopt | 3.1 Migrate this repo's board | Mouse |
| 3 Adopt | 3.2 UX check: `bobp tasks` and a real brief | Smith |

## Questions for the owner

1. Is `agents/tasks/` acceptable, or do you want a visible root `tasks/`?
2. Should `EVAL-E2E` (deferred) and `LIVE-V1` (a 0.7.0 pre-release check) stay in the backlog? Assumed yes.
