- [x] **ECLI-3.2:** Run `uv run bobp make security-scan` and review `bobp/eval/workspace.py` to confirm `shell=False` on all subprocess calls, validated workspace/output paths under `build/`, zero API-key storage or logging, and `bobp/eval/checks.py` left intact.
  (*Owner: Switch | Level: L2 | Trace: ARCH_EVAL_CLI.md; ECLI-1.1 | Verification: `uv run bobp make security-scan` passes and review report under `agents/switch/reviews/` records `No blocking findings` (or exact findings to fix)*)

```bobp-handoff
{"version": 2, "loop": "phase-3", "kind": "sec", "step": "2 - security scan & workspace review",
 "output": "Passing security-scan evidence and Switch review report under agents/switch/reviews/",
 "next": "User / conductor closeout decision"}
```

## Result
`security gate (phase 3): No blocking findings` (`0 Critical/High/Medium`; `gitleaks` 311 commits / 0 leaks; `pip-audit` high PASS across `--extra dev` only, 0 `evals`/`inspect-ai`; `gitleaks dir bobp/eval/` 0 leaks; `workspace.py` `shell=False` + raw-path `validate_path_chain` + zero API keys + `checks.py` intact; non-blocking Low/Info notes in `agents/switch/reviews/2026-12-20-eval-cli.md`).
