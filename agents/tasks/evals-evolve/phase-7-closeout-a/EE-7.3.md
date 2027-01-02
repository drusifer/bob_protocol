- [x] **EE-7.3:** Execute `*user test` + `*user feedback`: run live offline E2E UX probes of `uv run bobp eval setup`, `prepare` (Bob + `--control`), `run --dry-run` & `--cmd` stub, `score`, `report` (≤120-col table, `SYNTHETIC`/`CONTROL`, `WHAT`/`HOW` eligibility, `n=1` warning, `schema_version: 1` upgrade diagnostic), unknown `--scenario` exit `2` listing valid options, and retired `persona-eval` message. Post `rubric UAT` verdict under `agents/smith/`.
  (*Owner: Smith | Level: L2 | Trace: STORY-EE-1..6; G2-P3/G2-P4; sprint-close Step 8 | Verification: `agents/smith/EE-7.3-uat.md` records PASS/FAIL per probe, `rubric UAT` line, and `*user approve`/`*user reject` verdict*)

```bobp-handoff
{"version": 2, "loop": "phase-7", "kind": "user", "step": "3 - live offline E2E UX test",
 "output": "agents/smith/EE-7.3-uat.md and UAT gate verdict",
 "next": "EE-8.1 (Mouse)"}
```

## Result
APPROVE — 19/19 offline E2E UX probes PASS, 0 blocking defects (`max 100 cols`, `SYNTHETIC`/`CONTROL`, `WHAT`/`HOW` split, `n=1`/`n=2`, zero composite, `0700`/`0600` canary). `rubric UAT` & `LOOP_UAT` PASS; 8 non-blocking polish notes `UX-P1`..`UX-P8`. Report: `agents/smith/EE-7.3-uat.md`.
