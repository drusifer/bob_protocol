# Sprint evals-evolve: HOW-First Two-Act Session Evaluation

- **Goal**: Extend the zero-extra `bobp/eval/` CLI harness runner from single-act `interval-merge` (`schema_version: 1`) into a HOW-first, Two-Act greenfield `ledger` evaluator (`schema_version: 2`) with expect-style multi-turn orchestration, transcript/subagent auditing, deterministic `uvx` linter scoring, zero-`bobp` A/B controls, and split `WHAT`/`HOW` eligibility reporting.
- **Tier**: Tier 1 (Major)
- **Branch**: `main` (per `docs/SDLC.md` §6; no commits, pushes, tags, version bumps, or releases without explicit owner direction)
- **Stories**: `docs/sprints/USER_STORIES_EVALS_EVOLVE.md` (`STORY-EE-1`..`6`; Smith Gate 1 `APPROVE`)
- **Architecture**: `docs/sprints/ARCH_EVALS_EVOLVE.md` (`ADR-EE-1`..`7`; Smith Gate 2 `APPROVE`, Switch Gate 2b `No blocking findings`)
- **Prior Sprint**: Archived at `docs/sprints/eval-cli/` (all 7 `ECLI-*` tasks `[x]`)

## Rules binding every task

- Always invoke `uv run bobp` (never bare `bobp`); run targets through `uv run bobp make <target>`.
- Keep `[project].dependencies` at `Jinja2>=3.1` only and `[project.optional-dependencies].dev` at `pytest`, `build` only; zero `evals` extra, zero `pexpect`/Promptfoo/`inspect-ai`, and zero LLM-as-judge calls.
- Keep `bobp/eval/checks.py` (`merge_intervals` `-I -S` and `python-ast-v1`) and `bobp/eval/tasks/interval_merge.json` backward-compatible; default `--scenario` to `ledger`.
- Keep `bobp make test` 100% offline with zero live LLM calls, zero network fetches, and zero API keys. Live subscription runs are owner-triggered only.
- Keep all workspaces, `.evaluator/` canary stores, scratch dirs, logs, and reports under `build/`; never touch `/tmp`, home configs, or parent-repo internals.
- Reuse `bobp/tools/_common.py` (`open_nofollow`, `O_NONBLOCK`, `S_ISREG`, `validate_path_chain`, `printable`) and `bobp/tools/_tools.py` (`SEC-019` non-cwd lookup); zero back-imports from `trace_annotate.py` into `bobp.eval`.
- Edit `bobp/tools/trace_rules.json` and `bobp/templates/` sources first, then run `uv run bobp update .` and verify zero drift via `uv run bobp diff .`. Do not touch `agents/tasks/adhoc/`, `agents/tasks/backlog/`, `bobp/__init__.py`, or `agents/.bobp-inventory`.
- Do not change core `bobp/tools/_hook_layout.py` (`ALLOW_RULES`). Repo `Makefile` keeps git-aware `gitleaks` (no `--no-git`); `--no-git` is strictly for ephemeral git-less eval workspaces (`workspace_Makefile.in`).
- Every coding phase (`phase-1`, `phase-3`, `phase-5`) exits through its own gate trio: Trin (`*qa uat`) → Switch (`*sec review`, Gate 5a) → Morpheus (`*lead review`).
- Apply Switch Gate 2b Checks #1–#10 (`agents/switch/reviews/2027-01-01-evals-evolve-design.md`), Smith polish `G2-P1`..`G2-P8` (`agents/smith/evals-evolve-gate2-review.md`), and `ECLI-3.2` carry-forwards.

## Open owner decisions (confirm before Stage 2 / live runs)

- **OQ-1** (`@Tank` + Owner): `uvx` linter latest-with-fingerprint vs pinned versions + `--offline`. *Switch recommendation / default for Stage 2 planning:* pinned eval-config versions + `--offline` option, still recording resolved `--version` in `cohort_id`.
- **OQ-2** (`@Morpheus` + Owner): Headless session continuation behind `Transport` seam vs PTY/`pexpect`. *Assumed default:* headless continuation default; pluggable seam preserved.
- **OQ-3** (Owner): Two-Act greenfield domain. *Assumed default:* Local Ledger CLI (`sqlite3` + CSV → multi-currency dated rates + per-category budget alerts).
- **OQ-4** (Owner): First live matrix (harness/model/repeats/personas) & non-Claude granularity. *Assumed default:* owner-triggered `claude` Sonnet `N=3`; non-Claude lacking tool/subagent logs = `WHAT-eligible` / `HOW-ineligible`.
- **OQ-5** (`@Switch` + Owner): Exact eval workspace `permissions.allow`/`deny` rule set. *Switch recommendation / default:* keep `_hook_layout.py` unchanged and apply tightened `permissions.deny` (`//<repo_root>/**`, `//<evaluator_root>/**`, `/eval_logs/**`, `/.venv/**`, `/.claude/**`, `~/.codex/**`, `~/.gemini/**`, write denies on `~/.ssh`/`~/.aws`/`~/.config`/`~/.claude`).
- **OQ-6** (`@Switch` + `@Tank` + Owner): Hidden-suite packaging. *Switch recommendation / default:* **Option B** — repo-only `eval_suites/ledger/hidden/` outside wheel/sdist (excluded from `pyproject.toml` `package-data` and pruned in `MANIFEST.in`); fail closed when absent without `--suite-dir`.
