# Sprint INSPECT_EVAL: `bobp/eval/` Powered by `inspect-ai`

- **Goal**: Replace the flat `bobp/tools/persona_eval*.py` modules and Promptfoo/Node wrapper with a small, Python-only `bobp/eval/` package powered by `inspect-ai` under the optional `bobp[evals]` extra. Keep core `bobp` at `Jinja2>=3.1` only, verify offline with `mockllm/model`, and expose honest `correctness`, `quality`, `tokens`, and `elapsed time` metrics via `bobp eval` and `inspect view`.
- **Tier**: Tier 1 (Major)
- **Branch**: `sprint-inspect-eval`
- **Stories**: `docs/sprints/USER_STORIES_INSPECT_EVAL.md` (`STORY-IEVAL-1`..`6`)
- **Architecture**: `docs/sprints/ARCH_INSPECT_EVAL.md` (`ADR-IEVAL-1`..`6`)
- **Reviews**: `agents/smith/INSPECT_EVAL-gate2-review.md` (APPROVE), `agents/switch/reviews/2026-12-20-inspect-eval-design.md` (No blocking findings)

## Rules binding every task

- Always invoke `uv run bobp` (never bare `bobp`); run project targets through `uv run bobp make <target>`.
- No backward compatibility, alias, or shim for `bobp persona-eval` or legacy Promptfoo experiment logs.
- Core `[project].dependencies` stays `Jinja2>=3.1` only; `evals = ["inspect-ai"]` stays unpinned with committed `uv.lock`.
- Zero paid API calls during this sprint: all verification runs offline via `mockllm/model`; live models stay gated behind `--allow-paid`.
- Keep all scratch, logs, and outputs under project-local `build/`, never `/tmp`.
- Reuse `bobp/tools/_common.py` and `bobp/tools/_tools.py` safe helpers; do not duplicate `safe_*` logic.
- Do not touch `tools/mermaid_validate/`, unrelated `bobp/tools/` modules, `bobp/__init__.py` (`__version__`), or `agents/.bobp-inventory`.
- Do not commit, bump version, tag, or push without explicit user direction.
- Leave historical sprint artifacts under `docs/sprints/` and backlog items (`EVAL-L`, `EVAL-8`, `EVAL-9`, `DOCTOR-1`) untouched pending user decision in closeout.
- Gate order inside Phase 1: `IEVAL-1.1` (Neo) -> `IEVAL-1.2` (Trin) and `IEVAL-1.3` (Switch) -> Phase 2 (`IEVAL-2.1`, `IEVAL-2.2`) -> Phase 3 closeout.
