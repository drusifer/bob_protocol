# SEC-021: Windows `_try_lock` maps every `OSError` to "another leader holds the lock", which can silently strand chat messages

- **Severity:** Low — messages stay in `.chat-inbox` and are drained by the next successful poster, so loss needs a persistent lock failure (for example a file system that rejects byte-range locks past EOF).
- **Status:** Closed (Fixed 2026-12-18)
- **Verdict:** No blocking findings (re-verified 2026-12-18: `bobp/tools/chat.py:137-140` maps only `errno.EACCES` and `errno.EDEADLOCK` to `BlockingIOError` and re-raises all other `OSError`s; regression tests in `tests/test_windows_portability.py:146-195` confirm `EINVAL` propagates and `chat.main()` exits non-zero without printing `Appended to`)
- **Date / author:** 2026-12-18 / Switch
- **Affected:** `bobp/tools/chat.py:128-154` (`_try_lock`, `_unlock`), `:357-366` (`write_message`)
- **Class / reference:** CWE-391 (unchecked error condition); STRIDE: Repudiation (audit trail gap)

## Next Action

| Who | Does what | By / trigger |
|---|---|---|
| Neo | ~~In `_try_lock` convert only lock contention (`errno.EACCES`, `errno.EDEADLOCK`) into `BlockingIOError`; let other `OSError`s propagate so the post fails loudly, as POSIX `flock` does~~ Done (`bobp/tools/chat.py:137-140`) | Closed 2026-12-18 |
| Trin | ~~Test with `msvcrt.locking` patched to raise `OSError(errno.EINVAL)`: assert a non-zero exit, not `Appended to`~~ Verified (`tests/test_windows_portability.py:146-195`) | Closed 2026-12-18 |

## Evidence

- **Reproduce / detect:** `chat.py:_try_lock` wraps the whole `msvcrt.locking` call in `except OSError as exc: raise BlockingIOError(...)`. `write_message` treats `BlockingIOError` as "a leader will drain my `.msg`" and returns `"Appended to"` (exit 0).
- **Observed:** Parallel behaviour is correct on local NTFS: the 12-process test passed against the working tree (60 tests run, 8 skipped, 0 failed). `_unlock` also swallows its `OSError`; a failed unlock followed by the re-lock on the same handle would read as contention.
- **Confidence:** Medium. The failing file-system case was not reproduced.

## Impact and Reachability

Reachable only where `LK_NBLCK` fails for a reason other than contention. The result is a chat entry that is reported as posted but waits in the inbox, with no error shown.

## Recommendation

- **Fix:** `except OSError as exc: if exc.errno in (errno.EACCES, errno.EDEADLOCK): raise BlockingIOError(...) from exc; raise`.
- **Verify:** The new test; the existing `ChatConcurrencyTests` still pass.
- **Alternatives rejected:** None.

## Risk Acceptance

Not accepted
