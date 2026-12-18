# SEC-022: `#` in Makefile variable definitions truncates the gitleaks checks (secrets gate and Linux `deps` broken)

- **Severity:** Medium — not exploitable (it fails closed), but this diff makes `security-scan-secrets` and `install-hooks` fail on every OS and breaks `deps` on Linux and macOS. The release secrets gate therefore cannot pass, which invites people to skip it.
- **Status:** Closed (Fixed 2026-12-18)
- **Verdict:** No blocking findings (re-verified 2026-12-18: `#installing` removed from `Makefile:82` and `Makefile:211`; `uv run bobp make -vv security-scan` exits `0` with no overrides and `deps -n OS=Linux HOME=/home/test` prints the full `INSTALL_GITLEAKS` line ending in `>&2; }`)
- **Date / author:** 2026-12-18 / Switch
- **Affected:** `Makefile:201` (`NEED_GITLEAKS`, used at `:206` `install-hooks` and `:211` `security-scan-secrets`), `Makefile:74` (Linux/macOS `INSTALL_GITLEAKS`, used by `deps` at `:143`)
- **Class / reference:** CWE-1164 / build-script defect that disables a security control (GNU make comment parsing)

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Tank | ~~Remove `#installing` from both URLs (or write `\#`), then run `uv run bobp make security-scan` and `uv run bobp make -n deps OS=Linux` and check the full lines are emitted~~ Done (`Makefile:82`, `Makefile:211`) | Closed 2026-12-18 |
| Trin | Optional: add a check that `make -n security-scan-secrets` and `make -n deps OS=Linux` print complete commands, with no unterminated quote | Optional follow-up |
| Switch | ~~Re-run `bobp make security-scan` and confirm gitleaks runs through the Makefile with no override~~ Verified 2026-12-18 (`170 commits scanned`, `no leaks found`, exit `0`) | Closed 2026-12-18 |

## Evidence

- **Reproduce / detect:** `uv run bobp make -vv security-scan` on Windows 11 gives exit 2: `SyntaxError: unterminated string literal` in the `$(PYX) -c "...https://github.com/gitleaks/gitleaks` one-liner, then `make: *** [Makefile:211: security-scan-secrets] Error 1`.
- `uv run bobp make -vvv deps -n OS=Linux` prints `test -x "/usr/local/bin/gitleaks" || echo "deps: gitleaks not found at /usr/local/bin/gitleaks; install it (https://github.com/gitleaks/gitleaks` and the line ends there, inside an open `"`.
- **Observed:** In a GNU make variable definition, an unescaped `#` starts a comment, so everything from `#installing` onward is dropped. The old Makefile put the same URL in recipe lines, where `#` is passed to the shell unchanged, so the move into variables caused this. `/bin/sh` parses the whole line before it runs anything, so the Linux `deps` line is a syntax error even when gitleaks is present. Every target that depends on `deps` (install, test, build, security-scan, ...) then fails on Linux and macOS. On Windows, `INSTALL_GITLEAKS` is a winget command with no `#`, so `deps` works there.
- **Confidence:** High for Windows `security-scan-secrets` (observed). High for the Linux `deps` line: the truncated text was observed with `-n`; the sh parse error follows from it but was not executed on Linux.

## Impact and Reachability

Dev and tooling only; bobp's runtime is not affected. The secrets scan cannot run through `make` on any OS, and the Linux bare-machine bootstrap (the stated goal of the change) fails right away. Everything fails closed, so nothing insecure is let through. The risk is a broken gate that gets bypassed, for example by setting `NEED_GITLEAKS=` or by calling gitleaks by hand.

## Recommendation

- **Fix:** In `Makefile:74` and `Makefile:201`, change `https://github.com/gitleaks/gitleaks#installing` to `https://github.com/gitleaks/gitleaks` (simplest), or escape the hash as `\#installing`.
- **Verify:** `uv run bobp make security-scan` reaches `gitleaks detect` with no override. `uv run bobp make -vvv deps -n OS=Linux` prints the full echo line, ending in `>&2`.
- **Alternatives rejected:** Moving the check back into recipe lines works but undoes the cmd/sh-neutral design.

## Risk Acceptance

Not accepted.
