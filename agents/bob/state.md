# Agent State — Bob / Conductor

## Context
- 2027-01-02 (latest — **`MAKE-1` polish `Note-M1` & `Note-M2` CLOSED**): Neo added `in_multi_repeat` `sre_parse.BRANCH` rejection and end-of-run `tail_buf` `_sanitize_output()` in `bobp/tools/make.py` + regression tests in `tests/test_make_capture.py` (`206p/6s/43sub`). Trin re-verified **PASS** (`96p/3s`, `agents/trin/MAKE-1-uat.md` §6). Switch closed `Note-M1` and `Note-M2` (`Severity: Info | Verdict: No blocking findings`, `security-scan` exit `0`, `agents/switch/reviews/2027-01-01-make-1.md`). `uv run bobp diff .` clean; `uv run bobp tasks` exit `0` (`MAKE-1` `[x]`).
- 2027-01-01 (**`MAKE-1` `[x]` COMPLETE**): Backlog item **`MAKE-1`** (`agents/tasks/backlog/MAKE-1.md`) implemented and gated end-to-end (zero commits/pushes/tags/version bumps/edits outside repo):
  - **Neo:** `bobp/tools/make.py` (per-agent `agents/<persona>/build.out` fallback `build/build.out`, `clean`/`distclean` memory-only leaving persona logs intact, `validate_persona`, SEC-005/006 `check_dir_chain`/`open_nofollow`/`S_ISREG` before `ftruncate`, bounded `--tail`/`--grep` w/ `-i`/`-F`/`-C`/`--max-matches`, ReDoS AST validator, SEC-007 sanitize, `32_768`-char cap, dropped `CHAT.md` posting); `bobp/tools/chat.py` (removed `is_make_build`/`entry_is_make_build`/`last_entry_is_make_build`/overwrite hack); `.gitignore` (`agents/*/build.out`) + tracked root `.ignore` (`!agents/*/build.out`); synced `make`/`bob-tools`/`make-discover` skill templates + `trace_rules.json`/`trace_annotate.py` via `uv run bobp update .`; updated `tests/{test_make_capture,test_chat_leader_election,test_windows_portability}.py` (`210p/6s/74sub`).
  - **Tank (`*devops sdlc`):** Synced `docs/SDLC.md` (§§3, 7, 9; `git diff --check` exit `0`).
  - **Trin (`*qa verify MAKE-1`):** **PASS** (`agents/trin/MAKE-1-uat.md`; `675 passed, 12 skipped, 1 deselected, 610 subtests`, excl. pre-existing host `mise` shim at `tests/test_windows_portability.py:628`; live `CHAT.md` immutability, `git check-ignore`, `rg` via `.ignore`, symlink/FIFO/ReDoS/cap probes PASS).
  - **Switch (`*sec review MAKE-1`):** `security gate (MAKE-1): No blocking findings` (`agents/switch/reviews/2027-01-01-make-1.md`; `security-scan` exit `0`, `CHAT.md` SHA-256 unchanged; non-blocking `Note-M1` Low overlapping `BRANCH` in `in_repeat`, `Note-M2` Info `tail_buf` sanitize, `Note-M3`..`M6` Info).
  - **Morpheus (`*lead review MAKE-1`):** **APPROVE** (`agents/morpheus/MAKE-1-review.md`; `LOOP_IMPL` all `PASS`; zero `bobp.eval` imports in `bobp/tools/`).
  - **Mouse (`*sm done MAKE-1`) & conductor check:** `uv run bobp tasks` exit `0`, `uv run bobp diff .` exit `0`, `uv run bobp make -p bob -vv security-scan` exit `0`, `git check-ignore -v agents/bob/build.out` matches `.gitignore:36`, `/usr/bin/rg -n "audit gate" agents/bob` finds `agents/bob/build.out:46`.
- 2027-01-01 (current session — **COMPLETE, 23/23 `[x]`**): Tier 1 Sprint `evals-evolve` closed out and **`LAUNCH-READY`** for offline deterministic scope (`agents/cypher/EE-8.2-launch.md`; zero commits/pushes/tags/version bumps/live LLM calls/archive).
  - **Delivered & verified offline:**
    - Two-Act `ledger` evaluator + zero-`bobp` `--control` A/B mode + preserved `interval-merge` (`score.json` `schema_version: 2`, split `WHAT`/`HOW` eligibility, zero composite/`token × time`, `tes: null` unless manual review, `v1` fail-closed upgrade diagnostic).
    - Expect-style declarative rule-table orchestrator (`shell=False`, ReDoS validation, bounded turns/timeouts, `--dry-run`, `--rules`, `--repeat`).
    - `audit.py` + hardened `bobp/tools/trace_annotate.py` / `trace_rules.json` (byte-equal `2667` B mirror; 5 existing + Principle 11 shell rewrite + `permission_denials`, `[REDACTED_CANARY]`, `control` `N/A`).
    - Deterministic scoring: 6 PyPI packages / 7 logical checks / 8 `uvx` linter invocations (`PINNED_LINTER_SPECS` outside `pyproject.toml`/`uv.lock`, `uv.lock` 11 pkgs), independent `security-scan` (`./`/`.\\` Bandit `-x`, `BANDIT_OUT`, `gitleaks --no-git` strictly ephemeral), and `OQ-6` Option B repo-only `eval_suites/ledger/hidden/`.
  - **Phase 6–8 closeout & `SEC-029` resolution:**
    - `EE-6.1` Trin attempt #3 (owner-approved Option A): **PASS** (`agents/trin/EE-6.1-uat.md`; `D1`/`D2`/`D3` closed).
    - `SEC-029` **CLOSED** (`agents/switch/findings/2027-01-01-gitleaks-hard-block-t3-checkpoints.md`): Neo refactored `tests/test_trace_annotate.py` to runtime `_lit(*parts)` assembly (no constant-folded `.pyc` literals); Trin redacted `agents/trin/{EE-2.1-uat.md,EE-4.1-uat.md,state.md}`; owner authorized `docs/SDLC.md` §6 Mechanism update by Tank scoping `Makefile` `security-scan-secrets` to 3 git-aware `gitleaks git` runs (`--log-opts=HEAD`, `--pre-commit`, `--pre-commit --staged`, all `--redact --no-banner --ignore-gitleaks-allow .`) and adding `--ignore-gitleaks-allow` to `.githooks/pre-commit` (zero `.gitleaksignore`/`gitleaks:allow`/`--no-git`; `.git/refs/t3/*` untouched).
    - `EE-6.2` Switch Gate 5a: **No blocking findings** (`agents/switch/reviews/2027-01-01-evals-evolve-phase6.md`; Checks #1–#10 PASS).
    - `EE-6.3` Morpheus: **APPROVE** (`agents/morpheus/EE-6.3-review.md`; `LOOP_IMPL` all `PASS`; exact LOC: `8,136` in `bobp/eval/`, `9,402` incl. `trace_annotate.py`, `scoring.py` `1,249`).
    - `EE-7.1` Tank `*devops sdlc-check`: **PASS** (`agents/tank/EE-7.1-sdlc-check.md`; `Makefile:181` tidied, `docs/SDLC.md` `Last verified` `2027-01-02`, `eval-setup` 8/8, `test-q` `632 passed, 12 skipped, 1 deselected, 610 subtests` excl. pre-existing host `mise` shim at `tests/test_windows_portability.py:628`, `security-scan` exit `0`, `build` `bobp-0.9.2` wheel `161` / sdist `270` `OQ-6` Option B clean, `diff` clean).
    - `EE-7.2` Oracle `*ora groom`: **PASS** (`agents/oracle/EE-7.2-groom.md`; `ADR-EE-1`..`7` in `docs/DECISIONS.md`, `bobp/templates/agents/docs/PERSONA_EVALUATION.md` synced via `bobp update .` + `bobp diff .` clean, `agents/PROJECT.md`, `ARCH_EVALS_EVOLVE.md` `Report --> Trace` edge + `N3`/`OQ-6`/`D3`, `G2-P8` in `USER_STORIES_EVALS_EVOLVE.md`, `bobp make lint` `96/96 PASS` + `ARCH` `2/2 PASS`, `DECISION`/`SDLC`/Grooming Gate `10/10` PASS).
    - `EE-7.3` Smith `*user test`: **APPROVE** (`agents/smith/EE-7.3-uat.md`; 19/19 offline E2E UX probes PASS, 0 blocking defects, `max_cols=100`, `UX-P1`..`UX-P8` non-blocking notes).
    - `EE-8.1` Mouse `*sprint retro`: **COMPLETE** (`agents/mouse/sprint_log.md` updated with all 7 persona retro posts, gate record, incidents, LOC candor, and proposed follow-ups).
    - `EE-8.2` Cypher `*pm launch evals-evolve`: **COMPLETE** (`agents/cypher/EE-8.2-launch.md`; `Product: launch-ready | Stories met: 6 of 6 | Gaps: none`).
  - **Final conductor checks (2027-01-01 23:33):** `uv run bobp tasks` exit `0` (`23/23 [x]`), `uv run bobp diff .` exit `0`, `uv run bobp make -vv security-scan` exit `0` (`HEAD` 138 commits / 0 leaks, unstaged 1 / 0 leaks, staged 0 / 0 leaks, `pip-audit` high PASS over 11 pkgs / 0 accepted).
  - **Backlog preserved:** `MAKE-1` (`agents/tasks/backlog/MAKE-1.md`) and 10 other backlog items untouched; `agents/tasks/evals-evolve/` NOT archived.
- 2027-01-01 (Batch 1 complete, 7/23 `[x]`): `EE-0.1` (Tank), `EE-1.1`..`1.3` (Neo), `EE-2.1` PASS (Trin, `D1`/`D2` closed), `EE-2.2` clear (Switch), `EE-2.3` APPROVE (Morpheus).
- 2027-01-01 (Stage 1 complete): Stories (`USER_STORIES_EVALS_EVOLVE.md`), Gate 1 (`evals-evolve-gate1-review.md` APPROVE), Arch (`ARCH_EVALS_EVOLVE.md`, `ADR-EE-1`..`7`), Gate 2 (`evals-evolve-gate2-review.md` APPROVE), Gate 2b (`2027-01-01-evals-evolve-design.md` clear), Mouse board (`eval-cli` archived to `docs/sprints/eval-cli/`), Step 3a (APPROVE).
- 2027-01-01 (earlier in session): fresh conductor `bob-init` completed on clean `main` (`4c21bc2`, `v0.9.2`) for `bobp` session evals discussion (`pexpect` vs headless multi-turn session-resume orchestration). User request, Bob ready/greeting, and all 9 specialist greetings posted to `agents/CHAT.md`. No tests/builds run, no product code/docs edits.
- **Warm persona roster (for reuse and `/pack` relay):**
  - `cypher`: `4bba242e-652d-4634-853a-ffbdf2d46c5f`
  - `morpheus`: `780daae2-8398-4038-8b1f-9f47112763ba`
  - `mouse`: `a77e8af1-ef52-4f89-a285-4cd0838c4231`
  - `neo`: `833c6ffb-78c2-4eb6-99fa-320745fa9746`
  - `oracle`: `3fda8e95-d3e5-4850-9df6-6a55f9854354`
  - `smith`: `07e8047e-bf79-4217-934a-e40d806b5f16`
  - `switch`: `db8749d8-98c2-4495-895c-5508ed93a38c`
  - `tank`: `541550b3-4824-411f-87a6-e2c73e5eee56`
  - `trin`: `aa02f4a3-22bc-4f54-b8eb-53f2f76c4d92`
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
- Status: **COMPLETE (23/23 `[x]`) — `LAUNCH-READY` for offline deterministic scope; awaiting owner direction**
- [x] Phases 0–8 (`EE-0.1`..`EE-8.2`): all 23 tasks `[x]` and gated (`uv run bobp tasks` exit `0`).
- [ ] Open owner decisions: commit/push on `main`; version bump/release/PyPI publish from `0.9.2`; archive `evals-evolve` + `*ora report evals-evolve`; stale `dist/bobp-0.7.{0,1}*` cleanup; owner-triggered live smokes (`Note-1`, Check #9 `codex exec resume -c sandbox_mode`, `gemini --list-sessions`, Windows `LOCALAPPDATA` + `.\` Bandit `-x`, `UX-P6`); prioritizing `MAKE-1`, `UX-P1`..`P8`, `SAST GAP`, and pre-existing host `mise` shim (`tests/test_windows_portability.py:628`).

### Previous Task (historical)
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
NOW (2027-01-01, post-`evals-evolve` closeout):
1. Await owner direction on: committing/pushing uncommitted `evals-evolve` changes on `main`, bumping/releasing `bobp` from `0.9.2`, archiving `agents/tasks/evals-evolve/` + running `*ora report evals-evolve`, and deleting stale `dist/bobp-0.7.{0,1}*` archives.
2. When authorized for live eval runs (`OQ-4`), execute owner-triggered smokes first (`Note-1` Claude `permissions.deny`, Check #9 `codex exec resume -c sandbox_mode`, `gemini --list-sessions`, Windows `LOCALAPPDATA` + `.\` Bandit `-x`, and `UX-P6` `PERSONA_EVALUATION.md:12` vs `canary_peek`).
3. Follow-up backlog prioritization: `MAKE-1` (`agents/tasks/backlog/MAKE-1.md`), `UX-P1`..`P8`, `SAST GAP`, pre-existing host `mise` shim (`tests/test_windows_portability.py:628`), and optional module decomposition / `terminate_process_group`.

### Older checkpoints (historical)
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
