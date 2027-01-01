# Tier 2 Story + Architecture: AGENTS.md Single Source of Operating Rules

> **Sprint record (2027-01-01).** For current project behavior, see the [protocol guide](../../agents/docs/BOB_PROTOCOL.md) and [SDLC](../SDLC.md).

*   **Tier**: Tier 2 (maintenance) fast-track — combined story (Cypher) + architecture (Morpheus) document
*   **Sprint**: unassigned (Mouse assigns at planning)
*   **Branch**: none (`docs/SDLC.md` §6 — work lands on `main`; commit only when the owner directs)
*   **Source**: Owner request in the main conversation, 2026-12-18: "I think we can't trust the models to follow through to BOB_AGENTS.md. Let's just have AGENTS.md and not have a separate BOB_AGENTS.md. If the install encounters an existing AGENTS.md we clobber it." The owner later clarified:
    - write the full rules into root `AGENTS.md`;
    - also overwrite `CLAUDE.md` and `GEMINI.md`;
    - delete the old `agents/BOB_AGENTS.md`;
    - project facts belong in `agents/PROJECT.md`.

    **Owner decision (2026-12-18, supersedes earlier backup drafts):** make **no backup at all**. Install and update overwrite all three files. Git is the backup, and owners restore from git.
*   **Status**: Draft — Smith CHANGES REQUESTED; story half revised for R1–R5 (Cypher, 2026-12-18); awaiting Morpheus §5 update, then Smith re-check of R1–R4

## Goal

Today an agent landing in a bobp project reads a short root `AGENTS.md` that only points at
`agents/BOB_AGENTS.md`. Models often never follow that pointer, so they work without the state,
handoff and delegation rules. After this change, the operating rules sit in the files each harness
loads by itself at session start: `AGENTS.md` for Codex, `CLAUDE.md` for Claude Code and
`GEMINI.md` for Gemini CLI. No model has to choose to open a second file. bobp owns all three
files outright. Anything an owner wrote in them is recovered from git, and project facts live in
`agents/PROJECT.md`.

## Assumptions made for the owner

1. Overwrite is unconditional. bobp does not check who wrote an existing `AGENTS.md`, `CLAUDE.md` or `GEMINI.md`, and makes no `.bak` file (owner decision).
2. `agents/BOB_AGENTS.md` is deleted. It was always bobp-owned, and `bobp update` already overwrote hand edits to it (`agents/PROJECT.md`, "Do not touch").
3. If a root `AGENTS.md`, `CLAUDE.md` or `GEMINI.md` is a directory, bobp leaves it alone and reports it as skipped (today's behaviour for `AGENTS.md`). If one is a symlink, bobp replaces the link itself and never reads or writes its target.
4. Two passages now in root `AGENTS.md` keep their current wording and are merged into the single rules text, not dropped: the `bob-init`/`unpack` session-start instruction and the "Delegate to Persona Subagents" standing request.

---

## STORY-AGS-1: The full operating rules are in root AGENTS.md
**Owner:** Neo (code), Bob (rules text)

**As an** owner running any harness in a bobp project,
**I want** root `AGENTS.md` to contain the complete Bob Protocol operating rules,
**so that** an agent follows them from session start without having to open another file.

### Acceptance Criteria
1. After `bobp install <dir>` on an empty directory, `<dir>/AGENTS.md` contains every section of today's `agents/BOB_AGENTS.md`: State Management Protocol, Shared Persona Baseline, The Team (including "Delegate to Persona Subagents"), the persona table, and Core Operational Principles 1–11.
2. The same `AGENTS.md` states each of these exactly once:
   - the session-start instruction: run `bob-init`, or `unpack` when the first message is `/unpack`, `*unpack` or `*resume`;
   - the standing subagent request.
3. Every relative link in the installed `AGENTS.md` resolves to an existing file when followed from the project root. No `../` links remain from the old `agents/` location.
4. The file ends with a marker line identifying it as bobp-installed and overwritten by `bobp update`.
5. `bobp update` on a project whose `AGENTS.md` differs from the packaged text replaces it with the packaged text.
6. If `AGENTS.md` is a directory, install/update:
   - leaves it untouched;
   - prints a skip line that says what happened and what to do: `! AGENTS.md (is a directory; rules not installed — rename it and re-run bobp update)`;
   - still completes the rest of the install and exits 0.

   The same applies to `CLAUDE.md` and `GEMINI.md`, with the file's own name in the line.

---

## STORY-AGS-2: Claude Code and Gemini CLI load the same rules on their own
**Owner:** Neo · **Depends on:** STORY-AGS-1

**As an** owner using Claude Code or Gemini CLI,
**I want** `CLAUDE.md` and `GEMINI.md` written by bobp,
**so that** those harnesses load the operating rules at session start exactly as Codex does from `AGENTS.md`.

### Acceptance Criteria
1. After `bobp install`, root `CLAUDE.md` and `GEMINI.md` both exist. Each contains, in this order:
   - one plain sentence, with no `@` character in it, saying that the harness (named: "Claude Code" or "Gemini CLI") loads the Bob Protocol rules from AGENTS.md through the import line below, that the file is generated by bobp and replaced on every `bobp update`, and that project facts go in `agents/PROJECT.md`;
   - the import line `@AGENTS.md`;
   - the bobp-installed marker line.
2. Starting a Claude Code session in the project puts the full operating rules into its loaded memory, without the agent opening any file. Check this with `/memory`, or by asking the agent to quote principle 11. (Content form: `@AGENTS.md` import, see Architecture §9 Q1.)
   - Double-load pass condition (live check V-2): Trin records whether the rules appear once or twice in Claude Code's `/memory`. Once: PASS. Twice: PASS only after the owner accepts it (OD-2); until then the AC is open, not failed.
3. Starting a Gemini CLI session in the project does the same (visible via `/memory show`).
4. All three harnesses see identical rules text. Changing the packaged rules and running `bobp update` changes what all three see.
5. If an older bobp left a legacy `GEMINI.md` symlink into `agents/`, the new file replaces it and no dangling link remains.

---

## STORY-AGS-3: Existing AGENTS.md, CLAUDE.md and GEMINI.md are overwritten, without backup
**Owner:** Neo · **Depends on:** STORY-AGS-1, STORY-AGS-2

**As an** owner adopting bobp in an existing repo,
**I want** bobp to overwrite any existing `AGENTS.md`, `CLAUDE.md` or `GEMINI.md`, and to tell me so,
**so that** the rules are always current, and I know to recover my old text from git and move my project facts into `agents/PROJECT.md`.

### Acceptance Criteria
1. When install/update finds a regular file at one of the three names and its content differs from the packaged text, it replaces the file with the packaged text. This happens whoever wrote the file.
2. bobp creates no `*.bak`, `*.bak.<n>` or other backup file, and leaves any existing `.bak` file untouched.
3. Each overwrite appears in the action list as a change line (`~ CLAUDE.md`). The root-rules lines are the last lines of the action list.
4. If any root file was replaced, an overwrite notice is printed. It:
   - names only the files actually replaced in this run (not all three when only one changed);
   - leads with what happened, for example: `Replaced CLAUDE.md, GEMINI.md with the Bob Protocol rules. bobp owns AGENTS.md, CLAUDE.md and GEMINI.md and rewrites them on every update.`;
   - prints immediately after the `Apply complete:` totals line and before the Codex note;
   - gives the exact recovery command for the first replaced file, phrased conditionally so it never promises recovery for an untracked file or uncommitted edits: `If it was committed, recover your previous text from git:  git show HEAD:CLAUDE.md`;
   - says `Keep project facts in agents/PROJECT.md (bobp never rewrites it).`;
   - names the preview command for next time: `Preview this next time with: bobp update <dir> --dry-run`.
5. `bobp update <dir> --dry-run` (which also works on a never-installed directory) lists every root file it would create or replace and writes nothing. If any would be replaced, it prints a dry-run notice, after the `Plan:` totals line and before the Codex note, that:
   - names only the files that would be replaced, for example: `Will replace CLAUDE.md, GEMINI.md with the Bob Protocol rules. bobp owns AGENTS.md, CLAUDE.md and GEMINI.md and rewrites them on every update.`;
   - tells the user to act first: `Commit these files first, or copy out anything you want to keep, then move project facts to agents/PROJECT.md.`;
   - makes no claim that the text can be recovered from git.

   `bobp install` has no `--dry-run` today (it exits 2). Option for Morpheus: add `bobp install <dir> --dry-run` with the same plan and notice; if he does, this AC applies to it too. If he does not, no story text or hint may mention `bobp install --dry-run`.
6. A symlink at one of the three names is replaced as a link; its target is not read, copied or modified.
7. A file that already matches the packaged text is not rewritten and produces no output line, and no notice is printed when nothing was replaced.
8. Untracked or uncommitted root files: **pending owner decision OD-1** (see Smith Review). Until the owner decides, behaviour is as designed: overwrite, with the conditional notice in AC 4.

---

## STORY-AGS-4: agents/BOB_AGENTS.md is retired everywhere
**Owner:** Neo (code), Bob (skills/personas text) · **Depends on:** STORY-AGS-1

**As an** agent working in a bobp project,
**I want** every instruction that sent me to `agents/BOB_AGENTS.md` to send me to `AGENTS.md`,
**so that** I am never pointed at a file that no longer exists.

### Acceptance Criteria
1. `bobp update` on a project with an old `agents/BOB_AGENTS.md` deletes it and lists the removal in its output.
2. After `bobp update .` in this repo, a search for `BOB_AGENTS` returns no matches in any of these:
   - `bobp/templates/`
   - `.agents/skills/`
   - `.claude/agents/`, `.codex/agents/` and `.gemini/agents/`
   - `agents/docs/` and `agents/templates/`
   - root `AGENTS.md`, `CLAUDE.md` and `GEMINI.md`
3. The remaining `BOB_AGENTS` matches in `bobp/tools/` and `tests/` exist only to remove or test removal of the retired file.
4. `bob-init` and `unpack` Step 0 tell the agent to read root `AGENTS.md` in full.
5. `bobp install` on a fresh directory never creates `agents/BOB_AGENTS.md`.
6. `bobp diff`, `bobp update` and `bobp pull` treat root `AGENTS.md`, `CLAUDE.md` and `GEMINI.md` as the bobp-owned rules files and no longer reference `agents/BOB_AGENTS.md`. (No `bobp uninstall` command exists.)

---

## STORY-AGS-5: Running update again changes nothing
**Owner:** Trin (verification) · **Depends on:** STORY-AGS-1..4

**As an** owner who runs `bobp update` routinely,
**I want** a repeated update to be a no-op,
**so that** I get no churn in git.

### Acceptance Criteria
1. If `bobp update .` runs twice in a row, the second run reports zero created, replaced or removed files.
2. `bobp diff .` reports no drift for `AGENTS.md`, `CLAUDE.md` or `GEMINI.md` after an update.
3. All three files are written UTF-8 with LF line endings on Windows and Linux. On Windows, the second run does not rewrite them because of line endings (including a `core.autocrlf` CRLF checkout).
4. In this repo, `uv run bobp update .` followed by `uv run bobp diff .` is clean, and `bobp make test` passes.
5. Source-only edits (owner rule): every change for STORY-AGS-1..5 is made in the template sources (`bobp/templates/...`), the Python generators (`bobp/tools/`) and `tests/`. No installed artifact is hand-edited; installed artifacts change only through `uv run bobp update .`, after which `uv run bobp diff .` reports zero drift. The installed artifacts are:
   - `.agents/skills/`
   - `.claude/agents/`, `.codex/agents/` and `.gemini/agents/`
   - root `AGENTS.md`, `CLAUDE.md` and `GEMINI.md`
   - `agents/BOB_AGENTS.md`
   - `agents/docs/` and `agents/templates/`
   - `agents/bob/HELP.md`

---

## Out of Scope
- Backups of any kind, and any detection of whether a file was written by the owner or by bobp (owner decision: git is the backup).
- Merging owner text into the generated files. Moving facts into `agents/PROJECT.md` is the owner's job.
- Other harness instruction files (`.cursorrules`, `.github/copilot-instructions.md`, `CHATGPT.md`, `AGENT.md`), beyond the existing legacy-symlink cleanup.
- Subdirectory or user-global instruction files (`~/.claude/CLAUDE.md`, `~/.gemini/GEMINI.md`, nested `AGENTS.md`).
- A `bobp uninstall` command.
- Changing the content of the operating rules beyond moving them, merging the root pointer text, and fixing links and paths.
- Editing `agents/PROJECT.md` in this repo (owner-owned). It still names `agents/BOB_AGENTS.md` and needs an owner or Oracle edit after this lands.
- Version bump, commit and release.

## Open Questions
1. **CLAUDE.md / GEMINI.md content: full copy or one-line `@AGENTS.md` import?** Resolved by Morpheus: import (Architecture §9 Q1). The owner should confirm that an import the harness expands satisfies "directly".
2. ~~`bobp uninstall` and backups~~: withdrawn. There are no backups, and no uninstall command exists.
3. ~~How bobp recognises "bobp wrote this"~~: withdrawn. Overwrite is unconditional, so no detection is needed.
4. **Size limits:** resolved by Morpheus (Architecture §9 Q4). A test guard caps the template at 24 KiB, below Codex's 32 KiB limit.

## Needs owner decision
- **OD-1 (pending):** protect untracked/uncommitted root files? Options (a) as designed, (b) refuse on untracked files unless `--force`, (c) refuse on untracked and dirty files. Smith recommends (b). Not decided here.
- **OD-2 (pending V-2):** if Claude Code loads the rules twice, keep the `CLAUDE.md` stub or ship none.
- Confirm the `@AGENTS.md` import for `CLAUDE.md` and `GEMINI.md` (Q1).
- Allow edits outside the source-only list to repo docs that name `agents/BOB_AGENTS.md`. These are not installed copies:
  - `README.md:98`, which also gives stale Gemini `context.fileName` advice;
  - `docs/SDLC.md:104` (Tank);
  - `agents/PROJECT.md` (owner or Oracle).

---

## Architecture (Morpheus)

*   **Status**: Draft — revised for Smith R1–R5; awaiting Smith re-check of R1–R4
*   **Author**: Morpheus
*   **Last Updated**: 2026-12-18
*   **Scope**: Tier 2 architecture for STORY-AGS-1..5 (revised for the owner's no-backup decision and Smith review)

### 1. Executive Summary

The rules move out of `agents/BOB_AGENTS.md` into one packaged template, which is installed as root
`AGENTS.md`. Root `CLAUDE.md` and `GEMINI.md` become short stubs that import it with `@AGENTS.md`,
so each harness loads the rules and there is still only one copy of the text. The existing
`ensure_root_agents_md()` in `_skill_layout.py` is generalised into `place_root_rules()`, which
drives a three-row data table. It overwrites each file unconditionally: no backup, and no check of
who wrote the file. `agents/BOB_AGENTS.md` joins `RETIRED_FILES`, so the existing `place_files`
removal path deletes it.

- **Goals:**
  - rules load at session start in all three harnesses;
  - the rules text has a single source;
  - a second update changes nothing.
- **Non-goals:**
  - backups or ownership detection (owner decision);
  - a `bobp uninstall` command;
  - inventory changes;
  - any edit to `_hook_layout.py`.

### 2. System Context & Boundaries

- **Actors:** the owner runs `bobp install`, `update`, `diff` and `pull`. At session start, each harness reads its own root file:
  - Codex reads `AGENTS.md`;
  - Claude Code reads `CLAUDE.md` and expands `@` imports;
  - Gemini CLI reads `GEMINI.md` and expands `@` imports.
- **Trust boundary:** the three root files and `agents/BOB_AGENTS.md` are input the project controls. Any of them may be a symlink or a directory. The existing rules still apply (SEC-006): bobp never writes through a link, and it writes by atomic rename (`write_text_safely`). Because bobp no longer reads a user file in order to back it up, reading existing content is limited to a no-follow, bounded comparison with the packaged text.
- **Ownership:** bobp owns all three root files outright. Project facts belong in `agents/PROJECT.md`, which bobp never rewrites. Git is the owner's recovery path.
- **Observation (live, this session):** this Claude Code build loaded root `AGENTS.md` as project instructions even though no `CLAUDE.md` exists. If it also expands `@AGENTS.md` from `CLAUDE.md`, it may load the rules twice: about 3k extra tokens of identical content. Trin checks this live (V-2). It does not change the design.

### 3. Component Architecture

| Component | Responsibility | Inputs | Outputs |
|---|---|---|---|
| `bobp/templates/root/AGENTS.md.txt` (new; replaces `bobp/templates/agents/BOB_AGENTS.md`) | Full rules text. Today's `BOB_AGENTS.md` gains, at the top, the session-start instruction and the standing subagent request. Every link becomes root-relative (`.agents/skills/...`, `agents/templates/...`, `agents/PROJECT.md`, `docs/SDLC.md`). A header line says the file is generated and that project facts go in `agents/PROJECT.md`. The file ends with the marker line. | Bob edits it | Text installed as root `AGENTS.md` |
| `bobp/templates/root/CLAUDE.md.txt` and `GEMINI.md.txt` (new) | Import stub, three parts in this order (STORY-AGS-2 AC 1). First, one plain sentence with no `@` character: "Claude Code loads the Bob Protocol rules from AGENTS.md through the import line below. This file is generated by bobp and replaced on every bobp update; put project facts in agents/PROJECT.md." (`GEMINI.md` says "Gemini CLI".) Second, a blank line and `@AGENTS.md`. Third, a blank line and the marker line. There is one file per harness so the two can diverge if a live check fails (Q1). | — | Installed as root `CLAUDE.md` and `GEMINI.md` |
| `bobp/tools/_skill_layout.py` (changed) | `ROOT_RULES = (("AGENTS.md", "AGENTS.md.txt"), ("CLAUDE.md", "CLAUDE.md.txt"), ("GEMINI.md", "GEMINI.md.txt"))`. `plan_root_rules()` classifies each name without writing anything. `place_root_rules()` applies that plan; it replaces `ensure_root_agents_md()` and `place_bob_agents_md()`. `diff_root_rules()` and `root_rules_notice()` are added. `ROOT_AGENTS_POINTER_TEXT` and `BOB_AGENTS_MD` are removed. `"agents/BOB_AGENTS.md"` is added to `RETIRED_FILES`. | project path, template dir, `dry_run` | plan; `list[Action]`; notice lines |
| `bobp/tools/_bob_manage.py` (changed) | Calls the plan in `_preflight` (the OD-1 seam, §5). Prints the overwrite notice after the totals line and before the Codex note. Updates `diff`, `pull` and `_bobp_written_files`. `install()` gains `dry_run`. | — | stdout |
| `bobp/tools/bob_install.py` (changed) | Adds `--dry-run` (decision below). | argv | — |
| `agents/.bobp-inventory` (no change) | Root files are not recorded in it: the set is a fixed constant, and the inventory parser stays limited to `agents/`, skill and subagent paths, so the SEC-005 surface is unchanged. The retired file is removed through `RETIRED_FILES`. | — | — |

A new module is not justified. With no backup or ownership detection, the logic is about 30 lines
and sits where `ensure_root_agents_md()` lives today.

### 4. Critical Flow: `bobp install|update <dir>` (root rules step)

1. `_preflight` calls `plan_root_rules(target, tmpl)`. For each `ROOT_RULES` row it returns one of:
   - `current`: a regular file equal to the packaged text after CRLF→LF normalisation;
   - `directory`;
   - `create`: nothing is there;
   - `replace`: anything else, including a symlink or a legacy `GEMINI.md` link.

   It then calls `check_overwrite_policy(target, replace_names, force)`, the OD-1 seam (§5), before anything is written.
2. `remove_legacy_links` runs first in the write phase, as it does today, so a legacy `GEMINI.md -> agents/...` link is gone before step 4 (STORY-AGS-2 AC 5).
3. `place_files` removes `agents/BOB_AGENTS.md`, because it is in `RETIRED_FILES`. The output shows `- agents/BOB_AGENTS.md`.
4. `place_root_rules` applies the plan, **last in the action list** (after hooks, `place_files` and the old-records cleanup), so the root-rules lines sit directly above the totals (STORY-AGS-3 AC 3):
   - `current`: no action and no line;
   - `directory`: `skipped`, with the note `is a directory; rules not installed — rename it and re-run bobp update` (STORY-AGS-1 AC 6);
   - `create`: `create`;
   - `replace`: `replace`. `write_text_safely` writes LF UTF-8 by atomic rename, which replaces a link without reading or touching its target.

   The plan is recomputed here, not reused from preflight, because `remove_legacy_links` may have changed a name since then.
5. `_update` prints, in this order:
   - the action list;
   - the `Apply complete:` or `Plan:` totals line;
   - the overwrite notice from `root_rules_notice(replaced, dry_run)`, only if at least one file was replaced (STORY-AGS-3 AC 4–5);
   - the existing `.gitignore` lines;
   - the Codex note.

On a second run every file is `current`, so this step prints nothing and no notice appears (STORY-AGS-3 AC 7, STORY-AGS-5).

**Re-ordering note for Neo:** today `_print_lines(render(...))` already emits the totals line, and the
`.gitignore` lines and Codex note follow it. Insert the notice directly after the `render` output.
Move `ensure_root_agents_md`'s successor from its current position (before `remove_old_records`) to
after `_old_makefiles.remove_old_makefiles`.

### 5. Interface Specifications

- **`bobp install|update` action lines:** these use the existing `render` symbols, with no new kind. Totals are unchanged.
  - `+ CLAUDE.md` — create;
  - `~ AGENTS.md` — replace;
  - `! AGENTS.md  (is a directory; rules not installed — rename it and re-run bobp update)` — skipped, exit 0;
  - `- agents/BOB_AGENTS.md` — removed.
- **Overwrite notice (apply; STORY-AGS-3 AC 4):** it follows the `Apply complete:` line and comes before the `.gitignore` lines and the Codex note. `<files>` is the replaced names, in `ROOT_RULES` order, joined with `, `. `<first>` is the first of them. `<dir>` is the target exactly as the user typed it.
  ```
  Replaced <files> with the Bob Protocol rules. bobp owns AGENTS.md, CLAUDE.md and GEMINI.md and rewrites them on every update.
    If it was committed, recover your previous text from git:  git show HEAD:<first>
    Keep project facts in agents/PROJECT.md (bobp never rewrites it).
    Preview this next time with: bobp update <dir> --dry-run
  ```
- **Overwrite notice (dry run; STORY-AGS-3 AC 5):** it follows the `Plan:` line and comes before the Codex note. It makes no claim that git can recover anything.
  ```
  Will replace <files> with the Bob Protocol rules. bobp owns AGENTS.md, CLAUDE.md and GEMINI.md and rewrites them on every update.
    Commit these files first, or copy out anything you want to keep, then move project facts to agents/PROJECT.md.
  ```
  A `create` (no file there yet) never triggers a notice. Only a `replace` does.
- **`bobp install --dry-run` (decision: add it, as Smith preferred).** A first-time adopter tries
  this flag first, and the cost is small: `bob_install.py` gains the argparse flag, and
  `install(target, force, dry_run)` passes it to `_update(dry_run=True, verb="Install")`. The
  dry-run banner uses `verb` ("previewing BobProtocol install").
  - The guard that refuses when `agents/` already exists still applies in a dry run: the same message and exit 1, so a preview matches the real outcome.
  - STORY-AGS-3 AC 5 therefore applies to `bobp install <dir> --dry-run` too.
  - The apply notice keeps `bobp update <dir> --dry-run` as its preview command, because after the first install the owner runs update.
- **OD-1 seam, `check_overwrite_policy(target, replace_names, force)`.** Preflight calls it with
  the names planned for `replace` that are **regular files**. A symlink or legacy link is never
  owner text. Either OD-1 answer slots in here, with no change to the flow or the output above:
  - **(a), as designed:** a no-op that returns at once. No subprocess, no new flag.
  - **(b) or (c):** one `git -C <target> ls-files --error-unmatch` / `git status --porcelain -- <names>` call, run with an argument list, no shell, a timeout, and `GIT_*` variables cleared. Not a git repo, or a file untracked (and for (c) also dirty), makes it raise `ConfirmationRequired`. The CLI maps that to exit 2 with `refusing to replace untracked <name>; commit it or re-run with --force`, and nothing is written.
    - `update` gains `--force`. `install --force` gains this extra meaning, so its help text must say so.
    - A dry run never refuses; it lists the files it would refuse to replace.
    - Switch reviews the subprocess call.
- **`bobp diff`:** for each root file it prints `Only in template: <name>` or `Files differ: <name>`, comparing after CRLF→LF normalisation. `agents/BOB_AGENTS.md` is no longer diffed.
- **`bobp pull <src>`:** copies the peer's `AGENTS.md` when it is a regular file under `MAX_AGENTS_MD_BYTES` (same guard as the old `BOB_AGENTS.md` handling). `CLAUDE.md` and `GEMINI.md` are fixed stubs, so pull leaves them alone.
- **Exit codes:** unchanged (0 success, 1 layout error, 2 usage or confirmation required). The directory case is a skip, not an error. Exit 2 gains the OD-1 refusal only if the owner picks (b) or (c).
- **Marker line:** `<!-- Installed by bobp and overwritten by `bobp update`. -->`, unchanged since 5ec06d7. It ends all three files and serves only as a notice to humans and agents. No code reads it.

### 6. Failure Modes & Security

| Failure Mode | Trigger | Behaviour | User impact | Blast radius |
|---|---|---|---|---|
| Owner text in a root file | Owner wrote their own `AGENTS.md`, `CLAUDE.md` or `GEMINI.md` | Overwritten; the overwrite notice names the file (STORY-AGS-3 AC 4) | If the file was committed, the owner recovers it with `git show HEAD:CLAUDE.md` | That file. Accepted by owner decision. |
| Root name is a directory | User layout | `skipped` | `! AGENTS.md  (is a directory; rules not installed — rename it and re-run bobp update)`; install continues, exit 0 | That file; that harness gets no rules |
| Root name is a symlink | User layout or hostile clone | Link replaced; target never read | `~ GEMINI.md` | Nothing outside the project (SEC-006) |
| Write fails | Read-only file system, permissions | `OSError` → `SkillLayoutError` → exit 1. Today's `_check_writable_root` preflight already catches most cases. | Error names the file | Earlier steps of this update are already applied, the same as any write error today |
| CRLF checkout (`core.autocrlf`) | Windows git | Compared after LF normalisation, so nothing is rewritten | No churn (STORY-AGS-5 AC 3) | None |
| Untracked or uncommitted owner file | Owner never committed their `CLAUDE.md`, or has unsaved edits in it | **OD-1 (a):** overwritten. The notice's "If it was committed" wording does not promise recovery. **OD-1 (b)/(c):** refused before any write, exit 2, unless `--force` is given. | (a): text lost; a `--dry-run` preview beforehand says "Commit these files first". (b)/(c): one re-run. | That file. The residual risk depends on the OD-1 answer. |
| `git` missing or slow (OD-1 (b)/(c) only) | No git on PATH, or a huge repo | Timeout or `FileNotFoundError` is treated as "not verifiable" → refuse unless `--force` | Message names `--force` | None; nothing is written |

**Security:** there is no new read path beyond a bounded, no-follow compare, no new write primitive,
no inventory change, no subprocess or network access, and no global config. A Switch review is
not required under OD-1 (a). Under (b) or (c), the single `git` subprocess (§5) needs a Switch review.

### 7. Stack & Build Impact

The change uses only the Python standard library. It adds no dependency, runtime, Make target or
language. **Build-environment check: No**, so there is no Tank Phase 0.

`bobp/templates/root/` is already covered by the package-data glob `templates/**/*`. The `.txt`
suffix follows the `SKILL.md.txt` precedent: no harness picks up a nested `AGENTS.md` or
`CLAUDE.md` while agents work inside `bobp/templates/`.

### 8. Exact Change List (Neo; rules text by Bob)

**Templates (Bob):**

1. `git mv bobp/templates/agents/BOB_AGENTS.md bobp/templates/root/AGENTS.md.txt`, then:
   - move the session-start and standing-request paragraphs to the top, each stated once;
   - change "See ... there" to "below";
   - rewrite every `../` link to a root-relative link;
   - add the generated-file and `agents/PROJECT.md` header line;
   - end the file with the marker line.
2. Add `bobp/templates/root/CLAUDE.md.txt` and `bobp/templates/root/GEMINI.md.txt`. Each contains, in this order, with blank lines between: the plain sentence from §3 (naming the harness, with no `@`), `@AGENTS.md`, and the marker line.
3. Remove `BOB_AGENTS` from the 18 template files that `grep -rl BOB_AGENTS bobp/templates` finds:
   - **The 10 `*/PERSONA.md` "Mandatory Protocol" lines** (bob, cypher, morpheus, mouse, neo, oracle, smith, switch, tank, trin): change to "Read root `AGENTS.md`".
   - **`skills/bob-init/SKILL.md.txt` (lines 11, 24, 43, 66) and `skills/unpack/SKILL.md.txt` (lines 11, 38):** Step 0 becomes "read root `AGENTS.md` in full". Drop the phrase "root AGENTS.md only links to it".
   - **`skills/bloop`, `skills/bob-protocol` and `skills/personas` (`SKILL.md.txt`):** change "in `agents/BOB_AGENTS.md`" to "in root `AGENTS.md`".
   - **`skills/bob-tools/SKILL.md.txt` line 32:** the pull row.
   - **`skills/doc/SKILL.md.txt` line 40:** the onboarding path becomes `README.md → AGENTS.md → skills/templates`.
   - **`docs/BOB_PROTOCOL.md` lines 105–106 and 177:** the file tree and the install description.

**Generators (Neo):**

4. Changes to `bobp/tools/_skill_layout.py`:
   - Remove these: `BOB_AGENTS_MD` (line 576), `ROOT_AGENTS_POINTER_TEXT` (lines 577–590), `place_bob_agents_md` (lines 604–634), and the `BOB_AGENTS_MD` entry in the `preflight` symlink check (line 151).
   - Replace `ensure_root_agents_md` (lines 637–648) with `place_root_rules` and add `diff_root_rules`.
   - Remove the exclusion at line 461 in `package_files`.
   - Add `"agents/BOB_AGENTS.md"` to `RETIRED_FILES`.
5. Changes to `bobp/tools/_bob_manage.py`:
   - line 131 (`_bobp_written_files`): replace `BOB_AGENTS_MD` with `CLAUDE.md` and `GEMINI.md`;
   - line 76 (`_preflight`): call `plan_root_rules` and `check_overwrite_policy`, which is a no-op until OD-1 is decided;
   - lines 251–252 (`_update`): one `place_root_rules` call, moved to after `remove_old_makefiles`. Print the notice right after the `render` output, before the `.gitignore` lines and the Codex note (§4 step 5);
   - lines 193–204 (`install`): add a `dry_run` parameter. Keep the `agents/`-exists guard. Pass `verb` into the dry-run banner;
   - lines 319–326 (`pull`): copy `AGENTS.md` instead;
   - lines 396–401 (`diff`): call `diff_root_rules`.
   - `bobp/tools/bob_install.py`: add `--dry-run` (help text: "Preview the install; write nothing").
6. **`_hook_layout.py`: no change.** The only overlap is textual, in `_bob_manage._update`, if Neo's current `settings.local.json` work touches it (for example `fix_gitignore(extra_paths=...)`). Mouse should sequence that task first.

**Tests (Neo writes; Trin verifies):**

7. `tests/test_legacy_migration.py`: rewrite line 90 and lines 249–291 for root rules. Cover these cases:
   - create on an empty directory;
   - overwrite of arbitrary owner text with no `.bak` created;
   - an existing `.bak` left untouched;
   - a directory skipped;
   - a symlink replaced with its target untouched;
   - the legacy `GEMINI.md` link replaced;
   - the apply notice names only the replaced files, uses the first replaced file in `git show HEAD:<first>`, and prints after `Apply complete:` and before the Codex note;
   - the dry-run notice (`Will replace ...` / `Commit these files first ...`) for both `update --dry-run` and `install --dry-run`, with no writes and no git-recovery claim;
   - no notice when there are only creates, or nothing changed;
   - the directory-skip line text, with exit 0;
   - the stub text order: the `@`-free sentence, then `@AGENTS.md`, then the marker;
   - `install --dry-run` over an existing `agents/` refuses with exit 1, the same as a real install;
   - `agents/BOB_AGENTS.md` removed;
   - CRLF idempotency;
   - a second update producing no actions.
8. `tests/test_permissions.py` line 16 and `tests/test_role_migration.py` line 117: replace the path.
9. `tests/test_skill_spec.py`:
   - Lines 186, 256 and 283: point at `bobp/templates/root/AGENTS.md.txt` or root `AGENTS.md`.
   - Add a stale-path test that fails on `BOB_AGENTS` in templates and installed copies (STORY-AGS-4 AC 2).
   - Add the Codex size guard (Q4).

**Sync:** `uv run bobp update .` then `uv run bobp diff .` must show zero drift. In this repo it:
- creates `CLAUDE.md` and `GEMINI.md`;
- replaces `AGENTS.md`;
- removes `agents/BOB_AGENTS.md`.

**Live verification (Trin, STORY-AGS-2 AC 2–3):**
- **V-1:** Gemini `/memory show` contains principle 11.
- **V-2:** Claude Code `/memory` shows the `AGENTS.md` import. Record whether the rules appear once or twice. Pass condition: STORY-AGS-2 AC 2; twice stays open until OD-2 is decided.
- **V-3:** Codex loads `AGENTS.md` without truncation.

### 9. Answers to Open Questions

1. **Import vs full copy: import** (agree with Cypher). Claude Code and Gemini CLI both expand `@file` when they load memory, so the harness does the inlining. One source means no drift.

   Each harness has its own stub file. If V-1 or V-2 fails, that harness alone switches to a full copy rendered from the same template, through a per-row flag in `ROOT_RULES`, with no architecture change. The owner should confirm this approach satisfies "directly".
2. **`.bak` on uninstall: withdrawn.** The owner decided there are no backups, and no `bobp uninstall` exists. `bobp clean` keeps today's behaviour.
3. **Recognising bobp's own output: not needed.** Overwrite is unconditional, so the marker line is only a notice and no code parses it. This also removes the legacy-text list I had proposed.
4. **Codex size guard:** the rendered `AGENTS.md` is about 12.7 KB: `BOB_AGENTS.md` is 11,378 B, plus about 1.3 KB of moved pointer text. That is roughly 39% of Codex's default 32 KiB `project_doc_max_bytes`.

   Codex counts every `AGENTS.md` along the directory chain against that one budget. So a test in `test_skill_spec.py` asserts the template is ≤ `ROOT_RULES_BUDGET_BYTES = 24 * 1024`, which leaves headroom for nested project `AGENTS.md` files. On failure, the message names both the budget and the Codex limit.

### 10. ADRs & Debt

- **ADR-AGS-1:** One rules template installed as root `AGENTS.md`, with `@AGENTS.md` import stubs for `CLAUDE.md` and `GEMINI.md`. Rejected alternative: three full copies, which drift and triple the review surface.
- **ADR-AGS-2:** Unconditional overwrite with no backup and no ownership detection (owner decision, 2026-12-18). Git is the recovery path. The overwrite notice names the replaced files and gives a conditional `git show` command, and `--dry-run` previews the overwrite (§5). OD-1 may add a refusal on untracked files (ADR-AGS-6).
  - Accepted risk: an owner file that was never committed is lost.
  - Rejected alternatives: `.bak`, numbered `.bak.<n>`, and a one-time `.bak`.
- **ADR-AGS-3:** Root files stay out of `agents/.bobp-inventory`. The set is a fixed constant, and keeping them out leaves the SEC-005 parser surface unchanged.
- **ADR-AGS-4:** Comparison is CRLF-normalised for the root rules files, which avoids churn on a Windows `core.autocrlf` checkout.
- **Debt:** other packaged files still compare as exact bytes, so a CRLF checkout could churn them. This is out of scope; it needs a follow-up on the Windows portability board.
- **ADR-AGS-5:** Add `bobp install --dry-run` (Smith R1, preferred option). It is the flag a first-time adopter reaches for. It reuses `_update(dry_run=True)` and keeps the existing `agents/` guard, so the preview matches the real result. Rejected alternative: documenting `bobp update <dir> --dry-run` as the only install preview, which is not discoverable.
- **ADR-AGS-6:** The OD-1 seam is a single `check_overwrite_policy()` called in preflight on regular files planned for `replace`. Answer (a) makes it a no-op. Answers (b) and (c) fill it with one bounded `git` call and an exit-2 refusal unless `--force`. The flow and the notice wording stay the same either way. **The decision stays with the owner.**
- **Debt:** Claude Code may load the rules twice (§2). OD-2 decides after V-2 whether to keep the `CLAUDE.md` stub. Dropping it means removing one row from `ROOT_RULES` and adding a step that removes the installed stub. `RETIRED_FILES` can't do that removal, because it only handles paths under `agents/`.

---

## Smith Review (`*user review`, Tier 2 gate) — 2026-12-18

**Verdict (re-check of R1–R4): APPROVED.** Cypher and Morpheus applied R1–R4 (and R5) cleanly across the story ACs and Architecture §§3–6, §8, and §10. Ready for `@Mouse *sm plan`.

- `rubric STORIES: OUT=PASS TEST=PASS FAIL=PASS SCOPE=PASS SIZE=PASS DESIGN=PASS`
- `rubric ARCH: BOUND=PASS FLOW=PASS FAIL=PASS USER=PASS DECS=PASS FEAS=PASS`

### Re-check Result (2026-12-18, scoped to R1–R4 + R5)

- **R1 (PASS):** `bobp install --dry-run` added per ADR-AGS-5 (`bob_install.py` + `install(dry_run=True)` keeping the existing `agents/` exit-1 guard) and covered by STORY-AGS-3 AC 5 and §8 tests; apply notice prints `Preview this next time with: bobp update <dir> --dry-run` (STORY-AGS-3 AC 4, §5).
- **R2 (PASS):** Overwrite notice names only replaced files, leads with what happened, prints immediately after `Apply complete:` / `Plan:` and before `.gitignore` and the Codex note, keeps root-rules lines last in the action list, and gives `git show HEAD:<first>` (STORY-AGS-3 AC 3–5, AC 7; §4 steps 4–5; §5; §8).
- **R3 (PASS):** Apply notice phrases git recovery conditionally (`If it was committed, recover your previous text from git:  git show HEAD:<first>`), dry-run notice instructs `Commit these files first...` with no git-recovery claim, and pending OD-1 is represented cleanly in STORY-AGS-3 AC 8, `Needs owner decision`, and the preflight `check_overwrite_policy()` seam (ADR-AGS-6, §5–§6).
- **R4 (PASS):** `CLAUDE.md` and `GEMINI.md` stubs place the `@`-free explanatory sentence before `@AGENTS.md` and the marker (STORY-AGS-2 AC 1, §3, §8); STORY-AGS-2 AC 2 and V-2 define an explicit double-load pass condition (once = PASS; twice = open until owner decides OD-2).
- **R5 (PASS):** Directory-skip line updated to `(is a directory; rules not installed — rename it and re-run bobp update)` with exit 0 across STORY-AGS-1 AC 6, §4, §5, §6, and §8.

Pending owner decisions (**OD-1**, **OD-2**, Q1 confirmation, and README/SDLC/PROJECT doc edits) remain cleanly represented and do not block sprint planning. If the owner chooses OD-1 (b) or (c), `@Switch` reviews the `git` subprocess call in `check_overwrite_policy()`.

### Initial Review Notes (superseded by re-check above)

Initial verdict was **CHANGES REQUESTED** (`STORIES: TEST=FAIL FAIL=FAIL`, `ARCH: USER=FAIL`) on R1–R4 below:

### Evidence (live, `uv run bobp`, scratch repos under `build/`, since deleted)

- `uv run bobp update . --dry-run` → exit 0, `No changes.` (today's style: `+`/`~`/`-` lines, then a `Plan:` line, then a Codex note).
- `uv run bobp install <dir> --dry-run` → **exit 2, `unrecognized arguments: --dry-run`**. `bobp install` has no dry-run flag.
- `uv run bobp update <fresh dir> --dry-run` on a never-installed directory that has a hand-written `AGENTS.md` → exit 0, full plan, `~ AGENTS.md`, writes nothing. This already works as an install preview, but nothing tells the user it exists.
- `uv run bobp install <git repo with committed hand-written AGENTS.md>` → the overwrite appears as `~ AGENTS.md` on **line 100 of 100 action lines**, after 99 `+` lines, with no hint. The user's text was replaced and nothing on screen said so in words. After this change, `~ CLAUDE.md` and `~ GEMINI.md` will be buried in the same way.
- This Claude Code session loaded root `AGENTS.md` natively as project instructions, with no `CLAUDE.md` present. This confirms Morpheus's §2 observation: a `CLAUDE.md` stub that imports `@AGENTS.md` can load the rules twice.

### Findings

**R1 (blocking; STORIES TEST): STORY-AGS-3 AC 4 cites a flag that does not exist.** `bobp install --dry-run` exits 2. The smallest correction is to reword AC 4 to "`bobp update <dir> --dry-run` (which works on a never-installed directory) lists every root file ...". Better UX, and a small scope addition that Morpheus decides: add `--dry-run` to `bobp install`, since that is the flag a first-time adopter will try. In either case, add an AC: `bobp install`, when it is about to replace a root file, prints the preview command in its hint (see R2), so the user learns about it for next time.

**R2 (blocking; ARCH USER): the overwrite notice must name the files and sit where it is read.** A bare `~ CLAUDE.md` among about 100 lines is not a warning. Required changes to STORY-AGS-3 AC 3 and §5:
- The hint names the files actually replaced. It does not list all three when only one changed.
- It prints immediately after the `Apply complete:` / `Plan:` totals line and **before** the Codex note, so the last thing on screen is not an unrelated note. The root-rules `~` lines stay last in the action list (as they are today), next to the hint.
- It gives the exact recovery command, not only "recover from git".
- Proposed wording (apply):
  ```
  Replaced CLAUDE.md, GEMINI.md with the Bob Protocol rules. bobp owns AGENTS.md, CLAUDE.md and GEMINI.md and rewrites them on every update.
    Recover your previous text from git:  git show HEAD:CLAUDE.md
    Keep project facts in agents/PROJECT.md (bobp never rewrites it).
  ```
- Proposed dry-run wording:
  ```
  Will replace CLAUDE.md, GEMINI.md with the Bob Protocol rules. bobp owns AGENTS.md, CLAUDE.md and GEMINI.md and rewrites them on every update.
    Commit these files first, or copy out anything you want to keep, then move project facts to agents/PROJECT.md.
  ```
- Use the plain example of the first replaced file in the `git show` line. Avoid "owned by bobp" as the opening words; lead with what happened.

**R3 (blocking; STORIES FAIL): the hint must not promise recovery it cannot deliver.** For an untracked file, or a file with uncommitted edits, "recover earlier text from git" is false, and the user learns that only after the text is gone. ADR-AGS-2 accepts the loss, which is the owner's call, but the message must be honest. Minimum correction (inside the owner decision; no backup and no ownership detection): add an AC that the hint's recovery line is phrased conditionally, "if it was committed", and the dry-run hint says "commit these files first" (as in R2). A stronger git-aware option is listed below as OD-1 for the owner.

**R4 (non-blocking; apply with R1–R3): make the stubs self-explanatory and the double load testable.**
- A person opening `CLAUDE.md` sees a bare `@AGENTS.md`. Put the sentence **before** the import line, and do not use `@` in it:
  `CLAUDE.md` → "Claude Code loads the Bob Protocol rules from AGENTS.md through the import line below. This file is generated by bobp and replaced on every bobp update; put project facts in agents/PROJECT.md." Then `@AGENTS.md`, then the marker. Do the same for `GEMINI.md`, with "Gemini CLI".
- STORY-AGS-2 AC 2 has no pass condition for the double load. Add one: "V-2 records whether the rules appear once or twice in `/memory`. Twice is accepted only if the owner confirms (OD-2)." With no pass condition, Trin cannot answer yes or no.

**R5 (non-blocking): the directory skip should say what to do.** If `AGENTS.md` is a directory, no harness gets the rules, which defeats the whole change. Change the note from `(is a directory)` to `(is a directory; rules not installed — rename it and re-run bobp update)`. Exit 0 stays as designed.

**R6 (non-blocking; supports the open owner decision): `README.md:98` becomes actively wrong.** It tells Gemini users to add `AGENTS.md` to `context.fileName` and describes the `BOB_AGENTS.md` pointer. A user following it after this lands gets a confusing setup. Recommend allowing the README edit in this sprint.

### Owner decisions surfaced by this review

- **OD-1 (protect uncommitted files?):** Morpheus recorded the loss of an untracked or uncommitted root file as an accepted risk. Options, none of which makes a backup:
  - (a) keep it as designed, with R2/R3 wording only;
  - (b) **refuse** (exit 2, "confirmation required", already in the CLI exit-code contract) when a root file to be replaced is untracked in git, or the directory is not a git repo, unless `--force` is given; a dirty tracked file only gets a per-file warning;
  - (c) refuse for both untracked and dirty files.

  Smith recommends **(b)**: it is the only case where the loss is total and certain, and refusal costs one re-run. Costs to weigh:
  - a `git` subprocess call (Switch should glance at it; §6 currently says "no subprocess");
  - `bobp update` gains a `--force` flag (`install` already has one);
  - (c) would fire on this repo's own dogfooding whenever bobp output is uncommitted, which is why Smith does not recommend it.
- **OD-2 (double load in Claude Code):** confirm with V-2. If the rules load twice, choose between keeping the `CLAUDE.md` stub (safe for Claude Code builds that do not read `AGENTS.md` natively; about 3k duplicate tokens) and shipping no stub. Smith leans to keeping the stub unless V-2 shows a real cost.
- **Already listed (Q1, README/SDLC/PROJECT edits):** Smith supports confirming both. See R6.
