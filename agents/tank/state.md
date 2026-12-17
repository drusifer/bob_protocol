# Agent State

## Context
- 2026-12-17 (`bobp 0.6.0` release — owner-authorized):
  - Bumped `bobp/__init__.py` `__version__` from `0.5.3` → `0.6.0`, ran `uv run bobp update .` (`agents/.bobp-inventory` updated to `0.6.0`), and updated `docs/SDLC.md` §7/footer for `0.6.0`.
  - Preflight release gates all green: `bobp diff .` (0 drift), `bobp make security-scan` (0 leaks, 0 advisories), `bobp make lint` (all Mermaid blocks PASS), `bobp make build` (`bobp-0.6.0.tar.gz` and `bobp-0.6.0-py3-none-any.whl`).
  - Proceeding to commit, push `origin main`, and run `uv run bobp make release` (test + tag `v0.6.0` + GitHub Release triggering `.github/workflows/release.yml`).
- 2026-12-17 (`*devops sdlc` per Oracle grooming handoff):
  - Updated `docs/SDLC.md` §5, §7, §9, and footer for the `/pack` → `/clear` → `/unpack` rename (34 skills including `bob-init`, `pack`, and `unpack`; `init`, `loops`, `prep-clear`, `resume` retired and cleaned up by `bobp update`), Claude Code `PreCompact` (`bobp block-compact`) + `Stop` (`bobp block-compact --on-stop`) hook merge (removing stale `env.DISABLE_AUTO_COMPACT`, `64 KiB` bounded non-blocking stdin JSON read, `0700` per-UID temp dir with `O_NOFOLLOW` one-shot `session_id` marker, and `stop_hook_active` loop guard emitting `{"decision": "block", "reason": "..."}` with exit `0`), `bobp chat` Drop-and-Drain leader election (`agents/.chat-inbox/` + non-blocking `fcntl.flock(LOCK_EX | LOCK_NB)` on `agents/CHAT.md`), and the opt-in live Claude Code E2E test (`BOBP_LIVE_CLAUDE_COMPACT=1 uv run bobp make test-q ARGS="-k claude_compact_live -v"`, `tests/test_claude_compact_live.py`, verified 2026-12-17 on `claude 2.1.341`).
  - Left `bobp/__init__.py` untouched (`0.5.3`, no commit/push/release).
- 2026-12-16 (Sprint 7 Stage 3 Closeout — Task C.1, `*devops sdlc-check`):
  - Updated `docs/SDLC.md` §7, §9, and `Last verified` footer for Sprint 7: 34 packaged skills under `.agents/skills/` (including `resume`), non-destructive project-local harness hook/settings merge (`.claude/settings.json`, `.gemini/settings.json`, `.codex/hooks.json`, excluded from `agents/.bobp-inventory`), `bobp block-compact` (zero stdin/FS I/O, exit `2` on block, skips `_version_check`), and `.gitignore` un-ignore rules covering managed harness hook configs alongside generated subagents.
  - Clean-environment rebuild & conformance check all green:
    - `uv run bobp make distclean` (expected `FileNotFoundError` on `build/build.out` after cleaning `build/`, `dist/`, `.venv/`)
    - `uv sync --python 3.15 --locked --extra dev` (exit 0, 23 packages synced)
    - `uv run bobp make test` (exit 0: `403 passed, 2 skipped, 435 subtests passed in 27.60s`)
    - `uv run bobp make lint` (exit 0: all Mermaid blocks passed)
    - `uv run bobp make security-scan` (exit 0: gitleaks, pip-audit, npm audit all passed, 0 accepted advisories)
    - `uv run bobp make build` (exit 0: built `bobp-0.5.3.tar.gz` and `bobp-0.5.3-py3-none-any.whl`)
    - `uv run bobp diff .` (exit 0: zero drift)
  - Conformance verified: `pyproject.toml`/`uv.lock` unchanged (pure stdlib), Make targets match §3, `.gitignore` covers `.venv/`, `node_modules/`, `build/`, `dist/`, and un-ignores `.claude/settings.json`; `.github/workflows/release.yml` matches §8; `bobp/__init__.py` untouched (`0.5.3`, no bump/commit/push per §6/§7).
- Previous release history: `0.5.3` tagged `v0.5.3` at `b2168453ba8396f6a24b720e132ec73dab937d33` and published as GitHub Release (2026-12-10); `0.5.1` (2026-12-02) and `0.5.2` (2026-12-07) published to PyPI via trusted publishing.
- Toolchain & gates: uv + Python 3.15 dev (`pyproject.toml` `>=3.10,<4`, `uv.lock`); `Makefile` targets (`install`, `install-evals`, `system-install`, `test`, `test-q`, `lint`, `lint-mermaid`, `build`, `clean`, `distclean`, `help`, `deploy-forgejo`, `install-hooks`, `security-scan*`, `release`). Only `.github/workflows/release.yml` runs on GitHub Releases (OIDC trusted publishing to PyPI `pypi` env, actions pinned to commit SHAs).

## Current Task
**Status:** `bobp 0.6.0` preflight gates passed; committing, pushing `main`, and running `uv run bobp make release`.

## Next Steps
1. Approve the `pypi` environment deployment in GitHub Actions (`.github/workflows/release.yml`) once `v0.6.0` release workflow triggers.
2. Verify `pip install bobp==0.6.0` after PyPI publication.
