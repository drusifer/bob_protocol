# Agent State

## Context
- 2026-12-02 (`*devops deploy` `0.5.1`, user-authorized):
  - Pre-release gates confirmed green: Switch `bobp make security-scan` PASS (0 vulnerabilities, 0 accepted risks after `promptfoo@0.126.0` + npm overrides), Trin `bobp make test` PASS (`363 passed, 2 skipped`, 407 subtests) + `bobp make lint` PASS (`21/21` Mermaid blocks across 8 files) + `uv run bobp diff .` clean.
  - Bumped `bobp/__init__.py` `__version__` from `0.5.0` → `0.5.1`, updated `docs/SDLC.md` §7 and footer for `0.5.1`, ran `uv run bobp update .` (`agents/.bobp-inventory` updated to `version: 0.5.1`), verified `uv run bobp diff .` clean and `uv run bobp update . --dry-run` no changes.
  - Built release artifacts via `bobp make build`: exit 0, produced `dist/bobp-0.5.1.tar.gz` (395K) and `dist/bobp-0.5.1-py3-none-any.whl` (408K).
- 2026-12-02 (`*devops sdlc`, pre-`0.5.1`): Updated `docs/SDLC.md` against current `main` based on Oracle's doc-grooming findings (§3 secret scanning/eval targets, §7 release history & verified asset counts: 34 skills, 30 persona subagents, 11 eval suites, §9 consolidated Sprint 3/6 live eval evidence, footer).
- Toolchain & gates: uv + Python 3.15 dev (`pyproject.toml` `>=3.10,<4`, `uv.lock`); `Makefile` targets (`install`, `install-evals`, `system-install`, `test`, `test-q`, `lint`, `lint-mermaid`, `build`, `clean`, `distclean`, `help`, `deploy-forgejo`, `install-hooks`, `security-scan*`, `release`). No CI workflow (`8cca6dd`); only `.github/workflows/release.yml` runs on GitHub Releases (OIDC trusted publishing to PyPI `pypi` env, actions pinned to commit SHAs).
- Ownership: Tank owns `docs/SDLC.md`, build tooling, CI/release pipelines, and eval runner; Trin owns gate assertions/sign-off; Switch owns security scans/audits; Morpheus owns architecture; Bob owns personas.

## Current Task
**Status:** Executing `*devops deploy` for `bobp 0.5.1` (2026-12-02). Version bumped, `agents/.bobp-inventory` synced, `dist/bobp-0.5.1.{tar.gz,whl}` built cleanly. Ready to commit, push to `origin/main`, and run `bobp make release` for tag `v0.5.1` + GitHub Release.

## Next Steps
1. Commit workspace in two Conventional Commits (`docs: ...` and `chore(release): bump bobp to 0.5.1`) and push `origin/main`.
2. Run `bobp make release` to run `test`, create/push annotated tag `v0.5.1`, and publish GitHub Release `v0.5.1`.
3. Verify GitHub Release (`gh release view v0.5.1`) and Actions workflow (`gh run list --workflow release.yml`), update `agents/tank/state.md` with release SHAs/URLs/status, and post exit-gate handoff to `agents/CHAT.md`.
