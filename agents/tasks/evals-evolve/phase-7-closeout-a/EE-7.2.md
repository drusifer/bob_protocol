- [x] **EE-7.2:** Execute `*ora groom`: record `ADR-EE-1`..`7` in `docs/DECISIONS.md` (marking superseded statuses on `ADR-ECLI-*`), update `bobp/templates/agents/docs/PERSONA_EVALUATION.md` (sync via `uv run bobp update .` + `uv run bobp diff .`), update `agents/PROJECT.md` and `docs/sprints/USER_STORIES_EVALS_EVOLVE.md` (`G2-P8` cosmetic `Status:` line & `:154` `WHAT+HOW eligible`), document CLI guide (`--control`, rule-table schema, `uvx` pinning/offline, exit codes `0`/`1`/`2`, live preflight checks, Codex/Gemini limits, honest `permissions.deny` defense-in-depth note), and report `DECISION`/`SDLC` rubric verdicts.
  (*Owner: Oracle | Level: L2 | Trace: STORY-EE-6 AC 4; ADR-EE-1..7; G2-P8; sprint-close Step 7 | Verification: `ADR-EE-1`..`7` indexed, `uv run bobp diff .` clean, zero `RUBRIC-` blocks in live docs, and `DECISION`/`SDLC` rubric lines posted*)

```bobp-handoff
{"version": 2, "loop": "phase-7", "kind": "doc", "step": "2 - doc grooming & ADR recording",
 "output": "Updated docs/DECISIONS.md, PERSONA_EVALUATION.md (synced), agents/PROJECT.md, CLI guide, and rubric verdicts",
 "next": "EE-7.3 (Smith)"}
```

## Result
PASS — `ADR-EE-1`..`7` recorded in `docs/DECISIONS.md` (`ADR-ECLI-*` updated), CLI guide synced in `agents/docs/PERSONA_EVALUATION.md` (`diff` exit `0`), `PROJECT.md`/`ARCH`/`USER_STORIES` updated, `0` `RUBRIC-` hits, `bobp make lint` 96/96 & `ARCH` 2/2 PASS. `DECISION`/`SDLC`/Grooming Gate all `PASS`. Report: `agents/oracle/EE-7.2-groom.md`.
