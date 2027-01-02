# Groom Report: `EE-7.2` — Sprint `evals-evolve` Closeout (`2027-01-02`)

**Groomed by:** Oracle | **Change map source:** `EE-7.2` task file, `EE-7.1` Tank conformance report (`agents/tank/EE-7.1-sdlc-check.md`), `docs/sprints/ARCH_EVALS_EVOLVE.md`, `docs/sprints/USER_STORIES_EVALS_EVOLVE.md`, `bobp/eval/{__init__,workspace,orchestrator,scenarios,scoring,report}.py`, `bobp/eval/tasks/ledger/{rules_bob,rules_control}.json`, and `agents/CHAT.md`

## Change terms

- Scenarios: `--scenario` defaults to Two-Act greenfield `ledger` (`--scenario interval-merge` preserved); `--control` zero-`bobp` A/B mode.
- CLI flags (`bobp eval`): `--rules`, `--campaign`, `--repeat-index`, `--suite-dir` (`OQ-6` Option B), `--dir` on `run` (`--repeat > 1`, mutually exclusive with `--workspace`), `--max-turns`, `--turn-timeout`, `--session-timeout`, `--transcript-dir`, `--tes-file`, `--skip-linters`, `--offline`, `--json-out`, `--dry-run`.
- Defaults verified against `bobp/eval/workspace.py:80,88,96`: `claude=acceptEdits`, `codex=workspace-write`, `gemini=default` (corrected stale `auto_edit` claim).
- `uvx` linters (`OQ-1` / `N3`): **6 PyPI packages / 7 logical checks / 8 invocations** (`ruff==0.14.10`, `mypy==1.19.1`, `radon==6.0.1`, `vulture==2.14`, `bandit==1.9.2`, `pylint==4.0.4`), zero additions to `pyproject.toml`/`uv.lock`.
- Packaging (`OQ-6` Option B): repo-only `eval_suites/ledger/hidden/` excluded from wheel and sdist (`bobp-0.9.2`: 161 wheel / 270 sdist entries); bare-wheel `ledger` runs require `--suite-dir`.
- Schema & reporting: `score.json` `schema_version: 2` (split `WHAT`/`HOW`, zero composite / `token × time`, `min`/`median`/`max`, `"WARNING: n=1 — variability unestablished"`, fail-closed v1 upgrade diagnostic).
- `report.py` DAG edge (`bobp/eval/report.py:24`): `report.py -> bobp.tools.trace_annotate`.
- `security-scan-secrets` Mechanism (2027-01-01): repo `Makefile` uses `gitleaks git` over `HEAD` + unstaged + staged (`--ignore-gitleaks-allow .`, zero `--no-git`); `--no-git` is restricted strictly to ephemeral git-less `workspace_Makefile.in` (`./` POSIX and `.\` Windows Bandit `-x` + optional `BANDIT_OUT`, `D3`).
- `permissions.deny` (`OQ-5`): defense-in-depth, NOT an OS/container sandbox; core `_hook_layout.py` untouched; live `Note-1` smoke pending (`//<repo_root>/**` vs `<repo_root>/build/eval/<run>/`).
- ADR IDs: `ADR-EE-1`..`ADR-EE-7` (updating `ADR-ECLI-1`..`4` statuses).

## Inventory and verdicts

| Doc | Subject | Last changed | Verdict | Evidence or action |
|---|---|---|---|---|
| `docs/DECISIONS.md` | Canonical MADR architectural decision log | 2027-01-02 | UPDATED | Added `ADR-EE-1`..`ADR-EE-7`, updated `ADR-ECLI-1`..`4` statuses, added non-ADR reference pointer to 2027-01-01 `security-scan-secrets` Mechanism (`docs/SDLC.md` §6). Zero `RUBRIC-` blocks. |
| `bobp/templates/agents/docs/PERSONA_EVALUATION.md` | Packaged `bobp eval` CLI user guide (authoritative source) | 2027-01-02 | UPDATED | Rewritten for `evals-evolve`: all flags/defaults (fixed Gemini default `default`), rule-table schema, `uvx` pinning/offline, exit codes `0`/`1`/`2`, `schema_version: 2`, `OQ-6` Option B `--suite-dir`, live preflight checks (`Note-1`, `codex -c sandbox_mode`, `gemini --list-sessions`), and honest `permissions.deny` defense-in-depth note. |
| `agents/docs/PERSONA_EVALUATION.md` | Installed mirror synced by `uv run bobp update .` | 2027-01-02 | UPDATED | Byte-equal to `bobp/templates/agents/docs/PERSONA_EVALUATION.md` (`20307` bytes, `bobp diff .` exit `0`). |
| `agents/PROJECT.md` | Project facts, commands, working rules, known traps | 2027-01-02 | UPDATED | Updated 8-module `bobp/eval/`, `eval_suites/ledger/hidden/`, `trace_rules.json` sync rule, `eval-setup` (8 tools), `eval` flags, `security-scan` `gitleaks git` scope, `docs/DECISIONS.md` pointer, and `evals-evolve` known traps. |
| `docs/sprints/ARCH_EVALS_EVOLVE.md` | `evals-evolve` architecture spec | 2027-01-02 | UPDATED | Added `Report --> Trace` DAG edge (`report.py:24`), updated `Status:`, synced `N3` (`6 PyPI packages / 7 logical checks / 8 invocations`), `OQ-6` Option B (`eval_suites/ledger/hidden/`), `OQ-1`..`6` confirmed table, `D3` Bandit `-x`/`BANDIT_OUT`, and Gemini default `default`. Both Mermaid blocks passed `validate.mjs`. |
| `docs/sprints/USER_STORIES_EVALS_EVOLVE.md` | `evals-evolve` user stories (`STORY-EE-1`..`6`) | 2027-01-02 | UPDATED | Closed `G2-P8` (`:7` `Status:`, `:157` `` `WHAT+HOW` eligible ``) and aligned `:103` (`six specified PyPI linter packages / seven logical checks`). |
| `docs/SDLC.md` | Toolchain, targets, quality gates, Mechanism approvals (Tank-owned) | 2027-01-02 | FRESH | Verified untouched by Oracle; `EE-7.1` updated `Last verified: 2027-01-02` (`agents/tank/EE-7.1-sdlc-check.md`). `rubric SDLC` all PASS below. |
| `README.md` | Top-level overview & doc pointers | 2027-01-01 | FRESH | Lines `149`, `192`, `197` point accurately to `bobp eval`, `bobp eval setup`, and `agents/docs/PERSONA_EVALUATION.md`. |
| `docs/MINDMAP.md` | Documentation map | 2027-01-01 | FRESH | Unchanged in `EE-7.2`; no new top-level doc paths added. |
| `docs/LESSONS.md` | Engineering & security lessons | 2027-01-01 | FRESH | `SEC-005` and `SEC-019` intact and referenced by `EE-7.2` docs. |

Not groomed (regenerated by `bobp update` or archived): root `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.agents/skills/`, `.claude/agents/`, `.codex/agents/`, `.gemini/agents/`, `agents/chat_archive/`, and other personas' `state.md`.

## Drift checks

- **Old terms:** `grep -rnE "auto_edit|7 linter tools|seven specified linter|bobp/eval/hidden"` across the 5 edited docs → 0 stale hits (only `ADR-EE-5`'s rejected option, Gemini enum `{default,auto_edit,yolo,plan}`, and `ARCH_EVALS_EVOLVE.md:188` enum list remain).
- **Missing terms:** Verified `ADR-EE-1`..`7`, `--scenario`, `--control`, `--rules`, `--campaign`, `--repeat-index`, `--max-turns`, `--turn-timeout`, `--session-timeout`, `--transcript-dir`, `--tes-file`, `--skip-linters`, `--json-out`, `--suite-dir`, `--offline`, `6 PyPI packages / 7 logical checks / 8 invocations`, `eval_suites/ledger/hidden/`, `Note-1`, `codex exec resume`, `gemini --list-sessions`, and `NOT an OS or container sandbox` are present.
- **Dead paths / mirror parity:** `uv run bobp update .` (`~ agents/docs/PERSONA_EVALUATION.md`) + `uv run bobp diff .` exit `0`; `PERSONA_EVALUATION.md` (`20307` B) and `trace_rules.json` byte-equal across source and installed paths.
- **Numbers and versions:** `bobp 0.9.2`, Python `>=3.15,<4`, `uv.lock` 11 packages, wheel `161` / sdist `270` entries match `agents/tank/EE-7.1-sdlc-check.md`; `PINNED_LINTER_SPECS` match `bobp/eval/scoring.py:46-53`.
- **Rubric & LF hygiene:** 0 `RUBRIC-START` / `RUBRIC-END` hits in all live docs checked; `CR=0` on all 6 modified/synced files.
- **Mermaid validation:**
  - `uv run bobp make -vv lint` → exit `0` (**96/96 PASS, 0 FAIL** across `agents/*.diagram.md`).
  - Note: `Makefile:207-209` `lint-mermaid` covers `agents/*.diagram.md` only, not `docs/sprints/*.md`. Validated directly via `/usr/bin/node tools/mermaid_validate/validate.mjs docs/sprints/ARCH_EVALS_EVOLVE.md` → exit `0` (`PASS block 1/2`, `PASS block 2/2`).
- **Protected files untouched by Oracle:** `bobp/__init__.py`, `bobp/tools/_hook_layout.py`, `bobp/tools/make.py`, `.github/workflows/release.yml` (empty `git diff`); `Makefile`, `docs/SDLC.md`, `task.md` retain only pre-existing Tank/Mouse changes.

## Rubric verdicts

- `rubric DECISION: WHY=PASS OPTS=PASS CONS=PASS STATE=PASS` (applied to `ADR-EE-1`..`7` and updated `ADR-ECLI-1`..`4` in `docs/DECISIONS.md`)
- `rubric SDLC: TRUE=PASS WHOLE=PASS CLEAN=PASS CLASS=PASS CHECK=PASS GAPS=PASS` (applied to `docs/SDLC.md` against `agents/tank/EE-7.1-sdlc-check.md`; non-blocking notes for Tank below)

## Hand-offs / Non-blocking notes for Tank

None `STALE`. Optional housekeeping noted for Tank (no edit made to Tank-owned `docs/SDLC.md`):
- `docs/SDLC.md:226` `Last verified` may optionally note `bobp make lint` (`96/96 PASS`) ran during `EE-7.2`.
- `docs/SDLC.md:216` retains historical Phase 0 wording (`7 tools / 8 invocations`), accurately dated 2027-01-01.
- `Makefile:207-209` `lint-mermaid` scope is `agents/*.diagram.md` only (not `docs/sprints/*.md`).

**Grooming Gate:** ACCURACY=PASS USABILITY=PASS CONSISTENCY=PASS SYNC=PASS | Stale left: 0 (none) | Docs checked: 10 of 10
