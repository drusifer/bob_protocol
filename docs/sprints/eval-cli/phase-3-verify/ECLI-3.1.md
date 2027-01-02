- [x] **ECLI-3.1:** Run full `uv run bobp make test`, `uv run bobp make build` (verifying wheel/sdist exclude legacy modules, `tests/` from wheel, and `inspect-ai`), and execute a live offline smoke of `bobp eval` `setup`, `prepare`, `run --dry-run`, `score`, and `report` under `build/`.
  (*Owner: Trin | Level: L2 | Trace: ARCH_EVAL_CLI.md; ECLI-1.1, ECLI-2.1, ECLI-2.2 | Verification: `uv run bobp make test` and `uv run bobp make build` pass, wheel contains zero `inspect-ai`/legacy files, and all 5 CLI smoke subcommands behave per contract*)

```bobp-handoff
{"version": 2, "loop": "phase-3", "kind": "qa", "step": "1 - QA test, build & offline smoke",
 "output": "Passing test/build verification and offline CLI smoke report under agents/trin/",
 "next": "ECLI-3.2 (Switch)"}
```

## Result
PASS (`D1` closed) — `24p/37sub/0skip` (`1.61s`); live relative-path `prepare`/`codex --dry-run`/`score`/`report` exit `0` (no nested `ws/build/`); wheel `148` & sdist `246` byte-match fixed `workspace.py` (`0` forbidden/legacy); full suite `526p/12skip/504sub` (`32.66s`), `bobp diff .` clean. Report: `agents/trin/ECLI-3.1-uat.md`.
