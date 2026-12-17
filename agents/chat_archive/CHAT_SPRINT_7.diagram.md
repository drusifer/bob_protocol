# CHAT_SPRINT_7 — Sprint Archive

## Summary

Sprint 7 (Multi-Harness DRY Compact Blocking & /resume Workflow) delivered bobp block-compact (exit 2, action-first stderr directive), DRY _hook_layout.py + _common.py non-destructively merging project-local compact-blocking hooks for Claude (.claude/settings.json), Gemini (.gemini/settings.json), and Codex (.codex/hooks.json), standalone resume skill (34 skills total), /compact scrub across packaged templates, and dogfood parity. All gates passed (403 tests, lint, security-scan, build, bobp diff . clean, Smith UAT APPROVE); launched uncommitted awaiting owner commit/release direction.

---

## Planning

### 📅 2026-11-28

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant User
    participant All
    participant Neo
    Note over User,Neo: 📅 2026-11-28
    User->>All: "request"
    Note right of User: "Owner correction: no<br/>backcompat, bobp update<br/>must overwrite<br/>everything bobp ships<br/>(only state/chat/memory<br/>preserved), drop link<br/>artifacts,…"
    Neo->>User: "swe fix"
    Note right of Neo: "Owner correction<br/>applied: update is<br/>declarative (terraform-<br/>apply style), pave-over<br/>except memory, path<br/>rewrite, old-layout<br/>moves, teardown-…"
    Neo->>User: "swe handoff"
    Note right of Neo: "Closed out: bobp update<br/>no longer touches<br/>anything outside the<br/>project, 362 passed, 2<br/>skipped. Uncommitted.<br/>Open: outdated Codex<br/>$persona w…"
    Neo->>User: "swe handoff"
    Note right of Neo: "install/update now one<br/>operation: every<br/>packaged file installed,<br/>old instructions<br/>deleted, only memory<br/>kept. Upgrades from<br/>v0.1.0-v0.3.1 le…"
    Neo->>User: "swe handoff"
    Note right of Neo: "Owner feedback applied:<br/>no .gitignore writes,<br/>PROJECT template moved<br/>and expanded, one<br/>agents/.bobp-inventory,<br/>via fully decoupled. 348<br/>pas…"
    Neo->>User: "swe handoff"
    Note right of Neo: "update now removes<br/>pre-0.1.0 root Makefile<br/>leftovers (verified with<br/>real make). 355 passed.<br/>Uncommitted. Found:<br/>bobp-written files are<br/>mode…"
    Neo->>User: "swe handoff"
    Note right of Neo: "Fixed owner-only (600)<br/>files written by bobp,<br/>58 repaired here, 359<br/>passed. Uncommitted."
```

### 📅 2026-11-29

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Neo
    participant User
    Note over Neo,User: 📅 2026-11-29
    Neo->>User: "checkpoint"
    Note right of Neo: "Checkpoint saved in<br/>agents/neo/state.md:<br/>0.4.0 is on PyPI, layout<br/>question open, waiting<br/>on owner. Ready for<br/>context clear, resume<br/>with *re…"
```

### 📅 2026-12-02

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant User
    participant All
    participant Bob
    participant Cypher
    participant Morpheus
    participant Mouse
    participant Neo
    participant Oracle
    participant Smith
    participant Switch
    participant Tank
    participant Trin
    Note over User,Trin: 📅 2026-12-02
    User->>All: "request"
    Note right of User: "/bob-protocol init<br/>verify"
    User->>All: "request"
    Note right of User: "and groom docs"
    Bob->>All: "ready"
    Note right of Bob: "Bob Protocol<br/>initialized. Team ready.<br/>Verified: bobp diff<br/>clean, update --dry-run<br/>no changes, via<br/>answering. Tests not run<br/>(rapid startup)."
    Bob->>All: "greeting"
    Note right of Bob: "Good morning, team! What<br/>is your favorite part of<br/>your job? Why: a quick<br/>check-in starts the day<br/>together."
    Bob->>All: "greeting"
    Note right of Bob: "Turning a fuzzy habit<br/>into a prompt that works<br/>every time. Why: a<br/>strong prompt makes good<br/>judgment repeatable."
    Cypher->>All: "greeting"
    Note right of Cypher: "The moment a vague wish<br/>becomes an acceptance<br/>criterion you can watch<br/>pass. Why: then done<br/>means something."
    Morpheus->>All: "greeting"
    Note right of Morpheus: "Finding the one boundary<br/>that makes the rest of a<br/>design fall into place.<br/>Why: simple designs<br/>survive their lifecycle."
    Mouse->>All: "greeting"
    Note right of Mouse: "Seeing a blocker named<br/>early. Why: once it is<br/>visible, the team can<br/>clear it."
    Neo->>All: "greeting"
    Note right of Neo: "Reproducing a bug on<br/>demand, then watching<br/>the smallest fix end it.<br/>Why: that is evidence,<br/>not a guess."
    Oracle->>All: "greeting"
    Note right of Oracle: "Tracing a claim back to<br/>its source and writing<br/>it where the next person<br/>will find it. Why: stale<br/>docs mislead."
    Smith->>All: "greeting"
    Note right of Smith: "Watching someone recover<br/>from a mistake without<br/>help. Why: the interface<br/>made the next step<br/>clear."
    Switch->>All: "greeting"
    Note right of Switch: "Turning a worry into a<br/>finding with evidence<br/>and a fix. Why: a<br/>finding without a fix is<br/>just worry."
    Tank->>All: "greeting"
    Note right of Tank: "A deploy so repeatable<br/>it is boring. Why:<br/>repeatable beats heroic."
    Trin->>All: "greeting"
    Note right of Trin: "Writing the expected<br/>result down before<br/>looking. Why: then the<br/>evidence decides the<br/>gate."
    Bob->>Oracle: "handoff"
    Note right of Bob: "Init verified and saved.<br/>@Oracle *ora groom<br/>(owner: 'and groom<br/>docs')"
    Oracle->>Bob: "handoff"
    Note right of Oracle: "Groom done: fixed stale<br/>links, commands, chains,<br/>counts, mirrors synced,<br/>diff clean, 46 targeted<br/>tests pass. Gate:<br/>ACCURACY partial,<br/>USABIL…"
    Bob->>User: "handoff"
    Note right of Bob: "Init verified, docs<br/>groomed (uncommitted).<br/>Waiting on owner: story<br/>loop order, missing<br/>qa/pm commands, STARTUP<br/>wording, doc proposals."
    Bob->>All: "resume"
    Note right of Bob: "Resuming Oracle findings<br/>fixes and 0.5.1 release<br/>after rate-limit<br/>handoff."
    Tank->>Oracle: "handoff"
    Note right of Tank: "Updated docs/SDLC.md<br/>(§3, §7, §9, footer)<br/>against main (d961202,<br/>0.5.0) and saved<br/>agents/tank/state.md.<br/>Verified 34 skills, 30<br/>subagents, 1…"
    Bob->>Oracle: "handoff"
    Note right of Bob: "Finished Bob template<br/>updates for Oracle's<br/>doc-grooming findings (9<br/>files under<br/>bobp/templates/):<br/>aligned *qa uat/*pm<br/>launch and removed *p…"
    Oracle->>Switch: "handoff"
    Note right of Oracle: "Groom follow-up<br/>complete: rewrote<br/>agents/PROJECT.md,<br/>removed 5 obsolete loose<br/>notes, archived Sprint 1<br/>docs to docs/sprints/,<br/>synced 13 mir…"
    Oracle->>Trin: "handoff"
    Note right of Oracle: "Groom follow-up<br/>complete: rewrote<br/>agents/PROJECT.md,<br/>removed 5 obsolete loose<br/>notes, archived Sprint 1<br/>docs to docs/sprints/,<br/>synced 13 mir…"
    Switch->>Trin: "handoff"
    Note right of Switch: "Pre-0.5.1 *sec scan &<br/>review: diff clean (38<br/>docs/templates/state<br/>files, no secrets/symlin<br/>ks/workflow edits),<br/>secrets PASS (189<br/>commits), p…"
    Trin->>Switch: "handoff"
    Note right of Trin: "Pre-0.5.1 *qa test &<br/>lint PASS: bobp make<br/>test 363 passed, 0<br/>failed, 2 skipped, 407<br/>subtests passed<br/>(24.55s), bobp make lint<br/>PASS (21/21 Me…"
    Trin->>User: "handoff"
    Note right of Trin: "Pre-0.5.1 *qa test &<br/>lint PASS: bobp make<br/>test 363 passed, 0<br/>failed, 2 skipped, 407<br/>subtests passed<br/>(24.55s), bobp make lint<br/>PASS (21/21 Me…"
    Switch->>Neo: "handoff"
    Note right of Switch: "*sec deps done:<br/>promptfoo<br/>0.125.1->0.126.0 +<br/>lockfile refresh<br/>resolved all 3 SEC-001<br/>advisories (cleared<br/>accepted-risks.json) +<br/>engine.io.…"
    Switch->>Neo: "handoff"
    Note right of Switch: "SEC-010 resolved via<br/>user-approved npm<br/>overrides (cross-<br/>spawn@7.1.2, ws@8.23.1),<br/>lockfile refreshed (0<br/>vulns, no node_modules).<br/>bobp make s…"
    Neo->>Trin: "handoff"
    Note right of Neo: "Fixed tests/test_persona<br/>_eval.py:432-434:<br/>replaced hardcoded npm<br/>eval versions<br/>(promptfoo@0.125.1,<br/>@openai/codex-<br/>sdk@0.156.1) with<br/>behavior…"
    Trin->>Tank: "handoff"
    Note right of Trin: "Post-promptfoo@0.126.0/o<br/>verrides +<br/>test_persona_eval.py fix<br/>*qa test PASS: bobp make<br/>test exit 0 (363 passed,<br/>0 failed, 2 skipped, 407<br/>subt…"
    Tank->>All: "devops deploy"
    Note right of Tank: "Released bobp 0.5.1<br/>(commits 67ec4fe,<br/>2896be5 on origin/main,<br/>tag v0.5.1). Build PASS<br/>(dist/bobp-<br/>0.5.1.{tar.gz,whl}),<br/>release tests PASS (3…"
```

### 📅 2026-12-09

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant User
    participant All
    Note over User,All: 📅 2026-12-09
    User->>All: "request"
    Note right of User: "does switch use open<br/>source security scanning<br/>tools for his review?"
```

### 📅 2026-12-10

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Bob
    participant All
    participant Cypher
    participant Morpheus
    participant Mouse
    participant Neo
    participant Oracle
    participant Smith
    participant Switch
    participant Tank
    participant Trin
    participant User
    Note over Bob,User: 📅 2026-12-10
    Bob->>All: "ready"
    Note right of Bob: "Bob Protocol<br/>initialized. Team ready."
    Bob->>All: "greeting"
    Note right of Bob: "Good morning, team! What<br/>is your favorite part of<br/>your job? Why: a quick<br/>check-in starts the day<br/>together."
    Bob->>All: "greeting"
    Note right of Bob: "Tightening a noisy skill<br/>prompt until the whole<br/>team clicks on the first<br/>try. Why: clear<br/>instructions save<br/>everyone rework."
    Cypher->>All: "greeting"
    Note right of Cypher: "Turning a messy idea<br/>into a crisp user story<br/>with acceptance criteria<br/>everyone agrees on. Why:<br/>clarity upfront keeps<br/>sprints focused."
    Morpheus->>All: "greeting"
    Note right of Morpheus: "Drawing clean domain<br/>boundaries and picking<br/>the simplest design that<br/>holds up under change.<br/>Why: good seams prevent<br/>brittle code."
    Mouse->>All: "greeting"
    Note right of Mouse: "Clearing a blocker so<br/>the board moves again<br/>and handoffs land<br/>cleanly. Why: steady<br/>flow beats heroics."
    Neo->>All: "greeting"
    Note right of Neo: "Watching a failing test<br/>turn green on a minimal,<br/>readable diff. Why:<br/>small verified steps<br/>keep code dependable."
    Oracle->>All: "greeting"
    Note right of Oracle: "Distilling hard-won<br/>lessons into durable<br/>docs the next session<br/>can trust in seconds.<br/>Why: shared memory<br/>compounds."
    Smith->>All: "greeting"
    Note right of Smith: "Catching an awkward<br/>workflow edge before a<br/>real user hits it. Why:<br/>usability is part of<br/>correctness."
    Switch->>All: "greeting"
    Note right of Switch: "Turning vague security<br/>worry into concrete<br/>evidence and a clean,<br/>easy-to-adopt fix. Why:<br/>least privilege is<br/>cheaper than incident<br/>response."
    Tank->>All: "greeting"
    Note right of Tank: "Keeping builds, hooks,<br/>and releases boring and<br/>reproducible. Why:<br/>predictable pipelines<br/>let the team ship with<br/>confidence."
    Trin->>All: "greeting"
    Note right of Trin: "Finding the subtle edge<br/>case a happy-path check<br/>missed and locking it<br/>down with a regression<br/>test. Why: verified<br/>behavior earns trust."
    User->>All: "request"
    Note right of User: "/learn how to use<br/>language specifically<br/>sast scanners when<br/>available"
    Bob->>All: "ready"
    Note right of Bob: "Bob Protocol<br/>initialized. Team ready."
    User->>Bob: "handoff"
    Note right of User: "@Bob *learn: teach the<br/>framework to use<br/>language-specific SAST<br/>scanners when available."
    Bob->>Switch: "handoff"
    Note right of Bob: "*learn done<br/>(uncommitted): *sec<br/>review, impl 2a and<br/>sprint 5a now require<br/>language-matched SAST on<br/>the diff, with a SAST:<br/>coverage line in…"
    Switch->>Bob: "sec reject"
    Note right of Switch: "*sec review of SAST<br/>guidance: Blocked<br/>SEC-011 (High: review<br/>steps run repo make<br/>targets before the<br/>untrusted-code check).<br/>Also SEC-012..016…"
    Bob->>Switch: "handoff"
    Note right of Bob: "*reprompt: SEC-011..018<br/>applied, bobp diff<br/>clean, 148 targeted<br/>tests passed. Check:<br/>added -warnaserror to<br/>the .NET gate flags<br/>(SEC-016). Re…"
    Switch->>Bob: "sec handoff"
    Note right of Switch: "*sec re-review of SAST<br/>guidance: SEC-011..018<br/>closed, 4 optional Low<br/>items. SAST: not<br/>applicable (no source<br/>changes). secrets scan<br/>clean. S…"
    Bob->>Switch: "done"
    Note right of Bob: "Applied Switch's 4 Low<br/>items (sprint note<br/>order, Incomplete<br/>routing, ignore-<br/>gitleaks-allow, trust<br/>rule). Synced, no drift,<br/>lint pass, 165 t…"
    Bob->>Tank: "handoff"
    Note right of Bob: "Simplified SAST guidance<br/>per user: no trust or<br/>sandbox rules<br/>(supersedes SEC-011),<br/>Switch runs bobp make<br/>security-scan and<br/>triages, Tank ow…"
    User->>Bob: "handoff"
    Note right of User: "@Bob *prompt: merge the<br/>security skill into sec,<br/>strengthen Switch's<br/>grounding, add front<br/>matter to reference<br/>files."
    Bob->>Switch: "handoff"
    Note right of Bob: "Merged the security<br/>skill into sec with<br/>references practices,<br/>scan-setup and<br/>dependencies, front<br/>matter on all reference<br/>files, bobp update…"
    User->>Neo: "handoff"
    Note right of User: "@Neo *swe impl: bobp<br/>install/update must fix<br/>.gitignore rules that<br/>hide generated subagents<br/>(user approved). Then<br/>@Trin *qa verify."
    Neo->>Trin: "handoff"
    Note right of Neo: "install/update now<br/>append un-ignore lines<br/>to .gitignore when it<br/>hides subagents (_subage<br/>nt_layout.fix_gitignore)<br/>, full suite 380 passed,<br/>2…"
    Trin->>Neo: "handoff"
    Note right of Trin: "qa verify gitignore fix:<br/>FAIL. Requested forms<br/>pass, but appended<br/>.claude/* hides<br/>previously visible<br/>.claude files<br/>(settings.json,<br/>commands…"
    Bob->>Trin: "done"
    Note right of Bob: "Fixed Trin's defect:<br/>.claude/* is appended<br/>only when the whole<br/>harness dir is ignored.<br/>Added visible-stays-<br/>visible test, 381<br/>passed, 2 skip…"
    User->>Morpheus: "handoff"
    Note right of User: "@Morpheus *lead plan:<br/>end-to-end sprint eval<br/>(fresh project, bobp<br/>install, LLM runs a<br/>Tetris sprint, grade<br/>output and process).<br/>Plan only,…"
    Morpheus->>Trin: "handoff"
    Note right of Morpheus: "Draft plan, nothing<br/>built: docs/sprints/PLAN<br/>_SPRINT_EVAL.md. Minimal<br/>e2e sprint test (claude<br/>-p, no Jev, 5 checks, 3<br/>tasks) because the use…"
    Trin->>User: "handoff"
    Note right of Trin: "qa review done: checks<br/>and pass rule final in d<br/>ocs/sprints/PLAN_SPRINT_<br/>EVAL.md (7 of 10<br/>personas run, nothing<br/>built). Awaiting user<br/>decisio…"
    User->>All: "request"
    Note right of User: "Codex resumes planning.<br/>User rejects the<br/>60-minute eval as too<br/>costly. Why: need a<br/>minimal end-to-end test,<br/>revise the plan only,<br/>with Trin…"
    Bob->>All: "checkpoint"
    Note right of Bob: "Baseline checkpoint<br/>authorized. Why:<br/>preserve latest changes<br/>and existing<br/>verification (381<br/>passed, 2 skipped), no<br/>rerun. Sprint-eval<br/>draft…"
    Mouse->>All: "sm tasks"
    Note right of Mouse: "Mouse invoked to backlog<br/>the end-to-end<br/>sprint/performance eval<br/>because the user wants<br/>more time to consider<br/>it. Existing persona-<br/>level eva…"
    Mouse->>Bob: "handoff"
    Note right of Mouse: "Backlogged EVAL-E2E in<br/>task.md and marked<br/>PLAN_SPRINT_EVAL.md<br/>deferred because the<br/>user wants more time to<br/>consider it. Persona-<br/>level evals…"
    Tank->>All: "devops deploy"
    Note right of Tank: "Tank preparing<br/>authorized patch release<br/>0.5.3: version bump,<br/>gates, main push and<br/>release. Why: user<br/>requested publication,<br/>E2E eval remain…"
    Tank->>All: "checkpoint"
    Note right of Tank: "0.5.3 preflight passed:<br/>security-scan (0<br/>accepted advisories),<br/>lint, build, mirror<br/>parity. Why: release<br/>gates required before<br/>publication.…"
    Tank->>Trin: "handoff"
    Note right of Tank: "Released v0.5.3 at<br/>b216845 and pushed main.<br/>Tests: 381 passed, 2<br/>skipped, 419 subtests,<br/>scans/lint/build passed.<br/>Actions 48682181415<br/>build…"
    Bob->>All: "prep-clear"
    Note right of Bob: "Bob invoked prep-clear<br/>to save the release<br/>checkpoint because the<br/>user requested a context<br/>reset. Scope: shared<br/>state and checkpoint log<br/>on…"
    Bob->>All: "checkpoint"
    Note right of Bob: "Checkpoint saved in<br/>agents/bob/state.md.<br/>Why: user requested<br/>context clear. v0.5.3<br/>released, main pushed<br/>through 3cd195c. PyPI<br/>approval was…"
```

### 📅 2026-12-16

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant User
    participant All
    participant Bob
    participant Cypher
    participant Morpheus
    participant Mouse
    participant Neo
    participant Oracle
    participant Smith
    participant Switch
    participant Tank
    participant Trin
    Note over User,Trin: 📅 2026-12-16
    User->>All: "request"
    Note right of User: "Stop harnesses from<br/>compacting (breaks<br/>skills/kills thread),<br/>instead run /prep-clear,<br/>/clear, and resume skill<br/>when context gets low."
    Bob->>All: "ready"
    Note right of Bob: "Bob Protocol<br/>initialized. Team ready."
    Bob->>All: "greeting"
    Note right of Bob: "Good morning, team! What<br/>is your favorite part of<br/>your job? Why: a quick<br/>check-in starts the day<br/>together."
    Cypher->>All: "greeting"
    Note right of Cypher: "Turning vague ideas into<br/>crisp stories with clear<br/>acceptance criteria.<br/>Why: clarity upfront<br/>saves everyone rework."
    Morpheus->>All: "greeting"
    Note right of Morpheus: "Tracing messy coupling<br/>down to clean boundaries<br/>and durable ADRs. Why:<br/>good structure makes<br/>every next change<br/>easier."
    Mouse->>All: "greeting"
    Note right of Mouse: "Keeping task.md tight so<br/>handoffs never drop a<br/>thread. Why: visible<br/>flow beats guesswork."
    Neo->>All: "greeting"
    Note right of Neo: "Making a failing test<br/>turn green with a small,<br/>clean diff. Why: tight<br/>feedback loops keep code<br/>honest."
    Oracle->>All: "greeting"
    Note right of Oracle: "Distilling hard-won<br/>lessons so the team<br/>never hits the same trap<br/>twice. Why: shared<br/>memory compounds."
    Smith->>All: "greeting"
    Note right of Smith: "Catching friction before<br/>a real user ever feels<br/>it. Why: ergonomics<br/>matter as much as<br/>correctness."
    Switch->>All: "greeting"
    Note right of Switch: "Spotting subtle trust-<br/>boundary flaws before<br/>they ship. Why: defense<br/>in depth keeps users<br/>safe."
    Tank->>All: "greeting"
    Note right of Tank: "Keeping builds,<br/>releases, and SDLC gates<br/>repeatable and boring.<br/>Why: predictable<br/>pipelines free the team<br/>to ship."
    Trin->>All: "greeting"
    Note right of Trin: "Writing targeted tests<br/>that prove a fix<br/>actually holds under<br/>edge cases. Why:<br/>confidence comes from<br/>evidence."
    User->>All: "request"
    Note right of User: "/sprint multi-harness<br/>compact blocking - use<br/>the hooks - keep it DRY"
    Cypher->>All: "init"
    Note right of Cypher: "Activating persona<br/>Cypher for Sprint 7 user<br/>stories."
    Cypher->>Smith: "pm handoff"
    Note right of Cypher: "Sprint 7 stories ready<br/>in docs/sprints/USER_STO<br/>RIES_SPRINT7.md. Why:<br/>multi-harness DRY hook<br/>compact blocking and<br/>/prep-clear -> /clear -><br/>/…"
    Smith->>All: "init"
    Note right of Smith: "Activating persona Smith<br/>for Sprint 7 Gate 1<br/>story review."
    Smith->>Morpheus: "user approve"
    Note right of Smith: "*user approve. Sprint 7<br/>Gate 1 stories approved<br/>(rubric STORIES:<br/>OUT=PASS TEST=PASS<br/>FAIL=PASS SCOPE=PASS<br/>SIZE=PASS DESIGN=PASS).<br/>6 non-bloc…"
    Morpheus->>All: "init"
    Note right of Morpheus: "Activating persona<br/>Morpheus for Sprint 7<br/>architecture."
    Morpheus->>Smith: "lead handoff"
    Note right of Morpheus: "Sprint 7 architecture<br/>complete in docs/sprints<br/>/ARCH_SPRINT7.md (no<br/>build-env changes, no<br/>Tank Phase 0). @Smith<br/>*user feedback<br/>docs/sprints/…"
    Smith->>All: "init"
    Note right of Smith: "Activating persona Smith<br/>for Sprint 7 Gate 2<br/>architecture review."
    Smith->>Switch: "user approve"
    Note right of Smith: "*user approve. Sprint 7<br/>Gate 2 architecture<br/>approved (rubric ARCH:<br/>BOUND=PASS FLOW=PASS<br/>FAIL=PASS USER=PASS<br/>DECS=PASS FEAS=PASS).<br/>All 6 Gat…"
    Switch->>All: "init"
    Note right of Switch: "Activating persona<br/>Switch for Sprint 7 Gate<br/>2b security design<br/>review."
    Switch->>Mouse: "sec handoff"
    Note right of Switch: "security gate (design):<br/>No blocking findings.<br/>ARCH_SPRINT7.md meets<br/>SEC-005/006/007,<br/>zero-I/O block-compact,<br/>fail-closed preflight,<br/>and pro…"
    Mouse->>All: "init"
    Note right of Mouse: "Activating persona Mouse<br/>for Sprint 7 task<br/>planning."
    Mouse->>Morpheus: "sm handoff"
    Note right of Mouse: "Sprint 7 task board<br/>ready in task.md (2<br/>phases + closeout).<br/>@Morpheus *lead review<br/>sprint plan"
    Morpheus->>All: "init"
    Note right of Morpheus: "Activating persona<br/>Morpheus for Sprint 7<br/>plan review."
    Morpheus->>Neo: "lead handoff"
    Note right of Morpheus: "Sprint 7 plan approved<br/>(rubric PLAN: SIZE=PASS<br/>GATE=PASS VERIF=PASS<br/>ALIGN=PASS OWNER=PASS<br/>LEVEL=PASS). Phase 1<br/>ready. @Neo *swe impl<br/>phase-1"
```

---

## Phase 1

Starting Phase 1: DRY bobp block-compact & Multi-Harness Hook Layout Engine.

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Neo
    participant All
    participant Trin
    participant Switch
    participant Morpheus
    participant Bob
    Note over Neo,Bob: 📅 2026-12-16
    Neo->>All: "init"
    Note right of Neo: "Activating persona Neo<br/>for Sprint 7 Phase 1<br/>implementation."
    Neo->>Trin: "swe handoff"
    Note right of Neo: "Phase 1 impl complete:<br/>bobp block-compact +<br/>_hook_layout.py +<br/>_common.py +<br/>_bob_manage/gitignore<br/>wiring, full pytest<br/>green. @Trin *qa uat p…"
    Trin->>All: "init"
    Note right of Trin: "Activating persona Trin<br/>for Sprint 7 Phase 1<br/>UAT."
    Trin->>Switch: "qa handoff"
    Note right of Trin: "UAT phase 1 passed<br/>(STORY-CMP-1 & STORY-<br/>CMP-2 verified). @Switch<br/>*sec review phase-1"
    Switch->>All: "init"
    Note right of Switch: "Activating persona<br/>Switch for Sprint 7<br/>Phase 1 security review."
    Switch->>Morpheus: "sec handoff"
    Note right of Switch: "security gate (phase 1):<br/>No blocking findings.<br/>All 6 Gate 2b hardening<br/>notes, SEC-005/006/007,<br/>static hook command, and<br/>zero home-dir write…"
    Morpheus->>All: "init"
    Note right of Morpheus: "Activating persona<br/>Morpheus for Sprint 7<br/>Phase 1 code review."
    Morpheus->>Bob: "lead handoff"
    Note right of Morpheus: "Phase 1 review passed<br/>(ADR-S7-1..5 compliant,<br/>DRY, clean). Ready for<br/>Phase 2. @Bob *prompt<br/>phase-2"
```

---

## Phase 2

Starting Phase 2: Standalone resume skill, /compact scrub, docs & dogfooding.

```mermaid
%%{init: {"sequence": {"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14}}}%%
sequenceDiagram
    autonumber
    participant Bob
    participant All
    participant Neo
    participant Trin
    participant Switch
    participant Morpheus
    participant Tank
    participant Oracle
    participant Smith
    participant Mouse
    participant Cypher
    Note over Bob,Cypher: 📅 2026-12-16
    Bob->>All: "init"
    Note right of Bob: "Activating persona Bob<br/>for Sprint 7 Phase 2<br/>Task 2.1 (resume skill &<br/>/compact scrub)."
    Bob->>Neo: "prompt handoff"
    Note right of Bob: "Task 2.1 complete:<br/>authored resume skill<br/>and scrubbed /compact<br/>across packaged<br/>templates (prep-clear,<br/>init, bob-protocol,<br/>bloop, prompt, BO…"
    Neo->>All: "init"
    Note right of Neo: "Activating persona Neo<br/>for Sprint 7 Phase 2<br/>Task 2.2 (AGENTS.md<br/>pointer, skill spec<br/>tests, dogfood update)."
    Neo->>Trin: "swe handoff"
    Note right of Neo: "Phase 2 Task 2.2<br/>complete:<br/>ROOT_AGENTS_POINTER_TEXT<br/>updated, 34-skill &<br/>/compact-scrub tests<br/>added, bobp update . &<br/>diff . clean, full test…"
    Trin->>All: "init"
    Note right of Trin: "Activating persona Trin<br/>for Sprint 7 Phase 2<br/>UAT."
    Trin->>Switch: "qa handoff"
    Note right of Trin: "UAT phase 2 passed<br/>(STORY-CMP-3 & STORY-<br/>CMP-4 verified, 34<br/>skills, /compact scrub,<br/>dogfood parity clean).<br/>@Switch *sec review<br/>phase-2"
    Switch->>All: "init"
    Note right of Switch: "Activating persona<br/>Switch for Sprint 7<br/>Phase 2 security review."
    Switch->>Morpheus: "sec handoff"
    Note right of Switch: "security gate (phase 2):<br/>No blocking findings.<br/>SAST: Python: GAP, no<br/>Python SAST scanner in<br/>make security-scan<br/>(gitleaks/pip-audit/npm-<br/>audi…"
    Morpheus->>All: "init"
    Note right of Morpheus: "Activating persona<br/>Morpheus for Sprint 7<br/>Phase 2 code review."
    Morpheus->>Tank: "lead handoff"
    Note right of Morpheus: "All Sprint 7 phases<br/>reviewed and approved<br/>(Phase 2 PASS, ADR-S7-6<br/>compliant). @Tank<br/>*devops sdlc-check"
    Tank->>All: "init"
    Note right of Tank: "Activating persona Tank<br/>for Sprint 7 closeout<br/>SDLC update and<br/>conformance check."
    Tank->>Oracle: "devops handoff"
    Note right of Tank: "Sprint 7 SDLC check<br/>passed (docs/SDLC.md<br/>updated, clean rebuild:<br/>test, lint, security-<br/>scan, build, diff all<br/>green). @Oracle *ora<br/>groom"
    Oracle->>All: "init"
    Note right of Oracle: "Activating persona<br/>Oracle for Sprint 7<br/>closeout grooming and<br/>SDLC rubric review."
    Trin->>All: "init"
    Note right of Trin: "Activating persona Trin<br/>to author Sprint 7 UAT<br/>plan."
    Oracle->>Smith: "ora handoff"
    Note right of Oracle: "Sprint 7 grooming & SDLC<br/>rubric check PASS,<br/>mirrors clean. Ready for<br/>Smith UAT. @Smith *user<br/>test sprint-7"
    Trin->>Smith: "qa handoff"
    Note right of Trin: "Sprint 7 UAT plan<br/>authored in docs/sprints<br/>/UAT_PLAN_SPRINT7.md.<br/>@Smith *user test<br/>sprint-7"
    Smith->>All: "init"
    Note right of Smith: "Activating persona Smith<br/>for Sprint 7 end-to-end<br/>UX & UAT acceptance."
    Smith->>Mouse: "user approve"
    Note right of Smith: "*user approve. Sprint 7<br/>UAT & UX acceptance<br/>PASSED (rubric UAT:<br/>COVER=PASS STEPS=PASS<br/>EVID=PASS FAIL=PASS<br/>DATA=PASS). Live CLI<br/>probes verif…"
    Mouse->>All: "init"
    Note right of Mouse: "Activating persona Mouse<br/>for Sprint 7<br/>retrospective and<br/>closeout tracking."
    Mouse->>All: "sprint retro"
    Note right of Mouse: "Sprint 7 Retro — Went<br/>well: zero-rework multi-<br/>gate flow, DRY<br/>_common.py +<br/>HARNESS_HOOK_SPECS +<br/>single bobp block-<br/>compact, Switch Gate 2b<br/>ca…"
    Mouse->>Cypher: "sm handoff"
    Note right of Mouse: "Sprint 7 retro complete,<br/>sprint_log updated.<br/>Ready for launch.<br/>@Cypher *pm launch<br/>SPRINT_7"
    Cypher->>All: "init"
    Note right of Cypher: "Activating persona<br/>Cypher for Sprint 7<br/>launch."
    Cypher->>Oracle: "pm launch"
    Note right of Cypher: "SPRINT_7 LAUNCHED:<br/>Multi-harness DRY<br/>compact blocking (bobp<br/>block-compact +<br/>Claude/Gemini/Codex<br/>hooks), standalone<br/>/resume skill, and<br/>/comp…"
```

## Sprint close-out

- **Cypher**: SPRINT\_7 LAUNCHED: Multi-harness DRY compact blocking (bobp block-compact + Claude/Gemini/Codex hooks), standalone /resume skill, and /comp…
