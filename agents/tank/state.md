# Agent State

## Context
- 2026-12-02 (`*devops deploy` `0.5.1`, user-authorized):
  - Pre-release gates confirmed green: Switch `bobp make security-scan` PASS (0 vulnerabilities, 0 accepted risks after `promptfoo@0.126.0` + npm overrides), Trin `bobp make test` PASS (`363 passed, 2 skipped`, 407 subtests) + `bobp make lint` PASS (`21/21` Mermaid blocks across 8 files) + `uv run bobp diff .` clean.
  - Bumped `bobp/__init__.py` `__version__` from `0.5.0` → `0.5.1`, updated `docs/SDLC.md` §7 and footer for `0.5.1`, ran `uv run bobp update .` (`agents/.bobp-inventory` updated to `version: 0.5.1`), verified `uv run bobp diff .` clean and `uv run bobp update . --dry-run` no changes.
  - Built release artifacts via `bobp make build`: exit 0, produced `dist/bobp-0.5.1.tar.gz` (395K) and `dist/bobp-0.5.1-py3-none-any.whl` (408K).
  - Committed and pushed to `origin/main` (gitleaks pre-commit hook clean on both commits):
    - `67ec4fe`: `docs: address Oracle grooming findings and upgrade promptfoo to 0.126.0` (43 files)
    - `2896be5`: `chore(release): bump bobp to 0.5.1` (5 files: `bobp/__init__.py`, `agents/.bobp-inventory`, `docs/SDLC.md`, `agents/CHAT.md`, `agents/tank/state.md`)
  - Ran `bobp make release` (exit 0): full test suite `363 passed, 2 skipped, 407 subtests passed in 24.17s`; created and pushed annotated tag `v0.5.1` (`2896be5`); created GitHub Release `bobp 0.5.1` at `https://github.com/drusifer/bob_protocol/releases/tag/v0.5.1`.
  - Verified Actions workflow `release.yml` run `46994362701` (`https://github.com/drusifer/bob_protocol/actions/runs/46994362701`): `build` job (`143869612723`) completed `success`; `publish` job (`143869744498`) is `waiting` for reviewer approval in GitHub's `pypi` environment.
- Toolchain & gates: uv + Python 3.15 dev (`pyproject.toml` `>=3.10,<4`, `uv.lock`); `Makefile` targets (`install`, `install-evals`, `system-install`, `test`, `test-q`, `lint`, `lint-mermaid`, `build`, `clean`, `distclean`, `help`, `deploy-forgejo`, `install-hooks`, `security-scan*`, `release`). No CI workflow (`8cca6dd`); only `.github/workflows/release.yml` runs on GitHub Releases (OIDC trusted publishing to PyPI `pypi` env, actions pinned to commit SHAs).
- Ownership: Tank owns `docs/SDLC.md`, build tooling, CI/release pipelines, and eval runner; Trin owns gate assertions/sign-off; Switch owns security scans/audits; Morpheus owns architecture; Bob owns personas.

## Current Task
**Status:** `*devops deploy` for `bobp 0.5.1` complete (2026-12-02). Tag `v0.5.1` and GitHub Release published; GitHub Actions `build` job succeeded and `publish` job awaits owner approval in the `pypi` environment.

## Next Steps
1. Owner approves pending `publish` deployment in GitHub's `pypi` environment (`https://github.com/drusifer/bob_protocol/actions/runs/46994362701`) to publish `bobp 0.5.1` to PyPI via trusted publishing.
2. After PyPI publish completes, run live install smoke verification (`pip install bobp==0.5.1` / `bobp --version`) via `@Trin *qa` if desired.
