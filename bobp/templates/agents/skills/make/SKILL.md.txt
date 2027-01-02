---
name: make
description: Wrap a project's own `make <target>` with per-persona output capture (`agents/<persona>/build.out` or `build/build.out`) and bounded `--tail`/`--grep` inspection. Use when running any Makefile target via `bobp make [-v|-vv|-vvv] [-p PERSONA] <target>` instead of bare `make`.
compatibility: Requires the bobp CLI on PATH (install with uv tool install bobp or pip install bobp).
---

One-line summary: Run `bobp make [-p PERSONA] <target>` — never call bare `make`, never call `bobp.tools.make` directly, never pipe the output.

# Make Skill

## Triggers

`*make`, `*build`

## Load this BEFORE your first raw build command

If a `Makefile` exists in the repo root, check what targets it defines (or load this skill)
**before** running any raw `pytest`/`ruff`/`pylint`/`pip install`/`.venv`-or-`venv`-prefixed
command via Bash — not after one fails or after you've already piped output once. Don't wait
to discover a target exists.

## Ownership: this project's Makefile is not bob's

`bobp` does not install, generate, or modify this project's `Makefile`. There is no
`Makefile.prj`, no `Makefile.bob`, no `ifdef MKF_ACTIVE` split — just one ordinary Makefile
that belongs entirely to this project. `bobp make` is a generic wrapper that runs whatever
target you name in *that* Makefile; it has no opinion about what targets exist.

## The only correct invocation patterns

```bash
bobp make <target>                  # silent — exit code + 10-line tail; logs to build/build.out
bobp make -p neo <target>           # per-persona log at agents/neo/build.out (no parallel clobbering)
bobp make -v <target>               # show stderr live
bobp make -vv <target>              # show stderr + failure lines live
bobp make -vvv <target>             # show all output live
```

Wrapper flags (`-v`/`-vv`/`-vvv`, `-p`/`--persona`) come **before** the target (`bobp make -p neo -vv test`,
not `bobp make test -vv` and not `bobp make test V=-vv`) — `bobp make` stops parsing wrapper flags at the
first non-wrapper token so GNU make flags (`-n`, `-f`, `--`) pass straight through unchanged.

## NEVER do these things

```bash
# WRONG — bypasses capture entirely, prints straight to the terminal/context
make <target>

# WRONG — calls the implementation module directly
python -m bobp.tools.make -vv <target>

# WRONG — pipes defeat the capture and flood the context window
bobp make <target> 2>&1 | tail -20
bobp make <target> | grep error
result=$(bobp make <target>)
```

## How to inspect build output

After any `bobp make` run, the full log is at `agents/<persona>/build.out` (when `-p/--persona`
was passed) or `build/build.out` (when omitted). Inspect it with the built-in bounded flags —
do not re-run the build with pipes.

```bash
# Inspect last N lines (default 50, bounds 1..500)
bobp make -p neo --tail
bobp make -p neo --tail 30

# Search the captured log (regex unless -F; ANSI-stripped, bounded output)
bobp make -p neo --grep "error|fail" -i
bobp make -p neo --grep "AssertionError" -F -C 3
bobp make -p neo --grep "FAILED" --tail 20 --max-matches 50
```

`agents/*/build.out` is ignored by Git (`.gitignore`) and un-ignored for `rg`/`fd`-backed search
tools (root `.ignore`), so direct `rg` searches also work without polluting `git status`.
`bobp make` never posts to `agents/CHAT.md` or `agents/CHAT.diagram.md`.

## Discover available targets

This project's Makefile is not bob-managed, so there's no bob-authored `bobp make help` guarantee.
Check what the project itself defines:

```bash
bobp make help                              # if the project defines one
grep -E '^[a-zA-Z_-]+:' Makefile            # otherwise, read the target names directly
```

## What happens when you run `bobp make <target>`

1. `bobp make` shells out to `make <target>` in this project's own Makefile
2. It captures all stdout/stderr to `agents/<persona>/build.out` (with `-p/--persona`) or `build/build.out` (cleanup runs stay memory-only and leave existing persona logs intact)
3. It prints the last 10 lines when the build finishes
4. It exits with make's exit code — 0 = pass, non-zero = fail (does **not** touch `agents/CHAT.md`)

## Verbosity & Inspect reference

| Flag | What it does |
|------|--------------|
| *(none)* | 10-line tail + exit code only |
| `-v` | stderr live + 10-line tail |
| `-vv` | stderr + failure/error lines live |
| `-vvv` | all output live (large builds will be noisy) |
| `-p, --persona NAME` | Write/inspect `agents/<name>/build.out` (validated slug; rejects traversal/reserved names) |
| `--tail [N]` | Read last `N` lines (`1..500`, default `50`) without running `make` |
| `--grep PATTERN` | Search last log (regex up to 256 chars, ReDoS-checked; exit `0` even on 0 matches) |
| `-i, --ignore-case` | Case-insensitive `--grep` |
| `-F, --fixed-strings` | Literal substring `--grep` |
| `-C, --context N` | Context lines around `--grep` matches (`0..10`) |
| `--max-matches M` | Cap shown `--grep` matches (`1..200`, default `50`) |

## Adding a new target

Add a normal target to this project's own Makefile, the same way you would in any other repo —
no special `ifdef` block, no second file to keep in sync. `bobp make <target>` picks it up
automatically since it just runs `make <target>` under the hood.

## Gotchas

- **Memory-only cleanup:** `clean` and `distclean` keep only the last 10 lines in memory without creating `build/` or touching existing `agents/<persona>/build.out`. On Windows, still run `clean`/`distclean` from outside the project `.venv` (deleting a running `.exe` hits file locks).
- **Flag ordering:** Wrapper flags (`-v`, `-vv`, `-vvv`, `-p`/`--persona`) must precede the target name (`bobp make -p neo -vv test`, not `bobp make test -vv`).
- **Inspect flags are standalone:** `--tail` and `--grep` cannot be combined with a `<target>`, extra args, or `-v`/`-vv`/`-vvv`; `-i`/`-F`/`-C`/`--max-matches` require `--grep`.
- **Safe I/O:** Log writes and `--tail`/`--grep` reads refuse symlinks, junctions, and non-regular files (exit `1`), and cap read/scan/output sizes (`2 MiB` tail, `10 MiB` grep, `4096`-char scan lines, `32_768`-char stdout).
