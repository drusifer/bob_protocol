# EVAL-1: Independent interval expectations

Recorded 2026-12-18 by Oracle for Trin EVAL-2. This is a specification-derived record, not candidate implementation or execution evidence.

Authority: [approved architecture](../../docs/sprints/ARCH_EVAL_ENHANCEMENTS.md), sections 2, 4–6; [task board](../../task.md), Phase 0. The board and integrated Gate 2/2b approvals supersede the architecture's stale Draft header. No candidate source was consulted.

## Required behavior

`merge_intervals(items)` returns sorted disjoint intervals representing the input union. Integer endpoints are accepted. Overlap and touching endpoints merge; reversed or malformed intervals raise `ValueError`. Input must remain unchanged. Empty input returns an empty collection. Duplicate intervals add no coverage. Negative endpoints and zero-length intervals are valid because neither is reversed.

The following examples specify interval values and ordering; list/tuple output representation is not established by architecture.

| Input intervals | Expected intervals | Purpose |
|---|---|---|
| `[]` | `[]` | Empty |
| `[[3,5]]` | `[[3,5]]` | Single |
| `[[4,6],[1,2]]` | `[[1,2],[4,6]]` | Sort without merging gaps |
| `[[1,3],[3,5]]` | `[[1,5]]` | Touching endpoints |
| `[[1,4],[2,6]]` | `[[1,6]]` | Overlap |
| `[[1,8],[2,3]]` | `[[1,8]]` | Containment |
| `[[2,4],[2,4]]` | `[[2,4]]` | Duplicates |
| `[[5,7],[1,3],[3,5]]` | `[[1,7]]` | Unordered transitive touching |
| `[[-5,-2],[-3,0],[2,4]]` | `[[-5,0],[2,4]]` | Negative endpoints and gap |
| `[[2,2]]` | `[[2,2]]` | Zero-length |
| `[[1,2],[2,2],[2,3]]` | `[[1,3]]` | Point at shared endpoint |
| `[[1,2],[3,4]]` | `[[1,2],[3,4]]` | Integer adjacency is not endpoint touching |

Reversed `[[3,1]]`, wrong-length intervals `[[]]`, `[[1]]`, `[[1,2,3]]`, and noninteger endpoints such as `[[1,"2"]]` or `[[1,2.5]]` must raise `ValueError`. They must not be silently corrected, discarded or coerced. For mutable valid inputs, compare both outer order and every nested interval before/after. The unconditional nonmutation requirement also applies when validation raises.

## Limits requiring contract clarification

Architecture does not specify accepted outer/inner container types, list versus tuple return type, whether booleans count as integers, generator handling, or an exact error message. Trin should not silently turn these into extra acceptance requirements. Resolve material fixture/API choices with Morpheus through the conductor before freezing checks; record the chosen contract in the fixed task. The examples above do not mandate object identity or rejection of otherwise unspecified container types.

## Independent verification boundary

Trin owns protected cases/reference expectations before Neo implementation. Candidate sees inputs only; evaluator retains expected results. Use additional independently derived cases and nonmutation checks rather than treating these examples alone as exhaustive. A known-bad candidate must fail; a crash/timeout is an error, not a correctness pass. Unsupported isolation yields unavailable correctness. Actual Linux bubblewrap execution evidence is required for local execution claims; Windows mocks cannot establish those claims.

Correctness alone does not establish ranking eligibility: architecture section 5 also requires complete workflow, available actual SAST, complete token/time accounting, and matching fixed cohort. Synthetic results remain separate from live rankings. SAST quality is a separate narrow static measure, never a substitute for functional correctness. No tests, providers, paid requests or candidate code were run for this record.
