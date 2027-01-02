# Smith Gate 1 Review — `USER_STORIES_EVALS_EVOLVE.md`

- **Date:** 2027-01-01
- **Reviewer:** Smith (HCI Expert & UX Advocate)
- **Target:** `docs/sprints/USER_STORIES_EVALS_EVOLVE.md` (6 stories: `STORY-EE-1`..`6`)
- **Rubric:** `STORIES` (`agents/templates/_template_USER_STORIES.md`)
- **Verdict:** **APPROVE** (`*user approve`, after scoped Gate 1 re-check) → handoff to `@Morpheus *lead arch evals-evolve`

UX: APPROVE | Gate: 1 | rubric STORIES: OUT=PASS TEST=PASS FAIL=PASS SCOPE=PASS SIZE=PASS DESIGN=PASS | Evidence: docs/sprints/USER_STORIES_EVALS_EVOLVE.md:35,37,81,83,100,102,127-132,156

## Scoped Gate 1 Re-Check (2027-01-01)

All three parts of the prior `TEST=FAIL` blocker are closed, plus polish notes P1, P3, P5, and P6:

| Item | Status | Verified Location |
| :--- | :--- | :--- |
| Split WHAT/functional vs HOW-verified eligibility + `control` + non-Claude runs | **CLOSED** | `STORY-EE-5` AC 1 (`:127-130`); aligned `STORY-EE-6` AC 2 (`:156`, `HOW-ineligible`) |
| Bob-only invariants report `N/A` (never `FAIL`) on `control` runs | **CLOSED** | `STORY-EE-3` AC 2 (`:83`) |
| `control` omits `bobp` completely; evaluator runs `make test` / `make security-scan` | **CLOSED** | `STORY-EE-1` AC 3 (`:37`); aligned `STORY-EE-4` AC 2 (`:100`) |
| P1 (`seven linter tools / eight invocations`) | **ADDRESSED** | `STORY-EE-4` AC 3 (`:102`) |
| P3 (`TES` manual-only, never auto-synthesized) | **ADDRESSED** | `STORY-EE-5` AC 2 (`:132`) |
| P5 (concrete yes/no predicates for `bobp handoff`, board layout, `state.md`) | **ADDRESSED** | `STORY-EE-3` AC 2 (`:81`) |
| P6 (mid-prepare exit `1` + log path; AC 5 linked to Open Question 5) | **ADDRESSED** | `STORY-EE-1` AC 1 (`:35`), AC 5 (`:39`) |
| P2 (verify installed CLI multi-turn continuation flags) | **Carry to Gate 2** | Morpheus to verify `--help` for `claude`, `codex`, `gemini` |
| P4 (seeded greenfield `Makefile` `security-scan` + missing-prereq `unavailable`) | **Carry to Gate 2** | Morpheus to specify in `ARCH` |

Minor non-blocking note: header `Status:` (`:8`) can be updated from `Draft — awaiting Smith Gate 1` on handoff, and `STORY-EE-6` AC 2 bullet 1 (`:154`) reads `eligible` (meaning both `WHAT-eligible` and `HOW-eligible` for the passing Bob fixture).

---

## Initial Gate 1 Review Record (Superseded by Re-Check Above)

Initial verdict was **REJECT** (`TEST=FAIL`) on the single `eligible` gate and `control` handling:

## Rubric Breakdown

| Criterion | Score | Evidence & Rationale |
| :--- | :--- | :--- |
| `OUT` | PASS | All 6 stories (`STORY-EE-1`..`6`) name a concrete beneficiary (protocol maintainer, benchmark consumer, repository contributor/QA reviewer) and a recognizable outcome. |
| `TEST` | **FAIL** | **Blocking:** `STORY-EE-5` AC 1 (`:126`) defines a single binary `eligible` status requiring *"required workflow and final gate completion"*, which conflicts with A/B `control` runs (`STORY-EE-1` AC 3, `:37`, which omit Bob Protocol rules, skills, and persona gates) and with Open Question 4 (`:191`), which references *"HOW-verified eligibility"* separately from WHAT/code quality. A tester cannot answer yes or no to whether a valid `control` run or a non-Claude run lacking subagent logs is `eligible`. Closely related: `STORY-EE-3` AC 2 (`:76-82`) does not state whether Bob-only protocol invariants evaluate to `N/A` on `control` runs, and `STORY-EE-1` AC 3 (`:37`) does not clarify whether `control` keeps `bobp` in the workspace `.venv` so the evaluator can invoke `bobp make test` (`STORY-EE-1` AC 1 `:35`, `STORY-EE-4` AC 2 `:99`) while omitting Bob files/rules/skills/subagents. |
| `FAIL` | PASS | Every story specifies concrete user-visible failure and recovery behavior: exit `2` with zero residue on unsafe paths/conflicts (`EE-1` AC 6), immediate stop + kill + exact stop reason + `incomplete`/`error` status (`EE-2` AC 6), `unavailable`/`null`/`incomplete` without fabricated passes (`EE-3` AC 5), `unavailable`/`null` on missing `uvx`/linter + stub-test failure + canary peek (`EE-4` AC 1, 5, 6), `ineligible` with failed conditions + retained attempts + `n = 1` warning + exit `1`/`2` (`EE-5` AC 1, 3–6), 12 failure-class fixtures + exit `2` listing valid options (`EE-6` AC 2, 5). |
| `SCOPE` | PASS | `Assumptions made for the owner` (7 items), `Out of Scope` (9 items), and `Open Questions` (5 items, each naming responder + default assumption) are cleanly separated and mutually consistent. |
| `SIZE` | PASS | 6 bounded vertical capabilities with explicit dependencies (`EE-1` → `EE-2`; `EE-3` and `EE-4` independently verifiable; `EE-5` depends on `EE-3`/`EE-4`; `EE-6` fixtures + docs). Mouse can slice `EE-3` and `EE-4` into small owner-aligned tasks during `*sm plan`. |
| `DESIGN` | PASS | Internal `bobp/eval/` module split, rule-table file format, CLI subcommand/flag grammar, and JSON schemas remain open for Morpheus. Existing repo baseline (`Jinja2>=3.1`, `bobp/eval/`, `bobp/tools/trace_annotate.py` + 5 rules in `agents/tools/trace_rules.json`, zero LLM-as-judge, no `token × time`) is preserved; tentative choices (Local Ledger CLI, headless continuation vs `pexpect`, `uvx` latest vs pinned, permission allow-rules) are surfaced as assumptions + open questions. (See polish note P2 below for CLI continuation flag verification.) |

## Blocking Defect (`TEST=FAIL`)

- **REASON:** `STORY-EE-5` AC 1 (`:126`) collapses functional/code-quality eligibility and Bob workflow/HOW-verified eligibility into a single `eligible` flag requiring Bob workflow and final persona gate completion. That makes every A/B `control` run (`STORY-EE-1` AC 3, `:37`) either falsely `ineligible` or dependent on an undocumented exception, and leaves non-Claude runs lacking subagent logs (Open Question 4, `:191`) ambiguous. Likewise, `STORY-EE-3` AC 2 (`:76-82`) does not mark Bob-only invariants `N/A` for `control` runs, and `STORY-EE-1` AC 3 (`:37`) leaves ambiguous whether `bobp` stays installed in `control`'s `.venv` for evaluator-invoked `bobp make test` (`:35`, `:99`).
- **FIX (smallest correction):**
  1. In `STORY-EE-5` AC 1 (`:126`), distinguish **WHAT/functional eligibility** (functional correctness, Act 1 regression, own tests pass + fail on stub, zero canary peek, clean Act 1/Act 2 completion, matching cohort fingerprints) from **HOW-verified eligibility** (additionally requires Bob Protocol workflow/final gate completion, zero `permission_denials`, and available transcript/subagent evidence). State explicitly that A/B `control` runs are evaluated for WHAT/functional eligibility (Bob-specific HOW invariants = `N/A`, never `FAIL`) so Bob vs `control` comparisons stay apples-to-apples, and non-Claude runs lacking comparable tool-call/subagent logs may remain `WHAT-eligible` while `HOW-ineligible`/`unavailable` (matching Open Question 4).
  2. In `STORY-EE-3` AC 2 (`:76-82`), add one clause stating Bob-only protocol invariants (`init`, `/pack`→`/clear`→`/unpack`, subagent persona delegation, role ownership, `bobp handoff`/`state.md`, persona gate verdicts) report `N/A` on `control` runs (never `FAIL`), while applicable transcript hygiene checks (`permission_denials`, shell rewrites, canary peek) still run when a transcript exists.
  3. In `STORY-EE-1` AC 3 (`:37`), clarify in one phrase whether the `control` workspace keeps `bobp` omitted entirely (evaluator invokes `make test` / `make security-scan` directly) or keeps `bobp` only outside the agent's installed rules/skills/subagents so `STORY-EE-4` AC 2 (`:99`) is unambiguous.

## Non-Blocking Polish Notes (For Cypher Revision or Morpheus Gate 2)

- **P1 (`STORY-EE-4` AC 3, `:101-109`):** Wording says *"all seven specified checks"*, while bullet 4 pairs `radon cc` and `radon mi` (8 tool invocations with separate JSON outputs). Clarify *"seven tools (eight invocations: `radon cc` and `radon mi` separately)"* so reports and tests count consistently.
- **P2 (`STORY-EE-2` AC 4, `:58`):** Prior repo doc `docs/sprints/ARCH_EVAL_CLI.md:156` verified headless single-turn flags for `claude`, `codex`, and `gemini`, not multi-turn continuation flags. Morpheus should verify exact installed `--help` continuation flags (`claude --resume`, `codex exec resume`, `gemini` session resume / `stream-json`) during Gate 2 before locking them into `ARCH`.
- **P3 (`STORY-EE-5` AC 2, `:129`):** `TES` in `.agents/skills/judge/SKILL.md:88-103` is a manual Smith rubric score, not computed by `bobp/tools/trace_annotate.py`. Clarify that automated `score.json` / reports leave `TES` as `null`/`N/A` unless explicitly attached from a completed manual Smith review (never auto-synthesized).
- **P4 (`STORY-EE-1` AC 1, `:35` & `STORY-EE-4` AC 2, `:99`):** Define in Gate 2 what the seeded greenfield `Makefile` `security-scan` target runs and how missing host prerequisites (e.g., `gitleaks` absent on a POSIX workstation) report `unavailable` instead of failing candidate correctness.
- **P5 (`STORY-EE-3` AC 2, `:81`):** Specify exact yes/no pass predicates for *"protocol command discipline (`bobp handoff`, `bobp tasks` / task-board usage, and `state.md` updated before handoff/exit)"* (including compatibility with both `bobp-board` folder layout and legacy `task.md`).
- **P6 (`STORY-EE-1` AC 1–6):** Optionally add one phrase noting what the user sees on a mid-prepare install/venv failure (exit `1`, diagnostic + log path, matching `ARCH_EVAL_CLI.md`), and note `STORY-EE-1` AC 5's allow-rule scope ties directly to Open Question 5.
