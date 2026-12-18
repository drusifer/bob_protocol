"""Shared pytest setup.

Several hostile-tree tests arm `signal.alarm` as a watchdog in case bobp blocks
on a planted FIFO. Windows has neither SIGALRM nor FIFOs, so nothing can hang
there: the watchdog becomes a no-op and the rest of each test still runs.
"""

import os
import signal
import sys

import pytest


@pytest.fixture(autouse=True)
def _isolated_bobp_config(tmp_path_factory, monkeypatch):
    """Never let a developer's real ~/.config/bobp or BOBP_* variables change test results."""
    monkeypatch.setenv("BOBP_CONFIG", str(tmp_path_factory.mktemp("bobpcfg") / "config.yaml"))
    for name in ("NODE", "NPM", "MAKE", "GIT", "PROMPTFOO", "UV"):
        monkeypatch.delenv(f"BOBP_{name}", raising=False)

if os.name == "nt":
    _real_signal = signal.signal

    signal.SIGALRM = getattr(signal, "SIGALRM", 14)
    signal.alarm = lambda seconds: 0

    def _signal(signum, handler):
        if signum == signal.SIGALRM:
            return signal.SIG_DFL
        return _real_signal(signum, handler)

    signal.signal = _signal

    def _no_fifo(*_args, **_kwargs):
        import unittest

        raise unittest.SkipTest("Windows has no FIFOs (os.mkfifo)")

    os.mkfifo = _no_fifo


def pytest_collection_modifyitems(config, items):
    """Skip tests that need POSIX-only primitives instead of failing on them."""
    if os.name != "nt" and sys.platform != "win32":
        return
    skip = pytest.mark.skip(reason="needs a POSIX-only primitive (mkfifo / umask / file modes)")
    for item in items:
        if any(tag in item.nodeid for tag in _POSIX_ONLY):
            item.add_marker(skip)


# Node-id fragments of tests that assert POSIX file modes/umask or create FIFOs.
_POSIX_ONLY = (
    "test_permissions.py",
    # NTFS forbids control characters (ESC, BEL) in file names, so the path cannot exist.
    "test_control_characters_in_project_names_never_reach_the_terminal",
    "test_control_characters_in_path_are_stripped",
    "test_makefile_bob_and_its_include_line_are_removed_and_mode_is_kept",
)
