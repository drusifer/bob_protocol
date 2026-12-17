# Sprint 7 Task Board: Multi-Harness Compact Blocking & `/prep-clear` → `/clear` → `/resume`

*   **Goal**: Block silent context compaction across Claude Code, Gemini CLI, and OpenAI Codex CLI via a single DRY `bobp block-compact` hook command and non-destructive project-local hook/settings management in `bobp install`/`update`/`diff`. Standardize `/prep-clear` → `/clear` → `/resume` by shipping a standalone `resume` skill (33 → 34 skills), scrubbing `/compact` recommendations across skills and docs, and dogfooding cleanly in this repository.
*   **Tier**: Tier 1 (Major) — stories in `docs/sprints/USER_STORIES_SPRINT7.md`, architecture in `docs/sprints/ARCH_SPRINT7.md` (Sprint 6's completed board is archived at `docs/sprints/TASK_SPRINT6.md`).
*   **Branch**: none (`docs/SDLC.md` §6 — work lands on `main` and is committed only when directed by the owner)
*   **Status**: Complete & launched 2026-12-16 (uncommitted; commit, version bump, and release are the owner's call per docs/SDLC.md §6/§7)

---

## Stage 0: SDLC Gate (Blocker)

- [x] **Task 0.1:** Verify `docs/SDLC.md` exists and is current. (*Owner: Mouse | Level: L1 — bounded single-file check | Trace: N/A — sprint gate | Verification: `test -f docs/SDLC.md`*) — verified 2026-12-16. Pure Python stdlib (`>=3.10,<4`), zero new dependencies, runtimes, or Make targets; no Tank Phase 0 required per `docs/sprints/ARCH_SPRINT7.md` §7.

---

## Sprint Execution Phases

### Phase 1: DRY `bobp block-compact` & Multi-Harness Hook Layout Engine
*Phase goal: Ship the zero-I/O `bobp block-compact` CLI subcommand and the data-driven `_hook_layout.py` engine wired into `install`/`update`/`--dry-run`/`diff` and unified `.gitignore` un-ignore handling, with all Switch Gate 2b hardening and Smith Gate 2 polish notes verified by TDD tests.*

- [x] **Task 1.1:** Write TDD unit/integration tests first (`tests/test_block_compact.py`, `tests/test_hook_layout.py`, plus `tests/test_bob_manage.py` / `tests/test_subagent_layout.py` extensions), then implement:
  - Extract shared `_check_dir_chain()` and `_read_regular_safe()` from `_subagent_layout.py` into `bobp/tools/_common.py`.
  - Implement `bobp/tools/block_compact.py` (fixed 5-line action-first `stderr` directive, empty `stdout`, zero `stdin`/FS I/O, `sys.exit(2)` on block, `--help` exit `0` explicitly noting exit `2` covers block and invalid usage), register `"block-compact"` in `bobp/cli.py` `SUBCOMMANDS`, and add `"block-compact"` to `_version_check.SKIP_SUBCOMMANDS`.
  - Implement `bobp/tools/_hook_layout.py` (`HARNESS_HOOK_SPECS` for `.claude/settings.json`, `.gemini/settings.json`, `.codex/hooks.json`; fail-closed `preflight()`; declarative non-destructive `place_hooks()` with semantic no-op; `diff_hooks()`; `codex_trust_notice()`).
  - Wire `_hook_layout` into `bobp/tools/_bob_manage.py` (`_preflight()`, `_update()`, `diff()`, once-per-run Codex `/hooks` trust notice gated to `install` or `.codex/hooks.json` create/update including `--dry-run`) and extend `_subagent_layout.fix_gitignore(extra_paths=_hook_layout.MANAGED_RELPATHS)`.
  - Incorporate all 6 Switch Gate 2b hardening notes: (1) distinguish `FileNotFoundError` from symlink/FIFO/non-regular/oversized `>256 KiB`/invalid UTF-8 in `preflight()`; (2) catch `(json.JSONDecodeError, RecursionError)` on untrusted JSON; (3) guard non-dict items and non-list `"hooks"` inside `hooks.<event>`; (4) never append `<top>/*` after existing `.gitignore` negations and always pair `!<top>/` with `<top>/*`; (5) sanitize echoed paths/errors via `printable()` without leaking raw file contents; (6) `sys.exit(2)` in `block_compact.main()`.
  (*Owner: Neo | Level: L3 — cross-module CLI, shared safe-I/O extraction, declarative JSON merge engine, and `.gitignore` integration | Trace: STORY-CMP-1 AC1–4, STORY-CMP-2 AC1–6, ADR-S7-1..5, Switch Gate 2b, Smith Gate 2 | Verification: `bobp make test`*)
- [x] **Task 1.2:** Run Phase 1 UAT verifying `bobp block-compact` (`--help`, normal block, hostile/large/unclosed `stdin`, hostile `agents/.bobp-inventory`), non-destructive merge across all 3 harnesses, idempotency, `--dry-run` planned tense & quiet no-op Codex notice, `bobp diff`, `.gitignore` negation ordering, and fail-closed preflight on malformed JSON, deep nesting, symlinks, FIFOs, and `>256 KiB` configs. (*Owner: Trin | Level: L2 — multi-scenario acceptance & hostile-tree verification | Trace: STORY-CMP-1 AC1–4, STORY-CMP-2 AC1–6 | Verification: UAT scenario verdict and evidence in `agents/CHAT.md`*)
- [x] **Task 1.3:** Execute Phase 1 Security Gate 5a diff review verifying all 6 Design Gate 2b hardening notes, SEC-005/006/007 compliance, zero writes outside `<target>`, and hostile-input regression tests. (*Owner: Switch | Level: L2 — security diff review against Gate 2b threat model | Trace: STORY-CMP-1 AC4, STORY-CMP-2 AC6, Design Gate 2b | Verification: `security gate (phase 1): ...` verdict line in `agents/CHAT.md`*)
- [x] **Task 1.4:** Execute Phase 1 Code Review checking DRY structure, clean `_common.py` extraction, and `ADR-S7-1..5` compliance. (*Owner: Morpheus | Level: L2 — architectural and code review | Trace: STORY-CMP-1, STORY-CMP-2, ADR-S7-1..5 | Verification: review checklist/result recorded in `agents/CHAT.md`*)

### Phase 2: Standalone `resume` Skill, `/compact` Scrub, Docs & Dogfooding
*Phase goal: Ship the standalone `resume` skill (33 → 34 skills), route `/resume`/`*resume` from root `AGENTS.md` and `init`, scrub `/compact` workflow recommendations across all packaged skills and protocol docs with a regression guard, and dogfood cleanly in this repository.*

- [x] **Task 2.1:** Author `bobp/templates/agents/skills/resume/SKILL.md.txt` (fast cold-start recovery from `agents/CHAT.md` + `agents/PROJECT.md` + `agents/<persona>/state.md`, skipping greetings/cards/full tests, with explicit empty-checkpoint fallback to `init`). Scrub `/compact` / `*prep-compact` workflow recommendations and standardize `/prep-clear` → `/clear` → `/resume` + proactive low-context warnings across `bobp/templates/agents/skills/{prep-clear,init,bob-protocol,bloop,prompt}/SKILL.md.txt`, `bobp/templates/agents/BOB_AGENTS.md`, and `bobp/templates/WALKTHROUGH.md` (with `init` Mode B delegating to `resume`). (*Owner: Bob | Level: L2 — coordinated prompt/skill authoring across 8 templates | Trace: STORY-CMP-3 AC1–5, STORY-CMP-4 AC1, ADR-S7-6 | Verification: Agent Skills frontmatter/budget check & `grep` confirming zero `/compact` recommendations*)
- [x] **Task 2.2:** Update `ROOT_AGENTS_POINTER_TEXT` in `bobp/tools/_skill_layout.py` to route `/resume`/`*resume` directly to `.agents/skills/resume/SKILL.md`, add regression tests in `tests/test_skill_spec.py` (34 packaged skills including `resume` + failure if any active packaged skill or protocol doc recommends `/compact` as a workflow), and dogfood via `uv run bobp update .`, `uv run bobp diff .`, `bobp make test`, and `bobp make lint`. (*Owner: Neo | Level: L2 — pointer wiring, spec regression tests, and repo dogfooding | Trace: STORY-CMP-3 AC2/4, STORY-CMP-4 AC3–4, ADR-S7-6 | Verification: `uv run bobp update . && uv run bobp diff . && bobp make test && bobp make lint`*)
- [x] **Task 2.3:** Run Phase 2 UAT verifying `resume` skill spec compliance & empty-checkpoint path, `/compact` scrub regression guard, synced root `AGENTS.md` / `.agents/skills/resume/SKILL.md` / `.claude/settings.json` / `.gemini/settings.json` / `.codex/hooks.json`, and zero drift on `uv run bobp diff .`. (*Owner: Trin | Level: L1 — bounded template/dogfood acceptance check | Trace: STORY-CMP-3 AC1–5, STORY-CMP-4 AC1/3–4 | Verification: UAT scenario verdict and evidence in `agents/CHAT.md`*)
- [x] **Task 2.4:** Execute Phase 2 Security Gate 5a quick pass on skill/doc/pointer/test diffs and dogfooded harness config files. (*Owner: Switch | Level: L1 — bounded quick security pass | Trace: STORY-CMP-3, STORY-CMP-4, Design Gate 2b | Verification: `security gate (phase 2): ...` verdict line in `agents/CHAT.md`*)
- [x] **Task 2.5:** Execute Phase 2 Code Review checking `ADR-S7-6` DRY delegation, 34-skill parity, and zero stale `/compact` guidance. (*Owner: Morpheus | Level: L1 — bounded review | Trace: STORY-CMP-3, STORY-CMP-4, ADR-S7-6 | Verification: review checklist/result recorded in `agents/CHAT.md`*)

---

## Stage 3: Sprint Closeout

- [x] **Task C.1:** Update `docs/SDLC.md` §7 for Sprint 7 (34 packaged skills including `resume`, non-destructive project-local harness hook/settings management, `bobp block-compact`) and run Tank `*devops sdlc-check` (`bobp make distclean && bobp make install && bobp make test`, `bobp make lint`, `bobp make security-scan`, `bobp make build`). (*Owner: Tank | Level: L2 — SDLC update and full clean-build conformance check | Trace: STORY-CMP-4 AC2 | Verification: `bobp make distclean && bobp make install && bobp make test && bobp make lint && bobp make security-scan && bobp make build`*)
- [x] **Task C.2:** Run `*ora groom` + SDLC rubric review + doc/mirror verification, followed post-launch by `bobp chat-report --moniker SPRINT_7`. (*Owner: Oracle | Level: L1 — bounded grooming and sprint report | Trace: N/A — closeout | Verification: `SDLC` rubric PASS in `agents/CHAT.md` & `bobp chat-report --moniker SPRINT_7`*)
- [x] **Task C.3:** Author `docs/sprints/UAT_PLAN_SPRINT7.md` covering `STORY-CMP-1..4` and all 6 Smith Gate 1/2 HCI surfaces. (*Owner: Trin | Level: L1 — bounded UAT plan authoring | Trace: STORY-CMP-1..4 | Verification: `test -f docs/sprints/UAT_PLAN_SPRINT7.md`*)
- [x] **Task C.4:** Run Smith `*user test` (live E2E usability testing against `docs/sprints/UAT_PLAN_SPRINT7.md` + `rubric UAT`) and post `*user approve`. (*Owner: Smith | Level: L2 — multi-surface live E2E UX acceptance | Trace: STORY-CMP-1..4 | Verification: Smith `*user approve` verdict and evidence in `agents/CHAT.md`*)
- [x] **Task C.5:** Run `*sprint retro`, record Sprint 7 velocity & retro highlights in `agents/mouse/sprint_log.md`, and archive completed `task.md` to `docs/sprints/TASK_SPRINT7.md` at close. (*Owner: Mouse | Level: L1 — bounded retro & log update | Trace: N/A — closeout | Verification: retro posted in `agents/CHAT.md` and `agents/mouse/sprint_log.md` updated*)
- [x] **Task C.6:** Run Cypher `*pm launch SPRINT_7` (commits, version bump, and release remain the owner's decision per `docs/SDLC.md` §6/§7). (*Owner: Cypher | Level: L1 — bounded release decision | Trace: N/A — release decision | Verification: Cypher launch decision and announcement recorded in `agents/CHAT.md`*)

---

## Backlog (outside Sprint 7)

- [ ] **EVAL-E2E — Deferred (2026-12-10):** Reconsider end-to-end sprint/performance evaluation when the user reopens it. Preserve the proposal in `docs/sprints/PLAN_SPRINT_EVAL.md`, including runtime/token cost concerns and baseline measurement ideas. Existing persona-level evaluations remain the current approach. No E2E implementation or live runs are authorized. (*Owner: Mouse — tracking | Resume condition: explicit user direction; no active sprint assignment*)
