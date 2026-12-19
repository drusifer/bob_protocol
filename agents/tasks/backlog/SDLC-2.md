- [ ] **SDLC-2:** Change `bobp init` and `bobp handoff` to load the SDLC core plus the recipient role's docs/sdlc/<role>.md file. Behavior is unchanged for projects without docs/sdlc/.
  User approved (agents/CHAT.md 2026-12-19 12:28:08). Do not start. Depends on SDLC-1.
  (*Owner: Neo | Level: L2 | Trace: user request 2026-12-19; SDLC-1 | Verification: `uv run bobp make test-q ARGS="-k 'init or handoff'"` covering a project with a role file, a role without one, and no docs/sdlc/*)
