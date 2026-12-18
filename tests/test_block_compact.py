"""Tests for the `bobp block-compact` CLI subcommand (PreCompact/PreCompress + Stop hook)."""

import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from bobp import cli
from bobp.tools import _version_check


_REPO_ROOT = str(Path(__file__).resolve().parent.parent)


def _run_cli(
    *args: str,
    cwd: "Path | None" = None,
    env: "dict[str, str] | None" = None,
    stdin_data: "str | None" = None,
):
    merged_env = os.environ.copy()
    existing = merged_env.get("PYTHONPATH", "")
    merged_env["PYTHONPATH"] = _REPO_ROOT if not existing else f"{_REPO_ROOT}{os.pathsep}{existing}"
    if env:
        merged_env.update(env)
    return subprocess.run(
        [sys.executable, "-m", "bobp.cli", *args],
        cwd=cwd,
        env=merged_env,
        input=stdin_data,
        capture_output=True,
        text=True,
        timeout=10,
    )


class TestBlockCompact(unittest.TestCase):
    def _tmp_dir(self, name: str) -> Path:
        base = Path("build/pytest/block_compact").resolve() / name
        if base.exists():
            shutil.rmtree(base)
        base.mkdir(parents=True)
        return base

    def test_registered_in_subcommands_and_version_check_skip(self) -> None:
        self.assertIn("block-compact", cli.SUBCOMMANDS)
        self.assertEqual(cli.SUBCOMMANDS["block-compact"], "bobp.tools.block_compact")
        self.assertIn("block-compact", _version_check.SKIP_SUBCOMMANDS)

    def test_discoverable_in_bobp_help(self) -> None:
        r = _run_cli("--help")
        self.assertEqual(r.returncode, 0)
        self.assertIn("block-compact", r.stdout)

    def test_help_exits_0_and_documents_exit_codes_and_on_stop(self) -> None:
        for flag in ("-h", "--help"):
            r = _run_cli("block-compact", flag)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stderr, "")
            self.assertIn("bobp block-compact", r.stdout)
            self.assertIn("--on-stop", r.stdout)
            self.assertIn("0", r.stdout)
            self.assertIn("2", r.stdout)
            self.assertIn("/pack", r.stdout)
            self.assertIn("/unpack", r.stdout)
            self.assertNotIn("/prep-clear", r.stdout)
            self.assertNotIn("/resume", r.stdout)

    def test_normal_invocation_exits_2_empty_stdout_action_first_stderr(self) -> None:
        r = _run_cli("block-compact")
        self.assertEqual(r.returncode, 2)
        self.assertEqual(r.stdout, "")
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("Compaction is disabled by Bob Protocol", r.stderr)
        self.assertIn("/pack", r.stderr)
        self.assertIn("/clear", r.stderr)
        self.assertIn("/unpack", r.stderr)
        self.assertIn("*unpack", r.stderr)
        self.assertNotIn("/prep-clear", r.stderr)
        self.assertNotIn("/resume", r.stderr)

    def test_unknown_flag_exits_2_concise_stderr_no_traceback(self) -> None:
        r = _run_cli("block-compact", "--bogus-flag")
        self.assertEqual(r.returncode, 2)
        self.assertEqual(r.stdout, "")
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("--bogus-flag", r.stderr)

    def test_hostile_stdin_untouched_and_unclosed_pipe_does_not_hang(self) -> None:
        state_dir = self._tmp_dir("hostile_stdin") / "state"
        env = {"BOBP_COMPACT_STATE_DIR": str(state_dir)}

        # Large/malformed JSON on stdin must not be echoed, write markers, or cause delay.
        hostile_payload = '{"evil": "' + ("\x1b[31m" * 5000) + '", bad json'
        r = _run_cli("block-compact", env=env, stdin_data=hostile_payload)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(r.stdout, "")
        self.assertNotIn("\x1b", r.stderr)
        self.assertNotIn("evil", r.stderr)
        self.assertFalse(state_dir.exists())

        r_stop = _run_cli("block-compact", "--on-stop", env=env, stdin_data=hostile_payload)
        self.assertEqual(r_stop.returncode, 0)
        self.assertEqual(r_stop.stdout, "")
        self.assertEqual(r_stop.stderr, "")

        # Unclosed stdin pipe must never hang (for both default and --on-stop modes).
        for extra_args, expected_rc in [((), 2), (("--on-stop",), 0)]:
            r_fd, w_fd = os.pipe()
            try:
                proc = subprocess.Popen(
                    [sys.executable, "-m", "bobp.cli", "block-compact", *extra_args],
                    stdin=r_fd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                os.close(r_fd)
                r_fd = -1
                stdout, stderr = proc.communicate(timeout=5)
                self.assertEqual(proc.returncode, expected_rc)
                self.assertEqual(stdout, "")
                if expected_rc == 2:
                    self.assertIn("Compaction is disabled by Bob Protocol", stderr)
                else:
                    self.assertEqual(stderr, "")
            finally:
                if r_fd != -1:
                    os.close(r_fd)
                os.close(w_fd)

    def test_skips_version_check_even_with_outdated_or_hostile_inventory(self) -> None:
        proj = self._tmp_dir("version_check_skip")
        agents_dir = proj / "agents"
        agents_dir.mkdir()
        # Outdated version stamp would normally trigger a stderr notice.
        (agents_dir / ".bobp-inventory").write_text("version: 0.0.1\n", encoding="utf-8", newline="\n")

        env = os.environ.copy()
        env.pop("BOBP_NO_VERSION_CHECK", None)
        r = _run_cli("block-compact", cwd=proj, env=env)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(r.stdout, "")
        self.assertNotIn("bobp update", r.stderr)
        self.assertNotIn("0.0.1", r.stderr)

        # Hostile FIFO at agents/.bobp-inventory must not hang or pollute stderr.
        inv = agents_dir / ".bobp-inventory"
        inv.unlink()
        if hasattr(os, "mkfifo"):
            os.mkfifo(inv)
            r_fifo = _run_cli("block-compact", cwd=proj, env=env)
            self.assertEqual(r_fifo.returncode, 2)
            self.assertEqual(r_fifo.stdout, "")
            self.assertIn("Compaction is disabled by Bob Protocol", r_fifo.stderr)

    def test_zero_filesystem_writes_in_cwd(self) -> None:
        proj = self._tmp_dir("zero_cwd_writes")
        state_dir = self._tmp_dir("zero_cwd_writes_state") / "state"
        before = list(proj.rglob("*"))
        r = _run_cli(
            "block-compact",
            cwd=proj,
            env={"BOBP_COMPACT_STATE_DIR": str(state_dir)},
            stdin_data=json.dumps({"session_id": "sess-cwd-test", "trigger": "auto"}),
        )
        self.assertEqual(r.returncode, 2)
        after = list(proj.rglob("*"))
        self.assertEqual(before, after)

    def test_direct_main_calls_sys_exit_2_and_never_reads_non_fd_stdin(self) -> None:
        from bobp.tools import block_compact

        class _BoomStdin:
            def read(self, *args, **kwargs):
                raise AssertionError("stdin must never be read")

            def readline(self, *args, **kwargs):
                raise AssertionError("stdin must never be read")

        out = io.StringIO()
        err = io.StringIO()
        with (
            patch.object(sys, "argv", ["block-compact"]),
            patch.object(sys, "stdin", _BoomStdin()),
            patch.object(sys, "stdout", out),
            patch.object(sys, "stderr", err),
            self.assertRaises(SystemExit) as cm,
        ):
            block_compact.main()
        self.assertEqual(cm.exception.code, 2)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("Compaction is disabled by Bob Protocol", err.getvalue())

    def test_auto_precompact_then_on_stop_blocks_once_and_never_loops(self) -> None:
        state_dir = self._tmp_dir("auto_stop_flow") / "state"
        env = {"BOBP_COMPACT_STATE_DIR": str(state_dir)}
        sid = "4cd9a214-d87c-4457-b820-96d72c11500c"

        # 1. PreCompact:auto blocks (exit 2) and records pending marker for session_id.
        r_pre = _run_cli(
            "block-compact",
            env=env,
            stdin_data=json.dumps({"session_id": sid, "trigger": "auto"}),
        )
        self.assertEqual(r_pre.returncode, 2)
        self.assertEqual(r_pre.stdout, "")
        self.assertIn("Compaction is disabled by Bob Protocol", r_pre.stderr)
        self.assertTrue((state_dir / f"{sid}.pending").is_file())

        # 2. First --on-stop consumes marker and emits JSON block decision.
        r_stop1 = _run_cli(
            "block-compact",
            "--on-stop",
            env=env,
            stdin_data=json.dumps({"session_id": sid, "stop_hook_active": False}),
        )
        self.assertEqual(r_stop1.returncode, 0)
        self.assertEqual(r_stop1.stderr, "")
        payload = json.loads(r_stop1.stdout)
        self.assertEqual(payload["decision"], "block")
        self.assertIn("/pack", payload["reason"])
        self.assertIn("/clear", payload["reason"])
        self.assertIn("/unpack", payload["reason"])
        self.assertNotIn("/prep-clear", payload["reason"])
        self.assertNotIn("/resume", payload["reason"])
        self.assertFalse((state_dir / f"{sid}.pending").exists())

        # 3. Second --on-stop (even with stop_hook_active=False) is a silent no-op (one-shot).
        r_stop2 = _run_cli(
            "block-compact",
            "--on-stop",
            env=env,
            stdin_data=json.dumps({"session_id": sid, "stop_hook_active": False}),
        )
        self.assertEqual(r_stop2.returncode, 0)
        self.assertEqual(r_stop2.stdout, "")
        self.assertEqual(r_stop2.stderr, "")

    def test_on_stop_respects_stop_hook_active_and_cleans_stale_marker(self) -> None:
        state_dir = self._tmp_dir("stop_hook_active") / "state"
        env = {"BOBP_COMPACT_STATE_DIR": str(state_dir)}
        sid = "sess-active-1"

        # PreCompact:auto sets marker (e.g., fired again while /pack was running).
        r_pre = _run_cli(
            "block-compact",
            env=env,
            stdin_data=json.dumps({"session_id": sid, "trigger": "auto"}),
        )
        self.assertEqual(r_pre.returncode, 2)
        self.assertTrue((state_dir / f"{sid}.pending").is_file())

        # --on-stop with stop_hook_active=True must exit 0 silently AND clean up the marker.
        r_stop = _run_cli(
            "block-compact",
            "--on-stop",
            env=env,
            stdin_data=json.dumps({"session_id": sid, "stop_hook_active": True}),
        )
        self.assertEqual(r_stop.returncode, 0)
        self.assertEqual(r_stop.stdout, "")
        self.assertEqual(r_stop.stderr, "")
        self.assertFalse((state_dir / f"{sid}.pending").exists())

    def test_manual_precompact_does_not_arm_stop_hook(self) -> None:
        state_dir = self._tmp_dir("manual_no_marker") / "state"
        env = {"BOBP_COMPACT_STATE_DIR": str(state_dir)}
        sid = "sess-manual-1"

        r_pre = _run_cli(
            "block-compact",
            env=env,
            stdin_data=json.dumps({"session_id": sid, "trigger": "manual"}),
        )
        self.assertEqual(r_pre.returncode, 2)
        self.assertFalse(state_dir.exists())

        r_stop = _run_cli(
            "block-compact",
            "--on-stop",
            env=env,
            stdin_data=json.dumps({"session_id": sid, "stop_hook_active": False}),
        )
        self.assertEqual(r_stop.returncode, 0)
        self.assertEqual(r_stop.stdout, "")

    def test_invalid_session_id_and_symlinked_state_fail_closed(self) -> None:
        base = self._tmp_dir("sec_fail_closed")
        state_dir = base / "state"
        env = {"BOBP_COMPACT_STATE_DIR": str(state_dir)}

        for bad_sid in ("../escape", "a/b", "..", ".", "", "x" * 129, "bad id", "a\x00b"):
            r = _run_cli(
                "block-compact",
                env=env,
                stdin_data=json.dumps({"session_id": bad_sid, "trigger": "auto"}),
            )
            self.assertEqual(r.returncode, 2)
            self.assertFalse(state_dir.exists(), f"Should not write for invalid sid {bad_sid!r}")

            rs = _run_cli(
                "block-compact",
                "--on-stop",
                env=env,
                stdin_data=json.dumps({"session_id": bad_sid, "stop_hook_active": False}),
            )
            self.assertEqual(rs.returncode, 0)
            self.assertEqual(rs.stdout, "")

        # Symlinked state dir must fail closed (no writes outside, exit codes preserved).
        outside = base / "outside"
        outside.mkdir()
        symlink_state = base / "symlink_state"
        symlink_state.symlink_to(outside)
        r_sym = _run_cli(
            "block-compact",
            env={"BOBP_COMPACT_STATE_DIR": str(symlink_state)},
            stdin_data=json.dumps({"session_id": "valid-sid", "trigger": "auto"}),
        )
        self.assertEqual(r_sym.returncode, 2)
        self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
