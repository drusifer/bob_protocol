# EVAL-L: Native Linux Runtime & Capability Validation on `darius`

- **Date:** 2026-12-19
- **Owner:** Tank (`*devops`)
- **Task:** `EVAL-L` (Offline `$0` scope only; no global installs; no sandbox weakening; no pytest execution)
- **Status:** **BLOCKED** — Host Linux namespace capability is **VERIFIED LIVE**, but `EVAL-L` cannot hand off a passing runtime to `EVAL-8` yet due to **three concrete blockers** discovered on genuine Linux:
  1. **Provisioning timeout (`tools/eval_runtime.py`, 2 attempts -> Anti-Loop Hard Stop):** `uv run bobp make install-evals-local` hit `subprocess.TimeoutExpired` after 900s twice on `/dev/mmcblk0p2` SD storage (433/650 tarballs cached in `build/eval-runtime/npm-cache`; `build/eval-runtime/node_modules/.bin/promptfoo` absent; `verify-evals-local` not run).
  2. **Checker `preflight()` failure (`bobp/tools/persona_eval_correctness.py` `RLIMIT_NPROC=32`):** `RLIMIT_NPROC` is enforced per real UID across all host threads (`drusifer` UID 1000 has 150 threads / 31 processes), so `preexec_fn=_limits` causes `bwrap` `clone()` to fail with `Resource temporarily unavailable` (`EAGAIN`) before the sandbox starts. All other 5 rlimits pass individually and combined.
  3. **Checker `runtime_identity()` failure (`bobp/tools/persona_eval_correctness.py` Debian `usrmerge` `/lib -> usr/lib`):** `--ro-bind /lib /lib` resolves to `/usr/lib` (`155,342` entries, exceeding the `100,000`-entry cap and mounting unrelated OS trees like `/usr/lib/node_modules` and `/usr/lib/firefox-esr`); `_mounted_identity()` fails closed after `64.13s` on root-only `0o100700` `/usr/lib/cups/backend/cups-brf`.

Historical Windows WSL/Docker probe evidence (`agents/tank/eval-linux-probe.md`) is preserved unchanged.

---

## 1. Host & Environment Facts

- **Hostname:** `darius`
- **Kernel (`uname -a`):** `Linux darius 6.12.62+rpt-rpi-2712 #1 SMP PREEMPT Debian 1:6.12.62-1+rpt1~bookworm (2026-01-19) aarch64 GNU/Linux`
- **Userland (`/etc/os-release`):** `Debian GNU/Linux 13 (trixie)`, `DEBIAN_VERSION_FULL=13.8` (note: userland is Debian 13.8 `trixie` on the Raspberry Pi bookworm-packaged kernel `6.12.62+rpt-rpi-2712`; `/lib` is a `usrmerge` symlink `lrwxrwxrwx /lib -> usr/lib`, `/lib64` does not exist)
- **Storage:** `/dev/mmcblk0p2` (235G total, 113G used, 112G available)
- **Git `HEAD`:** `864f811287f4f9be384a161837d5c04b6e8669e3`
- **Offline `$0` guard:** Confirmed `ANTHROPIC_API_KEY`, `TYPESAFE_API_KEY`, and all `BOBP_*` environment variables are unset.
- **No global installs performed:** Global `/usr/bin/promptfoo` (`0.125.1`) was strictly ignored and never used.

---

## 2. Verified Paths, Versions & SHA-256 Digests

| Role | Path | Resolved Path | Version | Size (bytes) | SHA-256 | Status |
|---|---|---|---|---:|---|---|
| Collector `uv` | `/home/drusifer/.local/bin/uv` | `/home/drusifer/.local/bin/uv` | `0.13.0 (aarch64-unknown-linux-gnu)` | — | — | Verified |
| Collector Python | `/home/drusifer/Projects/bob_protocol/.venv/bin/python` | `/home/drusifer/.local/share/uv/python/cpython-3.15.0-linux-aarch64-gnu/bin/python3.15` | `3.15.0` (Clang 22.1.3) | — | `91c4952e5d8ef3bfc7f9cd9a3e052e46d28c5d63e0a476146d4e09fc128c84ac` | Verified |
| `BOBP_NODE` | `/usr/bin/node` | `/usr/bin/node` | `v24.13.0` (`>=22.22.0`) | 118,351,752 | `a2085465bf4a45b1599902cafe2db010a47cd3f17e6335c04d8dede3ceae3806` | Verified |
| `EVAL_NPM_CLI` | `/usr/lib/node_modules/npm/bin/npm-cli.js` | `/usr/lib/node_modules/npm/bin/npm-cli.js` | `11.21.1` | 54 | `8e5f6f3429f8cdbe693cdc29904e9d5a7b127a494bd15c804bd54c7403bfcbe7` | Verified |
| `BOBP_PROMPTFOO` (target) | `/home/drusifer/Projects/bob_protocol/build/eval-runtime/node_modules/.bin/promptfoo` | *(absent)* | expected `0.126.0` | — | — | **NOT PROVISIONED** (timed out) |
| Global Promptfoo *(unused)* | `/usr/bin/promptfoo` | `/usr/lib/node_modules/promptfoo/dist/src/entrypoint.js` | `0.125.1` | 3,642 | `6f356e4648a7c8eec6b2021d4e5f7a7b498cc90b91fb149c55c1de0cfea2d15f` | Ignored (wrong pin) |
| Checker `bwrap` | `/usr/bin/bwrap` | `/usr/bin/bwrap` | `bubblewrap 0.12.0` | 133,432 | `b3b829e18a7d43ee589dc37e351cb9480ff7301b493d8227b8c754294638b976` | Verified |
| Checker Python | `/usr/bin/python3` | `/usr/bin/python3.13` | `Python 3.13.5` | 6,673,712 | `273cb29e073b748379ba546affa562283ed795f84ff230349e12ce610e60975c` | Verified |
| Packaged `package.json` | `bobp/tools/persona_eval_assets/package.json` | *(same)* | `promptfoo: 0.126.0` | 423 | `a0a071edd375023631be859ca91b97e0083b1cea69290322d013648916eb769d` | Verified |
| Packaged `package-lock.json` | `bobp/tools/persona_eval_assets/package-lock.json` | *(same)* | 650 resolved packages | 330,208 | `3a686354ff2dbb7768db4560f46e8e7d7ecea3af54e095049e7bf70ddef39538` | Verified |

### Intended Verified Runtime Environment (once `install-evals-local` + `verify-evals-local` succeed)

- `BOBP_NODE=/usr/bin/node` (**verified**)
- `BOBP_PROMPTFOO=/home/drusifer/Projects/bob_protocol/build/eval-runtime/node_modules/.bin/promptfoo` (**NOT YET PRESENT — blocked by provisioning timeout**)

---

## 3. Local Promptfoo `0.126.0` Provisioning Evidence (`build/eval-runtime/`)

### Attempt 1 — Cold cache (FAILED, exit 2, 15m47s)
- **Command:** `uv run bobp make install-evals-local "EVAL_NODE=/usr/bin/node" "EVAL_NPM_CLI=/usr/lib/node_modules/npm/bin/npm-cli.js"`
- **Outcome:** `subprocess.TimeoutExpired: Command '['/usr/bin/node', '/usr/lib/node_modules/npm/bin/npm-cli.js', 'ci', '--no-audit', '--no-fund']' timed out after 900 seconds` (`make: *** [Makefile:189: install-evals-local] Error 1`).
- **Evidence:** Preserved at `build/eval-linux/darius-install-evals-local-timeout.out`; npm debug log `build/eval-runtime/npm-cache/_logs/2026-12-19T22_36_13_946Z-debug-0.log` shows 454 HTTP 200 tarball fetches completed and 423 tarballs stored in `build/eval-runtime/npm-cache/_cacache/content-v2` (38M cache, 143M partial `node_modules`) before the hardcoded `timeout=900` in `tools/eval_runtime.py:52` fired.

### Attempt 2 — Warmed local cache (FAILED, exit 2, 15m30s)
- **Command:** `uv run bobp make install-evals-local "EVAL_NODE=/usr/bin/node" "EVAL_NPM_CLI=/usr/lib/node_modules/npm/bin/npm-cli.js"`
- **Outcome:** Same `TimeoutExpired` after 900 seconds. Preserved at `build/eval-linux/darius-install-evals-local-timeout-2.out`; npm debug log `build/eval-runtime/npm-cache/_logs/2026-12-19T22_52_54_551Z-debug-0.log`.
- **Root cause:** `build/eval-runtime/npm-cache` now holds 433/650 tarballs (out of 650 resolved lockfile packages), but `npm ci` wipes and re-extracts all packages onto SD storage (`/dev/mmcblk0p2`) while fetching remaining uncached tarballs (including heavy packages such as `@anthropic-ai/claude-agent-sdk-linux-arm64`, `@openai/codex-sdk`, `sharp`, `promptfoo`). During attempt 2, the read-only `uv run python` inspection also contended on the `uv` cache lock and SD I/O after 18:08.
- **`verify-evals-local`:** Not run because `build/eval-runtime/node_modules/.bin/promptfoo` does not exist (`local_promptfoo_exists: false`).
- **Anti-Loop Stop:** Per Bob Protocol Anti-Loop Guard, stopped after 2 failed attempts. No 3rd attempt will be made without Oracle consultation and explicit user/conductor direction.

---

## 4. Genuine Linux Namespace & Checker Provenance Evidence

### 4.1 Host Linux Namespace Capability — **PASS**

Using the exact `bobp.tools.persona_eval_correctness._runtime()` command (without `RLIMIT_NPROC=32`), `/usr/bin/bwrap 0.12.0` + `/usr/bin/python3.13 3.13.5` genuinely created unprivileged user, PID, mount, and network namespaces on `darius`:

- **Command vector (`pec._runtime()`):**
  ```text
  /usr/bin/bwrap --unshare-all --die-with-parent --new-session --clearenv --cap-drop ALL \
    --proc /proc --dev /dev --tmpfs /tmp \
    --ro-bind /usr/bin/python3.13 /python \
    --ro-bind /usr/lib/python3.13 /usr/lib/python3.13 \
    --ro-bind /lib /lib \
    --setenv PYTHONHOME /usr --setenv LANG C.UTF-8 --chdir /tmp \
    /python -I -S -c ...
  ```
- **Observed live isolation output (`rc=0`):**
  - `isolation-ready` probe: `rc=0`, stdout `'isolation-ready\n'`, stderr `''`
  - Namespace probe: `rc=0`, stdout:
    `{"pid": 2, "uid": 1000, "gid": 1000, "proc_pids": ["1", "2"], "net_devs": ["lo"], "udp_err": "OSError:101:Network is unreachable"}`
  - Same live namespace probe with minimal library mounts (`--ro-bind /usr/lib/python3.13 /usr/lib/python3.13 --ro-bind /usr/lib/aarch64-linux-gnu /usr/lib/aarch64-linux-gnu --ro-bind /lib/ld-linux-aarch64.so.1 /lib/ld-linux-aarch64.so.1`): `rc=0`, identical isolated PID/UID/network output.
- **Dynamic library dependencies (`ldd /usr/bin/python3.13`):**
  - `linux-vdso.so.1`
  - `libm.so.6 => /lib/aarch64-linux-gnu/libm.so.6`
  - `libz.so.1 => /lib/aarch64-linux-gnu/libz.so.1`
  - `libexpat.so.1 => /lib/aarch64-linux-gnu/libexpat.so.1`
  - `libc.so.6 => /lib/aarch64-linux-gnu/libc.so.6`
  - `/lib/ld-linux-aarch64.so.1`
- **Stdlib entry count:** `/usr/lib/python3.13` has `4,399` entries (well within the `100,000`-entry cap).

### 4.2 Product Adapter Provenance Inspection (`bobp.tools.persona_eval_correctness`) — **FAIL (2 Product Defects Exposed)**

Read-only Python invocation of `runtime_identity()`, `preflight()`, and `verify_live_runtime()` (evidence saved at `build/eval-linux/darius-checker-provenance.json` and `build/eval-linux/darius-rlimit-diag.json`):

1. **`runtime_identity()` -> `status: "unsupported"` (duration: `64.13s`):**
   - Exact output:
     ```json
     {
       "status": "unsupported",
       "adapter": "bubblewrap-interval-v1",
       "python": null,
       "bubblewrap": null,
       "mounts": null,
       "config": null,
       "reason": "cannot read regular file: /usr/lib/cups/backend/cups-brf"
     }
     ```
   - **Root cause:** On Debian 13 (`usrmerge`), `/lib` is a symlink to `usr/lib`. `persona_eval_correctness._runtime()` binds `--ro-bind /lib /lib`, and `runtime_identity()` calls `_mounted_identity(Path("/lib"))`, which walks `Path("/lib").resolve()` = `/usr/lib`:
     - `/usr/lib/cups/backend/cups-brf` has mode `0o100700` (root-only), causing `safe_read()` to fail closed after hashing ~64 seconds of system files.
     - Even without unreadable files, `/usr/lib` contains **155,342 entries**, exceeding `_mounted_identity()`'s `100,000`-entry hard limit (`ValueError("mounted runtime inventory limit")`).
     - Security & performance implication (for Switch & Morpheus): binding `--ro-bind /lib /lib` on any `usrmerge` Linux distro mounts the entire `/usr/lib` tree (including `/usr/lib/node_modules`, `/usr/lib/firefox-esr`, `/usr/lib/llvm-19`, `/usr/lib/git-core`, kernel modules, etc.) into the candidate sandbox, and hashing it repeatedly (`verify_runtime()` runs on every test case in `check_candidate()`) is untenable on Linux.
2. **`preflight()` -> `status: "unsupported"` (duration: `0.133s`):**
   - Exact output: `{"status": "unsupported", "adapter": "bubblewrap-interval-v1", "reason": "bubblewrap namespace/runtime preflight failed"}`
   - Exact `bwrap` stderr (captured directly): `bwrap: Creating new namespace failed: Resource temporarily unavailable` (`EAGAIN`).
   - **Root cause (proven by per-limit isolation in `build/eval-linux/darius-rlimit-diag.json`):**
     - Host user `drusifer` (UID `1000`) currently has **31 processes / 150 threads** running.
     - Linux enforces `RLIMIT_NPROC` against the total thread/task count of the real UID across the entire host, not per PID namespace.
     - Setting `RLIMIT_NPROC = (32, 32)` in `preexec_fn=_limits` before `bwrap` calls `clone(CLONE_NEWUSER|...)` causes `clone()` to fail immediately with `EAGAIN` whenever the host user has `>=32` threads.
     - Per-limit verification matrix:
       - `RLIMIT_CPU=2`: **PASS** (`rc=0`)
       - `RLIMIT_AS=256MiB`: **PASS** (`rc=0`)
       - `RLIMIT_FSIZE=65536`: **PASS** (`rc=0`)
       - `RLIMIT_NOFILE=32`: **PASS** (`rc=0`)
       - `RLIMIT_CORE=0`: **PASS** (`rc=0`)
       - All 5 combined (excluding `RLIMIT_NPROC`): **PASS** (`rc=0`)
       - `RLIMIT_NPROC=32` alone: **FAIL** (`rc=1`, `bwrap: Creating new namespace failed: Resource temporarily unavailable`)
3. **`verify_live_runtime()` -> `ValueError`:**
   - Failed closed as designed (`ValueError: live run requires complete available correctness runtime identity`).

---

## 5. Preserved Evidence Files

- `build/eval-linux/darius-install-evals-local-timeout.out` — Attempt 1 `bobp make install-evals-local` 900s timeout log
- `build/eval-linux/darius-install-evals-local-timeout-2.out` — Attempt 2 `bobp make install-evals-local` 900s timeout log
- `build/eval-runtime/npm-cache/_logs/2026-12-19T22_36_13_946Z-debug-0.log` & `2026-12-19T22_52_54_551Z-debug-0.log` — npm debug logs (433/650 tarballs cached)
- `build/eval-linux/darius-checker-provenance.json` — Full digests, collector vs checker provenance, `runtime_identity()`, `preflight()`, `verify_live_runtime()` results
- `build/eval-linux/darius-rlimit-diag.json` — Isolated per-rlimit proof for `RLIMIT_NPROC=32` vs host UID thread count (`150`) and `cups-brf` mode (`0o100700`)
- `agents/tank/eval-linux-probe.md` — Historical Windows WSL/Docker EPERM probe (preserved untouched)

---

## 6. Recommended Next Actions (Ownership Preserved)

1. **Application sandbox & provenance fix (`@Morpheus *lead` + `@Switch *sec` + `@Neo *swe`):**
   - **Minimal library mounts on `usrmerge` Linux:** Replace broad `--ro-bind /lib /lib` with explicit minimal read-only binds for `/usr/bin/python3`'s actual dynamic loader and needed shared libraries (e.g. resolved `ldd` files or explicit file binds) + `/usr/lib/python3.13`, so `runtime_identity()` hashes only the genuine Python checker runtime (seconds, deterministic, no `/usr/lib` root-only files or 155k-entry blowup, and tighter candidate sandbox containment).
   - **Process/fork limit without breaking host-UID `bwrap` `clone()`:** Rework `RLIMIT_NPROC=32` in `persona_eval_correctness._limits()` (for example, enforcing fork/process bounds via a mechanism that does not fail `bwrap` when the host user already has `>32` threads, or setting an appropriate non-breaking limit / seccomp / cgroup strategy reviewed by Switch and Morpheus). Do **not** weaken isolation without Switch sign-off.
2. **Local Promptfoo provisioning timeout (`@Oracle *ora ask` + User/Conductor approval -> `@Tank *devops`):**
   - Approve increasing or making configurable `tools/eval_runtime.py`'s `npm ci` timeout (currently hardcoded `900s`, e.g., `--timeout` or `2400s` for SD-card/ARM hosts, plus optional `npm_config_prefer_offline=true` / bounded socket concurrency) before running a 3rd `install-evals-local` attempt against the already-warmed `build/eval-runtime/npm-cache` (433 tarballs cached), followed by `verify-evals-local`.
3. **Downstream gates (`EVAL-8` Trin, `EVAL-9` Switch):**
   - Remain gated until `EVAL-L` completes with verified `BOBP_PROMPTFOO` (`0.126.0`) and green `persona_eval_correctness.runtime_identity()` + `preflight()`.
