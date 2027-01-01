---
name: phase-steps
description: Per-step commands, checklists and handoff posts for the sprint Phase Bloop (Steps 4, 5, 5a and 6). Use when running or reviewing a phase.
---

## Stage 2: Phase Bloop (step detail)

### Step 4 — Neo: Implementation
```
Neo *swe impl <phase N>
```
- TDD: write tests first, then implement
- Keep implementation scoped to this phase only

**Handoff:**
```bash
bobp chat "Phase N impl complete. @Trin *qa uat phase-N" --persona Neo --cmd "swe handoff" --to Trin
```

### Step 5 — Trin: UAT
```
Trin *qa uat <phase N>
```
- Run tests, verify all acceptance criteria for this phase using `agents/templates/_template_UAT_PLAN.md` (self-checked against the **UAT rubric**)
- Consult Oracle for expected behavior before asserting

**Handoff (pass):**
```bash
bobp chat "UAT phase N passed. @Switch *sec review phase-N" --persona Trin --cmd "qa handoff" --to Switch
```

**Handoff (fail):**
```bash
bobp chat "UAT phase N FAILED. @Neo *swe fix <issues>" --persona Trin --cmd "qa reject" --to Neo
```

### Step 5a — Switch: Security Implementation Review
```
Switch *sec review <phase N>
```
- Review the phase's diff (`git diff` for the phase) against the design gate's threat model and the area checklist in `agents/templates/_template_SECURITY_REVIEW.md`. Confirm the gitleaks setup first, as the Switch skill requires.
- Run `bobp make security-scan` and post the `SAST:` line.
- Switch fixes vulnerable dependencies itself (tests and scan must pass afterward) and proposes patches for application source for Neo to apply.
- **Depth scales with risk.** A phase with no security-relevant change gets a one-line quick pass that states what was checked. Never skip the post.
- Post the verdict line `security gate (phase N): No blocking findings`, `Blocked SEC-NNN`, or `Incomplete (<gap>)`, which does not clear the gate. Any open High or Critical finding blocks the phase until it is fixed or the user accepts the risk.

**Handoff (clear):**
```bash
bobp chat "Security gate phase N: No blocking findings. SAST: <ran; gaps>. @Morpheus *lead review phase-N" --persona Switch --cmd "sec handoff" --to Morpheus
```

**Handoff (blocked):**
```bash
bobp chat "Security gate phase N: Blocked SEC-NNN. SAST: <ran; gaps>. Proposed fix in finding. @Neo *swe fix SEC-NNN" --persona Switch --cmd "sec reject" --to Neo
```

After the fix, Trin re-runs UAT, then Switch re-reviews (Anti-Loop applies: two failed rounds → Oracle, then user).

**Handoff (incomplete):**
```bash
bobp chat "Security gate phase N: Incomplete. SAST: <ran; gaps>. Need: <approval or install>" --persona Switch --cmd "sec blocked" --to User
```

### Step 6 — Morpheus: Code Review
```
Morpheus *lead review <phase N>
```
- Review for architectural correctness, code quality, maintainability

**Handoff (pass — more phases):**
```bash
bobp chat "Phase N review passed. @Neo *swe impl phase-N+1" --persona Morpheus --cmd "lead handoff" --to Neo
```

**Handoff (pass — last phase):**
```bash
bobp chat "All phases reviewed. @Tank *devops sdlc-check" --persona Morpheus --cmd "lead handoff" --to Tank
```

**Handoff (fail):**
```bash
bobp chat "Phase N review FAILED. Issues: <issues>. @Neo *swe fix <issues>" --persona Morpheus --cmd "lead reject" --to Neo
```

**Fix loop rule:** If Neo fails to fix after one retry → Anti-Loop Protocol applies (Oracle consult + user escalation required).
