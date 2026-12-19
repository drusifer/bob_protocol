# Security Review: EVAL-A1S executor correction

- **Verdict:** No blocking findings within EVAL-A1F's bounded correction.
- **Date / reviewer:** 2026-12-19 / Switch, independent of Neo and Trin.
- **Target:** `bobp/tools/persona_eval_execution.py`, SHA-256 `c78de7fd9f6c49de5a7c4ed11a30ac5cdab2ac50aeb568fed1e18e79cd567066`; correction diff against retained `build/eval-conformance/source/bobp/tools/persona_eval_execution.py`.
- **Assurance:** L2, manual review of filesystem, resource, diagnostic and process boundaries, supported by matching retained regression evidence.
- **Findings:** 0 new findings; no risk acceptance. Existing broader assurance gaps remain.
- **Related work:** EVAL-A1F, Trin EVAL-A1Q, prior EVAL-9/SEC-025 and EVAL-CS dispositions.

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Morpheus | Independently review EVAL-A1R code stability and evidence through the conductor | After this scoped gate |
| Smith / Tank | Affected EVAL-13 disposition / NEW guarded EVAL-11 snapshot, respectively | Only after A1R and coordinated Make ownership |

## Scope and Threat Model

Reviewed mutable output-monitor disappearance handling and structured executor outcome reporting, their callers, immutable source/checker inventory boundaries and relevant regression assertions. Assets are credentials, retained evidence integrity, bounded runtime resources and truthful execution status. Trusted parent code controls stages, process handles, configuration and outcome dictionaries; child filesystem output is mutable and must not redirect traversal or inject diagnostic content. Considered information disclosure, path redirection, resource exhaustion and misleading status. No new authentication/session, network endpoint, dependency or cryptographic mechanism is introduced.

This is not full EVAL acceptance, a hostile concurrent-filesystem containment proof, a Linux candidate run or a clean-copy conformance result. Windows candidate execution remains unsupported. Historical A1 exception cause remains **UNKNOWN**; the demonstrated race and successful new run do not establish the old interleaving. Historical fallback exit_code 1 is not a verified child exit.

## Method and Coverage

Consumed the generated Switch worker handoff; inspected the current board, Neo result and Trin review. Compared the retained pre-correction module with current source and read shared safe-path/read routines, immutable inventory implementations, shared executor entry, status consumers and focused/integration tests. Used ASVS-style input/process/error-control prompts, including [ASVS v5.0.0-1.2.5](https://asvs.owasp.org/) for argument-based OS calls; this is not ASVS certification.

Independent read-only verification:

- All **12** source/asset hashes in the final actual experiment match current files, zero mismatches. The executor hash also matches Neo/Trin reports.
- All **134** Smith replay-manifest files rehashed unchanged, zero missing/mismatched. No retained attempt was replayed or rewritten.
- Actual missing-scan attempt contains **15** provider records, false/0 assertion, **9,856-byte** valid Promptfoo report and dispatch **completed / child_returncode 100 / exit_code 100**, with failure/reason absent. Report stats: zero successes, one assertion failure, zero errors. This is a completed assertion failure, not an executor exception.
- Inspected retained final logs: focused **35 passed / 668 deselected**; full **652 passed / 51 skipped / 464 subtests**; actual integration **1 passed / 702 deselected**; wheel/sdist build successful; package inspection **1 passed / 702 deselected**. Skips remain gaps. No unchanged tests were rerun.

Evidence paths: `build/eval-briefs/EVAL-A1F-focused-bounded-pass.out`, `EVAL-A1F-full-pass.out`, `EVAL-A1F-final-actual-missing-scan-pass.out`, `EVAL-A1F-build-pass.out`, `EVAL-A1F-package-pass.out`; actual experiment under `build/eval-briefs/EVAL-A1F-final-actual-missing-scan/test_benchmark_actual_promptfo0/build/persona-eval/benchmark-workspace/iteration-1`; preservation manifest `build/smith-eval13/replay-hashes-after.json`. Original red and failed Smith evidence remain intact.

**Scan disposition:** Reused `build/eval-briefs/EVAL-9-security-scan.out` (`bobp make security-scan`): gitleaks 209 commits/no leaks, Python/npm audit pass, zero accepted advisories. No new scan: assignment explicitly prohibits unchanged scans absent reason, and this change introduces no dependency/scanner/history input changes. Current uv lock, Python manifest, npm manifest/lock and audit helper match retained source-copy hashes; mtimes predate that scan. Gitleaks 8.30.0 is available; hook exists and core.hooksPath is `.githooks`; accepted-risks has no entries. The existing hook uses staged redacted scanning, while aggregate scanning covers git history only. The installed scan-setup guidance's additional unstaged/allow-comment requirements are not implemented in the existing mechanism; retained EVAL coverage gaps are not waived or silently treated as a pass. No Make slot or child process was started.

Repository Python/Jinja, JavaScript and Make/cmd/sh SAST remain unconfigured. The narrow candidate AST scanner does not scan this executor. Git-history scanning does not cover all unstaged/untracked feature source. These known gaps do not prevent this bounded manual correction review; they still limit overall EVAL assurance.

## Boundary observations

1. `output_within_budget` (lines 174–202) catches only FileNotFoundError around mutable enumeration/inspection. Missing root traversal raises; EACCES, EIO, ENOTDIR and validation failures propagate. Each enumerated entry counts before inspection, including vanished entries; iteration stops at entry 4,097. Aggregate regular-file bytes remain limited. Queued directory paths are revalidated; observed symlink/reparse and nonregular entries cannot pass. This is a sampled monitor, not an instantaneous OS quota or atomic filesystem snapshot; inherited concurrent replacement limitations remain.
2. `safe_read` / `directory_snapshot` and correctness `_mounted_identity` are unchanged. Missing immutable inputs fail; mounted traversal retains raising onerror. Mutable-monitor tolerance is not shared with integrity inventories or runtime identity checks. Complete available checker identity remains required at live boundaries.
3. `failure_details` (lines 205–219) copies only fixed category, parent-owned stage, exact built-in exception class or OtherError, and bounded exact integer errno/winerror. Exception text, custom class names, paths, commands, environments and child output are not serialized. Call sites supply fixed stages; no untrusted stage producer was found. Existing child stdout/stderr remain DEVNULL and environment filtering is unchanged.
4. `execute` / `_execute` (lines 222–311) initialize failed/null before launch, record observed process.returncode in finally and set completed only after normal termination and final budget check. Timeout/output-limit returns retain failed status; exceptions retain fixed stage diagnostics. Cleanup failures are marked failed/cleanup, never fabricated success. Containment setup is now inside cleanup coverage. Existing Windows job closure / stop and POSIX process-group termination remain; this review does not claim tested Linux descendant containment or guaranteed OS cleanup when termination itself fails.
5. `run_experiment` (lines 454–467) initializes a separate dispatch fallback with unknown child status, preserves structured executor failure and writes it through exclusive safe_write. Existing integer exit_code remains executor status. The shared legacy execution branch is unchanged. Structured outcome is parent-owned, not child-provided evidence.

## Area Checklist

| Area | Result |
|---|---|
| Input handling and injection | Pass: bounded paths/types, fixed diagnostic fields, argument-array process invocation |
| Authentication and sessions | N/A: no auth/session change |
| Authorization and access control | Pass for correction: build boundary and live prerequisites retained; no Windows candidate fallback |
| Secrets and cryptography | Pass for new diagnostics: no raw exception/environment output; no cryptographic change; inherited scan coverage gap retained |
| Data protection and privacy | Pass: minimal structured status; existing filtered environment and restricted output unchanged |
| Error handling and logging | Pass: unknown child status stays null; permission and other nontransient failures propagate |
| Dependencies and supply chain | Unchanged; prior dependency audit reused, not a new scan claim |
| Configuration, build, and CI | N/A for correction; no mechanism/config change; existing scan gaps stated |
| Files, processes, and network | Pass within scope: link/reparse/type/count/byte guards and cleanup/error paths retained; Linux assurance pending |
| Business logic and abuse cases | Pass: executor failure distinguished from completed assertion failure; no eligibility waiver |

## Findings

| ID | Title | Severity | Status | Owner |
|---|---|---|---|---|
| — | No new findings | — | — | — |

## Root Causes and Recommendations

The proven defect was applying strict presence assumptions to mutable output enumeration. The correction confines disappearance tolerance to that monitor. Historical A1 cause remains unknown. Preserve strict immutable inventories and the parent-owned diagnostic contract in future edits.

## Sign-off

- Re-review only if these boundaries change. Historical failure evidence remains untouched.
- Risk acceptance: none. Security-review rubric self-check PASS for this scoped disposition.
- Owned changes: this report, Switch state, CHAT/diagram only. No code, tests, task.md, global configuration, commit, push, release or cleanup changes.
- Root Make slot remains available; no Switch runtime processes running.

SAST: Python: GAP, repository scanner absent; bounded correction manually reviewed. JavaScript/Jinja/Make/cmd/sh: inherited GAP, unchanged by this correction. Prior git-history/dependency scan reused; uncommitted-secret coverage incomplete.

security gate (EVAL-A1S): No blocking findings within bounded correction; overall Linux/clean-conformance/full-sprint gates remain pending.

Severity: Info | Verdict: No blocking findings | Owner: Morpheus
