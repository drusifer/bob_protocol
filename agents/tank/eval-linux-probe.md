# EVAL-L Linux capability result — 2026-12-19

Verdict: **BLOCKED for the tested WSL Ubuntu Docker route**, not a correctness pass.

After consuming Neo's final SEC-025 evidence, Tank ran the single authorized corrected launch through `uv run bobp make probe-eval-linux`. The Sysnative launcher reached Docker and the cached Alpine container. BusyBox failed creating the user namespace with:

```
unshare: unshare(0x10000000): Operation not permitted
make: *** [Makefile:60: probe-eval-linux] Error 1
```

Make recorded exit 2 (outer bobp command returned 1). This is distinct from the initial System32 executable lookup failure, which never reached Docker. Evidence:

- `build/eval-linux/preflight-launch-failure.out`: original pre-Docker failure.
- `build/eval-linux/pre-corrected-probe-build.out`: preserved prior root output.
- `build/eval-linux/preflight-namespace-denied.out`: complete corrected command and namespace denial.

The container used cached image ID `sha256:b95359c2505145f16c6aa384f9cc74eeff78eb36d308ca4fd902eeeb0a0b161b`, no pulls, no mounts, network none, read-only root, all capabilities dropped, no-new-privileges, UID/GID 65534, 32 PIDs, 64 MiB memory and one CPU. It was disposable (`--rm`). No dependencies were installed and no candidate executed.

User namespace creation is a prerequisite for the configured unprivileged bubblewrap route. Installing Python/bubblewrap in this container would not resolve the observed denial. No security policy was weakened and no repeat or privileged fallback was attempted. The exact source of EPERM (kernel versus container security policy) was not distinguished; this result does not establish that every Linux environment is unsupported.

Known-good, known-bad, crash, timeout, containment and actual checker-identity checks against final SEC-025 code remain **unexecuted**. The probe establishes an environment blocker only; it does not establish an application defect or accept SEC-025. Independent EVAL-8/EVAL-9 review must retain this gap.

Tank updated SDLC and state; root Make slot released to conductor. No application edits, task-board edits, commits, pushes or releases. SDLC self-check TRUE/WHOLE/CLEAN/CLASS/CHECK/GAPS passes for this scoped observation; clean conformance remains EVAL-11.
