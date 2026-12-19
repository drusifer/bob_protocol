# EVAL-8 independent QA — PASS for supported offline scope

2026-12-19, Trin. Full executed-correctness acceptance remains **BLOCKED** on genuine Linux evidence. This verdict permits the conductor to request Switch EVAL-9 review; it is not a security, architecture, UX or sprint-close approval.

## Scope and verdict

Reviewed all STORY-EVAL-1..5 criteria, approved ARCH and current task-board constraints, Oracle's independent expectations (with Morpheus's strict-list clarification), the UAT plan, implementation, tests and retained runtime artifacts. No new functional defect found within the supported Windows/offline scope. No candidate code executed on Windows. No paid requests, global configuration, source-control operation or task-board edit.

Eight new targeted acceptance cases passed across three bounded selections. The first selection also recorded five runtime-preflight failures caused by the new tests failing to restore runtime environment variables cleared by the repository's autouse fixture. Corrected test setup once; production code was unchanged. The failed log remains preserved. Full suites were not repeated.

## Independent additions and evidence

New test file: `tests/test_benchmark_uat.py`.

- `uv run bobp make test-q ARGS="-k benchmark_uat"`: **2 passed / 5 failed**, 625 deselected, 8.74s. The two passing checks cover denied Python network connections, additive cache categories, unknown categories/semantics, elapsed endpoints, and 2 snapshots × 2 models × 2 repeats with a ninth failed attempt. Failures were exclusively missing runtime overrides in test setup, before dispatcher execution. Log: `build/eval-briefs/EVAL-8-runtime-preflight-failure.out`.
- After restoring explicit local Node/Promptfoo overrides per the existing integration-test convention: `uv run bobp make test-q ARGS="-k benchmark_uat_actual_remaining_scenarios"`: **5 passed**, 627 deselected, 57.27s. Log: `build/eval-briefs/EVAL-8-remaining-runtime-pass.out`. Actual Promptfoo 0.126.0 invoked the packaged provider and assertion for truncated, deadline, conflict, crash and timeout scenarios. Full experiments copied under `build/eval-uat/EVAL-8-<scenario>/iteration-1/experiment/`. These copies preserve original absolute references for inspection; they are not relocated runnable experiments.
- `uv run bobp make test-q ARGS="-k benchmark_uat_actual_deadline_accounting"`: **1 passed**, 632 deselected, 0.33s. Controlled clock exceeds the real collector deadline after one response: invocation closes as error, 19 known tokens survive, complete elapsed is null. Log: `build/eval-briefs/EVAL-8-deadline-accounting-pass.out`.

The actual scenarios retain 38 tokens for truncated JSON responses, null tokens for timeout/conflicting usage, and 285 tokens for complete crash/timeout fixture workflows. Windows correctness is unsupported for both candidate fixtures. Assertions and report replay were checked. Synthetic rows never enter live rankings.

The matrix test intentionally omits dispatch artifacts: all nine attempts remain failures while their available axes, repeat indexes, four cells, two model cohorts and 38/285/285 token range remain inspectable. It is report/collector coverage, not a fabricated real-Promptfoo pass. Initial evidence bytes remain unchanged after the new attempt and report replay.

## Reused evidence independently inspected

- `build/eval-briefs/EVAL-7-final-full-package-pass.out`: **580 passed, 45 skipped, 464 subtests**, 79.37s, final production code and rebuilt distribution inspection.
- `build/eval-briefs/EVAL-7-full-runtime-package-pass.out`: **589 passed, 34 skipped, 464 subtests**, 200.58s; actual runtime scenario batch and package inclusion before the final portable-layout correction.
- `build/eval-briefs/EVAL-7-portability-runtime-pass.out`: **1 passed**, 624 deselected, 11.18s, after that correction. Inspected retained runtime identity (Promptfoo 0.126.0, Node v25.0.0, Python 3.15.3) and actual assertion marker: `pass:false`, reason `correctness unsupported`. Thus no independent correctness pass is inferred from a successful pytest wrapper.
- Existing focused workflow, completion parser, sidecar, scanner, snapshot, legacy and distribution tests inspected. Phase-1 agreed observation boundary and prior Linux skips remain as documented in `EVAL-4-review.md`; no reopening or broadening of the hostile-reflection assurance.

These are separate selections, not additive counts for one full-suite execution. The new test-only additions do not invalidate the unchanged production full-suite evidence.

## Acceptance mapping

| UAT / criteria | Result and evidence |
|---|---|
| UAT-1; 1.1–1.5 | PASS supported preparation/provenance: eight unique planned runs; immutable allowlisted snapshot data and explicit models/settings; semantic inventory and malformed-input checks; mismatch exclusion and separate model cohorts. Runtime-freeze variance below requires Morpheus disposition. |
| UAT-2; 2.1–2.3 | BLOCKED for actual Linux good/bad/crash/timeout execution. Windows unsupported branch verified, with no host fallback. Eight existing Linux benchmark tests remain unexecuted. |
| UAT-3; 2.1,2.3 | Protected case parity, strict typed observations and completion-parser contract reviewed/PASS within prior agreed scope. Full execution of those cases remains BLOCKED without Linux. |
| UAT-4; 2.2,2.4,3.3–3.5 | PASS: all ten personas/fifteen stages, closed ordered source-linked calls and gates, pending/extra child and changed-source negatives, rejected-review repair rounds and exhaustion. Independent correctness remains necessary for eligibility. |
| UAT-5; 3.1–3.2,3.5 | PASS: actual AST source analysis, four rule identities, score 35 for three high plus one medium finding, clean score 100 within narrow rules, syntax/missing/error unavailable. Final source is rescanned during evidence inspection. |
| UAT-6; 3.3–3.5 | PASS: 150 uncached +30 cache-read +45 cache-creation +60 output =285. Nested cache subtotal not added; identical duplicate deduplicated, conflicting/unknown/missing quantities null, aggregate not added. Start/end monotonic span includes checks/repairs, invalid/incomplete endpoint evidence null; controlled deadline closes errored call with known usage. |
| UAT-7; 4.1–4.4,5.1–5.2 | PASS: eight planned plus separately retained ninth attempt, four cells, per-axis values/counts/min/median/max, singleton limitation, deterministic replay, preserved original bytes and synthetic exclusion. Modified existing summary rejected by prior regression. |
| UAT-8; 5.1,5.3–5.6 | PASS for real Promptfoo transport/provider/assertion and Windows-supported diagnostics. Existing ten scenario batch plus good baseline and five new scenarios cover all documented offline choices. Source inspection confirms MockTransport instead of Anthropic transport, no credentials inherited, telemetry/updates disabled. Python collector network-denial probe passes; whole Node process egress was not firewall-audited. Eligible good-candidate execution remains Linux-blocked. |
| UAT-9; 1.5,2.3,5.3–5.4 | Safe-path/bounded-read, exclusive-write, redacted error, output-budget, controlled-env and paid-preflight checks PASS in available scope. Real candidate host-sentinel/network/expectation isolation negatives remain BLOCKED without Linux; Switch owns independent security disposition. |
| UAT-10; 5.4–5.6 | Functional integration PASS: mutually exclusive benchmark action, irrelevant legacy flags rejected, old executor branch preserved, twelve existing suites and package inclusion covered by final regression. Shared `_execute_promptfoo` and workspace path verified. Tank's delivered SDLC update and Switch/Morpheus/Smith gates remain pending downstream obligations, not claimed complete. |

Seven scenarios pass in supported scope; three have explicit Linux execution components blocked. No failed product acceptance scenario was observed here. This is not a claim that all story criteria have full live evidence.

## Architecture variance and remaining limits

**Morpheus EVAL-10 must explicitly assess the first-run runtime freeze.** ARCH section 4.2 says freeze executable version during preparation; implementation freezes evaluator/source/lock at prepare and installed Node/Python/Promptfoo/bridge identity at first run, then compares identity again immediately before dispatch and on subsequent attempts. Reports include runtime in cohort identity. This supports credential/runtime-free prepare/report and does not silently compare differing recorded runtimes, but the original architecture wording is not implemented literally. Trin accepts functional offline behavior only; does not approve this architecture variance.

Actual Linux candidate interpreter/bubblewrap behavior and containment are unproved. Runtime identity currently fingerprints the collector Python executable; the Linux checker separately selects `/usr/bin/python3` and `/usr/bin/bwrap`. Morpheus/Switch should assess this distinction before any claim of fully frozen Linux execution conditions. No live adapter transport or provider model fidelity claim is made; mocked usage follows the pinned additive contract and unknown fields stay unknown.

Static scanning is syntax-only, without general alias/dataflow coverage or repository-wide SAST. Ordinary content fingerprints detect mutation, not authenticate externally rewritten evidence. No native SDK autonomy benchmark or measured superiority claim is supported. Codex trace-annotate/TES is unsupported and was not run. Linux, paid/model selection, security, architecture and UX boundaries remain explicit.

UAT self-check: COVER=PASS STEPS=PASS FAIL=PASS DATA=PASS EVID=PASS for mapped outcomes and honest limits. Handoff: conductor routes EVAL-9 to Switch, then EVAL-10 to Morpheus if security permits; no downstream worker spawned by Trin.
