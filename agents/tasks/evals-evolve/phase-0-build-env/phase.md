# Phase 0: Build Environment & SDLC Mechanism Gate

**Goal**: Align `docs/SDLC.md`, `Makefile`, `pyproject.toml`, and `MANIFEST.in` with the `uvx` linter mechanism, `OQ-6` Option B packaging, and ephemeral-workspace `security-scan` rules before implementation begins.

## Acceptance criteria

- `docs/SDLC.md` documents the `uvx` Mechanism (7 tools / 8 invocations, `OQ-1` pin/`--offline` note, `unavailable` behavior), `score.json` `schema_version: 2`, `workspace_Makefile.in` P4 `security-scan` (`gitleaks --no-git` scoped strictly to ephemeral git-less workspaces vs git-aware repo `Makefile`), `permissions.deny` defense-in-depth note (`OQ-5`), and `trace_rules.json` sync rule (`ARCH_EVALS_EVOLVE.md` §7, Switch Check #10).
- `Makefile` `eval-setup` and `help` describe `uvx`, `make`, `gitleaks`, and new `bobp eval` flags without adding any eval extra or changing `bobp make test` offline behavior.
- `pyproject.toml` and `MANIFEST.in` expand `eval/tasks/**/*` while excluding `eval_suites/` under `OQ-6` Option B default; core deps stay `Jinja2>=3.1` only and dev deps stay `pytest`, `build` only.

## Constraints

- Tank edits build/SDLC/manifest files only — Python module edits (`bobp/tools/_tools.py`) stay with Neo in Phase 1.
- Keep repo `Makefile` `security-scan-secrets` git-aware (no `--no-git`).
- No test suites or package builds required during planning; confirm `uv run bobp make help` passes after `Makefile` edits.

## Dependencies

- Design gates cleared: Smith Gate 1 & Gate 2 `APPROVE`, Switch Gate 2b `No blocking findings`.
- Owner confirmations pending for `OQ-1`, `OQ-5`, `OQ-6` (defaulting to Switch recommendations until overridden).
