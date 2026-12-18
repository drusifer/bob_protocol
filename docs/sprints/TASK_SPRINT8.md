# Sprint 8 Task Board: `AGENTS.md` Single Source of Operating Rules

*   **Goal**: Move the full Bob Protocol operating rules from `agents/BOB_AGENTS.md` into a single packaged root `AGENTS.md` template, install `@AGENTS.md` import stubs for `CLAUDE.md` and `GEMINI.md`, overwrite existing root files unconditionally with clear apply/dry-run notices (including `bobp install --dry-run`), and retire `agents/BOB_AGENTS.md`. Sync this repository strictly via `uv run bobp update .` with zero drift (`uv run bobp diff .`), full automated regression coverage, and live harness memory verification (V-1..V-3).
*   **Tier**: Tier 2 (Minor/Fast-track) — combined story + architecture in `docs/sprints/USER_STORIES_AGENTS_SINGLE_SOURCE.md`, approved by Smith 2026-12-18 (`rubric STORIES` & `rubric ARCH` all PASS; Sprint 7 archived at `docs/sprints/TASK_SPRINT7.md`).
*   **Branch**: none (`docs/SDLC.md` §6 — work lands on `main` and is committed only when directed by the owner)
*   **Status**: Complete & closed out 2026-12-18 (`bobp 0.7.0` local commit authorized by owner; **no push and no PyPI release**; live V-1 Gemini OAuth and V-2 Claude 429/OD-2 recorded as pre-push/pre-release owner follow-ups in `docs/sprints/UAT_PLAN_SPRINT8.md`; archived at `docs/sprints/TASK_SPRINT8.md`).

---

## Stage 0: SDLC Gate (Blocker)

- [x] **Task 0.1:** Verify `docs/SDLC.md` exists and is current. (*Owner: Mouse | Level: L1 — bounded single-file check | Trace: N/A — sprint gate | Verification: `git ls-files docs/SDLC.md`*) — verified 2026-12-18. Pure Python stdlib (`>=3.10,<4`), zero new dependencies, runtimes, or Make targets; Morpheus §7 `Build-environment check: No`, so no Tank Phase 0 is required.

---

## Sequencing & Owner Decision Gates (Resolved / Tracked)

- **Sequencing Gate (Phase 1 blocker — CLEARED 2026-12-18):** Neo's allow-rules D1 fix passed Trin `*qa verify`, Switch `*sec review`, and Morpheus `*lead review` (`APPROVED`), and SEC-019/020/021 closed (`441 passed`, Switch `No blocking findings`, Morpheus `APPROVED`) before Sprint 8 Phase 1 started.
- **Owner Decision OD-1 (RESOLVED — 2026-12-18):** Owner selected **(a)** — warn-only unconditional overwrite with `check_overwrite_policy()` as a no-op seam (`ADR-AGS-2`, `ADR-AGS-6`; no `git` subprocess, no `--force`).
- **Owner Decision Q1 & OD-2 (`@AGENTS.md` import & Claude Code V-2):** Owner confirmed **Q1 = yes** (`@AGENTS.md` import counts as direct). Live **V-3 (Codex CLI)** PASSED; live **V-1 (Gemini CLI)** was blocked by interactive Google OAuth and **V-2 (Claude Code)** was blocked by HTTP 429 usage limit — both are recorded in `docs/sprints/UAT_PLAN_SPRINT8.md` as owner pre-push/pre-release live follow-ups (OD-2 remains open until V-2 runs post-reset).
- **Owner Decision — Repo docs outside source-only list (APPROVED — 2026-12-18):** Owner approved updating `README.md`, `docs/SDLC.md`, and `agents/PROJECT.md` in Sprint 8 closeout (completed by Tank and Oracle).

---

## Sprint Execution Phases

### Phase 1: Packaged Root Rules Template, Stubs & `BOB_AGENTS` Template Scrub
*Phase goal: Create `bobp/templates/root/{AGENTS,CLAUDE,GEMINI}.md.txt` from `bobp/templates/agents/BOB_AGENTS.md` and rewrite every `BOB_AGENTS` reference across all 18 packaged templates — strictly source-only under `bobp/templates/`, without running `bobp update .` yet.*

- [x] **Task 1.1:** Author packaged root rules templates and scrub `BOB_AGENTS` across `bobp/templates/` (source-only; no installed files touched; started after allow-rules D1 cleared Trin verification):
  - Moved `bobp/templates/agents/BOB_AGENTS.md` to `bobp/templates/root/AGENTS.md.txt` (`12,160 B`, `< 24 KiB`, 0 `../` links, 24/24 links valid, LF+UTF-8).
  - Added `bobp/templates/root/CLAUDE.md.txt` and `bobp/templates/root/GEMINI.md.txt` (`@`-free sentence → `@AGENTS.md` → marker).
  - Updated all 18 `BOB_AGENTS` template references (0 remaining in `bobp/templates/`).
  (*Owner: Bob | Level: L2 — coordinated source-only template edits across 20 files following §8.1–3 | Trace: STORY-AGS-1 AC 1–4, STORY-AGS-2 AC 1, STORY-AGS-4 AC 2 & 4, STORY-AGS-5 AC 5, ADR-AGS-1 | Verification: `git status --short bobp/templates/`, zero `BOB_AGENTS` in `bobp/templates/`, zero `../` in `bobp/templates/root/AGENTS.md.txt`, `12,160 B < 24576`, LF UTF-8*)
- [x] **Task 1.2:** Verify Phase 1 templates: all sections and Principles 1–11 preserved, session-start and delegation once each, 24/24 root-relative links valid, exact 3-part stubs, zero `BOB_AGENTS` in `bobp/templates/`, source-only edits. (*Owner: Trin | Level: L1 — bounded static template verification | Trace: STORY-AGS-1 AC 1–4, STORY-AGS-2 AC 1, STORY-AGS-4 AC 2 & 4, STORY-AGS-5 AC 5 | Verification: UAT-1 PASS in `docs/sprints/UAT_PLAN_SPRINT8.md` and `agents/CHAT.md`*)
- [x] **Task 1.3:** Execute Phase 1 Security Gate 5a quick pass on `bobp/templates/` diff. (*Owner: Switch | Level: L1 — bounded template-only quick pass | Trace: STORY-AGS-1, STORY-AGS-4, Architecture §6 | Verification: `security gate (sprint 8): No blocking findings` in `agents/CHAT.md`*)
- [x] **Task 1.4:** Execute Phase 1 Review checking rules-text fidelity, link resolution, and `ADR-AGS-1` alignment. (*Owner: Morpheus | Level: L1 — bounded template diff review | Trace: STORY-AGS-1, STORY-AGS-2, STORY-AGS-4, ADR-AGS-1 | Verification: `Sprint 8 review (Tasks 1.4/2.4/3.4): APPROVED` in `agents/CHAT.md`*)

### Phase 2: Root Rules Generator, `bobp install --dry-run`, OD-1 Seam & Automated Tests
*Phase goal: Implement `plan_root_rules()`, `place_root_rules()`, `diff_root_rules()`, `root_rules_notice()`, `check_overwrite_policy()` (OD-1 seam), `bobp install --dry-run`, and `agents/BOB_AGENTS.md` retirement with full TDD test coverage (restoring green `bobp make test` after Phase 1).*

- [x] **Task 2.1:** Write TDD tests first, then implement generator and CLI changes (source-only; no hand-edits to installed files):
  - Implemented `ROOT_RULES`, `plan_root_rules()`, `place_root_rules()`, `diff_root_rules()`, `root_rules_notice()`, `check_overwrite_policy()` (`OD-1 = (a)` no-op seam), CRLF-normalised compare (`ADR-AGS-4`), and `"agents/BOB_AGENTS.md"` in `RETIRED_FILES` in `bobp/tools/_skill_layout.py`.
  - Wired `_preflight`, `_update` (`place_root_rules` after `.gitignore` action append before `render()`, `root_rules_notice` after totals before `.gitignore`/Codex note), `install(..., dry_run=...)` (preserving `agents/` exit-1 guard, skipping `bobp tldr` hint on dry run), `pull`, and `diff` in `bobp/tools/_bob_manage.py` & `bobp/tools/bob_install.py`; also applied Morpheus cleanups (`\ufeff` BOM literal; `pyproject.toml` + `MANIFEST.in` `node_modules` exclusion).
  - Updated `tests/test_legacy_migration.py`, `tests/test_permissions.py`, `tests/test_role_migration.py`, and `tests/test_skill_spec.py` (including stale-path & 24 KiB Codex size guards).
  (*Owner: Neo | Level: L3 — cross-module layout engine, CLI `--dry-run`, preflight OD-1 seam, `_bob_manage._update` ordering, and full migration/spec test suite | Trace: STORY-AGS-1 AC 5–6, STORY-AGS-2 AC 4–5, STORY-AGS-3 AC 1–8, STORY-AGS-4 AC 1–3 & 5–6, STORY-AGS-5 AC 1–3 & 5, ADR-AGS-1..6 | Verification: focused `bobp make test-q` suites green + full `bobp make test`: **448 passed, 0 failed, 33 skipped, 460 subtests** *)
- [x] **Task 2.2:** Run Phase 2 UAT in scratch repos under `build/` (8/8 CLI & filesystem probes PASS: `install --dry-run`, overwrite notice/order/0 `.bak`, `update --dry-run`, dir-skip + exit 0, symlink replace leaving target intact, legacy `BOB_AGENTS` + `GEMINI.md` removal, CRLF idempotency, repeat no-op). (*Owner: Trin | Level: L2 — multi-scenario CLI and filesystem acceptance verification | Trace: STORY-AGS-1 AC 5–6, STORY-AGS-2 AC 4–5, STORY-AGS-3 AC 1–8, STORY-AGS-4 AC 1 & 5–6, STORY-AGS-5 AC 1–3 | Verification: UAT-2..UAT-8 PASS in `docs/sprints/UAT_PLAN_SPRINT8.md` and `agents/CHAT.md`*)
- [x] **Task 2.3:** Execute Phase 2 Security Gate 5a diff review (SEC-005/006/007 verified; `OD-1 = (a)` no-op, zero `git` subprocess; `.githooks` active; `bobp make security-scan` PASS across gitleaks, pip-audit, npm-audit). (*Owner: Switch | Level: L2 — symlink/boundary diff review | Trace: STORY-AGS-3 AC 6 & 8, ADR-AGS-3, ADR-AGS-6, Architecture §6 | Verification: `security gate (sprint 8): No blocking findings` in `agents/CHAT.md`*)
- [x] **Task 2.4:** Execute Phase 2 Code Review checking `ADR-AGS-1..6`, clean module boundaries, and test coverage (`rubric LOOP_IMPL` all PASS). (*Owner: Morpheus | Level: L2 — cross-file architectural and code review | Trace: STORY-AGS-1..5, ADR-AGS-1..6 | Verification: `Sprint 8 review (Tasks 1.4/2.4/3.4): APPROVED` in `agents/CHAT.md`*)

### Phase 3: Repo Dogfood Sync & Live Harness Verification (V-1..V-3)
*Phase goal: Sync this repository cleanly via `uv run bobp update .` with zero drift, and verify real session-start memory loading across Gemini CLI, Claude Code (resolving OD-2), and Codex CLI.*

- [x] **Task 3.1:** Dogfood sync in this repository: `uv run bobp update .` created `CLAUDE.md` and `GEMINI.md`, replaced `AGENTS.md`, removed `agents/BOB_AGENTS.md`; repeat `uv run bobp update .` printed `No changes.`; `uv run bobp diff .` zero drift; zero `BOB_AGENTS` in installed artifacts; `bobp make test` **448 passed, 0 failed, 33 skipped, 460 subtests**. (*Owner: Neo | Level: L1 — bounded dogfood sync and full test run | Trace: STORY-AGS-4 AC 2–3, STORY-AGS-5 AC 1–5 | Verification: `uv run bobp update .` (x2), `uv run bobp diff .` clean, `bobp make test` green*)
- [x] **Task 3.2:** Run live harness verification **V-1..V-3** and Phase 3 UAT:
  - **V-3 (Codex CLI `0.179.0`):** **PASS** (zero tool calls; quoted Principle 11 verbatim and confirmed trailing `Installed by bobp` marker without truncation).
  - **V-1 (Gemini CLI `0.33.0`):** **BLOCKED (external env/auth)** — prompted for interactive Google OAuth; recorded in `docs/sprints/UAT_PLAN_SPRINT8.md` as owner pre-push/pre-release live follow-up.
  - **V-2 (Claude Code `2.1.352`):** **BLOCKED (external rate limit)** — HTTP 429 5-hour limit; recorded in `docs/sprints/UAT_PLAN_SPRINT8.md` as owner pre-push/pre-release live follow-up (OD-2 remains open until verified post-reset).
  - Dogfood parity (`bobp diff .` clean) and source-only edit discipline verified PASS.
  (*Owner: Trin | Level: L2 — live verification across three harnesses with OD-2 gate | Trace: STORY-AGS-2 AC 2–4, STORY-AGS-5 AC 4–5, Architecture §8 V-1..V-3, Q1, OD-2 | Verification: UAT-1, UAT-9..11 recorded in `docs/sprints/UAT_PLAN_SPRINT8.md` and `agents/CHAT.md`*)
- [x] **Task 3.3:** Execute Phase 3 Security Gate 5a quick pass on dogfooded root files and `agents/BOB_AGENTS.md` removal. (*Owner: Switch | Level: L1 — bounded quick pass on synced artifacts | Trace: STORY-AGS-4, STORY-AGS-5 | Verification: `security gate (sprint 8): No blocking findings` in `agents/CHAT.md`*)
- [x] **Task 3.4:** Execute Phase 3 Review confirming dogfood parity, source-only compliance, and V-1/V-2 pre-push follow-up tracking; delegated approval to close Sprint 8, bump to `0.7.0`, and commit locally (no push/release). (*Owner: Morpheus | Level: L1 — bounded sync & live-verification review | Trace: STORY-AGS-2, STORY-AGS-5, ADR-AGS-1, OD-2 | Verification: `Sprint 8 review (Tasks 1.4/2.4/3.4): APPROVED` in `agents/CHAT.md`*)

---

## Stage 3: Sprint Closeout

- [x] **Task C.1:** Tank `*devops sdlc-check`: bumped `bobp/__init__.py` to `0.7.0`, updated `docs/SDLC.md` §7 & `Last verified`, enabled `.githooks/pre-commit` (`install-hooks`), ran `bobp update .`/`diff .` (0 drift), `bobp make test` (448p/0f/33s/460sub), `bobp make security-scan` (PASS), and `bobp make build` — wheel inspection caught 5 leaked katex `.py` files under `node_modules/`, fixed by Neo in `MANIFEST.in` & `pyproject.toml`, verified **0 `node_modules`** entries in `bobp-0.7.0` wheel (149 files) and sdist (251 entries). (*Owner: Tank | Level: L2 — clean-environment conformance check plus owner-approved SDLC §7 update | Trace: N/A — closeout | Verification: `bobp make test`, `bobp make security-scan`, `bobp make build`, wheel/sdist inspection*)
- [x] **Task C.2:** Oracle `*ora groom` PASS: updated `README.md`, `agents/PROJECT.md` (0 `BOB_AGENTS` refs), and `docs/LESSONS.md` (SEC-019 `safe_which`), verified LF+UTF-8, links, rubric hygiene, and `bobp diff .` clean; ready for `bobp chat-report --moniker SPRINT_8` immediately after Mouse retro & Cypher launch. (*Owner: Oracle | Level: L1 — bounded doc grooming, owner-approved doc sync, and sprint report | Trace: N/A — closeout | Verification: `*ora groom PASS` in `agents/CHAT.md` & post-close `bobp chat-report --moniker SPRINT_8`*)
- [x] **Task C.3:** Authored `docs/sprints/UAT_PLAN_SPRINT8.md` covering `STORY-AGS-1..5`, R1–R5 UX surfaces, and V-1..V-3 live checks. (*Owner: Trin | Level: L1 — bounded UAT plan authoring | Trace: STORY-AGS-1..5 | Verification: `docs/sprints/UAT_PLAN_SPRINT8.md` verified by Smith `rubric UAT` all PASS*)
- [x] **Task C.4:** Smith `*user test` + `*user approve` PASS: 6/6 live E2E CLI probes PASS (`install --help/--dry-run`, `CLAUDE.md` overwrite notice/placement/0 `.bak`, `update --dry-run` wording, `AGENTS.md` dir-skip + exit 0, repeat no-op, clean dogfood parity); `rubric UAT: COVER=PASS STEPS=PASS EVID=PASS FAIL=PASS DATA=PASS`. (*Owner: Smith | Level: L2 — multi-surface live E2E UX acceptance | Trace: STORY-AGS-1..5 | Verification: `*user approve` in `agents/CHAT.md`*)
- [x] **Task C.5:** Mouse `*sprint retro`: recorded Sprint 8 velocity (19 tasks: 1 L3, 7 L2, 11 L1) and retro highlights in `agents/mouse/sprint_log.md`, archived completed board to `docs/sprints/TASK_SPRINT8.md`, updated `agents/mouse/state.md`, and posted closeout summary to `agents/CHAT.md`. (*Owner: Mouse | Level: L1 — bounded retro and sprint log update | Trace: N/A — closeout | Verification: retro posted in `agents/CHAT.md`, `agents/mouse/sprint_log.md` and `docs/sprints/TASK_SPRINT8.md` updated*)
- [x] **Task C.6:** Sprint 8 closeout & local `0.7.0` commit authorization (per owner autonomous-completion directive and Morpheus delegated approval; **local commit only — push and PyPI release remain explicit owner actions** per `docs/SDLC.md` §6/§7, after V-1/V-2 live spot-checks). (*Owner: Cypher | Level: L1 — bounded release decision | Trace: N/A — release decision | Verification: closeout/launch recorded in `agents/CHAT.md`*)

---

## Backlog (outside Sprint 8)

- [ ] **EVAL-E2E — Deferred (2026-12-10):** Reconsider end-to-end sprint/performance evaluation when the user reopens it. Preserve the proposal in `docs/sprints/PLAN_SPRINT_EVAL.md`, including runtime/token cost concerns and baseline measurement ideas. Existing persona-level evaluations remain the current approach. No E2E implementation or live runs are authorized. (*Owner: Mouse — tracking | Resume condition: explicit user direction; no active sprint assignment*)
- [ ] **CRLF-NORM-DEBT — Follow-up (2026-12-18):** Extend CRLF-normalised comparison (`ADR-AGS-4`) to non-root packaged files so Windows `core.autocrlf` checkouts do not churn during `bobp update` / `bobp diff`. (*Owner: Mouse — tracking | Source: `docs/sprints/USER_STORIES_AGENTS_SINGLE_SOURCE.md` §10 Debt*)
- [ ] **LIVE-V1-V2 — Owner Pre-Push / Pre-Release Spot-Check (2026-12-18):** Run live **V-1** (Gemini CLI `/memory show` after interactive Google OAuth sign-in) and **V-2** (Claude Code `/memory` after 5-hour rate-limit reset to confirm 1x vs. 2x load and decide **OD-2**) before pushing or releasing `0.7.0`. (*Owner: Owner / Trin — tracking | Source: `docs/sprints/UAT_PLAN_SPRINT8.md` UAT-9 & UAT-10*)
