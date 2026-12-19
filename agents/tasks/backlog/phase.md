# Backlog: unscheduled and blocked work

**Goal**: Hold open items until the user or conductor assigns them. Being listed here authorizes nothing.

## Acceptance criteria

- Each item is judged by its own task file.

## Constraints

Linux acceptance work (EVAL-8, EVAL-9, EVAL-L):

- BLOCKED: `unshare(0x10000000): Operation not permitted` (EPERM) in the WSL/Docker namespace probe; cause (kernel or container policy) undetermined. Full acceptance is on HOLD, with no waiver, launch or sprint close.
- Do not rerun an unchanged probe. A new run needs changed prerequisites and authorization.
- Do not weaken the sandbox: no privileged or security-disabled containers, no host or global installs, no candidate credentials or network.
- Skipped or simulated cases do not count as Linux evidence. Keep earlier failed evidence unchanged.

Read before that work:

- [EVAL architecture](../../../docs/sprints/ARCH_EVAL_ENHANCEMENTS.md)
- [Security review, phase 2](../../switch/reviews/2026-12-19-eval-phase2.md)
- [Gate checklist: exact cases, prerequisites and commands](../../mouse/EVAL-14-gate-checklist.md)

## Dependencies

- Each task file states its own.
