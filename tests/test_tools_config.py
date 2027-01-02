"""Run-time tool resolution: env var, then ~/.config/bobp/config.yaml, then PATH."""

import io
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bobp.tools import _tools


def _exe(directory: Path, name: str) -> str:
    path = directory / (name + (".exe" if sys.platform == "win32" else ""))
    path.write_text("#!/bin/sh\n", encoding="utf-8")
    path.chmod(0o755)
    return str(path)


class ResolveTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)
        self.cfg = self.dir / "config.yaml"
        self._saved = {k: os.environ.get(k) for k in ("BOBP_CONFIG", "BOBP_NODE")}
        os.environ["BOBP_CONFIG"] = str(self.cfg)
        os.environ.pop("BOBP_NODE", None)
        self.addCleanup(self._restore)

    def _restore(self):
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def test_missing_everywhere_is_none_with_instructions(self):
        path, source = _tools.resolve("node", which=lambda _n: None)
        self.assertIsNone(path)
        self.assertEqual(source, "missing")
        message = _tools.missing_message("node")
        self.assertIn("bobp doctor --save", message)
        self.assertIn("BOBP_NODE", message)
        self.assertIn(str(self.cfg), message)

    def test_path_is_the_last_resort(self):
        found = _exe(self.dir, "node")
        self.assertEqual(_tools.resolve("node", which=lambda _n: found), (found, "PATH"))

    def test_config_beats_path(self):
        configured, on_path = _exe(self.dir, "cfgnode"), _exe(self.dir, "pathnode")
        _tools.save_config({"node": configured})
        self.assertEqual(_tools.resolve("node", which=lambda _n: on_path), (configured, "config"))

    def test_env_beats_config(self):
        configured, from_env = _exe(self.dir, "cfgnode"), _exe(self.dir, "envnode")
        _tools.save_config({"node": configured})
        os.environ["BOBP_NODE"] = from_env
        self.assertEqual(_tools.resolve("node", which=lambda _n: None), (from_env, "env"))

    def test_broken_config_is_reported_not_replaced_by_path(self):
        on_path = _exe(self.dir, "pathnode")
        _tools.save_config({"node": str(self.dir / "does-not-exist")})
        path, source = _tools.resolve("node", which=lambda _n: on_path)
        self.assertIsNone(path)
        self.assertTrue(source.startswith("broken-config:"))
        self.assertIn("is not an executable file", _tools.missing_message("node"))

    def test_config_round_trips_windows_paths_and_quotes(self):
        if sys.platform == "win32":
            values = {"node": r"C:\Program Files\nodejs\node.exe", "git": r"C:\opt\it's here\git.exe"}
        else:
            values = {"node": "/opt/Program Files/node", "git": "/opt/it's here/git"}
        _tools.save_config(values)
        self.assertEqual(_tools.load_config(), values)
        self.assertNotIn("\r", self.cfg.read_text(encoding="utf-8"))

    def test_save_merges_instead_of_replacing(self):
        node_path = str(self.dir / "node")
        npm_path = str(self.dir / "npm")
        _tools.save_config({"node": node_path})
        _tools.save_config({"npm": npm_path})
        self.assertEqual(_tools.load_config(), {"node": node_path, "npm": npm_path})

    def test_hand_written_yaml_is_understood(self):
        self.cfg.write_text(
            "# mine\nnode: /usr/bin/node  # system\nnpm: \"/usr/bin/npm\"\nnested:\n  x: 1\n\n",
            encoding="utf-8",
        )
        if os.name != "nt":
            os.chmod(self.cfg, 0o600)
        cfg = _tools.load_config()
        self.assertEqual(cfg["node"], "/usr/bin/node")
        self.assertEqual(cfg["npm"], "/usr/bin/npm")

    def test_garbage_or_oversized_config_is_ignored(self):
        self.cfg.write_bytes(b"\xff\xfe\x00junk")
        self.assertEqual(_tools.load_config(), {})
        self.cfg.write_text("node: /x\n" + "#" * (_tools.MAX_CONFIG_BYTES + 1), encoding="utf-8")
        self.assertEqual(_tools.load_config(), {})

    def test_planted_cwd_executable_never_returned_or_discovered(self):
        work_dir = self.dir / "repo"
        real_bin = self.dir / "real_bin"
        work_dir.mkdir()
        real_bin.mkdir()
        _exe(work_dir, "git")
        _exe(work_dir, "nonexistent-tool")
        real_git = _exe(real_bin, "git")

        old_cwd = Path.cwd()
        old_path = os.environ.get("PATH")
        try:
            os.chdir(work_dir)
            # Only cwd / relative entries on PATH: must not find the planted binaries.
            os.environ["PATH"] = os.pathsep.join(["", ".", str(work_dir)])
            self.assertIsNone(_tools.safe_which("nonexistent-tool"))
            self.assertIsNone(_tools.find_tool("nonexistent-tool"))
            with mock.patch.object(_tools, "_candidate_dirs", return_value=[]):
                self.assertIsNone(_tools.discover("nonexistent-tool"))
            # With a real candidate dir, discover finds real_bin and never work_dir.
            with mock.patch.object(_tools, "_candidate_dirs", return_value=[real_bin]):
                discovered = _tools.discover("git")
                self.assertEqual(Path(discovered).resolve(), Path(real_git).resolve())
                self.assertNotEqual(Path(discovered).parent.resolve(), work_dir.resolve())

            # With a real absolute dir later on PATH: must skip cwd and find real_bin.
            os.environ["PATH"] = os.pathsep.join(["", ".", str(work_dir), str(real_bin)])
            found = _tools.find_tool("git")
            self.assertEqual(Path(found).resolve(), Path(real_git).resolve())
            self.assertNotEqual(Path(found).parent.resolve(), work_dir.resolve())
        finally:
            os.chdir(old_cwd)
            if old_path is None:
                os.environ.pop("PATH", None)
            else:
                os.environ["PATH"] = old_path

    def test_resolve_rejects_relative_env_config_and_custom_which(self):
        on_path = _exe(self.dir, "realnode")

        # Relative BOBP_NODE -> broken-env, never falls back to PATH.
        os.environ["BOBP_NODE"] = "./node.exe"
        path, source = _tools.resolve("node", which=lambda _n: on_path)
        self.assertIsNone(path)
        self.assertEqual(source, "broken-env:./node.exe")
        os.environ.pop("BOBP_NODE", None)

        # Relative config entry -> broken-config, never falls back to PATH.
        self.cfg.write_text("node: '.\\\\node.exe'\n", encoding="utf-8")
        if os.name != "nt":
            os.chmod(self.cfg, 0o600)
        path, source = _tools.resolve("node", which=lambda _n: on_path)
        self.assertIsNone(path)
        self.assertTrue(source.startswith("broken-config:"))

        # Custom which returning relative or cwd-parent path is ignored.
        self.cfg.unlink()
        self.assertEqual(_tools.resolve("node", which=lambda _n: r".\node.exe"), (None, "missing"))
        cwd_exe = str(Path.cwd() / "node.exe")
        self.assertEqual(_tools.resolve("node", which=lambda _n: cwd_exe), (None, "missing"))

    def test_save_config_refuses_relative_newlines_and_control_chars(self):
        for bad in (
            "./node",
            r".\nonexistent-tool.EXE",
            "git.exe",
            "/usr/bin/node\nevil: /bin/sh",
            "/usr/bin/node\r",
            "/usr/bin/node\x1b[31m",
            "/usr/bin/node\x00",
        ):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    _tools.save_config({"node": bad})
                self.assertFalse(self.cfg.exists())

    def test_load_config_rejects_foreign_owner_or_group_world_writable_on_posix(self):
        self.cfg.write_text("node: '/usr/bin/node'\n", encoding="utf-8")

        if os.name != "nt":
            os.chmod(self.cfg, 0o664)
            err = io.StringIO()
            with mock.patch.object(sys, "stderr", err):
                self.assertEqual(_tools.load_config(), {})
            self.assertIn("Warning: ignoring", err.getvalue())
            self.assertIn("chmod 600", err.getvalue())

            os.chmod(self.cfg, 0o600)
            self.assertEqual(_tools.load_config(), {"node": "/usr/bin/node"})

        # Cross-platform coverage for foreign owner and group/world-writable bits.
        real_st = os.lstat(self.cfg)
        for label, uid, mode in (
            ("group_writable", 1000, stat.S_IFREG | 0o660),
            ("world_writable", 1000, stat.S_IFREG | 0o602),
            ("foreign_owner", 2000, stat.S_IFREG | 0o600),
        ):
            with self.subTest(case=label):
                fake_st = mock.Mock(
                    st_mode=mode, st_uid=uid, st_ino=real_st.st_ino, st_dev=real_st.st_dev
                )
                err = io.StringIO()
                with mock.patch.object(_tools, "_IS_POSIX", True), \
                        mock.patch.object(_tools.os, "geteuid", lambda: 1000, create=True), \
                        mock.patch.object(_tools.os, "fstat", return_value=fake_st), \
                        mock.patch.object(sys, "stderr", err):
                    self.assertEqual(_tools.load_config(), {})
                self.assertIn("Warning: ignoring", err.getvalue())

    def test_save_config_sets_strict_permissions_on_posix(self):
        nested_cfg = self.dir / "new_bobp_dir" / "config.yaml"
        os.environ["BOBP_CONFIG"] = str(nested_cfg)
        if os.name != "nt":
            old_umask = os.umask(0o002)
            try:
                _tools.save_config({"node": "/usr/bin/node"})
            finally:
                os.umask(old_umask)
            self.assertEqual(stat.S_IMODE(os.stat(nested_cfg.parent).st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(os.stat(nested_cfg).st_mode), 0o600)
        else:
            chmod_calls = []
            with mock.patch.object(_tools, "_IS_POSIX", True), \
                    mock.patch.object(_tools.os, "chmod", side_effect=lambda p, m: chmod_calls.append((Path(p), m))), \
                    mock.patch.object(_tools, "load_config", return_value={}):
                _tools.save_config({"node": r"C:\Program Files\nodejs\node.exe"})
            self.assertIn((nested_cfg.parent, 0o700), chmod_calls)
            self.assertIn((nested_cfg, 0o600), chmod_calls)

    def test_load_config_ignores_symlink(self):
        target = self.dir / "real_config.yaml"
        target.write_text("node: '/usr/bin/node'\n", encoding="utf-8")
        try:
            os.symlink(target, self.cfg)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks not available")
        self.assertEqual(_tools.load_config(), {})

    def test_candidate_dirs_never_includes_chocolatey(self):
        with mock.patch.object(_tools.sys, "platform", "win32"), \
                mock.patch.object(Path, "is_dir", return_value=True):
            dirs = _tools._candidate_dirs()
        self.assertFalse(any("chocolatey" in str(d).lower() for d in dirs))

    def test_safe_which_preserves_symlinked_path_dir_and_rejects_cwd_symlinks(self):
        work_dir = self.dir / "repo"
        real_bin = self.dir / "versions" / "v22" / "bin"
        symlink_dir = self.dir / "current_bin"
        cwd_link_dir = self.dir / "cwd_link_dir"
        leaf_host_dir = self.dir / "leaf_host_bin"
        for d in (work_dir, real_bin, leaf_host_dir):
            d.mkdir(parents=True)
        _exe(real_bin, "node")
        cwd_decoy = _exe(work_dir, "node")
        try:
            os.symlink(real_bin, symlink_dir)
            os.symlink(work_dir, cwd_link_dir)
            os.symlink(cwd_decoy, leaf_host_dir / Path(cwd_decoy).name)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks not available")

        # 1. Symlinked PATH directory is preserved in returned path.
        found = _tools.safe_which("node", path_env=str(symlink_dir), cwd=work_dir)
        self.assertIsNotNone(found)
        self.assertEqual(Path(found).parent, symlink_dir)

        # 2. Directory symlink to cwd and leaf symlink pointing into cwd are both skipped.
        poisoned = os.pathsep.join([str(cwd_link_dir), str(leaf_host_dir)])
        self.assertIsNone(_tools.safe_which("node", path_env=poisoned, cwd=work_dir))

        # 3. Followed by a legitimate symlinked dir, the legitimate tool is returned.
        combined = os.pathsep.join([str(cwd_link_dir), str(leaf_host_dir), str(symlink_dir)])
        found = _tools.safe_which("node", path_env=combined, cwd=work_dir)
        self.assertIsNotNone(found)
        self.assertEqual(Path(found).parent, symlink_dir)

    def test_candidate_dirs_sorts_nvm_numerically_and_includes_posix_managers(self):
        fake_home = self.dir / "home"
        nvm_root = fake_home / ".nvm" / "versions" / "node"
        for ver in ("v9.11.2", "v22.1.0", "v20.10.0", "lts"):
            (nvm_root / ver / "bin").mkdir(parents=True)
        mise_shims = fake_home / ".local" / "share" / "mise" / "shims"
        asdf_shims = fake_home / ".asdf" / "shims"
        mise_shims.mkdir(parents=True)
        asdf_shims.mkdir(parents=True)

        with mock.patch.object(_tools.sys, "platform", "linux"), \
                mock.patch.object(Path, "home", return_value=fake_home):
            dirs = _tools._candidate_dirs()

        nvm_dirs = [d for d in dirs if nvm_root in d.parents]
        self.assertEqual(
            [d.parent.name for d in nvm_dirs],
            ["v22.1.0", "v20.10.0", "v9.11.2", "lts"],
        )
        self.assertIn(mise_shims, dirs)
        self.assertIn(asdf_shims, dirs)

        with mock.patch.object(_tools.sys, "platform", "linux"), \
                mock.patch.object(Path, "home", return_value=fake_home), \
                mock.patch.object(Path, "is_dir", return_value=True):
            all_dirs = _tools._candidate_dirs()
        self.assertIn(Path("/home/linuxbrew/.linuxbrew/bin"), all_dirs)

    def test_uvx_in_known_tools_and_ignores_cwd(self):
        self.assertEqual(_tools.KNOWN_TOOLS.get("uvx"), ("uvx",))
        work_dir = self.dir / "repo"
        real_bin = self.dir / "real_bin"
        work_dir.mkdir()
        real_bin.mkdir()
        _exe(work_dir, "uvx")
        real_uvx = _exe(real_bin, "uvx")

        old_cwd = Path.cwd()
        old_path = os.environ.get("PATH")
        old_env = os.environ.pop("BOBP_UVX", None)
        try:
            os.chdir(work_dir)
            os.environ["PATH"] = os.pathsep.join(["", ".", str(work_dir)])
            self.assertIsNone(_tools.find_tool("uvx"))
            os.environ["PATH"] = os.pathsep.join([str(work_dir), str(real_bin)])
            found = _tools.find_tool("uvx")
            self.assertEqual(Path(found).resolve(), Path(real_uvx).resolve())
            self.assertNotEqual(Path(found).parent.resolve(), work_dir.resolve())
        finally:
            os.chdir(old_cwd)
            if old_path is None:
                os.environ.pop("PATH", None)
            else:
                os.environ["PATH"] = old_path
            if old_env is not None:
                os.environ["BOBP_UVX"] = old_env


if __name__ == "__main__":
    unittest.main()
