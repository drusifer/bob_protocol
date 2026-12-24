- [x] **IEVAL-3.1:** Execute `*ora groom`: record `ADR-IEVAL-1`..`6` from `docs/sprints/ARCH_INSPECT_EVAL.md` in project decision records and update/retire stale Promptfoo/`persona-eval` references in `docs/BENCHMARK.md` and `bobp/templates/agents/docs/PERSONA_EVALUATION.md` (syncing via `uv run bobp update .` + `uv run bobp diff .` if packaged templates change). Keep scope tight: note any stale `judge`/`prompt` packaged skill template references as a follow-up flag for Bob rather than rewriting skills in closeout.
  (*Owner: Oracle | Level: L1 | Trace: ADR-IEVAL-1..6; USER_STORIES Open Question #2 | Verification: `ADR-IEVAL-1`..`6` indexed, `docs/BENCHMARK.md` & `PERSONA_EVALUATION.md` updated with no stale Promptfoo instructions, `uv run bobp diff .` clean if synced*)

```bobp-handoff
{"version": 2, "loop": "phase-3", "kind": "sprint", "step": "1 - doc grooming & ADRs",
 "output": "Recorded ADR-IEVAL-1..6, updated docs/BENCHMARK.md and PERSONA_EVALUATION.md, and optional follow-up list for Bob",
 "next": "IEVAL-3.2 (Smith)"}
```

## Result
PASS — Oracle updated `docs/DECISIONS.md`, `docs/BENCHMARK.md` banner, `docs/LESSONS.md`, and stale-ref list.
