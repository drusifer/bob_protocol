# Phase 3 — Verification & Security Gate

Verify the full test suite, package build, offline CLI smoke, security scans, and `workspace.py` security review.

## Ordering & Constraints

- Prerequisites: Phase 1 and Phase 2 complete.
- Coordinate the single `bobp make` slot sequentially between `ECLI-3.1` (Trin) and `ECLI-3.2` (Switch).
- No live/paid harness runs during automated verification; smoke uses `setup`/`prepare`/`run --dry-run`/`score`/`report`.
