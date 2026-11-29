# CHAT.md — Conversation Flow

Auto-generated from `agents/CHAT.md` by `bobp chat-diagram`. Do not edit by hand — regenerate with `bobp chat-diagram` (or it regenerates automatically on every `bobp chat`).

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
