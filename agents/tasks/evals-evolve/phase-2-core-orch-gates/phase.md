# Phase 2: Phase 1 Gate Trio (UAT, Security & Architecture Review)

**Goal**: Independently verify Phase 1 foundation, workspace/transport, and orchestrator deliverables before opening Phase 3.

## Acceptance criteria

- Targeted offline tests pass covering `trace_annotate.py` (5+2 rules, FIFO/symlink, HTML autoescape, `MAKE_PIPE_RE` 50k ReDoS), `workspace.py` (Bob/`control`, `permissions.deny`, canary isolation, `ECLI-3.2`, `codex`/`gemini` guards), and `orchestrator.py` (overlapping-branch 50k ReDoS, `$VAR` single-pass/unknown, timeout kill, snapshot symlink/junction skip).
- Switch Gate 5a posts `security gate (phase 2): No blocking findings` after `uv run bobp make security-scan` and verifying Checks #1, #2, #4 (workspace/snapshot), #5, #8, #9.
- Morpheus confirms strictly acyclic DAG, `checks.py` backward compatibility, `G2-P5`/`G2-P6`, and clean module seams.

## Constraints

- Reviewers are distinct personas from implementer (Neo). Do not edit product code during review.
- Serialize `bobp make` calls; zero live LLM calls.

## Dependencies

- `phase-1-core-orch` (`EE-1.1`, `EE-1.2`, `EE-1.3`) complete.
