- [x] **IEVAL-2.1:** Execute `*lead review phase-1`: inspect `bobp/eval/` dependency DAG (zero cycles, lazy `inspect_ai` boundary), simplicity and LOC budget (~550 LOC), helper reuse (`bobp/tools/_common.py`, `_tools.py`; no duplicated `safe_*`), complete deletion of 7 `persona_eval*.py` modules, `persona_eval_assets/`, 9 obsolete benchmark tests, and stale `cli.py`/`doctor.py`/`_tools.py` refs, plus quality of `tests/test_eval_*.py`. Record review verdict under `agents/morpheus/`.
  (*Owner: Morpheus | Level: L2 | Trace: ADR-IEVAL-1..6; ARCH §3–§4 | Verification: `agents/morpheus/` review report records `PASS`/`APPROVE` or specific findings across DAG, reuse, deletion completeness, and tests*)

```bobp-handoff
{"version": 2, "loop": "phase-2", "kind": "sprint", "step": "1 - code & architecture review",
 "output": "agents/morpheus/ review verdict on bobp/eval/ DAG, simplicity, helper reuse, deletions, and tests",
 "next": "IEVAL-2.2 (Tank)"}
```

## Result
APPROVE — Morpheus (`LOOP_IMPL: TFIRST=A VERIF=A MODUL=A REGRESS=A BUDGET=A`).
