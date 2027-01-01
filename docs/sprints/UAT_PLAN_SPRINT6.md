# UAT Plan: Sprint 6 — Specialized Personas (WHO) & Role Skills (HOW)

> **Sprint record (2027-01-01).** For current project behavior, see the [protocol guide](../../agents/docs/BOB_PROTOCOL.md) and [SDLC](../SDLC.md).

- **Stories / criteria:** STORY-ROLE-1..4, `docs/sprints/USER_STORIES_SPRINT6.md`
- **Environment and build:** `main` working tree (uncommitted), bobp 0.3.1, Python 3.15, Linux
- **Date / tester:** 2026-11-28, Trin (scripted) and Smith (CLI UX)
- **Entry conditions:** all phase reviews passed; isolated scratch projects with their own `HOME`/`CODEX_HOME`
- **Exit conditions:** all scenarios pass; unresolved issues listed

## Scenarios

| ID | Criterion | Steps | Expected | Actual | Verdict |
|---|---|---|---|---|---|
| UAT-1 | ROLE-1/3 fresh install | `bobp install <dir>` | 35 skills, no persona dirs, 30 subagents | 35 skills; 10 per harness | PASS |
| UAT-2 | ROLE-3 dry run | install from `HEAD` (Sprint 5), add custom skill, `update --dry-run` | lists 10 removals, writes nothing | 10 "Would remove"; tree identical | PASS |
| UAT-3 | ROLE-3 migration | `bobp update` on the same project | owned persona dirs removed, custom kept, pointers rewritten | removed 10; custom kept; `agents/neo/SKILL.md` -> `.agents/skills/swe/SKILL.md` | PASS |
| UAT-4 | ROLE-3 idempotent | second `update`, then `diff` | no removals, clean diff | none; clean | PASS |
| UAT-5 | ROLE-3 custom collision | unowned `.agents/skills/neo/`, `update --dry-run` | skipped and reported | "Skipped ... not installed by bobp" | PASS |
| UAT-6 | ROLE-3 hostile tree | symlink and FIFO manifest; symlinked `.gemini` | error naming path, exit 1, no hang | exit 1 each | PASS |
| UAT-7 | Errors/help | missing target, bad flag, reinstall, `update --help` | actionable messages | as expected; help mentions removal and `--dry-run` | PASS |
| UAT-8 | ROLE-2/4 pointers | resolve every skill/template path in a fresh install | no dead links | none dead | PASS |
| UAT-9 | ROLE-3 evals | `persona-eval --list --json` | 11 suites | 11 | PASS |
| UAT-10 | ROLE-3 dogfood | `uv run bobp update .`, `make test`, `diff .` | green, clean | 402 passed, 2 skipped; clean | PASS |

## Results and Handoff

- **Passed / failed / blocked:** 10 / 0 / 0
- **Open issues and impact:** (1) live paid `persona-eval` not run, so subagent + role skill behavior with a real model is unverified (owner approval needed); (2) `install --force` over an old tree leaves persona dirs until the next `update` (low; Neo backlog); (3) no harness was driven interactively to confirm subagent discovery (low; owner spot check).
- **Overall verdict:** PASS for offline acceptance.
- **Handoff evidence:** `agents/chat_archive/CHAT_SPRINT_6.md`

Note: UAT-3, UAT-5 and open issue (2) predate the owner amendment (declarative update) at the end of `USER_STORIES_SPRINT6.md`; the current behavior is covered by `tests/test_role_migration.py`.
