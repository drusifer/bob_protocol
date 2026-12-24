"""Cross-platform behaviour that used to break on Windows (and must keep working on Linux)."""

import errno
import io
import json
import os
import queue
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from bobp.tools import _bob_manage, _common, _tools, block_compact, chat, doctor, make

REPO_ROOT = str(Path(__file__).resolve().parent.parent)


def _hermetic_env(**extra: str) -> dict[str, str]:
    env = dict(os.environ, **extra)
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = REPO_ROOT if not existing else f"{REPO_ROOT}{os.pathsep}{existing}"
    return env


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

    @unittest.skipIf(os.name == "nt", "POSIX mode bits only")
    def test_explicit_mode_sets_0600_under_permissive_umask(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "secret.yaml"
            old_umask = os.umask(0o002)
            try:
                _common.write_text_safely(target, "node: /usr/bin/node\n", mode=0o600)
            finally:
                os.umask(old_umask)
            self.assertEqual(stat.S_IMODE(os.stat(target).st_mode), 0o600)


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
            env = _hermetic_env(PYTHONUTF8="1", BOBP_NO_VERSION_CHECK="1")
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
            env=_hermetic_env(BOBP_NO_VERSION_CHECK="1"),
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
        with mock.patch.object(doctor.importlib.util, "find_spec", return_value=object()), \
                mock.patch.object(doctor, "_is_externally_managed", return_value=False):
            cmd = doctor.install_command("uv", "apt", which=lambda _n: None)
        self.assertEqual(cmd[0], sys.executable)
        self.assertEqual(cmd[1:4], ["-m", "pip", "install"])
        self.assertEqual(cmd[-1], "uv")

    def test_uv_pip_command_returns_none_when_pip_missing_or_externally_managed(self):
        with mock.patch.object(doctor.importlib.util, "find_spec", return_value=None):
            self.assertIsNone(doctor.install_command("uv", "apt", which=lambda _n: None))

        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "EXTERNALLY-MANAGED").write_text("managed\n", encoding="utf-8")
            with mock.patch.object(doctor.importlib.util, "find_spec", return_value=object()), \
                    mock.patch.object(doctor.sys, "prefix", "/usr"), \
                    mock.patch.object(doctor.sys, "base_prefix", "/usr", create=True), \
                    mock.patch.object(doctor.sysconfig, "get_path", return_value=tmp):
                self.assertIsNone(doctor.install_command("uv", "apt", which=lambda _n: None))

    def test_uv_uses_pacman_and_apk_packages(self):
        fake = {
            "sudo": self._abs("sudo"),
            "pacman": self._abs("pacman"),
            "apk": self._abs("apk"),
        }
        with mock.patch.object(doctor, "_is_root", return_value=False):
            self.assertEqual(
                doctor.install_command("uv", "pacman", which=fake.get),
                [fake["sudo"], fake["pacman"], "-S", "--noconfirm", "uv"],
            )
            self.assertEqual(
                doctor.install_command("uv", "apk", which=fake.get),
                [fake["sudo"], fake["apk"], "add", "uv"],
            )

    def test_format_cmd_quotes_spaces_with_shlex_on_posix(self):
        with mock.patch.object(doctor, "IS_WINDOWS", False):
            self.assertEqual(
                doctor._format_cmd(["/opt/my bin/python", "-m", "pip", "install", "uv"]),
                "'/opt/my bin/python' -m pip install uv",
            )

    def test_uv_prefers_pipx_when_present(self):
        pipx = self._abs("pipx")
        cmd = doctor.install_command("uv", "apt", which=lambda n: pipx if n == "pipx" else None)
        self.assertEqual(cmd, [pipx, "install", "uv"])

    def test_doctor_install_runs_absolute_argv0_and_shows_it_in_prompt(self):
        abs_winget = self._abs("winget.exe")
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
        root = Path(os.path.abspath(os.sep))
        sys32_find = str(root / "Windows" / "System32" / "find.exe")
        git_find = str(root / "Program Files" / "Git" / "usr" / "bin" / "find.exe")
        with mock.patch.object(doctor, "IS_WINDOWS", True):
            self.assertTrue(doctor.shadowed_find(lambda _n: sys32_find))
            self.assertIsNone(doctor.shadowed_find(lambda _n: git_find))
        with mock.patch.object(doctor, "IS_WINDOWS", False):
            self.assertIsNone(doctor.shadowed_find(lambda _n: "/usr/bin/find"))


class MakeWrapperCleanTrapTests(unittest.TestCase):
    def test_tail_returns_empty_list_when_log_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(make.tail(Path(tmp) / "missing.out", 10), [])

    def test_make_survives_when_recipe_deletes_build_dir_and_keeps_deque_tail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "agents").mkdir()
            build_dir = root / "build"

            # Fake child process prints 12 lines; a wrapper removes build/build.out as soon
            # as the file handle closes (simulating POSIX `make clean` deleting build/ during run).
            class FakeProc:
                def __init__(self, _cmd, **_kwargs):
                    self._lines = [f"clean step {i}\n".encode() for i in range(12)]
                    self.stdout = io.BytesIO(b"".join(self._lines))
                    self.stderr = io.BytesIO(b"")
                    self.returncode = 0

                def wait(self):
                    return 0

            real_open = open

            class AutoDeletingFile:
                def __init__(self, path, *args, **kwargs):
                    self._path = Path(path)
                    self._f = real_open(path, *args, **kwargs)

                def __enter__(self):
                    return self._f

                def __exit__(self, *exc):
                    self._f.close()
                    if self._path.name == "build.out":
                        self._path.unlink(missing_ok=True)
                        try:
                            self._path.parent.rmdir()
                        except OSError:
                            pass

            posted: list[str] = []
            out = io.StringIO()
            with mock.patch.object(make, "find_project_root", return_value=root), \
                    mock.patch.object(make, "find_make", return_value="/usr/bin/make"), \
                    mock.patch.object(make.subprocess, "Popen", FakeProc), \
                    mock.patch("builtins.open", side_effect=AutoDeletingFile), \
                    mock.patch.object(make, "post_chat", side_effect=lambda msg, _r: posted.append(msg)), \
                    mock.patch.object(sys, "argv", ["bobp make", "clean"]), \
                    mock.patch.object(sys, "stdout", out):
                with self.assertRaises(SystemExit) as ctx:
                    make.main()

            self.assertEqual(ctx.exception.code, 0)
            self.assertFalse((build_dir / "build.out").exists())
            self.assertIn("clean step 11", out.getvalue())
            self.assertNotIn("clean step 1\n", out.getvalue())  # deque capped to TAIL_LINES=10
            self.assertEqual(len(posted), 1)
            self.assertIn("Build PASSED | make clean", posted[0])
            self.assertIn("clean step 11", posted[0])


class JunctionSamestatAndHygieneTests(unittest.TestCase):
    def test_check_dir_chain_and_chat_validate_dir_reject_junctions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            junc = root / "agents"
            junc.mkdir()
            with mock.patch.object(_common, "is_junction", side_effect=lambda p: Path(p) == junc), \
                    mock.patch.object(chat, "is_junction", side_effect=lambda p: Path(p) == junc):
                with self.assertRaises(_common.SafeIOError) as c1:
                    _common.check_dir_chain(root, ("agents",))
                self.assertIn("junction", str(c1.exception).lower())

                with self.assertRaises(_common.SafeIOError) as c2:
                    chat._validate_dir(junc, must_exist=True)
                self.assertIn("junction", str(c2.exception).lower())

    def test_open_nofollow_rejects_post_open_samestat_mismatch_and_closes_fd(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1 = Path(tmp) / "a.txt"
            p2 = Path(tmp) / "b.txt"
            p1.write_text("a\n", encoding="utf-8")
            p2.write_text("b\n", encoding="utf-8")
            st2 = os.lstat(p2)
            saved = getattr(os, "O_NOFOLLOW", None)
            if saved is not None:
                del os.O_NOFOLLOW
            closed: list[int] = []
            real_close = os.close

            def track_close(fd: int) -> None:
                closed.append(fd)
                real_close(fd)

            try:
                # lstat returns a different inode than fstat(fd) -> must close fd and raise ELOOP.
                with mock.patch.object(_common.os, "lstat", return_value=st2), \
                        mock.patch.object(_common.os, "close", side_effect=track_close):
                    with self.assertRaises(OSError) as ctx:
                        _common.open_nofollow(p1, os.O_RDONLY | getattr(os, "O_BINARY", 0))
                self.assertEqual(ctx.exception.errno, errno.ELOOP)
                self.assertEqual(len(closed), 1)
            finally:
                if saved is not None:
                    os.O_NOFOLLOW = saved

    def test_bob_manage_sanitizes_target_in_headers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake_target = mock.MagicMock(wraps=root)
            fake_target.__str__.return_value = f"{tmp}\x1b[31mEVIL\x07"
            fake_target.is_dir.return_value = True
            fake_target.__truediv__.side_effect = root.__truediv__
            out = io.StringIO()
            with mock.patch.object(_bob_manage, "_preflight"), \
                    mock.patch.object(_bob_manage, "_require_dir"), \
                    mock.patch.object(_bob_manage._skill_layout, "read_manifest", return_value=set()), \
                    mock.patch.object(_bob_manage._skill_layout, "remove_legacy_links", return_value=[]), \
                    mock.patch.object(_bob_manage._skill_layout, "remove_legacy_copies", return_value=[]), \
                    mock.patch.object(_bob_manage._skill_layout, "replace_agents_link", return_value=[]), \
                    mock.patch.object(_bob_manage._claude_skills, "expose_skills", return_value=[]), \
                    mock.patch.object(_bob_manage._claude_skills, "remove_retired", return_value=[]), \
                    mock.patch.object(_bob_manage._skill_layout, "repair_permissions", return_value=[]), \
                    mock.patch.object(_bob_manage._skill_layout, "place_files", return_value=[]), \
                    mock.patch.object(_bob_manage._skill_layout, "remove_obsolete_skills", return_value=[]), \
                    mock.patch.object(_bob_manage._skill_layout, "place_skills", return_value=[]), \
                    mock.patch.object(_bob_manage._subagent_layout, "place_subagents", return_value=[]), \
                    mock.patch.object(_bob_manage._hook_layout, "place_hooks", return_value=[]), \
                    mock.patch.object(_bob_manage._hook_layout, "place_allow_rules", return_value=[]), \
                    mock.patch.object(_bob_manage._skill_layout, "remove_old_records", return_value=[]), \
                    mock.patch.object(_bob_manage._old_makefiles, "remove_old_makefiles", return_value=[]), \
                    mock.patch.object(_bob_manage._subagent_layout, "fix_gitignore", return_value=([], "")), \
                    mock.patch.object(_bob_manage._skill_layout, "place_root_rules", return_value=[]), \
                    mock.patch.object(sys, "stdout", out):
                _bob_manage.update(fake_target, dry_run=True)
            self.assertNotIn("\x1b", out.getvalue())
            self.assertNotIn("\x07", out.getvalue())

    def test_chat_drop_message_retries_after_mkdir_rmdir_race(self):
        with tempfile.TemporaryDirectory() as tmp:
            inbox = Path(tmp) / chat.INBOX_DIR_NAME
            real_mkdir = os.mkdir
            calls = {"n": 0}

            def racing_mkdir(path, mode=0o777):
                calls["n"] += 1
                if calls["n"] == 1:
                    raise FileExistsError("raced with rmdir")
                return real_mkdir(path, mode)

            with mock.patch.object(chat.os, "mkdir", side_effect=racing_mkdir):
                msg_path = chat._drop_message(inbox, b"hello\n")
            self.assertTrue(msg_path.is_file())
            self.assertGreaterEqual(calls["n"], 2)


class RenderMjsPathTests(unittest.TestCase):
    def test_on_path_enforces_posix_x_ok_and_skips_relative_and_cwd_entries(self):
        node = _tools.find_tool("node")
        if node is None:
            self.skipTest("node not installed")
        render_mjs = Path(REPO_ROOT) / "bobp" / "tools" / "mermaid_render" / "render.mjs"
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            work_dir = base / "repo"
            nonexec_dir = base / "nonexec"
            real_dir = base / "real_bin"
            leaf_host = base / "leaf_host"
            for d in (work_dir, nonexec_dir, real_dir, leaf_host):
                d.mkdir()
            ext = ".exe" if os.name == "nt" else ""
            cwd_chrome = work_dir / f"chrome{ext}"
            cwd_chrome.write_text("#!/bin/sh\n", encoding="utf-8")
            nonexec_chrome = nonexec_dir / f"chrome{ext}"
            nonexec_chrome.write_text("#!/bin/sh\n", encoding="utf-8")
            real_chrome = real_dir / f"chrome{ext}"
            real_chrome.write_text("#!/bin/sh\n", encoding="utf-8")
            if os.name != "nt":
                cwd_chrome.chmod(0o755)
                nonexec_chrome.chmod(0o644)
                real_chrome.chmod(0o755)
            has_symlink = False
            try:
                os.symlink(cwd_chrome, leaf_host / cwd_chrome.name)
                has_symlink = True
            except (OSError, NotImplementedError):
                pass

            path_parts = ["", ".", "relative_bin", str(work_dir)]
            if has_symlink:
                path_parts.append(str(leaf_host))
            if os.name != "nt":
                path_parts.append(str(nonexec_dir))
            path_parts.append(str(real_dir))

            script = (
                f"import {{ onPath }} from {json.dumps(render_mjs.as_uri())};\n"
                "console.log(JSON.stringify(onPath('chrome')));\n"
            )
            env = dict(os.environ, PATH=os.pathsep.join(path_parts))
            res = subprocess.run(
                [node, "--input-type=module", "-e", script],
                cwd=work_dir,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            found = json.loads(res.stdout.strip())
            self.assertEqual(Path(found).resolve(), real_chrome.resolve())


if __name__ == "__main__":
    unittest.main()
