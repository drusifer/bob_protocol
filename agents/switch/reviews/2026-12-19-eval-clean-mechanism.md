# Security Review: EVAL-CS cleanup mechanism

- **Verdict:** No blocking findings for combined EVAL-C/EVAL-W and final cleanup helper.
- **Date / reviewer:** 2026-12-19 / Switch, independent of authors and QA.
- **Target and version:** Current uncommitted Makefile cleanup macro, bobp/tools/make.py, tools/check_windows_clean.py and tests/test_make_capture.py after EVAL-CQ PASS.
- **Assurance level:** L2 standard: destructive local operations warrant explicit containment, error and evidence review.
- **Findings:** 0 new findings. Existing assurance limits below remain open, not waived.
- **Related work:** EVAL-CQ review, Tank eval-c-final-result, Neo eval-w-result; fresh EVAL-11 remains pending.

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Morpheus | Review EVAL-CR using combined CQ/CS evidence | Conductor dispatch, before fresh EVAL-11 |
| Tank | Preserve failed snapshots and use a new guarded source copy for EVAL-11 | After CR approval and exclusive Make slot |

## Scope and Threat Model

Assets are the primary environment, retained failed snapshots, test evidence, and honest cleanup status. Reviewed accidental path escape, planted links/reparse points, CMD grouping and error propagation, output loss and false success. These are trusted local developer Makefiles and fixed generated fixture names; neither Make nor its wrapper is a sandbox for hostile Makefiles, hostile filenames or concurrent filesystem replacement. Authentication, remote sessions, cryptographic design and model execution are outside this correction. No root cleanup, new probe, network call, dependency change or application edit was performed.

## Method and Coverage

Read complete generated EVAL-CS handoff, board constraints, implementation, regressions and three retained owner/QA reports. Applied the security practices' file/process, input/injection and failure-handling review criteria. Inspected actual final results, native error logs, clean/distclean stdout and retained fixture directories. Both successful fixtures contain only agents and Makefile. Before/after preservation manifests independently match SHA256 ff853211775bc09633989b028e6aca0e394153ca60de0f4eba192075c2ed996f. Reuse Trin's independent rehash of all 2,304 protected files (zero changed/missing); no redundant full rehash claimed here.

Current wrapper/tests/helper hashes match EVAL-CQ exactly:

- make.py: 3a01dae95faa0e448154a240c80e31b94997ab575d23b83500c3f201c41dced1
- test_make_capture.py: 606376d55922c4c59f82796e11245ed31a54b4a3bc47dad0c4b0f60b286b78bf
- check_windows_clean.py: 118291fc010aa56caeef65ecc97ab7ba61ddebaa768b26f0076421146aec1448

Reused retained `uv run bobp make test` result: 623 passed, 51 skipped, 464 subtests; final helper subsequently passed nine checks through `uv run bobp make test-windows-clean`. The full suite predates that helper-only capture/expectation update. No new tests/scans: assignment explicitly requests unchanged-evidence reuse and Smith owns MAKE. Retained `uv run bobp make -vv security-scan` evidence at build/eval-briefs/EVAL-9-security-scan.out shows git-history gitleaks (209 commits, no leaks), Python/npm audits (zero accepted advisories). No dependency or scanner changes in this correction.

Entry inspection: gitleaks resolves to WinGet Links; hook tracked mode 100755, core.hooksPath=.githooks, staged redacted git scan fails if gitleaks missing; accepted list empty. Existing scan limitations remain: history scan does not cover all unstaged/untracked content; hook/target omit newer scan-setup hardening flags and hook suppresses banner. This is not claimed as full scan-setup conformity. Python and Make/CMD/sh repository SAST are absent; manual review assesses this bounded change. No new scanner was installed or secret fixture staged.

## Area Checklist

| Area | Result |
|---|---|
| Input handling and injection | Pass for static generated fixture names and trusted Makefile. Macro is not an arbitrary-filename sanitizer. |
| Authentication and sessions | N/A: no authentication/session change. |
| Authorization and access control | Pass: fixed disposable build descendants, no privilege escalation or widened clean targets. |
| Secrets and cryptography | N/A to mechanism; unchanged secret-scan evidence and coverage limits stated above. |
| Data protection and privacy | Pass: synthetic sentinels and local evidence only; no upload or credential handling added. |
| Error handling and logging | Pass for cleanup status and retained evidence; normal-path inherited log-write OSError suppression remains unchanged. |
| Dependencies and supply chain | N/A: no dependency change; unchanged audit evidence reused. |
| Configuration, build, and CI | Pass for cleanup correction; no workflow/global changes. |
| Files, processes, and network | Pass within trusted fixture boundary; complete pre-invocation link/reparse rejection, fixed cwd and external interpreter; no network introduced. |
| Business logic and abuse cases | Pass: fail-fast and postconditions prevent reported success with locked tested residue; failed evidence is retained. |

## Findings

| ID | Title | Severity | Status | Owner |
|---|---|---|---|---|
| — | No new findings | — | — | — |

## Detailed observations and recommendations

1. Makefile:152 encloses each complete IF/ELSE, so following targets cannot become part of an ELSE branch. Native command failure invokes `exit 1` in the recipe shell; an additional `if exist` detects native DEL/RMDIR false success. Make exits 2 in both retained lock cases, with explicit diagnostics and later targets preserved. Makefile:216 keeps exactly dist/build/*.egg-info/.venv; POSIX remains unchanged. This approval does not establish arbitrary Windows name/reparse safety for the generic macro outside validated fixtures.
2. tools/check_windows_clean.py:21 checks lexical build containment, rejects the build root, walks ancestors and descendants for symlink/reparse attributes, and checks resolved equality. invoke repeats full-tree validation immediately before execution. UUID fixtures have their own agents root and Makefile; source PYTHONPATH is explicit and the root interpreter lies outside disposable .venv. Evidence is a sibling of cleanup fixtures. The guard is a preflight, not an atomic defense against a concurrent adversary changing the filesystem after inspection. That threat is outside these trusted generated fixtures.
3. bobp/tools/make.py:195 selects memory capture on exact clean/distclean tokens anywhere in Make arguments. Conservative option-operand matching and lack of alias/dependency inference are documented. Cleanup never creates/opens build.out or recreates build after failure/success. Normal targets retain existing full-file logging; both modes preserve stream filtering, ten-line tail and Make return status. Missing Make and launch errors cannot become success. Existing normal logging suppression on write errors and line/queue byte-unboundedness are not introduced by this patch and are not claimed fixed.
4. Final helper uses -vvv and captures both streams outside targets before asserting return status; absence checks then require every intended target gone. Lock assertions require residue and later sentinels retained. No cleanup teardown conceals failures. A timeout or preservation read error fails the helper; complete diagnostic artifacts are not guaranteed on timeout because subprocess.run raises before stream files are written. Retained successful evidence had no timeout; this is not a new blocker for the bounded mechanism gate.
5. Preservation manifests and Trin's rehash support root interpreter and failed evidence preservation. Original EVAL-11 failure and intermediate wrapper-held-log failures remain historical failures. Neither nine cleanup checks nor the earlier full suite substitutes for a fresh full EVAL-11 copy run.

## Sign-off

- Re-review needed if cleanup paths, macro, wrapper or helper boundaries change.
- Risk acceptance: none. No full sprint close, release, or Linux assurance granted.
- Verification: reused matching source/evidence as above; no MAKE slot acquired or processes left running. Genuine Linux correctness/containment remains EPERM-blocked, separate from this mechanism clearance.
- SECURITY REVIEW self-check: scope, evidence, all areas, next action and explicit limits satisfied.

SAST: Python and Make/CMD/sh: GAP, repository scanners absent; manually reviewed. Unchanged git-history gitleaks and dependency audits reused; unstaged/untracked secrets coverage incomplete.

security gate (EVAL-CS): No blocking findings.

Severity: Info | Verdict: No blocking findings | Owner: Morpheus
