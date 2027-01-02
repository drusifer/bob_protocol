- [x] **ECLI-2.2:** Update `agents/PROJECT.md` to reflect the zero-extra CLI harness runner (removing `inspect-ai`/`bobp[evals]` claims) and record `ADR-ECLI-1..4` in `docs/DECISIONS.md`, marking superseded `ADR-IEVAL-1..6` decisions explicitly without deleting historical records.
  (*Owner: Oracle | Level: L1 | Trace: ARCH_EVAL_CLI.md; ECLI-0.1, ECLI-0.2, ECLI-1.1 | Verification: `agents/PROJECT.md` matches `pyproject.toml`/`Makefile`/`docs/SDLC.md` and `docs/DECISIONS.md` records `ADR-ECLI-1..4` with supersession links*)

```bobp-handoff
{"version": 2, "loop": "phase-2", "kind": "doc", "step": "2 - ADR & project facts update",
 "output": "Updated agents/PROJECT.md and docs/DECISIONS.md (ADR-ECLI-1..4)",
 "next": "ECLI-3.1 (Trin) and ECLI-3.2 (Switch)"}
```

## Result
PASS — `agents/PROJECT.md` updated to zero-extra CLI harness runner, `docs/DECISIONS.md` records `ADR-ECLI-1..4` with `ADR-IEVAL-1..6` statuses updated, 0 `RUBRIC-` hits, LF clean.
