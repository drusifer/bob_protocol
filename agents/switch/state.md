# Agent State

## Context
- 2026-12-02 (`*sec deps` authorized by user ahead of `bobp 0.5.1`):
  - Upgraded `bobp/tools/persona_eval_assets/package.json` + `package-lock.json`: `promptfoo` `0.125.1` → `0.126.0` (`--save-dev --save-exact --package-lock-only`) + non-breaking `npm audit fix --package-lock-only` (no `--force`, no `node_modules/` created).
  - With explicit user approval, added `"overrides": { "cross-spawn": "7.1.2", "ws": "8.23.1" }` in `bobp/tools/persona_eval_assets/package.json` (keeping `"devDependencies"` exact pins untouched: `@anthropic-ai/claude-agent-sdk: "0.3.296"`, `@openai/codex-sdk: "0.156.1"`, `promptfoo: "0.126.0"`) and refreshed `package-lock.json` via `npm install --prefix bobp/tools/persona_eval_assets --package-lock-only` (`audited 568 packages`, `0 vulnerabilities`, `cross-spawn` → `7.1.2`, `ws` → `8.23.1`, no `node_modules/` created).
  - **Resolved:** All 3 SEC-001 advisories (`basic-ftp` `GHSA-c475-qrg2-pj4r`, `glob` `GHSA-3g3m-2fjr-6pw4`, `minimatch` `GHSA-g3hv-75wg-m249` — cleared from `agents/switch/accepted-risks.json`, now `[]`), `engine.io` (`GHSA-v775-f652-7rv6`), and both SEC-010 transitives (`GHSA-ghv9-86vm-4v8m` `cross-spawn`, `GHSA-37g9-w4hg-h9qr` `ws`).
  - **Security scan PASS:** `bobp make -vv security-scan` exited `0` — `security-scan-secrets` PASS (`193 commits scanned`, `no leaks found`), `security-scan-python` PASS (`0 accepted advisories noted`), `security-scan-npm` PASS (`0 accepted advisories noted`).
  - **Remaining non-security blocker:** `tests/test_persona_eval.py:432` hardcodes `"promptfoo@0.125.1"` (code now emits `"promptfoo@0.126.0"`). Handed off to `@Neo *swe fix`.
  - Diff review (earlier 2026-12-02): PASS — gitleaks `8.26.0` + `.githooks/pre-commit` + `core.hooksPath=.githooks` verified; zero credentials, symlinks, or unsafe workflow/script edits.
- Switch (Security Engineer, `*sec`) created 2026-10-31. Authority: runs scans and fixes vulnerable dependencies (upgrade/swap/remove); proposes patches for application source (Neo applies); Tank owns Makefile mechanism/SDLC and gitleaks standards; only the user accepts risk.
- Role skill: `.agents/skills/sec/SKILL.md` (detail in `references/`; the old `security` skill was merged into it). Make targets: `security-scan`, `security-scan-secrets`, `security-scan-python`, `security-scan-npm`.
- Templates: `_template_SECURITY_FINDING.md` (SEC-NNN) and `_template_SECURITY_REVIEW.md`; reviews go in `reviews/`, findings in `findings/`.

## Current Task
**Status (2026-12-10, re-review):** Bob's uncommitted SAST guidance: **No blocking findings**. SEC-011..018 closed (SEC-011 closed without trust checks on impl/sprint/`*sec deps` lines: those act on team or project-owned code). Findings recorded here only (harness forbade new report/finding .md files).
- Evidence: `gitleaks git --pre-commit` (unstaged and staged) no leaks; mirrors in sync (`bobp diff .`); `SAST: not applicable (no source changes)`; Bob reports 148 targeted tests pass (not re-run).
- Optional Low, not blocking (Owner Bob): (a) sprint `SKILL.md.txt` "After the fix, Trin re-runs UAT" now sits under the Incomplete handoff; (b) sprint table row 5a and impl mermaid lack an Incomplete route; (c) untrusted gitleaks command should add `--ignore-gitleaks-allow`; (d) let the user declare code trusted (sast §3).
- Recommended to user: (1) block via `Incomplete` only for high-risk change that cannot be assessed; (2) `*fix`/`*refactor` call Switch only when high-risk areas are touched; (3) pre-existing High/Critical do not block a phase but need a user decision before release.

**Previous:** Pre-`bobp 0.5.1` security gate **PASS** (`bobp make security-scan` exit `0`, 0 blocking advisories, 0 accepted risks). Handed off `tests/test_persona_eval.py:432` to `@Neo *swe fix`.

### Open findings / accepted risks
- **RESOLVED 2026-12-02 (`SEC-010`, `findings/2026-12-02-promptfoo-0.126-transitive-vulns.md`):** Resolved in `package-lock.json` via user-approved npm `overrides` (`"cross-spawn": "7.1.2"`, `"ws": "8.23.1"`). Honest caveat documented: global installs via `bobp persona-eval --setup` do not inherit `package.json` `overrides`. Re-check and remove overrides when `promptfoo > 0.126.0` updates `@opencode-ai/sdk` / `engine.io-client` upstream.
- **RESOLVED 2026-12-02 (`SEC-001`):** `basic-ftp` (`GHSA-c475-qrg2-pj4r`), `glob` (`GHSA-3g3m-2fjr-6pw4`), `minimatch` (`GHSA-g3hv-75wg-m249`), and `engine.io` (`GHSA-v775-f652-7rv6`) all resolved by `promptfoo@0.126.0` + lockfile refresh. `agents/switch/accepted-risks.json` is empty (`[]`).
- FIXED 2026-10-31: SEC-002 (workflows pinned, least privilege, Dependabot), SEC-003 (recap Markdown escaped + test), SEC-004 (CI gitleaks job). SEC-002/004 need confirmation from the first CI run after push.
- Review: `reviews/2026-10-31-v0.2.0-release-review.md` — verdict No blocking findings.

## Next Steps
0. Get user answers on the three open policy questions; optionally `@Bob` applies the four Low items.
1. `@Neo *swe fix tests/test_persona_eval.py:432` (update hardcoded `"promptfoo@0.125.1"` assertion to `"promptfoo@0.126.0"`).
2. `@Trin *qa test` full suite verification ahead of `bobp 0.5.1`.
3. On future `promptfoo > 0.126.0` release: re-check `@opencode-ai/sdk` and `engine.io-client` transitive pins and remove temporary `"overrides"` from `bobp/tools/persona_eval_assets/package.json`.
