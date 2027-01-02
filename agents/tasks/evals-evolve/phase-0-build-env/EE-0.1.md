- [x] **EE-0.1:** Execute `*devops sdlc`: update `docs/SDLC.md` (§§1–3, 5, 6, 7, 10) for the `uvx` linter Mechanism (7 tools / 8 invocations, `OQ-1` pin/`--offline` note, `unavailable` behavior), `score.json` v2, P4 `workspace_Makefile.in` `security-scan` (`gitleaks --no-git` strictly scoped to ephemeral git-less eval workspaces while repo `Makefile` stays git-aware), `permissions.deny` defense-in-depth note (`OQ-5`), and `trace_rules.json` sync rule. Update `Makefile` (`eval-setup`, `help`) for `uvx`/`make`/`gitleaks`/new flags, `pyproject.toml` `package-data` (`"eval/tasks/**/*"`, excluding hidden tests under `OQ-6` Option B default), and `MANIFEST.in` (`prune eval_suites`). Leave Python edits (`bobp/tools/_tools.py`) for Neo in `EE-1.1`.
  (*Owner: Tank | Level: L2 | Trace: ARCH_EVALS_EVOLVE.md §7; Switch Check #10; OQ-1/OQ-5/OQ-6 | Verification: `uv run bobp make help` exits `0`, `pyproject.toml` keeps `Jinja2>=3.1` + `pytest`/`build` only, repo `Makefile` `security-scan-secrets` has zero `--no-git`, and `docs/SDLC.md` covers all 5 §7 items*)

```bobp-handoff
{"version": 2, "loop": "phase-0", "kind": "devops", "step": "1 - SDLC & build-env update",
 "output": "Updated docs/SDLC.md, Makefile (eval-setup/help), pyproject.toml package-data, and MANIFEST.in",
 "next": "EE-1.1 (Neo)"}
```

## Result
PASS — `docs/SDLC.md` (§§1–7, 10 + footer), `Makefile` (`eval-setup`/`eval` help; `security-scan-secrets` git-aware), `pyproject.toml` (`eval/tasks/**/*`, `OQ-6` Option B), and `MANIFEST.in` (`prune eval_suites`) updated; `help`/`eval-setup` exit `0`, LF-only, `git diff --check` clean, zero dep/Python edits.
