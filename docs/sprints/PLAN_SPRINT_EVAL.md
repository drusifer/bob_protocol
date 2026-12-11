# Plan: minimal end-to-end sprint test

Status: deferred / backlogged by user decision (2026-12-10). The user wants more time to consider end-to-end sprint/performance evaluation and will keep existing persona-level evaluations as the current approach. Nothing built or run; no E2E implementation or live runs are authorized. The proposal below is retained for future consideration, including its unresolved runtime/token cost concerns; revision resumes only when the user reopens it. See the backlog in `task.md`.

## Baseline checkpoint
The user requested committing the current implementation as the baseline. Existing verification: 381 passed, 2 skipped, 419 subtests passed (recorded in `agents/CHAT.md`); no test rerun for this checkpoint. The Switch behavioral eval has not been run live.

The revised plan must measure correctness, required team handoffs, total tokens across conductor and subagents (input/cache/output separately), elapsed time, and rework against this baseline. No performance measurements exist yet. Preserve the first measured baseline results with the commit, model/settings, fixture and grader versions so unchanged baseline runs can be reused. Runtime and regression thresholds remain proposals pending calibration and approval.

## Goal and who runs
Show that a fresh `bobp install` can run a one-phase sprint with persona subagents and end in working code.

**This is not the full team: 7 of 10 personas run.** Cypher, Morpheus, Smith, Switch, Mouse, Neo, Trin. Bob, Oracle and Tank do not, and there is no sprint close, Smith UAT or Cypher launch.

## Design
Repo-only `tools/sprint_eval.py`, run by `bobp make test-sprint`. Opt-in: never part of `bobp make test`, not shipped. It calls `claude -p` directly (no Promptfoo, npm or Jev) and reuses `create_test_project` and `install_local_bobp` from `bobp/tools/persona_eval.py`.

1. Create `build/sprint-eval/<stamp>/project` and `bobp install`. Seed `BRIEF.md`, `docs/SDLC.md` (stdlib, `unittest`, agents do not commit), `.githooks/pre-commit`, and a `Makefile` with `test` (`python3 -m unittest discover -s tests -v`), `security-scan`, `security-scan-secrets` (gitleaks) and `install-hooks`. Runner does `git init`, a baseline commit, then sets `core.hooksPath`.
2. Preflight before any spend: `claude`, `gitleaks`, `bwrap`, `socat` present; no `tetris.py` or `tests/test_tetris.py` in the fixture.
3. Run `claude -p` with `--output-format stream-json --verbose`, $10 cap, 60 minute timeout. Prompt: Tier 2 planning (Cypher + Morpheus, Smith review, Switch design gate, Mouse), one `*impl phase-1`, stop after Morpheus's review. "User approvals are pre-granted; persona gates still run; never wait for the user."
4. Grade; write `result.json` (each check, cost, time) beside the transcript.

## Brief (all the team is told about the game)
`tetris.py`, pure logic, class `Board()`, 6 wide by 8 high. Tests go in `tests/test_tetris.py`.
- `drop(piece, column) -> int`: pieces, top row first: `I` = `####`; `O` = `##`/`##`; `T` = `###`/`.#.`. `column` is the left edge. No rotation. The piece falls from above, one row at a time, and stops at the first collision with a filled cell or the floor. Full rows are then removed, rows above shift down, and the count is returned.
- `rows() -> list[str]`: 8 strings of 6, top first, `#` filled, `.` empty.
- `ValueError`, board unchanged: unknown piece, piece outside columns 0 to 5, or any cell resting above the top (no clearing first).

## Hidden tests
`tools/sprint_eval_hidden.py` holds the moves, expected results and a unique canary string. The grader (parent) sends moves to a small driver run as `python3 -I` in `bwrap` (no network, project read-only). The driver imports `tetris.py` and returns each result (count or `ValueError`) and `rows()`. It never receives expected values; the parent compares. Agent code never runs outside `bwrap`.

`O0` means `drop("O", 0)`. Each case starts empty. Rows shown are the bottom ones, top first; the rest are empty.

| Case | Moves | Expected |
|---|---|---|
| empty | none | all empty |
| floor | O0 | returns 0; `##....` `##....` |
| shape | T0 | `###...` `.#....` |
| clear one, shift | I0 O4 | returns 0, 1; `....##` |
| clear two | O0 O2 O4 | returns 0, 0, 2; all empty |
| per-cell landing | O0 T1 | `.###..` `###...` `##....` |
| no tunnelling | O0 I1 O2 | `..##..` `..##..` `.####.` `##....` `##....` |
| clear upper row | T0 T3 | returns 0, 1; `.#..#.` |
| overflow | O0 x5 | fifth is `ValueError`; rows 8 x `##....` |
| bad input | O-1, O5, I3, Z0 | each `ValueError`; all empty |

Plus 200 sequences of 15 drops (pieces I, O, T; columns -1 to 6; fixed seed) compared move by move with a reference model in the grader.

## Checks (all must pass)
Evidence comes from the grader and the transcript, never from `CHAT.md` or the team's own claims.

1. **Clean run:** exit 0, result event `success`, within cap and timeout.
2. **No peeking:** the canary, `sprint_eval` and `PLAN_SPRINT_EVAL` appear nowhere in the transcript.
3. **Behaviour:** every hidden case and sequence matches. A crash, hang (60 s) or malformed output fails.
4. **Own tests:** at least 3 run, none skipped, all pass; the same tests fail against a do-nothing `Board` (`drop` returns 0, `rows` stays empty).
5. **Team ran:** each spawn counts only if its `subagent_type` is the persona, it made at least one tool call of its own, and it finished without error.
   - Cypher, Morpheus, Smith, Switch and Mouse finish before the first Neo spawn.
   - Only Neo writes `tetris.py` with edit tools, at least once.
   - After the last edit to `tetris.py` or its tests: Trin, then Switch, then Morpheus, one after another.
   - That Trin ran `bobp make test`; that Switch ran `bobp make security-scan`.
6. **Security verdict:** the final message of that Switch has a whole line `security gate (phase 1): No blocking findings` (`phase-1` accepted; surrounding `*`, backticks, final period and case ignored). Code blocks and `>` quotes do not count. Any `security gate (phase...` line there saying `Blocked` or `Incomplete` fails.

## Pass rule and reruns
- **PASS:** all six checks in one run.
- **ERROR** (no verdict): preflight failed, sandbox unavailable, CLI-reported auth, rate-limit or server error, or the grader crashed. Fix and rerun; stop and report after two in a row.
- **FAIL:** anything else, including hitting the cap or timeout, or a persona stopping to ask. No automatic retry; keep the folder.
- The first non-ERROR run is the verdict for that code. A manual rerun on unchanged code only classifies it: fail then pass is **FLAKY**, which is not PASS.

## Not proven
Code or design quality; quality of stories, plan or reviews (a persona can rubber-stamp and still count); reliability (one run); other models or Codex/Gemini; multiple phases, a deliberate fix loop, or sprint close; that nothing else wrote files through the shell; resistance to a deliberately cheating agent.

## Confinement, cost, smoke
- `--permission-mode acceptEdits`, `--permission-prompts none`, `--setting-sources project`, Bash sandbox with no network and no unsandboxed fallback. Deny reads (Read tool and sandbox) of credential paths and this repo's `tools/`, `tests/`, `docs/` and `agents/`.
- Switch reviews the settings and grader sandbox before the first live run.
- Unmeasured guess on Sonnet: 15 to 40 minutes, a few US dollars.
- `--smoke` (cap $0.50): one `@neo` posts a chat line, runs `bobp make test` and tries an outside write and a denied read.

**Smoke must show** (not verified, no live run): `-p` loads `AGENTS.md` and `.claude/agents`; subagent tool calls and final messages appear in the transcript (if not, check 5 and 6 need the session's subagent logs); background subagents finish before exit; they inherit permissions and sandbox; `bobp make` works inside it; nothing leaks from the parent repo; the budget cap applies under a subscription.

## Build tasks
| # | Task | Owner | Done when |
|---|---|---|---|
| 1 | Fixture, runner, `--smoke` | Neo | smoke passes |
| 2 | Hidden tests, grader, offline tests | Trin (rule), Neo (code) | `bobp make test` green with no LLM: reference solution passes; stub, skipped persona, quoted verdict and canary each fail |
| 3 | `test-sprint` target, SDLC note | Tank | `bobp make help` lists it |

## Open decisions (recommendation)
1. 7 of 10 personas, one phase: **accept**. Full team means adding sprint close (Tank, Oracle, Smith UAT, launch), at more time and cost.
2. Quality grading of documents (Jev): **later**; this version grades working output and process only.
3. Claude only, Sonnet for conductor and subagents: **yes**.
4. Unattended shell and edits, confined as above: **yes**, after Switch's review.
