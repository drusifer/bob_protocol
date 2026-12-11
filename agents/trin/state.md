# Agent State

## Context
- 2026-12-10 `*qa review docs/sprints/PLAN_SPRINT_EVAL.md`: checks and pass rule finalized in the plan (6 checks, hidden cases, ERROR/FAIL/FLAKY rule). Key points: hidden expectations stay in the parent grader, agent code runs only in bwrap, verdict is read from Switch's own transcript message, 7 of 10 personas run, Switch design gate added (mandatory in sprint skill). Hidden-case rows checked with a throwaway model (nothing saved). No code, live run or install. Open: user decisions in the plan; Switch review of settings before first live run.
- 2026-12-10 `*qa verify` of Neo's uncommitted .gitignore fix (`_subagent_layout.fix_gitignore`): **FAIL, one defect**. Real-CLI checks pass over `.claude`, `.claude/`, `.claude/**`, `.claude/agents/` (30 agents visible, settings.local.json ignored, second run no-op, dry-run writes nothing, symlink untouched, repo .gitignore unchanged). Defect: the appended `.claude/*` hides previously visible `.claude` files (settings.json, commands, skills) when only `.claude/agents/` was ignored, and overrides earlier `!` re-includes. Suite not rerun (Neo: 380 passed, 2 skipped).
- 2026-12-02 (post-`promptfoo@0.126.0` + npm overrides + `tests/test_persona_eval.py` fix, pre-`bobp 0.5.1` release):
  - **QA Verdict: PASS** (Switch's `security-scan` gate is now clear with 0 vulns / 0 accepted risks, and Neo's fix in `tests/test_persona_eval.py:432-434` passes).
  - `bobp make test` (exit 0): **363 passed, 0 failed, 2 skipped, 407 subtests passed** in 24.81s (`uv run --python 3.15 --locked --extra dev pytest --basetemp=build/pytest tests/ -q`).
  - `bobp make lint` (exit 0): **21/21 Mermaid blocks PASS** across 8 diagram files (`CHAT_FULL`, `CHAT_SPRINT_1`..`6`, `agents/CHAT.diagram.md`), 0 failed.
  - `uv run bobp diff .` (exit 0): clean, zero mirror drift between packaged `bobp/templates/` and installed dogfooding copies.
  - Note: Earlier pre-0.5.1 run (prior to Switch's `promptfoo@0.126.0` upgrade & Neo's test fix) also passed 363/0/2 (407 subtests) in 24.55s; live paid `bobp persona-eval` runs remain gated on explicit owner approval per `docs/SDLC.md` §5.
- 2026-11-28 (Sprint 6): Sprint 6 UAT 10/10 (`docs/sprints/UAT_PLAN_SPRINT6.md`). Earlier Bob persona-authoring and Morpheus `*advise` evals passed (`build/persona-eval/morpheus-design-advice-20261030T132734Z-run1.json`).

## Current Task
**Status:** Sprint-eval plan QA review complete (2026-12-10), 100%; awaiting the user's four open decisions. (0.5.1 release is done; repo history shows 0.5.2.)

## Next Steps
1. After the user approves: `@Neo *swe impl` plan task 1 (fixture, runner, `--smoke`), then task 2 with Trin owning the pass rule.
2. Calibrate checks 5 and 6 against the smoke transcript before the first full run.
3. Switch reviews permission settings and grader sandbox before any live run.
