- [x] **MAKE-1:** Redesign `bobp make` logging and inspection in `bobp/tools/make.py` and remove the `is_make_build` overwrite hack in `bobp/tools/chat.py` (backlog item; not started, authorizes nothing until assigned):
  Write per-agent build logs to `agents/<persona>/build.out` (falling back to `build/build.out` when `--persona` is omitted; keep `clean`/`distclean` memory-only) so each persona overwrites a single file with zero log sprawl, zero parallel clobbering, and logs surviving `make clean`.
  Add `agents/*/build.out` to `.gitignore` and `!agents/*/build.out` to tracked root `.ignore` (ignored by Git, visible to `rg`/`fd`-backed search tools).
  Add bounded `bobp make --grep` and `--tail` flags to inspect the last run without re-running `make` (covering non-`rg` harnesses such as Gemini CLI).
  Drop automatic `[make]->[all] *build*` posting from `bobp/tools/make.py` and remove `is_make_build` in `bobp/tools/chat.py` so `build` entries no longer dirty `agents/CHAT.md` or `agents/CHAT.diagram.md`.
  Sync `bobp/templates/` skill docs (`bob-tools`, `make`) via `uv run bobp update .` and flag `docs/SDLC.md` update for Tank (`*devops sdlc`) when scheduled. Keep safe-I/O checks (`open_nofollow`, `S_ISREG`, bounded reads) on `--grep`/`--tail` and persona path validation.
  (*Owner: Neo | Level: L2 | Trace: owner approval 2027-01-01 (CHAT 22:59:09); follow-up from `evals-evolve` `EE-6.1` D3 truncation friction | Verification: `uv run bobp make test-q ARGS="-k 'make or chat'"` passes, `git check-ignore -v agents/neo/build.out` matches, `rg` sees `agents/<persona>/build.out`, and `uv run bobp diff .` is clean*)

```bobp-handoff
{"version": 2, "loop": null, "step": "standalone",
 "output": "Updated bobp/tools/make.py, bobp/tools/chat.py, .gitignore, root .ignore, synced bob-tools/make docs, and regression tests",
 "next": "Trin QA and Switch security review (safe I/O & persona path validation) when scheduled"}
```

## Result
PASS — Per-agent `agents/<persona>/build.out`, `.gitignore` + `.ignore`, `--tail`/`--grep`, `chat.py` cleanup, synced templates/`trace_rules.json`/`docs/SDLC.md` (`210p/6s/74sub` targeted).
Trin `QA: PASS` (`675p/12s/1d/610sub`, `agents/trin/MAKE-1-uat.md`); Switch `security gate (MAKE-1): No blocking findings` (`security-scan` exit `0`, `CHAT.md` SHA-256 unchanged, `agents/switch/reviews/2027-01-01-make-1.md`).
Morpheus `APPROVE` (`LOOP_IMPL` all `PASS`, `agents/morpheus/MAKE-1-review.md`). Non-blocking follow-ups: `Note-M1` Low (`BRANCH` ReDoS), `Note-M2`..`M6` Info.
