""".claude/skills entries, and updates that never leave a working skill broken."""

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bobp.tools import _bob_manage, _claude_skills, _skill_layout

SHIPPED = [name for name, _ in _skill_layout.template_skills(_bob_manage.templates_dir())]


def _run(fn, *args, **kwargs) -> str:
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        fn(*args, **kwargs)
    return out.getvalue()


class _Project(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "proj"
        self.root.mkdir()
        self.agents = self.root / ".agents" / "skills"
        self.claude = self.root / ".claude" / "skills"

    def install(self):
        _run(_bob_manage.install, self.root)

    def update(self, **kwargs) -> str:
        return _run(_bob_manage.update, self.root, **kwargs)

    def make_stale(self, name="chat"):
        (self.agents / name / "SKILL.md").write_text("old but working\n", encoding="utf-8", newline="\n")

    def assert_all_load(self, names=SHIPPED):
        for name in names:
            for base in (self.agents, self.claude):
                self.assertTrue((base / name / "SKILL.md").is_file(), f"{base / name} does not load")


class ClaudeSkillEntryTests(_Project):
    def test_install_links_every_skill_and_a_second_update_is_a_no_op(self):
        self.install()
        for name in SHIPPED:
            self.assertEqual(os.readlink(self.claude / name), f"../../.agents/skills/{name}")
        self.assert_all_load()
        self.assertIn("No changes.", self.update())
        self.assertNotIn(".claude/skills", _run(_bob_manage.diff, self.root))

    def test_dry_run_and_diff_report_missing_entries_without_writing(self):
        self.install()
        (self.claude / "chat").unlink()
        self.assertIn("+ .claude/skills/chat", self.update(dry_run=True))
        self.assertIn("Only in template: .claude/skills/chat", _run(_bob_manage.diff, self.root))
        self.assertFalse(os.path.lexists(self.claude / "chat"))

    def test_existing_equivalent_links_are_taken_over(self):
        self.claude.mkdir(parents=True)
        for name in SHIPPED:
            os.symlink(f"../../.agents/skills/{name}", self.claude / name)
        out = _run(_bob_manage.update, self.root)
        self.assertNotIn(".claude/skills", out)
        self.assert_all_load()
        self.assertIn(".claude/skills/chat\n", (self.root / "agents" / ".bobp-inventory").read_text())

    def test_wrong_and_dangling_bobp_links_are_repaired(self):
        self.install()
        for name, target in (("chat", "../../.agents/skills/make"), ("pm", "../../agents/skills/gone")):
            (self.claude / name).unlink()
            os.symlink(target, self.claude / name)
        self.update()
        self.assertEqual(os.readlink(self.claude / "chat"), "../../.agents/skills/chat")
        self.assert_all_load()

    def test_users_own_entries_are_warned_about_and_left_alone(self):
        (self.claude / "chat").mkdir(parents=True)
        (self.claude / "chat" / "SKILL.md").write_text("mine\n", encoding="utf-8")
        (self.claude / "mine").mkdir()
        os.symlink("../../elsewhere", self.claude / "pm")
        out = _run(_bob_manage.update, self.root)
        self.assertIn("! .claude/skills/chat", out)
        self.assertIn("! .claude/skills/pm", out)
        self.assertEqual((self.claude / "chat" / "SKILL.md").read_text(encoding="utf-8"), "mine\n")
        self.assertEqual(os.readlink(self.claude / "pm"), "../../elsewhere")
        self.assertTrue((self.claude / "mine").is_dir())

    def test_retired_skill_is_removed_from_both_places(self):
        self.install()
        (self.agents / "init").mkdir()
        os.symlink("../../.agents/skills/init", self.claude / "init")
        self.update()
        self.assertFalse(os.path.lexists(self.claude / "init"))
        self.assertFalse(os.path.lexists(self.agents / "init"))

    def test_clean_keeps_the_entries(self):
        self.install()
        cwd = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, cwd)
        _run(_bob_manage.clean, yes=True)
        self.assert_all_load()

    def test_copies_where_symlinks_fail_are_updated_and_removable(self):
        with patch.object(_claude_skills, "_symlink", side_effect=OSError("no privilege")):
            self.install()
            self.assert_all_load()
            self.assertFalse((self.claude / "chat").is_symlink())
            self.assertIn("No changes.", self.update())
            (self.claude / "chat" / "SKILL.md").write_text("stale\n", encoding="utf-8")
            self.assertIn("~ .claude/skills/chat", self.update())
            self.assertNotEqual((self.claude / "chat" / "SKILL.md").read_text(encoding="utf-8"), "stale\n")


class InterruptedUpdateTests(_Project):
    def _fail_then_recover(self, target, attribute, error, after=0):
        real = getattr(target, attribute)
        calls = []

        def flaky(*args, **kwargs):
            calls.append(1)
            if len(calls) == after + 1:
                raise error
            return real(*args, **kwargs)

        with patch.object(target, attribute, flaky):
            with self.assertRaises((SystemExit, KeyboardInterrupt)):
                self.update()
        self.assert_all_load()
        self.update()
        self.assert_all_load()
        self.assertEqual(list(self.root.glob(".*/.bobp-tmp")), [])
        self.assertIn("No changes.", self.update())

    def test_disk_error_while_staging_changes_nothing(self):
        self.install()
        self.make_stale("chat")
        self.make_stale("make")
        self._fail_then_recover(_skill_layout, "build_skill", OSError(28, "No space"), after=1)

    def test_error_or_ctrl_c_while_swapping_keeps_the_old_skill(self):
        self.install()
        for error in (PermissionError("denied"), KeyboardInterrupt()):
            self.make_stale("chat")
            # call 1 renames the old skill aside, call 2 would move the new one in
            self._fail_then_recover(_skill_layout, "replace_with_retry", error, after=1)

    def test_failure_while_linking_leaves_the_rest_working_and_rerun_finishes(self):
        self.install()
        (self.claude / "chat").unlink()
        os.symlink("../../.agents/skills/make", self.claude / "chat")
        with patch.object(os, "replace", side_effect=KeyboardInterrupt), \
                patch.object(_skill_layout, "replace_with_retry", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                _run(_claude_skills.expose_skills, self.root, _bob_manage.templates_dir())
        self.assert_all_load()
        self.update()
        self.assertEqual(os.readlink(self.claude / "chat"), "../../.agents/skills/chat")

    def test_unwritable_skills_directory_is_refused_before_anything_changes(self):
        if os.name == "nt" or os.geteuid() == 0:
            self.skipTest("needs POSIX permissions")
        self.install()
        self.make_stale()
        os.chmod(self.claude, 0o500)
        self.addCleanup(os.chmod, self.claude, 0o700)
        with self.assertRaises(SystemExit):
            self.update()
        self.assertEqual((self.agents / "chat" / "SKILL.md").read_text(encoding="utf-8"), "old but working\n")

    def _legacy(self):
        old = self.root / "agents" / "skills"
        for name in ("chat", "myown"):
            (old / name).mkdir(parents=True)
            (old / name / "SKILL.md").write_text("old\n", encoding="utf-8")
        return old

    def test_legacy_links_keep_working_if_the_update_fails(self):
        self._legacy()
        self.claude.parent.mkdir()
        os.symlink("../agents/skills", self.claude)
        with patch.object(_skill_layout, "build_skill", side_effect=OSError(28, "No space")):
            with self.assertRaises(SystemExit):
                self.update()
        self.assertTrue((self.claude / "chat" / "SKILL.md").is_file())
        self.update()
        self.assert_all_load()
        self.assertTrue((self.claude / "myown" / "SKILL.md").is_file())

    def test_legacy_agents_link_keeps_working_if_the_update_fails(self):
        self._legacy()
        os.symlink("agents", self.root / ".agents")
        with patch.object(os, "rename", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.update()
        self.assertTrue((self.agents / "chat" / "SKILL.md").is_file())
        self.update()
        self.assert_all_load()
        self.assertTrue((self.agents / "myown" / "SKILL.md").is_file())


if __name__ == "__main__":
    unittest.main()
