# SEC-025: Linux correctness execution identities are absent from the frozen runtime

- **Severity:** Medium — ordinary system-runtime changes can silently alter correctness and elapsed measurements while attempts retain the same supposedly fixed comparison cohort; no host compromise is demonstrated.
- **Status:** Closed for code correction after independent round 2 review; genuine Linux acceptance remains incomplete
- **Verdict:** No blocking code findings (not full Linux or sprint acceptance)
- **Date / author:** 2026-12-19 / Switch
- **Affected:** `bobp/tools/persona_eval_execution.py:62`, `:86`, `:364`; `bobp/tools/persona_eval_correctness.py:88`, `:111`, `:130`, `:151`; `bobp/tools/persona_eval_workspace.py:71`, `:82`
- **Class / reference:** Incomplete execution provenance; EVAL-ADR-2/5, ARCH sections 4.2/6 and design condition 2. CWE-345 is a conceptual integrity reference only, not a precise vulnerability mapping.

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Morpheus | Independently review EVAL-10 architecture and first-run freeze variance, retaining Linux acceptance blocker | Conductor dispatch after this code disposition |
| Tank | Provide a supported Linux environment without weakening isolation | When environment prerequisites change; no unchanged EPERM retry |
| Trin | Validate actual checker identity, good/bad/crash/timeout and containment on that environment | After supported Linux capability is established |
| Switch | Review genuine Linux evidence before full phase acceptance | After independent Linux QA |

## Final correction disposition — 2026-12-19

Switch independently inspected final source and Trin's round 2 PASS. The missing-runtime-identity defect and both correction defects are resolved in code:

- `persona_eval_correctness.py:58` records checker Python and bubblewrap resolved paths, executable digests/versions, mount inventories and sandbox configuration separately from collector Python. `persona_eval_execution.py:97` includes that record in the frozen runtime; workspace cohort hashing includes the entire runtime. Candidate checks retain and compare the checker identity; replay rejects missing/mismatched executed identities.
- `verify_live_runtime` at correctness lines 85–108 requires a complete available record, fresh equality and successful namespace preflight. Calls at run setup, actual executor dispatch, provider entry, direct collector entry and every transport request prevent equal unsupported/null records from authorizing spend. No paid call was made during this review.
- `_mounted_identity` at lines 34–36 propagates traversal errors. Every argument to `result.update` is evaluated before its mutation; a later failed inventory therefore leaves all execution fields null with unsupported status. Partial successful inventories cannot escape as available records.
- Unsupported Windows offline operation remains explicit; the retained actual Promptfoo assertion is `pass:false`, `score:0`, `reason:correctness unsupported`.

Evidence reused, not rerun: 16 focused passes (including Trin's three formerly failing independent regressions), 111 benchmark passes/25 skips, full 606 passes/51 skips/464 subtests, and actual pinned offline Promptfoo smoke 1 pass. Current correctness/execution/workflow source hashes match the preserved round 2 experiment. See `../reviews/2026-12-19-eval-phase2.md` for evidence paths and scan limitations.

Closure concerns the inspected code contract only. The WSL/Docker EPERM probe executed no candidate. Real Linux correctness, containment, runtime identity and hashing/preflight cost remain unverified; phase 2 is still Incomplete. Fingerprints detect ordinary drift, not privileged concurrent replacement or authentication of externally rewritten evidence. No risk acceptance or scope waiver is recorded.

## Historical initial finding

## Evidence

- **Detect:** Read the affected functions. `runtime()` hashes `Path(sys.executable).resolve()` and records `sys.version`; it does not call or describe the correctness runtime. `_runtime()` independently selects `/usr/bin/bwrap` and resolved `/usr/bin/python3`, queries that interpreter's stdlib, and mounts it. `preflight()` returns only adapter status and Python path. `check_candidate()` discards the returned runtime path and stores source/cases/driver identities, but no interpreter or bubblewrap identity. The report hashes the incomplete outer runtime into its cohort.
- **Observed:** The collector and candidate interpreter are different selections. A system Python/bubblewrap update need not change collector Python, evaluator sources, the npm lock, or the recorded runtime. The dispatch comparison therefore does not detect it. This is statically established; no Linux execution or binary substitution was performed.
- **Confidence:** High for the missing identities; runtime impact is not measured on this Windows host.

## Impact and Reachability

The supported Linux path is affected for offline candidates and paid runs. Interpreter behavior and sandbox version/configuration are part of the fixed checking conditions. Changing them can affect pass/fail and measured time without separating the runs. Existing preflight proves only that a small isolated program works at that moment. It neither freezes these tools nor identifies them in later replay. This does not establish a sandbox escape or an ability for candidates to replace root-owned tools.

## Recommendation

- **Smallest coordinated fix:** Add one correctness-runtime identity provider returning explicit availability, adapter version/configuration, resolved executable paths, bounded executable digests and versions. Describe mounted interpreter runtime inputs with a stable identity or explicitly scoped limitation. Include this record in first-run runtime freezing and cohort construction. Recheck it before candidate execution and before paid dispatch; bind the identity actually used to `checks.json`. Report validation must reject missing/mismatched identities when correctness claims execution.
- **Preserve offline capability:** Windows/unsupported hosts should record explicit unsupported status with null execution identities. Do not require Linux for prepare/report or execute candidates on Windows. A first-run freeze can remain a separate architecture decision; it must not omit execution components.
- **Verify:** Change only checker Python or bubblewrap identity in controlled fixtures while collector identity stays constant: reject the attempt before spend/execution or require a new experiment. Reject an executed-correctness record lacking the identity. Preserve unsupported offline/report behavior. Then obtain real Linux known-good/bad/crash/timeout and containment evidence.
- **Alternatives rejected:** Treating `sys.executable` as candidate identity, or merely documenting the omission, does not satisfy the fixed-execution contract. Fingerprints remain change detection, not authentication of externally rewritten evidence.

## Risk Acceptance

Not accepted. No application code or tests were changed by Switch.

Severity: Medium | Verdict: No blocking findings | Owner: Morpheus
