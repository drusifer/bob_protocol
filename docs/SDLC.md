# Bob Protocol — SDLC

This document is the source of truth for building, testing, changing, and releasing this repository. Tank owns it; propose changes with `@Tank *devops sdlc <what and why>`. Update the tooling and this document together.

## 1. Toolchain

| | Python | JavaScript tools |
|---|---|---|
| Runtime | 3.15 development; package supports `>=3.10,<4` | Node.js `>=22.22.0` and npm for persona evaluation; Node/npm for Mermaid |
| Manifest / lock | `pyproject.toml` / `uv.lock` | Packaged `bobp/tools/persona_eval_assets/package.json` and lockfile; Mermaid has no lock |
| Manager / environment | uv / `.venv/` | npm / each tool's `node_modules/` |

`.python-version` selects the latest available Python 3.15 patch. Python requirements use minimum versions; `uv.lock` records the current compatible resolution. Package version is in `bobp/__init__.py`.

## 2. Setup

Install uv and Node/npm. From a clean checkout:

```sh
uv sync --python 3.15 --locked --extra dev
uv run bobp make test
```

Persona evaluation has external system prerequisites: Node.js `>=22.22.0`, npm on `PATH`, and a TypeSafe API key in `TYPESAFE_API_KEY`. `pip install bobp` installs the official `typesafe-sdk` Python dependency, but does not install system executables or npm packages. The `bobp persona-eval --setup` command checks Node.js/npm and prints the global install command; evaluation checks Node.js/npm and the API key with actionable errors when prerequisites are missing or outdated. Setup does not install packages or write files into the user's project. Promptfoo, the Codex SDK and the Claude Agent SDK are pinned in Bobp's packaged npm manifest. The Codex SDK runs each target persona using the user's existing local Codex login; Jev grades each rubric criterion through TypeSafe's API. The evaluator does not copy Codex credentials into the fixture. Eval content and artifacts are sent to TypeSafe for rubric grading. uv supplies Python when needed, and Mermaid dependencies install on the first lint run. For Promptfoo, run `uv run bobp persona-eval --setup` and follow its instructions.

## 3. Make targets and persona evaluation

Run project targets with `bobp make <target>`; prefix with `uv run` when the local CLI is not on `PATH`.

| Target | Purpose |
|---|---|
| `install` | Sync the locked Python environment |
| `install-evals` | Print instructions for globally installing pinned Promptfoo dependencies |
| `test`, `test-q` | Full pytest suite; focused pytest selection (`ARGS="-k name"`) |
| `lint`, `lint-mermaid` | Validate Mermaid fences with the real parser |
| `build` | Build wheel and sdist in `dist/` |
| `system-install` | Optional editable `uv tool` install of `bobp` into uv's tool environment |
| `clean` | Remove `build/`, `dist/`, and egg metadata; keep `.venv/` |
| `distclean` | Run `clean` and remove `.venv/` |
| `help` | List available targets |
| `deploy-forgejo` | Publish through the external pi-patch script |
| `install-hooks` | Enable `.githooks/pre-commit` (gitleaks on staged changes) with `git config core.hooksPath .githooks`; run once per clone. Needs gitleaks on `PATH` |
| `security-scan` | Run `security-scan-secrets` (gitleaks, git-aware), `security-scan-python` (pip-audit on the exported `uv.lock`), and `security-scan-npm` (npm audit, high and above, on the packaged persona-eval lockfile, through `tools/audit_gate.py`, which blocks only advisories not listed in `agents/switch/accepted-risks.json`; accepted advisories are printed with reason, expiry, and re-check trigger; every acceptance must carry an `expires` date no more than 90 days out, after which it stops counting and the scan blocks again). Secrets (gitleaks) findings are a hard block with no ignore or acceptance path; npm and Python dependency advisories pass only when the user has accepted them in `agents/switch/accepted-risks.json` with an expiry, through `tools/audit_gate.py`. Needs gitleaks, uv, and npm on `PATH`. Mermaid tools have no lockfile and are not audited. Owned by Switch; run before release |
| `release` | Run tests, tag `v<version>` (version from `bobp/__init__.py`), push the tag, and create the GitHub Release; the release workflow publishes to PyPI by trusted publishing. Needs `gh` authorized to create releases; runs only from `main` matching `origin/main`; refuses if the release exists |

There is no `format` or application `run` target. `lint` checks Mermaid only; Python lint/type checks are not configured (secret scanning and dependency audits are configured under `security-scan` and `install-hooks`).

```sh
uv run bobp persona-eval --setup
uv run bobp persona-eval --list          # or --list --json
uv run bobp persona-eval <persona-or-suite> [--target codex|claude] [--baseline without-skill|previous]
```

Each eval is defined in its skill's own `evals/evals.json` (packaged under `bobp/templates/agents/**/evals/evals.json`; persona suites are not installed into the project), runs in a fresh fixture under `build/persona-eval/runtime/`, and installs the current checkout with `bobp install`. Results follow the Agent Skills evaluating-skills workspace layout under `build/persona-eval/<skill>-workspace/iteration-N/eval-<short-name>/{with_skill,without_skill|old_skill}/{outputs,timing.json,grading.json}`, with per-iteration `benchmark.json` and preserved reviewer `feedback.json`; earlier iterations are never overwritten. `--baseline without-skill` (or `--baseline previous` against `skill-snapshot/`) is opt-in because it doubles external target (Codex/Claude) and TypeSafe API calls; baseline outcomes are recorded without failing the suite. Promptfoo runs each scenario with the selected target provider — `--target codex` uses the local Codex login and `--target claude` uses the Claude Agent SDK (`ANTHROPIC_API_KEY` or the local Claude Code login) — checking installed skill use, then the custom Python assertion sends Jev structured state containing the scenario, full rubric, persona instructions, candidate response or artifact, expected artifact path, declared capabilities, and a concise fixture path inventory. For each atomic rubric criterion, Jev returns a `Choice` classification (`meets`, `partially_meets`, or `does_not_meet`) and an ordered three-level `Score` (expected value 0–2); both include confidence/probability data. A criterion passes only when the classifier says `meets` and the score distribution's most likely level also says `meets`; the probability-weighted expected score is reported separately, and differing most-likely levels are flagged for review. Persona-section headings, shared-baseline text, values count, and sayings count are checked deterministically; Jev classifies the role relevance of each saying and scenario behavior. Reports, workspaces, and pytest scratch stay under `build/`, never `/tmp`. Prompts and rubric criteria are stable during a target-fix loop; target output and Jev judgments are probabilistic. Run one fresh case by default, use `--repeat N` for higher-impact changes, and record failures rather than retrying until green. The 12 suites cover Bob authoring, Morpheus design advice, focused personality-behavior suites for the other eight personas, and a Switch SAST review. Trin adds/selects a matching suite before signing off when changed behavior lacks coverage.

## 4. Dependencies

- Python: add/remove runtime packages in `[project].dependencies` and dev packages in `[project.optional-dependencies].dev`; run `uv lock` and commit `pyproject.toml` plus `uv.lock`. `typesafe-sdk` is a runtime dependency used by the Jev rubric grader.
- Persona evaluation system prerequisites: Node.js `>=22.22.0`, npm, and `TYPESAFE_API_KEY` are external prerequisites; declare them in this document and preserve the evaluator's startup checks and actionable errors.
- Promptfoo, Codex SDK and Claude Agent SDK: update `bobp/tools/persona_eval_assets/package.json` and lockfile with npm (`npm install --prefix bobp/tools/persona_eval_assets --save-dev <package>`); remove with `npm uninstall --prefix bobp/tools/persona_eval_assets <package>`. Commit both packaged assets. Users install the pinned dependencies globally with the command printed by `bobp persona-eval --setup`; Bobp does not install packages into their projects.
- Mermaid: change `tools/mermaid_validate/package.json` and run `npm install --prefix tools/mermaid_validate`; no lockfile is committed, so its resolved versions are not reproducibly locked.
- Neo maintains application dependencies. New runtimes, managers, Make targets, or quality gates go through Tank.

## 5. Quality gates

| Gate | Command | When |
|---|---|---|
| Python tests | `bobp make test` | Before Trin handoff and at sprint close |
| Focused tests | `bobp make test-q ARGS="-k name"` | During implementation |
| Mermaid validation | `bobp make lint` | When changing diagrams |
| Persona behavior/artifact | `bobp persona-eval <persona-or-suite>` (`--target codex` or `claude`; either satisfies the gate) | Trin sign-off for persona-skill changes; record the target |
| Security scans | `bobp make security-scan` | Before release and when dependencies change |
| Live compact-blocking E2E (opt-in) | `BOBP_LIVE_CLAUDE_COMPACT=1 uv run bobp make test-q ARGS="-k claude_compact_live -v"` | When changing compact-blocking hooks or `/pack`/`/unpack` (`tests/test_claude_compact_live.py`; skipped by default in offline `bobp make test`) |
| Package build | `bobp make build` | Release review |

Trin owns gate assertions; Tank owns the runner. Morpheus reviews architecture, and Smith reviews changed user-facing behavior.

## 6. Change management

| Class | Examples | Approval and gates | Record |
|---|---|---|---|
| Routine | Feature, fix, refactor, docs | User-defined scope; relevant Trin QA, persona eval, Morpheus architecture review, or Smith UX review | `task.md` for sprint work, `agents/CHAT.md`, commit |
| Mechanism | Runtime, manifests, Make targets, eval harness, SDLC | Tank review and user agreement; tests and clean-environment check | `docs/SDLC.md`, chat |
| Release | Version bump or publication | Explicit user authorization; build and applicable tests | Version file, tag/release record |
| Emergency | Urgent repository fix | User authorization; relevant tests, then next-sprint review | Chat and follow-up task |

Requests come from the user. Use Bob Protocol planning loops for multi-step work and `task.md` as the single sprint board. The default branch is `main`; direct pushes are permitted and no branch protection is configured. Commit messages follow the recent Conventional Commit pattern (`feat:`, `docs:`, `chore:`). Commit or push only when directed by the user. Never commit credentials, `.venv/`, `node_modules/`, or generated eval output. Revert an integrated bad change with a reviewed `git revert`.

## 7. Versioning and release

Update `bobp.__version__` in `bobp/__init__.py` for a release. `bobp make build` creates `dist/`; `deploy-forgejo` uses a script in the external pi-patch checkout. Public PyPI releases use trusted publishing: `bobp make release` (section 3) tags `v<version>` and creates the GitHub Release, which triggers `.github/workflows/release.yml`. The publish job runs in the GitHub environment `pypi`, which requires reviewer approval; PyPI trusts repo `drusifer/bob_protocol`, workflow `release.yml`, environment `pypi`. Versions are immutable on PyPI, so bump `__version__` and push to `main` before each release. Trusted publishing was first verified with `bobp 0.1.0` (2026-10-31, verified with `pip install bobp`) and has since tagged and published `0.2.0`, `0.3.0`, `0.3.1`, and `0.4.0` (2026-11-29), `0.5.1` (2026-12-02), `0.5.2` (2026-12-07), `0.5.3` (2026-12-10), and `0.6.0` (2026-12-17).

`bobp --version` prints `bobp.__version__`, the only place the version is set. `bobp install` and `bobp update` are declarative, like `terraform apply`: they make everything bobp ships (34 skills under `.agents/skills/`, including `bob-init`, `pack`, and `unpack`; 30 persona subagents in `.claude/agents/`, `.codex/agents/`, `.gemini/agents/`; `agents/BOB_AGENTS.md`, `agents/templates/`, `agents/docs/`, `agents/tools/trace_rules.json`, `agents/bob/HELP.md`, and the root `AGENTS.md` pointer) match the installed version, overwriting local edits and deleting persona skill folders, retired skills (`init`, `loops`, `prep-clear`, `resume`), and links or copies older versions left. The version and every installed path are recorded in one file, `agents/.bobp-inventory`; `agents/PROJECT.md` is created from `agents/templates/_template_PROJECT.md` when missing. They also non-destructively merge project-local compact-blocking hook and threshold settings into `.claude/settings.json` (merging both `PreCompact` (`bobp block-compact`) and `Stop` (`bobp block-compact --on-stop`) and removing stale `env.DISABLE_AUTO_COMPACT`), `.gemini/settings.json`, and `.codex/hooks.json` (preserving unrelated user keys and hooks, failing closed during preflight on symlinks, non-regular/oversized files, or malformed JSON, and excluding these three user-shared files from `agents/.bobp-inventory` so `bobp` never deletes them). All three harnesses invoke `bobp block-compact` (exit `2` with a stderr recovery directive on block, exit `0` on `-h`/`--help`); on `PreCompact:auto`, `bobp block-compact` performs a bounded non-blocking stdin JSON read (`64 KiB` cap) to record a one-shot validated `session_id` marker in a `0700` per-UID temp dir (`O_NOFOLLOW`), while `--on-stop` consumes that marker (with a `stop_hook_active` loop guard) to emit `{"decision": "block", "reason": "..."}` on stdout and exit `0`. They run no other tool. Their only edit to `.gitignore`: when a root rule naming `.claude`, `.codex` or `.gemini` hides the generated subagents or managed harness hook configs, they append minimal un-ignore lines and print them (`--dry-run` writes nothing; a symlinked file is left alone with a warning). They also remove what releases before 0.1.0 put in the project root (`Makefile.bob`, its `include` line, or bobp's own `Makefile`, restoring `Makefile.prj`). They never rewrite `state.md`, `CHAT.md`, chat archives, lessons, memory, `agents/PROJECT.md`, or differently named skills and subagents. `update --dry-run` prints the plan; a second run reports no changes. They never write through a symlink and never write global tool configuration. Every `bobp` subcommand supports side-effect-free `--help`/`-h` (documenting exit codes `0`/`1`/`2`), `update`/`pull`/`clean` accept `--dry-run`, `clean` requires `--yes` (exiting `2` otherwise, leaving skills and subagent definitions intact), and `bobp merge` resolves conflicts and orders timestamped Markdown logs. `bobp chat` uses Drop-and-Drain leader election (concurrent callers drop atomic `.msg` files into `agents/.chat-inbox/` and race a single non-blocking `fcntl.flock(LOCK_EX | LOCK_NB)` on `agents/CHAT.md`; losers exit `0`, while the leader drains messages in timestamp order, regenerates `agents/CHAT.diagram.md` once per batch, auto-cleans `.chat-inbox/`, and re-checks after unlock — zero stale locks, zero polling or watcher). Every other subcommand (skipping `-h`/`--help` and `block-compact`) compares the version line of `agents/.bobp-inventory` with the running bobp and, if it is missing, unreadable or older, prints one stderr line with the `bobp update <project>` command and carries on; it never prompts or modifies the project. `BOBP_NO_VERSION_CHECK=1` turns the notice off. The inventory is untrusted input (see SEC-005): it is opened without following symlinks (`O_NOFOLLOW | O_NONBLOCK`) and must be a regular file.

## 8. Deployment

There is no CI: tests and security scans run locally (section 5). The one Actions workflow, `.github/workflows/release.yml`, handles published releases. It uses a read-only token by default, every action is pinned to a commit SHA (Dependabot's weekly `github-actions` updates keep the pins current), and only the publish job requests `id-token: write`.

## 9. Known deviations

- Local development uses uv/Python 3.15; the older versions the package supports (`>=3.10`) are not tested.
- Mermaid has no npm lockfile. Local Node 24.13.0 passes lint but emits a transitive dependency engine warning requiring Node 24.15.0 (or 22.22.2+).
- Promptfoo's Codex target uses local subscription auth and its Claude target uses `ANTHROPIC_API_KEY` or the local Claude Code login; Jev grading uses the external TypeSafe API. PyPI trusted publishing is configured (section 7).
- `bobp make distclean` deletes `build/`, where `bobp make` keeps its own output capture, so the wrapper ends with a `FileNotFoundError` for `build/build.out` after the clean has actually finished. Run `distclean` and `install` as separate commands (the next `bobp make` recreates `build/`). Observed at Sprint 2 close; not yet fixed.
- Live `bobp persona-eval` verification (covering both Sprint 3's evaluating-skills workspace layout and Sprint 6's persona subagent + role skill layout) has been run with `--target claude` + TypeSafe only (2026-11-29: 10 of 11 suites passed; `bob-persona-authoring` failed one criterion that Jev flagged for manual review). A live `--target codex` run has not been completed against this layout (a 2026-11-28 attempt hit the Codex subscription usage limit); offline Promptfoo report verification and full unit/spec tests pass.
- Live Claude Code compact-blocking E2E test (`tests/test_claude_compact_live.py`) is opt-in (`BOBP_LIVE_CLAUDE_COMPACT=1 uv run bobp make test-q ARGS="-k claude_compact_live -v"`) so default `bobp make test` stays fast and offline; verified 2026-12-17 on `claude 2.1.341`.
- Clean rebuild (`distclean`, `uv sync`, `test`, `lint`, `security-scan`, `build`) last verified at Sprint 7 close, 2026-12-16.

## 10. Conformance check

At sprint close, Tank runs `uv run bobp make distclean`, `uv sync --python 3.15 --locked --extra dev`, `uv run bobp make test`, and all other applicable gates. Confirm Python imports are declared and `uv.lock` matches; eval package changes update its npm lockfile; Make targets match section 3; runtime data stays in `build/`; `.venv/`, `node_modules/`, and generated data remain ignored; the release workflow still matches section 8; and the sprint followed section 6.

---
*Last verified: 2026-12-17 for `bobp 0.6.0` release on `main`, by Tank: repo facts, targets, clean rebuild (`distclean`, `uv sync --python 3.15 --locked --extra dev`, `test`, `lint`, `security-scan`, `build`), `bobp diff .`, `/pack`→`/clear`→`/unpack`, Claude Code `PreCompact` + `Stop --on-stop` hooks, `bobp chat` Drop-and-Drain leader election, and opt-in live Claude Code E2E test verified green.*
