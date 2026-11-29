"""Phase 2 of sprint 3: no links, legacy migration, and a real root AGENTS.md."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bobp.tools import _bob_manage, _skill_layout


def _update(target: Path) -> None:
    _bob_manage.update(target)


def _install(target: Path) -> None:
    _bob_manage.install(target)


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _symlinks(root: Path) -> "list[str]":
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        for name in dirnames + filenames:
            path = Path(dirpath) / name
            if path.is_symlink():
                found.append(path.relative_to(root).as_posix())
    return sorted(found)


def _legacy_project(root: Path) -> None:
    """A project laid out by an older bobp: links everywhere, skills under agents/."""
    _write(root / "agents" / "AGENTS.md", "# shared instructions\n")
    _write(root / "agents" / "skills" / "make" / "SKILL.md", "old make\n")
    _write(root / "agents" / "skills" / "myown" / "SKILL.md", "project skill\n")
    _write(root / "agents" / "neo" / "SKILL.md", "old neo\n")
    _write(root / "agents" / "neo" / "state.md", "neo memory\n")
    _write(root / "agents" / "foo" / "SKILL.md", "project persona\n")
    _write(root / "agents" / "foo" / "state.md", "foo memory\n")
    _write(root / "agents" / "CHAT.md", "history mentions agents/skills/make/SKILL.md\n")
    os.symlink("AGENTS.md", root / "agents" / "AGENT.md")
    os.symlink("agents/AGENTS.md", root / "AGENTS.md")
    os.symlink("agents/AGENTS.md", root / "AGENT.md")
    os.symlink("agents/AGENTS.md", root / "CHATGPT.md")
    _write(root / "GEMINI.md", "my own gemini notes\n")
    os.symlink("/etc/hosts", root / ".cursorrules")
    os.symlink("agents", root / ".agents")
    (root / ".github").mkdir()
    os.symlink("../agents/AGENTS.md", root / ".github" / "copilot-instructions.md")
    (root / ".claude" / "skills").mkdir(parents=True)
    os.symlink("../../agents/skills/make", root / ".claude" / "skills" / "make")
    os.symlink("../../agents/skills/myown", root / ".claude" / "skills" / "myown")
    os.symlink("../../agents/neo", root / ".claude" / "skills" / "neo")


class LegacyMigrationTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "proj"
        self.root.mkdir()
        _legacy_project(self.root)

    def test_only_bobp_links_are_removed(self):
        _update(self.root)
        self.assertEqual(_symlinks(self.root), [".cursorrules"])
        self.assertEqual((self.root / "GEMINI.md").read_text(), "my own gemini notes\n")
        self.assertEqual(os.readlink(self.root / ".cursorrules"), "/etc/hosts")
        self.assertTrue(Path("/etc/hosts").exists())

    def test_empty_github_directory_left_by_bobp_is_removed(self):
        _update(self.root)
        self.assertFalse((self.root / ".github").exists())

    def test_github_directory_with_other_files_is_kept(self):
        _write(self.root / ".github" / "CODEOWNERS", "* @someone\n")
        _update(self.root)
        self.assertTrue((self.root / ".github" / "CODEOWNERS").is_file())
        self.assertFalse((self.root / ".github" / "copilot-instructions.md").exists())

    def test_root_agents_link_is_replaced_by_the_pointer_and_old_rules_are_deleted(self):
        _update(self.root)
        agents_md = self.root / "AGENTS.md"
        self.assertTrue(agents_md.is_file() and not agents_md.is_symlink())
        self.assertIn("agents/BOB_AGENTS.md", agents_md.read_text())
        self.assertFalse((self.root / "agents" / "AGENTS.md").exists())
        self.assertFalse(os.path.lexists(self.root / "agents" / "AGENT.md"))

    def test_packaged_skills_are_refreshed_and_old_copies_removed(self):
        _update(self.root)
        make = self.root / ".agents" / "skills" / "make"
        self.assertTrue(make.is_dir() and not make.is_symlink())
        self.assertNotEqual((make / "SKILL.md").read_text(), "old make\n")
        self.assertFalse((self.root / "agents" / "skills" / "make").exists())
        self.assertIn("make", _skill_layout.read_manifest(self.root / "agents"))

    def test_project_own_files_are_left_where_they_are(self):
        _update(self.root)
        self.assertEqual(
            (self.root / "agents" / "skills" / "myown" / "SKILL.md").read_text(), "project skill\n"
        )
        self.assertEqual((self.root / "agents" / "foo" / "SKILL.md").read_text(), "project persona\n")
        self.assertEqual((self.root / "agents" / "foo" / "state.md").read_text(), "foo memory\n")

    def test_persona_skill_is_deleted_and_memory_stays(self):
        _update(self.root)
        self.assertFalse((self.root / "agents" / "neo" / "SKILL.md").exists())
        self.assertEqual((self.root / "agents" / "neo" / "state.md").read_text(), "neo memory\n")
        self.assertFalse((self.root / ".agents" / "skills" / "neo").exists())
        self.assertTrue((self.root / ".agents" / "skills" / "swe" / "SKILL.md").is_file())

    def test_chat_history_is_left_as_written(self):
        _update(self.root)
        self.assertIn("agents/skills/make/SKILL.md", (self.root / "agents" / "CHAT.md").read_text())

    def test_second_update_changes_nothing(self):
        _update(self.root)
        before = sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*"))
        sizes = {p: p.stat().st_size for p in self.root.rglob("*") if p.is_file()}
        _update(self.root)
        after = sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*"))
        self.assertEqual(before, after)
        self.assertEqual(sizes, {p: p.stat().st_size for p in self.root.rglob("*") if p.is_file()})

    def test_dry_run_plans_exactly_what_apply_does_then_there_is_nothing_to_do(self):
        import contextlib
        import io

        def run(dry_run):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                _bob_manage.update(self.root, dry_run=dry_run)
            return out.getvalue()

        def changes(text):
            return sorted(l.split()[1] for l in text.splitlines() if l[:4] in ("  + ", "  ~ ", "  - "))

        tree = sorted(os.path.join(d, n) for d, ds, fs in os.walk(self.root) for n in ds + fs)
        plan = run(dry_run=True)
        self.assertEqual(
            tree, sorted(os.path.join(d, n) for d, ds, fs in os.walk(self.root) for n in ds + fs)
        )
        self.assertIn("Plan: ", plan)
        applied = run(dry_run=False)
        self.assertIn("Apply complete: ", applied)
        self.assertTrue(set(changes(plan)) <= set(changes(applied)) | {"AGENTS.md"})
        self.assertIn("No changes.", run(dry_run=False))


class LinkSafetyTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "proj"
        (self.root / "agents").mkdir(parents=True)

    def test_link_pointing_outside_agents_is_never_removed(self):
        outside = Path(self._tmp.name) / "outside.md"
        outside.write_text("keep\n")
        os.symlink(outside, self.root / "GEMINI.md")
        os.symlink("README.md", self.root / "CHATGPT.md")  # inside project, not agents/
        actions = _skill_layout.remove_legacy_links(self.root)
        self.assertTrue((self.root / "GEMINI.md").is_symlink())
        self.assertTrue((self.root / "CHATGPT.md").is_symlink())
        self.assertEqual(outside.read_text(), "keep\n")
        self.assertEqual([a.kind for a in actions], ["skipped", "skipped"])

    def test_dotdot_escape_through_agents_is_not_treated_as_inside(self):
        os.symlink("agents/../../escape", self.root / "GEMINI.md")
        _skill_layout.remove_legacy_links(self.root)
        self.assertTrue(os.path.lexists(self.root / "GEMINI.md"))

    def test_real_files_and_directories_are_never_touched(self):
        for name in ("AGENT.md", "GEMINI.md", ".cursorrules", "CHATGPT.md"):
            (self.root / name).write_text("mine\n")
        (self.root / ".agents").mkdir()
        (self.root / ".agents" / "keep.txt").write_text("keep\n")
        _skill_layout.remove_legacy_links(self.root)
        for name in ("AGENT.md", "GEMINI.md", ".cursorrules", "CHATGPT.md"):
            self.assertEqual((self.root / name).read_text(), "mine\n")
        self.assertTrue((self.root / ".agents" / "keep.txt").is_file())

    def test_self_referencing_link_does_not_loop_or_get_removed(self):
        os.symlink(".agents", self.root / ".agents")
        _skill_layout.remove_legacy_links(self.root)
        self.assertTrue(os.path.lexists(self.root / ".agents"))

    def test_control_characters_in_project_names_never_reach_the_terminal(self):
        """SEC-007: names come from a possibly hostile repo and are echoed to the terminal."""
        import contextlib
        import io

        bad = "bad\x1b[31mname\x07"
        (self.root / "agents" / "skills" / bad).mkdir(parents=True)
        (self.root / "agents" / "skills" / bad / "SKILL.md").write_text("x\n")
        os.symlink("/etc/hosts", self.root / "GEMINI.md")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            actions = _skill_layout.remove_legacy_copies(self.root, _bob_manage.templates_dir())
            actions += _skill_layout.remove_legacy_links(self.root)
            for line in _skill_layout.render(actions):
                print(line)
        self.assertNotIn("\x1b", out.getvalue())
        self.assertNotIn("\x07", out.getvalue())

    def test_whole_directory_skills_link_into_agents_is_replaced_by_a_real_directory(self):
        (self.root / "agents" / "skills" / "chat").mkdir(parents=True)
        (self.root / "agents" / "skills" / "chat" / "SKILL.md").write_text("old chat\n")
        (self.root / ".claude").mkdir()
        os.symlink("../agents/skills", self.root / ".claude" / "skills")
        _update(self.root)
        skills = self.root / ".agents" / "skills"
        self.assertTrue(skills.is_dir() and not skills.is_symlink())
        self.assertTrue((skills / "chat" / "SKILL.md").is_file())
        self.assertEqual(_symlinks(self.root), [])

    def test_whole_directory_skills_link_elsewhere_is_refused_not_followed(self):
        outside = Path(self._tmp.name) / "shared-skills"
        outside.mkdir()
        (self.root / ".agents").mkdir()
        os.symlink(outside, self.root / ".agents" / "skills")
        with self.assertRaises(SystemExit):
            _update(self.root)
        self.assertEqual(list(outside.iterdir()), [])

    def test_symlinked_claude_directory_is_not_traversed(self):
        outside = Path(self._tmp.name) / "outside"
        (outside / "skills").mkdir(parents=True)
        os.symlink("../../agents/skills/x", outside / "skills" / "x")
        os.symlink(outside, self.root / ".claude")
        _skill_layout.remove_legacy_links(self.root)
        self.assertTrue(os.path.lexists(outside / "skills" / "x"))

class RootAgentsMdTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "proj"
        self.root.mkdir()

    def test_install_writes_a_real_root_agents_md_and_no_links(self):
        _install(self.root)
        agents_md = self.root / "AGENTS.md"
        bob_agents = self.root / "agents" / "BOB_AGENTS.md"
        self.assertTrue(agents_md.is_file() and not agents_md.is_symlink())
        self.assertIn("agents/BOB_AGENTS.md", agents_md.read_text())
        self.assertTrue(bob_agents.is_file() and not bob_agents.is_symlink())
        self.assertIn("Core Operational Principles", bob_agents.read_text())
        self.assertFalse((self.root / "agents" / "AGENTS.md").exists())
        self.assertFalse(os.path.lexists(self.root / "agents" / "AGENT.md"))
        self.assertEqual(_symlinks(self.root), [])

    def test_update_creates_root_agents_md_when_missing(self):
        _install(self.root)
        (self.root / "AGENTS.md").unlink()
        _update(self.root)
        self.assertIn("agents/BOB_AGENTS.md", (self.root / "AGENTS.md").read_text())
        self.assertIn(
            "Core Operational Principles", (self.root / "agents" / "BOB_AGENTS.md").read_text()
        )

    def test_dangling_legacy_symlink_is_replaced_with_the_pointer(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            (target / "AGENTS.md").unlink()
            os.symlink("agents/AGENTS.md", target / "AGENTS.md")
            _update(target)
            self.assertFalse((target / "AGENTS.md").is_symlink())
            self.assertIn("agents/BOB_AGENTS.md", (target / "AGENTS.md").read_text())

    def test_place_bob_agents_md_refuses_symlinks_and_supports_dry_run(self):
        (self.root / "agents").mkdir()
        outside = Path(self._tmp.name) / "outside.md"
        outside.write_text("DO NOT TOUCH\n")
        os.symlink(outside, self.root / "agents" / "BOB_AGENTS.md")
        with self.assertRaises(_skill_layout.SkillLayoutError):
            _skill_layout.place_bob_agents_md(self.root, _bob_manage.templates_dir())
        self.assertEqual(outside.read_text(), "DO NOT TOUCH\n")

        (self.root / "agents" / "BOB_AGENTS.md").unlink()
        actions = _skill_layout.place_bob_agents_md(
            self.root, _bob_manage.templates_dir(), dry_run=True
        )
        self.assertEqual(len(actions), 1)
        self.assertFalse((self.root / "agents" / "BOB_AGENTS.md").exists())

    def test_update_installs_the_current_root_agents_md_over_whatever_is_there(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / "AGENTS.md").write_text("old Bob rules\n")
            _install(target)
            expected = _skill_layout.ROOT_AGENTS_POINTER_TEXT
            self.assertEqual((target / "AGENTS.md").read_text(), expected)
            (target / "AGENTS.md").write_text("edited\n")
            _update(target)
            self.assertEqual((target / "AGENTS.md").read_text(), expected)


if __name__ == "__main__":
    unittest.main()
