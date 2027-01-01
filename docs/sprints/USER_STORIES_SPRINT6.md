# Sprint 6 User Stories: Specialized Personas (WHO) & Role Skills (HOW)

> **Sprint record (2027-01-01).** For current project behavior, see the [protocol guide](../../agents/docs/BOB_PROTOCOL.md) and [SDLC](../SDLC.md).

*   **Branch**: none — the SDLC (§6) has no sprint branch; work lands on `main` and is committed only when the user directs
*   **Source**: the owner, 2026-11-28 ("I want to think of the personas as sub agents who specialize in skills for that role... Today the Command interface does [not] give a lot of guidance [on] how the command should work and I want to fix that. but the personas are already too bloated."; chose role-based specialization `{swe, devops, qa, sec, lead, pm, sm, doc, user, prompt}` — updated `ora` → `doc` per owner `/nit` — and Option A: personas as lean subagents only, `.agents/skills/` holds only skills; `/sprint go`)
*   **Status**: Approved — Gate 1 (Smith), Gate 2 (Smith), Gate 2b (Switch) passed (2026-11-28)

## Goal

Separate **WHO** does the work from **HOW** commands are executed across Bob Protocol. The 10 personas become lean, specialized subagent definitions (`PERSONA.md` compiled to `.claude/agents/<p>.md`, `.codex/agents/<p>.toml`, and `.gemini/agents/<p>.md`) holding identity, ethical baseline, demeanor, working values, sayings, shared `agents/<p>/state.md`, owned role skill, and strict handoff boundaries. The detailed, step-by-step execution procedures for every `*prefix` command move into 10 dedicated Role Skills (`.agents/skills/{swe,devops,qa,sec,lead,pm,sm,doc,user,prompt}/SKILL.md`), replacing the old persona directories in `.agents/skills/` so the skill catalog stays at 35 focused skills with zero persona/subagent name collisions.

## Assumptions made for the owner

Owner decisions (2026-11-28):
1. Personas are **lean subagents only** (Option A) — `.agents/skills/` holds only skills (10 role skills + 25 workflow/tool skills = 35 total).
2. Role skills are organized **by role** using the 10 approved names: `swe` (Neo), `devops` (Tank), `qa` (Trin), `sec` (Switch), `lead` (Morpheus), `pm` (Cypher), `sm` (Mouse), `doc` (Oracle), `user` (Smith), `prompt` (Bob).
3. Each persona specializes in its own role skill (plus supporting workflow/tool skills) and hands off when work requires another role's skill, while sharing the single `agents/<persona>/state.md` and `agents/CHAT.md` across Claude Code, Codex, and Gemini CLI.

Decided on the owner's behalf:
4. Keep the exact shared ethical-professional baseline, demeanor, 3–5 working values, and 3–5 original unattributed sayings in every lean `PERSONA.md` so all 11 existing `bobp persona-eval` deterministic and rubric checks continue to pass without weakening quality standards.
5. `bobp update` removes old persona directories from `.agents/skills/{bob,cypher,morpheus,mouse,neo,oracle,smith,switch,tank,trin}/` **only** if they are listed in `agents/.bobp-skills` and are real directories (never symlinks, never unowned custom user skills).
6. Pure Python stdlib (`>=3.10,<4`), no new dependencies, runtimes, or Make targets.

---

## STORY-ROLE-1: 10 lean persona sources (`PERSONA.md`) compiled into 30 subagents
**Owner:** Bob (persona text), Neo (compiler wiring)

**As a** developer invoking a Bob Protocol persona subagent across Claude Code, Codex, or Gemini CLI,
**I want** each of the 10 personas to be a lean, focused subagent definition focused strictly on **WHO** the persona is, its owned role skill, and its handoff boundaries,
**so that** subagents stay uncluttered, honor strict role specialization, and load detailed command instructions on demand from their role skill.

### Acceptance Criteria
1. All 10 personas (`bob`, `cypher`, `morpheus`, `mouse`, `neo`, `oracle`, `smith`, `switch`, `tank`, `trin`) have their single canonical source at `bobp/templates/agents/<persona>/PERSONA.md` (replacing `bobp/templates/agents/<persona>/SKILL.md.txt`).
2. Each `PERSONA.md` is lean (**≤120 lines and ≤1,200 tokens**, estimated as `(chars + 3) // 4`) and contains:
   - Valid YAML frontmatter with `name` (matching directory) and `description` (≤1,024 chars, including trigger phrasing and `Commands: ...`).
   - Role mission & specialization statement.
   - `## Personality Traits & Values` containing the exact shared ethical-professional baseline, `**Role-specific demeanor:**`, and 3–5 `**Working values:**`.
   - `## Sayings` containing 3–5 original, unattributed role-fitting sayings.
   - `## Owned Skills & Handoff Boundary` naming its primary role skill (`.agents/skills/<role>/SKILL.md`), any supporting workflow/tool skills, and an explicit rule to save `agents/<persona>/state.md` and hand off via `bobp chat` whenever a task needs another role's skill.
   - `## Working Memory & State Gate` pointing to `agents/<persona>/state.md` and `agents/CHAT.md`.
3. `_subagent_layout.compile_subagents()` compiles all 10 `PERSONA.md` files into 30 real subagent files (`.claude/agents/<p>.md`, `.codex/agents/<p>.toml`, `.gemini/agents/<p>.md`) with valid YAML/TOML syntax, generated-file header, top `**Shared Working Memory:**` preamble, and zero `memory:`/`model`/`tools:`/`sandbox_mode` overrides.
4. Automated tests fail if any packaged `PERSONA.md` exceeds 120 lines or 1,200 tokens, omits required personality/sayings sections, omits its mapped role skill reference, or fails YAML/TOML compilation round-trips.
5. Failure path: if a packaged `PERSONA.md` has a missing/invalid frontmatter fence, mismatched `name`, or empty `description`, compilation raises `ValueError` naming the file and problem (zero partial writes).

---

## STORY-ROLE-2: 10 rich role skills (`swe`, `devops`, `qa`, `sec`, `lead`, `pm`, `sm`, `doc`, `user`, `prompt`)
**Owner:** Bob (skill content), Neo (spec checks)

**As an** agent or user running any `*prefix` command,
**I want** each role's skill in `.agents/skills/<role>/SKILL.md` to provide concrete, step-by-step execution guidance for every command in that role,
**so that** commands are no longer vague one-liners and any persona or harness running the skill gets repeatable, high-quality procedures.

### Acceptance Criteria
1. All 10 role skills exist under `bobp/templates/agents/skills/<role>/SKILL.md.txt` for `swe`, `devops`, `qa`, `sec`, `lead`, `pm`, `sm`, `doc`, `user`, and `prompt`.
2. Every role skill satisfies all Agent Skills spec and Sprint 3 best-practices checks (`tests/test_skill_spec.py`): directory equals `name`, valid frontmatter keys only, description ≤1,024 chars with trigger phrasing (`Use when`/`Use for`/`Use to`) naming its `*prefix` commands, `compatibility` field when running `bobp`, ≤500 lines and ≤4,500 tokens (using `references/` with conditional `"Read ... when ..."` pointers if needed), and zero bare `"See instructions here"` pointers.
3. Every command in each role's Command Interface has an explicit **procedure** covering:
   - Purpose & trigger syntax
   - Required inputs / preconditions (including `via` / artifacts / rubrics where applicable)
   - Numbered concrete execution steps
   - Expected output / artifact and handoff target
4. Each role skill states its **Owning Persona** (e.g., `Neo` for `swe`, `Tank` for `devops`, `Switch` for `sec`, etc.) and notes that when another persona encounters work belonging to this skill, it should hand off to the owning persona unless explicitly directed otherwise.
5. Existing domain-specific detail from the original persona files (e.g., Neo's diagnose-first bug rule, Morpheus's `*advise` BDD/KISS/DRY & ADR rules, Smith's HCI heuristics + `COMMAND/EXPECTED/ACTUAL` testing format + Gate 1/2 rubrics, Switch's severity levels + SEC-NNN templates, Tank's `mise`/`Task`/gitleaks standards, Trin's artifact-based verification, Oracle's grooming gate `ACCURACY/USABILITY/CONSISTENCY/SYNC`, Mouse's L1–L4 complexity levels + single root `task.md`, Cypher's INVEST + Gate 1 routing, Bob's persona rubric & `*reprompt`/`*learn` sync rules) is preserved faithfully inside the corresponding role skill — zero loss of operational rules.

---

## STORY-ROLE-3: Clean `.agents/skills/` split, safe legacy migration, eval compatibility, and dogfooding
**Owner:** Neo
**Depends on:** STORY-ROLE-1, STORY-ROLE-2

**As a** project maintainer upgrading an existing Bob Protocol project via `bobp update`,
**I want** `bobp` to install the 10 role skills + 25 workflow/tool skills (35 skills total), cleanly remove obsolete bobp-owned persona directories from `.agents/skills/`, keep all 11 `persona-eval` suites working, and dogfood cleanly on this repository,
**so that** upgrading is safe, idempotent, and leaves no stale persona skills behind.

### Acceptance Criteria
1. `_skill_layout.template_skills()` returns ONLY the 35 skills under `bobp/templates/agents/skills/` (10 role skills + 25 workflow/tool skills); after `bobp install <dir>`, `.agents/skills/` contains those 35 skills and zero persona directories (`neo/`, `trin/`, etc.).
2. On `bobp update <dir>` (migrating from Sprint 3–5):
   - Obsolete bobp-owned persona directories in `.agents/skills/{bob,cypher,morpheus,mouse,neo,oracle,smith,switch,tank,trin}/` that ARE listed in `agents/.bobp-skills` and are real directories (not symlinks) are removed and reported in the update summary, and removed from `agents/.bobp-skills`.
   - Any directory in `.agents/skills/<persona>/` that is NOT listed in `agents/.bobp-skills` (a user's own custom skill) or is a symlink is left untouched and reported as skipped.
   - `bobp update --dry-run <dir>` previews the obsolete persona-dir removals, role-skill additions, and lean subagent updates while writing zero files.
   - Running `bobp update <dir>` a second time is a no-op with nothing left to remove.
3. `bobp/tools/persona_eval.py` and `bobp/tools/persona_eval_jev.py` continue to discover and validate all 11 suites via `bobp persona-eval --list` and `--list --json`, loading each persona's `PERSONA.md` (and generated subagent / role skill) with zero broken paths or regressions in `tests/test_persona_eval.py`.
4. `uv run bobp update .` succeeds on this repository: removes the 10 old `.agents/skills/<persona>/` directories, installs the 10 role skills under `.agents/skills/`, refreshes all 30 lean subagents under `.claude/agents/`, `.codex/agents/`, `.gemini/agents/`, and passes `bobp make test` and `uv run bobp diff .` cleanly.
5. Failure / hostile-tree path: symlinked `.agents`, `.agents/skills`, `.agents/skills/<persona>`, or `agents/.bobp-skills` are never followed or removed through symlinks (SEC-005/006/007).

---

## STORY-ROLE-4: Sync protocol docs, templates, and mirrors
**Owner:** Oracle (docs), Bob (protocol skills & templates)
**Depends on:** STORY-ROLE-1, STORY-ROLE-2, STORY-ROLE-3

**As a** user or agent onboarding to a Bob Protocol project,
**I want** `BOB_AGENTS.md`, `README.md`, `bobp/templates/README.md`, `DOCUMENTATION_INDEX.md`, `SHORTHAND_GUIDE.md`, `bob-protocol`/`personas`/`bob-tools` skills, `_template_PERSONA_SKILL.md`, and `docs/SDLC.md` to accurately reflect the Subagents (WHO) + Role Skills (HOW) layout,
**so that** no active instruction or doc points agents at removed `.agents/skills/<persona>/SKILL.md` paths.

### Acceptance Criteria
1. `bobp/templates/agents/BOB_AGENTS.md` (and live `agents/BOB_AGENTS.md`), `README.md`, `bobp/templates/README.md`, `agents/DOCUMENTATION_INDEX.md` (+ mirror), `SHORTHAND_GUIDE.md` (+ mirror), `.agents/skills/{bob-protocol,personas,bob-tools}/SKILL.md` (+ mirrors), and `docs/SDLC.md` §7 document the 10 lean persona subagents and 10 role skills accurately.
2. No active skill, template, or living doc points to a removed `.agents/skills/{bob,cypher,morpheus,mouse,neo,oracle,smith,switch,tank,trin}/SKILL.md` path (verified by an automated test or grep check).
3. All mirrored doc pairs and canonical-vs-packaged skills/subagents have zero drift (`uv run bobp diff .` clean and `bobp make test` green).

---

## Out of Scope
- Changing harness formats or adding Cursor/Copilot subagent targets (still Claude Code, Codex, Gemini CLI).
- Running paid live Codex/Claude/Gemini API evaluations without explicit owner spend approval.
- Committing, bumping `bobp.__version__`, or releasing to PyPI (owner decision per `docs/SDLC.md` §6/§7).

## Open Questions
None — all material design choices (by-role specialization, the 10 role-skill names, and Option A personas-as-subagents-only) were confirmed by the owner on 2026-11-28.

---

# Architecture Document: Sprint 6 — Specialized Personas (WHO) & Role Skills (HOW)

*   **Status**: Approved — Gate 2 (Smith) & Gate 2b (Switch) passed (2026-11-28)
*   **Author**: Morpheus
*   **Last Updated**: 2026-11-28
*   **Scope**: Sprint 6 Architecture (`STORY-ROLE-1`..`STORY-ROLE-4`)

---

## 1. Executive Summary & System Overview

Sprint 6 cleanly separates **WHO** does the work (**10 lean Persona Subagents**) from **HOW** role commands execute (**10 rich Role Skills**):

- **Personas (WHO):** Canonical sources move from `bobp/templates/agents/<persona>/SKILL.md.txt` to `bobp/templates/agents/<persona>/PERSONA.md` (≤120 lines / ≤1,200 tokens each). `_subagent_layout.py` compiles those 10 `PERSONA.md` files into 30 lean subagents (`.claude/agents/<p>.md`, `.codex/agents/<p>.toml`, `.gemini/agents/<p>.md`). Each persona keeps the required ethical baseline, demeanor, working values, sayings, shared `agents/<p>/state.md` + `CHAT.md` exit gate, its mapped role skill, and explicit handoff boundaries.
- **Role Skills (HOW):** 10 new Agent Skills live under `bobp/templates/agents/skills/{swe,devops,qa,sec,lead,pm,sm,doc,user,prompt}/SKILL.md.txt`, providing concrete step-by-step procedures (inputs, steps, rubrics, failure/missing-prerequisite recovery, outputs, handoffs) for every `*prefix` command. Combined with the 25 existing workflow/tool skills, `.agents/skills/` holds **35 skills total** and **zero persona directories**.
- **Migration & Evals:** `bobp update` safely removes obsolete bobp-owned persona directories from `.agents/skills/` (only when listed in `agents/.bobp-skills` and real directories — never symlinks or custom user skills), `_path_rewrite.py` maps legacy persona skill paths to their role skills, and `persona_eval.py` / `persona_eval_jev.py` continue validating all 11 suites against the lean personas and compiled subagents.

## 2. System Context & Boundaries

- **Canonical Persona → Role Skill Mapping (`PERSONA_ROLE_SKILLS`):**
  `bob -> prompt`, `cypher -> pm`, `morpheus -> lead`, `mouse -> sm`, `neo -> swe`, `oracle -> doc`, `smith -> user`, `switch -> sec`, `tank -> devops`, `trin -> qa`.
- **Packaged Template Tree (`bobp/templates/agents/`):**
  - `agents/<persona>/PERSONA.md` — single source of truth for WHO (10 files).
  - `agents/<persona>/evals/evals.json` — stays beside each persona (11 suites total across 10 personas).
  - `agents/skills/<skill>/SKILL.md.txt` (+ optional `references/`) — single source of truth for HOW (10 role skills + 25 workflow/tool skills = 35 skills).
  - `agents/BOB_AGENTS.md` — upgradable shared protocol rules (refreshed on `bobp install`/`update`).
- **Installed Project Tree (`<project>/`):**
  - `.agents/skills/<skill>/SKILL.md` — 35 skills only (tracked in `agents/.bobp-skills`).
  - `.claude/agents/<p>.md`, `.codex/agents/<p>.toml`, `.gemini/agents/<p>.md` — 30 lean subagents (tracked in `agents/.bobp-subagents`).
  - `agents/<persona>/state.md`, `agents/CHAT.md`, `agents/BOB_AGENTS.md`, root `AGENTS.md` pointer.
- **Trust Boundaries:** Same SEC-005/006/007 model as Sprints 3–5. Every directory removal in `.agents/skills/` verifies parent chains (`.agents`, `.agents/skills`, `agents/`) and target `lstat` (`S_ISDIR` and `not S_ISLNK`) and manifest membership (`agents/.bobp-skills`) before calling `shutil.rmtree()`.

## 3. Component & Container Architecture

### Component Inventory

| Component | Responsibility | Inputs | Outputs |
|---|---|---|---|
| `bobp/templates/agents/<p>/PERSONA.md` (10 new; deletes `SKILL.md.txt`) | Lean persona WHO spec (≤120 lines / ≤1,200 tokens): frontmatter (`name`, `description` + `Commands:`), mission, Personality Traits & Values, Sayings, Owned Skills & Handoff Boundary, Working Memory | Authoring | Source for `_subagent_layout.py` & `persona_names()` |
| `bobp/templates/agents/skills/<role>/SKILL.md.txt` (10 new) | Rich role HOW skills (`swe`, `devops`, `qa`, `sec`, `lead`, `pm`, `sm`, `doc`, `user`, `prompt`), each with explicit per-command procedures, preconditions/recovery, rubrics, and owning persona | Authoring | Installed into `.agents/skills/<role>/SKILL.md` |
| `bobp/tools/_skill_layout.py` (edit) | `template_skills()` returns only the 35 skills in `agents/skills/`; `persona_names()` discovers `agents/*/PERSONA.md`; add `PERSONA_ROLE_SKILLS` map and `remove_obsolete_persona_skills(project, tmpl, dry_run)` with pre-flight parent/manifest checks | `project`, `tmpl`, `dry_run` | Placed 35 skills, removed obsolete owned persona dirs, updated `agents/.bobp-skills` |
| `bobp/tools/_subagent_layout.py` (edit) | `template_personas(tmpl)` discovers `agents/*/PERSONA.md`; `compile_subagents()` compiles 10 `PERSONA.md` → 30 lean subagents; generated notice references `bobp` / `PERSONA.md` and points to role skill | `project`, `tmpl`, `dry_run` | 30 lean subagent files + `agents/.bobp-subagents` |
| `bobp/tools/_bob_manage.py` (edit) | Ignore `PERSONA.md` in `agents/` `copytree`; call `remove_obsolete_persona_skills()` in `update()` and `update(dry_run=True)`; catch `SkillLayoutError` cleanly (stderr + exit 1); keep `diff()` & `pull()` clean on un-migrated projects | CLI calls | Clean `install`/`update`/`pull`/`diff` output |
| `bobp/tools/_path_rewrite.py` (edit) | Map legacy `agents/<persona>/SKILL.md` → `.agents/skills/<role>/SKILL.md` (using `PERSONA_ROLE_SKILLS`) instead of dead `.agents/skills/<persona>/SKILL.md` | Project docs | Valid rewritten links |
| `bobp/tools/persona_eval.py`, `persona_eval_jev.py`, `persona_eval_workspace.py` + 10 `evals/evals.json` (edit) | Preserve all 11 suites; grade installed lean persona at `.claude/agents/<p>.md` / `.codex/agents/<p>.toml` and accept role skill `.agents/skills/<role>/SKILL.md` or subagent read in `assert_skill_used()`; `baseline_request()` strips `.codex/agents/`, `.claude/agents/`, and `.agents/skills/` sentences | `evals/evals.json`, fixture | All 11 suites valid, `--list` & `--list --json` intact |
| Tests (`test_skill_spec.py`, `test_subagent_layout.py`, `test_legacy_migration.py`, `test_persona_eval.py`, `test_path_rewrite.py`, `test_bob_manage.py`) | Enforce 35 skills (0 persona dirs in `.agents/skills/`), 10 lean `PERSONA.md` (≤120 lines & ≤1,200 tokens, baseline/values/sayings/role-skill link), safe obsolete removal + skip/abort split, stale-pointer regression check across active docs/templates | Packaged & live trees | Full green pytest suite |
| Docs & Templates (`BOB_AGENTS.md`, `README.md`, `bobp/templates/README.md`, `HELP.md`, `DOCUMENTATION_INDEX.md`, `SHORTHAND_GUIDE.md`, `bob-protocol`, `personas`, `bob-tools`, `_template_*.md`, `docs/SDLC.md`) | Update roster tables (WHO ↔ HOW pairing), remove all stale `.agents/skills/<persona>/SKILL.md` pointers, fix `HELP.md` "9 → 10 personas", update `_template_PERSONA_SKILL.md` for lean `PERSONA.md` + role skill | Authoring | Zero stale pointers, zero mirror drift |

## 4. Runtime Interaction & Critical Flows

### `bobp update` Migration Flow (Sprint 3–5 → Sprint 6)
1. **Pre-flight checks (abort → exit 1, zero partial writes):** Verify `.agents`, `.agents/skills`, `agents`, `agents/.bobp-skills` (absent or regular non-symlink file, ≤64 KiB fail-closed), plus all 3 harness parent chains and `agents/.bobp-subagents`. Any symlink/non-dir parent or hostile manifest aborts immediately with a sanitized stderr error and exit `1`.
2. **Legacy migration & link cleanup:** `remove_legacy_links()` + `migrate_legacy()` run as before (pre-Sprint-3 projects).
3. **Remove obsolete bobp-owned persona dirs in `.agents/skills/` (`remove_obsolete_persona_skills`):**
   - Read owned skill names from `agents/.bobp-skills` (fail-closed `O_NOFOLLOW | O_NONBLOCK` + `S_ISREG` + 64 KiB + 1 cap).
   - For each persona name in `persona_names(tmpl)`:
     - Inspect `.agents/skills/<persona>` with single `os.lstat`.
     - Absent → no action.
     - Symlink → `Action("skipped", rel, "symlink; not removed")` (exit 0).
     - Not a directory → `Action("skipped", rel, "not a directory; not removed")` (exit 0).
     - Directory NOT in `owned` (user's own custom skill) → `Action("skipped", rel, "exists and was not installed by bobp")` (exit 0).
     - Owned real directory → `Action("remove", rel, "obsolete persona skill; replaced by subagent + role skill")`; when `not dry_run`, remove via `shutil.rmtree(dest)` and drop `<persona>` from `installed` manifest set.
   - Under `--dry-run`, preview with `would remove` / `skipped` verbs and write zero files.
4. **Place 35 skills (10 role skills + 25 workflow/tool skills):** `place_skills()` installs/refreshes `.agents/skills/<skill>/SKILL.md` and writes the updated `agents/.bobp-skills` (containing only the 35 skills, never removed persona names).
5. **Compile & place 30 lean subagents:** `place_subagents()` compiles `bobp/templates/agents/<p>/PERSONA.md` into `.claude/agents/<p>.md`, `.codex/agents/<p>.toml`, and `.gemini/agents/<p>.md` and writes `agents/.bobp-subagents`.
6. **Refresh `agents/BOB_AGENTS.md` & verify root `AGENTS.md` pointer:** As established in Sprint 5 follow-up.
7. **Idempotency:** A second `bobp update` finds zero obsolete persona directories and refreshes the 35 skills + 30 lean subagents cleanly.

### `bobp diff` & `bobp pull` on Un-Migrated Projects
- **`bobp diff <dir>`:** Compares the 35 packaged skills (reporting missing role skills as `Only in template: .agents/skills/<role>/SKILL.md`), `agents/BOB_AGENTS.md`, and owned subagents cleanly — never crashes if `agents/.bobp-skills` still lists old persona names.
- **`bobp pull <src>`:** Only pulls owned directories that exist in BOTH `<src>` and `<dest>`; old persona names absent in `<src>` are skipped harmlessly without error.

## 5. Interface & Contract Specifications

### Lean `PERSONA.md` Format (`bobp/templates/agents/<persona>/PERSONA.md`)
- Line 1 `---` YAML frontmatter: `name` (valid slug matching dir) and single-line double-quoted `description` (≤1,024 chars, trigger phrase + `Commands: ...`).
- Required Markdown sections:
  - `# <Persona> — <Role Title>` + 2–3 sentence mission
  - `## Personality Traits & Values` (exact 2-sentence shared ethical-professional baseline + `- **Role-specific demeanor:** ...` + `- **Working values:** ...` with 3–5 semicolon-separated values)
  - `## Sayings` (3–5 original unattributed role sayings)
  - `## Owned Skills & Handoff Boundary` (primary role skill `.agents/skills/<role>/SKILL.md`, supporting skills, explicit handoff rule)
  - `## Working Memory & State Gate` (`agents/<persona>/state.md`, `agents/CHAT.md`, mandatory exit gate via `.agents/skills/bob-protocol/SKILL.md` & `.agents/skills/prep-clear/SKILL.md`)
- Size ceiling enforced by test: **≤120 lines and ≤1,200 tokens** (`(chars + 3) // 4`).

### Role Skill Format (`bobp/templates/agents/skills/<role>/SKILL.md.txt`)
- Standard Agent Skills YAML frontmatter: `name`, trigger `description` (including `*prefix` commands), `compatibility` (when invoking `bobp`).
- Required body sections:
  - `## Owning Persona & Specialization` (names owning persona + handoff rule when another persona hits this domain)
  - `## Command Interface` (summary table of all `*prefix` commands)
  - `## Command Procedures` (one subsection per command with **Inputs / Preconditions**, numbered **Steps**, **Output & Handoff**, and **When Preconditions Are Missing / Recovery**)
  - `## Tools, Rubrics & Integration` (templates, rubrics, `via` rules, and preserved domain rules from the original persona file)
- Size ceiling enforced by `test_skill_spec.py`: **≤500 lines and ≤4,500 tokens** (splitting heavy procedures into `references/` with conditional `"Read ... when ..."` pointers if needed).

## 6. Cross-Cutting Concepts & Resilience

### Failure Modes & Error Handling
| Failure Mode | Trigger / Condition | System Behavior | User Impact | Blast Radius |
|---|---|---|---|---|
| Hostile parent dir or manifest | `.agents`, `.agents/skills`, `agents`, or `agents/.bobp-skills` is a symlink/non-dir/FIFO | Pre-flight raises `SkillLayoutError`; CLI catches it, prints sanitized error to stderr, exits `1` | Clear error naming path; zero partial writes | None |
| Custom skill colliding with persona name | `.agents/skills/neo/` exists, NOT in `agents/.bobp-skills` | Skipped (`Action("skipped", ...)`), left untouched, reported; exit `0` | User skill preserved | Isolated to skipped path |
| Symlink at `.agents/skills/<persona>` | Untrusted symlink in `.agents/skills/` | Never followed or `rmtree`d; skipped and reported; exit `0` | Hostile link ignored | None |
| Malformed `PERSONA.md` | Missing frontmatter, wrong `name`, empty `description` | `parse_persona_skill()` raises `ValueError` before any writes | Clear file + field error | None |
| Unmet command preconditions | Missing `docs/SDLC.md`, `via` disabled, missing spec/artifact | Each role skill's recovery section specifies exact fallback or `@Owner` handoff | Agent recovers deterministically | Isolated to task |

### Security & Privacy
- `remove_obsolete_persona_skills()` uses `os.lstat` on parent chain + target (`stat.S_ISDIR` and not `stat.S_ISLNK`) and fail-closed `read_manifest()` (`O_RDONLY | O_NONBLOCK | O_NOFOLLOW`, `S_ISREG`, `64 KiB + 1` cap) before calling `shutil.rmtree()`.
- Note: `shutil.rmtree()` on a verified real directory does not follow symlinks inside it (Python `shutil.rmtree` unlinks symlinks rather than recursing into them).
- All echoed paths/errors pass through `_skill_layout.printable()` (SEC-007). No new secrets, network calls, or global config writes.

## 7. Technical Stack & SDLC / Build Impact

* **Languages & Runtime:** Python `>=3.10,<4` (dev 3.15 via `uv`). Pure standard library only.
* **Core Libraries & Tools:** `pytest` (existing dev dependency).
* **Build-Environment Check (CRITICAL):**
  * Does this design add a new language, package manager, runtime version, or external tool? **No** — no Tank Phase 0 required.
  * Routine change under `docs/SDLC.md` §6; Tank updates `docs/SDLC.md` §7 at Stage 3 closeout.

## 8. Architectural Decisions (ADRs) & Technical Debt

### Decision Records
* **ADR-S6-1 (Separate `PERSONA.md` for WHO from `agents/skills/<role>/SKILL.md.txt` for HOW):** Moves personas out of `.agents/skills/` into `bobp/templates/agents/<persona>/PERSONA.md` (compiled solely to harness subagents) and adds 10 role skills under `bobp/templates/agents/skills/{swe,devops,qa,sec,lead,pm,sm,doc,user,prompt}/`. Eliminates persona bloat (~3,500 → ~600 tokens), gives every command real step-by-step guidance, and eliminates Codex/Gemini dual-name collisions while keeping `.agents/skills/` at 35 skills.
* **ADR-S6-2 (Manifest-gated removal of obsolete persona skills on `bobp update`):** Removing `.agents/skills/<persona>/` ONLY when listed in `agents/.bobp-skills` and verified as a real non-symlink directory preserves any project's custom skill named after a persona.
* **ADR-S6-3 (Keep `evals/evals.json` beside `PERSONA.md` and evaluate installed subagent `.claude/agents/<p>.md` / `.codex/agents/<p>.toml`):** Preserves all 11 suite IDs, `--list --json`, and Jev deterministic baseline/values/sayings checks without re-architecting the evaluator harness.
* **ADR-S6-4 (Rewrite legacy `agents/<persona>/SKILL.md` refs to `.agents/skills/<role>/SKILL.md` in `_path_rewrite.py`):** Ensures pre-Sprint-3 projects migrating straight to Sprint 6 don't end up with broken links.

### Acknowledged Technical Debt & Trade-offs
* **Harnesses without subagent support (Cursor, Copilot, Antigravity):** With Option A, those harnesses discover the 10 role skills (`/swe`, `/devops`, `/qa`, ...) and 25 workflow skills in `.agents/skills/`, and read `agents/BOB_AGENTS.md` (via root `AGENTS.md`) for persona routing, rather than discovering 10 separate persona skills.
* **Existing `persona_eval` live runs:** Like Sprint 3 Task 3b.3, live paid Codex+TypeSafe API runs remain deferred pending explicit owner spend approval; offline unit, schema, prompt-generation, and Jev structural tests are updated and verified.


---

## Owner amendment (2026-11-28): declarative update, no backward compatibility

Supersedes the ownership-gated parts of STORY-ROLE-3 (AC2) and ADR-S6-2/ADR-S6-4:

- `bobp update` behaves like `terraform apply`: everything bobp ships is made to match the package, whether or not a manifest lists it; only real changes are reported; `--dry-run` is the plan.
- Preserved: `state.md`, `CHAT.md`, chat archives, lessons, memory, `PROJECT.md`, root `AGENTS.md`, and differently named skills and subagents.
- Removed: path rewriting, moving of old-layout skills, `teardown-agent-links`, and Codex registration of `via`. Old links and copies are deleted.
- Kept: refusal to write through symlinked directories or a hostile manifest.
- bobp never touches anything outside the project directory.
