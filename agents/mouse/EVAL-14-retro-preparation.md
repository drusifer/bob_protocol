# EVAL-14 retrospective preparation

Historical preparation retained. Final authority is EVAL-14-retrospective.md and EVAL-14-gate-checklist.md: all seven required posts and final supported EVAL-11/12/13 outcomes are now available; EVAL-14 feasible checkpoint complete, Linux acceptance BLOCKED.

2026-12-19. Preparation only; EVAL-14 remains open pending fresh Tank conformance and final Oracle grooming. Linux acceptance remains BLOCKED; no launch or full closure.

## Evidence-grounded observations

- Independent gates found concrete faults before acceptance: driver observation/spoofing, incomplete checker identity, unavailable identity live gates, output-monitor disappearance, Windows cleanup and ambient Git test assumptions. Resolved corrections retain red evidence and focused independent reviews rather than erasing failed attempts. Sources: Trin EVAL-4, EVAL-8-sec025, EVAL-A1 and EVAL-TQ reports; Switch SEC-024/025 and subsequent scoped reviews.
- Conformance exposed environment assumptions missed by primary-checkout runs: CMD chaining, the wrapper's open cleanup log, and ambient repository history. Disposable copies and preservation inventories protected the primary workspace. Sources: Tank eval-conformance-result.md, eval-c-result.md, eval-conformance-final-result.md; Neo eval-w-result.md and eval-t-result.md; Morpheus EVAL-CR/EVAL-TR reviews.
- Actual user CLI probes caught an integration artifact gap that wrapper test counts alone concealed. Trin distinguished a reproduced monitor race from the unknowable historical exception; final Smith replay preserved original 134 and new 36 files. Sources: Smith EVAL-13-review.md; Trin EVAL-A1-review.md; Neo eval-a1f-result.md.
- Architecture and documentation needed explicit status reconciliation: runtime freeze became ADR-6; synthetic eligibility, narrow SAST and Linux EPERM remained separately stated. Sources: Morpheus EVAL-10 review and Oracle EVAL-12-grooming.md.

## Mouse coordination retrospective

Small correction assignments, single Make ownership and evidence-linked gate handoffs kept failures attributable. Late conformance discovered several different defects, extending the chain. Board/state append-only status notes became noisy; maintain one current disposition and label historical evidence clearly in future work. Proposed process actions for Bob/Oracle: validate generated handoff parsing after board edits; require report/child-status assertions in integration checks; exercise clean-copy and hermetic fixtures earlier. These are retrospective proposals, not new implementation assignments.

## Required feedback still absent

Update 2026-12-19 02:52: six posts now present: Mouse02:43:58, Neo02:45:04, Trin02:45:16, Morpheus02:46:05, Smith02:46:21 and Cypher02:47:03. Oracle domain retro and final grooming remain pending. These inputs converge on earlier hermetic-copy integration, explicit executor/child/eligibility status, and genuine Linux evidence before acceptance. Tank's subsequent path-budget failure adds a conformance-runbook lesson: preflight downstream transient-path headroom, not merely the snapshot root. Earlier missing-feedback list below is historical.

Sprint-close reference requires domain retrospectives from Neo, Trin, Morpheus, Oracle, Mouse, Cypher and Smith. No EVAL domain retro posts were found before this checkpoint; Mouse's own is being posted. Conductor should request each remaining persona's brief finding and backlog recommendation to Cypher, citing existing reports, without tests or code edits. Tank and Switch evidence already informs the observations; their extra retrospectives are optional under that table.

Completion inputs still pending: Tank's active new-copy EVAL-11 result and preservation record; Oracle's final EVAL-12 SDLC/grooming verdict after Tank's update. Do not archive a final checkpoint board or finalize velocity until these and the required persona feedback arrive. Machine metadata for EVAL-15/16 now explicitly requires acceptance disposition/checkpoint, not launch/completion.
