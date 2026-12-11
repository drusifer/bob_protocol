# Sprint 6 Task Board: Specialized Personas (WHO) & Role Skills (HOW)

*   **Goal**: Separate WHO (10 lean `PERSONA.md` subagent sources compiled into `.claude/agents/`, `.codex/agents/`, `.gemini/agents/`) from HOW (10 rich role skills `swe`, `devops`, `qa`, `sec`, `lead`, `pm`, `sm`, `doc`, `user`, `prompt` in `.agents/skills/`, replacing obsolete persona dirs while keeping `.agents/skills/` at 35 skills).
*   **Tier**: Tier 1 (Major) — stories and architecture in `docs/sprints/USER_STORIES_SPRINT6.md` (Sprint 5's completed board is archived at `docs/sprints/TASK_SPRINT5.md`).
*   **Branch**: none (`docs/SDLC.md` §6 has no sprint branch; commit only when directed by the owner)
*   **Status**: Complete & launched 2026-11-28 (uncommitted; commit, version bump and release are the owner's call)

---

## Stage 0: SDLC Gate (Blocker)

- [x] **Task 0.1:** Verify `docs/SDLC.md` exists and is current. (*Owner: Mouse | Trace: N/A — sprint gate | Verification: `test -f docs/SDLC.md`*) — verified 2026-11-28. Pure Python stdlib (`>=3.10,<4`), no new dependency, runtime, or Make target; no Tank Phase 0 required.

---

## Sprint Execution Phases

### Phase 1: Author 10 lean `PERSONA.md` sources & 10 rich Role Skills
*Phase goal: Replace `bobp/templates/agents/<persona>/SKILL.md.txt` with 10 lean `PERSONA.md` files (≤120 lines & ≤1,200 tokens, preserving exact baseline/demeanor/values/sayings) and add 10 rich role skills (`swe`, `devops`, `qa`, `sec`, `lead`, `pm`, `sm`, `doc`, `user`, `prompt`) under `bobp/templates/agents/skills/` with explicit step-by-step command procedures and recovery rules.*
- [x] **Task 1.1:** Author 5 lean `PERSONA.md` (`neo`, `tank`, `trin`, `switch`, `morpheus`) and 5 rich role skills (`swe`, `devops`, `qa`, `sec`, `lead`) preserving all existing domain rules, rubrics, and `via`/gate invariants. (*Owner: Bob | Level: L3 — prompt restructuring across 10 files with strict size & fidelity constraints | Trace: STORY-ROLE-1 AC1–2, STORY-ROLE-2 AC1–5 | Verification: line/token count check & section check*)
- [x] **Task 1.2:** Author remaining 5 lean `PERSONA.md` (`cypher`, `mouse`, `oracle`, `smith`, `bob`) and 5 rich role skills (`pm`, `sm`, `doc`, `user`, `prompt`), and remove the 10 legacy `bobp/templates/agents/<persona>/SKILL.md.txt` files. (*Owner: Bob | Level: L3 — prompt restructuring across 10 files | Trace: STORY-ROLE-1 AC1–2, STORY-ROLE-2 AC1–5 | Verification: line/token count check & section check*)
- [x] **Task 1.3:** Phase 1 review (Switch quick pass + Morpheus fidelity & size review confirming zero operational rule loss). (*Owner: Switch, Morpheus | Level: L2 | Trace: STORY-ROLE-1/2 | Verification: verdicts in `agents/CHAT.md`*)

### Phase 2: Layout split, safe migration, evals, security hardening, and dogfooding
*Phase goal: Update `_skill_layout.py`, `_subagent_layout.py`, `_bob_manage.py`, `_path_rewrite.py`, `persona_eval*.py`, and all 10 `evals/evals.json` with all Switch Gate 2b hardening & Smith Gate 2 notes; update/add comprehensive tests; dogfood `uv run bobp update .`.*
- [x] **Task 2.1:** Tests first (`test_skill_spec.py`, `test_subagent_layout.py`, `test_legacy_migration.py`, `test_persona_eval.py`, `test_path_rewrite.py`, `test_bob_manage.py`), then implement:
  - `_skill_layout.py`: `template_skills()` (35 skills only), `persona_names()` (`PERSONA.md`), `PERSONA_ROLE_SKILLS` (`oracle -> doc`), fail-closed `read_manifest()`, `remove_obsolete_persona_skills()` (single `lstat`, skip vs abort, prune absent names, `dry_run` verbs), sanitized `_check_writable_root()`.
  - `_subagent_layout.py`: discover `agents/*/PERSONA.md` (refuse symlink, path in `ValueError`), compile 30 lean subagents.
  - `_bob_manage.py`: unified pre-flight at top of `install`/`update`/`update --dry-run` (exempting verified legacy `.agents -> agents` link until `remove_legacy_links`), ignore `PERSONA.md`, catch `SkillLayoutError` → stderr exit `1`, safe `diff()` reads via `_read_regular_safe()`.
  - `_path_rewrite.py`: callable replacement mapping packaged `agents/<persona>/SKILL.md` → `.agents/skills/<role>/SKILL.md` (custom personas kept), `valid_name` filter, 50k-char linear test.
  - `persona_eval*.py` + 10 `evals/evals.json`: validate `persona`/`skill` via `valid_name()`, `_project_path()` safe reads, evaluate installed `.claude/agents/<p>.md` / `.codex/agents/<p>.toml` + role skill, update `expose_codex_skills`/`prepare_baseline_project`/`_snapshot_packaged_skill`/`baseline_request`.
  (*Owner: Neo | Level: L4 — cross-module layout, destructive migration with manifest safety, and evaluator wiring | Trace: STORY-ROLE-1 AC3–5, STORY-ROLE-3 AC1–5, ADR-S6-1..4, Switch Gate 2b | Verification: `uv run bobp update .` then `bobp make test`*)
- [x] **Task 2.2:** Trin Phase 2 UAT (install, Sprint-5→Sprint-6 migration `--dry-run`/real/idempotent, custom skill survival, hostile symlink/FIFO abort, `diff`/`pull` on un-migrated projects, `persona-eval --list --json`). (*Owner: Trin | Level: L2 | Trace: STORY-ROLE-3 AC1–5 | Verification: UAT verdict in `agents/CHAT.md`*)
- [x] **Task 2.3:** Switch Phase 2 Security Gate 5a verifying all Design Gate 2b requirements & regression tests. (*Owner: Switch | Level: L2 | Trace: Design Gate 2b | Verification: `security gate (phase 2): ...` in `agents/CHAT.md`*)
- [x] **Task 2.4:** Morpheus Phase 2 Code Review & ADR-S6-1..4 compliance. (*Owner: Morpheus | Level: L2 | Trace: STORY-ROLE-3, ADR-S6-1..4 | Verification: review result in `agents/CHAT.md`*)

### Phase 3: Documentation, templates, mirrors & stale-pointer elimination
*Phase goal: Update every active protocol doc, template, and mirror to the WHO (subagents) + HOW (role skills) model, fix `HELP.md` (10 personas incl. Switch), and enforce zero stale `.agents/skills/<persona>/SKILL.md` pointers by automated test.*
- [x] **Task 3.1:** Update `bobp/templates/agents/BOB_AGENTS.md` (+ live via `bobp update .`), `README.md`, `bobp/templates/README.md`, `agents/bob/HELP.md` (+ template), `agents/DOCUMENTATION_INDEX.md` (+ mirror), `SHORTHAND_GUIDE.md` (+ mirror), `.agents/skills/{bob-protocol,personas,bob-tools,judge,init}/SKILL.md` (+ packaged mirrors), all 10 `_template_*.md` files (+ packaged mirrors), and add an automated stale-pointer test in `tests/test_skill_spec.py`; run `uv run bobp update .`, `bobp make test`, and `uv run bobp diff .`. (*Owner: Oracle & Bob | Level: L2 — wide coordinated doc/template sync | Trace: STORY-ROLE-4 AC1–3 | Verification: `bobp make test` + `uv run bobp diff .` clean*)
- [x] **Task 3.2:** Phase 3 UAT, Switch quick pass, and Morpheus review. (*Owner: Trin, Switch, Morpheus | Level: L1 | Trace: STORY-ROLE-4 AC1–3 | Verification: verdicts in `agents/CHAT.md`*)

---

## Stage 3: Sprint Closeout

- [x] **Task C.1:** Update `docs/SDLC.md` §7 for Sprint 6 (`PERSONA.md` subagent sources + 10 role skills) and run Tank conformance check (`bobp make test`, `lint`, `security-scan`, `build`). (*Owner: Tank | Level: L2 | Trace: STORY-ROLE-4 AC1 | Verification: all gates green*)
- [x] **Task C.2:** Oracle SDLC rubric review (`SDLC` rubric) + mirror verification, followed post-launch by `bobp chat-report --moniker SPRINT_6`. (*Owner: Oracle | Level: L1 | Trace: N/A — closeout | Verification: `SDLC` rubric PASS & `CHAT_SPRINT_6.md`*)
- [x] **Task C.3:** Author `docs/sprints/UAT_PLAN_SPRINT6.md` (Trin) and run Smith end-to-end UX & UAT acceptance (`rubric UAT` + live CLI probes). (*Owner: Smith | Level: L2 | Trace: STORY-ROLE-1..4 | Verification: Smith `APPROVE` in `agents/CHAT.md`*)
- [x] **Task C.4:** Sprint 6 retrospective and backlog grooming (`agents/mouse/sprint_log.md`). (*Owner: Mouse | Level: L1 | Trace: N/A — closeout | Verification: retros posted in `agents/CHAT.md`*)
- [x] **Task C.5:** Cypher `*pm launch SPRINT_6` (commits/version bump/release remain owner's decision per `docs/SDLC.md` §6/§7). (*Owner: Cypher | Level: L1 | Trace: N/A — release decision | Verification: launch posted in `agents/CHAT.md`*)

---

## Backlog (outside completed Sprint 6)

- [ ] **EVAL-E2E — Deferred (2026-12-10):** Reconsider end-to-end sprint/performance evaluation when the user reopens it. Preserve the proposal in `docs/sprints/PLAN_SPRINT_EVAL.md`, including runtime/token cost concerns and baseline measurement ideas. Existing persona-level evaluations remain the current approach. No E2E implementation or live runs are authorized. (*Owner: Mouse — tracking | Resume condition: explicit user direction; no active sprint assignment*)
