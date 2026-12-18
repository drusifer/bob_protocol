"""Cross-platform behaviour that used to break on Windows (and must keep working on Linux)."""

import errno
import io
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from bobp.tools import _common, _tools, block_compact, chat, doctor


class WriteTextSafelyTests(unittest.TestCase):
    def test_writes_lf_never_crlf(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "out.md"
            _common.write_text_safely(target, "one\ntwo\n")
            self.assertEqual(target.read_bytes(), b"one\ntwo\n")

    def test_explicit_newline_is_still_honoured(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "out.txt"
            _common.write_text_safely(target, "a\r\nb\r\n", newline="")
            self.assertEqual(target.read_bytes(), b"a\r\nb\r\n")

    def test_non_ascii_round_trips_as_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "out.md"
            _common.write_text_safely(target, "## \U0001f4c5 2026-04-12\n")
            self.assertEqual(target.read_text(encoding="utf-8"), "## \U0001f4c5 2026-04-12\n")


class OpenNofollowTests(unittest.TestCase):
    def test_refuses_a_symlink_with_eloop(self):
        with tempfile.TemporaryDirectory() as tmp:
            real, link = Path(tmp) / "real", Path(tmp) / "link"
            real.write_text("x", encoding="utf-8")
            try:
                os.symlink(real, link)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks not available")
            flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
            with self.assertRaises(OSError) as ctx:
                _common.open_nofollow(link, flags)
            self.assertEqual(ctx.exception.errno, errno.ELOOP)

    def test_opens_a_regular_file_and_reports_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            real = Path(tmp) / "real"
            real.write_text("x", encoding="utf-8")
            fd = _common.open_nofollow(real, os.O_RDONLY | getattr(os, "O_BINARY", 0))
            os.close(fd)
            with self.assertRaises(FileNotFoundError):
                _common.open_nofollow(Path(tmp) / "nope", os.O_RDONLY)

    def test_emulates_eloop_when_o_nofollow_is_absent(self):
        """Windows has no O_NOFOLLOW; the helper must still refuse a planted link."""
        with tempfile.TemporaryDirectory() as tmp:
            real, link = Path(tmp) / "real", Path(tmp) / "link"
            real.write_text("x", encoding="utf-8")
            try:
                os.symlink(real, link)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks not available")
            saved = getattr(os, "O_NOFOLLOW", None)
            if saved is not None:
                del os.O_NOFOLLOW
            try:
                with self.assertRaises(OSError) as ctx:
                    _common.open_nofollow(link, os.O_RDONLY)
                self.assertEqual(ctx.exception.errno, errno.ELOOP)
            finally:
                if saved is not None:
                    os.O_NOFOLLOW = saved


class ReplaceWithRetryTests(unittest.TestCase):
    def test_retries_a_transient_permission_error_on_windows(self):
        real_replace = os.replace
        calls = {"n": 0}

        def flaky(src, dst):
            calls["n"] += 1
            if calls["n"] < 3:
                raise PermissionError(13, "sharing violation")
            return real_replace(src, dst)

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(_common, "IS_WINDOWS", True), \
                mock.patch.object(_common.os, "replace", flaky), mock.patch.object(_common.time, "sleep"):
            src, dst = Path(tmp) / "a", Path(tmp) / "b"
            src.write_text("x", encoding="utf-8")
            _common.replace_with_retry(src, dst)
            self.assertTrue(dst.exists())
            self.assertEqual(calls["n"], 3)

    def test_posix_does_not_retry(self):
        with mock.patch.object(_common, "IS_WINDOWS", False), \
                mock.patch.object(_common.os, "replace", side_effect=PermissionError(13, "no")) as rep:
            with self.assertRaises(PermissionError):
                _common.replace_with_retry("a", "b")
            self.assertEqual(rep.call_count, 1)


class Utf8StreamTests(unittest.TestCase):
    def test_emoji_prints_on_a_cp1252_stream_after_ensure(self):
        raw = io.BytesIO()
        stream = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
        with self.assertRaises(UnicodeEncodeError):
            print("\U0001f4c5", file=stream, flush=True)
        stream = io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors="strict")
        with mock.patch.object(sys, "stdout", stream), mock.patch.object(sys, "stderr", stream):
            _common.ensure_utf8_streams()
            print("\U0001f4c5", flush=True)
        self.assertEqual(stream.buffer.getvalue().decode("utf-8").strip(), "\U0001f4c5")


class ChatConcurrencyTests(unittest.TestCase):
    def test_parallel_posts_all_land_exactly_once_with_lf_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "agents").mkdir()
            env = dict(os.environ, PYTHONUTF8="1", BOBP_NO_VERSION_CHECK="1")
            procs = [
                subprocess.Popen(
                    [sys.executable, "-m", "bobp.tools.chat", f"parallel post {i} \U0001f4c5",
                     "--persona", f"P{i}", "--cmd", "test"],
                    cwd=tmp, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                )
                for i in range(12)
            ]
            for proc in procs:
                _, err = proc.communicate(timeout=120)
                self.assertEqual(proc.returncode, 0, err.decode("utf-8", "replace"))
            data = (Path(tmp) / "agents" / "CHAT.md").read_bytes()
            self.assertNotIn(b"\r", data)
            text = data.decode("utf-8")
            for i in range(12):
                self.assertEqual(text.count(f"parallel post {i} "), 1, f"post {i}")
            self.assertFalse((Path(tmp) / "agents" / ".chat-inbox").exists())

    def test_windows_try_lock_maps_contention_only_and_propagates_einval(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "CHAT.md"
            target.write_text("", encoding="utf-8")
            fd = os.open(target, os.O_RDWR | getattr(os, "O_BINARY", 0))
            try:
                for contention_errno in (errno.EACCES, errno.EDEADLOCK):
                    fake_msvcrt = mock.Mock(
                        LK_NBLCK=2,
                        locking=mock.Mock(side_effect=OSError(contention_errno, "locked")),
                    )
                    with mock.patch.object(chat, "fcntl", None), \
                            mock.patch.object(chat, "msvcrt", fake_msvcrt):
                        with self.assertRaises(BlockingIOError):
                            chat._try_lock(fd)

                einval_msvcrt = mock.Mock(
                    LK_NBLCK=2,
                    locking=mock.Mock(side_effect=OSError(errno.EINVAL, "Invalid argument")),
                )
                with mock.patch.object(chat, "fcntl", None), \
                        mock.patch.object(chat, "msvcrt", einval_msvcrt):
                    with self.assertRaises(OSError) as ctx:
                        chat._try_lock(fd)
                    self.assertNotIsInstance(ctx.exception, BlockingIOError)
                    self.assertEqual(ctx.exception.errno, errno.EINVAL)
            finally:
                os.close(fd)

    def test_chat_main_exits_nonzero_on_windows_einval_lock_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "agents").mkdir()
            einval_msvcrt = mock.Mock(
                LK_NBLCK=2,
                locking=mock.Mock(side_effect=OSError(errno.EINVAL, "Invalid argument")),
            )
            out, err = io.StringIO(), io.StringIO()
            with mock.patch.object(chat, "fcntl", None), \
                    mock.patch.object(chat, "msvcrt", einval_msvcrt), \
                    mock.patch.object(chat, "find_project_root", return_value=root), \
                    mock.patch.object(sys, "argv", ["bobp chat", "hello", "--persona", "Neo"]), \
                    mock.patch.object(sys, "stdout", out), \
                    mock.patch.object(sys, "stderr", err):
                with self.assertRaises(SystemExit) as ctx:
                    chat.main()
            self.assertNotEqual(ctx.exception.code, 0)
            self.assertNotIn("Appended to", out.getvalue())
            self.assertIn("Error:", err.getvalue())


class BlockCompactStdinTests(unittest.TestCase):
    def test_unclosed_stdin_pipe_does_not_hang(self):
        proc = subprocess.Popen(
            [sys.executable, "-m", "bobp.cli", "block-compact", "--on-stop"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env=dict(os.environ, BOBP_NO_VERSION_CHECK="1"),
        )
        try:
            rc = proc.wait(timeout=20)  # stdin is never written to or closed
        finally:
            if proc.poll() is None:
                proc.kill()
            for pipe in (proc.stdin, proc.stdout, proc.stderr):
                pipe.close()
        self.assertEqual(rc, 0)


class DoctorTests(unittest.TestCase):
    @staticmethod
    def _abs(name: str) -> str:
        return str(Path(os.path.abspath(os.sep)) / "fakebin" / name)

    def test_check_tools_reports_found_and_missing(self):
        fake = {"git": self._abs("git"), "make": self._abs("make")}
        results = dict((t.key, p) for t, p in doctor.check_tools(which=lambda n: fake.get(n), search=False))
        self.assertEqual(results["git"], fake["git"])
        self.assertEqual(results["make"], fake["make"])
        self.assertIsNone(results["node"])

    def test_install_command_per_manager(self):
        fake = {
            "brew": self._abs("brew"),
            "choco": self._abs("choco"),
            "winget": self._abs("winget"),
        }
        which = fake.get
        self.assertEqual(
            doctor.install_command("git", "brew", which=which),
            [fake["brew"], "install", "git"],
        )
        self.assertEqual(
            doctor.install_command("make", "choco", which=which),
            [fake["choco"], "install", "-y", "make"],
        )
        winget_cmd = doctor.install_command("make", "winget", which=which)
        self.assertEqual(winget_cmd[0], fake["winget"])
        self.assertIn("ezwinports.make", winget_cmd)
        self.assertIsNone(doctor.install_command("git", None, which=which))
        # Relative manager binary must be refused (SEC-019).
        self.assertIsNone(doctor.install_command("git", "brew", which=lambda _n: "./brew"))

    def test_apt_command_is_noninteractive(self):
        fake = {"sudo": self._abs("sudo"), "apt-get": self._abs("apt-get")}
        with mock.patch.object(doctor, "_is_root", return_value=False):
            cmd = doctor.install_command("make", "apt", which=fake.get)
        self.assertEqual(cmd, [fake["sudo"], fake["apt-get"], "install", "-y", "make"])
        # Missing sudo when non-root fails closed.
        with mock.patch.object(doctor, "_is_root", return_value=False):
            self.assertIsNone(doctor.install_command("make", "apt", which={"apt-get": fake["apt-get"]}.get))

    def test_uv_falls_back_to_pip_where_no_package_exists(self):
        cmd = doctor.install_command("uv", "apt", which=lambda _n: None)
        self.assertEqual(cmd[0], sys.executable)
        self.assertEqual(cmd[1:4], ["-m", "pip", "install"])
        self.assertEqual(cmd[-1], "uv")

    def test_uv_prefers_pipx_when_present(self):
        pipx = self._abs("pipx")
        cmd = doctor.install_command("uv", "apt", which=lambda n: pipx if n == "pipx" else None)
        self.assertEqual(cmd, [pipx, "install", "uv"])

    def test_doctor_install_runs_absolute_argv0_and_shows_it_in_prompt(self):
        abs_winget = r"C:\Users\demo\AppData\Local\Microsoft\WindowsApps\winget.exe"
        prompts = []

        def fake_input(prompt):
            prompts.append(prompt)
            return "y"

        with mock.patch.object(doctor, "detect_manager", return_value="winget"), \
                mock.patch.object(doctor, "check_tools", return_value=[(doctor.TOOLS[0], None)]), \
                mock.patch.object(doctor, "shadowed_find", return_value=None), \
                mock.patch.object(_tools, "safe_which", side_effect=lambda n: abs_winget if n == "winget" else None), \
                mock.patch.object(sys, "argv", ["doctor", "--install"]), \
                mock.patch("builtins.input", side_effect=fake_input), \
                mock.patch.object(doctor.subprocess, "run") as run_mock, \
                mock.patch("builtins.print"):
            with self.assertRaises(SystemExit):
                doctor.main()
        self.assertEqual(len(prompts), 1)
        self.assertIn(abs_winget, prompts[0])
        self.assertEqual(run_mock.call_count, 1)
        called_cmd = run_mock.call_args[0][0]
        self.assertTrue(os.path.isabs(called_cmd[0]))
        self.assertEqual(called_cmd[0], abs_winget)

    def test_doctor_save_prints_entries_and_confirms_unless_yes(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config.yaml"
            abs_git = str((Path(tmp) / "git.exe").resolve())
            results = [(doctor.TOOLS[2], abs_git)]  # git
            saved_env = os.environ.get("BOBP_CONFIG")
            os.environ["BOBP_CONFIG"] = str(cfg)
            try:
                # 1. Declining confirmation aborts without writing config.
                out = io.StringIO()
                with mock.patch.object(doctor, "detect_manager", return_value=None), \
                        mock.patch.object(doctor, "check_tools", return_value=results), \
                        mock.patch.object(doctor, "shadowed_find", return_value=None), \
                        mock.patch.object(sys, "argv", ["doctor", "--save"]), \
                        mock.patch("builtins.input", return_value="n"), \
                        mock.patch.object(sys, "stdout", out):
                    doctor.main()
                self.assertIn(f"git -> {abs_git}", out.getvalue())
                self.assertFalse(cfg.exists())

                # 2. EOF also aborts without writing config.
                with mock.patch.object(doctor, "detect_manager", return_value=None), \
                        mock.patch.object(doctor, "check_tools", return_value=results), \
                        mock.patch.object(doctor, "shadowed_find", return_value=None), \
                        mock.patch.object(sys, "argv", ["doctor", "--save"]), \
                        mock.patch("builtins.input", side_effect=EOFError), \
                        mock.patch("builtins.print"):
                    doctor.main()
                self.assertFalse(cfg.exists())

                # 3. --yes skips prompt and writes config.
                with mock.patch.object(doctor, "detect_manager", return_value=None), \
                        mock.patch.object(doctor, "check_tools", return_value=results), \
                        mock.patch.object(doctor, "shadowed_find", return_value=None), \
                        mock.patch.object(sys, "argv", ["doctor", "--save", "--yes"]), \
                        mock.patch("builtins.input", side_effect=AssertionError("should not prompt")), \
                        mock.patch("builtins.print"):
                    doctor.main()
                self.assertTrue(cfg.is_file())
                self.assertEqual(_tools.load_config(), {"git": abs_git})
            finally:
                if saved_env is None:
                    os.environ.pop("BOBP_CONFIG", None)
                else:
                    os.environ["BOBP_CONFIG"] = saved_env

    def test_missing_required_tool_makes_exit_code_one(self):
        with mock.patch.object(doctor, "check_tools",
                               return_value=[(doctor.TOOLS[0], None)]), \
                mock.patch.object(doctor, "detect_manager", return_value=None), \
                mock.patch.object(sys, "argv", ["doctor"]):
            with self.assertRaises(SystemExit) as ctx, mock.patch("builtins.print"):
                doctor.main()
            self.assertEqual(ctx.exception.code, 1)

    def test_system32_find_is_flagged_on_windows_only(self):
        with mock.patch.object(doctor, "IS_WINDOWS", True):
            self.assertTrue(doctor.shadowed_find(lambda _n: r"C:\Windows\System32\find.exe"))
            self.assertIsNone(doctor.shadowed_find(lambda _n: r"C:\Program Files\Git\usr\bin\find.exe"))
        with mock.patch.object(doctor, "IS_WINDOWS", False):
            self.assertIsNone(doctor.shadowed_find(lambda _n: "/usr/bin/find"))


if __name__ == "__main__":
    unittest.main()
