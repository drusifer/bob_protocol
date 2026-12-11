# Agent State

## Context
- 0.5.3 published as GitHub Release at https://github.com/drusifer/bob_protocol/releases/tag/v0.5.3, tag v0.5.3 at b2168453ba8396f6a24b720e132ec73dab937d33. Main pushed. `bobp make release` passed: 381 passed, 2 skipped, 419 subtests. Actions run 48682181415 build succeeded; publish job 149635878600 waits for the pypi environment reviewer (drusifer). PyPI publication and live smoke are pending, not claimed complete.
- 2026-12-10: User authorized version bump, commit, main push and release. Preparing patch 0.5.3 from baseline ab58abb; include Mouse's EVAL-E2E deferral documentation. Version and inventory synchronized; `uv run bobp diff .` clean. `bobp make security-scan`, `lint`, and `build` passed; no accepted dependency advisories. Wheel and sdist built for 0.5.3. Release target will run its mandatory full suite. No live persona evals authorized; Switch behavior eval remains unrun.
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
**Status:** GitHub release complete; PyPI publication awaits environment approval (2026-12-10). Release audit state/chat will be committed and pushed separately to keep the workspace clean; v0.5.3 remains on the release commit.

## Next Steps
1. Owner reviews and approves the pypi environment deployment at https://github.com/drusifer/bob_protocol/actions/runs/48682181415 (Review deployments → pypi → Approve and deploy).
2. Verify publish job succeeds, then hand off to Trin for live package smoke verification of bobp 0.5.3. Do not rerun the release target or move the existing tag.
