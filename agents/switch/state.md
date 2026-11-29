# Agent State

## Context
- 2026-11-28 (Sprint 6): Sprint 6 design and phase gates: no blocking findings. SEC-001 acceptances expire 2027-01-29.
- Switch (Security Engineer, `*sec`) created 2026-10-31. Authority: runs scans and fixes vulnerable dependencies (upgrade/swap/remove); proposes patches for application source (Neo applies); Tank owns Makefile mechanism/SDLC and gitleaks standards; only the user accepts risk.
- Shared skill: `agents/skills/security/SKILL.md`. Make targets: `security-scan`, `security-scan-secrets`, `security-scan-python`, `security-scan-npm`.

- Gitleaks: `.githooks/pre-commit` + `install-hooks` target added and enabled (core.hooksPath); verified it blocks a staged fake key. Switch re-verifies this on every review.
- Templates: `_template_SECURITY_FINDING.md` (SEC-NNN) and `_template_SECURITY_REVIEW.md`; reviews go in `reviews/`, findings in `findings/`.

## Current Task
**Status:** Sprint 6 complete & launched (2026-11-28), uncommitted.

### Open findings / accepted risks
- FIXED 2026-10-31: SEC-002 (workflows pinned, least privilege, Dependabot), SEC-003 (recap Markdown escaped + test), SEC-004 (CI gitleaks job). SEC-002/004 need confirmation from the first CI run after push.
- Review: `reviews/2026-10-31-v0.2.0-release-review.md` — verdict No blocking findings.
- ACCEPTED (user, 2026-10-31, EXPIRES 2027-01-29 — renew or fix by then; warn from 2027-01-15): SEC-001 promptfoo transitive vulns (3 advisories), recorded in `accepted-risks.json`; gate `tools/audit_gate.py` notes them and blocks new ones. Re-check when promptfoo > 0.125.1.


## Next Steps
1. Await owner direction (commit/release, live persona-eval, backlog in agents/mouse/sprint_log.md).
