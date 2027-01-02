# Agent State

## Context
2027-01-01 backlog add (`*sm add MAKE-1`):
- Registered owner-approved backlog task `agents/tasks/backlog/MAKE-1.md` (Owner: Neo, Level: L2, standalone `bobp-handoff` fence): per-agent `agents/<persona>/build.out` logging, `.gitignore` + root `.ignore`, bounded `bobp make --grep`/`--tail`, drop auto `[make]->[all] *build*` & `is_make_build` hack, doc sync note (`bob-tools`/`make` + Tank `docs/SDLC.md`).
- Left `agents/tasks/evals-evolve/` untouched; `EE-6.1` D3 Option A fix is routed separately to Neo by conductor.

2027-01-01 Sprint `evals-evolve` Stage 1 Step 3 planning (`*sm plan evals-evolve`):
- Inputs cleared: `USER_STORIES_EVALS_EVOLVE.md` (Smith Gate 1 `APPROVE`), `ARCH_EVALS_EVOLVE.md` (Smith Gate 2 `APPROVE`, Switch Gate 2b `No blocking findings`), `evals-evolve-gate1-review.md`, `evals-evolve-gate2-review.md` (`G2-P1`..`G2-P8`), `2027-01-01-evals-evolve-design.md` (Checks #1–#10; `OQ-1`/`OQ-5`/`OQ-6` recommendations).
- Archived completed `agents/tasks/eval-cli/` (all 7 `ECLI-*` `[x]`) intact via `mv` to `docs/sprints/eval-cli/`. Left `agents/tasks/adhoc/` and `agents/tasks/backlog/` untouched.
- Created Tier-1 board `agents/tasks/evals-evolve/` (`"sprint": "evals-evolve"` in `task.md`, 9 phases of 1–3 tasks each, 23 tasks `EE-0.1`..`EE-8.2`, L1:2 L2:16 L3:5 L4:0). Separate 3-task gate phases (`phase-2`, `phase-4`, `phase-6`: Trin → Switch → Morpheus) follow each coding phase (`phase-1`, `phase-3`, `phase-5`) so every phase strictly satisfies `PLAN` rubric `SIZE` (1–3 tasks). Closeout splits across `phase-7-closeout-a` (`EE-7.1`..`7.3`) and `phase-8-closeout-b` (`EE-8.1`..`8.2`).
- Open owner decisions (`OQ-1`..`6`) documented in `sprint.md`, defaulting to Switch recommendations (`OQ-6` Option B repo-only `eval_suites/`, `OQ-5` tightened `permissions.deny` with unchanged `_hook_layout.py`, `OQ-1` pinned `uvx` + `--offline` note).
- Verified `uv run bobp tasks` (exit 0), zero `RUBRIC-`/`TODO[` markers, and `uv run bobp handoff` (23/23 exit 0). No tests, builds, commits, pushes, or nested agents run.

2026-12-20 Sprint `EVAL_CLI` pivot planning (`*sm plan eval-cli`):
- User dropped `inspect-ai` (`bobp[evals]`) in favor of KISS `build/eval` workspace (`pip install bobp`, `bobp install .`) + real subscription-backed CLI harnesses (`claude`, `codex`, `gemini` headless) and offline argv `--cmd` stub hook.
- Archived completed `agents/tasks/inspect-eval/` (9/9 `[x]`) intact to `docs/sprints/inspect-eval/` (folder board holds one active sprint in `task.md`; skipped `bobp chat-report` during active mid-session pivot).
- Registered Tier-2 pivot sprint `agents/tasks/eval-cli/` (`"sprint": "eval-cli"` in `task.md`) with 4 phases and 7 tasks (`ECLI-0.1` Tank [in-flight], `ECLI-0.2` Morpheus [in-flight], `ECLI-1.1` Neo, `ECLI-2.1` Bob, `ECLI-2.2` Oracle, `ECLI-3.1` Trin, `ECLI-3.2` Switch).
- Kept `agents/tasks/backlog/` (9 `[ ]` items) untouched. Verified `uv run bobp tasks` (exit 0) and `uv run bobp handoff <owner> <ID>` (all 7 exit 0). No commits, pushes, or tests run.

2026-12-20 `*sm` backlog grooming (post-`INSPECT_EVAL`):
- Retired (deleted from `agents/tasks/backlog/`, since folder mode treats every `.md` as an active task and `[x]` would falsely imply the legacy Promptfoo/`bwrap` checks ran): `EVAL-L.md`, `EVAL-8.md`, `EVAL-9.md`. Historical reports preserved untouched under `agents/tank/`, `agents/trin/`, `agents/switch/reviews/`, `docs/sprints/`, and `docs/SDLC.md`.
- Removed obsolete `Linux acceptance work (EVAL-8, EVAL-9, EVAL-L)` constraints block from `agents/tasks/backlog/phase.md`.
- Trimmed `DOCTOR-1.md` to shadowed/stale global `bobp` install detection/warning only (dropped obsolete Promptfoo `0.126.0` and Linux `bwrap` checks; kept read-only / no `system-install` guardrails).
- Trimmed deleted `bobp/tools/persona_eval_workspace.py (329)` reference from `JUNC-1.md` and noted both `_skill_layout.py` and `_bob_manage.py` should be re-scanned for additional `is_symlink()` sites before assignment.
- Kept remaining 7 backlog items: `SDLC-1`, `SDLC-2`, `SEC-028`, `STATE-1`, `UX-1` (verified open; note `build/smith-3.2/` absent on this Linux checkout), plus flagged for user decision: `EVAL-E2E` (deferred 2026-12-10; `PLAN_SPRINT_EVAL.md:16` references deleted `bobp/tools/persona_eval.py`) and `LIVE-V1` (V-1 Gemini CLI OAuth still open in `docs/SDLC.md` §9, but text cites already-released `0.7.0` instead of next release after `0.7.1`).
- Validated `uv run bobp tasks` exit 0 (zero problems). No commits, pushes, tests, or Sprint Close executed.

2026-12-20 Sprint `INSPECT_EVAL` planning (`*sm plan INSPECT_EVAL`):
- Inputs read and cleared: `docs/sprints/USER_STORIES_INSPECT_EVAL.md`, `docs/sprints/ARCH_INSPECT_EVAL.md`, `agents/smith/INSPECT_EVAL-gate2-review.md` (`APPROVE`), `agents/switch/reviews/2026-12-20-inspect-eval-design.md` (`No blocking findings`).
- Naming constraint found in `bobp/tools/_task_board.py`: `FOLDER` regex `[a-z0-9][a-z0-9-]{0,63}` forbids underscores and `PHASE` regex requires `phase-<n>-<slug>`. Used sprint folder `agents/tasks/inspect-eval/` (`"sprint": "inspect-eval"` in `task.md`) and phase folders `phase-0-build-env`, `phase-1-impl`, `phase-2-review`, `phase-3-closeout`.
- Verified legacy file inventory read-only: 7 flat `bobp/tools/persona_eval*.py` files, `bobp/tools/persona_eval_assets/` (7 non-pycache entries), 9 obsolete benchmark tests (`tests/test_benchmark_*.py` + `tests/test_persona_eval_benchmark.py`), `bobp/tools/doctor.py` lines 7 & 62 (`persona-eval`), `bobp/tools/_tools.py` lines 1 & 47 (`promptfoo`), `MANIFEST.in` line 6 (`prune bobp/tools/persona_eval_assets/node_modules`).
- Always use `uv run bobp`, never bare `bobp`. Do not modify product code, tests, `Makefile`, or `pyproject.toml` as Mouse.
- Backlog items (`EVAL-L`, `EVAL-8`, `EVAL-9`, `DOCTOR-1`) remain untouched in `agents/tasks/backlog/` pending user decision in `IEVAL-3.3`.

2026-12-19 native Linux EVAL update (`darius`, Debian bookworm aarch64, `HEAD 864f811`):
- User requested fixed-workflow benchmark evals (quality, tokens, elapsed time) on native Linux host `darius`.
- Conductor pre-check confirmed live prerequisites: `/usr/bin/bwrap` 0.12.0 + `/usr/bin/python3` 3.13.5 (`/usr/lib/python3.13`) unprivileged user/network/PID namespaces work; `/usr/bin/node` v24.13.0, `/usr/lib/node_modules/npm/bin/npm-cli.js` (npm 11.21.1), Python 3.15 `.venv` via `uv 0.13.0`. Global `/usr/bin/promptfoo` is 0.125.1 (not pinned 0.126.0), so Tank must provision project-local `build/eval-runtime/` via `uv run bobp make install-evals-local`.
- Always use `uv run bobp`, never bare `bobp`. Offline $0 acceptance first (`ANTHROPIC_API_KEY` and `TYPESAFE_API_KEY` unset; live paid runs separately user-gated).
- Updated `agents/tasks/backlog/phase.md`, `EVAL-L.md`, `EVAL-8.md`, and `EVAL-9.md`; added unassigned backlog item `agents/tasks/backlog/DOCTOR-1.md` (Owner: Neo, Level: L2 — `bobp doctor` detection/remediation for pinned `promptfoo 0.126.0` & Linux `bwrap`, plus shadowed/stale global `bobp` vs local build warning; no `system-install` run). Preserved historical Windows/WSL probe & review evidence. Validated `uv run bobp tasks` and `uv run bobp handoff` for `tank EVAL-L`, `trin EVAL-8`, and `switch EVAL-9` (all exit 0).

PACK 2026-12-19 (prior checkpoint):
- User decision: the Python floor is now >=3.15,<4 (latest Python required). Per CHAT, Tank applied it (build and security-scan PASS, release.yml 3.12 to 3.15, full tests not run) and Neo removed the junction fallback and version shims (207 targeted pass, 4 skips). Handed off to Switch (`*sec` SEC-026 and release.yml) and Trin (`*qa test` after Neo); no verdict seen yet. Leftover 3.10/3.11 bits remain in tests (per Tank). Mouse did not verify these changes.
- Impact on board: SEC-026 is satisfied by os.path.isjunction alone; JUNC-1 (is_symlink-only guards) and SEC-028 remain open. Re-check JUNC-1 line numbers before assigning.
- Uncommitted: task-folders work plus Python-floor changes; Mouse's paths are task.md, agents/tasks/, agents/PROJECT.md, agents/mouse/state.md, docs/sprints/TASK_EVAL_FINAL.md. Run git status; preserve everything.

Older: Pack inventory 2026-12-19: shared workspace remains intentionally uncommitted. Preserve these observed paths; ignored build experiments/failures are additional protected evidence. No ownership transfer or cleanup permission:

```text
 M Makefile
 M README.md
 M agents/CHAT.diagram.md
 M agents/CHAT.md
 M agents/PROJECT.md
 M agents/bob/state.md
 M agents/cypher/state.md
 M agents/morpheus/state.md
 M agents/mouse/sprint_log.md
 M agents/mouse/state.md
 M agents/neo/state.md
 M agents/oracle/state.md
 M agents/smith/state.md
 M agents/switch/state.md
 M agents/tank/state.md
 M agents/trin/state.md
 M bobp/tools/make.py
 M bobp/tools/persona_eval.py
 M bobp/tools/persona_eval_assets/package-lock.json
 M bobp/tools/persona_eval_workspace.py
 M docs/LESSONS.md
 M docs/SDLC.md
 M task.md
?? agents/chat_archive/CHAT_EVAL_ENHANCEMENTS.diagram.md
?? agents/chat_archive/CHAT_EVAL_ENHANCEMENTS.md
?? agents/cypher/EVAL-15-disposition.md
?? agents/morpheus/EVAL-10-review.md
?? agents/morpheus/EVAL-A1R-review.md
?? agents/morpheus/EVAL-CR-review.md
?? agents/morpheus/EVAL-TR-review.md
?? agents/mouse/EVAL-14-gate-checklist.md
?? agents/mouse/EVAL-14-retro-preparation.md
?? agents/mouse/EVAL-14-retrospective.md
?? agents/neo/eval-a1f-result.md
?? agents/neo/eval-core.md
?? agents/neo/eval-integration.md
?? agents/neo/eval-sec025-round2.md
?? agents/neo/eval-sec025.md
?? agents/neo/eval-t-result.md
?? agents/neo/eval-w-result.md
?? agents/oracle/EVAL-12-grooming.md
?? agents/oracle/EVAL-16-checkpoint.md
?? agents/oracle/EVAL-16-preservation.json
?? agents/oracle/EVAL-16-summary.md
?? agents/oracle/eval-expected-behavior.md
?? agents/smith/EVAL-13-review.md
?? agents/switch/findings/2026-12-19-eval-checker-runtime-identity.md
?? agents/switch/findings/2026-12-19-eval-correctness-channel.md
?? agents/switch/reviews/2026-12-18-eval-design.md
?? agents/switch/reviews/2026-12-18-eval-promptfoo-design.md
?? agents/switch/reviews/2026-12-19-eval-a1-executor.md
?? agents/switch/reviews/2026-12-19-eval-clean-mechanism.md
?? agents/switch/reviews/2026-12-19-eval-phase1.md
?? agents/switch/reviews/2026-12-19-eval-phase2.md
?? agents/switch/reviews/2026-12-19-eval-t-fixture.md
?? agents/tank/eval-c-final-result.md
?? agents/tank/eval-c-result.md
?? agents/tank/eval-conformance-final-result.md
?? agents/tank/eval-conformance-p2-result.md
?? agents/tank/eval-conformance-postfixture-result.md
?? agents/tank/eval-conformance-prep.md
?? agents/tank/eval-conformance-result.md
?? agents/tank/eval-linux-probe.md
?? agents/tank/eval_conformance_snapshot.py
?? agents/trin/EVAL-4-review.md
?? agents/trin/EVAL-8-review.md
?? agents/trin/EVAL-8-sec025-review.md
?? agents/trin/EVAL-A1-review.md
?? agents/trin/EVAL-A1Q-review.md
?? agents/trin/EVAL-CQ-review.md
?? agents/trin/EVAL-TQ-review.md
?? bobp/tools/persona_eval_assets/benchmark_assertion.py
?? bobp/tools/persona_eval_assets/benchmark_cases.json
?? bobp/tools/persona_eval_assets/benchmark_driver.py
?? bobp/tools/persona_eval_assets/workflow_provider.py
?? bobp/tools/persona_eval_benchmark.py
?? bobp/tools/persona_eval_correctness.py
?? bobp/tools/persona_eval_execution.py
?? bobp/tools/persona_eval_sast.py
?? bobp/tools/persona_eval_workflow.py
?? docs/BENCHMARK.md
?? docs/sprints/ARCH_EVAL_ENHANCEMENTS.md
?? docs/sprints/TASK_EVAL_CHECKPOINT.md
?? docs/sprints/TASK_EVAL_CHECKPOINT_PRE_ORACLE.md
?? docs/sprints/TASK_PRE_EVAL_ENHANCEMENTS.md
?? docs/sprints/UAT_PLAN_EVAL_ENHANCEMENTS.md
?? docs/sprints/USER_STORIES_EVAL_ENHANCEMENTS.md
?? tests/fixtures/
?? tests/test_benchmark_a1_review.py
?? tests/test_benchmark_completion.py
?? tests/test_benchmark_distribution.py
?? tests/test_benchmark_integration.py
?? tests/test_benchmark_record_validation.py
?? tests/test_benchmark_runtime_identity.py
?? tests/test_benchmark_sec025_live.py
?? tests/test_benchmark_sec025_review.py
?? tests/test_benchmark_uat.py
?? tests/test_benchmark_workflow.py
?? tests/test_make_capture.py
?? tests/test_persona_eval_benchmark.py
?? tools/check_windows_clean.py
?? tools/eval_runtime.py
```

- Packed 2026-12-18 as Mouse. Root task.md is the single board; Mouse owns updates. HANDOFF-1..6 and INIT-1..6 are complete.
- Conductor reports commits 767fa9b and ba59b6d pushed to origin/main; clean before pack. Observed during parallel pack: agents/CHAT.diagram.md, agents/CHAT.md, agents/bob/state.md and agents/neo/state.md modified. This checkpoint adds Mouse state changes; preserve all pack artifacts.
- Handoff uses packaged full-source template and exact selected tasks with one bobp-handoff JSON fence: version 1, loops map, tasks map fields loop/step/output/next. Validation checks selected IDs and Owner/Level/Trace/Verification; TODO[...] is the explicit scaffold marker, literal JSON/HTML allowed, deep JSON fails cleanly.
- bobp init renders conductor/Bob initialization; bobp init <persona> renders persona-only entry. Shared source loader with handoff; no task board required. Full rules/role/state/project/optional SDLC and recent CHAT embedded. No dispatcher, writes, recursive initialization or tests on startup.
- Canonical templates live under bobp/templates; sync installed mirrors with uv run bobp update . and verify uv run bobp diff . Generated init/handoff stdout is consumed in full; already embedded sources satisfy loading.
- Sprint 8 archived at docs/sprints/TASK_SPRINT8.md. Deferred EVAL-E2E and LIVE-V1 Gemini OAuth remain historical backlog; do not reopen without user direction.

## Current Task
Sprint `evals-evolve` **COMPLETE (23/23 `[x]`)** & backlog item **`MAKE-1` COMPLETE (`[x]`)**, 2027-01-01:
- `MAKE-1` (Neo/Tank/Trin/Switch/Morpheus) `[x]`: per-agent `agents/<persona>/build.out`, `.gitignore` + root `.ignore`, bounded `--tail`/`--grep`, `chat.py` `is_make_build` removed, templates/`trace_rules.json`/`docs/SDLC.md` synced. Trin `PASS` (`675p/12s/1d/610sub`, `agents/trin/MAKE-1-uat.md`), Switch `No blocking findings` (`security-scan` exit `0`, `CHAT.md` unchanged, `agents/switch/reviews/2027-01-01-make-1.md`), Morpheus `APPROVE` (`LOOP_IMPL` all `PASS`, `agents/morpheus/MAKE-1-review.md`). Non-blocking follow-ups: `Note-M1` Low (`BRANCH` ReDoS), `Note-M2`..`M6` Info.
- `evals-evolve` 23/23 `[x]` (`LAUNCH-READY` offline scope); `task.md`, other backlog items (10 `[ ]` open, 1 `[x]` `MAKE-1`), and `agents/tasks/adhoc/` (3 `[x]`) untouched.

Prior: Sprint `evals-evolve` **COMPLETE (23/23 `[x]`, `LAUNCH-READY` for offline deterministic scope)**, 2027-01-01:
- `EE-8.1` (Mouse) `[x]`: retro synthesized across all 7 persona posts + Mouse coordination in `agents/mouse/sprint_log.md`.
- `EE-8.2` (Cypher) `[x]`: `Product: launch-ready | Stories met: 6 of 6 | Gaps: none` (`agents/cypher/EE-8.2-launch.md`).
- `uv run bobp tasks` verified 23/23 `[x]`; `task.md`, `agents/tasks/backlog/` (11 `[ ]` incl. `MAKE-1`), and `agents/tasks/adhoc/` (3 `[x]`) untouched.
- Archive (`docs/sprints/evals-evolve/`), `*ora report evals-evolve`, commit/push/tag/version bump/release, stale `dist/` prune, and owner-triggered live smokes/`OQ-4` held for explicit owner direction.

Prior: Sprint `evals-evolve` Stage 3 — **`EE-8.1` (`*sprint retro`) synthesized; handed off to Cypher (`EE-8.2`)**, 2027-01-01:
- All 7 persona retro posts (`Neo`, `Trin`, `Morpheus`, `Switch`, `Oracle`, `Tank`, `Smith`) read verbatim from `agents/CHAT.md` (`23:30:41`–`23:30:43`); Mouse retro posted and `agents/mouse/sprint_log.md` updated with full tally (23 planned, 21 `[x]`, `8,136` LOC `bobp/eval/` / `9,402` incl. `trace_annotate.py` / `1,249` `scoring.py`), gate record, incidents (`D1`/`D2`, `D1`–`D3`, `EE-6.1` D3 Option A, `SEC-029`), retro highlights, and proposed backlog follow-ups.
- `EE-8.1` checkbox intentionally left `[ ]` pending paired closeout with `EE-8.2` after Cypher completes `*pm launch evals-evolve`.
- Handed off to `@Cypher *pm launch evals-evolve`. No backlog edits, archive, commit, push, tag, or version bump.

Prior: Sprint `evals-evolve` Stage 3 — **Phase 8 Retro & Launch open (21/23 `[x]`: `EE-0.1`, `EE-1.1`..`7.3`)**, 2027-01-01:
- `EE-7.1` (Tank) `[x]`: `PASS` (`632p/12s/1d/610sub`, `security-scan` exit `0`, `build` 161/270 clean, `diff` clean, `Makefile:181` tidied, `docs/SDLC.md` `Last verified` `2027-01-02`; `agents/tank/EE-7.1-sdlc-check.md`).
- `EE-7.2` (Oracle) `[x]`: `PASS` (`ADR-EE-1`..`7`, CLI guide synced, `lint` 96/96 + `ARCH` 2/2, `DECISION`/`SDLC` rubrics PASS; `agents/oracle/EE-7.2-groom.md`).
- `EE-7.3` (Smith) `[x]`: `APPROVE` (19/19 offline E2E UX probes PASS, `rubric UAT` & `LOOP_UAT` PASS, `UX-P1`..`UX-P8` polish; `agents/smith/EE-7.3-uat.md`).
- Phase 8 marker posted (`@Mouse *sprint retro EE-8.1` → Cypher `EE-8.2`). Remaining: 2/23 tasks `[ ]`.

Prior: Sprint `evals-evolve` Stage 3 — **Phase 7 Closeout open (18/23 `[x]`: `EE-0.1`, `EE-1.1`..`6.3`)**, 2027-01-01:
- `EE-6.1` (Trin) `[x]`: `PASS` on owner-authorized attempt #3 (`D1`–`D3` Option A closed; `124p/521d/144sub`, `0.9.2` wheel/sdist & `OQ-6` clean; `agents/trin/EE-6.1-uat.md`).
- `EE-6.2` (Switch) `[x]`: `security gate (phase 6): No blocking findings` (`SEC-029` closed + `docs/SDLC.md` §6 `security-scan-secrets` Mechanism update; Checks #1–#10 PASS; `agents/switch/reviews/2027-01-01-evals-evolve-phase6.md`).
- `EE-6.3` (Morpheus) `[x]`: `APPROVE` (`LOOP_IMPL` all `PASS`; `agents/morpheus/EE-6.3-review.md`).
- Backlog `MAKE-1` untouched (11 backlog items total). Phase 7 marker posted (`@Tank *devops sdlc-check EE-7.1`). Remaining: 5/23 tasks `[ ]` (`EE-7.1`..`7.3`, `EE-8.1`..`8.2`).

Prior: Sprint `evals-evolve` Stage 2 — **Phase 6 open (15/23 `[x]`: `EE-0.1`, `EE-1.1`..`5.2`)**, 2027-01-01:
- `EE-5.1` (Neo) `[x]`: `108 passed, 144 subtests` (`9.64s`), `smoke-bob`/`smoke-control` clean (0 leaks, `0o600` canary), `diff clean`.
- `EE-5.2` (Neo) `[x]`: `122 passed, 144 subtests` (`27.54s`).
- `MAKE-1` registered in `agents/tasks/backlog/MAKE-1.md` (not started; 11 backlog items total).
- Phase 6 marker posted (`@Trin *qa uat EE-6.1` → Switch `EE-6.2` → Morpheus `EE-6.3`). Remaining: 8/23 tasks `[ ]`.

Prior: Sprint `evals-evolve` Stage 2 — **Phase 4 COMPLETE (13/23 `[x]`: `EE-0.1`, `EE-1.1`..`4.3`)**, paused for conductor checkpoint before Phase 5 (Batch 3), 2027-01-01:
- `EE-4.1` (Trin) `[x]`: `PASS` (`D1`–`D3` & `N1`–`N2` closed; `105 passed, 144 subtests` in `5.84s`, `bobp diff .` clean; `agents/trin/EE-4.1-uat.md`).
- `EE-4.2` (Switch) `[x]`: `security gate (phase 4): No blocking findings` (`bobp make security-scan` exit `0`; `agents/switch/reviews/2027-01-01-evals-evolve-phase4.md`).
- `EE-4.3` (Morpheus) `[x]`: `APPROVE` (`LOOP_IMPL` all `PASS`; `agents/morpheus/EE-4.3-review.md`).
- Carry-forwards noted for Phase 5 runtime deltas: `N3`/`N4`, Switch Info/Low polish notes (`empty canary_sha256`, `lint-src fchmod`, stub backslash, repeat `is_junction`, clock sanitize), and Morpheus `Note-A`..`G`.
- Phase 5 marker **NOT** posted yet (paused for scheduled checkpoint review before Batch 3). Remaining: 10/23 tasks `[ ]`.

Prior: Sprint `evals-evolve` Stage 2 — **Phase 4 open (10/23 `[x]`: `EE-0.1`, `EE-1.1`..`1.3`, `EE-2.1`..`2.3`, `EE-3.1`..`3.3`)**, 2027-01-01:
- `EE-3.1` (Neo) `[x]`: `25 passed, 47 subtests` (`0.52s`).
- `EE-3.2` (Neo) `[x]`: `17 passed, 10 subtests` (`4.04s`).
- `EE-3.3` (Neo) `[x]`: `101 passed, 144 subtests` (`5.71s`, `bobp diff .` clean).
- Phase 4 marker posted (`@Trin *qa uat EE-4.1` → Switch `EE-4.2` → Morpheus `EE-4.3`). Remaining: 13/23 tasks `[ ]`.

Prior: Sprint `evals-evolve` Stage 2 — **Phase 2 COMPLETE (7/23 `[x]`: `EE-0.1`, `EE-1.1`..`1.3`, `EE-2.1`..`2.3`)**, paused for conductor checkpoint before Phase 3, 2027-01-01:
- `EE-2.1` (Trin) `[x]`: `PASS` (`D1`/`D2` closed; `73 passed, 133 subtests` in `2.44s`, `bobp diff .` clean; `agents/trin/EE-2.1-uat.md`).
- `EE-2.2` (Switch) `[x]`: `security gate (phase 2): No blocking findings` (`bobp make security-scan` exit `0`; `agents/switch/reviews/2027-01-01-evals-evolve-phase2.md`).
- `EE-2.3` (Morpheus) `[x]`: `APPROVE` (`LOOP_IMPL` all `PASS`; `agents/morpheus/EE-2.3-review.md`).
- Carry-forwards noted for Phase 3 runtime deltas: `Note-3`/`D3`/`act1_completed` → `EE-3.3`, `Note-5` → `EE-3.1`, `Note-1` & `//repo_root` live-smoke check + Switch Low notes (`x[a-z]+\s+[a-z]+z`, `$(sed -i)/tee` gap) noted for live smoke / follow-up.
- Phase 3 marker **NOT** posted yet (paused for scheduled checkpoint review). Remaining: 16/23 tasks `[ ]`.

Prior: Sprint `evals-evolve` Stage 2 — **Phase 2 open (4/23 `[x]`: `EE-0.1`, `EE-1.1`..`1.3`)**, 2027-01-01:
- `EE-1.1` (Neo) `[x]`: `31 passed, 39 subtests` (`0.41s`), `bobp diff .` clean.
- `EE-1.2` (Neo) `[x]`: `35 passed, 53 subtests` (`2.10s`).
- `EE-1.3` (Neo) `[x]`: `7 passed, 28 subtests` (`0.64s`).
- Phase 2 marker posted (`@Trin *qa uat EE-2.1` → Switch `EE-2.2` → Morpheus `EE-2.3`). Remaining: 19/23 tasks `[ ]`.

Prior: Sprint `evals-evolve` Stage 2 — **Phase 1 open (`EE-0.1` `[x]`, 1/23 complete)**, 2027-01-01:
- Morpheus Step 3a approved sprint plan (`PLAN`: all `PASS`). Owner confirmed all `OQ-1`..`6` defaults and `docs/SDLC.md` §6 Mechanism sign-off (`"go ahead"`).
- `EE-0.1` (Tank) `[x]`: `docs/SDLC.md`, `Makefile`, `pyproject.toml`, `MANIFEST.in` updated; `help`/`eval-setup` exit `0`, LF-only, `git diff --check` clean, zero dep/Python edits.
- Phase 1 marker posted (`@Neo *swe impl EE-1.1`). Remaining: 22/23 tasks `[ ]` (`EE-1.1`..`1.3` next).

Prior: Sprint `evals-evolve` Stage 1 Step 3 (`*sm plan evals-evolve`) **COMPLETE (100%)**, 2027-01-01:
- Archived `agents/tasks/eval-cli/` → `docs/sprints/eval-cli/` (7/7 `[x]`).
- Planned `agents/tasks/evals-evolve/` (9 phases, 23 tasks `[ ]`, L1:2 L2:16 L3:5 L4:0), updated `task.md` (`"sprint": "evals-evolve"`) and `agents/mouse/sprint_log.md`.
- Self-checked `PLAN` rubric: `SIZE/GATE/VERIF/ALIGN/OWNER/LEVEL` all PASS.
- `uv run bobp tasks` exit `0`; `uv run bobp handoff` 23/23 exit `0`.
- Handed off to `@Morpheus *lead review sprint plan` (Step 3a).

Prior: Sprint `EVAL_CLI` **COMPLETE (7/7 `[x]`)**, 2026-12-20:
- `ECLI-3.2` (Switch) `[x]` — `security gate (phase 3): No blocking findings` (`0 Critical/High/Medium`; `gitleaks` 311 commits / 0 leaks; `pip-audit` high PASS across `--extra dev` only with 0 `evals`/`inspect-ai`; `gitleaks dir bobp/eval/` 0 leaks; `workspace.py` `shell=False` + raw-path `validate_path_chain` + zero API keys + `checks.py` intact; non-blocking Low/Info notes in `agents/switch/reviews/2026-12-20-eval-cli.md`).
- All 7 tasks checked `[x]` (`L1:2, L2:4, L3:1, L4:0`); `agents/tasks/backlog/` (9 `[ ]`) untouched. No commit, push, or archive performed.

Prior: Sprint `EVAL_CLI` Phase 3 in progress (`ECLI-3.1` `[x]`, `ECLI-3.2` remaining), 2026-12-20:
- `ECLI-3.1` (Trin) PASS (`D1` closed): `24p/37sub/0skip` (`1.61s`), live relative-path `prepare`/`codex --dry-run`/`score`/`report` exit `0` (no nested `ws/build/`), wheel `148` & sdist `246` byte-match fixed `workspace.py` (`0` forbidden/legacy), retained full suite `526p/12skip/504sub` (`32.66s`), `bobp diff .` clean. Report: `agents/trin/ECLI-3.1-uat.md`.
- Ready for `ECLI-3.2` (Switch: `security-scan` + `workspace.py` review). Progress: 6/7 complete, 1/7 open; `agents/tasks/backlog/` (9 `[ ]`) untouched.

Prior: Sprint `EVAL_CLI` Phase 2 complete (`ECLI-2.1` `[x]`, `ECLI-2.2` `[x]`), 2026-12-20:
- `ECLI-2.1` (Bob) PASS: 4 templates updated, `bobp update .` 0/4/0, `bobp diff .` zero drift, zero stale hits.
- `ECLI-2.2` (Oracle) PASS: `agents/PROJECT.md` updated to zero-extra CLI harness runner, `docs/DECISIONS.md` `ADR-ECLI-1..4` recorded & `ADR-IEVAL-1..6` statuses updated, 0 `RUBRIC-` hits, LF clean.
- Ready for Phase 3 (`ECLI-3.1` Trin, then `ECLI-3.2` Switch; serialize `bobp make` slot). Progress: 5/7 complete, 2/7 open; `agents/tasks/backlog/` (9 `[ ]`) untouched.

Prior: Sprint `EVAL_CLI` Phase 1 complete (`ECLI-1.1` `[x]`), 2026-12-20:
- `ECLI-0.1` (Tank) `[x]`, `ECLI-0.2` (Morpheus) `[x]`, `ECLI-1.1` (Neo) `[x]`: `workflow.py`/`snapshot.py` replaced by `workspace.py`, `report.py`/`__init__.py` simplified, `checks.py` helpers relocated with scoring intact, tests `526 passed, 12 skipped, 504 subtests` (`33.26s`, exit `0`), DAG strictly acyclic, zero `inspect_ai`/`mockllm`/`allow_paid`/`inspect view`, offline smoke PASS.
- Ready for Phase 2 (`ECLI-2.1` Bob, `ECLI-2.2` Oracle — disjoint files, parallel OK). Remaining: 4/7 tasks `[ ]`; `agents/tasks/backlog/` (9 `[ ]`) untouched.

Prior: Sprint `EVAL_CLI` Phase 0 complete (`ECLI-0.1` `[x]`, `ECLI-0.2` `[x]`), 2026-12-20:
- `ECLI-0.1` (Tank) PASS: `uv.lock` 89→11 (78 removed), `inspect-ai==0.3.298` uninstalled from `.venv`, `pyproject.toml`/`Makefile`/`docs/SDLC.md` updated, `bobp make help` PASS (tests & `security-scan-python` deferred to Phase 3).
- `ECLI-0.2` (Morpheus) PASS: `docs/sprints/ARCH_EVAL_CLI.md` (`ADR-ECLI-1..4`) created, Superseded banner added to `docs/sprints/ARCH_INSPECT_EVAL.md`. Flagged 5 risks for `ECLI-1.1` (CLI enum defaults, offline install, relocating 5 `snapshot.py` helpers ~35 LOC, metric parsing, Windows prompt length).
- Ready for Phase 1 (`ECLI-1.1` Neo). Remaining: 5/7 tasks `[ ]`; `agents/tasks/backlog/` (9 `[ ]`) untouched.

Prior: Sprint `EVAL_CLI` `*sm plan eval-cli` complete (100%), 2026-12-20: archived `agents/tasks/inspect-eval/` -> `docs/sprints/inspect-eval/`, created `agents/tasks/eval-cli/` (`sprint.md`, 4 phase folders, 7 tasks `ECLI-0.1`..`ECLI-3.2`, L1:2 L2:4 L3:1), updated `task.md` (`"sprint": "eval-cli"`), updated `agents/mouse/sprint_log.md`. `ECLI-0.1` (Tank) and `ECLI-0.2` (Morpheus) are in-flight; all 7 checkboxes remain `[ ]` pending verified evidence. `agents/tasks/backlog/` (9 `[ ]` items) untouched. `uv run bobp tasks` exit 0; all 7 `uv run bobp handoff` checks exit 0. No commits, pushes, or tests.

Prior: Backlog grooming (`*sm update`) complete (100%), 2026-12-20: retired `EVAL-L`, `EVAL-8`, `EVAL-9`; cleaned `agents/tasks/backlog/phase.md`; trimmed `DOCTOR-1` and `JUNC-1`; audited all remaining backlog items (`SDLC-1`, `SDLC-2`, `SEC-028`, `STATE-1`, `UX-1` kept; `EVAL-E2E` and `LIVE-V1` kept and flagged for user decision). `uv run bobp tasks` exited 0. Historical evidence reports untouched; no commit/push/Sprint Close.

Prior: Sprint `INSPECT_EVAL` `*sm done INSPECT_EVAL` complete (100%), 2026-12-20: all 9 tasks (`IEVAL-0.1`, `IEVAL-1.1`..`1.3`, `IEVAL-2.1`..`2.2`, `IEVAL-3.1`..`3.3`) marked `[x]` with 1-line `## Result` entries under `agents/tasks/inspect-eval/`. `agents/mouse/sprint_log.md` updated to `COMPLETE / LAUNCH-READY` (complexity tally: 9 complete — L1:4, L2:4, L3:1, L4:0). Backlog items (`EVAL-L`, `EVAL-8`, `EVAL-9`, `DOCTOR-1`) left untouched pending explicit user decision. No commit/push/release performed.

Prior: Sprint `INSPECT_EVAL` `*sm plan INSPECT_EVAL` complete (100%), 2026-12-20: created `agents/tasks/inspect-eval/` (`sprint.md`, 4 phase folders `phase-0-build-env`, `phase-1-impl`, `phase-2-review`, `phase-3-closeout`, 9 tasks `IEVAL-0.1`..`IEVAL-3.3`) and updated root `task.md` (`"sprint": "inspect-eval"`). Zero `RUBRIC-START`/`RUBRIC-END`/`TODO[` markers. Validated `uv run bobp tasks` and `uv run bobp handoff` (`tank IEVAL-0.1`, `neo IEVAL-1.1`, `trin IEVAL-1.2`, `switch IEVAL-1.3`) — all exit 0. Self-checked `PLAN` rubric: `SIZE/GATE/VERIF/ALIGN/OWNER/LEVEL` all PASS. Updated `agents/mouse/sprint_log.md`. Handed off to `@Morpheus *lead review sprint plan INSPECT_EVAL`. No product code, tests, `Makefile`, or `pyproject.toml` modified.

Prior: Native Linux EVAL `*sm update` + `DOCTOR-1` backlog add complete (100%), 2026-12-19 (`darius`, `HEAD 864f811`): updated `agents/tasks/backlog/phase.md`, `EVAL-L.md` (Tank), `EVAL-8.md` (Trin), and `EVAL-9.md` (Switch) for native Linux offline $0 benchmark acceptance; added unassigned `agents/tasks/backlog/DOCTOR-1.md` (Neo; no `system-install` run). Validated `uv run bobp tasks` and `uv run bobp handoff` (tank EVAL-L, trin EVAL-8, switch EVAL-9) all exit 0. Handed off `EVAL-L` to Tank. No pytest run by Mouse.

Prior: Task folders 3.1 complete (100%), 2026-12-19: board migrated to folder mode. `task.md` is the index (`sprint: null`); old board archived byte-identical at docs/sprints/TASK_EVAL_FINAL.md (sha256 19e2f74d...). agents/tasks/backlog/ holds EVAL-8, EVAL-9, EVAL-L, EVAL-E2E, LIVE-V1, SDLC-1 (Tank), SDLC-2 (Neo, after SDLC-1), JUNC-1 (Neo), SEC-028 (Neo, added after), UX-1 (Neo, Smith findings 2-5), STATE-1 (Bob, alongside SDLC-1), none started. Smith approved 3.2; finding 1 fixed (archive link removed from backlog/phase.md). Only EVAL-8/9/L carry handoff fences. `bobp tasks` exit 0; `bobp handoff tank EVAL-L` exit 0. agents/PROJECT.md updated. No commits. Task status now lives in task files, not task.md; older notes below about task.md are historical. Mouse status: Completed; no active work.

Historical: Final feasible checkpoint 2026-12-19: EVAL-14 complete with all seven required role retros, final checklist and docs/sprints/TASK_EVAL_CHECKPOINT.md. Oracle EVAL-12 final independent SDLC/grooming PASS; Tank EVAL-11 Windows source-copy PASS (666p/37skip/464sub;16 actual Promptfoo; build/package1pass;30534 protected entries unchanged); Smith13 scoped APPROVED. EVAL-7 delivered/reviewed and EVAL-10 scoped review complete. EVAL-8/9/L remain open for genuine Linux acceptance/coverage; EVAL-15 disposition complete (agents/cypher/EVAL-15-disposition.md): supported Windows/offline accepted, full acceptance HOLD. EVAL-16 checkpoint complete (agents/oracle/EVAL-16-checkpoint.md), 405 messages preserved and 106 selected hashes unchanged at generation. Mouse coordination/pack 100% complete; no active work. Full acceptance HOLD. Older notes below are historical and superseded, not current dispatches. No tests/Make/source edits performed by Mouse. Post-report authorized board/checklist/state reconciliation changes are later than Oracle's preservation manifest; do not reinterpret those historical hashes as current-file checks.
Latest EVAL-14 preparation: EVAL-11 marked supported Windows/source clean-copy PASS (Tank eval-conformance-p2-result.md):666p37skip464sub/16actualPromptfoo/build/package1pass/30534 protected unchanged. Oracle final12+retro active T3suffix62c73d4d; final14 still pending. Gate checklist EVAL-14-gate-checklist.md and docs/sprints/TASK_EVAL_CHECKPOINT_PRE_ORACLE.md prepared as nonfinal checkpoint. Linux cases/prereqs/evidence linked explicitly; BLOCKED, no full closure. No tests/source edits by Mouse.
Current authoritative update: EVAL-11 path-budget correction registered within Tank task: shorter absent NEW guarded basename (e.g. eval-conformance-p2), conservative downstream worker template/suffix preflight; no source/tests/guards weakened. Postfixture clean/install PASS, Git fixture PASS,650p16fail37skip464sub (all16 Promptfoo ENAMETOOLONG248/249); build unexecuted. Distinct first correction, failedcopy/evidence20800/Smith134+36/211 preserved. Six retro posts present (Mouse/Neo/Trin/Morpheus/Smith/Cypher), Oracle retro/finalgroom pending; no final14. Linux blocked; no tests/Make by Mouse.
Current authoritative EVAL-14 preparation (50%): full generated brief consumed; T/TQ/TS/TR verified complete, machine15/16 outputs corrected to disposition/checkpoint. Tank11 copy suffix010406a5-0060-4eb8-9fdf-9a79f6ac042a owns Make. Retro evidence prepared in EVAL-14-retro-preparation.md; six required domain posts missing (Neo/Trin/Morpheus/Oracle/Cypher/Smith); Mouse own coordination post prepared. Wait conformance/finalOracle12 before final14. Linux BLOCKED, no full close. Older entries below historical only.
Latest conformance: fresh11 clean/install PASS, full665p/1fail/37skip/464sub including11actualPromptfoo; distinct Git test fixture parent-history assumption fails. Registered EVAL-T Neo (next Make), TQ Trin, TS Switch, TR Morpheus then fresh11 NEW copy. Fixture-local Git only, no skip/root history/product widening. Preserve445-file copy/logs4077entries/Smith134+36/211inputs. Linux/SAST unchanged; no full close.
Latest EVAL-13: APPROVED supported Windows/offline after new affected probe (15 calls, provider/assertion/report, child100, null quality, Windows unsupported, synthetic excluded). Replay36 new files stable, original134 unchanged; historical cause UNKNOWN. Scoped13 done. Tank11 final NEW guarded copy dispatched owns Make. Remaining Oracle12 final SDLC rubric, Mouse14 retro, Cypher15 disposition only, Oracle16 checkpoint. Linux BLOCKED/full closure pending.
Latest verified A1 status: F/Q/S/R complete, Q PASS/S no blockers/R scoped APPROVE; 12 source hashes match, 134 files unchanged. Smith13 affected missing-scan probe dispatched in NEW experiment owns Make, then Tank11 NEW guarded copy. Historical cause UNKNOWN, failure retained. Linux acceptance blocked, no full close; scope unchanged. Prior delivery notes historical.
Latest A1F delivery: 35 focused passes/full652p51skip464sub; fresh actual missing-scan provider/assertion/report exit100; 134 files unchanged, package passed. Await A1Q/S/R independent reviews. Corrected erroneous checkbox leading plus characters for A1Q/S/R; no scope change.
Latest A1: triage complete; deterministic mutable-output disappearance race reproduced (1 red), exact historical discarded exception unknown. Wrapper default1 was not verified child exit. A1F Neo registered owns Make; A1Q Trin then A1S Switch/A1R Morpheus, then Smith13 affected probe and fresh11 snapshot. Narrow safe diagnostics/race fix only, preserve immutable checks and 134 Smith files/failures. Linux remains blocked; no full close. IDs ready.
Latest blocker: Smith13 13 CLI probes/replay 134 files unchanged, LESSON PASS; A1 missing-scan Promptfoo exit1/no promptfoo.json blocks full supported UAT despite correct null quality and retained provider/assertion evidence. EVAL-A1 registered Trin bounded evidence triage, targeted Make only if warranted, no unchanged retry. Hold fresh11 final snapshot until code-stability disposition. Neo correction only if warranted/registered. Linux acceptance separately blocked. Earlier Make ownership/status notes are historical.
Latest verified clean status: C/W/CQ/CS/CR complete; CQ PASS, CS no blockers, CR scoped APPROVE in agents/morpheus/EVAL-CR-review.md. Smith13 active UAT owns Make; fresh EVAL-11 waits for release and must use NEW guarded copy. Failed copy/root evidence preserved. Linux acceptance BLOCKED; no full close. Prior delivery notes below are historical.
Latest EVAL-W: delivered, not accepted; full 623p/51skip/464sub, disposable clean/distclean PASS, external-lock exit2, 2,184 protected files unchanged (agents/neo/eval-w-result.md). Tank EVAL-C helper capture/expected-success update dispatched, owns Make. Then combined CQ/CS/CR and fresh11. Smith actual UAT pending; Linux acceptance blocked. No accepted correction/full close implied.
Latest clean status: EVAL-C delivered 9 regression passes, 2,171 protected files unchanged; wrapper open build/build.out remains distinct blocker. EVAL-W Neo registered, next Make slot assigned; no root cleanup. Combined C/W EVAL-CQ (including Oracle UAT status/formula edits), CS, CR then fresh EVAL-11. Smith actual UAT can run after Neo releases slot independently of conformance. All failed evidence/copies preserved; Linux remains blocked.
Latest architecture status: Morpheus EVAL-10 APPROVE supported Windows/offline code/architecture; EVAL-ADR-6 accepts first-run runtime freeze. SEC-025 closed, no new blocking code finding. No whole-phase close. Smith EVAL-13 read-only preparation dispatched, actual probes pending slot; Tank EVAL-C retains Make. EVAL-C reviews/fresh EVAL-11 conformance and Linux acceptance remain open. Preserve independent acceptance boundaries.
Latest conformance status: EVAL-11 FAIL Windows RM_RF conditional-chain defect; root/evidence preserved. Registered first distinct tooling correction EVAL-C Tank (owns Make slot), then EVAL-CQ Trin, EVAL-CS Switch, EVAL-CR Morpheus, then fresh EVAL-11 new copy. No root clean/delete; validate absolute disposable paths within build, preserve failed snapshot/sentinels/logs. Independent docs/reviews continue, Linux acceptance stays BLOCKED. IDs/metadata ready for generated briefs.
Latest verified correction: Trin SEC-025 round 2 PASS both defects; 16 focused passes, full 606p/51skip/464sub and actual offline Promptfoo. Switch EVAL-9 final code/finding review dispatched. Tank EVAL-11 copy conformance owns Make slot; Oracle EVAL-12 docs conditionally delivered. Linux acceptance separately BLOCKED; no full close or whole-platform pass. Continue independent stages under authoritative exception; prior correction statuses below are historical.
Latest correction status: EVAL-8 SEC-025 recheck FAIL; EVAL-7 correction round 2 registered for unavailable-identity live dispatch/collection gates and silent mounted-inventory traversal errors. Three independent red regressions retained (3f/641 deselected). Neo owns next Make slot; Tank11 prepare-only until released. Then Trin recheck and Switch disposition. Linux EPERM remains separately blocked; prior acceptance is historical supported-scope evidence only. Ready for regenerated Neo EVAL-7 brief.
Authoritative latest disposition: continue feasible Windows/offline implementation, reviews, EVAL-11 conformance and EVAL-12 docs independently now. Trin owns Make slot; serialize tests. After code review, Smith13 supported-scope UAT/Mouse14 retro; Cypher15 acceptance-disposition only, Oracle16 checkpoint report. No full sprint close/launch/scope waiver. Linux acceptance BLOCKED by observed WSL Docker user-namespace EPERM; known-good/bad/crash/timeout/containment/checker identities unexecuted. Preserve exact evidence and ready-to-run commands/prerequisites. No globals/other-machine provisioning/sandbox weakening/unchanged probes.
Latest status: EVAL-9 Incomplete SEC-025 Medium; EVAL-7 must bind actual checker Python/bubblewrap identities to frozen runtime/cohort/checks, then EVAL-8 independent recheck and EVAL-9 re-review. EVAL-L registered Tank for reversible project-local container Linux validation via existing WSL/Docker; no host/global installs, privileged/security-disabled fallback, candidate credentials/network, or concurrent shared build wrappers. Provision independently; final validation after Neo correction. All prior evidence retained.
Latest verdict: EVAL-8 supported Windows/offline PASS, Linux executed-correctness acceptance BLOCKED (agents/trin/EVAL-8-review.md). Eight new checks including five actual Promptfoo scenarios passed; previous suite reused. EVAL-7 remains delivered, not fully accepted; EVAL-8 unchecked for Linux gap. EVAL-9 Switch dispatched. First-run runtime freeze and separate checker-runtime identity flagged for security/architecture disposition. Tank existing-local-Linux discovery is read-only, no installs/candidates. No blanket all-story completion.
Current phase: Phase 2 review. EVAL-7 delivered, not accepted; EVAL-8 fresh independent T3 Trin dispatched. No Phase 2 gate passed. Final suite 580p/45skip/464sub; comprehensive actual Promptfoo589p/34skip and final runtime portability smoke; wheel/sdist provider/assertion inclusion verified. Evidence agents/neo/eval-integration.md and docs/BENCHMARK.md. Linux execution unverified, synthetic Windows ineligible, repository SAST limitations and first-run runtime freeze variance retained for Morpheus. No scope change. Earlier entries below are historical.
Latest status: EVAL-3/4/5 complete; SEC-024 independently closed, Trin agreed-scope PASS and Switch No blocking findings. Focused 39 passed/8 Linux skips; full 534 passed/34 skipped/464 subtests. Unchanged passing scans reused. EVAL-6 dispatched Morpheus; Phase 2 not started. Linux execution and repository SAST limitations retained; arbitrary hostile introspection outside claim. Earlier entries below are historical evidence.
Current override: EVAL-3 correction 1 complete and EVAL-4 independent core PASS. Focused 34 passed/6 Linux skips; full 529 passed/32 skipped/464 subtests. Actual Linux execution remains unverified; no Windows host candidate execution or blanket adversarial-proof claim. EVAL-5 dispatched Switch; EVAL-6 remains gated. Earlier failure/delivery notes below are historical. No scope changes.
EVAL-3 delivered: focused 25 passed/4 Linux skips; full 520 passed/30 skipped/464 subtests. EVAL-4 dispatched Trin; Phase 1 remains awaiting independent EVAL-4/5/6 gates. No scope change.
Status: Phase 1 gates active; EVAL-3 delivered, EVAL-4 dispatched Trin. EVAL-0/EVAL-0R verified complete by Tank: clean npm ci retry, Promptfoo 0.126.0 version/help, Python provider/assertion bridge 1 passed/0 failed/0 errors. Evidence build/eval-briefs/EVAL-0-runtime-install-pass.out and EVAL-0-runtime-bridge-pass.out. EVAL-1/2 complete; generator non-consumption retained under strict list/nonmutation contract. No scope change.
- Authoritative integrated Promptfoo story/design and Switch design review approved. task.md holds EVAL-P and EVAL-0..16; historical board retained and archived at docs/sprints/TASK_PRE_EVAL_ENHANCEMENTS.md.
- Phase 0 Tank/Oracle/Trin precedes two bounded Neo increments, each with independent Trin/Switch/Morpheus gates; closeout Tank/Oracle/Smith/Mouse/Cypher/Oracle. No paid calls, commits, global changes or tests during planning.
- HANDOFF: 493 passed, 26 skipped, 462 subtests; Trin renewed PASS, Switch scans PASS/no blockers, Morpheus APPROVE, Smith 7 probes APPROVED.
- INIT: 501 passed, 26 skipped, 464 subtests; Trin functional PASS, Switch clear, Morpheus APPROVE, Smith 8 probes APPROVED; mirror/whitespace clean.
- Validation limits: TypeSafe behavior eval unavailable (key absent/no generated-init or handoff suite); Python/Jinja SAST unconfigured. No release/global install. Commits/push completed afterward per conductor update.
- EVAL-0 active; no correction loops reported. No tests/commit/push performed by Mouse.

## Next Steps
Latest (2027-01-01, `evals-evolve` 23/23 `[x]` & `MAKE-1` `[x]` complete):
1. Await explicit owner direction on: (a) Sprint Close archive (`agents/tasks/evals-evolve/` → `docs/sprints/evals-evolve/` + `task.md` `"sprint": null`), (b) Oracle `*ora report evals-evolve`, (c) commit/push/version bump/release, (d) owner-triggered live smokes (`OQ-4`, `Note-1`, Check #9, `gemini --list-sessions`, Windows `LOCALAPPDATA`/`.\\`, `UX-P6`), and (e) backlog scheduling (`Note-M1`/`M2`..`M6`, `UX-P1`..`P8`, `SAST GAP`, stale `dist/0.7.{0,1}*`, `.gitignore:31`, `mise` shim test).
2. Preserve all uncommitted work, `agents/tasks/backlog/`, and `.git/refs/t3/*`. Never use `/compact`; use `/pack` → `/clear` → `/unpack`.

Prior (2027-01-01, `evals-evolve` 23/23 `[x]` complete):
1. Await explicit owner direction on: (a) Sprint Close archive (`agents/tasks/evals-evolve/` → `docs/sprints/evals-evolve/` + `task.md` `"sprint": null`), (b) Oracle `*ora report evals-evolve`, (c) commit/push/version bump/release, (d) owner-triggered live smokes (`OQ-4`, `Note-1`, Check #9, `gemini --list-sessions`, Windows `LOCALAPPDATA`/`.\\`, `UX-P6`), and (e) backlog scheduling (`MAKE-1`, `UX-P1`..`P8`, `SAST GAP`, stale `dist/0.7.{0,1}*`, `.gitignore:31`, `mise` shim test).
2. Preserve all uncommitted work, `agents/tasks/backlog/` (11 `[ ]`), and `.git/refs/t3/*`. Never use `/compact`; use `/pack` → `/clear` → `/unpack`.

Prior (2027-01-01, `evals-evolve` `EE-8.1` complete → awaiting `EE-8.2`):
1. Await Cypher `*pm launch evals-evolve` (`EE-8.2`) disposition under `agents/cypher/`.
2. After `EE-8.2` completes, mark both `EE-8.1` and `EE-8.2` `[x]` together via `*sm done` and run `uv run bobp tasks` (expect 23/23 `[x]`).
3. Do NOT delete backlog items, archive `evals-evolve`, run `*ora report` (only after launch + owner authorization), commit, push, tag, bump version, or touch `.git/refs/t3/*` without explicit owner direction.

Prior (2027-01-01, `evals-evolve` Phase 8 active):
1. Execute `EE-8.1` (Mouse `*sprint retro`): collect domain retro posts from participating personas in `agents/CHAT.md`, verify all gate verdicts, update `agents/mouse/sprint_log.md` with complexity tally & backlog proposals (incl. live-smoke follow-ups, `UX-P1`..`P8`, `SAST GAP`, untracked staging caveat, stale `dist/0.7.{0,1}*`), then hand off `EE-8.2` to Cypher (`*pm launch evals-evolve`).
2. Keep `agents/tasks/backlog/` (incl. `MAKE-1`) and `agents/tasks/adhoc/` untouched; do not archive, commit, push, or bump version without explicit owner direction.

Prior (2027-01-01, `evals-evolve` Phase 7 Stage 3 Closeout active):
1. Track `phase-7-closeout-a` sequentially: `EE-7.1` (Tank `*devops sdlc-check`) → `EE-7.2` (Oracle `*ora groom`) → `EE-7.3` (Smith `*user test`).
2. Then `phase-8-closeout-b`: `EE-8.1` (Mouse `*sprint retro` + `sprint_log.md`) → `EE-8.2` (Cypher `*pm launch evals-evolve`).
3. Keep `agents/tasks/backlog/` (incl. `MAKE-1`) and `agents/tasks/adhoc/` untouched; do not archive, commit, push, or bump version without explicit owner direction.

Prior (2027-01-01, `evals-evolve` Phase 6 active):
1. Track `phase-6-ledger-fixtures-gates` sequentially: `EE-6.1` (Trin) → `EE-6.2` (Switch Gate 5a) → `EE-6.3` (Morpheus).
2. After all 3 pass with verified `CHAT.md` verdicts, mark `[x]`, post `--cmd "phase 7"` (or closeout marker), and open Stage 3 (`EE-7.1` Tank → `EE-7.2` Oracle → `EE-7.3` Smith → `EE-8.1` Mouse → `EE-8.2` Cypher).
3. Keep `agents/tasks/adhoc/` and `agents/tasks/backlog/` untouched; never commit/push/bump version without explicit owner direction.

Prior (2027-01-01, `evals-evolve` checkpoint after Phase 4):
1. Await conductor checkpoint review before opening `phase-5-ledger-fixtures-docs` (`EE-5.1`..`5.2`, Neo).
2. When resumed, post `--cmd "phase 5"` and include carry-forward deltas (`N3`/`N4`, Switch polish notes, `Note-A`..`G`) when dispatching Neo.
3. Keep `agents/tasks/adhoc/` and `agents/tasks/backlog/` untouched; never commit/push/bump version without explicit owner direction.

Prior (2027-01-01, `evals-evolve` Phase 4 active):
1. Track `phase-4-audit-score-report-gates` sequentially: `EE-4.1` (Trin) → `EE-4.2` (Switch Gate 5a) → `EE-4.3` (Morpheus).
2. After all 3 pass with verified `CHAT.md` verdicts, mark `[x]`, post `--cmd "phase 5"`, and hand off `EE-5.1` to Neo.
3. Keep `agents/tasks/adhoc/` and `agents/tasks/backlog/` untouched; never commit/push/bump version without explicit owner direction.

Prior (2027-01-01, `evals-evolve` checkpoint after Phase 2):
1. Await conductor checkpoint review before opening `phase-3-audit-score-report` (`EE-3.1`..`3.3`, Neo).
2. When resumed, post `--cmd "phase 3"` and include runtime deltas (`Note-3`/`D3`/`act1_completed` for `EE-3.3`; `Note-5` for `EE-3.1`) when dispatching Neo.
3. Keep `agents/tasks/adhoc/` and `agents/tasks/backlog/` untouched; never commit/push/bump version without explicit owner direction.

Prior (2027-01-01, `evals-evolve` Phase 2 active):
1. Track `phase-2-core-orch-gates` sequentially: `EE-2.1` (Trin) → `EE-2.2` (Switch Gate 5a) → `EE-2.3` (Morpheus).
2. After all 3 pass with verified `CHAT.md` verdicts, mark `[x]`, post `--cmd "phase 3"`, and hand off `EE-3.1` to Neo.
3. Keep `agents/tasks/adhoc/` and `agents/tasks/backlog/` untouched; never commit/push/bump version without explicit owner direction.

Prior (2027-01-01, `evals-evolve` Phase 1 active):
1. Track `phase-1-core-orch` (`EE-1.1` → `EE-1.2` → `EE-1.3`, Neo); mark each `[x]` only after verified `CHAT.md` evidence.
2. When `EE-1.1`..`1.3` are complete, post `--cmd "phase 2"` and route `phase-2-core-orch-gates` (`EE-2.1` Trin → `EE-2.2` Switch → `EE-2.3` Morpheus).
3. Keep `agents/tasks/adhoc/` and `agents/tasks/backlog/` untouched; never commit/push/bump version without explicit owner direction.

Prior (2027-01-01, `evals-evolve` planned):
1. Await Morpheus Step 3a plan review (`*lead review sprint plan`) and explicit owner confirmation of `OQ-1`..`6` before Stage 2 (`phase-0-build-env` / `EE-0.1` Tank).
2. If Morpheus requests plan adjustments, apply via `*sm update` and re-run `uv run bobp tasks`.
3. Once Step 3a approves, post `--cmd "phase 0"` and hand off `EE-0.1` to Tank (using `uv run bobp handoff tank EE-0.1`). Keep `agents/tasks/adhoc/` and `agents/tasks/backlog/` untouched; never commit/push/bump version without explicit owner direction.

Prior (2026-12-20, `EVAL_CLI` 7/7 complete):
1. Await explicit user/conductor decision on commit, push, and archiving `agents/tasks/eval-cli/` (`docs/sprints/eval-cli/` + `task.md` `"sprint": null`).
2. Keep `agents/tasks/backlog/` (9 `[ ]` items) untouched unless user decides on `EVAL-E2E` / `LIVE-V1` (and any optional Low/Info follow-ups from `agents/switch/reviews/2026-12-20-eval-cli.md`). Always use `uv run bobp`, never bare `bobp`.
3. Do NOT commit, push, or archive without explicit user direction.

Prior (2026-12-20, `eval-cli` `ECLI-3.1` complete):
1. Dispatch `ECLI-3.2` (Switch: `uv run bobp make security-scan` + `bobp/eval/workspace.py` review).
2. After `ECLI-3.2` passes, mark `[x]` and confirm sprint closeout / user decision on commit/push.
3. Keep `agents/tasks/backlog/` (9 `[ ]` items) untouched unless user decides on `EVAL-E2E` / `LIVE-V1`. Always use `uv run bobp`, never bare `bobp`.

Prior (2026-12-20, `eval-cli` Phase 2 complete):
1. Dispatch Phase 3 sequentially on the `bobp make` slot: `ECLI-3.1` (Trin: full test, build, offline CLI smoke) -> `ECLI-3.2` (Switch: `security-scan` + `workspace.py` review).
2. Keep `agents/tasks/backlog/` (9 `[ ]` items) untouched unless user decides on `EVAL-E2E` / `LIVE-V1`. Always use `uv run bobp`, never bare `bobp`.

Prior (2026-12-20, `eval-cli` Phase 1 complete):
1. Dispatch Phase 2 in parallel: `ECLI-2.1` (Bob: template docs/skills + `update .` / `diff .`) and `ECLI-2.2` (Oracle: `agents/PROJECT.md` + `docs/DECISIONS.md` `ADR-ECLI-1..4`).
2. Then Phase 3 (`ECLI-3.1` Trin, `ECLI-3.2` Switch; serialize `bobp make` slot).
3. Keep `agents/tasks/backlog/` (9 `[ ]` items) untouched unless user decides on `EVAL-E2E` / `LIVE-V1`. Always use `uv run bobp`, never bare `bobp`.

Prior (2026-12-20, `eval-cli` Phase 0 complete):
1. Dispatch Phase 1: `ECLI-1.1` (Neo) — pass Morpheus's 5 flagged risks from `docs/sprints/ARCH_EVAL_CLI.md` (incl. relocating 5 `snapshot.py` helpers ~35 LOC) as runtime delta.
2. Then Phase 2 (`ECLI-2.1` Bob, `ECLI-2.2` Oracle) -> Phase 3 (`ECLI-3.1` Trin, `ECLI-3.2` Switch; serialize `bobp make` slot).
3. Keep `agents/tasks/backlog/` (9 `[ ]` items) untouched unless user decides on `EVAL-E2E` / `LIVE-V1`. Always use `uv run bobp`, never bare `bobp`.

Prior (2026-12-20, `eval-cli` pivot sprint planned):
1. Wait for verified evidence on in-flight Phase 0 tasks `ECLI-0.1` (Tank: deps/lock/`.venv`/`Makefile`/`docs/SDLC.md`) and `ECLI-0.2` (Morpheus: `docs/sprints/ARCH_EVAL_CLI.md` + Superseded banner on `ARCH_INSPECT_EVAL.md`), then mark `[x]` via `*sm done`.
2. Open Phase 1 (`ECLI-1.1` Neo) -> Phase 2 (`ECLI-2.1` Bob, `ECLI-2.2` Oracle) -> Phase 3 (`ECLI-3.1` Trin, `ECLI-3.2` Switch; serialize `bobp make` slot).
3. Keep `agents/tasks/backlog/` (9 `[ ]` items) untouched unless user decides on `EVAL-E2E` / `LIVE-V1`. Always use `uv run bobp`, never bare `bobp`.

Prior (2026-12-20, post-backlog grooming):
1. Await explicit user decision on: (a) `EVAL-E2E` (drop vs keep deferred; `PLAN_SPRINT_EVAL.md:16` cites deleted `persona_eval.py`), (b) `LIVE-V1` (update `0.7.0` wording to next release, complete V-1, or drop), (c) Sprint Close for `inspect-eval` (`agents/tasks/inspect-eval/` -> `docs/sprints/inspect-eval/`, `task.md` `"sprint": null`), and (d) commit/push/release.
2. Always use `uv run bobp`, never bare `bobp`. Before assigning any backlog item (`DOCTOR-1`, `JUNC-1`, `SDLC-1/2`, `SEC-028`, `STATE-1`, `UX-1`), add its `bobp-handoff` fence (and re-scan `is_symlink()` sites for `JUNC-1`).

Prior (2026-12-20, `INSPECT_EVAL` closed):
1. Await explicit user decision on: (a) retiring/closing superseded backlog items `EVAL-L`, `EVAL-8`, `EVAL-9`, `DOCTOR-1`, (b) archiving `agents/tasks/inspect-eval/` to `docs/sprints/inspect-eval/` and resetting `task.md` `"sprint": null` (Sprint Close), and (c) commit/push/release.
2. Always use `uv run bobp`, never bare `bobp`.

Prior (2026-12-20, `INSPECT_EVAL`):
1. Await Morpheus Step 3a plan review (`*lead review sprint plan INSPECT_EVAL`) on `agents/tasks/inspect-eval/` and `task.md`.
2. Once approved, post `--cmd "phase 0"` and hand off `IEVAL-0.1` to Tank (`uv run bobp handoff tank IEVAL-0.1` already validated exit 0).
3. Track Phase 0 (`IEVAL-0.1`) -> Phase 1 (`IEVAL-1.1` Neo -> `IEVAL-1.2` Trin, `IEVAL-1.3` Switch) -> Phase 2 (`IEVAL-2.1` Morpheus, `IEVAL-2.2` Tank) -> Phase 3 closeout (`IEVAL-3.1` Oracle, `IEVAL-3.2` Smith, `IEVAL-3.3` Cypher). Keep backlog items (`EVAL-L`, `EVAL-8`, `EVAL-9`, `DOCTOR-1`) untouched pending user decision in `IEVAL-3.3`. Always use `uv run bobp`, never bare `bobp`.

Prior (2026-12-19, `darius`):
1. Await Tank's `EVAL-L` completion report under `agents/tank/` (verified local Promptfoo `0.126.0` runtime `BOBP_NODE`/`BOBP_PROMPTFOO` and Linux `bwrap`/`python3` namespace & digest provenance), then mark `EVAL-L` `[x]` via `*sm done EVAL-L` and route `EVAL-8` to Trin.
2. After Trin completes `EVAL-8` (retained Linux pytest selections + actual pinned Promptfoo offline demo/run/report across all 6 scenarios + UAT-2/3/9 metrics in new `agents/trin/` report), mark `EVAL-8` `[x]` and route `EVAL-9` to Switch.
3. After Switch completes `EVAL-9` (UAT-9 Linux containment/provenance/redaction + `uv run bobp make security-scan` + Phase 2 Linux security gate report under `agents/switch/reviews/`), reconcile board status. Live paid eval runs remain separately user-gated. Keep `DOCTOR-1` unassigned in `backlog/` (add `bobp-handoff` fence before assigning to Neo; do not run `system-install`). Always use `uv run bobp`, never bare `bobp`.

Prior: read recent agents/CHAT.md for Switch and Trin verdicts on the Python >=3.15 change, then run `uv run bobp tasks`. Await user direction on commit, SDLC-1 and STATE-1. 3.2 approved, no active assignment. Do not start any backlog item without user or conductor assignment; before assigning, add its `bobp-handoff` fence (SDLC-1/2, JUNC-1, EVAL-E2E, LIVE-V1 have none). Preserve uncommitted work.

Historical resume sequence (packed 2026-12-19):
1. Restore via /unpack, consume this state and recent agents/CHAT.md pointer; do not rerun startup tests or initiate agents from Mouse.
2. Read task.md current header, agents/mouse/EVAL-14-gate-checklist.md, agents/cypher/EVAL-15-disposition.md and agents/oracle/EVAL-16-checkpoint.md. Coordination tasks are complete; EVAL-L/8/9 alone remain open/BLOCKED. Full acceptance HOLD, no launch or scope waiver.
3. Preserve agents/chat_archive/CHAT_EVAL_ENHANCEMENTS.md and its diagram: all 405 prior messages retained. Do not rerun chat-report with EVAL_ENHANCEMENTS, force/combine or overwrite archive. Any future reporting requires a new assigned moniker. The refreshed TASK_EVAL_CHECKPOINT.md is post-report board reconciliation; original reporting hashes are point-in-time.
4. No automatic next execution. Await conductor/user authorization and changed Linux prerequisites. Exact cases, commands and dependencies are in EVAL-14-gate-checklist.md; observed namespace EPERM remains. Never repeat an unchanged probe or weaken isolation. No host/global installs, other-machine provisioning, paid calls, commits/push/releases or root cleanup.
5. If newly authorized work changes scope, Mouse updates canonical task.md before generated persona briefs; conductor dispatches independent Tank/Trin/Switch/Morpheus gates. No secondary assignments. Preserve all uncommitted files and ignored build evidence; no resets/staging/cleaning. Historical instructions below are superseded.
Latest priority: conductor regenerates Tank EVAL-11 brief for bounded path-budget correction; await new conformance evidence, Oracle retro/final EVAL-12 rubric, then finalize scoped EVAL-14 checkpoint only. Preserve all failed copies; no full-close claim.
Priority: obtain six role retro posts through conductor; await Tank11 current-copy evidence then Oracle12 final rubric. Reconcile only verified statuses, complete scoped retro/log/checkpoint archive after those inputs, then EVAL15 acceptance disposition and EVAL16 checkpoint report. Do not run tests, use Tank's Make slot or claim Linux/full closure. No nesting.
0. Await Tank EVAL-0 evidence; reconcile only verified completion, then Oracle EVAL-1 and Trin EVAL-2 via generated briefs. Execute listed dependencies in task.md; no historical-task reopening. EVAL-E2E deferral superseded by owner authorization. Preserve all history and pack edits.
1. Follow .agents/skills/unpack/SKILL.md on recovery; read recent agents/CHAT.md, agents/PROJECT.md, this state and task.md for newly authorized work.
2. Check git status --short; preserve concurrent persona state/chat checkpoints. Do not commit/push without authorization.
3. HANDOFF and INIT require no further implementation or unchanged tests. Await new work; register multi-persona tasks through Mouse, then use generated handoff briefs.
4. Preserve deferred backlog and validation limitations. Use /clear then /unpack, never /compact.
