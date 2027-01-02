- [x] **EE-1.1:** Add `"uvx": ("uvx",)` to `bobp/tools/_tools.py::KNOWN_TOOLS` (`SEC-019`). Harden `bobp/tools/trace_annotate.py` (preserve 5 `BUILTIN_RULES`, fix quadratic `MAKE_PIPE_RE`, use `open_nofollow | O_NONBLOCK | S_ISREG` + byte caps in `load_rules()`/`parse_session()`, avoid symlink-following `stat()` in `sessions_for_date()`, validate `find_project_dir()`, enable `autoescape=True` + JS-string escape in `onclick`, linear Bash classifier ignoring quoted prose, redacted `printable()` `summarize_input()`). Add `AP-SHELL-REWRITE` & `AP-PERMISSION-DENIAL` to authoritative `bobp/tools/trace_rules.json` (backfilling defaults in `load_rules()`), sync `agents/tools/trace_rules.json` via `uv run bobp update .`, and add unit + 50k-char alarm-guarded `MAKE_PIPE_RE` ReDoS tests.
  (*Owner: Neo | Level: L2 | Trace: STORY-EE-3 AC 3, 6; ARCH_EVALS_EVOLVE.md §3; Switch Check #8 | Verification: `uv run bobp diff .` clean, zero `trace_annotate` imports from `bobp.eval`, and `uv run bobp make test-q ARGS="-k 'trace_annotate or _tools'"` passes offline*)

```bobp-handoff
{"version": 2, "loop": "phase-1", "kind": "impl", "step": "1 - tool registry & trace_annotate hardening",
 "output": "Updated _tools.py, trace_annotate.py, trace_rules.json, synced agents/tools/trace_rules.json, and regression tests",
 "next": "EE-1.2 (Neo)"}
```

## Result
PASS — Added `"uvx"` to `KNOWN_TOOLS`, hardened `trace_annotate.py` (safe I/O, `lstat`, linear `MAKE_PIPE_RE`/Bash lexer, `AP-SHELL-REWRITE`, `AP-PERMISSION-DENIAL`, pre-truncation redaction, HTML autoescape + JS `onclick` escape), synced `trace_rules.json` (`diff clean`); `31 passed, 39 subtests` (`0.41s`, `build/build.out`).
