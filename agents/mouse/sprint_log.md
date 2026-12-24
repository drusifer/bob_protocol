# Sprint Log

## EVAL_CLI — 2026-12-20 planning (`agents/tasks/eval-cli/`, Tier 2 pivot)

User decision: drop `inspect-ai` (`bobp[evals]`) in favor of a KISS `build/eval` workspace + real subscription-backed CLI harnesses (`claude`, `codex`, `gemini` headless) and offline argv `--cmd` stub hook.
Prior sprint `inspect-eval` (9/9 `[x]`) archived intact at `docs/sprints/inspect-eval/` (no `bobp chat-report` run during active mid-session pivot).
Board folder: `agents/tasks/eval-cli/` (`"sprint": "eval-cli"` in `task.md`).

| Phase | Tasks | Scope | Owners |
|-------|-------|-------|--------|
| `phase-0-deps-arch` | `ECLI-0.1` (L2, `[x]`), `ECLI-0.2` (L2, `[x]`) | Remove `inspect-ai` extra/lock/`.venv` + `Makefile`/`docs/SDLC.md`; write `ARCH_EVAL_CLI.md` + supersede `ARCH_INSPECT_EVAL.md` | Tank, Morpheus |
| `phase-1-impl` | `ECLI-1.1` (L3, `[x]`) | Replace `workflow.py`/`snapshot.py` with `workspace.py`, simplify `report.py`/`__init__.py`, reuse `checks.py`, swap offline stub tests | Neo |
| `phase-2-docs` | `ECLI-2.1` (L1, `[x]`), `ECLI-2.2` (L1, `[x]`) | Update `bobp/templates/` eval docs/skills + sync/diff mirrors; update `agents/PROJECT.md` + `docs/DECISIONS.md` (`ADR-ECLI-1..4`) | Bob, Oracle |
| `phase-3-verify` | `ECLI-3.1` (L2, `[x]`), `ECLI-3.2` (L2, `[x]`) | Full `test`/`build` + offline CLI smoke; `security-scan` + `workspace.py` security review | Trin, Switch |

Planned complexity tally: 7 tasks (L1:2, L2:4, L3:1, L4:0). Status (2026-12-20): **COMPLETE (7/7 `[x]`)** — `ECLI-0.1` Tank PASS, `ECLI-0.2` Morpheus PASS, `ECLI-1.1` Neo PASS, `ECLI-2.1` Bob PASS, `ECLI-2.2` Oracle PASS, `ECLI-3.1` Trin PASS (`D1` closed; `526p/12skip/504sub`, wheel `148` & sdist `246`, `bobp diff .` clean), `ECLI-3.2` Switch `No blocking findings` (`0 Critical/High/Medium`; `gitleaks` 311 commits / 0 leaks; `pip-audit` high PASS across `--extra dev` only with 0 `evals`/`inspect-ai`; `gitleaks dir bobp/eval/` 0 leaks; `workspace.py` `shell=False` + raw-path `validate_path_chain` + zero API keys + `checks.py` intact; non-blocking Low/Info notes in `agents/switch/reviews/2026-12-20-eval-cli.md`). Backlog (9 `[ ]` items) untouched. No commit, push, or archive performed pending user decision.

## INSPECT_EVAL — 2026-12-20 planning (`docs/sprints/inspect-eval/`, archived)

Stories: `docs/sprints/USER_STORIES_INSPECT_EVAL.md` (`STORY-IEVAL-1`..`6`)
Architecture: `docs/sprints/ARCH_INSPECT_EVAL.md` (`ADR-IEVAL-1`..`6`)
Design Gates: Smith Gate 2 `APPROVE` (`agents/smith/INSPECT_EVAL-gate2-review.md`), Switch Gate 2b `No blocking findings` (`agents/switch/reviews/2026-12-20-inspect-eval-design.md`)
Board folder: `agents/tasks/inspect-eval/` (hyphenated to satisfy `bobp/tools/_task_board.py` `FOLDER` regex `[a-z0-9][a-z0-9-]{0,63}`).

| Phase | Tasks | Scope | Owners |
|-------|-------|-------|--------|
| `phase-0-build-env` | `IEVAL-0.1` (L2) | `pyproject.toml`, `MANIFEST.in`, `uv.lock`, `.venv`, `Makefile`, `security-scan-python`, `docs/SDLC.md`, `agents/PROJECT.md` | Tank |
| `phase-1-impl` | `IEVAL-1.1` (L3), `IEVAL-1.2` (L2), `IEVAL-1.3` (L2) | `bobp/eval/` + legacy removal + 4 test suites; QA UAT; Switch Gate 5a | Neo, Trin, Switch |
| `phase-2-review` | `IEVAL-2.1` (L2), `IEVAL-2.2` (L1) | Architecture/code review; SDLC/build/diff conformance check | Morpheus, Tank |
| `phase-3-closeout` | `IEVAL-3.1` (L1), `IEVAL-3.2` (L1), `IEVAL-3.3` (L1) | ADR/doc grooming; live E2E UX test; retro & launch disposition | Oracle, Smith, Cypher |

Planned complexity tally: 9 tasks (L1:4, L2:4, L3:1, L4:0). Status (2026-12-20): **COMPLETE / LAUNCH-READY** — all 9 tasks verified & checked `[x]` (`IEVAL-0.1` Tank PASS, `IEVAL-1.1` Neo DONE/`D1` fixed, `IEVAL-1.2` Trin PASS `31p/38sub` + `7p/8sub` post-`D1` & 11 offline scenarios, `IEVAL-1.3` Switch `No blocking findings` / gitleaks 302 commits / 0 leaks / `pip-audit` high PASS across 88 pkgs, `IEVAL-2.1` Morpheus APPROVE `LOOP_IMPL` all A, `IEVAL-2.2` Tank PASS `M8` fixed / wheel 149 entries / `bobp diff .` clean / `14p/0skip/24sub`, `IEVAL-3.1` Oracle PASS, `IEVAL-3.2` Smith APPROVE 17/17 live E2E UX probes, `IEVAL-3.3` Cypher launch disposition at `agents/cypher/IEVAL-3.3-launch.md`). Superseded backlog items (`EVAL-L`, `EVAL-8`, `EVAL-9`, `DOCTOR-1`) remain untouched pending explicit user decision. No commit/push/release performed.

## EVAL Enhancements — 2026-12-19 feasible checkpoint (not sprint close)

EVAL-14 complete: seven required role retros collected in CHAT and synthesized in agents/mouse/EVAL-14-retrospective.md. Gate checklist: agents/mouse/EVAL-14-gate-checklist.md. Archive: docs/sprints/TASK_EVAL_CHECKPOINT.md; prior PRE_ORACLE board and all failed attempts retained. Root task.md remains authoritative.

Supported outcomes: EVAL-11 Windows source-copy PASS (666 passed/37 skipped/464 subtests; sixteen actual offline Promptfoo cases; build/package regression PASS;30,534 protected entries unchanged), EVAL-12 independent Oracle SDLC/grooming PASS, EVAL-13 Smith scoped APPROVED. EVAL-7 implementation and EVAL-10 scoped architecture recorded complete. Current checkpoint supersedes prior pending-status notes, not evidence.

Complexity tally for active EVAL tasks only: 31 recorded complete (L1:5, L2:24, L3:2, L4:0); three open (L1:0, L2:0, L3:3, L4:0). This is a task-entry tally, not accepted-story velocity or a full sprint completion metric; it includes scoped Windows/review outcomes. Open EVAL-L/8/9 retain Linux acceptance/security coverage gaps; EVAL-15 disposition is complete with supported Windows/offline acceptance and full acceptance HOLD (agents/cypher/EVAL-15-disposition.md); EVAL-16 checkpoint report is complete (405 messages preserved; 106 selected hashes unchanged at generation). No task count converts skipped or synthetic evidence to executed correctness.

Retrospective proposals sent to Cypher: genuine Linux evidence first when authorized prerequisites exist; earlier hermetic copy/path-budget validation; actual provider/assertion/report/child-status checks; clearer executor/child/eligibility guidance and one dated current checkpoint. No new implementation assignments. No Make/tests/source edits by Mouse, no launch/commit/push/release/paid benchmark.

## EVAL Enhancements — 2026-12-18 planning
Plan awaiting EVAL-P architecture review. Phase 0 mechanism and independent expectations; Phase 1 core benchmark increment plus Trin/Switch/Morpheus gates; Phase 2 integrated Promptfoo workflow/report increment plus identical gates; Stage 3 conformance, docs, Smith UAT, retro, launch and report. Canonical tasks only in root task.md. Historical EVAL-E2E deferral superseded; no live measurements or execution claimed.

## SPRINT_1 — Chat Archive & Report

Stories: `docs/sprints/USER_STORIES_SPRINT1.md`
Architecture: `docs/sprints/ARCH_SPRINT1.md`
UAT: `docs/sprints/UAT_PLAN_SPRINT1.md`

| Phase | Scope | Owner |
|-------|-------|-------|
| 1 | `bobp/tools/chat_report.py` (archive + combine) + `cli.py` registration + tests | Neo |
| 2 | `chat_diagram.py` word-wrap (textwrap + `<br/>`, raised cap) + tests | Neo |
| 3 | `chat_merge.py` conflict-marker stripping + dedup + tests | Neo |
| 4 | Wire archive step into `agents/skills/sprint/SKILL.md` (Stage 3 Step 7) and `agents/oracle/SKILL.md` (`*ora archive`) | Neo |

Each phase: Neo impl → Trin UAT → Morpheus review, per Bloop. Kept small (1 file + tests each) to avoid context overflow.

## SPRINT_2 — Version-Aware bobp (Tier 2)

Stories + architecture (combined): `docs/sprints/USER_STORIES_SPRINT2.md`
Task board: root `task.md`

| Phase | Scope | Owner |
|-------|-------|-------|
| 1 | `bobp --version`/`-V`; `install`/`update` write `agents/.bobp-version` + tests | Neo |
| 2 | `bobp/tools/_version_check.py` + `_common.find_project_root_or_none()` + dispatcher wiring; notify-only stderr notice, no prompt + tests | Neo |

Each phase: Neo impl → Trin UAT → Switch security review → Morpheus review. No Phase 0 (no build-environment change).

## SPRINT_3 — Spec-Compliant Skills, No Links (Tier 1)

Stories + architecture: `docs/sprints/USER_STORIES_SPRINT3.md`
Task board: root `task.md` (Sprint 2's board is saved as `docs/sprints/TASK_SPRINT2.md`)

| Phase | Scope | Owner |
|-------|-------|-------|
| 1 | `_skill_layout.place_skills`, ownership manifest, spec test, install/update place real skills in `.claude/skills/` | Neo |
| 2 | no-links setup, legacy migration and link removal, root `AGENTS.md` | Neo |
| 3 | per-skill `evals/evals.json`, `load_evals`, remove `catalog.json` | Neo |
| 4 | `rewrite_path_refs` on templates and this repo | Neo, Tank |
| 5 | size limits, `references/`, enforcing tests | Bob |
| 6 | descriptions, Gotchas, conditional pointers, cleanup | Bob |
| 7 | agent-safe subcommands (`--help`, `--dry-run`, `--yes`, exit codes) | Neo |

Status (2026-11-28): **COMPLETE & LAUNCHED (`*pm launch SPRINT_3`)**. All Phases 1–7, the Owner Amendment (`.agents/skills/` real dirs, zero symlinks), and Stage 3 Closeout (Tank clean rebuild + SDLC §3/§7/§9 updates, Oracle grooming + `CHAT_SPRINT_3` report, Smith E2E UX `APPROVE`, Team Retro, Cypher Launch) finished. Full suite: `368 passed, 2 skipped, 397 subtests`, Mermaid lint, security-scan, and package build (`bobp-0.3.1`) green.
Findings this sprint: SEC-005 (symlink/FIFO stamp hang), SEC-006 (stamp/manifest written through symlinks), SEC-007 (escape sequences in echoed names) — all fixed.
Sprint 3 Retro Backlog:
- Smith HCI polish (#1–#6): `trace-annotate --help` stale script path; 1-line subcommand descriptions in `bobp --help`; `setup-agent-links` runtime banner wording; `persona-eval --all` help `"catalog"` wording; `bob-tools/SKILL.md` 256-vs-512 chat limit note; `clean --dry-run`/`--help` mentioning `teardown_agent_links --keep-mcp`.
- Open security backlog: remaining install/update writes (`state.md`, `CHAT.md`, `copy2`) following planted destination symlinks.
- Pending owner decisions: commit/version bump/release (`docs/SDLC.md` §6/§7); approve a live paid Codex+TypeSafe `bobp persona-eval` run (Task 3b.3); whether `--baseline` should become default.

## SPRINT_4 — `bobp merge` for Timestamped Documents (Tier 1, KISS)

Stories + architecture: `docs/sprints/USER_STORIES_SPRINT4.md`
Task board: root `task.md`

| Phase | Scope | Owner |
|-------|-------|-------|
| 1 | Replace `chat_merge.py` with `bobp/tools/merge.py` (`bobp merge`), multi-format parser (`chat`/`heading`/`metadata`), post-conflict cleanup + preamble guard, asc/desc order, SEC-005/006/007 I/O, update `chat_report.py` & `setup_agent_links.py`, tests | Neo |
| 2 | Add `--git-driver BASE OURS THEIRS` 3-way merge driver + real-`git` E2E tests | Neo |
| 3 | Update `--help` opt-in Git snippet & active skills/templates/docs (remove stale `chat-merge` refs) | Bob, Oracle |

Each coding phase: Neo impl → Trin UAT → Switch security review → Morpheus review. No Phase 0 (pure Python stdlib, no build-env change).

## SPRINT_5 — Harness-Native Subagent Definitions & Evaluation (Tier 1)

Stories + architecture: `docs/sprints/USER_STORIES_SPRINT5.md`
Evaluation report: `docs/sprints/EVAL_SPRINT5_SUBAGENTS.md`
UAT plan: `docs/sprints/UAT_PLAN_SPRINT5.md`
Task board: root `task.md` (`docs/sprints/TASK_SPRINT5.md`)

| Phase | Scope | Owner |
|---|---|---|
| 1 | `bobp/tools/_subagent_layout.py` (30 compiled subagents across `.claude/agents/*.md`, `.codex/agents/*.toml`, `.gemini/agents/*.md`, `agents/.bobp-subagents` manifest, pre-flight parent-chain & SEC-005/006/007 checks, stdlib YAML/TOML emitters, `.gitignore` negation checks), CLI wiring (`install`/`update`/`pull`/`diff` + `--help`), `tests/test_subagent_layout.py` | Neo |
| 2 | `.gitignore` allowlist (`.claude/*` + `!.claude/agents/`), remove stray 0-byte `.codex` file, dogfood `bobp update .` + repo-parity test, sync README/`bob-tools`/`SDLC.md`, author `docs/sprints/EVAL_SPRINT5_SUBAGENTS.md` | Neo, Oracle, Trin, Smith, Morpheus |

Status (2026-11-28): **COMPLETE & LAUNCHED (`*pm launch SPRINT_5`)**. Full suite `384 passed, 2 skipped, 435 subtests`, Mermaid lint, security-scan, package build (`bobp-0.3.1`), Switch Gate 5a, Morpheus review, and Smith E2E UX `APPROVE` all green.
Sprint 5 Retro Backlog:
- Smith polish (#1–#3): mention Claude Code in `README.md` line 4 opening sentence & subagents in `bobp/templates/README.md` `update` inline comment; align `install --help` vs `update --help` harness path phrasing; print `No differences found.` on clean `bobp diff`.
- Morpheus polish: remove unused `must_exist` param in `_check_dir_chain`, hoist `import json`, add `getattr(os, "O_NONBLOCK", 0)`, add `Skipped subagent diff:` message on oversized manifest/symlinked harness dir, optional early pre-flight in `install()`.
- Owner decision: after spot-checking real Claude ↔ Codex ↔ Gemini switching, choose Option 1 (keep all 3 default), Option 2 (Claude-only or `--subagents` opt-in), or Option 3 (drop cleanly via `ADR-S5-1`); also decide commit/version bump/PyPI release (`docs/SDLC.md` §6/§7).

## SPRINT_6 — Specialized Personas (WHO) & Role Skills (HOW) (Tier 1)

Stories + architecture: `docs/sprints/USER_STORIES_SPRINT6.md`
UAT plan: `docs/sprints/UAT_PLAN_SPRINT6.md`
Task board: `docs/sprints/TASK_SPRINT6.md`

Status (2026-11-28): COMPLETE & LAUNCHED (uncommitted). 402 passed, 2 skipped; lint, security-scan, build green.
Retro:
- Interrupted mid-Phase 1; the task board showed nothing done although the files existed. Check off tasks as files land.
- The Phase 1 fidelity review (diff against HEAD) found 4 lost rules; keep that check for any prompt restructure.
- Task 2.1 tests were written after the implementation, not tests-first.
Backlog: live `persona-eval` run (owner approval); `install --force` should also remove obsolete persona dirs; interactive harness spot check.

## SPRINT_7 — Multi-Harness Compact Blocking & `/prep-clear` → `/clear` → `/resume` (Tier 1)

Stories: `docs/sprints/USER_STORIES_SPRINT7.md`
Architecture: `docs/sprints/ARCH_SPRINT7.md`
UAT: `docs/sprints/UAT_PLAN_SPRINT7.md`
Task board: root `task.md` (Sprint 6's board is archived at `docs/sprints/TASK_SPRINT6.md`)

| Phase | Scope | Owner |
|---|---|---|
| 1 | Extract `_check_dir_chain`/`_read_regular_safe` to `_common.py`, implement `bobp block-compact` + `cli.py` + `_version_check.py`, implement `_hook_layout.py` (`HARNESS_HOOK_SPECS` for Claude/Gemini/Codex), wire `_bob_manage.py` (`install`/`update`/`--dry-run`/`diff`) + unified `fix_gitignore(extra_paths=...)` with Switch Gate 2b hardening & Smith Gate 2 polish, TDD tests | Neo |
| 2 | Author standalone `resume` skill (33 → 34 skills), scrub `/compact` across skills/docs, update `ROOT_AGENTS_POINTER_TEXT`, add spec/regression tests, dogfood `bobp update .` / `diff .` / `test` / `lint` | Bob, Neo |

Status (2026-12-16): **RETRO COMPLETE — READY FOR LAUNCH (`*pm launch SPRINT_7`)**. Phases 1–2 and Stage 3 Closeout (Tank SDLC §7 update + clean rebuild: 403 tests green, lint, security-scan, build, diff; Oracle grooming + SDLC rubric PASS; Trin `UAT_PLAN_SPRINT7.md`; Smith E2E UX `*user approve`) all passed with zero rework.
Velocity (through Task C.5): 15 completed tasks (1 × L3, 7 × L2, 7 × L1); 1 × L1 pending (`C.6` Cypher launch).
Retro:
- **Went well:** Zero-rework multi-gate flow across Phases 1–2; DRY architecture (`_common.py` shared safe-I/O, data-driven `HARNESS_HOOK_SPECS`, single `bobp block-compact` command); Switch Gate 2b hardening caught all 6 edge cases before coding; clean rebuild passed 403 tests, lint, security-scan, and build.
- **Watch / carry forward:** Interactive harness TUI spot-check for Claude Code / Gemini CLI / Codex CLI `/hooks` trust; Python SAST scanner gap in `make security-scan`.
- **Backlog:** `EVAL-E2E` stays deferred (explicit user direction required to reopen). Commit/version bump/release remain owner decisions per `docs/SDLC.md` §6/§7.

## SPRINT_8 — `AGENTS.md` Single Source of Operating Rules (Tier 2)

Stories + architecture (combined): `docs/sprints/USER_STORIES_AGENTS_SINGLE_SOURCE.md` (Smith approved 2026-12-18: `STORIES` & `ARCH` all PASS)
Task board: root `task.md` (Sprint 7's board is archived at `docs/sprints/TASK_SPRINT7.md`)

| Phase | Scope | Owner |
|---|---|---|
| 1 | Move `BOB_AGENTS.md` → `bobp/templates/root/AGENTS.md.txt` (merged session-start + delegation, root-relative links, `<24 KiB`), add `CLAUDE.md.txt` & `GEMINI.md.txt` stubs, scrub `BOB_AGENTS` across 18 packaged templates (source-only, no `bobp update .` yet; `bobp make test` deferred to Phase 2) — **all of Sprint 8 sequenced AFTER Neo's allow-rules D1 fix clears Trin verification** | Bob |
| 2 | Implement `plan_root_rules`/`place_root_rules`/`diff_root_rules`/`root_rules_notice`/`check_overwrite_policy` (OD-1 seam) in `_skill_layout.py`, wire `_bob_manage.py` (`place_root_rules` after `.gitignore` action append) & `bob_install.py` (`--dry-run`, plus `bob_update.py --force` if OD-1 (b)/(c)), full TDD test suite | Neo |
| 3 | Dogfood `uv run bobp update .` + `diff .` clean + full test suite; live harness verification **V-1..V-3** (Gemini, Claude Code double-load / OD-2, Codex) | Neo, Trin |

Each phase: impl → Trin UAT → Switch security review (Gate 5a; full subprocess review in Phase 2 if OD-1 (b)/(c) selected) → Morpheus review. No Phase 0 (pure Python stdlib, `Build-environment check: No`).
Pending owner decisions tracked in `task.md`: OD-1 (untracked/non-git overwrite policy), Q1 & OD-2 (`@AGENTS.md` import & Claude Code V-2 double load), and owner-gated repo doc updates (`README.md`, `docs/SDLC.md`, `agents/PROJECT.md` in Stage 3 Closeout).
Status (2026-12-18): **COMPLETE & CLOSED OUT (`bobp 0.7.0` local commit only; no push/release)**. Delivered alongside Windows/Linux portability & security hardening (SEC-019/020/021 closed, bootstrap `deps` SEC-022/023 closed, allow-rules D1 closed, `.githooks` enabled). All Sprint 8 Phases 1–3 and Stage 3 Closeout passed: `bobp make test` **448 passed, 0 failed, 33 skipped, 460 subtests**; 8/8 Trin scratch probes + live **V-3 (Codex CLI)** PASS (`docs/sprints/UAT_PLAN_SPRINT8.md`); Switch `No blocking findings` + full `bobp make security-scan` PASS (gitleaks, pip-audit, npm-audit); Morpheus `APPROVED` (`LOOP_FIX` & `LOOP_IMPL` all PASS); Smith `*user approve` (6/6 live CLI probes, `rubric UAT` all PASS); Oracle groomed `README.md`, `agents/PROJECT.md`, `docs/LESSONS.md`; Tank bumped `bobp` to `0.7.0`, updated `docs/SDLC.md`, caught & verified fix for `node_modules` wheel/sdist leak (`0 node_modules` in `bobp-0.7.0` wheel/sdist). Archived board: `docs/sprints/TASK_SPRINT8.md`.
Velocity: 19 completed tasks (1 × L3, 7 × L2, 11 × L1).
Retro:
- **Went well:** Morpheus Step 3a caught the Phase 1 sequencing dependency on allow-rules D1 before coding started, avoiding broken mid-sprint tests; zero-rework Phases 1–3 with `12,160 B` root `AGENTS.md` and zero `BOB_AGENTS` drift; Tank's closeout wheel/sdist audit caught a real `node_modules` packaging leak (5 katex `.py` files) fixed cleanly in `MANIFEST.in` and `pyproject.toml`.
- **Watch / carry forward:** Owner pre-push/pre-release live spot-check for **V-1** (Gemini CLI `/memory show` after interactive OAuth); bare Windows & Linux/macOS live `make deps` runs; Python SAST scanner gap in `make security-scan`; keep `bobp make test-q` `ARGS` free of nested single quotes for Windows `cmd.exe`.
- **Post-close Backlog Bloop & Live V-2 Follow-up (2026-12-18 — DONE):**
  - **`CRLF-NORM-DEBT` CLOSED:** Extended shared `file_matches_lf` / `normalize_lf` across non-root packaged files (skills, subagents, docs/templates, `diff`).
  - **Hardening & portability polish CLOSED:** `make.py` `clean` `build.out` deque tail fix; Windows junction guard + `open_nofollow` `samestat` + `printable()` hygiene + `chat` `_drop_message` race retries; `test_chat_leader_election.py` 9/9 live on Windows (skips dropped 33 → 25); hermetic `PYTHONPATH` in `conftest.py` & subprocess tests. Full suite: **464 passed, 0 failed, 25 skipped, 460 subtests**; Trin 4/4 isolated probes PASS; Switch `No blocking findings` (`bobp make security-scan` PASS).
  - **`V-2 (Claude Code 2.1.352)` LIVE PASS / `OD-2` RESOLVED:** Single deduplicated 1x load of `AGENTS.md`, Principle 11 quoted verbatim with `--tools ""` (keep `CLAUDE.md` stub, zero double-load). `UAT_PLAN_SPRINT8.md` now **10 PASS / 0 FAIL / 1 BLOCKED** (`V-1` Gemini OAuth).
- **Backlog:** `EVAL-E2E` (deferred 2026-12-10); `LIVE-V1` (owner pre-push/pre-release Gemini CLI OAuth `/memory show` spot-check). Push and PyPI release remain explicit owner decisions per `docs/SDLC.md` §6/§7.
