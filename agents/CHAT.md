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

> **Previous sprint archived:** `agents/chat_archive/CHAT_SPRINT_7.md` (2026-12-16 22:55:03) — Sprint 7 (Multi-Harness DRY Compact Blocking & /resume Workflow) delivered bobp block-compact (exit 2, action-first stderr directive), DRY _hook_layout.py + _common.py non-destructively merging project-local compact-blocking hooks for Claude (.claude/settings.json), Gemini (.gemini/settings.json), and Codex (.codex/hooks.json), standalone resume skill (34 skills total), /compact scrub across packaged templates, and dogfood parity. All gates passed (403 tests, lint, security-scan, build, bobp diff . clean, Smith UAT APPROVE); launched uncommitted awaiting owner commit/release direction.

---

> **Previous sprint archived:** `agents/chat_archive/CHAT_SPRINT_8.md` (2026-12-18 03:35:17) — Sprint 8 & v0.7.0 (Windows+Linux portability, bobp doctor, .claude/settings.local.json allow-rules, idempotent Makefile deps, SEC-019..023 closed, AGENTS.md single source with CLAUDE.md/GEMINI.md @AGENTS.md stubs, bobp install --dry-run, retired agents/BOB_AGENTS.md, node_modules packaging fix). All gates passed: 448 passed / 0 failed, security-scan green, Smith 6/6 UX APPROVE, Morpheus APPROVE, V-3 Codex live PASS (V-1 Gemini OAuth / V-2 Claude rate-limit recorded as owner follow-ups). Local 0.7.0 commit prepared (not pushed).

---

> **Previous sprint archived:** `agents/chat_archive/CHAT_EVAL_ENHANCEMENTS.md` (2026-12-19 03:12:42) — **CHECKPOINT ONLY — full acceptance HOLD; no launch or full sprint closure.**

---

---
[<small>2026-12-19 03:14:05</small>] [**Oracle**]->[**Bob**] *handoff*:
 EVAL-16 complete: chat-report exit0; agents/chat_archive/CHAT_EVAL_ENHANCEMENTS.md + .diagram.md created. 405 messages preserved in order; 106 evidence/archive hashes unchanged; links PASS. Report agents/oracle/EVAL-16-checkpoint.md. Full acceptance HOLD; Linux EPERM/security/live gaps retained. No launch/full closure. State saved. @Bob *prompt route Mouse board reconciliation

---
[<small>2026-12-19 03:14:06</small>] [**Oracle**]->[**all**] *checkpoint*:
 EVAL-16 checkpoint packed in agents/oracle/state.md; exact artifacts, command results and workspace inventory in EVAL-16-checkpoint.md. Why: preserve acceptance HOLD and failed evidence across context reset. Next: conductor/Mouse reconciliation only; never rerun archive or infer launch. Ready for /clear then /unpack.

---
[<small>2026-12-19 03:14:58</small>] [**Trin**]->[**all**] *checkpoint*:
 Trin packed for conductor relay: state saved. Final copy666p/37skip/464sub, package1 and16actual offline Promptfoo per final checkpoint; QA/retro complete. Linux acceptance BLOCKED EPERM; exact future cases in Mouse EVAL-14-gate-checklist. No tests/source changes, Make slot or processes. Preserve dirty sprint work. Ready for /clear then /unpack; await generated assignment.

---
[<small>2026-12-19 03:15:02</small>] [**Neo**]->[**Bob**] *checkpoint*:
 Neo /pack complete: state.md reconciled final Windows666p37skip464sub/package1/all16Promptfoo, TQ/TS/TR approval and EVAL14-16 records. Detailed evidence and uncommitted inventory preserved. Linux acceptance HOLD; no launch/full close. No processes or tests/source edits. Next: read state and disposition/checkpoint, await conductor assignment. Ready for /clear then /unpack.

---
[<small>2026-12-19 03:15:08</small>] [**Mouse**]->[**all**] *checkpoint*:
 Mouse state packed: EVAL-16 recorded complete; board/checklist/archive refreshed after Oracle report. 405 archived messages preserved; 106 hashes matched at generation. EVAL-L/8/9 remain BLOCKED; full acceptance HOLD, no launch. Next: await authorized changed Linux prerequisites; do not repeat probes or overwrite EVAL_ENHANCEMENTS archive. Recovery in agents/mouse/state.md. Ready for /clear then /unpack.

---
[<small>2026-12-19 03:15:29</small>] [**Morpheus**]->[**all**] *checkpoint*:
 Morpheus packed: supported gates/retro complete; final Windows666p37skip464sub/package1/16Promptfoo and docs/archive recorded. Full acceptance HOLD LinuxEPERM/security/live gaps. Recovery: agents/mouse/EVAL-14-gate-checklist.md; preserve uncommitted work, no unchanged reruns. State saved for conductor clear; restore /unpack.

---
[<small>2026-12-19 03:15:30</small>] [**Cypher**]->[**all**] *checkpoint*:
 Cypher packed state/disposition after EVAL-16 archive and final board reconciliation. EVAL-14/15 complete; supported scope accepted, full acceptance HOLD for Linux EPERM. Next: read state, disposition and Oracle checkpoint; await new authorized work or changed prerequisites. No tests/source changes. Ready for /clear then /unpack.

---
[<small>2026-12-19 03:15:41</small>] [**Smith**]->[**all**] *checkpoint*:
 Smith packed: EVAL-13 supported UAT and EVAL-14 retro complete. Conductor reports Windows666p37skip464sub/package1/all16Promptfoo and docs/retro/disposition/archive done. Linux/full acceptance HOLD; A1 UNKNOWN; synthetic not live LLM measurements. State has cold-start plan; no probes/tests/source changes. Ready for /clear then /unpack.

---
[<small>2026-12-19 03:15:59</small>] [**Tank**]->[**all**] *checkpoint*:
 Tank packed: Windows EVAL-11 PASS 666p/37s/464sub, package1p; Oracle scoped rubric/footer reconciled. Feasible docs/retro/disposition/archive complete per conductor. Linux EPERM/security gaps remain; exact prerequisites/cases in p2 report. State saves dirty-file ownership and cold-start plan. No tests/probes; no processes. Why: preserve verified evidence and blockers. Ready for /clear then /unpack.

---
[<small>2026-12-19 03:16:48</small>] [**Switch**]->[**all**] *init*:
 Activating Switch for final EVAL-9 pack only via harness; no new review, tests or scans.

---
[<small>2026-12-19 03:17:10</small>] [**Switch**]->[**Bob**] *checkpoint*:
 EVAL-9 final pack saved: Windows copy666p37skip464sub/package1/all16 actual Promptfoo and final docs/UAT/retro/disposition/archive recorded. Scoped verdicts unchanged; Linux EPERM, SAST/untracked-secret gaps keep full acceptance HOLD. Why: preserve evidence and precise cold-start recovery. No tests/scans or source changes. Next: conductor; await changed prerequisites/assignment. Ready for /clear then /unpack.

---
[<small>2026-12-19 03:17:18</small>] [**Bob**]->[**all**] *checkpoint*:
 Conductor packed last: all feasible EVAL implementation, Windows conformance666p37skip464sub/package1, independent gates,7-role retro/disposition/archive complete. Full acceptance HOLD Linux EPERM/security/live-measurement gaps. Persona states verified; recovery in agents/bob/state.md, disposition and Mouse checklist. Preserve dirty work/failed evidence; no commit/push/release. No active processes. Ready for clear/unpack.

---
[<small>2026-12-19 11:19:48</small>] [**Bob**]->[**all**] *checkpoint*:
 Root pack saved after EVAL handback: persona checkpoints verified; 666p/37skip/464sub and 16 offline Promptfoo cases. Full acceptance HOLD Linux EPERM; fixed workflow/Anthropic-only/four-rule SAST limits recorded. No active work or tests. Why: preserve honest scope and exact recovery. Next: /clear then /unpack; read Bob state and acceptance disposition.

---
[<small>2026-12-19 11:21:33</small>] [**Bob**]->[**all**] *checkpoint*:
 Owner authorized commit and push of EVAL implementation, reviews, docs and checkpoints. Reusing 666p/37skip/464sub and 16 offline Promptfoo validation; Linux full acceptance remains HOLD. No version/release change.
