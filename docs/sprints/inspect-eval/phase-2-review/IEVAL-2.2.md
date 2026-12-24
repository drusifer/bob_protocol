- [x] **IEVAL-2.2:** Execute `*devops sdlc-check`: verify `docs/SDLC.md`, `Makefile`, `pyproject.toml`, `MANIFEST.in`, and `uv.lock` match the delivered `bobp/eval/` architecture; inspect `uv run bobp make build` wheel and sdist contents (confirm `bobp/eval/` and `bobp/eval/tasks/interval_merge.json` present; zero `node_modules/`, zero Promptfoo manifest/lockfile, zero `persona_eval*`); and verify clean mirror parity via `uv run bobp diff .`. Record conformance summary under `agents/tank/`.
  (*Owner: Tank | Level: L1 | Trace: STORY-IEVAL-1 AC2,7; docs/SDLC.md §10 | Verification: `uv run bobp make build` archive inspection and `uv run bobp diff .` pass with zero drift, recorded under `agents/tank/`*)

```bobp-handoff
{"version": 2, "loop": "phase-2", "kind": "sprint", "step": "2 - SDLC & build conformance check",
 "output": "agents/tank/ SDLC conformance note confirming build archive contents, lockfile/Makefile alignment, and clean bobp diff",
 "next": "IEVAL-3.1 (Oracle)"}
```

## Result
PASS — Tank fixed `M8` (`uv sync --inexact --extra dev`), wheel 149 entries, `bobp diff .` clean, `14p/0skip/24sub`.
