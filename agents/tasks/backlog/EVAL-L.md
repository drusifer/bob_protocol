- [ ] **EVAL-L:** Provision and test genuine Linux checker using existing WSL/Docker in a disposable project-local container/image. Use Make automation and coordinate any new target; pinned container-local Python/bubblewrap/tool provisioning is permitted, no host/global installs. Preserve evidence; candidate runtime has no credentials/network. Never use privileged containers or security-disabled fallback; if kernel prevents sandboxing, record exact blocker without weakening protections. Cover known-good/bad/crash/timeout and containment.
  Existing Ubuntu WSL has mounted workspace, Docker and Python, but no bubblewrap. Probe record: agents/tank/eval-linux-probe.md.
  (*Owner: Tank | Level: L3 | Trace: STORY-EVAL-2 AC1,3; STORY-EVAL-5 AC3,4; EVAL-ADR-5; SEC-025 | Verification: Make provisioning/test logs, actual Linux checker identity, candidate and containment results or exact sandbox blocker*)

```bobp-handoff
{"version": 2, "loop": "EVAL", "kind": "sprint", "step": "Phase 2 Linux capability validation",
 "output": "Genuine Linux checker and containment evidence or exact sandbox blocker",
 "next": "EVAL-8 independent QA then EVAL-9 security"}
```
