# Security Review: Makefile `deps` bootstrap (uncommitted, bobp 0.6.0 working tree)

- **Verdict:** **PASS (No blocking findings)** — re-reviewed 2026-12-18. Tank resolved SEC-022 (blocking), SEC-023 (dry-run verified; live Linux run pending), and notes 1–5; Neo resolved note 9 (`tools/audit_gate.py` non-cwd `PATH`+`PATHEXT` resolution + `--npm`/`--uvx` overrides, 14 tests) and Tank reconciled the Makefile/SDLC docs. Full `uv run bobp make -vv security-scan` now passes with zero overrides (gitleaks, pip-audit, npm audit). Note 7 (implicit auto-install vs opt-out) remains open for the owner's policy decision; SEC-019/020/021 remain unchanged and open with Neo.
- **Date / reviewer:** 2026-12-18 / Switch
- **Target and version:** `git diff -w -- Makefile docs/SDLC.md` against HEAD `65816ba`. Focus: the `deps` target, `WINGET`/`CURL`/`INSTALL_*`/`ENSURE`/`REQUIRE`, UV origin handling, `--managed-python`, and SDLC §2/§3/§9/§10.
- **Assurance level:** L2 standard. The change downloads and runs installers implicitly as part of ordinary build targets.
- **Findings:** 2 filed (SEC-022 Closed, SEC-023 Fixed pending live Linux run); notes 1–5 & 9 resolved; notes 7 (user decision), 8 (pre-existing setuptools), and 10 (Linux `GITLEAKS` default + `core.hooksPath` unset on this Windows checkout) remain open/informational.
- **Related work:** SEC-019/020/021 (`reviews/2026-12-18-windows-linux-portability.md`), `agents/tank/state.md` (2026-12-18 bootstrap entry)

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Tank | ~~Fix SEC-022, SEC-023, and notes 1–5 & 9 docs~~ Done; confirm live `deps` run on a real Linux host and run `bobp make install-hooks` on this Windows checkout (`core.hooksPath` still unset) | Next Linux check / before commit |
| Neo | ~~Fix note 9 (`tools/audit_gate.py` non-cwd `PATH`+`PATHEXT` resolution)~~ Done (`tests/test_audit_gate.py`: 14 passed) | Closed 2026-12-18 |
| User | Decide whether install-on-build stays implicit or gets an opt-out, and whether agents may trigger first-time installs (note 7) | Before committing the deps pattern |
| Switch | ~~Re-review after Tank's fixes; re-run the scan with no overrides~~ Done 2026-12-18 (PASS); confirm live Linux `deps` output when available | Closed for Windows/dry-run |

## Scope and Threat Model

- **In scope:** `deps` and everything it calls, tool-path defaults, environment/command-line override behaviour, the bare-machine commands in SDLC §2. **Out of scope:** the `clean`/RM_RF and help/release rewrites already in this working tree (no security change beyond what the previous review noted), Python code.
- **Assets:** the developer account (code run by installers), integrity of the build toolchain (uv, gitleaks, Python), the secrets gate.
- **Trust boundaries:** publishers and hosts (astral.sh / releases.astral.sh / GitHub; the winget-pkgs community repository), the network (TLS), the user's environment and make command line (trusted, same user), other local users on a shared Windows host (untrusted, can create folders at the `C:\` root).
- **Threats:** tampered installer (supply chain), hijacked tool path (search-path or root-folder squatting), injection through make variables, a failed install going unnoticed, a disabled security gate.

## Method and Coverage

- Read the whole Makefile and SDLC diff by hand. Ran dry runs only: `uv run bobp make -vvv deps -n` (Windows) and `deps -n OS=Linux`. Read the live `uv-installer.sh` 0.13.17 without running it. Installed nothing.
- **Entry checks:** gitleaks present at `%LOCALAPPDATA%\Microsoft\WinGet\Links\gitleaks.exe`. `git config core.hooksPath` is still unset on this checkout, so the pre-commit hook is inactive. `agents/switch/accepted-risks.json` has `[]`, so there are no expiries to apply.
- **Security scan (`uv run bobp make -vv security-scan`):**
  - **As shipped: FAILED, exit 2,** at `security-scan-secrets` (`SyntaxError: unterminated string literal`, `Makefile:211`). Cause: SEC-022. This is a fail-closed gap, not a pass.
  - **Diagnostic re-run with only the broken existence check overridden** (`NEED_GITLEAKS=rem` on the command line; no suppression, no allowlist; gitleaks is known to exist):
    - gitleaks PASS (`162 commits scanned`, `no leaks found`).
    - pip-audit PASS (`audit gate passed at level 'high' (0 accepted advisories noted)`).
    - npm audit DID NOT RUN: `tools/audit_gate.py:111` calls bare `npm`, and `CreateProcess` raises `FileNotFoundError` because npm is `npm.cmd` (Node is installed at `C:\Program Files\nodejs`). The npm audit is a gap on Windows. This was carried over from the previous review (note 6) and is not caused by this diff; `audit_gate.py` has only line-ending changes.
- **SAST:** no scanner covers Makefile, cmd or sh. Reviewed by hand. No Python or Node changed.
- **Not covered:** a real bare-machine install on either OS, the Linux branch as executed, the behaviour of winget's first-run agreements.

## Area Checklist

| Area | What to check | Result |
|---|---|---|
| Input handling and injection | make variables in shell lines | Note 5 (environment-overridable versions and tools, interpolated unquoted; same-user trust) |
| Authentication and sessions | n/a | N/A |
| Authorization and access control | Elevation, writable paths | Note 1 (`--scope user` not explicit), note 3 (unset `LOCALAPPDATA` gives a squattable drive-root path) |
| Secrets and cryptography | Secrets, TLS | Pass: none in the diff. Note: curl has no `--proto '=https' --tlsv1.2` (SEC-023) |
| Data protection and privacy | n/a | N/A |
| Error handling and logging | Exit codes, fail closed | Note 6 (Windows install exit code; REQUIRE gate is sound). SEC-022 (fails closed, but the gate is broken) |
| Dependencies and supply chain | Pins, integrity | SEC-023 (Linux curl pipe to sh), note 2 (`ezwinports.make` unpinned), note 8 (unpinned setuptools in isolated build). Positive: winget hash check, `--managed-python` |
| Configuration, build, and CI | Makefile gates | SEC-022, notes 7, 9, 10 |
| Files, processes, and network | Absolute paths, outward actions | Note 3, note 4, note 7 |
| Business logic and abuse cases | n/a | N/A |

## Findings

| ID | Title | Severity | Status | Owner |
|---|---|---|---|---|
| SEC-022 | `#` in Makefile variable definitions truncates the gitleaks checks; the secrets gate fails on every OS and `deps` fails on Linux/macOS | Medium | Closed (Fixed 2026-12-18) | Tank |
| SEC-023 | Linux/macOS `deps` runs the uv installer by `curl \| sh` with no pinned digest | Medium | Fixed (dry-run verified; live Linux run pending) | Tank |

Files: `agents/switch/findings/2026-12-18-makefile-hash-comment-disables-secrets-gate.md`, `agents/switch/findings/2026-12-18-linux-uv-bootstrap-curl-sh-integrity.md`.

## Answers to the focus questions

**curl | sh of the uv installer.** The URL is versioned (`/uv/0.13.17/`), HTTPS, and 301-redirects to `releases.astral.sh`. The installer is truncation-safe (a single call at the end) and checks each archive's SHA-256. However, those hashes are embedded in the script, so nothing in this repository pins the trust: the HTTPS host is the only anchor. The check is skipped with a warning when `sha256sum` is missing. Download-URL environment overrides are passed through. A failed `curl` is masked by the pipeline status, but `REQUIRE` catches it, so it still fails closed. Recommendation (SEC-023): download to `build/`, check a pinned SHA-256 of the versioned installer (or of the per-target archive), add `--proto '=https' --tlsv1.2` and `UV_DISABLE_UPDATE=1`. This is weaker than the Windows path, where winget checks the reviewed manifest's `InstallerSha256`.

**winget.** `--exact --id`, `--source winget` and `--version` are the right pins: exact ID, the community source only, a fixed version, and the installer hash checked by winget. `astral-sh.uv` and `Gitleaks.Gitleaks` are the upstream projects' own IDs in winget-pkgs. Gaps: no explicit `--scope user` (note 1); the bare-machine `ezwinports.make` line has no `--source` or `--version` (note 2); `--accept-package-agreements --accept-source-agreements` accept licence and source terms for the user on every implicit install (note 2: acceptable once documented).

**Absolute-path resolution (relation to SEC-019).** Every tool is called by an absolute, non-cwd path, and winget too (`%LOCALAPPDATA%\Microsoft\WindowsApps\winget.exe`). That removes the cwd search-path attack at build time and is the pattern SEC-019 asks Neo to use for `doctor --install`. Caveats: the defaults come from `LOCALAPPDATA`/`HOME` and collapse to a drive-root path when those are unset (note 3). `WinGet\Links` and `WindowsApps` are writable by the user only, which is the same trust as the user, so that is not a boundary.

**Install-on-build as an implicit outward action.** Acceptable for a human owner who asked for it. Integrity is pinned on Windows; on Linux it is not yet (SEC-023). Two concerns go to the user (note 7). First, agents run `bobp make build/test/install/security-scan` routinely, so they can now trigger network installs into the home directory, which conflicts with PROJECT.md "Change nothing outside the project directory". Second, the install is silent (`@`). Recommend a visible "deps: installing uv 0.13.17 via ..." line and an opt-out (e.g. `BOBP_NO_INSTALL=1` makes `deps` only check, with `REQUIRE`).

**PATH/env injection through make variables.** UV is now command-line-only, which is a good fix for the `uv run` export problem. `WINGET`, `CURL`, `GIT`, `GITLEAKS`, `GH`, `UV_VERSION` and `GITLEAKS_VERSION` are still `?=`, so environment variables override them, and the versions go unquoted into cmd/sh lines. The environment is the user's own (no trust boundary crossed), so this is Info. The generic names (`CURL`, `GIT`, `GH`) could, however, pick up unrelated environment variables (note 5). `SHELL` is pinned with `:=`, and make never imports it from the environment.

**Windows exit codes.** Not trusting the `ENSURE` line's status and gating on `REQUIRE` is sound and fails closed for uv. `REQUIRE` checks only that the file exists, not its version or integrity; integrity comes from winget and the version is not re-checked (Info). gitleaks has no `REQUIRE` on purpose. After SEC-022 is fixed, a failed gitleaks install shows up as a fail-closed `NEED_GITLEAKS` at scan time, which is acceptable (note 6).

**SEC-019/020/021.** All unchanged and still **Open** with Neo. This diff touches no Python. It does not close, change or widen any of them. It does give Neo a reference pattern for SEC-019: an absolute package-manager path, with no cwd or PATH lookup.

## Notes (Low and Info)

1. Low: `WINGET_INSTALL` (`Makefile:59`) has no `--scope user`. uv and gitleaks are portable packages and default to user scope, but stating it explicitly guarantees no UAC elevation and the `WinGet\Links` location that `UV`/`GITLEAKS` depend on. Owner: Tank.
2. Low: the bare-machine `winget install --exact --id ezwinports.make` (SDLC §2, `Makefile` header) is unpinned: add `--source winget --version <x>`. Also state in §2 that `deps` accepts winget source and package agreements for the user. Owner: Tank.
3. Low: if `LOCALAPPDATA` is unset (some service or scheduled-task contexts), `WINGET`, `UV` and `GITLEAKS` become `/Microsoft/...`, which cmd resolves to `C:\Microsoft\...`. On a default install, Authenticated Users can create folders at the `C:\` root, so another local user could plant `uv.exe` there and every build would run it. On POSIX, an unset `HOME` gives `/.local/bin/uv`, which only root can write. Fix: `$(if $(LOCALAPPDATA),,$(error LOCALAPPDATA is not set))` in the Windows branch (and the same for `HOME`). Owner: Tank.
4. Info: `UV_INSTALL_DIR="$(dir $(UV))"` splits on spaces. In a dry run where `HOME` contained a space it produced `C:/ Files/Git/...`. It fails closed through `REQUIRE`. Use `$(patsubst %/uv,%,$(UV))`. Owner: Tank.
5. Info: tool and version variables can be overridden from the environment (`?=`) and are interpolated unquoted into shell lines. That is same-user trust, not a boundary. The generic names `CURL`/`GIT`/`GH` can collide with unrelated environment variables. Consider the command-line-only rule used for `UV`, or a `BOBP_` prefix. SDLC §3 (line 44, "or an environment variable") contradicts the UV row. Owner: Tank.
6. Info: Windows `ENSURE` exit status is ignored, and `REQUIRE` is the gate (sound). No version re-check after install. Owner: none (documented).
7. Low (policy, needs a user decision): install-on-build is implicit, silent, and writes outside the project (`%LOCALAPPDATA%`, `~/.local/bin`, and `~/.config/uv` per SEC-023). Suggest a visible log line, an opt-out, and a rule that agents ask before a first-time install. Owner: user, then Tank.
8. Low (pre-existing, documented in SDLC §9): the isolated `python -m build` fetches `setuptools>=77` from PyPI on every build, unpinned and without hashes. Consider `uv build` with a locked build environment, or `--no-isolation` with setuptools in the locked dev extra. Owner: Tank.
9. Medium (carried over from the previous review, note 6): `security-scan-npm` cannot run on Windows (`tools/audit_gate.py:111` calls bare `npm`). The new text at `Makefile:198` and `docs/SDLC.md:71` ("`tools/audit_gate.py` locates npm itself") is inaccurate. Owner: Tank (Neo, if the Python changes).
10. Low (carried over, note 7): Linux `GITLEAKS ?= /usr/local/bin/gitleaks` does not match where gitleaks is on the owner's Linux box (`~/.local/bin`). `.githooks/pre-commit` still finds gitleaks on PATH, and `core.hooksPath` is unset on this Windows checkout. Owner: Tank.

## Positive observations

- Absolute tool paths everywhere, including winget.
- `UV` cannot be redirected through the environment by `uv run`.
- `--managed-python` stops uv from picking up the system `Python315` from PATH or the registry. uv checks managed-Python downloads against hashes built into the uv binary, so Python's integrity chains to uv's.
- The winget pins are exact on ID, source and version.
- `UV_NO_MODIFY_PATH=1` prevents edits to shell profiles.
- No sudo, no elevation.
- `deps` is a no-op with no network access when the tools are present.
- Every failure path checked fails closed.
- The SDLC records honestly what has not been verified.

## Re-review (2026-12-18 — Tank SEC-022/023 & notes 1–5/9 + Neo `tools/audit_gate.py`)

- **Diffs inspected:** `Makefile`, `docs/SDLC.md`, `tools/audit_gate.py`, `tests/test_audit_gate.py`.
- **Entry checks:** gitleaks present at `%LOCALAPPDATA%\Microsoft\WinGet\Links\gitleaks.exe`; `git config --get core.hooksPath` is still unset on this Windows checkout (pre-commit hook inactive; run `uv run bobp make install-hooks`); `agents/switch/accepted-risks.json` is `[]` (no expiries).
- **Security scan (`uv run bobp make -vv security-scan`, NO overrides): PASS (exit 0):**
  - `security-scan-secrets` (gitleaks): PASS (`170 commits scanned`, `no leaks found`).
  - `security-scan-python` (pip-audit): PASS (`audit gate passed at level 'high' (0 accepted advisories noted)`).
  - `security-scan-npm` (npm audit): PASS (`audit gate passed at level 'high' (0 accepted advisories noted)`).
- **Dry runs:**
  - `uv run bobp make -vvv deps -n`: exit 0; emits `--scope user`, exact `--id`/`--version`/`--source winget` pins, and `REQUIRE` gate.
  - `uv run bobp make -vvv deps -n OS=Linux HOME=/home/test`: exit 0; emits grouped `{ ...; }` `ENSURE`, `mkdir -p build`, `--proto '=https' --tlsv1.2`, pinned `UV_INSTALLER_SHA256` (`36f357cce9558b7679f91d20c67afb0f8d48f5d782c377683ce72bf85f1142bc`), fail-closed `SHA256_CHECK` (`sha256sum`/`shasum`), `UV_INSTALL_DIR="/home/test/.local/bin"`, `UV_NO_MODIFY_PATH=1`, `UV_DISABLE_UPDATE=1`, and the complete `INSTALL_GITLEAKS` line ending in `>&2; }`.
- **Fix verification:**
  - **SEC-022 (Closed):** `#installing` removed from `Makefile:82` (`INSTALL_GITLEAKS`) and `Makefile:211` (`NEED_GITLEAKS`).
  - **SEC-023 (Fixed, dry-run verified; live Linux run pending):** `curl | sh` replaced with download + pinned SHA-256 verification + `UV_DISABLE_UPDATE=1` + grouped POSIX `ENSURE` (`Makefile:51,79-83`).
  - **Notes 1–5 (Resolved):** `--scope user` (`Makefile:64`), `ezwinports.make` pinned to `4.4.1` with `--source winget` and agreements documented (`Makefile:46`, `docs/SDLC.md:22,26`), `LOCALAPPDATA`/`HOME` parse-time error guards (`Makefile:55,72`, `docs/SDLC.md:44`), `patsubst %/uv,%,$(UV)` space-safe `UV_DIR` (`Makefile:79`), and reconciled SDLC §3 env-override / `UV` command-line-only wording (`Makefile:20-21`, `docs/SDLC.md:44,48`). Generic `?=` names remain Info/same-user trust.
  - **Note 9 (`tools/audit_gate.py` — Resolved):** `resolve_tool()` walks `PATH` (and Windows `PATHEXT`) skipping empty, `.`, relative, and resolved-cwd entries (SEC-019 safe), enforces absolute existing files on `--npm`/`--uvx`, sets `encoding="utf-8"` on `accepted-risks.json` and subprocess output, and fails closed with exit `2` on missing/unrunnable tools. `Makefile:206-208` and `docs/SDLC.md:71` accurately describe this. Info note: on Windows, `CreateProcess` runs `.cmd` shims (`npm.cmd`) via `cmd.exe`, so callers should never pass untrusted `--prefix` values (`Makefile:230` passes a static path).
  - **Still open / unchanged:** Note 7 (implicit auto-install vs opt-out — Owner: User), Note 8 (pre-existing unpinned `setuptools` in isolated build), Note 10 (Linux `GITLEAKS` default + `core.hooksPath` unset on this Windows checkout), and SEC-019/020/021 (`bobp/tools/_tools.py`, `bobp/tools/doctor.py`, `bobp/tools/chat.py` — unchanged, still Open with Neo).

SAST: Makefile/cmd/sh: GAP, no scanner in `make security-scan` (reviewed by hand); Python: GAP, no Python SAST scanner in `make security-scan` (`tools/audit_gate.py` & `tests/test_audit_gate.py` reviewed by hand; gitleaks/pip-audit/npm-audit all passed).

security gate (bootstrap deps + audit_gate): No blocking findings

Severity: Low | Verdict: No blocking findings | Owner: User (note 7) / Tank (live Linux deps & install-hooks)
