# SEC-023: Linux/macOS `deps` runs the uv installer by `curl | sh` with no pinned digest

- **Severity:** Medium — any build on a machine without uv runs a remote shell script as the user. Its integrity rests only on HTTPS to astral.sh, and the archive hashes it checks come from that same script.
- **Status:** Fixed (dry-run verified 2026-12-18; live Linux execution pending)
- **Verdict:** No blocking findings (re-verified 2026-12-18: `Makefile:51,79-83` downloads `uv-installer.sh` 0.13.17 with `--proto '=https' --tlsv1.2` to `build/uv-installer.sh`, checks pinned `UV_INSTALLER_SHA256` with fail-closed `SHA256_CHECK`, sets `UV_NO_MODIFY_PATH=1 UV_DISABLE_UPDATE=1`, and groups POSIX `ENSURE` with `{ ...; }`; dry-run verified via `deps -n OS=Linux HOME=/home/test`; live Linux run still pending)
- **Date / author:** 2026-12-18 / Switch
- **Affected:** `Makefile:73` (`INSTALL_UV`, Linux/macOS branch), `Makefile:141` (`deps`), `docs/SDLC.md` §2
- **Class / reference:** CWE-494 (Download of Code Without Integrity Check); SLSA source/build integrity

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Tank | ~~Replace the pipe with a download, a pinned-SHA-256 check, then the run (patch below), and add `UV_DISABLE_UPDATE=1`~~ Done (`Makefile:51,79-83`, `docs/SDLC.md:34,51,137`); run once on a real Linux host to confirm live execution | Dry-run verified 2026-12-18; live Linux run pending |
| Trin | Optional: add a dry-run check that `deps` on Linux never pipes into a shell and fails when the digest does not match | Optional follow-up |
| Switch | Confirm live Linux execution output once Tank or the owner runs `deps` on a real Linux host | After live Linux run |

## Evidence

- **Reproduce / detect:** `Makefile:73`: `"$(CURL)" -LsSf https://astral.sh/uv/$(UV_VERSION)/install.sh | /usr/bin/env UV_INSTALL_DIR=... UV_NO_MODIFY_PATH=1 /bin/sh`.
- **Observed, from reading (not running) the 0.13.17 installer:**
  - `https://astral.sh/uv/0.13.17/install.sh` returns a 301 to `https://releases.astral.sh/github/uv/releases/download/0.13.17/uv-installer.sh`.
  - The script embeds a SHA-256 for each archive and checks it with `sha256sum`. If `sha256sum` is missing, it prints "skipping sha256 checksum verification" and installs anyway.
  - It honours `UV_DOWNLOAD_URL`, `INSTALLER_DOWNLOAD_URL` and `UV_INSTALLER_GITHUB_BASE_URL` from the environment, which `/usr/bin/env` passes through.
  - All its logic is inside functions with one call at the end, so a truncated download does not install anything.
  - Unless `UV_DISABLE_UPDATE=1` is set, it writes an updater receipt to `~/.config/uv`.
  - Neither our `curl` nor the script's own `curl -sSfL` sets `--proto '=https'` or `--tlsv1.2`.
- **Confidence:** High for the Makefile. Medium for the installer's behaviour (one reading of the live script; it has not been run here). Whether stock macOS has `sha256sum` is not verified; if it does not, the archive check is skipped there.

## Impact and Reachability

The path is reachable on any Linux or macOS build where `$(HOME)/.local/bin/uv` is missing. A compromise of the astral.sh host or its CDN runs arbitrary code as the developer. No pinned value in this repository would catch it, because the archive hashes travel inside the script being trusted. The Windows path is stronger: winget checks the installer against the `InstallerSha256` in the reviewed winget-pkgs manifest, which is a second party. Scope: developer workstations (dev and tooling), not the bobp runtime.

## Recommendation

- **Fix (smallest):** Pin the digest of the versioned installer, check it, then run it:

  ```make
  UV_INSTALLER_SHA256 ?= <sha256 of uv-installer.sh 0.13.17, recorded by Tank>
  INSTALL_UV = "$(CURL)" --proto '=https' --tlsv1.2 -LsSf -o build/uv-installer.sh https://releases.astral.sh/github/uv/releases/download/$(UV_VERSION)/uv-installer.sh \
    && echo "$(UV_INSTALLER_SHA256)  build/uv-installer.sh" | $(SHA256_CHECK) \
    && /usr/bin/env UV_INSTALL_DIR="$(UV_DIR)" UV_NO_MODIFY_PATH=1 UV_DISABLE_UPDATE=1 /bin/sh build/uv-installer.sh
  # SHA256_CHECK: `sha256sum -c -` on Linux, `shasum -a 256 -c -` on macOS; fail if neither exists.
  # UV_DIR = $(patsubst %/uv,%,$(UV))  (space-safe, unlike $(dir $(UV)); see review note 4)
  # build/ must exist first ($(call MKDIR_P,...) cannot be used: it needs uv). Use `mkdir -p build`
  # in this POSIX-only branch.
  ```

  This makes the repository the trust anchor. The script then checks the archive against hashes we have pinned indirectly. Bumping `UV_VERSION` means recording a new digest, the same discipline as a lockfile.
- **Stronger alternative:** Download `uv-<target>.tar.gz` for the detected target from the GitHub release, check a per-target pinned SHA-256, and extract `uv` into `$(UV_DIR)`. This avoids running any shell script but needs one hash per target (x86_64/aarch64, gnu/musl, darwin).
- **Verify:** On Linux with uv absent, `bobp make deps` installs 0.13.17. A tampered `build/uv-installer.sh` (wrong digest) makes `deps` fail before anything runs.
- **Alternatives rejected:** `pip install uv==...`: there is no Python before uv on a bare machine, and it has the unpinned-PyPI problem noted in the 2026-12-18 portability review (note 5). Distro packages: versions lag and they need sudo.

## Risk Acceptance

Not accepted.
