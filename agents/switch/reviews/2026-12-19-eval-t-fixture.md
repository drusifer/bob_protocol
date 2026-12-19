# Security Review: EVAL-TS hermetic Git fixture

- **Verdict:** No blocking findings within EVAL-T's test-only scope.
- **Date / reviewer:** 2026-12-19 / Switch.
- **Target:** `tests/test_persona_eval_benchmark.py:107`, compared with the retained failed conformance copy; SHA256 `755bd91852dd43476e11f6f9fd0ebbb161486a6a6d8b67d52b683274b01b3bac`.
- **Assurance:** L1 baseline; bounded trusted test fixture, no production or dependency change.
- **Findings:** 0. Related: EVAL-T, EVAL-TQ, STORY-EVAL-1 AC2/5.

## Next Action

| Who | Does what | Trigger |
|---|---|---|
| Morpheus | Review EVAL-TR and explicitly dispose the repository-root API contract | Conductor handoff after this gate |
| Tank | Perform fresh EVAL-11 in another NEW guarded copy | EVAL-TR approval and coordinated Make slot |

## Scope and Threat Model

Reviewed the fixture delta, production `git_snapshot` boundary, test controller and retained evidence. Assets are primary history, configuration, credentials, production files and earlier evidence. Trusted pytest-created scratch and fixed allowlisted paths cross into local Git subprocesses. Considered accidental parent-history mutation, inherited environment/configuration execution, hooks/signing, network access and execution of snapshot content. Authentication services, cryptographic algorithms, live providers and Linux candidate containment are outside this change. No new application data flow or security standard implementation is introduced; the role's file/process/configuration checklist applies directly.

## Method and Coverage

Manual comparison confirms the only test-file delta is imports plus this fixture and its assertions. Each mutating Git command uses an absolute resolved executable, explicit fixture `-C`, argv without shell, checked exit and 15-second timeout. The new repository asserts its own top-level. Environment retains only SYSTEMROOT/WINDIR/PATH plus fixed Git settings and dummy identity: inherited Git routing, credentials and config-injection variables are absent. Global/system configuration is disabled, init uses an empty template, hooks point to an absent fixture-relative directory and signing is disabled. No remotes, fetch/push or network command is introduced. This is trusted local-fixture containment, not an OS network sandbox or protection against concurrent privileged filesystem replacement.

Known regular UTF-8 blobs use fixed allowlisted paths under pytest scratch in `build/`. Two local commits and a later working-tree edit distinguish the explicit first revision from HEAD and current content. Exact files/revision assertions, invalid-revision rejection and unchanged HEAD/status/content assertions remain real Git operations. The unrelated executable-looking blob is data only and excluded. Production reads regular allowlisted blobs using rev-parse/ls-tree/cat-file; no historical checkout or execution is introduced. No global configuration or primary-repository commit occurs.

Independently rehashed **14,105 protected entries** (including link targets) and **30,612 recorded files beneath bobp/**: zero changed/missing. The latter includes local dependency files, not just authored source. Root HEAD remains `ba59b6d9ab85e4efef9915a66c7c509c29bd54ef`. Current test hash matches copy/preflight/post-run evidence. Controller and copy preflight establish a NEW no-.git nested copy, copy-owned imports/root, and parent discovery; the fixture independently owns its Git repository.

Reused logs and command/cwd/exit records in `build/eval-t-evidence`: root focused 1 pass, nested-copy focused 1 pass, full root 652 passed / 51 skipped / 464 subtests. No unchanged tests, scans or Linux EPERM probe rerun. Prior failing conformance evidence remains preserved; these runs do not grant full conformance.

Gitleaks 8.30.0, `.githooks/pre-commit`, `.githooks` hooksPath and empty accepted risks verified. Reused `bobp make security-scan` evidence at `build/eval-briefs/EVAL-9-security-scan.out`: 209 commits/no leaks, Python/npm dependency gates pass, zero accepted advisories. No dependency/runtime change warrants a repeated scan. Existing hook/aggregate limitations remain: hook uses no-banner, does not disable inline allow directives, aggregate scans history rather than all unstaged/untracked content. No new secret material was found in this manually reviewed fixture.

## Area Checklist

| Area | Result |
|---|---|
| Input handling/injection | Pass: fixed arguments, paths and fixture content; no shell |
| Authentication/sessions | N/A: no authentication flow; dummy Git identity only |
| Authorization | Pass: fixture-local commands, no elevated or global action |
| Secrets/cryptography | Pass for fixture: no credentials or crypto changes; aggregate scan gap retained |
| Data/privacy | Pass: synthetic blobs; no user data copied into history |
| Errors/logging | Pass: checked exits, bounded calls, synthetic output |
| Dependencies | Pass: unchanged; prior audits reused |
| Configuration/build/CI | Pass: environment/config/templates/hooks/signing bounded locally |
| Files/processes/network | Pass for trusted fixture: build scratch, explicit cwd, no network command |
| Business logic | Pass: explicit old revision, negative and nonmutation assertions retained |

## Findings

| ID | Title | Severity | Status | Owner |
|---|---|---|---|---|
| — | No findings in assigned delta | — | — | — |

## Root Causes and Recommendations

The previous test assumed its source directory owned Git history. The fixture correction removes that assumption. Production still expects repository-root allowlist paths; arbitrary subdirectory support is neither added nor approved here. Morpheus owns that explicit contract disposition.

## Sign-off

Review rubric self-check PASS for this bounded scope. No risk acceptance. Re-review only if fixture or product boundaries change. Linux correctness/containment, repository-wide SAST, aggregate uncommitted-secret coverage and fresh full conformance remain open. No full-close or release approval. Switch changed only this report, own state and CHAT/diagram; no Make slot or process held.

SAST: Python GAP — no repository Python scanner; fixture manually reviewed. Prior secret/dependency scan reused, not represented as SAST or complete uncommitted coverage.

security gate (EVAL-TS): No blocking findings.

Severity: Info | Verdict: No blocking findings | Owner: Morpheus
