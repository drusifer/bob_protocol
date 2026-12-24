- [x] **ECLI-0.2:** Write `docs/sprints/ARCH_EVAL_CLI.md` defining the KISS `build/eval` CLI harness architecture (`workspace.py`, `report.py`, `__init__.py`, unchanged `checks.py`, `setup|prepare|run|score|report`, `--dry-run`, argv `--cmd` stub hook, `ADR-ECLI-1..4`) and add a Superseded banner to `docs/sprints/ARCH_INSPECT_EVAL.md` while keeping historical content intact.
  (*Owner: Morpheus | Level: L2 | Trace: User decision 2026-12-20; ADR-ECLI-1..4 | Verification: `docs/sprints/ARCH_EVAL_CLI.md` exists with clean module DAG and ADR-ECLI-1..4, and `docs/sprints/ARCH_INSPECT_EVAL.md` carries a top Superseded banner*)

```bobp-handoff
{"version": 2, "loop": "phase-0", "kind": "sprint", "step": "2 - architecture pivot",
 "output": "docs/sprints/ARCH_EVAL_CLI.md and Superseded banner on docs/sprints/ARCH_INSPECT_EVAL.md",
 "next": "ECLI-1.1 (Neo)"}
```

## Result
PASS — Created `docs/sprints/ARCH_EVAL_CLI.md` (`ADR-ECLI-1..4`) and added Superseded banner to `docs/sprints/ARCH_INSPECT_EVAL.md`. Flagged 5 implementation risks (incl. relocating 5 `snapshot.py` helpers ~35 LOC for unchanged `checks.py`).
