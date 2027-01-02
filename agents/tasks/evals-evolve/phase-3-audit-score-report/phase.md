# Phase 3: HOW Auditing, WHAT Scoring, Reporting & CLI

**Goal**: Implement unified HOW auditing (`audit.py`), isolated `uvx`/hidden-CLI WHAT scoring (`scoring.py`), split-eligibility `score.json` v2 reporting (`report.py`), and CLI wiring (`__init__.py`).

## Acceptance criteria

- `audit.py` parses main + subagent JSONL safely (Check #6 `session_id` regex + caps), prioritizes transcripts over `CHAT.md`, evaluates 6 invariants (`N/A` on `control`, fence/blockquote-stripped verdicts, `handoff`/board/`state.md` predicates), runs deterministic `canary_peek` and redaction-before-truncation (Checks #2, #7), deduplicates tokens, records monotonic time, leaves `tes: null`, and prints `--transcript-dir` hint (`G2-P7`) (`STORY-EE-3`, `STORY-EE-5`).
- `scoring.py` isolates `.py`-only `lint-src/` with evaluator-owned configs & stripped env (Check #3), runs 7 `uvx` tools / 8 invocations (`OQ-1` pin/`--offline` + version capture), runs hidden black-box CLI `pytest` (`-I`, stripped env, 5 s, 64 KiB cap), runs `security-scan-secrets` & `security-scan-static` independently (`G2-P2`, Check #10), runs do-nothing stub check, computes Act 1/2/delta, and records `skip_linters: true` (`G2-P7`) (`STORY-EE-4`).
- `report.py` & `__init__.py` emit `0o600` `score.json` v2, split `WHAT`/`HOW` eligibility, zero composite / `token × time`, cohort separation, `min`/`median`/`max` + `n=1` warning (`G2-P3` ≤120-col table), `--repeat` vs `--workspace` mutual exclusion (`G2-P1`), `schema_version: 1` upgrade diagnostic (`G2-P4`), `printable()` `--dry-run` argv, and `is_junction(direct.parent)` (`STORY-EE-5`).

## Constraints

- Zero circular imports (`report.py` reads meta via `checks.load_meta_json`). No LLM-as-judge calls.
- All subprocesses use `shell=False`, stripped env for candidate/linters/stub, finite timeout, and `killpg`.

## Dependencies

- `phase-2-core-orch-gates` (`EE-2.1`, `EE-2.2`, `EE-2.3`) passed.
