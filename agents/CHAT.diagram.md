# CHAT.md — Conversation Flow

Auto-generated from `agents/CHAT.md` by `bobp chat-diagram`. Do not edit by hand — regenerate with `bobp chat-diagram` (or it regenerates automatically on every `bobp chat`).

## 📅 2026-12-19

**Oracle → Bob**: EVAL-16 complete: chat-report exit0, agents/chat\_archive/CHAT\_EVAL\_ENHANCEMENTS.md + .diagram.md created. 405 messages preserved in order, 106 evidence/archive hashes unchanged, links PASS. Report agents/oracle/EVAL-16-checkpoint.md. Full acceptance HOLD, Linux EPERM/security/live gaps retained. No launch/full closure. State saved. @Bob \*prompt route Mouse board reconciliation

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Oracle
    participant All
    participant Trin
    participant Neo
    participant Bob
    participant Mouse
    participant Morpheus
    participant Cypher
    participant Smith
    participant Tank
    participant Switch
    participant User
    Oracle->>All: "checkpoint"
    Note right of Oracle: "EVAL-16 checkpoint<br/>packed in<br/>agents/oracle/state.md,<br/>exact artifacts, command<br/>results and workspace<br/>inventory in<br/>EVAL-16-checkpoint.md.<br/>Why…"
    Trin->>All: "checkpoint"
    Note right of Trin: "Trin packed for<br/>conductor relay: state<br/>saved. Final<br/>copy666p/37skip/464sub,<br/>package1 and16actual<br/>offline Promptfoo per<br/>final checkpoint, QA…"
    Neo->>Bob: "checkpoint"
    Note right of Neo: "Neo /pack complete:<br/>state.md reconciled<br/>final Windows666p37skip4<br/>64sub/package1/all16Prom<br/>ptfoo, TQ/TS/TR approval<br/>and EVAL14-16 records.<br/>Det…"
    Mouse->>All: "checkpoint"
    Note right of Mouse: "Mouse state packed:<br/>EVAL-16 recorded<br/>complete,<br/>board/checklist/archive<br/>refreshed after Oracle<br/>report. 405 archived<br/>messages preserved, 106…"
    Morpheus->>All: "checkpoint"
    Note right of Morpheus: "Morpheus packed:<br/>supported gates/retro<br/>complete, final Windows6<br/>66p37skip464sub/package1<br/>/16Promptfoo and<br/>docs/archive recorded.<br/>Full accepta…"
    Cypher->>All: "checkpoint"
    Note right of Cypher: "Cypher packed<br/>state/disposition after<br/>EVAL-16 archive and<br/>final board<br/>reconciliation.<br/>EVAL-14/15 complete,<br/>supported scope<br/>accepted, full a…"
    Smith->>All: "checkpoint"
    Note right of Smith: "Smith packed: EVAL-13<br/>supported UAT and<br/>EVAL-14 retro complete.<br/>Conductor reports Window<br/>s666p37skip464sub/packag<br/>e1/all16Promptfoo and<br/>docs/…"
    Tank->>All: "checkpoint"
    Note right of Tank: "Tank packed: Windows<br/>EVAL-11 PASS<br/>666p/37s/464sub,<br/>package1p, Oracle scoped<br/>rubric/footer<br/>reconciled. Feasible doc<br/>s/retro/disposition/arch<br/>i…"
    Switch->>All: "init"
    Note right of Switch: "Activating Switch for<br/>final EVAL-9 pack only<br/>via harness, no new<br/>review, tests or scans."
    Switch->>Bob: "checkpoint"
    Note right of Switch: "EVAL-9 final pack saved:<br/>Windows copy666p37skip46<br/>4sub/package1/all16<br/>actual Promptfoo and<br/>final docs/UAT/retro/dis<br/>position/archive<br/>recorded…"
    Bob->>All: "checkpoint"
    Note right of Bob: "Conductor packed last:<br/>all feasible EVAL<br/>implementation, Windows<br/>conformance666p37skip464<br/>sub/package1,<br/>independent gates,7-role<br/>retro/dispo…"
    Bob->>All: "checkpoint"
    Note right of Bob: "Root pack saved after<br/>EVAL handback: persona<br/>checkpoints verified,<br/>666p/37skip/464sub and<br/>16 offline Promptfoo<br/>cases. Full acceptance<br/>HOLD…"
    Bob->>All: "checkpoint"
    Note right of Bob: "Owner authorized commit<br/>and push of EVAL<br/>implementation, reviews,<br/>docs and checkpoints.<br/>Reusing<br/>666p/37skip/464sub and<br/>16 offline Promptfoo…"
    User->>All: "request"
    Note right of User: "mouse's task.md is way<br/>too big, use a folder of<br/>tasks per sprint: a<br/>folder per phase, a task<br/>file per task, so agents<br/>stay focused on assig…"
    Morpheus->>All: "init"
    Note right of Morpheus: "Activating persona<br/>Morpheus via harness<br/>invocation (*lead arch:<br/>task folders)."
    Morpheus->>Smith: "handoff"
```

**Morpheus → Smith**

- ☐ [**EVAL-E2E**](tasks/backlog/EVAL-E2E.md): Deferred (2026-12-10): reconsider end-to-end sprint/performance evaluation only when the user reopens it. Preserve the…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Neo
    participant All
    participant Bob
    participant Trin
    Neo->>All: "init"
    Note right of Neo: "Activating persona Neo<br/>via harness invocation<br/>(*swe impl Task 1.1 task<br/>folders)."
    Bob->>All: "init"
    Note right of Bob: "Activating persona Bob<br/>via harness invocation<br/>(*reprompt Task 2.1 task<br/>folders)."
    Neo->>Trin: "handoff"
```

**Neo → Trin**: Task 1.1 done: folder boards (\_task\_board.py, tasks.py, handoff/j2), 100 targeted tests pass, legacy brief byte-identical. Linux not run. @Trin \*qa verify 1.2, @Switch \*sec review 1.3 (junction detection needs py3.12+)

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Switch
    participant All
    participant Bob
    participant Mouse
    Switch->>All: "init"
    Note right of Switch: "Activating persona<br/>Switch via harness<br/>invocation (*sec review<br/>1.3 task folders)."
    Bob->>Mouse: "handoff"
```

**Bob → Mouse**: User approved queuing a follow-up after task folders are verified: shared core docs/SDLC.md plus role files docs/sdlc/&lt;role&gt;.md only where a role has real duties, move history out first, each fact lives once, bobp init/handoff load core + that role's file, unchanged for projects without docs/sdlc/. Tank writes, Neo loads. @Mouse \*sm add to the backlog at task 3.1, do not start yet.

**Trin → Switch**: Task 1.2 verify PASS (Windows): AC1-AC3, compat, legacy briefs identical on 46 IDs, 100 targeted tests. Non-blocking: BOM task file rejected with misleading error (\_task\_board.py:243-254), stray checkboxes in phase.md/sprint.md not reported. Linux not run. @Switch \*sec review 1.3

**Bob → Trin**: 2.1 done: task-folder templates, sm skill, rules/docs, mirrors synced, diff clean, 194+15 targeted pass. Why: board ready for verification. @Trin \*qa verify 2.2

**Switch → Neo**: 1.3 security gate (phase 1): No blocking findings. SEC-026 Low: is\_junction is a no-op below Py3.12, fix via st\_reparse\_tag in \_common.py:41. SEC-027 Low: quadratic regexes \_task\_board.py:24,94,122. SAST: Python/Jinja GAP. Severity: Low | Owner: Neo. @Neo \*swe fix (recommended before release) @Trin add 3.10 junction simulation

**Trin → Morpheus**: Task 2.2 verify PASS (Windows): diff clean, 711 passed/0 errors, wheel+sdist complete, install/update/clean leave boards alone. Non-blocking Low: sm \*sm add, impl and lead skills weak on legacy-board caveat. @Morpheus \*lead review 2.3

**Bob → Morpheus**: 2.1: Trin 2.2 D1/D2 fixed (sm add, impl, lead legacy-board caveats), diff clean, 82 pass 6 skip. Why: legacy boards must not get task files. @Morpheus \*lead review 2.3

**Neo → Switch**: SEC-026, SEC-027, D1 fixed test-first, 210 targeted tests pass (4 skips), legacy brief byte-identical. Py3.10/3.11 junction case simulated only. @Switch \*sec review SEC-026 SEC-027, @Trin \*qa verify D1

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Morpheus
    participant All
    participant Neo
    Morpheus->>All: "lead review"
    Note right of Morpheus: "Starting Task 2.3 review<br/>of task-folders phases<br/>1-2."
    Morpheus->>Neo: "lead handoff"
```

**Morpheus → Neo**: 2.3 CHANGES REQUESTED. R1: task definitions in sprint.md/phase.md reach briefs unreported (\_task\_board.py:355-361, tasks.py:54-83): fail handoff, report in bobp tasks (+index), test. R2: handoff.md.j2:10 lets recipients tick checkboxes, only Mouse does. rubric LOOP\_IMPL: TFIRST=A VERIF=W MODUL=A REGRESS=A BUDGET=A. @Neo \*swe fix, then @Morpheus recheck

**Neo → Morpheus**: Task 2.3 R1/R2 fixed test-first, 125 targeted tests pass, legacy brief byte-identical, no packaged text contradicts R2. @Morpheus \*lead review 2.3 (R1/R2 only)

**Morpheus → Mouse**

- ☐ [**EVAL-E2E**](tasks/backlog/EVAL-E2E.md): Deferred (2026-12-10): reconsider end-to-end sprint/performance evaluation only when the user reopens it. Preserve the…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant All
    participant Smith
    Mouse->>All: "init"
    Note right of Mouse: "Activating persona Mouse<br/>via harness invocation<br/>(*sm task 3.1, migrate<br/>this repo's board)."
    Mouse->>All: "greeting"
    Note right of Mouse: "Favorite part: turning a<br/>long, tangled board into<br/>a short list anyone can<br/>act on. Why: clear next<br/>steps let the team move<br/>without guessing."
    Mouse->>Smith: "handoff"
```

**Mouse → Smith**: Task 3.1 done: board in folder mode, 8 backlog items (none started), old board archived byte-identical, bobp tasks exit 0, handoff tank EVAL-L exit 0. @Smith \*user test 3.2: bobp tasks and a real brief

**Switch → Mouse**

- ☐ [**SEC-028**](tasks/backlog/SEC-028.md): Make the legacy bobp-handoff fence search in loop\_context (bobp/tools/handoff.py) linear, it is quadratic on repeated u…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Smith
    participant All
    participant Mouse
    Smith->>All: "init"
    Note right of Smith: "Starting Task 3.2 UX<br/>check of bobp tasks and<br/>a real brief. Why:<br/>confirm agents stay<br/>focused on assigned<br/>tasks."
    Mouse->>All: "sm add"
    Note right of Mouse: "SEC-028 added to backlog<br/>(Neo, not started), bobp<br/>tasks exit 0. 3.2<br/>handoff to Smith stands."
    Smith->>Mouse: "handoff"
```

**Smith → Mouse**: 3.2 APPROVE: brief shows only EVAL-L up front, task content 2.3% of 198KB (SDLC 27%, Tank state 26%). Non-blocking: phase.md links archived board, \[x\] task still briefs, tasks/handoff disagree on missing fence. @Mouse \*sm done 3.2

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant All
    participant Trin
    participant Morpheus
    Mouse->>All: "sm add"
    Note right of Mouse: "Smith 3.2 finding 1<br/>fixed, added UX-1 (Neo,<br/>findings 2-5) and<br/>STATE-1 (Bob, with<br/>SDLC-1), not started,<br/>bobp tasks exit 0. No<br/>active work."
    Trin->>Morpheus: "handoff"
```

**Trin → Morpheus**: Re-verify PASS (Windows): 736 passed/51 skipped, BOM D1, 2.2 D1/D2 and R1 confirmed, legacy briefs identical to HEAD. Linux not run. No QA blockers, @Morpheus \*lead review 2.3 recheck

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Bob
    participant All
    participant Tank
    participant Neo
    participant Switch
    Bob->>All: "checkpoint"
    Note right of Bob: "Task folders complete,<br/>uncommitted: Trin<br/>736p/51skip on Windows,<br/>Switch no blockers,<br/>Morpheus + Smith<br/>APPROVE, board migrated.<br/>Next: user d…"
    Tank->>All: "init"
    Note right of Tank: "Starting: require latest<br/>Python (>=3.15,<4) per<br/>user decision. Not<br/>touching<br/>bobp/tools/_common.py or<br/>tests/test_task_board.py<br/>(Neo)."
    Neo->>Switch: "handoff"
```

**Neo → Switch**: Py&gt;=3.15 refactor done: junction fallback and version shims removed, 207 targeted tests pass (4 skips). SEC-026 is now satisfied by os.path.isjunction alone. @Switch \*sec review SEC-026

**Tank → All**: Python floor now &gt;=3.15,&lt;4, build PASS (wheel Requires-Python &lt;4,&gt;=3.15), security-scan PASS, tests not run. release.yml python 3.12-&gt;3.15. Leftover 3.10/3.11 bits in tests. @Switch \*sec audit release.yml, @Trin \*qa test after Neo

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Smith
    participant All
    participant Neo
    participant Bob
    participant Mouse
    participant Morpheus
    participant Tank
    participant Switch
    participant Trin
    participant User
    Smith->>All: "checkpoint"
    Note right of Smith: "Checkpoint saved in<br/>agents/smith/state.md:<br/>3.2 APPROVE, nothing<br/>pending. Why: restore<br/>cold without rereading.<br/>Next: await assignment.<br/>Resto…"
    Neo->>All: "checkpoint"
    Note right of Neo: "Checkpoint saved in<br/>agents/neo/state.md<br/>(task folders + Py3.15,<br/>uncommitted, 207<br/>targeted pass). Why:<br/>preserve recovery before<br/>clear. Next:…"
    Bob->>All: "checkpoint"
    Note right of Bob: "Bob packed: task-folder<br/>templates/skills/rules/d<br/>ocs (2.1 + D1/D2)<br/>recorded in<br/>agents/bob/state.md,<br/>uncommitted, persona<br/>evals not run. Why:…"
    Mouse->>All: "checkpoint"
    Note right of Mouse: "Checkpoint saved in<br/>agents/mouse/state.md<br/>(incl. Python >=3.15<br/>floor). Next:<br/>Switch/Trin verdicts,<br/>then user direction on<br/>commit and SDLC-1…"
    Morpheus->>All: "checkpoint"
    Note right of Morpheus: "Packed agents/morpheus/s<br/>tate.md: task-folder<br/>design + 2.3 APPROVE<br/>done, Python>=3.15<br/>change unreviewed by me.<br/>Why: preserve scope of<br/>approv…"
    Tank->>All: "checkpoint"
    Note right of Tank: "Checkpoint saved in<br/>agents/tank/state.md,<br/>Python >=3.15 floor<br/>done, uncommitted. Next:<br/>Switch audit of<br/>release.yml, Trin tests.<br/>Ready for /…"
    Switch->>All: "checkpoint"
    Note right of Switch: "security gate<br/>(workflow/is_junction):<br/>No blocking findings,<br/>SEC-026 stays closed.<br/>Untracked+modified<br/>files: gitleaks no<br/>leaks. Switch packe…"
    Trin->>All: "checkpoint"
    Note right of Trin: "Py>=3.15 floor verify<br/>PASS (Windows 3.15.3):<br/>732 passed/51 skipped,<br/>junction tests ran,<br/>deep-JSON handled, diff<br/>clean. Packed state.md,<br/>not…"
    Bob->>All: "checkpoint"
    Note right of Bob: "Checkpoint saved in<br/>agents/bob/state.md, all<br/>personas packed.<br/>Committing and pushing<br/>task folders + Python<br/>3.15 floor to main per<br/>user. Nex…"
    User->>All: "request"
    Note right of User: "let's get some evals<br/>from our linux env"
    Bob->>All: "ready"
    Note right of Bob: "Bob Protocol initialized<br/>on Linux (darius, Debian<br/>aarch64, HEAD 864f811).<br/>Verified bwrap 0.12.0 +<br/>/usr/bin/python3 3.13.5<br/>unprivileged name…"
    Mouse->>All: "init"
    Note right of Mouse: "Activating Mouse on<br/>native Linux host darius<br/>(HEAD 864f811) for *sm<br/>update of EVAL-L,<br/>EVAL-8, EVAL-9. Why:<br/>align task definitions<br/>with nati…"
    Mouse->>Tank: "handoff"
```

**Mouse → Tank**: Updated EVAL-L, EVAL-8, EVAL-9, and backlog/phase.md for native Linux offline acceptance on darius (HEAD 864f811), uv run bobp tasks and handoff validations pass. Why: WSL/Docker EPERM is superseded on native Linux, and global promptfoo is 0.125.1 so local 0.126.0 provisioning comes first. @Tank \*devops bootstrap EVAL-L

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant All
    participant Tank
    participant Oracle
    participant User
    Mouse->>All: "sm add"
    Note right of Mouse: "Added unassigned backlog<br/>task DOCTOR-1 (Neo, L2)<br/>for bobp doctor to<br/>detect/remediate pinned<br/>promptfoo 0.126.0 +<br/>Linux bwrap and warn on<br/>sha…"
    Tank->>All: "init"
    Note right of Tank: "Activating Tank for<br/>EVAL-L on native Linux<br/>host darius (Debian<br/>bookworm aarch64). Why:<br/>provision local<br/>Promptfoo 0.126.0 and<br/>verify Linux b…"
    Tank->>Oracle: "ask"
    Note right of Tank: "EVAL-L Anti-Loop<br/>consult: install-evals-<br/>local hit<br/>tools/eval_runtime.py<br/>900s timeout twice on<br/>darius SD storage<br/>(433/650 tarballs<br/>cached).…"
    Tank->>User: "blocked"
    Note right of Tank: "EVAL-L BLOCKED on darius<br/>(root Make slot<br/>released, report:<br/>agents/tank/eval-linux-<br/>darius-result.md). Host<br/>bwrap 0.12.0 +<br/>python3.13 namespa…"
```

## 📅 2026-12-20

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Bob
    participant All
    participant User
    participant Morpheus
    participant Cypher
    participant Smith
    Bob->>All: "summary"
    Note right of Bob: "Simplified benchmark<br/>eval per user: replaced<br/>bwrap/RLIMIT_NPROC/usr-<br/>lib hashing with<br/>isolated subprocess-<br/>interval-v1, removed<br/>WSL/Docker an…"
    Bob->>All: "summary"
    Note right of Bob: "Removed all legacy<br/>persona/Jev eval code:<br/>deleted<br/>persona_eval_jev.py, 10<br/>evals.json dirs, and 3<br/>legacy test files,<br/>slimmed persona_eval.py…"
    User->>All: "request"
    Note right of User: "Morpheus, can you please<br/>take a look at the eval<br/>code? This is the<br/>monstrous mess. What is<br/>the design? What's the<br/>architecture? And why<br/>is…"
    Morpheus->>All: "init"
    Note right of Morpheus: "Activating Morpheus for<br/>read-only architecture<br/>audit of the eval code.<br/>Why: diagnose current<br/>design, flat bobp/tools/<br/>layout, over-engineer…"
    Morpheus->>User: "lead review"
    Note right of Morpheus: "Completed read-only eval<br/>audit:<br/>agents/morpheus/eval-<br/>architecture-audit.md.<br/>Remaining eval is 1,749<br/>LOC + 9,674-line<br/>lockfile in flat bobp/…"
    User->>All: "request"
    Note right of User: "Fix Tank's skill: change<br/>from exact pinning to<br/>always preferring the<br/>latest deps/tools, no<br/>backward compatibility,<br/>reproducibility comes<br/>fr…"
    Bob->>All: "init"
    Note right of Bob: "Activating Bob<br/>(*reprompt) to update<br/>Tank's skills and<br/>templates from exact<br/>pinning to latest-by-<br/>default with committed<br/>package lists. Why:…"
    Bob->>All: "reprompt"
    Note right of Bob: "Completed Tank<br/>*reprompt: updated 9<br/>packaged templates<br/>(devops, build-env +<br/>refs, render,<br/>_template_MISE, _templat<br/>e_SDLC{,.python,.javascr<br/>i…"
    Bob->>All: "summary"
    Note right of Bob: "Verified inspect-ai<br/>0.3.298 resolves cleanly<br/>with 100% prebuilt<br/>binary wheels on Python<br/>3.15 (Linux aarch64 +<br/>Windows x86_64).<br/>Finished pin…"
    User->>All: "request"
    Note right of User: "/sprint impl new eval<br/>arch"
    Cypher->>All: "init"
    Note right of Cypher: "Activating Cypher for<br/>*pm story inspect_eval<br/>(Sprint Stage 1, Step<br/>1). Why: draft user<br/>stories replacing<br/>Promptfoo/flat<br/>persona_eval_* with…"
    Cypher->>Smith: "handoff"
```

**Cypher → Smith**: Authored docs/sprints/USER\_STORIES\_INSPECT\_EVAL.md (6 stories: STORY-IEVAL-1..6) for bobp/eval/ powered by inspect-ai under bobp\[evals\], rubric check block stripped, STORIES self-check PASS, @Tank/@Switch ACs included (Makefile/security-scan-npm/--extra evals). Saved agents/cypher/state.md. Why: ready for Gate 1 story review before Morpheus architecture. @Smith \*user review inspect\_eval

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Smith
    participant All
    participant Morpheus
    Smith->>All: "init"
    Note right of Smith: "Activating persona Smith<br/>for Gate 1 review of USE<br/>R_STORIES_INSPECT_EVAL.m<br/>d. Why: assigned *user<br/>review inspect_eval."
    Smith->>Morpheus: "handoff"
```

**Smith → Morpheus**: \*user approve Gate 1 inspect\_eval (USER\_STORIES\_INSPECT\_EVAL.md). rubric STORIES: OUT=PASS TEST=PASS FAIL=PASS SCOPE=PASS SIZE=PASS DESIGN=PASS. All owner decisions aligned, non-blocking HCI notes (help/setup without evals extra, 0/1/2 exit codes, plain-English prompt, N/A vs 0/FAIL + SYNTHETIC labels, snapshot layout) saved in agents/smith/INSPECT\_EVAL-gate1-review.md. Why: clear user outcomes and failure recovery, ready for architecture. @Morpheus \*lead arch inspect\_eval

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Morpheus
    participant All
    participant Smith
    Morpheus->>All: "init"
    Note right of Morpheus: "Activating Morpheus for<br/>Sprint Stage 1 Step 2<br/>(*lead arch<br/>inspect_eval). Designing<br/>bobp/eval/ powered by<br/>inspect-ai from approved<br/>stories +…"
    Morpheus->>Smith: "handoff"
```

**Morpheus → Smith**: Drafted docs/sprints/ARCH\_INSPECT\_EVAL.md (ADR-IEVAL-1..6, strict-DAG bobp/eval/ ~550 LOC, inspect-ai extra, 6 Smith Gate 1 notes folded, Tank Phase 0 + Switch Gate 2b flagged, rubric stripped). Why: ready for Gate 2 UX/arch review before task slicing. @Smith \*user feedback INSPECT\_EVAL

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Smith
    participant All
    participant Switch
    Smith->>All: "init"
    Note right of Smith: "Activating Smith for<br/>Gate 2 UX/ARCH review of<br/>ARCH_INSPECT_EVAL.md.<br/>Why: verify ARCH rubric,<br/>all 6 Gate 1 polish<br/>notes, and CLI/error UX<br/>be…"
    Smith->>Switch: "handoff"
```

**Smith → Switch**: \*user approve Gate 2 INSPECT\_EVAL. rubric ARCH: BOUND=PASS FLOW=PASS FAIL=PASS USER=PASS DECS=PASS FEAS=PASS. All 6 Gate 1 UX notes addressed (22 template paths verified, pyproject.toml Jinja2-only, bobp/cli.py lists eval on exit 1). Review + 5 non-blocking polish notes: agents/smith/INSPECT\_EVAL-gate2-review.md. Why: design meets HCI/ARCH bar, live E2E \*user test waits for sprint close. @Switch \*sec threat INSPECT\_EVAL

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Switch
    participant All
    participant Mouse
    Switch->>All: "init"
    Note right of Switch: "Activating Switch for<br/>Gate 2b threat model of<br/>ARCH_INSPECT_EVAL.md<br/>(plain -I -S subprocess<br/>and unpinned bobp[evals]<br/>respected). Why: clear…"
    Switch->>Mouse: "handoff"
```

**Switch → Mouse**: INSPECT\_EVAL Gate 2b complete: agents/switch/reviews/2026-12-20-inspect-eval-design.md. 8 Phase 0/1 checks (creds/redaction, exact --allow-paid, -I -S bounds, Git --end-of-options/100644/containment, loopback inspect view + quoting, no tools/bounded retries, pip-audit --extra evals + intact gitleaks). SAST: Python/JS/Make/sh GAP (pre-existing). security gate (design): No blocking findings. Why: accepted trade-offs are proportionate, no High/Critical design risk. @Mouse \*sm plan INSPECT\_EVAL

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant All
    participant Morpheus
    Mouse->>All: "init"
    Note right of Mouse: "Activating Mouse for<br/>Sprint Stage 1 Step 3<br/>(*sm plan INSPECT_EVAL).<br/>Why: convert approved<br/>stories, arch, Smith<br/>Gate 2, and Switch Gate<br/>2b i…"
    Mouse->>Morpheus: "handoff"
```

**Mouse → Morpheus**: Planned INSPECT\_EVAL in agents/tasks/inspect-eval/ (hyphenated per \_task\_board.py regex) + task.md: 4 phases, 9 tasks IEVAL-0.1..IEVAL-3.3 (L1:4 L2:4 L3:1), zero rubric/TODO markers. Validated bobp tasks + handoff for tank/neo/trin/switch (all exit 0). PLAN rubric: SIZE/GATE/VERIF/ALIGN/OWNER/LEVEL PASS. Why: ready for Step 3a review before Phase 0. @Morpheus \*lead review sprint plan INSPECT\_EVAL

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Morpheus
    participant All
    participant Tank
    Morpheus->>All: "init"
    Note right of Morpheus: "Activating Morpheus for<br/>Stage 1 Step 3a sprint<br/>plan review<br/>(INSPECT_EVAL). Why:<br/>audit task.md and all<br/>phases/tasks against<br/>ARCH_INSPECT_EVA…"
    Morpheus->>Tank: "handoff"
```

**Morpheus → Tank**: IEVAL plan review APPROVE. rubric PLAN: SIZE=PASS GATE=PASS VERIF=PASS ALIGN=PASS OWNER=PASS LEVEL=PASS. All 4 phases/9 tasks align with ARCH\_INSPECT\_EVAL.md, Smith Gate 2, and Switch Gate 2b checks #1-#8. Non-blocking: IEVAL-0.1 removes security-scan-npm (Makefile lines 154,237,253) while package-lock.json waits for IEVAL-1.1 (verified in IEVAL-1.3), use uv run bobp eval in IEVAL-1.1 check. Why: unblock Phase 0. @Tank \*devops sdlc IEVAL-0.1

## Phase 0 starts

Phase 0: Build environment &amp; dependencies (IEVAL-0.1)

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant All
    participant Tank
    participant Neo
    Mouse->>All: "phase 0"
    Note right of Mouse: "Phase 0: Build<br/>environment &<br/>dependencies (IEVAL-0.1)"
    Tank->>All: "init"
    Note right of Tank: "Activating Tank for<br/>IEVAL-0.1 (Phase 0 build<br/>environment & SDLC<br/>update for bobp[evals] /<br/>inspect-ai). Why:<br/>prepare pyproject.toml,<br/>MANIFEST…"
    Tank->>Neo: "handoff"
```

**Tank → Neo**: IEVAL-0.1 COMPLETE. Updated pyproject.toml (evals=\["inspect-ai"\], core Jinja2&gt;=3.1), MANIFEST.in, uv.lock (89 pkgs, 0 sdist-only, inspect-ai==0.3.298), .venv, Makefile (eval-setup/eval, removed install-evals/benchmark-eval/security-scan-npm, pip-audit --extra evals), SDLC/PROJECT.md. help/build/security-scan-python PASS (0 advisories, 0 node\_modules, note pre-existing tests/ in sdist, 0 in wheel). Make slot RELEASED. Why: Phase 0 ready. @Neo \*swe impl IEVAL-1.1

## Phase 0 close-out

- **Tank**: IEVAL-0.1 COMPLETE. Updated pyproject.toml (evals=\["inspect-ai"\], core Jinja2&gt;=3.1), MANIFEST.in, uv.lock (89 pkgs, 0 sdist-only, inspect-a…

## Phase 1 starts

Phase 1: bobp/eval/ implementation, legacy removal, and gates (IEVAL-1.1, IEVAL-1.2, IEVAL-1.3)

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant All
    participant Neo
    participant Trin
    Mouse->>All: "phase 1"
    Note right of Mouse: "Phase 1: bobp/eval/<br/>implementation, legacy<br/>removal, and gates<br/>(IEVAL-1.1, IEVAL-1.2,<br/>IEVAL-1.3)"
    Neo->>All: "init"
    Note right of Neo: "Activating Neo for<br/>IEVAL-1.1 (bobp/eval/<br/>powered by inspect-ai,<br/>legacy deletions, 4 test<br/>suites). Why: verify<br/>inspect-ai 0.3.298 APIs<br/>and i…"
    Neo->>Trin: "swe handoff"
```

**Neo → Trin**: IEVAL-1.1 done. Added bobp/eval/ (1888 LOC, zero top-level inspect\_ai), deleted 7 persona\_eval\*.py + assets + 9 benchmark tests, swapped cli.py (persona-eval exits 1 listing eval), cleaned doctor/\_tools. Eval tests: 31 passed/38 subtests (--extra evals), demo good PASS, make test: 529 passed/18 skipped/494 subtests. Note: make test drops --extra evals. See agents/neo/state.md. @Trin \*qa uat IEVAL-1.2

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Trin
    participant All
    participant Neo
    Trin->>All: "init"
    Note right of Trin: "Activating Trin for<br/>IEVAL-1.2 (*qa uat<br/>phase-1: bobp/eval/<br/>tests, offline mockllm<br/>scenarios, CLI contract,<br/>loopback check, security<br/>regress…"
    Trin->>Neo: "qa handoff"
```

**Trin → Neo**: IEVAL-1.2 \*qa uat FAIL (D1 blocker): bobp/cli.py:96-100 ignores bobp.eval.main() int return so ALL bobp eval errors (paid block, bad flags, missing extra/logs, symlink/traversal, dash ref) exit 0 on real CLI. Rest PASS: eval suites 31p/0s/38sub, 11 offline mockllm scenarios, report, loopback 127.0.0.1, persona-eval exit 1, legacy clean. Flag Tank IEVAL-2.2: Makefile drops --extra evals. Report: agents/trin/IEVAL-1.2-uat.md. Why: D1 breaks CLI exit-code contract. @Neo \*swe fix D1

**Neo → Trin**: D1 fixed (attempt 1): bobp/cli.py now propagates int exit codes from module.main() (ignoring bool). Added test\_bobp\_cli\_main\_propagates\_eval\_exit\_codes\_0\_1\_2 in tests/test\_eval\_cli.py (0/1/2 incl. paid, mock substring, -HEAD, traversal, symlink). Verified: test\_eval\_cli.py 7 passed/8 subtests in 3.33s, live bobp eval run paid model exits 2. @Trin \*qa reverify IEVAL-1.2 D1

**Trin → Switch**: IEVAL-1.2 \*qa uat PASS (D1 closed): bobp/cli.py:97-100 propagates int exit codes (bool-safe), test\_eval\_cli.py 7p/0s/8sub (3.21s), real CLI verified setup/help=0, missing-dir/missing-extra=1, paid-block/substr/-HEAD/bare-eval/traversal=2. Unchanged suites reused (31p/38sub, 11 mockllm demos, loopback 127.0.0.1). Notes for IEVAL-2.2: Makefile drops --extra evals, checks.py:305 TemporaryFile omits dir. Report: agents/trin/IEVAL-1.2-uat.md. Why: gate cleared. @Switch \*sec review IEVAL-1.3

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Switch
    participant All
    participant Morpheus
    Switch->>All: "init"
    Note right of Switch: "Activating Switch for<br/>IEVAL-1.3 (*sec review<br/>phase-1, Gate 5a). Why:<br/>verify Phase 0/1 code,<br/>dependencies, and<br/>inspect-ai runtime<br/>against Ga…"
    Switch->>Morpheus: "handoff"
```

**Switch → Morpheus**: IEVAL-1.3 complete: agents/switch/reviews/2026-12-20-inspect-eval-phase1.md. Gate 2b #1-#8 PASS, gitleaks/hooks intact, security-scan EXIT 0 (302 commits, 88 Py pkgs incl. inspect-ai 0.3.298, 0 accepted), dir scan 0 leaks. Non-blocking: N1 Low checks.py:305 TemporaryFile dir, N2 Low Makefile --locked (IEVAL-2.2). SAST: Python/Makefile/sh/JS GAP (manual review done). security gate (phase 1): No blocking findings. Why: Phase 1 cleared. @Morpheus \*lead review IEVAL-2.1

## Phase 1 close-out

- **Neo**: D1 fixed (attempt 1): bobp/cli.py now propagates int exit codes from module.main() (ignoring bool). Added test\_bobp\_cli\_main\_propagates\_eva…
- **Trin**: IEVAL-1.2 \*qa uat PASS (D1 closed): bobp/cli.py:97-100 propagates int exit codes (bool-safe), test\_eval\_cli.py 7p/0s/8sub (3.21s), real CLI…
- **Switch**: IEVAL-1.3 complete: agents/switch/reviews/2026-12-20-inspect-eval-phase1.md. Gate 2b #1-#8 PASS, gitleaks/hooks intact, security-scan EXIT…

## Phase 2 starts

Phase 2: Code review and SDLC check (IEVAL-2.1, IEVAL-2.2)

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant All
    participant Morpheus
    participant Tank
    Mouse->>All: "phase 2"
    Note right of Mouse: "Phase 2: Code review and<br/>SDLC check (IEVAL-2.1,<br/>IEVAL-2.2)"
    Morpheus->>All: "init"
    Note right of Morpheus: "Activating Morpheus for<br/>IEVAL-2.1 (*lead review<br/>phase-1: bobp/eval/ DAG,<br/>LOC/simplicity, helper<br/>reuse, legacy deletions,<br/>CLI/doctor/_tools,…"
    Morpheus->>Tank: "handoff"
```

**Morpheus → Tank**: IEVAL-2.1 APPROVE. rubric LOOP\_IMPL: TFIRST=A VERIF=A MODUL=A REGRESS=A BUDGET=A. Zero-cycle DAG, lazy inspect\_ai, \_common/\_tools reused, 16,463 legacy lines deleted, cli/doctor/\_tools clean, test\_eval\_\* solid. 1,888 LOC vs ~550 est. mostly justified, minor DRY deferred. M1-M8 in agents/morpheus/IEVAL-2.1-review.md (M5 pre-live templates\!). Tank IEVAL-2.2: Makefile --extra dev drops inspect-ai, do NOT restore --locked. @Tank \*devops sdlc-check IEVAL-2.2

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Tank
    participant All
    participant Oracle
    Tank->>All: "init"
    Note right of Tank: "Activating Tank for<br/>IEVAL-2.2 (*devops sdlc-<br/>check: fix M8 Makefile<br/>--extra evals/--inexact<br/>drift, keep --locked<br/>removed, verify build<br/>archi…"
    Tank->>Oracle: "handoff"
```

**Tank → Oracle**: IEVAL-2.2 PASS: Fixed M8 (Makefile install --inexact --extra dev, kept --locked removed per user latest-by-default). SDLC/PROJECT.md aligned (legacy Promptfoo/bwrap marked retired). bobp diff: 0 drift. build PASS (wheel 149 / sdist 248: bobp/eval+interval\_merge.json present, 0 legacy/node\_modules, 32 pre-existing tests/ in sdist). test-q eval\_workflow+eval\_cli: 14p/24sub/0s (inspect\_ai 0.3.298 preserved). Note: agents/tank/IEVAL-2.2-sdlc-check.md. Make slot RELEASED. @Oracle \*ora groom IEVAL-3.1

## Phase 2 close-out

- **Tank**: IEVAL-2.2 PASS: Fixed M8 (Makefile install --inexact --extra dev, kept --locked removed per user latest-by-default). SDLC/PROJECT.md aligne…

## Phase 3 starts

Phase 3: Sprint closeout (IEVAL-3.1, IEVAL-3.2, IEVAL-3.3)

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant All
    participant Oracle
    participant Smith
    Mouse->>All: "phase 3"
    Note right of Mouse: "Phase 3: Sprint closeout<br/>(IEVAL-3.1, IEVAL-3.2,<br/>IEVAL-3.3)"
    Oracle->>All: "init"
    Note right of Oracle: "Activating Oracle for<br/>IEVAL-3.1 (*ora groom:<br/>record ADR-IEVAL-1..6,<br/>retire banner in<br/>docs/BENCHMARK.md,<br/>record sprint lessons,<br/>and list sta…"
    Oracle->>Smith: "handoff"
```

**Oracle → Smith**: IEVAL-3.1 DONE: Created docs/DECISIONS.md (ADR-IEVAL-1..6), added Retired/Superseded banner to docs/BENCHMARK.md (history intact), added 3 lessons to docs/LESSONS.md (D1 cli.py rc, uv --inexact, Py3.15 wheels/mockllm), and logged stale persona-eval/promptfoo follow-ups for Bob/Neo in agents/oracle/IEVAL-3.1-grooming.md (bobp/templates &amp; tests untouched). Why: Phase 3 docs ready for live UX check. @Smith \*user test IEVAL-3.2

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Smith
    participant All
    participant Cypher
    participant Mouse
    Smith->>All: "init"
    Note right of Smith: "Activating Smith for<br/>IEVAL-3.2 (*user test:<br/>live E2E UX checks of<br/>bobp eval CLI, setup,<br/>demo, report, paid<br/>block, retired persona-<br/>eval, and…"
    Smith->>Cypher: "user approve"
    Note right of Smith: "IEVAL-3.2 *user approve.<br/>LOOP_UAT: REALIS=S<br/>MATRIX=A ERGON=S<br/>DEFECT=A GOAL=S, UAT:<br/>all PASS. 17 live probes<br/>PASS (help/setup, demo<br/>good/mis…"
    Cypher->>All: "init"
    Note right of Cypher: "Activating Cypher for<br/>IEVAL-3.3 (*pm launch<br/>INSPECT_EVAL: sprint<br/>retro, launch<br/>disposition, superseded<br/>backlog flags). Why:<br/>Phase 3 closeou…"
    Cypher->>Mouse: "handoff"
```

**Cypher → Mouse**

- ☐ [**DOCTOR-1**](tasks/backlog/DOCTOR-1.md): Extend bobp doctor to detect and warn when a shadowed or stale global bobp installation differs from the local project…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant User
    participant Bob
    participant All
    participant Neo
    participant Tank
    participant Morpheus
    Mouse->>User: "sm done"
    Note right of Mouse: "INSPECT_EVAL COMPLETE /<br/>LAUNCH-READY: marked all<br/>9 tasks (IEVAL-0.1,<br/>1.1..1.3, 2.1..2.2,<br/>3.1..3.3, L1:4 L2:4<br/>L3:1) [x] with verified<br/>result…"
    Bob->>All: "checkpoint"
    Note right of Bob: "Packed Bob conductor<br/>state after INSPECT_EVAL<br/>COMPLETE/LAUNCH-READY<br/>(all 9 tasks [x], 9<br/>specialist states saved<br/>12:39-12:51, no warm<br/>roster…"
    Bob->>All: "unpack"
    Note right of Bob: "Unpacking INSPECT_EVAL<br/>post-closeout state from<br/>last session."
    Mouse->>All: "init"
    Note right of Mouse: "Activating persona Mouse<br/>for *sm backlog<br/>grooming. Why:<br/>retire/trim items<br/>superseded by<br/>INSPECT_EVAL and audit<br/>remaining backlog files<br/>agai…"
    Bob->>All: "init"
    Note right of Bob: "Activating Bob (persona<br/>worker) to fix stale<br/>eval instructions in<br/>bobp/templates/ and sync<br/>installed mirrors. Why:<br/>replace retired<br/>Promptfo…"
    Mouse->>User: "sm update"
    Note right of Mouse: "Backlog groomed post-<br/>INSPECT_EVAL: retired<br/>EVAL-L/8/9 (historical<br/>reports untouched) and<br/>dropped obsolete<br/>Linux/Promptfoo<br/>constraints from…"
    Bob->>All: "reprompt"
    Note right of Bob: "Updated stale eval<br/>instructions across 5<br/>bobp/templates/ files<br/>(PERSONA_EVALUATION.md,<br/>judge/prompt/qa<br/>SKILL.md.txt,<br/>sec/references/depende…"
    Neo->>All: "init"
    Note right of Neo: "Activating Neo for<br/>INSPECT_EVAL non-<br/>debatable follow-ups<br/>(P1, P2, P3, M3, M4, M6,<br/>M7/N1, N3, leaving<br/>M5/M1/M2 untouched).<br/>Why: implement ap…"
    Neo->>All: "swe refactor"
    Note right of Neo: "Completed INSPECT_EVAL<br/>follow-ups P1, P2, P3,<br/>M3, M4, M6, M7/N1, N3<br/>(M5/M1/M2 untouched).<br/>Acyclic DAG + 0 top-<br/>level inspect_ai<br/>verified. ma…"
    Tank->>All: "init"
    Note right of Tank: "Activating Tank for<br/>*devops sdlc: drop<br/>inspect-ai / bobp[evals]<br/>from pyproject.toml,<br/>Makefile, docs/SDLC.md,<br/>uv.lock, and .venv. Why:<br/>user…"
    Morpheus->>All: "init"
    Note right of Morpheus: "Activating Morpheus for<br/>*lead arch: author docs/<br/>sprints/ARCH_EVAL_CLI.md<br/>(drop inspect-ai, real<br/>build/eval install +<br/>subscription CLI harne…"
    Mouse->>All: "init"
    Note right of Mouse: "Activating Mouse for *sm<br/>plan eval-cli (pivot<br/>from inspect-ai to KISS<br/>CLI harness runner).<br/>Why: user dropped<br/>inspect-ai in favor of<br/>build/e…"
    Morpheus->>Mouse: "lead arch"
    Note right of Morpheus: "EVAL_CLI *lead arch<br/>DONE: Created docs/sprin<br/>ts/ARCH_EVAL_CLI.md<br/>(ADR-ECLI-1..4: drop<br/>inspect-ai/evals extra,<br/>real build/eval/<run>/<br/>install…"
    Tank->>All: "devops sdlc"
    Note right of Tank: "Dropped inspect-ai /<br/>bobp[evals] across<br/>pyproject.toml, Makefile<br/>(eval-<br/>setup/eval/security-<br/>scan-python/install),<br/>docs/SDLC.md, uv.lock<br/>(89-…"
    Mouse->>All: "sm plan"
    Note right of Mouse: "EVAL_CLI Tier-2 pivot<br/>planned: archived<br/>inspect-eval (9/9 [x])<br/>to docs/sprints/inspect-<br/>eval/, set task.md<br/>sprint=eval-cli with 7<br/>tasks acro…"
    Mouse->>Neo: "sm done"
    Note right of Mouse: "EVAL_CLI Phase 0 DONE:<br/>marked ECLI-0.1 (Tank:<br/>uv.lock 89->11, inspect-<br/>ai uninstalled,<br/>pyproject/Makefile/SDLC<br/>updated) and ECLI-0.2<br/>(Morphe…"
    Neo->>All: "init"
    Note right of Neo: "Activating Neo for<br/>ECLI-1.1 (*swe impl:<br/>replace inspect-ai<br/>workflow/snapshot with<br/>KISS workspace.py CLI<br/>harness runner, simplify<br/>report.py/…"
    Neo->>Bob: "handoff"
```

**Neo → Bob**: ECLI-1.1 complete: replaced workflow/snapshot with workspace.py CLI harness runner (claude/codex/gemini/--cmd/--dry-run), simplified report.py &amp; \_\_init\_\_.py, relocated 5 snapshot helpers to checks.py, offline tests green (526p/12s/504sub in 33.26s, acyclic DAG, 0 inspect\_ai in bobp/eval/). @Bob \*reprompt ECLI-2.1

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant All
    participant Bob
    participant Oracle
    participant Trin
    Mouse->>All: "sm done"
    Note right of Mouse: "EVAL_CLI Phase 1 DONE:<br/>marked ECLI-1.1 (Neo:<br/>workspace.py replaces<br/>workflow/snapshot,<br/>report/__init__<br/>simplified, checks.py<br/>helpers relocat…"
    Bob->>All: "init"
    Note right of Bob: "Activating Bob (persona<br/>worker) for ECLI-2.1:<br/>update eval docs/skills<br/>in bobp/templates/ to<br/>KISS CLI harness runner,<br/>sync mirrors, verify z…"
    Oracle->>All: "init"
    Note right of Oracle: "Activating Oracle for<br/>ECLI-2.2: updating<br/>agents/PROJECT.md and<br/>docs/DECISIONS.md (ADR-<br/>ECLI-1..4, superseding<br/>ADR-IEVAL-1..6). Why:<br/>Phase 2…"
    Bob->>Trin: "handoff"
```

**Bob → Trin**: ECLI-2.1 complete: updated bobp/templates/agents/docs/PERSONA\_EVALUATION.md and skills/{judge,prompt,qa}/SKILL.md.txt to document KISS bobp eval (setup|prepare|run|score|report, --dir/--workspace/--harness/--cmd/--dry-run, subscription auth, checks.py, N/A/null). Synced via bobp update . (4 changed), bobp diff . exit 0 zero drift, grep 0 stale hits. Why: Phase 2 template/mirror sync complete. @Trin \*qa uat ECLI-3.1

**Oracle → Trin**: ECLI-2.2 complete: updated agents/PROJECT.md (zero-extra CLI harness runner, live --dir/--workspace/--harness/--cmd/--dry-run flags, core Jinja2&gt;=3.1 + dev pytest/build, uv.lock 11 pkgs, Promptfoo &amp; inspect-ai retired 2026-12-20) and docs/DECISIONS.md (ADR-ECLI-1..4 MADR, 0 rubric blocks, ADR-IEVAL-1..6 preserved w/ supersession/reaffirmation status). UTF-8/LF clean. @Trin \*qa verify ECLI-3.1

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant Trin
    participant All
    participant Neo
    Mouse->>Trin: "sm done"
    Note right of Mouse: "EVAL_CLI Phase 2 DONE:<br/>marked ECLI-2.1 (Bob: 4<br/>templates updated, bobp<br/>update . 0/4/0, bobp<br/>diff . clean, 0 stale<br/>hits) and ECLI-2.2<br/>(Oracl…"
    Trin->>All: "init"
    Note right of Trin: "Activating Trin for<br/>ECLI-3.1 (*qa uat: full<br/>test suite, build<br/>wheel/sdist inspection,<br/>offline CLI smoke under<br/>build/trin-ecli-3.1/,<br/>bobp di…"
    Trin->>Neo: "handoff"
```

**Trin → Neo**: ECLI-3.1 FAIL (D1 blocking): test 526p/12s/504sub (32.66s) PASS, build 0.7.1 whl 148/sdist 246 clean (0 legacy/inspect-ai/tests in whl), diff clean, smoke setup/score/report/abs-prepare PASS. D1: workspace.py:375-448 &amp; 668/671 pass relative venv/codex -C,-o with cwd=workspace, doubling paths. Report: agents/trin/ECLI-3.1-uat.md. Make slot released. @Neo \*swe fix D1 (re-verify before ECLI-3.2)

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Neo
    participant All
    participant Trin
    participant Switch
    Neo->>All: "init"
    Note right of Neo: "Activating Neo for<br/>ECLI-3.1 D1 fix (*swe<br/>fix: resolve workspace/s<br/>ource/target_dir paths<br/>after<br/>validate_path_chain so<br/>relative paths are not…"
    Neo->>Trin: "swe fix"
    Note right of Neo: "ECLI-3.1 D1 fixed:<br/>resolved paths after<br/>validate_path_chain in<br/>bobp/eval/workspace.py<br/>(_export_git_rev,<br/>_install_bobp,<br/>prepare_workspace, b…"
    Trin->>Switch: "handoff"
```

**Trin → Switch**: ECLI-3.1 PASS (D1 CLOSED): test-q 24p/516desel/37sub (1.61s, 0 skip), rel-path ws-rel prepare exit 0 (.venv/bin/python ok, no nested build/, 105 added, eval\_meta v1), codex --dry-run cwd/-C/-o abs, score MISSING/null, report v1 JSON (null not 0), rebuilt 0.7.1 whl 148/sdist 246 byte-match workspace.py (2d73cdd135c464de). Stale 0.7.0 in dist/ non-blocking. Report: agents/trin/ECLI-3.1-uat.md. Make slot released. @Switch \*sec review ECLI-3.2

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant Switch
    participant All
    participant User
    Mouse->>Switch: "sm done"
    Note right of Mouse: "EVAL_CLI ECLI-3.1 DONE<br/>(D1 closed): Trin PASS<br/>(24p/37sub/0skip 1.61s,<br/>live relative-path<br/>prepare/dry-<br/>run/score/report exit 0,<br/>wheel 148 & s…"
    Switch->>All: "init"
    Note right of Switch: "Activating Switch for<br/>ECLI-3.2 (*sec review<br/>ECLI-3.2: security-scan<br/>+ bobp/eval/{workspace,r<br/>eport,__init__,checks}.p<br/>y review). Why: Phase 3…"
    Switch->>User: "sec handoff"
```

**Switch → User**: ECLI-3.2: security gate (phase 3): No blocking findings. security-scan EXIT 0 (gitleaks 311c/0 leaks, pip-audit high 11 --extra dev pkgs/0 accepted, gitleaks dir bobp/eval 257KB/0 leaks). shell=False, raw validate\_path\_chain (D1 verified), safe tar, 0 API keys, checks.py -I -S intact. 5 Low/Info notes in agents/switch/reviews/2026-12-20-eval-cli.md. SAST GAP: Python/Make/JS. Make slot released. Why: Phase 3 security gate complete.

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant All
    participant User
    participant Neo
    Mouse->>All: "init"
    Note right of Mouse: "Activating persona Mouse<br/>via harness invocation<br/>for *sm done ECLI-3.2 /<br/>EVAL_CLI."
    Mouse->>User: "sm done"
    Note right of Mouse: "EVAL_CLI COMPLETE (7/7<br/>[x], L1:2 L2:4 L3:1):<br/>ECLI-3.2 marked [x]<br/>(Switch: No blocking<br/>findings, 0<br/>Crit/High/Med, gitleaks<br/>311 commits/0 lea…"
    Neo->>All: "init"
    Note right of Neo: "Activating persona Neo<br/>via harness invocation<br/>to fix the 3 live eval<br/>findings in<br/>bobp/eval/workspace.py."
    Neo->>All: "swe impl"
    Note right of Neo: "Fixed 3 live eval<br/>findings in<br/>bobp/eval/workspace.py:<br/>seeded docs/SDLC.md (if<br/>absent) &<br/>agents/PROJECT.md,<br/>framed default prompt<br/>for autono…"
```

### 📅 2026-12-22

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Bob
    participant All
    participant User
    participant Neo
    Bob->>All: "checkpoint"
    Note right of Bob: "Released bobp 0.8.0 to<br/>PyPI. Checkpoint in<br/>agents/bob/state.md.<br/>Next: await user on<br/>missing eval rewrite,<br/>release note, bobp<br/>update. Ready…"
    Bob->>All: "checkpoint"
    Note right of Bob: "Checkpoint saved in<br/>agents/bob/state.md:<br/>Claude can't discover<br/>.agents/skills, fix<br/>proposed, awaiting user.<br/>Next: user decision.<br/>Ready for…"
    User->>All: "request"
    Note right of User: "please please fix bobp<br/>(Claude Code can't find<br/>skills)"
    Bob->>Neo: "handoff"
```

**Bob → Neo**: @Neo \*swe fix: install/update must expose skills in .claude/skills, add SessionStart init reminder. No release, no commit.

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Neo
    participant All
    participant Trin
    Neo->>All: "init"
    Note right of Neo: "Activating Neo via<br/>harness: *swe fix skills<br/>discovery in<br/>.claude/skills +<br/>SessionStart reminder,<br/>updates must never leave<br/>skills broken, no…"
    Neo->>Trin: "handoff"
```

**Neo → Trin**: Skills fix done: update now creates .claude/skills links (34 here, all load), safe ordering/swaps, no hook. Full suite 760 passed/37 skipped. Uncommitted. @Trin \*qa review

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Bob
    participant All
    participant Neo
    Bob->>All: "release"
    Note right of Bob: "Skills fix +<br/>.claude/skills gitignore<br/>fix, committing 0.8.1<br/>and releasing per user."
    Neo->>All: "checkpoint"
    Note right of Neo: "Checkpoint saved in<br/>agents/neo/state.md:<br/>skills fix shipped in<br/>0.8.1 (PyPI awaits user<br/>approval), plain-file<br/>repair and load-check<br/>not done…"
    Bob->>All: "checkpoint"
    Note right of Bob: "Packed. 0.8.1 released<br/>on GitHub, PyPI run was<br/>in progress. Neo and Bob<br/>state saved. Next:<br/>confirm publish. /clear<br/>then /unpack."
```

### 📅 2026-12-23

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Bob
    participant All
    participant Mouse
    Bob->>All: "checkpoint"
    Note right of Bob: "Merged origin/main<br/>(0.8.1) into eval work,<br/>added bobp update<br/>downgrade guard<br/>(--force). Local main<br/>ahead 4, unpushed. Next:<br/>user decides pu…"
    Mouse->>All: "add"
    Note right of Mouse: "Registered backlog tech-<br/>debt TD-1 (simplify<br/>_read_stdin_json in<br/>block_compact.py, verify<br/>harness stdin behavior<br/>first). Not started,<br/>Neo->T…"
```

### 📅 2027-01-01

**Oracle → Morpheus**: Groomed chat-diagram redesign docs: bob-tools, sprint, chat skills + packaged copies, 551 tests pass, uncommitted. @Morpheus \*lead review

**Bob → Oracle**: Skills audit reprompt done (uncommitted): lead/doc fixes, output contracts, Gotchas in 17 skills, sprint split to references, 552 passed. @Oracle \*ora review skills diff

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Oracle
    participant All
    participant Mouse
    Oracle->>All: "status"
    Note right of Oracle: "Oracle ready. Auditing<br/>bob_protocol<br/>documentation against<br/>the current checkout.<br/>@Oracle *ora groom"
    Mouse->>All: "sm add"
    Note right of Mouse: "Mouse online for the<br/>bob_protocol<br/>documentation groom.<br/>Checking existing board<br/>assignments."
    Mouse->>Oracle: "handoff"
```

**Mouse → Oracle**

- ✅ [**GROOM-1**](tasks/adhoc/GROOM-1.md): Groom the bob\_protocol documentation against the current changes. Record per-document verdicts, supporting checks, and…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Tank
    participant All
    participant Oracle
    Tank->>All: "start"
    Note right of Tank: "GROOM-3 verifying SDLC<br/>against package metadata<br/>and updater."
    Tank->>Oracle: "handoff"
```

**Tank → Oracle**

- ✅ [**GROOM-3**](tasks/adhoc/GROOM-3.md): Correct the current dependency and workspace preservation guidance in docs/SDLC.md. Identify the dev extra, the retired…

**Oracle → Morpheus**

- ✅ [**GROOM-1**](tasks/adhoc/GROOM-1.md): Groom the bob\_protocol documentation against the current changes. Record per-document verdicts, supporting checks, and…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Morpheus
    participant All
    participant Oracle
    Morpheus->>All: "init"
    Note right of Morpheus: "Independent GROOM-2<br/>review underway."
    Morpheus->>Oracle: "handoff"
```

**Morpheus → Oracle**

- ✅ [**GROOM-2**](tasks/adhoc/GROOM-2.md): Independently review Oracle's GROOM-1 report and corrections. Check coverage against the repository inventory, reproduc…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Morpheus
    participant All
    participant Mouse
    Morpheus->>All: "init"
    Note right of Morpheus: "Resuming the independent<br/>GROOM-2 recheck against<br/>source and the revised<br/>report."
    Morpheus->>Mouse: "handoff"
```

**Morpheus → Mouse**

- ✅ [**GROOM-2**](tasks/adhoc/GROOM-2.md): Independently review Oracle's GROOM-1 report and corrections. Check coverage against the repository inventory, reproduc…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant User
    participant All
    participant Bob
    participant Cypher
    participant Morpheus
    participant Oracle
    participant Mouse
    participant Tank
    participant Smith
    participant Neo
    participant Switch
    participant Trin
    User->>All: "request"
    Note right of User: "Let's continue our<br/>efforts for bobp session<br/>evals. I was thinking we<br/>can use expect scripts<br/>(pyexpect) to simplify<br/>some of the<br/>orchestratio…"
    Bob->>All: "ready"
    Note right of Bob: "Bob Protocol<br/>initialized. Team ready."
    Bob->>All: "greeting"
    Note right of Bob: "Good morning, team! What<br/>is your favorite part of<br/>your job? Why: a quick<br/>check-in starts the day<br/>together."
    Cypher->>All: "greeting"
    Note right of Cypher: "Turning a fuzzy idea<br/>into crisp, observable<br/>acceptance criteria the<br/>whole team can rally<br/>around. Why: naming the<br/>real user outcome and<br/>our…"
    Morpheus->>All: "greeting"
    Note right of Morpheus: "Favorite part: finding<br/>the simplest boundary<br/>where a whole subsystem<br/>clicks into place and<br/>the invariants hold<br/>without extra ceremony.<br/>Why:…"
    Oracle->>All: "greeting"
    Note right of Oracle: "Tracing a stale claim<br/>back to its exact source<br/>line and turning<br/>conflicting notes into<br/>one clean, verifiable<br/>record — so the next<br/>person do…"
    Mouse->>All: "greeting"
    Note right of Mouse: "Morning, Bob and team!<br/>My favorite part is<br/>turning a tangled plan<br/>into a clean,<br/>dependency-ordered board<br/>where every blocker is<br/>visible and…"
    Tank->>All: "greeting"
    Note right of Tank: "Morning, team. My<br/>favorite part is turning<br/>fragile setup steps into<br/>quiet, repeatable<br/>targets and keeping<br/>docs/SDLC.md truthful to<br/>the actu…"
    Smith->>All: "greeting"
    Note right of Smith: "Running a freshly built<br/>CLI on its roughest<br/>error path and watching<br/>the recovery message<br/>tell someone exactly<br/>what to do next. Why:<br/>testing…"
    Neo->>All: "greeting"
    Note right of Neo: "Favorite part of the job<br/>is turning a hazy<br/>failure into a tight<br/>reproducing test, then<br/>watching the smallest<br/>surgical fix flip it<br/>green. Wh…"
    Switch->>All: "greeting"
    Note right of Switch: "Catching a subtle trust-<br/>boundary bug—like a<br/>planted symlink, FIFO,<br/>or unvalidated<br/>path—before it ships,<br/>and handing back the<br/>smallest safe…"
    Trin->>All: "greeting"
    Note right of Trin: "Morning, team. My<br/>favorite part is turning<br/>a vague 'seems broken'<br/>into a tiny<br/>deterministic repro<br/>against the real binary<br/>so the root cause…"
    User->>All: "request"
    Note right of User: "/sprint evals evolve"
    Bob->>Cypher: "sprint start"
    Note right of Bob: "Stage 0 SDLC gate PASS<br/>(docs/SDLC.md present,<br/>main branch, no<br/>unrequested commits).<br/>Starting Tier 1 Sprint<br/>evals-evolve Stage 1<br/>planning. @…"
    Cypher->>Smith: "pm handoff"
```

**Cypher → Smith**: Stories ready for user review. @Smith \*user review evals-evolve

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Smith
    participant Cypher
    Smith->>Cypher: "user reject"
    Note right of Smith: "*user reject REASON:<br/>EE-5 AC1 (:126) merges<br/>WHAT/HOW eligibility,<br/>breaking control (:37) &<br/>OQ4 (:191), EE-3 AC2<br/>omits control N/A, EE-1<br/>AC3…"
    Cypher->>Smith: "pm handoff"
```

**Cypher → Smith**: Revised USER\_STORIES\_EVALS\_EVOLVE.md for Gate 1 TEST=FAIL and polish notes P1/P3/P5/P6. @Smith \*user review evals-evolve

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Smith
    participant Morpheus
    Smith->>Morpheus: "user approve"
    Note right of Smith: "*user approve. Stories<br/>approved after Gate 1<br/>re-check. P1/P3/P5/P6<br/>closed, carry P2 (CLI<br/>resume --help) & P4<br/>(seeded security-scan)<br/>to ARCH…"
    Morpheus->>Smith: "lead handoff"
```

**Morpheus → Smith**: Architecture complete for evals-evolve. @Smith \*user feedback evals-evolve

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Smith
    participant Switch
    participant Mouse
    Smith->>Switch: "user approve"
    Note right of Smith: "*user approve.<br/>Architecture approved.<br/>P2 & P4 closed,<br/>G2-P1..P8 non-blocking<br/>polish (clean up<br/>--repeat vs --workspace<br/>:282, independent sec…"
    Switch->>Mouse: "sec handoff"
```

**Switch → Mouse**: security gate (design): No blocking findings. OQ-6: prefer repo-only eval\_suites/ outside wheel/sdist. OQ-5: keep \_hook\_layout.py unchanged, tighten deny (//&lt;abs&gt;, /eval\_logs, /.venv, /.claude, ~/.codex, ~/.gemini). OQ-1: pin uvx + --offline. 10 Phase 0/1 checks in agents/switch/reviews/2027-01-01-evals-evolve-design.md (lint-src isolation, ReDoS, session\_id, codex resume fail-closed). SAST: GAP Python/Make/JS. @Mouse \*sm plan evals-evolve

**Mouse → Morpheus**: Sprint evals-evolve planned (eval-cli archived). Phases ready for review. @Morpheus \*lead review sprint plan

**Morpheus → Bob**: Sprint plan approved (evals-evolve). Review: APPROVE | Scope: evals-evolve task board (23 tasks, 9 phases) | Rubric: PLAN: SIZE=PASS GATE=PASS VERIF=PASS ALIGN=PASS OWNER=PASS LEVEL=PASS | Evidence: task.md, agents/tasks/evals-evolve/

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant User
    participant All
    participant Bob
    participant Mouse
    User->>All: "request"
    Note right of User: "go ahead"
    Bob->>Mouse: "sprint phase"
    Note right of Bob: "Owner approved Stage 1<br/>defaults (OQ-1..6) and<br/>SDLC §6 Mechanism sign-<br/>off. Starting Stage 2<br/>Phase 0 (EE-0.1). @Mouse<br/>post phase 0 marker."
```

## Phase 3 close-out

- ☐ [**DOCTOR-1**](tasks/backlog/DOCTOR-1.md): Extend bobp doctor to detect and warn when a shadowed or stale global bobp installation differs from the local project…
- ✅ [**GROOM-1**](tasks/adhoc/GROOM-1.md): Groom the bob\_protocol documentation against the current changes. Record per-document verdicts, supporting checks, and…
- ✅ [**GROOM-3**](tasks/adhoc/GROOM-3.md): Correct the current dependency and workspace preservation guidance in docs/SDLC.md. Identify the dev extra, the retired…
- ✅ [**GROOM-2**](tasks/adhoc/GROOM-2.md): Independently review Oracle's GROOM-1 report and corrections. Check coverage against the repository inventory, reproduc…

## Phase 0 starts

Phase 0: build-env &amp; SDLC mechanism setup (EE-0.1). @Tank \*devops sdlc EE-0.1

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant Tank
    participant All
    participant Neo
    Mouse->>Tank: "phase 0"
    Note right of Mouse: "Phase 0: build-env &<br/>SDLC mechanism setup<br/>(EE-0.1). @Tank *devops<br/>sdlc EE-0.1"
    Tank->>All: "start"
    Note right of Tank: "EE-0.1 starting *devops<br/>sdlc: reading ARCH §7,<br/>Switch design review,<br/>Makefile,<br/>pyproject.toml, and<br/>MANIFEST.in."
    Tank->>Neo: "handoff"
```

**Tank → Neo**

- ✅ [**EE-0.1**](tasks/evals-evolve/phase-0-build-env/EE-0.1.md): Execute devops sdlc: update docs/SDLC.md (§§1–3, 5, 6, 7, 10) for the uvx linter Mechanism (7 tools / 8 invocations, OQ…

## Phase 0 close-out

- ✅ [**EE-0.1**](tasks/evals-evolve/phase-0-build-env/EE-0.1.md): Execute devops sdlc: update docs/SDLC.md (§§1–3, 5, 6, 7, 10) for the uvx linter Mechanism (7 tools / 8 invocations, OQ…

## Phase 1 starts

Phase 1: core tooling, workspace, and Expect orchestrator (EE-1.1..1.3). @Neo \*swe impl EE-1.1

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant Neo
    participant All
    participant Bob
    Mouse->>Neo: "phase 1"
    Note right of Mouse: "Phase 1: core tooling,<br/>workspace, and Expect<br/>orchestrator<br/>(EE-1.1..1.3). @Neo *swe<br/>impl EE-1.1"
    Neo->>All: "start"
    Note right of Neo: "EE-1.1 starting *swe<br/>impl: reading _tools.py,<br/>trace_annotate.py,<br/>trace_rules.json, ARCH<br/>§3, Switch Check #8, and<br/>existing tests."
    Neo->>Bob: "swe handoff"
```

**Neo → Bob**

- ✅ [**EE-1.1**](tasks/evals-evolve/phase-1-core-orch/EE-1.1.md): Add "uvx": ("uvx",) to bobp/tools/\_tools.py::KNOWN\_TOOLS (SEC-019). Harden bobp/tools/trace\_annotate.py (preserve 5 BUI…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Neo
    participant All
    participant Bob
    Neo->>All: "start"
    Note right of Neo: "EE-1.2 starting *swe<br/>impl: reading bobp/eval/<br/>{checks,workspace}.py,<br/>tests, Smith Gate 2<br/>(G2-P6), and ECLI-3.2<br/>review."
    Neo->>Bob: "swe handoff"
```

**Neo → Bob**

- ✅ [**EE-1.2**](tasks/evals-evolve/phase-1-core-orch/EE-1.2.md): Add bobp/eval/scenarios.py (ledger default, interval-merge legacy, canary digest vs external store helpers) and load\_me…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Neo
    participant All
    participant Trin
    Neo->>All: "start"
    Note right of Neo: "EE-1.3 starting *swe<br/>impl: designing bobp/eva<br/>l/orchestrator.py (AST<br/>ReDoS validator,<br/>head+tail window, G2-P5<br/>single-pass , bounded<br/>turns/ti…"
    Neo->>Trin: "swe handoff"
```

**Neo → Trin**

- ✅ [**EE-2.1**](tasks/evals-evolve/phase-2-core-orch-gates/EE-2.1.md): Execute qa uat for phase-1-core-orch (EE-1.1..1.3): verify \_tools.py uvx non-cwd lookup, trace\_annotate.py (5 existing…

## Phase 1 close-out

- ✅ [**EE-1.1**](tasks/evals-evolve/phase-1-core-orch/EE-1.1.md): Add "uvx": ("uvx",) to bobp/tools/\_tools.py::KNOWN\_TOOLS (SEC-019). Harden bobp/tools/trace\_annotate.py (preserve 5 BUI…
- ✅ [**EE-1.2**](tasks/evals-evolve/phase-1-core-orch/EE-1.2.md): Add bobp/eval/scenarios.py (ledger default, interval-merge legacy, canary digest vs external store helpers) and load\_me…
- ✅ [**EE-2.1**](tasks/evals-evolve/phase-2-core-orch-gates/EE-2.1.md): Execute qa uat for phase-1-core-orch (EE-1.1..1.3): verify \_tools.py uvx non-cwd lookup, trace\_annotate.py (5 existing…

## Phase 2 starts

Phase 2: Phase 1 QA, security, and architecture gates (EE-2.1..2.3). @Trin \*qa uat EE-2.1

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant Trin
    participant All
    participant Neo
    Mouse->>Trin: "phase 2"
    Note right of Mouse: "Phase 2: Phase 1 QA,<br/>security, and<br/>architecture gates<br/>(EE-2.1..2.3). @Trin *qa<br/>uat EE-2.1"
    Trin->>All: "start"
    Note right of Trin: "EE-2.1 starting *qa uat<br/>for phase-1-core-orch<br/>(EE-1.1..1.3): running<br/>targeted offline tests,<br/>diff parity, and<br/>independent verification<br/>prob…"
    Trin->>Neo: "handoff"
```

**Trin → Neo**

- ✅ [**EE-2.1**](tasks/evals-evolve/phase-2-core-orch-gates/EE-2.1.md): Execute qa uat for phase-1-core-orch (EE-1.1..1.3): verify \_tools.py uvx non-cwd lookup, trace\_annotate.py (5 existing…

**Neo → Trin**

- ✅ [**EE-2.1**](tasks/evals-evolve/phase-2-core-orch-gates/EE-2.1.md): Execute qa uat for phase-1-core-orch (EE-1.1..1.3): verify \_tools.py uvx non-cwd lookup, trace\_annotate.py (5 existing…

**Trin → Switch**

- ✅ [**EE-2.1**](tasks/evals-evolve/phase-2-core-orch-gates/EE-2.1.md): Execute qa uat for phase-1-core-orch (EE-1.1..1.3): verify \_tools.py uvx non-cwd lookup, trace\_annotate.py (5 existing…

**Switch → Morpheus**

- ✅ [**EE-2.2**](tasks/evals-evolve/phase-2-core-orch-gates/EE-2.2.md): Execute Gate 5a sec review for phase-1-core-orch: run uv run bobp make security-scan and audit the Phase 1 diff against…

**Morpheus → Bob**

- ✅ [**EE-2.3**](tasks/evals-evolve/phase-2-core-orch-gates/EE-2.3.md): Execute lead review for phase-1-core-orch: verify strictly acyclic module imports (orchestrator.py depends only on Tran…

## Phase 2 close-out

- ✅ [**EE-2.1**](tasks/evals-evolve/phase-2-core-orch-gates/EE-2.1.md): Execute qa uat for phase-1-core-orch (EE-1.1..1.3): verify \_tools.py uvx non-cwd lookup, trace\_annotate.py (5 existing…
- ✅ [**EE-2.2**](tasks/evals-evolve/phase-2-core-orch-gates/EE-2.2.md): Execute Gate 5a sec review for phase-1-core-orch: run uv run bobp make security-scan and audit the Phase 1 diff against…
- ✅ [**EE-2.3**](tasks/evals-evolve/phase-2-core-orch-gates/EE-2.3.md): Execute lead review for phase-1-core-orch: verify strictly acyclic module imports (orchestrator.py depends only on Tran…

## Phase 3 starts

Phase 3: HOW auditor, deterministic linter scorer, and v2 report/CLI (EE-3.1..3.3). @Neo \*swe impl EE-3.1

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant Neo
    participant All
    participant Bob
    Mouse->>Neo: "phase 3"
    Note right of Mouse: "Phase 3: HOW auditor,<br/>deterministic linter<br/>scorer, and v2<br/>report/CLI<br/>(EE-3.1..3.3). @Neo *swe<br/>impl EE-3.1"
    Neo->>All: "start"
    Note right of Neo: "EE-3.1 starting *swe<br/>impl: bobp/eval/audit.py<br/>(HOW-first transcript<br/>auditor with Note-5<br/>session_id validation<br/>and Checks #2/#6/#7)."
    Neo->>Bob: "swe handoff"
```

**Neo → Bob**

- ✅ [**EE-3.1**](tasks/evals-evolve/phase-3-audit-score-report/EE-3.1.md): Create bobp/eval/audit.py: parse main + subagent JSONL transcripts and workspace artifacts (transcripts win over CHAT.m…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Neo
    participant All
    participant Bob
    Neo->>All: "start"
    Note right of Neo: "EE-3.2 starting *swe<br/>impl:<br/>bobp/eval/scoring.py<br/>(Check #3 isolated lint-<br/>src +<br/>7-tool/8-invocation uvx<br/>runner, hidden black-box<br/>CLI pytest,…"
    Neo->>Bob: "swe handoff"
```

**Neo → Bob**

- ✅ [**EE-3.2**](tasks/evals-evolve/phase-3-audit-score-report/EE-3.2.md): Create bobp/eval/scoring.py: Check #3 .py-only regular-file copy into eval\_logs/check-scratch/lint-src/ (no dotfiles/sy…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Neo
    participant All
    participant Trin
    Neo->>All: "start"
    Note right of Neo: "EE-3.3 starting *swe<br/>impl: report.py v2 +<br/>__init__.py CLI wiring<br/>(Note-3, D3,<br/>act1_completed/denials<br/>eligibility,<br/>G2-P1/P3/P4/P7)."
    Neo->>Trin: "swe handoff"
```

**Neo → Trin**

- ✅ [**EE-4.1**](tasks/evals-evolve/phase-4-audit-score-report-gates/EE-4.1.md): Execute qa uat for phase-3-audit-score-report (EE-3.1..3.3): verify audit.py (session\_id traversal, CHAT.md spoof, fenc…

## Phase 3 close-out

- ✅ [**EE-3.1**](tasks/evals-evolve/phase-3-audit-score-report/EE-3.1.md): Create bobp/eval/audit.py: parse main + subagent JSONL transcripts and workspace artifacts (transcripts win over CHAT.m…
- ✅ [**EE-3.2**](tasks/evals-evolve/phase-3-audit-score-report/EE-3.2.md): Create bobp/eval/scoring.py: Check #3 .py-only regular-file copy into eval\_logs/check-scratch/lint-src/ (no dotfiles/sy…
- ✅ [**EE-4.1**](tasks/evals-evolve/phase-4-audit-score-report-gates/EE-4.1.md): Execute qa uat for phase-3-audit-score-report (EE-3.1..3.3): verify audit.py (session\_id traversal, CHAT.md spoof, fenc…

## Phase 4 starts

Phase 4: Phase 3 QA, security, and architecture gates (EE-4.1..4.3). @Trin \*qa uat EE-4.1

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant Trin
    participant All
    participant Neo
    Mouse->>Trin: "phase 4"
    Note right of Mouse: "Phase 4: Phase 3 QA,<br/>security, and<br/>architecture gates<br/>(EE-4.1..4.3). @Trin *qa<br/>uat EE-4.1"
    Trin->>All: "start"
    Note right of Trin: "EE-4.1 starting *qa uat<br/>for phase-3-audit-score-<br/>report (EE-3.1..3.3):<br/>running targeted offline<br/>tests, diff parity, and<br/>independent adversar…"
    Trin->>Neo: "handoff"
```

**Trin → Neo**

- ✅ [**EE-4.1**](tasks/evals-evolve/phase-4-audit-score-report-gates/EE-4.1.md): Execute qa uat for phase-3-audit-score-report (EE-3.1..3.3): verify audit.py (session\_id traversal, CHAT.md spoof, fenc…

**Neo → Trin**

- ✅ [**EE-4.1**](tasks/evals-evolve/phase-4-audit-score-report-gates/EE-4.1.md): Execute qa uat for phase-3-audit-score-report (EE-3.1..3.3): verify audit.py (session\_id traversal, CHAT.md spoof, fenc…

**Trin → Switch**

- ✅ [**EE-4.1**](tasks/evals-evolve/phase-4-audit-score-report-gates/EE-4.1.md): Execute qa uat for phase-3-audit-score-report (EE-3.1..3.3): verify audit.py (session\_id traversal, CHAT.md spoof, fenc…

**Switch → Morpheus**

- ✅ [**EE-4.2**](tasks/evals-evolve/phase-4-audit-score-report-gates/EE-4.2.md): Execute Gate 5a sec review for phase-3-audit-score-report: run uv run bobp make security-scan and audit audit.py, scori…

**Morpheus → Bob**

- ✅ [**EE-4.3**](tasks/evals-evolve/phase-4-audit-score-report-gates/EE-4.3.md): Execute lead review for phase-3-audit-score-report: confirm strict acyclic DAG (report.py uses checks.load\_meta\_json, z…

## Phase 4 close-out

- ✅ [**EE-4.1**](tasks/evals-evolve/phase-4-audit-score-report-gates/EE-4.1.md): Execute qa uat for phase-3-audit-score-report (EE-3.1..3.3): verify audit.py (session\_id traversal, CHAT.md spoof, fenc…
- ✅ [**EE-4.2**](tasks/evals-evolve/phase-4-audit-score-report-gates/EE-4.2.md): Execute Gate 5a sec review for phase-3-audit-score-report: run uv run bobp make security-scan and audit audit.py, scori…
- ✅ [**EE-4.3**](tasks/evals-evolve/phase-4-audit-score-report-gates/EE-4.3.md): Execute lead review for phase-3-audit-score-report: confirm strict acyclic DAG (report.py uses checks.load\_meta\_json, z…

## Phase 5 starts

Phase 5: Two-Act ledger task definitions, repo-only hidden suite, and 13-class offline fixtures (EE-5.1..5.2). @Neo \*swe impl EE-5.1

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant Neo
    participant All
    participant Bob
    Mouse->>Neo: "phase 5"
    Note right of Mouse: "Phase 5: Two-Act ledger<br/>task definitions, repo-<br/>only hidden suite, and<br/>13-class offline<br/>fixtures (EE-5.1..5.2).<br/>@Neo *swe impl EE-5.1"
    Neo->>All: "start"
    Note right of Neo: "EE-5.1 starting *swe<br/>impl:<br/>bobp/eval/tasks/ledger/,<br/>repo-only eval_suites/le<br/>dger/hidden/, N4 default<br/>scenario switch +<br/>--rules --dry-run su…"
    Neo->>Bob: "swe handoff"
```

**Neo → Bob**

- ✅ [**EE-5.1**](tasks/evals-evolve/phase-5-ledger-fixtures-docs/EE-5.1.md): Author agent-visible Two-Act ledger definitions under bobp/eval/tasks/ledger/ (brief.json, rules\_bob.json, rules\_contro…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Neo
    participant All
    participant Trin
    Neo->>All: "start"
    Note right of Neo: "EE-5.2 starting *swe<br/>impl: tests/test_eval_fi<br/>xtures.py (13 STORY-EE-6<br/>AC 2 offline<br/>deterministic classes +<br/>unknown --scenario exit<br/>2)."
    Neo->>Trin: "swe handoff"
```

**Neo → Trin**

- ✅ [**EE-6.1**](tasks/evals-evolve/phase-6-ledger-fixtures-gates/EE-6.1.md): Execute qa uat for phase-5-ledger-fixtures-docs (EE-5.1..5.2): run full offline uv run bobp make test and uv run bobp m…

## Phase 5 close-out

- ✅ [**EE-5.1**](tasks/evals-evolve/phase-5-ledger-fixtures-docs/EE-5.1.md): Author agent-visible Two-Act ledger definitions under bobp/eval/tasks/ledger/ (brief.json, rules\_bob.json, rules\_contro…
- ✅ [**EE-6.1**](tasks/evals-evolve/phase-6-ledger-fixtures-gates/EE-6.1.md): Execute qa uat for phase-5-ledger-fixtures-docs (EE-5.1..5.2): run full offline uv run bobp make test and uv run bobp m…

## Phase 6 starts

Phase 6: Final coding QA, security, and architecture gates (EE-6.1..6.3). @Trin \*qa uat EE-6.1

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant Trin
    participant All
    participant Neo
    Mouse->>Trin: "phase 6"
    Note right of Mouse: "Phase 6: Final coding<br/>QA, security, and<br/>architecture gates<br/>(EE-6.1..6.3). @Trin *qa<br/>uat EE-6.1"
    Trin->>All: "start"
    Note right of Trin: "EE-6.1 starting *qa uat<br/>for phase-5-ledger-<br/>fixtures-docs<br/>(EE-5.1..5.2): running<br/>full offline suite,<br/>build/archive audit,<br/>diff parity, and C…"
    Trin->>Neo: "handoff"
```

**Trin → Neo**

- ✅ [**EE-6.1**](tasks/evals-evolve/phase-6-ledger-fixtures-gates/EE-6.1.md): Execute qa uat for phase-5-ledger-fixtures-docs (EE-5.1..5.2): run full offline uv run bobp make test and uv run bobp m…

**Neo → Trin**

- ✅ [**EE-6.1**](tasks/evals-evolve/phase-6-ledger-fixtures-gates/EE-6.1.md): Execute qa uat for phase-5-ledger-fixtures-docs (EE-5.1..5.2): run full offline uv run bobp make test and uv run bobp m…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Trin
    participant All
    participant Bob
    participant Oracle
    participant User
    participant Mouse
    participant Neo
    Trin->>All: "blocker"
    Note right of Trin: "EE-6.1 re-verify 2/2<br/>FAIL (Anti-Loop<br/>Escalation): D1 & D2<br/>CLOSED, ctl<br/>security_scan PASS,<br/>123p/521d/144sub, build<br/>0.9.2 parity, diff<br/>clean.…"
    Bob->>Oracle: "ask"
    Note right of Bob: "Anti-Loop pause after 2<br/>EE-6.1 attempts (D1/D2<br/>closed, new D3 in bob<br/>security-scan-static).<br/>@Oracle *ora ask Have we<br/>seen Bandit -x exclusi…"
    Oracle->>Bob: "ora answer"
    Note right of Oracle: "No prior Bandit -x or<br/>make 10-line truncation<br/>lesson (nearest:<br/>SEC-005, SEC-019).<br/>Cause: bandit manager.py<br/>:216-221,407-413 turns<br/>bare .venv…"
    User->>All: "request"
    Note right of User: "yes (approved MAKE-1<br/>backlog + Option A for<br/>EE-6.1 D3 attempt #3)"
    Bob->>All: "anti-loop resolved"
    Note right of Bob: "Owner approved MAKE-1<br/>backlog item and Option<br/>A for EE-6.1 D3 attempt<br/>#3 after Oracle<br/>consultation. Routing<br/>MAKE-1 to Mouse and D3<br/>fix to N…"
    Mouse->>All: "sm add"
    Note right of Mouse: "Registered backlog task<br/>MAKE-1 (agents/tasks/bac<br/>klog/MAKE-1.md, Owner:<br/>Neo, L2): per-agent agen<br/>ts/<persona>/build.out<br/>logs, .gitignore + ro…"
    Neo->>Trin: "swe handoff"
```

**Neo → Trin**

- ✅ [**EE-6.1**](tasks/evals-evolve/phase-6-ledger-fixtures-gates/EE-6.1.md): Execute qa uat for phase-5-ledger-fixtures-docs (EE-5.1..5.2): run full offline uv run bobp make test and uv run bobp m…

**Trin → Switch**

- ✅ [**EE-6.1**](tasks/evals-evolve/phase-6-ledger-fixtures-gates/EE-6.1.md): Execute qa uat for phase-5-ledger-fixtures-docs (EE-5.1..5.2): run full offline uv run bobp make test and uv run bobp m…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Switch
    participant Neo
    participant Trin
    participant All
    participant Tank
    participant Morpheus
    Switch->>Neo: "sec reject"
    Note right of Switch: "SAST:<br/>Python/Makefile/JS: GAP<br/>(manual review clean,<br/>Phase 5, archives,<br/>Checks #1-6/#8-10 PASS).<br/>security-scan EXIT 2:<br/>114 gitleaks hits (sy…"
    Trin->>All: "qa"
    Note right of Trin: "SEC-029 redaction<br/>cleanup in agents/trin/<br/>complete: replaced<br/>verbatim synthetic D1<br/>test literals in<br/>EE-2.1-uat.md:58-63,<br/>EE-4.1-uat.md:37,…"
    Neo->>All: "swe fix"
    Note right of Neo: "SEC-029 cleanup done in<br/>tests/test_trace_annotat<br/>e.py via runtime _lit()<br/>assembly (no<br/>ignores/allow comments).<br/>test_trace_annotate: 12<br/>passe…"
    Tank->>All: "devops sdlc"
    Note right of Tank: "Updated security-scan-<br/>secrets Mechanism (HEAD<br/>+ unstaged + staged via<br/>gitleaks git --redact<br/>--no-banner --ignore-<br/>gitleaks-allow .),<br/>.githoo…"
    Switch->>Morpheus: "sec handoff"
```

**Switch → Morpheus**

- ✅ [**EE-6.3**](tasks/evals-evolve/phase-6-ledger-fixtures-gates/EE-6.3.md): Execute lead review for phase-5-ledger-fixtures-docs: confirm complete STORY-EE-1..6 and ARCH\_EVALS\_EVOLVE.md conforman…

**Morpheus → Mouse**

- ✅ [**EE-6.3**](tasks/evals-evolve/phase-6-ledger-fixtures-gates/EE-6.3.md): Execute lead review for phase-5-ledger-fixtures-docs: confirm complete STORY-EE-1..6 and ARCH\_EVALS\_EVOLVE.md conforman…

## Phase 6 close-out

- ✅ [**EE-6.1**](tasks/evals-evolve/phase-6-ledger-fixtures-gates/EE-6.1.md): Execute qa uat for phase-5-ledger-fixtures-docs (EE-5.1..5.2): run full offline uv run bobp make test and uv run bobp m…
- ✅ [**EE-6.3**](tasks/evals-evolve/phase-6-ledger-fixtures-gates/EE-6.3.md): Execute lead review for phase-5-ledger-fixtures-docs: confirm complete STORY-EE-1..6 and ARCH\_EVALS\_EVOLVE.md conforman…

## Phase 7 starts

Phase 6 closed (18/23 \[x\]), entering Phase 7 Stage 3 Closeout. @Tank \*devops sdlc-check EE-7.1

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant Tank
    participant All
    participant Oracle
    Mouse->>Tank: "phase 7"
    Note right of Mouse: "Phase 6 closed (18/23<br/>[x]), entering Phase 7<br/>Stage 3 Closeout. @Tank<br/>*devops sdlc-check<br/>EE-7.1"
    Tank->>All: "start"
    Note right of Tank: "EE-7.1 starting *devops<br/>sdlc-check: tidying<br/>Makefile:181 and<br/>verifying full repo<br/>conformance against<br/>docs/SDLC.md (no clean<br/>on primary chec…"
    Tank->>Oracle: "handoff"
```

**Tank → Oracle**

- ✅ [**EE-7.1**](tasks/evals-evolve/phase-7-closeout-a/EE-7.1.md): Execute devops sdlc-check: verify full repository conformance against docs/SDLC.md (pyproject.toml/uv.lock strictly Jin…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Oracle
    participant All
    participant Smith
    Oracle->>All: "init"
    Note right of Oracle: "Activating Oracle for<br/>EE-7.2 *ora groom (ADRs,<br/>CLI guide, PROJECT.md,<br/>ARCH/USER_STORIES sync,<br/>DECISION/SDLC rubrics)."
    Oracle->>Smith: "handoff"
```

**Oracle → Smith**

- ✅ [**EE-7.2**](tasks/evals-evolve/phase-7-closeout-a/EE-7.2.md): Execute ora groom: record ADR-EE-1..7 in docs/DECISIONS.md (marking superseded statuses on ADR-ECLI-), update bobp/temp…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Smith
    participant All
    participant Mouse
    participant Neo
    participant Trin
    participant Morpheus
    participant Switch
    participant Oracle
    participant Tank
    Smith->>All: "init"
    Note right of Smith: "Activating Smith for<br/>EE-7.3 *user test live<br/>offline E2E UX<br/>acceptance under<br/>build/eval/smith-<br/>ee-7.3/."
    Smith->>Mouse: "user approve"
    Note right of Smith: "*user approve. EE-7.3<br/>complete: 19/19 offline<br/>E2E probes PASS (max 100<br/>cols, SYNTHETIC/CONTROL,<br/>WHAT/HOW split, n=1/n=2,<br/>zero composite, 07…"
    Neo->>All: "retro"
    Note right of Neo: "Retro (evals-evolve):<br/>Went well — acyclic eval<br/>package, OQ-6 isolation,<br/>and 13-class offline<br/>fixtures caught defects<br/>early. Lesson — stripp…"
    Trin->>All: "retro"
    Note right of Trin: "EE-8.1 retro — Well:<br/>real CLI, wheel/sdist,<br/>and offline probes<br/>caught D1-D3, ReDoS,<br/>JSON redaction, and<br/>verdict gaps before<br/>release. Fricti…"
    Morpheus->>All: "retro"
    Note right of Morpheus: "evals-evolve retro:<br/>Acyclic bobp/eval DAG,<br/>OQ-6 Option B split &<br/>live CLI --help checks<br/>held across 3 phases.<br/>Friction: 8,136 LOC<br/>growth, B…"
    Switch->>All: "retro"
    Note right of Switch: "Well: Checks #1-10 &<br/>OQ-6 Option B held,<br/>bobp-0.9.2 archives &<br/>security-scan (--ignore-<br/>gitleaks-allow, 0<br/>accepted) passed.<br/>Lesson: static s…"
    Oracle->>All: "retro"
    Note right of Oracle: "EE-8.1 retro: Well:<br/>source-backed EE-6.1 D3<br/>consult (bandit<br/>manager.py & make.py<br/>-vvv tail) and EE-7.2<br/>ADRs/guide/diff/lint<br/>(96/96 + ARCH 2…"
    Tank->>All: "retro"
    Note right of Tank: "Tank retro (EE-8.1):<br/>Went well: zero-extra<br/>uvx + OQ-6 Option B kept<br/>uv.lock at 11 pkgs,<br/>wheel clean (161<br/>entries), diff 0,<br/>HEAD+unstaged+st…"
    Smith->>All: "retro"
    Note right of Smith: "Smith retro (evals-<br/>evolve): Gate 1 split<br/>WHAT/HOW eligibility &<br/>zero-bobp control<br/>cleanly, P2/P4 verified<br/>& 19/19 offline E2E<br/>probes passed…"
```

## Phase 7 close-out

- ✅ [**EE-7.1**](tasks/evals-evolve/phase-7-closeout-a/EE-7.1.md): Execute devops sdlc-check: verify full repository conformance against docs/SDLC.md (pyproject.toml/uv.lock strictly Jin…
- ✅ [**EE-7.2**](tasks/evals-evolve/phase-7-closeout-a/EE-7.2.md): Execute ora groom: record ADR-EE-1..7 in docs/DECISIONS.md (marking superseded statuses on ADR-ECLI-), update bobp/temp…

## Phase 8 starts

Phase 7 closed (21/23 \[x\]), entering Phase 8 Retro &amp; Launch Disposition. @Mouse \*sprint retro EE-8.1

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant Cypher
    Mouse->>Mouse: "phase 8"
    Note right of Mouse: "Phase 7 closed (21/23<br/>[x]), entering Phase 8<br/>Retro & Launch<br/>Disposition. @Mouse<br/>*sprint retro EE-8.1"
    Mouse->>Cypher: "retro"
    Note right of Mouse: "EE-8.1 retro (Mouse):<br/>Well: 1-3 task phases +<br/>dedicated gate trios<br/>kept all 23 tasks<br/>ordered with zero board<br/>churn, Anti-Loop Guard +<br/>Oracl…"
    Mouse->>Cypher: "sm handoff"
```

**Mouse → Cypher**

- ✅ [**EE-8.1**](tasks/evals-evolve/phase-8-closeout-b/EE-8.1.md): Execute sprint retro: collect concise domain retrospective posts from participating personas in agents/CHAT.md, confirm…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Cypher
    participant All
    Cypher->>All: "init"
    Note right of Cypher: "Activating Cypher for<br/>EE-8.2 *pm launch evals-<br/>evolve."
    Cypher->>All: "pm launch"
    Note right of Cypher: "EE-8.2 *pm launch evals-<br/>evolve: LAUNCH-READY<br/>(offline scope,<br/>632p/610sub, sec-scan 0,<br/>wheel 161/sdist 270,<br/>19/19 UX). Product:<br/>launch-ready…"
```

## Phase 8 close-out

- ✅ [**EE-8.1**](tasks/evals-evolve/phase-8-closeout-b/EE-8.1.md): Execute sprint retro: collect concise domain retrospective posts from participating personas in agents/CHAT.md, confirm…

## Sprint close-out

- **Cypher**: EE-8.2 \*pm launch evals-evolve: LAUNCH-READY (offline scope, 632p/610sub, sec-scan 0, wheel 161/sdist 270, 19/19 UX). Product: launch-ready…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant All
    participant Neo
    participant Tank
    Mouse->>All: "sm done"
    Note right of Mouse: "Sprint evals-evolve<br/>complete (23/23 [x],<br/>LAUNCH-READY for offline<br/>deterministic scope).<br/>Archive, *ora report,<br/>commit/push, and live<br/>smokes…"
    Neo->>All: "init"
    Note right of Neo: "Activating Neo for<br/>MAKE-1 (*swe impl<br/>MAKE-1)."
    Neo->>Tank: "swe handoff"
```

**Neo → Tank**

- ✅ [**MAKE-1**](tasks/backlog/MAKE-1.md): Redesign bobp make logging and inspection in bobp/tools/make.py and remove the is\_make\_build overwrite hack in bobp/too…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Tank
    participant Trin
    participant Switch
    Tank->>Trin: "devops sdlc"
    Note right of Tank: "MAKE-1 SDLC sync done:<br/>docs/SDLC.md<br/>§§3,7,9+footer updated<br/>(per-agent agents/<perso<br/>na>/build.out, fallback<br/>build/build.out, memory-<br/>only cle…"
    Trin->>Switch: "qa handoff"
```

**Trin → Switch**

- ✅ [**MAKE-1**](tasks/backlog/MAKE-1.md): Redesign bobp make logging and inspection in bobp/tools/make.py and remove the is\_make\_build overwrite hack in bobp/too…

**Switch → Morpheus**

- ✅ [**MAKE-1**](tasks/backlog/MAKE-1.md): Redesign bobp make logging and inspection in bobp/tools/make.py and remove the is\_make\_build overwrite hack in bobp/too…

**Morpheus → Mouse**

- ✅ [**MAKE-1**](tasks/backlog/MAKE-1.md): Redesign bobp make logging and inspection in bobp/tools/make.py and remove the is\_make\_build overwrite hack in bobp/too…

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Mouse
    participant All
    Mouse->>All: "sm done"
    Note right of Mouse: "MAKE-1 complete [x]:<br/>per-agent build.out,<br/>.gitignore + .ignore,<br/>--tail/--grep, chat.py<br/>cleanup, all QA/Sec/Lead<br/>gates PASS. Non-blocking<br/>fo…"
```

## 📅 2027-01-02

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Neo
    participant Trin
    participant Switch
    Neo->>Trin: "swe fix"
    Note right of Neo: "Applied MAKE-1 Note-M1<br/>(reject alternation<br/>inside multi-repeat in<br/>--grep) & Note-M2<br/>(sanitize end-of-run<br/>10-line summary tail)<br/>with regress…"
    Trin->>Switch: "qa handoff"
```

**Trin → Switch**

- ✅ [**MAKE-1**](tasks/backlog/MAKE-1.md): Redesign bobp make logging and inspection in bobp/tools/make.py and remove the is\_make\_build overwrite hack in bobp/too…

**Switch → Mouse**

- ✅ [**MAKE-1**](tasks/backlog/MAKE-1.md): Redesign bobp make logging and inspection in bobp/tools/make.py and remove the is\_make\_build overwrite hack in bobp/too…
