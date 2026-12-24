- [x] **ECLI-2.1:** Update `bobp/templates/agents/docs/PERSONA_EVALUATION.md` and `bobp/templates/agents/skills/{judge,prompt,qa}/SKILL.md.txt` to remove `inspect-ai`, `inspect view`, and `bobp[evals]` references and document `setup|prepare|run|score|report` with real subscription CLI harnesses and `build/eval` workspaces; sync installed mirrors via `uv run bobp update .` and verify clean parity with `uv run bobp diff .`.
  (*Owner: Bob | Level: L1 | Trace: ARCH_EVAL_CLI.md; ECLI-1.1 | Verification: `uv run bobp diff .` exits `0` with zero drift and zero stale `inspect-ai`/`inspect view`/`bobp[evals]` hits in the updated templates*)

```bobp-handoff
{"version": 2, "loop": "phase-2", "kind": "sprint", "step": "1 - template & skill mirror sync",
 "output": "Updated eval docs/skills in bobp/templates/, synced mirrors via uv run bobp update ., clean uv run bobp diff .",
 "next": "ECLI-3.1 (Trin) and ECLI-3.2 (Switch)"}
```

## Result
PASS — 4 templates updated, `uv run bobp update .` (0/4/0), `uv run bobp diff .` zero drift, zero stale `inspect-ai`/`inspect view`/`bobp[evals]` hits.
