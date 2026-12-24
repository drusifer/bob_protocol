# Smith Gate 1 Review — `USER_STORIES_INSPECT_EVAL.md`

- **Date:** 2026-12-20
- **Reviewer:** Smith (HCI Expert & UX Advocate)
- **Target:** `docs/sprints/USER_STORIES_INSPECT_EVAL.md` (6 stories: `STORY-IEVAL-1`..`6`)
- **Rubric:** `STORIES` (`agents/templates/_template_USER_STORIES.md`)
- **Verdict:** **APPROVE** (`*user approve`) → handoff to `@Morpheus *lead arch inspect_eval`

## Rubric Verdict

`rubric STORIES: OUT=PASS TEST=PASS FAIL=PASS SCOPE=PASS SIZE=PASS DESIGN=PASS`

| Criterion | Score | Evidence |
| :--- | :--- | :--- |
| `OUT` | PASS | All 6 stories name a concrete beneficiary (user/maintainer, protocol maintainer, developer/CI tester) and a recognizable outcome. |
| `TEST` | PASS | Acceptance criteria across `STORY-IEVAL-1`..`6` describe observable, yes/no behaviors (deps/lock, deleted files, `null`/`N/A`, 30 test cases, 7 deterministic offline scenarios, `inspect view` readability). |
| `FAIL` | PASS | Every story specifies user-visible failure and recovery behavior: missing `bobp[evals]` install commands, unknown `persona-eval` subcommand, path/symlink/traversal refusal with no partial output, `--allow-paid` gate and isolated API failure without secret leaks, subprocess crash/timeout/cap/AST `null`, unknown scenario listing, bad log dir path error. |
| `SCOPE` | PASS | `Assumptions made for the owner` (6), `Out of Scope` (8), and `Open Questions` (3, each with owner + default) are cleanly separated and mutually consistent. |
| `SIZE` | PASS | 6 bounded, vertically sliced stories with explicit dependencies (`1` → `2`/`4` → `3` → `5` → `6`). `STORY-IEVAL-1` bundles deletion + `Makefile` + `security-scan` intentionally so no intermediate state is broken; Mouse can slice into owner-aligned tasks (`@Neo`, `@Tank`, `@Switch`). |
| `DESIGN` | PASS | Internal `bobp/eval/` module split, CLI flag grammar, and schemas remain for Morpheus; all named technologies (`inspect-ai`, `bobp[evals]`, `-I -S`, dropping Promptfoo/Node/`persona-eval`, preserving `merge_intervals` + 4-rule AST) are owner-directed or existing repo contracts. |

## Owner Decision Alignment (2026-12-20)

- `inspect-ai` under unpinned `bobp[evals]` (core stays `Jinja2>=3.1` only): **Aligned** (`STORY-IEVAL-1` AC 1–2).
- Delete Promptfoo / Node / `package-lock.json` / flat `persona_eval*.py`: **Aligned** (`STORY-IEVAL-1` AC 3).
- Drop `bobp persona-eval` (no backward compatibility): **Aligned** (Assumption 1, `STORY-IEVAL-1` AC 4 & 6, Out of Scope).
- Plain `-I -S` subprocess (no `bwrap` / Docker / WSL / `RLIMIT_NPROC` / `/usr/lib` hashing / tamper-nonce ceremony): **Aligned** (`STORY-IEVAL-4` AC 2, Out of Scope).
- No auto-installs during evals: **Aligned** (Assumption 3, `STORY-IEVAL-1` AC 5).
- No paid API runs in this sprint: **Aligned** (`STORY-IEVAL-3` AC 3, `STORY-IEVAL-5` AC 1, Out of Scope).

## Non-Blocking HCI/UX Polish Notes for Morpheus (Gate 2 / `ARCH`)

1. **`--help` & `--setup` without `bobp[evals]`:** Ensure `bobp eval --help` and setup instructions exit `0` when `inspect-ai` is absent, while evaluation actions exit non-zero without installing or touching the network and print both `pip install 'bobp[evals]'` and `uv sync --extra evals`.
2. **Exact CLI grammar & exit codes:** Lock concrete subcommands (e.g., `run` / `demo` / `report` / `setup`) and `bobp`'s `0` / `1` / `2` exit-code contract rather than leaving "exit code 2 (or clear non-zero usage error)" open.
3. **Plain-English `merge_intervals` prompt:** Avoid "endpoints", "equal-touching endpoints", and "negative endpoints"; phrase clearly (e.g., start/end integers, touching intervals like `[1, 2]` and `[2, 3]`, negative numbers, zero-length intervals like `[5, 5]`).
4. **Summary honesty & next step:** Keep `N/A` / `null` (unavailable) visibly distinct from `0` and `FAIL`, mark `mockllm/model` rows clearly per row and in the header as `SYNTHETIC`, and print the copy-pasteable `inspect view --log-dir <dir>` command at the end of runs.
5. **Snapshot layout expectations:** State explicitly whether local-directory snapshots expect the packaged `bobp/templates/` layout, an installed project layout, or both, and name exact missing relative paths in errors.
6. **Optional `persona-eval` migration hint:** Existing `bobp/cli.py` unknown-subcommand output already lists `eval` and exits `1` (satisfies AC 6). Optional extra kindness: do not add any alias/shim, just consider naming `eval` directly in the message if low-cost.
7. **Factual note:** `typesafe-sdk` is already removed from `pyproject.toml` today (only `Jinja2>=3.1` remains); keeping AC 1 as a regression guard is fine.
