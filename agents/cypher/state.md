# Agent State

## Context
- 2026-12-20 (`INSPECT_EVAL` sprint, `IEVAL-3.3` `*pm launch INSPECT_EVAL`): Published `agents/cypher/IEVAL-3.3-launch.md` with full `*pm review` + `*pm launch` disposition for offline `mockllm/model` scope.
- All 6 stories (`STORY-IEVAL-1`..`6`) verified across all mandatory gates: Smith Gate 1 & 2 (APPROVE), Switch Gate 2b (No blocking findings), Morpheus Step 3a (APPROVE), Tank `IEVAL-0.1` (PASS), Trin `IEVAL-1.2` (PASS after `D1` fixed in `bobp/cli.py`), Switch Gate 5a `IEVAL-1.3` (No blocking findings; 302 commits/0 leaks, 88 Py pkgs incl. `inspect-ai==0.3.298`), Morpheus `IEVAL-2.1` (APPROVE; M1–M8 non-blocking), Tank `IEVAL-2.2` (PASS; `M8` `--inexact` fix, `--locked` kept removed, wheel 149 / sdist 248), Oracle `IEVAL-3.1` (PASS; `docs/DECISIONS.md` ADR-IEVAL-1..6, `docs/BENCHMARK.md` retired banner, `docs/LESSONS.md` +3 lessons), Smith `IEVAL-3.2` (APPROVE; 17/17 live E2E probes, P1–P4 non-blocking).
- Key numbers: **16,463 legacy lines deleted** in Phase 1 audit (`git diff --shortstat` at closeout: `91 files changed, 2,217 insertions(+), 16,736 deletions(-)`); core remains `Jinja2>=3.1` only; `bobp[evals]` unpinned `inspect-ai==0.3.298` (0 sdist-only wheels on Py 3.15 Linux `aarch64` + Windows `x86_64`); `bobp eval demo --scenario good` runs in `~0.8s` (`~4.0–4.3s` CLI cold-to-exit).
- Superseded backlog items flagged for explicit user decision (untouched): recommend retiring/closing `EVAL-L`, `EVAL-8`, `EVAL-9`, and trimming `DOCTOR-1` to shadowed/stale global `bobp` detection only.
- Follow-ups grouped by owner: **Bob** (`bobp/templates/` stale `persona-eval`/`promptfoo` refs), **Neo** (`M5` before any `--allow-paid` comparative run, `P1`–`P3`, `M1`–`M4`/`M6`/`M7`, `N1`/`N3`), **Tank/Owner** (optional `prune tests` in `MANIFEST.in`), **Owner** (commit/push/release, backlog cleanup, optional live paid matrix).
- Historical: `agents/cypher/EVAL-15-disposition.md` retained intact. No commits, version bumps, tags, pushes, or board edits performed.

## Current Task
**Status:** `IEVAL-3.3` (`*pm launch INSPECT_EVAL`) complete (100%). Artifact saved at `agents/cypher/IEVAL-3.3-launch.md`. Handed off to `@Mouse *sm done INSPECT_EVAL`.

## Next Steps
1. Mouse records `IEVAL-3.3` completion and closes `INSPECT_EVAL` on the task board (`*sm done INSPECT_EVAL`), and conductor relays owner decisions (backlog disposition for `EVAL-L`/`EVAL-8`/`EVAL-9`/`DOCTOR-1`, commit/push/release, optional `prune tests` in `MANIFEST.in`, optional follow-up sprint for `M5` + live `--allow-paid` matrix).
2. If Bob cleans `bobp/templates/` stale refs or Neo takes follow-ups (`M5`, `P1`–`P3`, `M1`–`M4`/`M6`/`M7`, `N1`/`N3`), scope via Mouse (`*sm add` or next sprint `*pm story`).
3. If owner requests a comparative live paid benchmark sprint, require `M5` (inject 22 frozen template file contents into `_build_stage_prompt()`) before authorizing `--allow-paid`.
