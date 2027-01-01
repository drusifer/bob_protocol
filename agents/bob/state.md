# Agent State — Bob / Conductor

## Context
- 2027-01-01 (newest) skills-audit reprompt DONE, uncommitted: lead (no BACKLOG.md; backlog to `@Mouse *sm add`), doc `*ora archive` kept as mid-sprint trim (chat-report has no partial mode), output-contract final lines in qa/user/pm/lead/swe, `## Gotchas` in 17 skills (pm swe qa user lead prompt devops sm impl fix refactor spike uat story epic deploy; sm had none), sprint split into `references/planning-steps.md` + `phase-steps.md` (327 to 145 lines). `judge` untouched. Full suite 552 passed, 12 skipped.
- 2026-12-23 (newest): merged origin/main (0.8.0/0.8.1) into local Inspect eval work. Local main = 4 commits ahead of origin/main, NOT pushed: 32bd009 (eval files), fda8089 (merge; conflicts in CHAT/state/SDLC resolved, CHAT.diagram regenerated, Promptfoo assets stay deleted), a0827fc (`bobp update` refuses to downgrade a newer-installed project unless `--force`; `_refuse_downgrade` in bobp/tools/_bob_manage.py, flag in bob_update.py, 2 tests). Full suite: 544 passed, 1 failed (test_windows_portability on_path: mise has no default node; fails on plain origin/main too). `bobp install --force` has no downgrade check (offered, not done). agents/CHAT.md left dirty by make posts.
- Packed 2026-12-20 on Linux host `darius` (`Debian bookworm`/`trixie` aarch64, `HEAD 864f811`) after completing Sprint **`INSPECT_EVAL`**.
- **Runtime rule:** Always use `uv run bobp` (local project `.venv` build). Bare `bobp` points to `/home/drusifer/.local/share/uv/tools/bobp/bin/bobp` (user explicitly declined `system-install`).
- **User policy decisions (2026-12-20):**
  - Always prefer **latest** dependencies/tools; no exact version pinning or runtime lockfile byte-match enforcement; no backward-compatibility shims unless asked. Reproducibility comes from committing the package list/manifest (and generated lockfile) to git. Keep GitHub Actions commit-SHA pinning (`.github/workflows/release.yml`) and `gitleaks` secret scanning intact.
  - Tank's skills & templates updated under `bobp/templates/` (`devops`, `build-env` + references, `render`, `_template_MISE.md`, `_template_TASKFILE.md`, `_template_SDLC*.md`, `ARTIFACTS.md`), synced via `uv run bobp update .` (`uv run bobp diff .` clean).
  - Removed all legacy persona/Jev evals (`persona_eval_jev.py`, 10 `evals.json` dirs, 3 legacy test files, `typesafe-sdk` dropped from `pyproject.toml`/`uv.lock`).
  - Removed Promptfoo/Node/npm/`bwrap`/WSL-Docker/`tools/eval_runtime.py` and replaced them with `bobp/eval/` powered by unpinned **`inspect-ai`** under `[project.optional-dependencies].evals` (core stays `Jinja2>=3.1` only; `inspect-ai==0.3.298` resolves 100% prebuilt binary wheels on Python 3.15 Linux `aarch64` + Windows `x86_64`).
  - `Makefile` keeps `--locked` removed and uses `uv sync --inexact --extra dev` so `bobp make test`/`build` preserve `inspect-ai`.
  - No commits, pushes, version bumps, or sprint-folder archives performed.
- **Roster status:** Server restart stopped all subagents; no warm roster remains to relay to. All 9 specialist `state.md` files were saved right at the end of their final `INSPECT_EVAL` tasks on 2026-12-20 (12:39–12:51): `mouse`, `cypher`, `smith`, `oracle`, `tank`, `morpheus`, `switch`, `trin`, `neo`.
- **Workspace status (uncommitted on `864f811`):**
  - Tracked diff: `91 files changed, 2,233 insertions(+), 16,736 deletions(-)` (includes `bobp/cli.py`, `bobp/tools/doctor.py`, `bobp/tools/_tools.py`, deleted `bobp/tools/persona_eval*.py` + `persona_eval_assets/` + `tools/eval_runtime.py` + 14 obsolete test files, `Makefile`, `MANIFEST.in`, `pyproject.toml`, `uv.lock`, `docs/SDLC.md`, `docs/BENCHMARK.md`, `docs/LESSONS.md`, `agents/PROJECT.md`, updated templates/mirrors, `task.md`, `agents/*/state.md`, `agents/CHAT*`, `agents/mouse/sprint_log.md`).
  - Key new untracked files: `bobp/eval/{__init__,snapshot,workflow,checks,report}.py`, `bobp/eval/tasks/interval_merge.json`, `tests/test_eval_{snapshot,checks,workflow,cli}.py`, `docs/DECISIONS.md`, `docs/sprints/{USER_STORIES,ARCH}_INSPECT_EVAL.md`, `agents/tasks/inspect-eval/**`, `agents/tasks/backlog/DOCTOR-1.md`, and review/launch reports under `agents/{cypher,morpheus,oracle,smith,switch,tank,trin}/`.
- **Key verification evidence:**
  - `tests/test_eval_*.py` (`--extra dev --extra evals`): `31 passed, 0 skipped, 38 subtests`; post-`D1` `test_eval_cli.py`: `7 passed, 8 subtests`; `IEVAL-2.2` `test_eval_workflow or test_eval_cli`: `14 passed, 0 skipped, 24 subtests`.
  - Full suite (pre-`D1`, `bobp make test`): `529 passed, 18 skipped, 494 subtests`.
  - `bobp eval demo --scenario good`: `~0.8s` workflow (`~4.0–4.3s` CLI cold-to-exit).
  - Switch Gate 5a (`IEVAL-1.3`): `security gate (phase 1): No blocking findings` (`gitleaks` 302 commits / 0 leaks; `pip-audit` high PASS across 88 exported packages incl. `inspect-ai==0.3.298`).
  - Tank `IEVAL-2.2`: `bobp make build` wheel 149 entries (`bobp/eval/` present; 0 `persona_eval*`/`node_modules`/`promptfoo`/`tests/`); `uv run bobp diff .` clean.
  - Smith `IEVAL-3.2`: **APPROVE** (17/17 live E2E UX probes PASS).
  - Cypher `IEVAL-3.3`: **LAUNCH-READY** (offline `mockllm/model` scope).
  - Mouse `*sm done INSPECT_EVAL`: all 9 tasks `[x]`, `uv run bobp tasks` exit `0`.
- 2026-12-22 (newest; supersedes older publication/push notes below): released bobp 0.8.0, confirmed on PyPI (requires Python >=3.15). Commit 805438b on main, tag v0.8.0, parse5 8.1.1 override (GHSA-wp8c-jm64-5g84); security scan passed, 746 passed/37 skipped on Linux. GitHub release notes are only a compare link, no mention of the 3.15 floor (user offered a line, not answered). `bobp update` not run (repo set up with 0.7.1). uv-managed Python 3.15.2 installed for this Linux machine.
- Open question: user believes a rewrite of the evals without Promptfoo is on an unmerged branch. Not found: no unmerged branch on origin or locally, no stash/worktree/orphan commit, no other clone under ~/Projects. main still runs Promptfoo (Jev only grades). May be on another machine, cloud session, other remote or repo. RESOLVED 2026-12-23: the rewrite is the Inspect-based `bobp/eval/` (sprint INSPECT_EVAL, packed above); it was uncommitted on this Linux checkout and has now been committed and merged with origin/main (0.8.1).

- 2026-12-22 skills not being followed: conductor skipped `bobp init` and persona delegation (own fault). Also this checkout has no `.claude/skills/`, so Claude Code does not list the `.agents/skills/` skills (no /pack etc.). `.gitignore` line 6 (`.claude/*`) would ignore such a folder. bobp `_skill_layout.py` removes legacy `.claude/skills` links/copies. User believes the folder exists; not found here.
- 2026-12-22 (newest) Claude skills fix DONE and released as bobp 0.8.1: commits 16c7ce6 + 3526ac0 on main, tag v0.8.1, GitHub release; 760 passed/37 skipped (Linux). install/update create `.claude/skills/<name>` links (committed in this repo) and un-ignore them in .gitignore. PyPI publish run 51223475069 was in_progress at pack time (not confirmed published).
- Known gaps: Windows checkout without symlinks gets plain files that update skips (delete `.claude\skills`, rerun update); no post-update load check; Windows not run; Trin never reviewed.
- User decisions: NO SessionStart hook, do not propose it again. User wants quick, narrow fixes: no new tests or broad runs unless asked, no hand-patching installed files, `bobp update` must leave skills working.
- Unanswered idea (user noted agents/subagents skip reading instructions): `skills:` frontmatter in .claude/agents + `@agents/PROJECT.md` import; user said "just fix the claude skills".

## Current Task
- Status: **Completed** — Sprint **`INSPECT_EVAL`** is **COMPLETE / LAUNCH-READY** (offline `mockllm/model` scope); awaiting user direction on commit/push and follow-ups.
- [x] Tank skills/templates updated to latest-by-default (`bobp diff .` clean).
- [x] Legacy persona/Jev evals & Promptfoo/Node/`bwrap`/`tools/eval_runtime.py` removed.
- [x] Sprint `INSPECT_EVAL` planned and executed through Phase 3 closeout (all 9 `IEVAL-*` tasks `[x]`).
- [x] All specialist `state.md` files freshly saved (12:39–12:51); Bob conductor state packed.
- [ ] User decision on committing/pushing the uncommitted `INSPECT_EVAL` + template changes.
- [ ] User decision on superseded backlog items: `EVAL-L`, `EVAL-8`, `EVAL-9` (recommend retire/close) and `DOCTOR-1` (recommend trim to shadowed/stale global `bobp` detection only).
- [ ] Follow-ups (see `agents/cypher/IEVAL-3.3-launch.md` and `agents/oracle/IEVAL-3.1-grooming.md`):
  - **Bob:** update stale `persona-eval`/`promptfoo` wording in `bobp/templates/agents/docs/PERSONA_EVALUATION.md` and `bobp/templates/agents/skills/{judge,prompt,qa,sec}`.
  - **Neo:** **`M5`** (`bobp/eval/workflow.py:224-239` — inject the 22 frozen template files before any live `--allow-paid` comparative run), plus minor `P1`–`P3`, `M1`–`M4`, `M6`–`M7`, `N1`, `N3`.
  - **Tank / Owner:** optional `prune tests` in `MANIFEST.in` (32 pre-existing `tests/` entries in sdist).

## Next Steps
NOW (2026-12-23): 1) `git status -sb`, `git log --oneline -5` (expect a0827fc on main, ahead 4). 2) Ask the user whether to push; do not push unasked. 3) Ask whether to add the downgrade check to `bobp install --force`, and whether to fix the mise node default (`mise use -g node@24.24.0`) for the portability test. 4) No persona subagents were warm; nothing else to relay.
NOW (2026-12-22): 0.8.1 released on GitHub. PyPI publish run 51223475069 completed successfully (checked after checkpoint); nothing to recheck. Uncommitted: agents/CHAT.md, CHAT.diagram.md, bob/state.md, neo/state.md (commit only if asked). Then await the user. Items below are older background.
1. After `/clear`, run `/unpack` (or `*unpack`). Read this file, tail of `agents/CHAT.md`, `agents/PROJECT.md`, and run `uv run bobp tasks` (no tests needed on unpack).
2. Inspect `git status --short` (expect `HEAD 864f811` with the uncommitted `INSPECT_EVAL` changes listed above) and review `agents/cypher/IEVAL-3.3-launch.md` for full sprint summary and follow-ups.
3. Ask/follow the user's direction on:
   - Committing/pushing (do NOT commit/push/bump version without explicit user authorization).
   - Having Mouse retire `EVAL-L`, `EVAL-8`, `EVAL-9` and trim `DOCTOR-1`.
   - Dispatching follow-ups: Bob stale template cleanup, Neo `M5` (required before any live paid comparative revision benchmark) + minor polish, Tank optional `MANIFEST.in` `prune tests`.
   - Optional future live paid matrix sprint (requires `ANTHROPIC_API_KEY`, explicit revisions/models, and `--allow-paid`).
4. Note: `bobp/templates/` edits must always be synced via `uv run bobp update .` and checked with `uv run bobp diff .`. Use `/pack` → `/clear` → `/unpack`, never `/compact`.
