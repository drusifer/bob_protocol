# Smith Live E2E UX Verification — `IEVAL-3.2` (`bobp eval`)

- **Date:** 2026-12-20
- **Reviewer:** Smith (HCI Expert & UX Advocate)
- **Task:** `IEVAL-3.2` (`*user test`, Phase 3 Sprint Closeout)
- **Trace:** `STORY-IEVAL-1` AC5–6; `STORY-IEVAL-4` AC1; `STORY-IEVAL-5..6`
- **Scratch / Evidence Dir:** `build/smith-ieval-3.2/` (no `/tmp` used; no product code, tests, `Makefile`, or task board modified)
- **Verdict:** **APPROVE** (`*user approve`) → handoff to `@Cypher *pm launch IEVAL-3.3`

## Rubric Verdict

`rubric LOOP_UAT: REALIS=S MATRIX=A ERGON=S DEFECT=A GOAL=S`
`rubric UAT: COVER=PASS STEPS=PASS EVID=PASS FAIL=PASS DATA=PASS`

*(Non-blocking polish items P1–P4 noted honestly below; zero blocking UX defects found.)*

## Live E2E Probe Log

All CLI invocations used `uv run bobp` (never bare `bobp`).

| # | Probe Command | Expected | Actual | HCI Heuristic | Verdict |
|---|---|---|---|---|---|
| 1 | `uv run bobp eval --help` | Exit `0`; discoverable 5-verb grammar + exit codes `0`/`1`/`2` | Exit `0` (`0.13s`); lists `setup`, `snapshot`, `demo`, `run`, `report` with concise descriptions and `0`/`1`/`2` epilog | Help & documentation / Recognition rather than recall | **PASS** |
| 2 | `uv run bobp eval setup` | Exit `0`; clear status and install instructions; no auto-install | Exit `0` (`0.09s`); prints `bobp[evals] (inspect-ai): installed`, `never auto-installed by bobp`, `pip install 'bobp[evals]'`, and `uv sync --extra evals` | Visibility of system status / User control | **PASS** |
| 3 | `uv run bobp eval {demo,run,report,snapshot} --help` | Exit `0`; consistent flags and clear usage | Exit `0` (`0.12–0.15s`); all 4 subcommands document options and `0`/`1`/`2` exit codes; `demo --help` includes exit-`0` semantics note | Consistency and standards / Help | **PASS** |
| 4 | `uv run bobp eval demo --scenario good --log-dir build/smith-ieval-3.2/demo-good` | Exit `0`; fast offline run; `SYNTHETIC` header + row label; `inspect view` hint | Exit `0` (`4.27s`, elapsed `0.80s`); `[SYNTHETIC — mockllm/model, not a live benchmark]` header; `PASS`, `Quality 100`, `Tokens 16600`, `SYNTHETIC; scenario=good`; prints `inspect view --log-dir build/smith-ieval-3.2/demo-good` and exit-`0` footnote | Visibility of system status / Honest labeling / Next step clarity | **PASS** |
| 5 | `uv run bobp eval demo --scenario missing-usage --log-dir build/smith-ieval-3.2/demo-missing-usage` | Exit `0`; `N/A` tokens distinct from `0`/`FAIL`; `SYNTHETIC` labels + hint | Exit `0` (`4.03s`, elapsed `0.78s`); `PASS`, `Quality 100`, `Tokens N/A`, `SYNTHETIC; scenario=missing-usage; no-usage`; header + hint + footnote present | Match between system & real world / Honesty | **PASS** |
| 6 | `uv run bobp eval demo --scenario wrong --log-dir build/smith-ieval-3.2/demo-wrong` | Exit `0` with `FAIL` verdict clearly shown; single-scenario note | Exit `0` (`4.09s`, elapsed `0.77s`); `FAIL`, failing cases named (`touch,transitive,point_bridge,late_bridge,+1`), exit-`0` footnote directs user to `Correctness` column | Error recognition / Status clarity | **PASS** |
| 7 | `uv run bobp eval demo --scenario missing-scan --log-dir build/smith-ieval-3.2/demo-missing-scan` | Exit `0`; `Quality N/A` distinct from `0`/`100`; `ERROR` verdict | Exit `0` (`4.08s`, elapsed `0.83s`); `ERROR`, `Quality N/A`, `Tokens 14188`, `SYNTHETIC; scenario=missing-scan; exit 1; no-scan` | Honesty / Diagnostic clarity | **PASS** |
| 8 | `uv run bobp eval report --log-dir build/smith-ieval-3.2/demo-good` | Exit `0`; clean readable table + `inspect view` hint | Exit `0` (`2.25s`); clean aligned table identical to `demo` summary plus `inspect view --log-dir ...` hint | Consistency / Minimalist design | **PASS** |
| 9 | `uv run bobp eval report --log-dir build/smith-ieval-3.2/demo-missing-usage` | Exit `0`; `N/A` tokens preserved on log readback | Exit `0` (`1.95s`); `Tokens N/A`, `SYNTHETIC` header + row preserved | Consistency / Honesty | **PASS** |
| 10 | `uv run bobp eval report --log-dir build/smith-ieval-3.2/demo-good --json-out build/smith-ieval-3.2/good-report.json` | Exit `0`; valid `schema_version: 1` JSON | Exit `0` (`2.25s`); writes clean JSON (`schema_version: 1`, `synthetic_present: true`, `synthetic: true`, `total_tokens: 16600`, `correctness: "PASS"`) | Consistency / Machine readability | **PASS** |
| 11 | `uv run bobp eval report --log-dir build/smith-ieval-3.2/demo-missing-usage --json-out build/smith-ieval-3.2/missing-usage-report.json` | Exit `0`; missing usage encoded as `null`, not `0` | Exit `0` (`1.94s`); `total_tokens: null`, `synthetic: true`, `correctness: "PASS"` | Honesty / Error prevention | **PASS** |
| 12 | `uv run bobp eval report --log-dir build/smith-ieval-3.2/demo-good --json` | Clear JSON output or clear unknown-flag error | Exit `2` (`0.12s`); stderr: `bobp eval: argument --json-out: expected one argument` (argparse prefix matching on `--json-out`) | Error recovery / Predictability | **PASS w/ Polish (P1)** |
| 13 | `uv run bobp eval report --log-dir build/smith-ieval-3.2/no-such-dir` | Exit `1`; clear missing-dir error | Exit `1` (`0.12s`); stderr names exact missing path (`...does not exist.`) | Help users diagnose & recover | **PASS** |
| 14 | `uv run bobp persona-eval` | Exit `1`; clear unknown-subcommand error listing `eval` | Exit `1` (`0.04s`); stderr: `bobp: unknown subcommand 'persona-eval'`; stdout lists sorted subcommands including `eval` | Error recovery / Discoverability | **PASS** |
| 15 | `uv run bobp eval run --models anthropic/claude-sonnet-4-0 --dir local=bobp/templates` | Exit `2`; clear refusal without `--allow-paid`, zero network calls | Exit `2` (`0.09s`); stderr: `bobp eval: Model 'anthropic/claude-sonnet-4-0' is not 'mockllm/model'. Paid/live models require explicit --allow-paid confirmation.` | Error prevention / User control | **PASS** |
| 16 | `uv run bobp eval snapshot --dir installed=.agents --out build/smith-ieval-3.2/bad-snap` | Exit `2`; rejects non-packaged layout naming missing paths | Exit `2` (`0.10s`); rejects and lists missing `bobp/templates/...` paths (truncated mid-path at `bobp/temp...` — see P3) | Error prevention / Recovery | **PASS w/ Polish (P3)** |
| 17 | `uv run inspect view --help` | Confirm `--log-dir` flag matches printed hint and loopback is default | Exit `0`; `--log-dir TEXT` matches hint; `--host` says non-loopback binds require authorization or `--unsafe-allow-unauthenticated` | Consistency / Safe defaults | **PASS** |

### Prompt Text Check (`bobp/eval/tasks/interval_merge.json`)

- Verified live: prompt uses plain English (`boundary number`, `start > end`, concrete overlap/touching/gap/empty/negative/zero-length examples, `ValueError`, generator rejection without consumption, no-mutation rule) with **zero** `"endpoints"` jargon in user-visible prompt text. (Internal test case IDs such as `string_endpoint` are non-user-facing.)

## Gate 2 Polish Notes Status (`agents/smith/INSPECT_EVAL-gate2-review.md`)

1. **`--snapshot` flag meaning between `demo` and `run`:** **ADDRESSED** — Both `demo --help` and `run --help` explicitly accept either a `snapshot.json` file or packaged `bobp/templates/` directory.
2. **`demo` exit `0` semantics on failure scenarios:** **ADDRESSED** — Explained in both `bobp eval demo --help` and the printed footer (`Note: exit 0 means the demo completed and wrote logs; check the Correctness column for the verdict.`).
3. **Failure-modes table completeness (`missing git` row):** **OPEN (non-blocking doc note)** — Historical `docs/sprints/ARCH_INSPECT_EVAL.md` still omits a dedicated `missing git` row (exit `1` remains covered by contract).
4. **Illustrative example row combining `missing-usage, missing-scan`:** **ADDRESSED** — Live `demo --scenario` outputs scope `Notes` cleanly to the selected scenario (`no-usage` vs `exit 1; no-scan`).
5. **Verify `inspect view` hint & loopback default:** **ADDRESSED** — Verified via `uv run inspect view --help` (`--log-dir TEXT` matches; non-loopback requires auth or `--unsafe-allow-unauthenticated`).

## Non-Blocking UX Polish Items (Future Backlog)

- **P1 (`report --json` vs `--json-out FILE`):** Bare `--json` is accepted as an abbreviated prefix for `--json-out` by `argparse` and fails with `bobp eval: argument --json-out: expected one argument` (exit `2`). Future tweak: either disable `allow_abbrev` for clearer unknown-flag messaging, or add `--json` to stream JSON directly to stdout.
- **P2 (`--json-out` write confirmation):** `report --log-dir ... --json-out <file>` prints the table to stdout with no confirmation line naming the written JSON file. A one-line `Wrote JSON report: <file>` footer would reassure users the export succeeded.
- **P3 (`snapshot` missing-path truncation):** When an installed `.agents/` directory is passed to `bobp eval snapshot --dir`, the error message truncates mid-path (`bobp/temp...`) and does not append a hint that only the packaged `bobp/templates/` layout is supported.
- **P4 (`ARCH_INSPECT_EVAL.md` `missing git` row):** Same non-blocking doc note as Gate 2 #3.

## Decision

**APPROVE (`*user approve`)** — `bobp eval` delivers clear, honest, forgiving CLI ergonomics across all checked paths: plain-English task prompt, unmistakable `SYNTHETIC` header + per-row labels, `N/A`/`null` strictly distinct from `0`/`PASS`/`100`, copy-pasteable loopback-safe `inspect view --log-dir <dir>` hint, fast offline mock runs (~4s), hard `--allow-paid` gate (exit `2`), and clean `bobp persona-eval` retirement (exit `1`, lists `eval`). No blocking UX defects remain. Ready for `@Cypher *pm launch IEVAL-3.3`.
