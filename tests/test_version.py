"""Phase 1 of sprint 2: `bobp --version` and the agents/.bobp-inventory version line."""

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import bobp
from bobp import cli
from bobp.tools import _bob_manage


def _install(target: Path) -> None:
    _bob_manage.install(target)


def _update(target: Path) -> None:
    _bob_manage.update(target)


def _run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(argv)
    return code, out.getvalue(), err.getvalue()


class VersionFlagTests(unittest.TestCase):
    def test_long_flag_prints_one_line_and_exits_zero(self):
        code, out, _ = _run_cli(["--version"])
        self.assertEqual(code, 0)
        self.assertEqual(out, f"bobp {bobp.__version__}\n")

    def test_short_flag_matches_long_flag(self):
        self.assertEqual(_run_cli(["-V"]), _run_cli(["--version"]))

    def test_version_is_the_package_version(self):
        with patch.object(bobp, "__version__", "9.8.7"):
            _, out, _ = _run_cli(["--version"])
        self.assertEqual(out, "bobp 9.8.7\n")

    def test_help_lists_the_flag(self):
        _, out, _ = _run_cli(["--help"])
        self.assertIn("--version", out)

    def test_version_works_outside_a_project_and_touches_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("pathlib.Path.cwd", return_value=Path(tmp)):
                code, out, err = _run_cli(["--version"])
            self.assertEqual(code, 0)
            self.assertEqual(err, "")
            self.assertEqual(list(Path(tmp).iterdir()), [])


class StampTests(unittest.TestCase):
    def test_install_writes_one_line_stamp(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            stamp = target / "agents" / ".bobp-inventory"
            self.assertEqual(stamp.read_text(encoding="utf-8").splitlines()[0], f"version: {bobp.__version__}")

    def test_update_creates_missing_stamp(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            stamp = target / "agents" / ".bobp-inventory"
            stamp.unlink()
            _update(target)
            self.assertEqual(stamp.read_text(encoding="utf-8").splitlines()[0], f"version: {bobp.__version__}")

    def test_update_overwrites_an_older_stamp(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            stamp = target / "agents" / ".bobp-inventory"
            stamp.write_text("version: 0.0.1\n", encoding="utf-8", newline="\n")
            _update(target)
            self.assertEqual(stamp.read_text(encoding="utf-8").splitlines()[0], f"version: {bobp.__version__}")

    def test_update_still_preserves_state_and_chat(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            state = target / "agents" / "neo" / "state.md"
            state.write_text("real work\n", encoding="utf-8", newline="\n")
            chat = target / "agents" / "CHAT.md"
            chat.write_text("real chat\n", encoding="utf-8", newline="\n")
            _update(target)
            self.assertEqual(state.read_text(encoding="utf-8"), "real work\n")
            self.assertEqual(chat.read_text(encoding="utf-8"), "real chat\n")

    def test_refused_install_leaves_stamp_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / "agents").mkdir()
            stamp = target / "agents" / ".bobp-inventory"
            stamp.write_text("version: 0.0.1\n", encoding="utf-8", newline="\n")
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                _install(target)
            self.assertEqual(stamp.read_text(encoding="utf-8").splitlines()[0], "version: 0.0.1")

    def test_failed_update_leaves_stamp_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            stamp = target / "agents" / ".bobp-inventory"
            stamp.write_text("version: 0.0.1\n", encoding="utf-8", newline="\n")
            with patch.object(_bob_manage, "_regen_chat_diagram", side_effect=RuntimeError("boom")):
                with self.assertRaises(RuntimeError):
                    _update(target)
            self.assertEqual(stamp.read_text(encoding="utf-8").splitlines()[0], "version: 0.0.1")


if __name__ == "__main__":
    unittest.main()
