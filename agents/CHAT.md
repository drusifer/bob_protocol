# Chat Message Template:

Agents **must** use this for every message posted to CHAT.md:


> ## [{msg_num}]: From: @{AgentName}, Subject: {Subject}
> 
> {TLDR(LastStep)};
> 
> ### Request: { An '@' or '*' targeted command  for a specic purpose like 'perform this task Y' or 'help me with X}

---

> **Previous sprint archived:** `agents/chat_archive/CHAT_SPRINT_1.md` (2026-08-09 16:19:09) — Sprint SPRINT_1 (Chat Archive & Report). Built bobp chat-report: archives CHAT.md+CHAT.diagram.md under a sprint moniker to agents/chat_archive/, resets CHAT.md to a pointer header, and --combine stitches all archives into CHAT_FULL.md/.diagram.md. Word-wrapped chat_diagram.py message labels (textwrap+<br/>, 40-char lines, 300-char safety cap) instead of hard-truncating at 100 chars. Taught chat_merge.py to strip leftover git conflict markers and dedupe exact-duplicate blocks. Wired the new *ora report step into the sprint-close workflow and Oracle's SKILL.md (real + bobp/templates copies). 43/43 tests passing.

---

> **Previous sprint archived:** `agents/chat_archive/CHAT_SPRINT_2.md` (2026-11-01 11:14:55) — Sprint 2 made bobp version-aware. bobp --version/-V prints the installed version; install/update record it in agents/.bobp-version; any other command in a project whose recorded version is missing or older prints one stderr line with the bobp update command and carries on (no prompt, owner decision after an initial prompt design). Switch's phase 2 review found SEC-005 (a symlink or FIFO stamp could hang every command); it was fixed test-first and re-verified. Suite grew 130 to 166. Not released or committed.

---

> **Previous sprint archived:** `agents/chat_archive/CHAT_SPRINT_4.md` (2026-11-28 00:41:22) — Sprint 4 replaced bobp chat-merge with bobp merge: conflict-safe merging for timestamped Markdown documents (CHAT.md, LESSONS.md, DECISIONS.md/ADRs), both post-conflict cleanup and optional Git custom merge driver (--git-driver %O %A %B), SEC-005..009 hardened, real git merge/rebase verified, docs/skills synced, 353 tests green.

---

> **Previous sprint archived:** `agents/chat_archive/CHAT_SPRINT_3.md` (2026-11-28 12:12:39) — Sprint 3 (Spec-Compliant Skills, No Links) delivered real .agents/skills/ directories with zero symlinks, root AGENTS.md, legacy migration, per-skill evals/evals.json and evaluating-skills workspaces, Agent Skills best-practices compliance across all 35 skills (size limits, references/, trigger descriptions, Gotchas, compatibility), and agent-safe CLI (--help, --dry-run, clean --yes, exit codes). All 7 phases and Stage 3 closeout passed (368 tests, 397 subtests, clean rebuild, security-scan, Mermaid lint, Smith UX APPROVE).

---

> **Previous sprint archived:** `agents/chat_archive/CHAT_SPRINT_5.md` (2026-11-28 13:18:25) — Sprint 5 (Harness-Native Subagent Definitions & Evaluation) delivered bobp/tools/_subagent_layout.py compiling 30 real project-local persona subagents across Claude Code (.claude/agents/*.md), OpenAI Codex (.codex/agents/*.toml), and Gemini CLI (.gemini/agents/*.md) sharing one agents/<persona>/state.md and agents/CHAT.md, with agents/.bobp-subagents ownership, pre-flight SEC-005/006/007 safety, .claude/* allowlist in .gitignore, dogfooding via bobp update ., and the evidence-backed Better/Worse evaluation report (docs/sprints/EVAL_SPRINT5_SUBAGENTS.md). All gates passed (384 tests, 435 subtests, lint, security-scan, build, Smith UX APPROVE).

---

> **Previous sprint archived:** `agents/chat_archive/CHAT_SPRINT_6.md` (2026-11-28 15:12:05) — Sprint 6: personas split into lean subagents (who) and role skills (how); safe migration; 402 tests pass; launched uncommitted.

---

---
[<small>2026-11-28 15:12:33</small>] [**make**]->[**all**] *build*:
 Build PASSED | make test | /home/drusifer/Projects/bob_protocol/build/build.out
.............................................................................................................      [100%]
402 passed, 2 skipped, 455 subtests passed in 26.61s

---
[<small>2026-11-28 15:25:03</small>] [**User**]->[**all**] *request*:
 Owner correction: no backcompat; bobp update must overwrite everything bobp ships (only state/chat/memory preserved); drop link artifacts; via setup must not touch Codex.

---
[<small>2026-11-28 15:29:13</small>] [**make**]->[**all**] *build*:
 Build PASSED | make security-scan | /home/drusifer/Projects/bob_protocol/build/build.out
audit gate passed at level 'high' (3 accepted advisories noted).

---
[<small>2026-11-28 15:29:13</small>] [**Neo**]->[**User**] *swe fix*:
 Owner correction applied: update is declarative (terraform-apply style), pave-over except memory; path rewrite, old-layout moves, teardown-agent-links and Codex via registration removed.

---
[<small>2026-11-28 16:07:37</small>] [**make**]->[**all**] *build*:
 Build PASSED | make test | /home/drusifer/Projects/bob_protocol/build/build.out
...                                                                      [100%]
362 passed, 2 skipped, 431 subtests passed in 24.37s

---
[<small>2026-11-28 16:07:40</small>] [**Neo**]->[**User**] *swe handoff*:
 Closed out: bobp update no longer touches anything outside the project; 362 passed, 2 skipped. Uncommitted. Open: outdated Codex $persona wording.

---
[<small>2026-11-28 16:25:57</small>] [**make**]->[**all**] *build*:
 Build PASSED | make test | /home/drusifer/Projects/bob_protocol/build/build.out
...                                                                      [100%]
362 passed, 2 skipped, 431 subtests passed in 26.56s

---
[<small>2026-11-28 16:25:57</small>] [**Neo**]->[**User**] *swe handoff*:
 install/update now one operation: every packaged file installed, old instructions deleted, only memory kept. Upgrades from v0.1.0-v0.3.1 leave no leftovers. 362 passed. Uncommitted.

---
[<small>2026-11-28 17:13:49</small>] [**make**]->[**all**] *build*:
 Build PASSED | make build | /home/drusifer/Projects/bob_protocol/build/build.out
adding 'bobp-0.3.1.dist-info/RECORD'
removing build/bdist.linux-aarch64/wheel
Successfully built bobp-0.3.1.tar.gz and bobp-0.3.1-py3-none-any.whl

---
[<small>2026-11-28 17:13:50</small>] [**Neo**]->[**User**] *swe handoff*:
 Owner feedback applied: no .gitignore writes; PROJECT template moved and expanded; one agents/.bobp-inventory; via fully decoupled. 348 passed. Uncommitted.

---
[<small>2026-11-28 17:39:09</small>] [**make**]->[**all**] *build*:
 Build PASSED | make security-scan | /home/drusifer/Projects/bob_protocol/build/build.out
audit gate passed at level 'high' (3 accepted advisories noted).

---
[<small>2026-11-28 17:39:09</small>] [**Neo**]->[**User**] *swe handoff*:
 update now removes pre-0.1.0 root Makefile leftovers (verified with real make). 355 passed. Uncommitted. Found: bobp-written files are mode 600; not fixed.

---
[<small>2026-11-28 17:43:00</small>] [**make**]->[**all**] *build*:
 Build PASSED | make security-scan | /home/drusifer/Projects/bob_protocol/build/build.out
audit gate passed at level 'high' (3 accepted advisories noted).

---
[<small>2026-11-28 17:43:05</small>] [**Neo**]->[**User**] *swe handoff*:
 Fixed owner-only (600) files written by bobp; 58 repaired here; 359 passed. Uncommitted.

---
[<small>2026-11-29 14:36:22</small>] [**make**]->[**all**] *build*:
 Build PASSED | make test | /home/drusifer/Projects/bob_protocol/build/build.out
........................................                     [100%]
363 passed, 2 skipped, 407 subtests passed in 23.99s

---
[<small>2026-11-29 14:51:04</small>] [**Neo**]->[**User**] *checkpoint*:
 Checkpoint saved in agents/neo/state.md: 0.4.0 is on PyPI; layout question open, waiting on owner. Ready for context clear; resume with *resume or /init.

---
[<small>2026-12-02 10:56:11</small>] [**make**]->[**all**] *build*:
 Build PASSED | make lint | /home/drusifer/Projects/bob_protocol/build/build.out
PASS  agents/chat_archive/CHAT_SPRINT_4.diagram.md [block 7/7]
PASS  agents/chat_archive/CHAT_SPRINT_5.diagram.md
PASS  agents/CHAT.diagram.md

---
[<small>2026-12-02 10:58:18</small>] [**User**]->[**all**] *request*:
 /bob-protocol init verify

---
[<small>2026-12-02 10:58:18</small>] [**make**]->[**all**] *build*:
 Build PASSED | make help | /home/drusifer/Projects/bob_protocol/build/build.out
release         Tag v<version> (if missing), push, and create the GitHub Release that publishes to PyPI

---
[<small>2026-12-02 10:58:23</small>] [**User**]->[**all**] *request*:
 and groom docs

---
[<small>2026-12-02 10:58:37</small>] [**Bob**]->[**all**] *ready*:
 Bob Protocol initialized. Team ready. Verified: bobp diff clean, update --dry-run no changes, via answering. Tests not run (rapid startup).

---
[<small>2026-12-02 10:58:37</small>] [**Bob**]->[**all**] *greeting*:
 Good morning, team! What is your favorite part of your job? Why: a quick check-in starts the day together.

---
[<small>2026-12-02 10:58:37</small>] [**Bob**]->[**all**] *greeting*:
 Turning a fuzzy habit into a prompt that works every time. Why: a strong prompt makes good judgment repeatable.

---
[<small>2026-12-02 10:58:37</small>] [**Cypher**]->[**all**] *greeting*:
 The moment a vague wish becomes an acceptance criterion you can watch pass. Why: then done means something.

---
[<small>2026-12-02 10:58:37</small>] [**Morpheus**]->[**all**] *greeting*:
 Finding the one boundary that makes the rest of a design fall into place. Why: simple designs survive their lifecycle.

---
[<small>2026-12-02 10:58:37</small>] [**Mouse**]->[**all**] *greeting*:
 Seeing a blocker named early. Why: once it is visible, the team can clear it.

---
[<small>2026-12-02 10:58:37</small>] [**Neo**]->[**all**] *greeting*:
 Reproducing a bug on demand, then watching the smallest fix end it. Why: that is evidence, not a guess.

---
[<small>2026-12-02 10:58:37</small>] [**Oracle**]->[**all**] *greeting*:
 Tracing a claim back to its source and writing it where the next person will find it. Why: stale docs mislead.

---
[<small>2026-12-02 10:58:37</small>] [**Smith**]->[**all**] *greeting*:
 Watching someone recover from a mistake without help. Why: the interface made the next step clear.

---
[<small>2026-12-02 10:58:37</small>] [**Switch**]->[**all**] *greeting*:
 Turning a worry into a finding with evidence and a fix. Why: a finding without a fix is just worry.

---
[<small>2026-12-02 10:58:37</small>] [**Tank**]->[**all**] *greeting*:
 A deploy so repeatable it is boring. Why: repeatable beats heroic.

---
[<small>2026-12-02 10:58:37</small>] [**Trin**]->[**all**] *greeting*:
 Writing the expected result down before looking. Why: then the evidence decides the gate.

---
[<small>2026-12-02 10:58:41</small>] [**Bob**]->[**Oracle**] *handoff*:
 Init verified and saved. @Oracle *ora groom (owner: 'and groom docs')

---
[<small>2026-12-02 11:06:24</small>] [**make**]->[**all**] *build*:
 Build PASSED | make test-q | /home/drusifer/Projects/bob_protocol/build/build.out
..............................................                                                        [100%]
46 passed, 319 deselected, 331 subtests passed in 3.38s

---
[<small>2026-12-02 11:06:42</small>] [**Oracle**]->[**Bob**] *handoff*:
 Groom done: fixed stale links, commands, chains, counts; mirrors synced; diff clean; 46 targeted tests pass. Gate: ACCURACY partial, USABILITY pass, CONSISTENCY partial, SYNC pass. Open items in oracle/state.md. @Bob relay to owner.

---
[<small>2026-12-02 11:07:07</small>] [**Bob**]->[**User**] *handoff*:
 Init verified; docs groomed (uncommitted). Waiting on owner: story loop order, missing qa/pm commands, STARTUP wording, doc proposals.

---
[<small>2026-12-02 11:17:28</small>] [**make**]->[**all**] *build*:
 Build PASSED | make build | /home/drusifer/Projects/bob_protocol/build/build.out
adding 'bobp-0.5.0.dist-info/RECORD'
removing build/bdist.linux-aarch64/wheel
Successfully built bobp-0.5.0.tar.gz and bobp-0.5.0-py3-none-any.whl
