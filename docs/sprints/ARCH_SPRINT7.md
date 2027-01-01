# Architecture Document: Sprint 7 — Multi-Harness Compact Blocking & `/prep-clear` → `/clear` → `/resume`

> **Sprint record (2027-01-01).** For current project behavior, see the [protocol guide](../../agents/docs/BOB_PROTOCOL.md) and [SDLC](../SDLC.md).

*   **Status**: Draft — awaiting Smith Gate 2 and Switch Gate 2b
*   **Author**: Morpheus
*   **Last Updated**: 2026-12-16
*   **Scope**: Sprint 7 Architecture (`docs/sprints/USER_STORIES_SPRINT7.md`)

---

## 1. Executive Summary & System Overview

Sprint 7 prevents AI coding harnesses (**Claude Code**, **Gemini CLI**, and **OpenAI Codex CLI**) from silently compacting or compressing conversation context — which degrades loaded Bob Protocol skills and breaks active work threads — while standardizing `/prep-clear` → `/clear` → `/resume` as the fast, zero-loss low-context recovery workflow.

### Core Architectural Principle: DRY Across All Three Harnesses
1. **One hook command (`bobp block-compact`):** All three harnesses invoke the exact same `bobp` subcommand (`bobp/tools/block_compact.py`). Zero per-harness shell scripts, zero duplicated directives, zero filesystem I/O, and zero `stdin` reads.
2. **One data-driven harness config manager (`bobp/tools/_hook_layout.py`):** A single declarative specification table (`HARNESS_HOOK_SPECS`) drives preflight validation, non-destructive JSON merging, idempotency checks, `--dry-run` planning, and `bobp diff` drift reporting across `.claude/settings.json`, `.gemini/settings.json`, and `.codex/hooks.json`, reusing shared safe-I/O primitives from `bobp/tools/_common.py` and `bobp/tools/_skill_layout.py`.
3. **One recovery skill (`resume`):** A standalone packaged skill (`bobp/templates/agents/skills/resume/SKILL.md.txt` → `.agents/skills/resume/SKILL.md`, bringing the packaged skill catalog from **33 to 34** skills — note: actual repository count verified in `bobp/templates/agents/skills/` is 33 today, matching `docs/SDLC.md` §7) owns cold-start recovery. Both root `AGENTS.md` (generated from `ROOT_AGENTS_POINTER_TEXT` in `bobp/tools/_skill_layout.py`) and `init` delegate `/resume` / `*resume` to it rather than duplicating recovery steps.

### Goals & Non-Goals
* **Goals:**
  * Block compaction deterministically across Claude Code (`PreCompact`), Gemini CLI (`PreCompress`), and OpenAI Codex CLI (`PreCompact`) via `bobp block-compact`.
  * Set harness-native auto-compaction brakes (`env.DISABLE_AUTO_COMPACT = "1"` for Claude Code; `model.compressionThreshold = 0.99` for Gemini CLI) non-destructively in project-local config files.
  * Keep `bobp install`, `bobp update` (with `--dry-run`), `bobp diff`, and `.gitignore` un-ignore handling idempotent, atomic, and fail-closed on hostile or malformed trees.
  * Ship the `resume` skill and scrub `/compact` workflow recommendations across packaged skills and docs, with an automated regression guard.
* **Non-Goals:**
  * Never read or write outside `<target>` (zero global/home-directory edits such as `~/.claude`, `~/.gemini`, or `~/.codex`).
  * Never auto-invoke `/clear` (user-only TUI command) or auto-trust Codex hooks (Codex requires explicit user approval via `/hooks`).
  * Never introduce new runtime dependencies, languages, or Make targets.

---

## 2. System Context & Boundaries

```mermaid
flowchart LR
    User["Developer / Project Maintainer"]
    Harnesses["AI Harnesses (Claude Code / Gemini CLI / Codex CLI)"]
    CLI["bobp CLI (bobp/cli.py)"]
    HookCmd["bobp block-compact (zero I/O, exit 2)"]
    Manage["bobp install / update / diff (_bob_manage.py)"]
    HookLayout["Harness Config Engine (_hook_layout.py)"]
    ProjectFS["Target Project Tree (<dir>/.claude, .gemini, .codex, .agents, .gitignore)"]

    User -->|"install / update / diff"| CLI
    CLI --> Manage
    Manage --> HookLayout
    HookLayout -->|"SEC-005/006 safe read & atomic write"| ProjectFS

    Harnesses -->|"PreCompact / PreCompress hook"| HookCmd
    HookCmd -->|"stderr directive + exit 2 (stdout empty)"| Harnesses
    User -->|"/prep-clear -> /clear -> /resume"| Harnesses
```

### Trust & Boundary Definitions
1. **Untrusted Project Tree Boundary (`<target>`):** Any target project passed to `bobp install`, `bobp update`, or `bobp diff` may be a freshly cloned, unreviewed repository. All directories (`.claude`, `.gemini`, `.codex`) and files (`.claude/settings.json`, `.gemini/settings.json`, `.codex/hooks.json`, `.gitignore`) are treated as untrusted input:
   * Never traverse symlinks on parent chains or leaf files (`os.lstat` + `O_NOFOLLOW | O_NONBLOCK`, `fstat` `S_ISREG`).
   * Enforce a strict `256 KiB` (`MAX_CONFIG_BYTES`) read cap on harness JSON configs.
   * Sanitize all echoed file paths and error strings via `printable()` (SEC-007).
   * Write atomically via `write_text_safely()` (SEC-006: `O_CREAT | O_EXCL | O_NOFOLLOW` temp file + `os.replace`, preserving permissions).
2. **Untrusted Hook Input Boundary (`stdin` on `bobp block-compact`):** Harnesses pipe arbitrary JSON event payloads to hook commands on `stdin`. `bobp block-compact` **never reads `stdin`**, never executes or interpolates input, never touches the filesystem, and bypasses `_version_check` (so even a hostile `agents/.bobp-inventory` symlink/FIFO cannot hang or pollute `stderr`).
3. **Project-Local Boundary:** Zero reads or writes occur outside `<target>`. Global harness configs (`~/.claude`, `~/.gemini`, `~/.codex`) are strictly out of bounds.

---

## 3. Component & Container Architecture

### Component Inventory

| Component | Path | Responsibility | Inputs | Outputs |
|---|---|---|---|---|
| **CLI Dispatcher** | `bobp/cli.py` | Register `"block-compact"` in `SUBCOMMANDS` so it is discoverable in `bobp --help` and lazily dispatched. | `argv` | Delegates to `bobp.tools.block_compact:main` |
| **Version Check Guard** | `bobp/tools/_version_check.py` | Skip version-stamp check for `"block-compact"` (`SKIP_SUBCOMMANDS`) so hook `stderr` stays single-purpose and zero-I/O. | `subcommand` | Early return (no filesystem access, no `stderr` line) |
| **Compact-Block Hook Command** | `bobp/tools/block_compact.py` | Single DRY hook target for all 3 harnesses. Handles `-h`/`--help` (exit `0`) and emits fixed action-first `stderr` directive + exit `2` on normal invocation. | CLI flags only (`stdin` ignored) | `stderr` directive, empty `stdout`, exit `0` or `2` |
| **Shared Safe-I/O Primitives** | `bobp/tools/_common.py` | Host shared `check_dir_chain()`, `read_regular_safe()`, and existing `write_text_safely()` (extracted from `_subagent_layout.py` to avoid duplication across layout modules). | `(root, rel_parts/rel_path, max_bytes)` | Verified dir chain / UTF-8 text or `None` / atomic write |
| **Harness Hook Config Engine** | `bobp/tools/_hook_layout.py` | Data-driven `HARNESS_HOOK_SPECS` + `preflight()`, `place_hooks()`, `diff_hooks()`, and `codex_trust_notice()` for `.claude/settings.json`, `.gemini/settings.json`, `.codex/hooks.json`. | `(target, dry_run)` | `list[Action]`, `list[str]` diff lines, or `HookLayoutError` |
| **Project Manager Integration** | `bobp/tools/_bob_manage.py` | Wire `_hook_layout.preflight()` into `_preflight()`, `_hook_layout.place_hooks()` into `_update()`, `_hook_layout.MANAGED_RELPATHS` into unified `fix_gitignore()`, once-per-run Codex `/hooks` notice, and `_hook_layout.diff_hooks()` into `diff()`. | `target`, `dry_run` | Rendered plan/apply summary, `.gitignore` updates, diff report |
| **Unified `.gitignore` Un-ignore** | `bobp/tools/_subagent_layout.py` | Extend `fix_gitignore(project, dry_run=..., extra_paths=...)` so a single pass un-ignores both generated subagent dirs and managed hook/settings files when hidden by root `.gitignore` rules (e.g., `.claude/*`). | `(project, dry_run, extra_paths)` | `(rules_added, warning)` |
| **Root `AGENTS.md` Pointer** | `bobp/tools/_skill_layout.py` | Update `ROOT_AGENTS_POINTER_TEXT` to route `/resume` and `*resume` directly to `.agents/skills/resume/SKILL.md` (bypassing fresh-session `init`). | Constant string | Synced root `AGENTS.md` via `bobp update` |
| **Packaged `resume` Skill & Template Scrub** | `bobp/templates/agents/skills/resume/SKILL.md.txt` & updated templates | Define fast cold-start `/resume` recovery with empty-checkpoint fallback; scrub `/compact` recommendations from `prep-clear`, `init`, `bob-protocol`, `bloop`, `prompt`, `BOB_AGENTS.md`, `WALKTHROUGH.md`. | Packaged templates | Synced `.agents/skills/` and `agents/` docs via `bobp update .` |

### Data-Driven Harness Specification (`HARNESS_HOOK_SPECS`)

All three harnesses share one uniform hook-group JSON structure (`{"hooks": [{"type": "command", "command": "bobp block-compact"}]}`), parameterized by a frozen `HarnessHookSpec` dataclass:

| Harness | Config Path | Hook Event | Extra Enforced Settings | Special Notice |
|---|---|---|---|---|
| `claude` | `.claude/settings.json` | `PreCompact` | `("env", "DISABLE_AUTO_COMPACT", "1")` | None |
| `gemini` | `.gemini/settings.json` | `PreCompress` | `("model", "compressionThreshold", 0.99)` | None |
| `codex` | `.codex/hooks.json` | `PreCompact` | `()` | Once-per-run `/hooks` trust notice |

---

## 4. Runtime Interaction & Critical Flows

### Flow 1: Harness Triggers Compaction (`bobp block-compact`)
1. User or harness auto-compaction triggers `PreCompact` (Claude Code / Codex CLI) or `PreCompress` (Gemini CLI).
2. Harness spawns `bobp block-compact` (possibly piping a JSON payload to `stdin`).
3. `bobp/cli.py` sees `"block-compact"` in `SKIP_SUBCOMMANDS` → skips `_version_check.check()`.
4. `bobp/tools/block_compact.py:main()` parses `argv` via `argparse` (no required args; `-h`/`--help` prints usage + exit codes and exits `0`).
5. Without reading `stdin` or touching the filesystem, `main()` writes the fixed action-first directive to `sys.stderr`, leaves `sys.stdout` empty, and exits with status `2`.
6. Harness intercepts exit `2`, aborts compaction, and displays the directive so the user/agent executes `/prep-clear` → `/clear` → `/resume`.

### Flow 2: `bobp install <dir>` / `bobp update [--dry-run] <dir>`
1. **Fail-Closed Preflight (Zero Writes Yet):** `_bob_manage._preflight(target, tmpl)` runs:
   * `_subagent_layout.compile_subagents(tmpl)`
   * `_skill_layout.preflight(target)`
   * `_subagent_layout.preflight(target)`
   * `_hook_layout.preflight(target)` — validates `.claude`, `.gemini`, `.codex` dir chains, checks each existing config file via `O_NOFOLLOW | O_NONBLOCK` + `S_ISREG` + `256 KiB` cap, parses JSON, verifies object root and container types (`hooks`, `hooks.<event>`, `env`, `model`).
   * **On any error:** raises `HookLayoutError` → `_exit_on_layout_error()` prints a single actionable sanitized error to `stderr` and exits `1`. **Zero files in the project are modified.**
2. **Plan / Apply:** `_hook_layout.place_hooks(target, dry_run=dry_run)` iterates `HARNESS_HOOK_SPECS` in deterministic order (`claude`, `gemini`, `codex`):
   * If file is absent: builds minimal compliant JSON dict; appends `Action("create", rel_path, "Bob Protocol compact-blocking hook")`; if not `dry_run`, creates parent dir and writes via `write_text_safely()`.
   * If file exists: checks semantic compliance (`_missing_or_mismatched(data, spec)`).
     * If compliant (all required settings match and hook command is present): returns **no `Action`** and **does not rewrite the file** (preserving user formatting/key order and guaranteeing 100% idempotency).
     * If non-compliant: merges only missing/mismatched Bob Protocol keys and appends the hook group if absent (preserving all unrelated user keys, `env`/`model` entries, and existing hooks); appends `Action("replace", rel_path, "merge Bob Protocol compact-blocking hook")`; if not `dry_run`, writes atomically via `write_text_safely()`.
3. **Unified `.gitignore` Un-ignore:** `_subagent_layout.fix_gitignore(target, dry_run=dry_run, extra_paths=_hook_layout.MANAGED_RELPATHS)` checks whether root `.gitignore` hides any subagent directory OR any managed hook config file (for example, `.claude/*` in this very repo hides `.claude/settings.json` even when `!.claude/agents/` is already present). Appends only the minimal negation rules needed (e.g., `!.claude/settings.json`), never rewriting existing lines and never touching a symlinked `.gitignore`.
4. **Output & Once-Per-Run Codex Notice:**
   * `_skill_layout.render(actions, dry_run=dry_run)` prints `+`/`~` entries and planned/future tense in `--dry-run` (`Plan: X to add, Y to change, Z to destroy.`) vs applied tense on real runs (`Apply complete: ...`).
   * Prints the Codex `/hooks` trust notice **once per run** (when `.codex/hooks.json` is created/updated or on `install`), clearly explaining *what* to run (`/hooks`) and *why* (Codex requires explicit user trust before executing project hooks).

### Flow 3: `bobp diff <dir>`
1. `_bob_manage.diff(target)` runs existing checks plus `_hook_layout.diff_hooks(target)`.
2. For each spec in `HARNESS_HOOK_SPECS`:
   * Missing file → `Only in template: <rel_path>`
   * Symlink, non-regular, oversized, invalid UTF-8, invalid JSON, non-object root, or wrong container type → `Files differ: <rel_path> (<concise sanitized reason>)`
   * Semantically non-compliant → `Files differ: <rel_path> (missing/mismatched: <comma-separated keys/hooks>)`
   * Semantically compliant → emits nothing (clean).

### Flow 4: Low-Context Recovery (`/prep-clear` → `/clear` → `/resume`)
1. Agent proactively warns user when context gets low; user runs `/prep-clear`.
2. `prep-clear` flushes `agents/<persona>/state.md`, logs `*checkpoint` to `agents/CHAT.md`, and directs user to run `/clear` then `/resume` (or `*resume`).
3. User runs `/clear` in the harness TUI, then invokes `/resume` (or `*resume`).
4. Root `AGENTS.md` routes `/resume` / `*resume` directly to `.agents/skills/resume/SKILL.md` (skipping full `init` greetings/cards/test runs).
5. `resume` reads `agents/CHAT.md` tail + `agents/PROJECT.md`, loads `agents/<persona>/state.md`, posts `*resume` to `agents/CHAT.md`, and resumes from `## Next Steps`.
6. **Empty-checkpoint fallback:** If `agents/CHAT.md` or the referenced `state.md` is missing/unreadable or has no checkpoint/pending handoff, `resume` explicitly tells the user no checkpoint was found and hands off to `init` (or asks for direction).

---

## 5. Interface & Contract Specifications

### 5.1 CLI Subcommand: `bobp block-compact`
* **Command:** `bobp block-compact [-h | --help]`
* **Parameters / Flags:**
  * `-h, --help`: Print usage, description, and exit codes to `stdout`; exit `0` (side-effect-free).
  * Any unrecognized flag/argument: `argparse` error to `stderr`; exit `2` (no traceback).
* **Normal Invocation Output Contract:**
  * `stdout`: empty (`""`, 0 bytes).
  * `stderr`:
    ```text
    Compaction is disabled by Bob Protocol (compacting degrades loaded skills and breaks active work threads).

    Do this instead:
      1. Run /prep-clear to save your persona checkpoint to agents/<persona>/state.md and agents/CHAT.md.
      2. Run /clear to reset the context window cleanly.
      3. Run /resume (or *resume) to restore your checkpoint and continue immediately.
    ```
  * **Exit codes:**
    * `0` — Help displayed (`-h` / `--help`).
    * `2` — Compaction blocked (normal hook invocation) or invalid usage.
* **Discoverability:** Listed in `bobp --help` under `subcommands:` (alphabetically via `SUBCOMMANDS` in `bobp/cli.py`).

### 5.2 Managed Project-Local Harness JSON Contracts

**`.claude/settings.json` (minimum Bob Protocol entries):**
```json
{
  "env": {
    "DISABLE_AUTO_COMPACT": "1"
  },
  "hooks": {
    "PreCompact": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "bobp block-compact"
          }
        ]
      }
    ]
  }
}
```

**`.gemini/settings.json` (minimum Bob Protocol entries):**
```json
{
  "model": {
    "compressionThreshold": 0.99
  },
  "hooks": {
    "PreCompress": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "bobp block-compact"
          }
        ]
      }
    ]
  }
}
```

**`.codex/hooks.json` (minimum Bob Protocol entries):**
```json
{
  "hooks": {
    "PreCompact": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "bobp block-compact"
          }
        ]
      }
    ]
  }
}
```

### 5.3 Merge Precedence & Idempotency Contract
* **Unrelated keys and hooks:** Preserved verbatim (all top-level keys, sibling keys inside `env`/`model`/`hooks`, and other hook entries inside `PreCompact`/`PreCompress`).
* **Owned Bob Protocol keys (`env.DISABLE_AUTO_COMPACT`, `model.compressionThreshold`):** Enforced declaratively on `install`/`update` to `"1"` and `0.99` respectively (see ADR-S7-3).
* **Hook entry matching:** A hook is considered present if `hooks[event]` contains any dict group whose `"hooks"` list contains a dict with `{"type": "command", "command": "bobp block-compact"}`. When already present and extra settings match, the file is **not rewritten** (zero actions, zero reformatting).
* **Serialization on write:** `json.dumps(merged, indent=2) + "\n"` written atomically via `write_text_safely()`.

### 5.4 Codex Trust Notice (Once Per Run)
Printed once at the end of `bobp install` / `bobp update` output (and phrased in informational/future tense in `--dry-run`):
> `Note (Codex): OpenAI Codex CLI requires explicit user trust before project hooks in .codex/hooks.json execute. Run /hooks in Codex to review and approve the PreCompact hook.`

---

## 6. Cross-Cutting Concepts & Resilience

### Failure Modes & Error Handling

| Failure Mode | Trigger / Condition | System Behavior | User / Client Impact | Blast Radius |
|---|---|---|---|---|
| **Malformed JSON in harness config** | Syntax error in `.claude/settings.json`, `.gemini/settings.json`, or `.codex/hooks.json` | `_hook_layout.preflight()` fails before any write; raises `HookLayoutError` with path, `line X, col Y`, untouched guarantee, and recovery step. | Clear `stderr` error, exit `1`; file and entire project untouched. | Zero writes (all-or-nothing preflight) |
| **Non-object root or wrong container type** | Root is `[]`/scalar, or `hooks`/`env`/`model` is not a dict, or `hooks.<event>` is not a list | Preflight fails closed before any write with actionable error naming file, offending key, untouched guarantee, and recovery step. | Clear `stderr` error, exit `1`; project untouched. | Zero writes |
| **Symlink or non-regular file (FIFO/dir/device)** | `.claude`, `.gemini`, `.codex`, or any target JSON file is a symlink or non-regular file (SEC-005) | `os.lstat` / `O_NOFOLLOW \| O_NONBLOCK` + `S_ISREG` rejects immediately without following or blocking; raises `HookLayoutError` with untouched guarantee and recovery step. | Clear `stderr` error, exit `1`; zero hang, symlink target untouched. | Zero writes |
| **Oversized config file (>256 KiB)** | Cloned repo ships multi-MB `.claude/settings.json` | Bounded read caps at `256 KiB + 1`; preflight rejects with size-limit error. | Clear `stderr` error, exit `1`; bounded memory/time. | Zero writes |
| **Hostile `stdin` or broken inventory on `bobp block-compact`** | Harness pipes huge/malformed/unclosed `stdin`; `agents/.bobp-inventory` is a symlink/FIFO or missing | `block-compact` never reads `stdin` and skips `_version_check`; emits fixed `stderr` directive and exits `2`. | Instant exit `2` with clean directive; never hangs or leaks `stdin`. | Isolated to hook process |
| **Symlinked `.gitignore`** | Target project has `.gitignore` as a symlink | `fix_gitignore()` leaves `.gitignore` untouched and prints existing warning; rest of install/update succeeds. | Warning printed; symlink target untouched. | Isolated to `.gitignore` |
| **Empty/missing checkpoint on `/resume`** | `agents/CHAT.md` or `agents/<persona>/state.md` missing or has no checkpoint | `resume` skill reports clearly that no saved checkpoint was found and hands off to `init` or asks user for direction. | No guessed/stale actions executed. | Isolated to session startup |

### Security & Privacy
* **Trust / access boundaries:** Reuses SEC-005 (`O_NOFOLLOW | O_NONBLOCK`, `S_ISREG`, bounded read), SEC-006 (`write_text_safely` atomic `O_EXCL` temp + `os.replace`), and SEC-007 (`printable()` control-char stripping on all echoed paths/errors).
* **No command injection / no shell interpolation:** Hook command is a static constant (`"bobp block-compact"`); `block_compact.py` never reads or evaluates `stdin` or environment variables.
* **No inventory deletion risk:** The 3 shared harness config files are **not** added to `agents/.bobp-inventory`'s auto-delete sections, guaranteeing `bobp` never deletes user-owned harness settings files on future upgrades.
* **Sensitive data:** None — harness configs contain only hook/threshold settings; `bobp` never reads or logs credentials, API keys, or home-directory files.

### Traceability to Smith's Gate 1 HCI Notes
1. **Action-first `stderr` directive:** Fixed 5-line directive in §5.1 leads with *why* blocked and numbered `/prep-clear` → `/clear` → `/resume` steps; empty `stdout`; zero tracebacks.
2. **Discoverability & `--dry-run` tense:** `"block-compact"` registered in `bobp/cli.py` `SUBCOMMANDS` (appears in `bobp --help`); `bobp block-compact --help` documents exit `0` vs `2`; `--dry-run` uses `_skill_layout.render(..., dry_run=True)` planned/future tense (`Plan: ...`, `Lines to append to .gitignore:`, `Dry-run complete. No files were modified.`).
3. **Merge precedence & concise `bobp diff`:** Declarative enforcement of Bob Protocol keys (`DISABLE_AUTO_COMPACT`, `compressionThreshold`) with verbatim preservation of all user keys/hooks (§5.3); semantic no-op avoids unnecessary rewrites; `bobp diff` reports file-scoped missing/mismatched entries (§4 Flow 3).
4. **Once-per-run Codex `/hooks` trust notice:** Single concise note (§5.4) explaining *what* to run (`/hooks`) and *why*, printed at most once per `install`/`update` run.
5. **Actionable malformed-JSON / symlink recovery & all-or-nothing preflight:** Preflight validates all 3 files before the first write (§4 Flow 2, §6); errors name the file, exact parse/safety issue, "No files were modified" guarantee, and concrete recovery step, exiting `1`.
6. **Consistent `/resume` + `*resume` phrasing & empty-checkpoint fallback:** Standardized across `block-compact`, `prep-clear`, `resume`, `init`, `AGENTS.md`, and docs; `resume` explicitly reports missing/empty checkpoints before handing off to `init`.

---

## 7. Technical Stack & SDLC / Build Impact

* **Languages & Runtime:** Python `>=3.10,<4` (stdlib only: `argparse`, `dataclasses`, `json`, `os`, `pathlib`, `stat`, `sys`), developed on Python 3.15 via `uv`.
* **Core Libraries & Tools:** Existing `pytest` suite (`bobp make test`) and Mermaid validator (`bobp make lint`). Zero new dependencies.
* **Build-Environment Check (CRITICAL):**
  * Does this design add a new language, package manager, runtime version, or external tool? **No.**
  * Does this design add a new Make target or quality gate? **No.**
  * **Tank Phase 0 required?** **No.** (Tank only updates `docs/SDLC.md` §7 as part of `STORY-CMP-4` to reflect the 34 packaged skills and non-destructive harness config management.)
  * All changes fall under `docs/SDLC.md` §6 **Routine** change class.

---

## 8. Architectural Decisions (ADRs) & Technical Debt

### Decision Records

* **`ADR-S7-1`: Single `bobp block-compact` CLI subcommand (skipping `_version_check`)**
  * **Context:** All three harnesses need a compact-blocking hook command that exits `2` with a recovery directive on `stderr`, without shipping per-harness shell scripts or polluting `stdout`/`stderr`.
  * **Decision:** Add `bobp block-compact` (`bobp/tools/block_compact.py`), registered in `bobp/cli.py` `SUBCOMMANDS` and added to `_version_check.SKIP_SUBCOMMANDS`. It ignores `stdin`, performs zero filesystem I/O, writes only the fixed directive to `stderr`, and exits `2` (`0` for `-h`/`--help`).
  * **Alternatives Considered:** (a) Project-local shell scripts under `.agents/hooks/` — rejected (cross-platform/permission friction, duplicates logic, requires executable bits). (b) Inline `python -c` in JSON — rejected (brittle quoting, unreadable in `settings.json`, hard to update). (c) Running `_version_check` on `block-compact` — rejected (pollutes hook `stderr` and introduces filesystem reads on every compaction event).
  * **Consequences:** Single source of truth for the directive; instantaneous, side-effect-free execution; requires `bobp` on `PATH` (already a `compatibility` requirement of all Bob Protocol skills).

* **`ADR-S7-2`: Data-driven `bobp/tools/_hook_layout.py` reusing shared `_common.py` safe-I/O primitives**
  * **Context:** Three harness config files share the same safety constraints (SEC-005/006/007), JSON merge semantics, `--dry-run` `Action` reporting, and `diff` checks, differing only in file path, hook event name, and optional settings.
  * **Decision:** Extract `_check_dir_chain` and `_read_regular_safe` from `_subagent_layout.py` into `bobp/tools/_common.py`, and implement `bobp/tools/_hook_layout.py` driven by a single `HARNESS_HOOK_SPECS` tuple. Reuse `_skill_layout.Action`, `_skill_layout.printable`, and `_common.write_text_safely`.
  * **Alternatives Considered:** Separate per-harness handlers or duplicating safe-read logic inside `_hook_layout.py` — rejected (violates DRY and risks security-check drift).
  * **Consequences:** Adding a fourth harness in the future is a single `HarnessHookSpec` entry; all layout modules share one audited SEC-005/006 implementation.

* **`ADR-S7-3`: Declarative enforcement of Bob Protocol keys + semantic no-op on compliant files**
  * **Context:** Existing projects may already have `.claude/settings.json` or `.gemini/settings.json` with custom keys, formatting, or older compaction settings (e.g., `compressionThreshold: 0.5`).
  * **Decision:** `bobp install`/`update` declaratively enforces `env.DISABLE_AUTO_COMPACT = "1"` (Claude) and `model.compressionThreshold = 0.99` (Gemini) alongside the `bobp block-compact` hook entry, while preserving all unrelated keys and hooks verbatim. When a file is already semantically compliant, `bobp` performs **no write** (preserving user formatting/key order).
  * **Alternatives Considered:** `setdefault` (never overwrite user values) — rejected because a stale `"DISABLE_AUTO_COMPACT": "0"` would silently break compact blocking and contradict `bobp diff`. Always reformatting JSON — rejected because it creates noisy git diffs on user files.
  * **Consequences:** Predictable `bobp diff` parity and 100% idempotent `bobp update`, with minimal churn on user-edited JSON files.

* **`ADR-S7-4`: All-or-nothing preflight validation for harness JSON configs**
  * **Context:** A user may have a hand-edited `.claude/settings.json` with a JSON syntax error or a cloned repo may plant a symlinked `.codex/hooks.json`.
  * **Decision:** Run `_hook_layout.preflight(target)` inside `_bob_manage._preflight()` before any write begins. On any safety or JSON error, abort with exit `1`, zero files modified, and an actionable error naming path, issue, untouched guarantee, and recovery step.
  * **Alternatives Considered:** Warn-and-skip broken config files while updating the rest — rejected because partial success hides broken compact protection and violates the fail-closed preflight model used by `_skill_layout` and `_subagent_layout`.
  * **Consequences:** Strong atomic-batch guarantee for users; zero silent degradation.

* **`ADR-S7-5`: Single-pass `.gitignore` un-ignore covering both subagents and managed hook configs**
  * **Context:** Real projects (including this repository's `.gitignore` with `.claude/*` + `!.claude/agents/`) can hide `.claude/settings.json` even when `.claude/agents/` is already un-ignored.
  * **Decision:** Extend `_subagent_layout.fix_gitignore()` to accept `extra_paths=_hook_layout.MANAGED_RELPATHS` so a single pass evaluates and appends minimal negation rules (e.g., `!.claude/settings.json`) without duplicating `!<top>/` / `<top>/*` lines or hiding previously visible files.
  * **Alternatives Considered:** A second `.gitignore` pass inside `_hook_layout.py` — rejected (could emit duplicate `!<top>/` + `<top>/*` blocks and duplicate `.gitignore` warning logic).
  * **Consequences:** Clean, idempotent `.gitignore` updates across all managed harness files.

* **`ADR-S7-6`: Standalone `resume` skill with delegation from `AGENTS.md` and `init` (33 → 34 skills)**
  * **Context:** Post-`/clear` recovery was previously embedded as "Mode B" inside `init/SKILL.md`, making `/resume` undiscoverable as a dedicated skill and coupling it to fresh-session startup overhead.
  * **Decision:** Create `bobp/templates/agents/skills/resume/SKILL.md.txt` (installed to `.agents/skills/resume/SKILL.md`), update `ROOT_AGENTS_POINTER_TEXT` in `bobp/tools/_skill_layout.py` to route `/resume`/`*resume` directly to it, and have `init/SKILL.md.txt` Mode B delegate to `resume`. Standardize all protocol skills/docs on `/prep-clear` → `/clear` → `/resume` and add an automated test guarding against `/compact` workflow recommendations.
  * **Alternatives Considered:** Keep recovery inline in `init` and duplicate it in `resume` — rejected (violates DRY and invites instruction drift).
  * **Consequences:** Fast, discoverable `/resume` skill with one authoritative recovery procedure; packaged skill count becomes **34** (verified from current 33 in `bobp/templates/agents/skills/`).

### Acknowledged Technical Debt & Trade-offs
* **Codex `/hooks` manual trust step:** OpenAI Codex CLI intentionally requires users to approve project hooks via `/hooks` and provides no project-local config flag to disable auto-compaction. Mitigated by emitting a concise once-per-run notice on `install`/`update` and documenting it clearly.
* **JSON comments (JSONC):** Standard Python `json.loads()` does not accept JSONC comments or trailing commas. If a user's `.claude/settings.json` uses JSONC extensions, preflight fails safely with line/column diagnostics without touching the file. Acceptable trade-off to stay 100% pure Python stdlib.
