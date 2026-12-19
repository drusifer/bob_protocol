# Project: bob_protocol

## What this is
`bobp` is the CLI front-end and packaged distribution for the Bob Protocol multi-persona AI development framework (Claude Code, OpenAI Codex, and Gemini CLI). This repository hosts the `bobp` Python package, its packaged templates/skills/subagents, and dogfoods the installed protocol directly.

## Stack and layout
- **Languages, runtimes, and platforms:** Python 3.15 development (`.python-version`, managed via `uv --managed-python` and `.venv/`; package requires `>=3.15,<4`, runtime deps `Jinja2>=3.1` and `typesafe-sdk>=0.7.5` for Jev rubric grading, dev deps `pytest` and `build`); runs on both Windows and Linux/macOS with UTF-8 + LF file writes (`Makefile` pins `SHELL` per OS — `cmd.exe` on Windows, `/bin/sh` on Linux/macOS — with explicit tool paths and `bobp make deps` bootstrap; `release` and `deploy-forgejo` are POSIX-only); Node.js `>=22.22.0` and npm for Promptfoo persona evaluation (`bobp/tools/persona_eval_assets/`) and dev-only Mermaid validation (`tools/mermaid_validate/`, auto-probing `/usr/bin`, `/usr/local/bin`, `/opt/homebrew/bin` on POSIX with no `PATH` lookup, and requiring explicit `MERMAID_NODE`/`MERMAID_NPM` full paths on Windows or when absent); security scans via `gitleaks`, `pip-audit` (via `uvx`), and `npm audit` through `tools/audit_gate.py`.
- **Entry points:** `bobp = "bobp.cli:main"` (`bobp/cli.py`); project `Makefile` (invoked through `bobp make <target>`).
- **Where things live:**
  - `bobp/` — Python CLI and tool modules (`bobp/tools/`, including stdlib `fcntl.flock` / `msvcrt.locking` Drop-and-Drain leader election in `bobp/tools/chat.py` with auto-cleaned `agents/.chat-inbox/`, safe non-cwd tool lookup in `bobp/tools/_tools.py`, and prerequisite checks/setup in `bobp/tools/doctor.py`)
  - `bobp/templates/` — Authoritative packaged sources for root rules (`bobp/templates/root/AGENTS.md.txt`, `CLAUDE.md.txt`, `GEMINI.md.txt`), skills (`bobp/templates/agents/skills/*/SKILL.md.txt`), personas (`bobp/templates/agents/<persona>/PERSONA.md`), `agents/docs/`, `agents/templates/`, and `agents/bob/HELP.md`
  - `.agents/skills/` (34 skills, including `bob-init`, `pack`, and `unpack`), `.claude/agents/`, `.codex/agents/`, `.gemini/agents/`, root `AGENTS.md` (full operating rules), root `CLAUDE.md` & `GEMINI.md` (`@AGENTS.md` import stubs), `agents/docs/`, `agents/templates/`, `agents/bob/HELP.md` — installed dogfooding copies synced by `uv run bobp update .`
  - `.claude/settings.json`, `.gemini/settings.json`, `.codex/hooks.json` — project-local compact-blocking hook configs merged non-destructively by `uv run bobp update .` (`PreCompact` + `Stop --on-stop` for Claude Code, `PreCompress` + `compressionThreshold` for Gemini CLI, `PreCompact` for Codex CLI, all invoking `bobp block-compact`; excluded from `agents/.bobp-inventory`)
  - `.claude/settings.local.json` — per-user, git-ignored Claude Code permission allow-rules (`Bash(bobp *)`, `PowerShell(bobp *)`) merged non-destructively by `bobp install` / `bobp update` (never inventoried or diffed; invalid JSON is left unchanged with a warning)
  - `agents/<persona>/state.md`, `agents/CHAT.md`, `agents/chat_archive/`, `agents/PROJECT.md` — live project memory preserved across `bobp update`
  - `docs/` — `docs/SDLC.md`, `docs/LESSONS.md`, and sprint archives under `docs/sprints/`
  - `tests/` — `pytest` test suite (including opt-in live Claude Code compact E2E `tests/test_claude_compact_live.py`); `tools/` — Mermaid validator and security `audit_gate.py`

## Commands
Run through `bobp make <target>` where a Makefile target exists; `docs/SDLC.md` is authoritative.

| Task | Command |
|---|---|
| Bootstrap tools | `bobp make deps` (installs pinned `uv`, plus `gitleaks` on Windows, if missing) |
| Check runtime tools | `uv run bobp doctor` (`--save` writes `~/.config/bobp/config.yaml`, `--install` installs gaps) |
| Set up | `bobp make install` (`uv sync --python 3.15 --managed-python --locked --extra dev`) |
| Test (full) | `bobp make test` |
| Test (focused) | `bobp make test-q ARGS="-k <expr>"` |
| Live Claude compact E2E | `BOBP_LIVE_CLAUDE_COMPACT=1 uv run bobp make test-q ARGS="-k claude_compact_live -v"` |
| Lint (Mermaid) | `bobp make lint` (dev-only; auto-probes `/usr/bin`, `/usr/local/bin`, `/opt/homebrew/bin` on POSIX with no `PATH` lookup; requires explicit `MERMAID_NODE` and `MERMAID_NPM` full paths on Windows or when absent) |
| Security scan | `bobp make security-scan` |
| Build | `bobp make build` |
| Release (PyPI) | `bobp make release` (POSIX-only, owner-authorized, clean `main` matching `origin/main`) |
| Preview install | `uv run bobp install <target> --dry-run` |
| Sync mirrors | `uv run bobp update .` |
| Check mirror drift | `uv run bobp diff .` (and `uv run bobp update . --dry-run`) |
| Persona evals | `uv run bobp persona-eval --list` (`--setup` for prerequisites) |
| Fixed workflow benchmark | `uv run bobp make benchmark-eval ARGS="--benchmark demo"`; prepare/run/report details in `docs/BENCHMARK.md` |
| Local eval runtime | `uv run bobp make install-evals-local "EVAL_NODE=<absolute node>" "EVAL_NPM_CLI=<absolute npm-cli.js>"`, then `verify-evals-local` with `EVAL_NODE` |

## Key documents
- `docs/SDLC.md`: authoritative toolchain, targets, quality gates, change management, and release procedure (owned by Tank)
- `docs/LESSONS.md`: recorded engineering and security lessons
- `docs/BENCHMARK.md`: existing Promptfoo benchmark workflow, raw axes/accounting/provenance, local runtime setup and outstanding genuine Linux verification
- `AGENTS.md`: single-source shared persona operating rules, delegation policy, and role skill index (loaded by Claude Code and Gemini CLI via root `CLAUDE.md` and `GEMINI.md` `@AGENTS.md` import stubs)
- `agents/templates/ARTIFACTS.md`: artifact template catalog and binary review checks
- `task.md`: task board index; tasks are one file each under `agents/tasks/` (sprint folders are archived under `docs/sprints/` at sprint close). This repo's board uses the folder layout (migrated 2026-12-19); the previous single-file board is archived unchanged at `docs/sprints/TASK_EVAL_FINAL.md`

## Working rules
- Edit packaged sources under `bobp/templates/` first, then run `uv run bobp update .` to sync `.agents/skills/`, `.claude/agents/`, `.codex/agents/`, `.gemini/agents/`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `agents/docs/`, `agents/templates/`, and `agents/bob/HELP.md`. Confirm clean parity with `uv run bobp diff .`.
- Use `via` (`via: enabled`) for code navigation when available before falling back to Grep/Glob/Read.
- Follow `docs/SDLC.md` for toolchain, dependencies, Make targets, quality gates, and releases.
- Keep scratch files, pytest basetemp, and persona-eval reports/workspaces under `build/`, never `/tmp`.
- Change nothing outside the project directory (no home-directory or global tool configuration edits).
- Commit, bump version, tag, or push only when explicitly directed by the user.

## Do not touch
- Generated installed files (`.agents/skills/`, `.claude/agents/`, `.codex/agents/`, `.gemini/agents/`, `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `agents/docs/`, `agents/templates/`, `agents/bob/HELP.md`) without updating `bobp/templates/` and running `uv run bobp update .` — `bobp update` overwrites hand-edits.
- `agents/.bobp-inventory` — managed by `bobp install`/`update`; never edit by hand.
- `.venv/`, `node_modules/`, `build/`, `dist/`, `.claude/settings.local.json`, and credentials — never commit.
- `bobp/__init__.py` (`__version__`) and PyPI releases — require explicit user authorization.

## Known traps
- Benchmark mode uses actual pinned Promptfoo with synthetic offline transport and no TypeSafe/provider credentials. Windows candidate execution is unsupported, never a host fallback; correctness stays unavailable and offline `good` can exit 1. Raw nullable axes are distinct from eligible live rankings; no paid benchmark has been run. At the final 2026-12-19 EVAL-12 checkpoint, SEC-025's availability/traversal code correction is independently closed and Morpheus EVAL-10 approves supported Windows/offline architecture, including EVAL-ADR-6's first-run runtime freeze. Genuine Linux correctness/containment remains blocked by the tested WSL/Docker namespace EPERM. Windows source-copy conformance passed in EVAL-11 p2 (666 passed, 37 skipped, 464 subtests; package regression 1 passed); historical failed evidence is preserved. This is not fresh-machine/npm provisioning proof. `docs/BENCHMARK.md` links the final reviews, prerequisites and rerun selections. Do not treat the probe, synthetic results, or narrow candidate AST SAST as full acceptance or repository-wide SAST.
- `bobp make clean` (and its alias `bobp make distclean`) removes `build/`, `dist/`, `*.egg-info`, and `.venv`. `bobp/tools/make.py` now buffers the output tail in memory so removing `build/` no longer raises `FileNotFoundError` for `build/build.out`, but on Windows run `clean`/`distclean` from outside the project `.venv` because deleting `.venv` while running `uv run bobp` inside it can hit locked `.exe` files (`docs/SDLC.md` §9).
- Packaged skill mirrors under `bobp/templates/agents/skills/` use `SKILL.md.txt` and relative links resolve at their installed locations, not inside `bobp/templates/`.
- HTML rubric check blocks (`RUBRIC-START` / `RUBRIC-END`) belong only in `agents/templates/` (and their `bobp/templates/` mirrors), never in live `docs/`, `task.md` or `agents/tasks/`.
