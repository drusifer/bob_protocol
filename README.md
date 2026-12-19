# bobp

`bobp` is the packaged, installable front-end for the **Bob Protocol** — a
multi-persona AI development framework for Codex, Gemini CLI, Cursor, Copilot,
and other Agent Skills harnesses. It wraps the loose collection of helper scripts
(`chat.py`, `tldr.py`, `make.py`, …) that the protocol relies on
into a single `bobp` command, and ships the persona/skill/template content
needed to scaffold the framework into any project.

> Status: `bobp` is published on PyPI (`pip install bobp` or `uv tool install bobp`).

## Contents

- [Persona handoff briefs](#persona-handoff-briefs)
- [Install](#install)
- [What's in here](#whats-in-here)
- [Bob Protocol overview](#bob-protocol-overview)
- [Development](#development)
- [Documentation and guides](#documentation-and-guides)
- [License](#license)

## Persona handoff briefs

For startup without a task assignment, run `bobp init` for the Bob conductor or `bobp init neo` for a persona worker. The packaged init template embeds the same complete installed initialization sources used by handoff, without requiring `task.md`. Consume stdout in full; do not rerun init or reread embedded sources merely to initialize. Apply remaining logging/state/greeting actions afterward. Conductors pass `bobp init <persona>` stdout verbatim to warm-booted workers; workers return ready without spawning agents. The CLI only renders text, with diagnostics on stderr and empty stdout on failure. It performs no setup, logging, dispatch or tests. Explicit unpack/resume still uses unpack recovery.

Selected tasks must have a unique exact checkbox ID, a concrete nonempty description, and one metadata block with nonempty Owner, Level (L1–L4, optional explanation), Trace, and Verification fields. Each field must occur once, placeholders must be resolved, and Owner must match the recipient persona. The command fails with task/field-specific stderr and empty stdout when structure or loop context is invalid. Unselected historical tasks are not structurally graded; deterministic checks do not replace review rubrics.

Mouse records each task's loop, current step, expected output, and next gate in one `bobp-handoff` JSON fence in `task.md`, following `agents/templates/_template_task.md`. Explicit standalone entries use a null loop. The CLI validates this metadata rather than guessing stages, and embeds the full installed loop skill for active loops. Missing or inconsistent metadata must be corrected before dispatch. Recipients also consult board-wide acceptance and phase constraints; the selected snapshots do not replace shared board context.

Run `bobp handoff neo HANDOFF-1` from an initialized project to render a persona assignment. Replace the example ID with one or more exact IDs on root `task.md`, all owned by the recipient; quote IDs containing spaces. Pass successful stdout verbatim as the input to the new or resumed persona subagent; send runtime deltas separately. The command renders a packaged Jinja template (`bobp/templates/handoff.md.j2`); the conductor uses the harness to dispatch the agent.

The brief embeds complete `AGENTS.md`, bob-init and bob-protocol skills, `agents/PROJECT.md`, `docs/SDLC.md` when present, the installed persona definition, role skill, and persona state, plus recent chat and exact selected task definitions. Initialization documents are never summarized or truncated. The board remains the source of scope. Recipients perform persona initialization and assigned work without spawning a team. A failed command must be resolved before dispatch. Initial warm-boots and Mouse planning before task IDs exist use their normal initialization/planning instructions; once Mouse registers tasks, use generated briefs for tracked assignments.

## Install

From PyPI (latest release):

```bash
uv tool install bobp   # or: pip install bobp
bobp --help
```

From source (latest `main`):

```bash
git clone git@github.com:drusifer/bob_protocol.git
cd bob_protocol
uv sync --python 3.15 --locked --extra dev
uv run bobp --help
```

This creates the locked development environment in `.venv/` and runs the
packaged CLI from that environment. To install `bobp` as a uv-managed user
tool, run `uv run bobp make system-install` from the checkout.

### Windows and Linux prerequisites

`bobp` itself is pure Python and runs the same on Windows, Linux and macOS.
The Tasks it drives (`bobp make <target>`, the project Makefile, mermaid
diagrams) shell out to a few ordinary tools. Check which are present with:

```bash
bobp doctor            # report what is installed and print the install command for each gap
bobp doctor --save     # record discovered paths in ~/.config/bobp/config.yaml (asks first)
bobp doctor --install  # install the missing ones with winget/scoop/choco, brew, or apt/dnf/pacman/apk (asks first)
```

| Tool | Needed for |
| :--- | :--- |
| `make` | `bobp make <target>` and the project Makefile |
| `sh` + coreutils (`find`, `touch`, `rm`, `sed`) | Makefile recipes. On Windows this is Git for Windows' `usr\bin`, and it must come **before** `C:\Windows\System32` on `PATH` (System32 has its own, different `find.exe`) |
| `git` | project root discovery, `tldr`, the git merge driver |
| `uv` | the `install` / `test` Makefile targets |
| `node` + `npm` | mermaid diagram validation, `chat-report --svg`, `persona-eval` |

Files bobp writes are always UTF-8 with LF line endings, on every platform.
The repository ships a `.gitattributes` that keeps git from converting them to
CRLF on Windows checkouts, which would break GNU make recipes.

### Versions and keeping a project current

`bobp --version` (or `-V`) prints the installed version. `bobp install` and
`bobp update` record that version, and every path they installed, in
`agents/.bobp-inventory`.
When you run any other `bobp` command inside a project whose recorded version
is missing or older than the installed bobp, it prints one line to stderr
with the command to run and then carries on with what you asked:

```text
bobp: this project was set up with bobp 0.1.0; installed is bobp 0.2.0. Run: bobp update /path/to/project
```

bobp never asks a question or changes the project on its own. The line repeats
on every run until you run `bobp update`. Set `BOBP_NO_VERSION_CHECK=1` to
silence it (for example in CI).

### `bobp update` is declarative

Think `terraform apply`: `bobp update <project>` makes everything bobp ships match the installed version, overwriting local edits, and reports `+` added, `~` changed and `-` destroyed (or `No changes.`). `--dry-run` shows the plan without writing for both `bobp install --dry-run` and `bobp update --dry-run`. Your memory is never rewritten: `state.md`, `CHAT.md`, chat archives, lessons, memory, `agents/PROJECT.md`, and skills or subagents with names bobp does not ship.

### Harness discovery (skills, subagents, and `AGENTS.md`)

`bobp install` and `bobp update` install all 34 skills (10 role skills and 24 workflow/tool skills) as real directories under `.agents/skills/`, compile 30 harness-native subagent definitions (10 personas × 3 harnesses), and write shared instructions to root `AGENTS.md` alongside `CLAUDE.md` and `GEMINI.md` `@AGENTS.md` import stubs with **no symlinks**:

- **Harness-native persona subagents (all 10 personas, shared working memory):**
  - **Claude Code:** `.claude/agents/<persona>.md` (native persona discovery + `--agent <persona>`)
  - **OpenAI Codex:** `.codex/agents/<persona>.toml`
  - **Gemini CLI:** `.gemini/agents/<persona>.md` (`kind: local`)
  - Every generated subagent across all three harnesses reads and updates the **exact same** `agents/<persona>/state.md` and `agents/CHAT.md` (zero harness-private memory, inherited model and tools) so you can switch harnesses mid-task seamlessly. On harnesses with resumable subagents (Claude Code, Codex CLI, Antigravity), `/bob-init` parallel warm-boots the persona subagents and the conductor resumes them across turns with their context intact. `bobp update` always overwrites the 30 persona files; subagents with other names are left alone.
  - If the root `.gitignore` hides `.claude/agents/`, `.codex/agents/` or `.gemini/agents/` (Claude cannot see ignored agents), install and update append lines that un-ignore them and print what they added. Existing lines are not changed.
- **Skills (`.agents/skills/`):** discovered automatically by Codex, Gemini CLI, Cursor, and Copilot. Personas are not skills: each subagent says **who** does the work and points at one role skill (`swe`, `devops`, `qa`, `sec`, `lead`, `pm`, `sm`, `doc`, `user`, `prompt`) that says **how**. Claude Code reads the personas from `.claude/agents/` and loads skills from `.agents/skills/` on demand. `bobp update` removes the persona skill folders older versions installed (only the ones it owns).
- **Root instructions (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`):** `bobp install` / `bobp update` write the full Bob Protocol operating rules directly to root `AGENTS.md` (single source; older layout rules files are cleaned up on update) and generate thin root `CLAUDE.md` and `GEMINI.md` `@AGENTS.md` import stubs so Claude Code, Gemini CLI, Codex, Cursor, and Copilot all load the same rules natively. `bobp` owns all three root files and overwrites them on every install/update, printing a recovery notice when an existing file is replaced (preview first with `bobp install --dry-run` or `bobp update --dry-run`); keep project-specific facts in `agents/PROJECT.md`, which `bobp` never rewrites.
- **Compact-blocking hooks (`.claude/settings.json`, `.gemini/settings.json`, `.codex/hooks.json`):** `bobp install` and `bobp update` non-destructively merge project-local hook configs invoking `bobp block-compact` (`PreCompact` + `Stop --on-stop` for Claude Code, `PreCompress` + `compressionThreshold: 0.99` for Gemini CLI, `PreCompact` for Codex CLI) to block `/compact` and direct `/pack` → `/clear` → `/unpack`. Unrelated user keys/hooks are preserved and these files are excluded from `agents/.bobp-inventory`.
- **bobp permission allow rules (`.claude/settings.local.json`):** `bobp install` and `bobp update` merge `Bash(bobp *)` and `PowerShell(bobp *)` into `permissions.allow` of this per-user, git-ignored file (never the shared `.claude/settings.json`), keeping existing entries, never duplicating, and leaving a file with invalid JSON unchanged with a warning. It is not inventoried or diffed.

## What's in here

- **`bobp/tools/`** — the actual implementation: concurrency-safe posting to
  `CHAT.md` (stdlib `fcntl.flock` on POSIX / `msvcrt.locking` on Windows
  Drop-and-Drain leader election with auto-cleaned `agents/.chat-inbox/`),
  rendering the Mermaid chat diagram, conflict-safe merging of timestamped
  Markdown logs (`bobp merge`, plus opt-in Git merge driver), compact-blocking
  hooks (`bobp block-compact`), prerequisite checking and safe non-cwd tool
  discovery (`bobp doctor`, `_tools.py`), installing skills, root rules, and
  persona subagents, the `make` output filter, TL;DR tooling, session tracing,
  and persona evaluation.
- **`bobp/templates/`** — the redistributable Bob Protocol scaffolding
  (persona `PERSONA.md` files, role and shared skills, document templates) that
  `bobp install` copies into a target project. See
  [`BOB_PROTOCOL.md`](bobp/templates/agents/docs/BOB_PROTOCOL.md) for what the
  protocol itself provides once installed.
- **`agents/`** (repo root) — this project dogfoods its own framework: Bob
  Protocol is installed into `bob_protocol` itself, so the personas
  (Neo, Trin, Morpheus, Oracle, …) have real state and chat history here,
  same as any other project that installs `bobp`. This is the *live*
  instance, not the template — don't confuse it with
  `bobp/templates/agents/`, which is the generic, reusable source that
  ships in the package.

## Bob Protocol Overview

Bob Protocol coordinates autonomous, multi-agent software engineering through specialized personas and structured SDLC loops:

- **The Team (10 Personas)**: **Neo** (Senior SWE), **Morpheus** (Tech Lead), **Trin** (QA Guardian), **Oracle** (Knowledge Officer), **Mouse** (Scrum Master), **Cypher** (Product Manager), **Bob** (Prompt Engineer), **Smith** (Expert User & UX Advocate), **Tank** (DevOps Engineer), **Switch** (Security Engineer).
- **Planning Loops (Strategic Scoping)**: `*plan epic` (*Shape Up* / *Inspired*), `*plan story` (*User Story Mapping* / *Agile Estimating*), `*plan sprint` (*The Scrum Guide*).
- **Work Loops (Tactical Execution)**: `*impl` (TDD — *Beck*), `*fix` (Surgical diagnosis & fix — *Agans*), `*refactor` (Two-Hats behavioral parity — *Fowler*), `*spike` (Disposable exploration — *XP Installed*), `*uat` (User acceptance testing — *Crispin & Gregory*), `*deploy` (Continuous delivery & smoke test — *Humble & Farley*).
- **Loop Conductor (`*bloop`)**: Autonomous multi-persona execution engine with strict anti-loop guards (max 2 failures $\rightarrow$ Oracle $\rightarrow$ user escalate) and context budgeting (`/pack` $\rightarrow$ `/clear` $\rightarrow$ `/unpack`).
- **Templates & Review Rubrics**: Standardized artifact templates and binary quality checks cataloged in [`agents/templates/ARTIFACTS.md`](agents/templates/ARTIFACTS.md) (stories, architecture, domain model, tasks, ADRs, SDLC, `mise.toml`/`Taskfile.yml`/`Makefile`, security reviews, test strategies, UAT plans, lessons, and persona skills).

See **[agents/docs/STARTUP.md](agents/docs/STARTUP.md)** for LLM session startup instructions, **[agents/docs/WALKTHROUGH.md](agents/docs/WALKTHROUGH.md)** for a complete step-by-step tutorial, and **[agents/docs/SHORTHAND_GUIDE.md](agents/docs/SHORTHAND_GUIDE.md)** for the complete trigger reference.

## Development

```bash
uv sync --python 3.15 --locked --extra dev
uv run bobp make test   # captured project test run
uv run bobp make install-hooks    # enable the gitleaks pre-commit hook (once per clone)
uv run bobp make security-scan     # secrets + dependency audits
uv run bobp make release           # tag v<version> and publish via GitHub Release to PyPI
```

See [docs/SDLC.md](docs/SDLC.md) for the full toolchain, gates, and release process.

## Documentation and guides

- [Startup guide](agents/docs/STARTUP.md) — initialize or resume a Bob Protocol session
- [Shorthand guide](agents/docs/SHORTHAND_GUIDE.md) — command and skill trigger reference
- [Walkthrough](agents/docs/WALKTHROUGH.md) — build an example application with the workflow
- [Persona evaluation](agents/docs/PERSONA_EVALUATION.md) — setup, run, and review persona eval suites
- [Fixed workflow benchmarks](docs/BENCHMARK.md) — offline Promptfoo demo, explicit matrices, nullable evidence and live prerequisites
- [SDLC](docs/SDLC.md) — toolchain, quality gates, and change lifecycle
- [Protocol overview](bobp/templates/agents/docs/BOB_PROTOCOL.md) — framework scaffolding shipped by `bobp`

Fixed workflow benchmarks extend the existing `persona-eval` pipeline. The
credential-free demo uses real pinned Promptfoo with synthetic transport;
Windows supports preparation, workflow/scanner evidence and reports, with
candidate correctness explicitly unavailable. Genuine Linux correctness and
containment acceptance remain blocked by namespace EPERM. SEC-025's code correction
is independently closed, and Windows source-copy conformance passed at the final
2026-12-19 checkpoint. See the benchmark guide for exact prerequisites,
commands and evidence limits. No paid benchmark or model superiority is claimed.

## License

GPLv3 — see [LICENSE](LICENSE).
