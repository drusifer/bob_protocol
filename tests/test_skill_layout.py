"""Phase 1 of sprint 3: skills are placed as real directories in .agents/skills/."""

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path

from bobp.tools import _bob_manage, _skill_layout
from bobp.tools._skill_layout import SkillLayoutError



def _install(target: Path) -> None:
    _bob_manage.install(target)


def _update(target: Path) -> None:
    _bob_manage.update(target)


def _tree_symlinks(root: Path) -> "list[Path]":
    return [p for p in root.rglob("*") if p.is_symlink()]


class NameValidationTests(unittest.TestCase):
    def test_valid_and_invalid_names(self):
        for good in ("neo", "bob-protocol", "a1", "x" * 64):
            self.assertTrue(_skill_layout.valid_name(good), good)
        for bad in ("", "-a", "a-", "a--b", "A", "a_b", "a/b", "..", "a.b", "x" * 65, "a b"):
            self.assertFalse(_skill_layout.valid_name(bad), repr(bad))


class InstallPlacesRealSkillsTests(unittest.TestCase):
    def test_every_persona_and_shared_skill_is_a_real_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            skills = target / ".agents" / "skills"
            names = {p.name for p in skills.iterdir()}
            self.assertEqual(len(names), 34)
            self.assertIn("bob-init", names)
            self.assertNotIn("init", names)
            self.assertIn("pack", names)
            self.assertIn("unpack", names)
            self.assertNotIn("prep-clear", names)
            self.assertNotIn("resume", names)
            for persona, role in _skill_layout.PERSONA_ROLE_SKILLS.items():
                self.assertNotIn(persona, names)
                self.assertIn(role, names)
            for shared in ("sprint", "make", "chat"):
                self.assertIn(shared, names)
            self.assertNotIn("security", names)
            for name in names:
                skill_md = skills / name / "SKILL.md"
                self.assertTrue(skill_md.is_file() and not skill_md.is_symlink(), name)
                self.assertFalse((skills / name).is_symlink(), name)
            self.assertEqual(_tree_symlinks(skills), [])

    def test_no_txt_leftovers_and_no_skill_sources_under_agents(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            self.assertEqual(list((target / ".claude").rglob("*.txt")), [])
            self.assertFalse((target / "agents" / "skills").exists())
            self.assertFalse(list((target / "agents").glob("*/SKILL.md")))

    def test_persona_memory_stays_out_of_the_skills_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            self.assertTrue((target / "agents" / "neo" / "state.md").is_file())
            self.assertFalse((target / ".agents" / "skills" / "neo").exists())
            self.assertFalse((target / "agents" / "neo" / "evals").exists())
            self.assertFalse((target / "agents" / "neo" / "PERSONA.md").exists())

    def test_manifest_lists_installed_skills(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            owned = _skill_layout.read_manifest(target / "agents")
            self.assertIn("swe", owned)
            self.assertNotIn("neo", owned)
            self.assertIn("sprint", owned)


class UpdateTests(unittest.TestCase):
    def test_update_refreshes_owned_skills_and_keeps_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            skill = target / ".agents" / "skills" / "swe" / "SKILL.md"
            skill.write_text("stale\n", encoding="utf-8", newline="\n")
            state = target / "agents" / "neo" / "state.md"
            state.write_text("real work\n", encoding="utf-8", newline="\n")
            _update(target)
            self.assertNotEqual(skill.read_text(encoding="utf-8"), "stale\n")
            self.assertEqual(state.read_text(encoding="utf-8"), "real work\n")

    def test_legacy_bobp_symlink_is_replaced_by_a_real_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / "agents" / "skills" / "make").mkdir(parents=True)
            (target / "agents" / "skills" / "make" / "SKILL.md").write_text("old\n", encoding="utf-8", newline="\n")
            skills = target / ".agents" / "skills"
            skills.mkdir(parents=True)
            os.symlink("../../agents/skills/make", skills / "make")
            _skill_layout.place_skills(target, _bob_manage.templates_dir())
            self.assertFalse((skills / "make").is_symlink())
            self.assertTrue((skills / "make" / "SKILL.md").is_file())
            self.assertEqual((target / "agents" / "skills" / "make" / "SKILL.md").read_text(encoding="utf-8"), "old\n")

    def test_second_update_changes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            before = sorted(str(p.relative_to(target)) for p in target.rglob("*"))
            _update(target)
            after = sorted(str(p.relative_to(target)) for p in target.rglob("*"))
            self.assertEqual(before, after)

    def test_update_removes_retired_init_prep_clear_and_resume_skills(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            skills = target / ".agents" / "skills"
            for retired in ("init", "prep-clear", "resume"):
                (skills / retired).mkdir(parents=True)
                (skills / retired / "SKILL.md").write_text(f"old {retired}\n", encoding="utf-8", newline="\n")

            _update(target)

            names = {p.name for p in skills.iterdir()}
            self.assertEqual(len(names), 34)
            self.assertIn("bob-init", names)
            self.assertIn("pack", names)
            self.assertIn("unpack", names)
            self.assertNotIn("init", names)
            self.assertNotIn("prep-clear", names)
            self.assertNotIn("resume", names)
            root_agents = (target / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn(".agents/skills/bob-init/SKILL.md", root_agents)
            self.assertNotIn(".agents/skills/init/SKILL.md", root_agents)

    def test_crlf_non_root_packaged_files_do_not_churn_update_or_diff(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            non_root_files = (
                ".agents/skills/swe/SKILL.md",
                ".agents/skills/sprint/references/sprint-close.md",
                ".claude/agents/neo.md",
                ".codex/agents/neo.toml",
                ".gemini/agents/neo.md",
                "agents/docs/STARTUP.md",
                "agents/templates/_template_task.md",
                "agents/bob/HELP.md",
            )
            for rel in non_root_files:
                path = target / rel
                path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))

            upd_out = io.StringIO()
            with contextlib.redirect_stdout(upd_out):
                _bob_manage.update(target)
            self.assertIn("No changes.", upd_out.getvalue())

            diff_out = io.StringIO()
            with contextlib.redirect_stdout(diff_out):
                _bob_manage.diff(target)
            self.assertNotIn("Files differ:", diff_out.getvalue())
            self.assertNotIn("Only in template:", diff_out.getvalue())

            # Actual semantic drift is still detected and rewritten with LF.
            drifted = target / "agents" / "docs" / "STARTUP.md"
            drifted.write_text("drifted\r\n", encoding="utf-8", newline="")
            upd2_out = io.StringIO()
            with contextlib.redirect_stdout(upd2_out):
                _bob_manage.update(target)
            self.assertIn("~ agents/docs/STARTUP.md", upd2_out.getvalue())
            self.assertNotIn(b"\r\n", drifted.read_bytes())


class SafetyTests(unittest.TestCase):
    def test_symlinked_claude_dir_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "proj"
            outside = Path(tmp) / "outside"
            (target / "agents").mkdir(parents=True)
            outside.mkdir()
            os.symlink(outside, target / ".agents")
            with self.assertRaises(SkillLayoutError):
                _skill_layout.place_skills(target, _bob_manage.templates_dir())
            self.assertEqual(list(outside.iterdir()), [])

    def test_symlinked_skills_dir_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "proj"
            outside = Path(tmp) / "outside"
            (target / "agents").mkdir(parents=True)
            (target / ".agents").mkdir()
            outside.mkdir()
            os.symlink(outside, target / ".agents" / "skills")
            with self.assertRaises(SkillLayoutError):
                _skill_layout.place_skills(target, _bob_manage.templates_dir())
            self.assertEqual(list(outside.iterdir()), [])

    def test_hostile_manifest_names_cannot_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "proj"
            victim = Path(tmp) / "victim"
            (target / "agents").mkdir(parents=True)
            victim.mkdir()
            (victim / "keep.txt").write_text("keep\n", encoding="utf-8", newline="\n")
            (target / "agents" / ".bobp-inventory").write_text(
                "".join(f".agents/skills/{n}\n" for n in ("../../victim", "/etc", "neo", ".."))
            , encoding="utf-8", newline="\n")
            self.assertEqual(_skill_layout.read_manifest(target / "agents"), {"neo"})
            _skill_layout.place_skills(target, _bob_manage.templates_dir())
            self.assertEqual((victim / "keep.txt").read_text(encoding="utf-8"), "keep\n")

    def test_manifest_symlink_or_fifo_is_ignored_without_blocking(self):
        import signal

        with tempfile.TemporaryDirectory() as tmp:
            agents = Path(tmp) / "agents"
            agents.mkdir()
            manifest = agents / ".bobp-inventory"
            os.symlink("/dev/stdin", manifest)

            def fail(*_):
                raise AssertionError("manifest read blocked")

            previous = signal.signal(signal.SIGALRM, fail)
            signal.alarm(5)
            try:
                self.assertEqual(_skill_layout.read_manifest(agents), set())
                manifest.unlink()
                os.mkfifo(manifest)
                self.assertEqual(_skill_layout.read_manifest(agents), set())
            finally:
                signal.alarm(0)
                signal.signal(signal.SIGALRM, previous)

    def test_planted_symlinks_at_write_targets_are_not_followed(self):
        """SEC-006: a cloned repo must not make install/update overwrite files elsewhere."""
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "proj"
            victims = Path(tmp) / "victims"
            victims.mkdir()
            target.mkdir()
            _install(target)
            tmp_victim = victims / "tmp"
            tmp_victim.write_text("original\n", encoding="utf-8", newline="\n")
            os.symlink(tmp_victim, target / "agents" / "..bobp-inventory.tmp")

            _update(target)

            self.assertEqual(tmp_victim.read_text(encoding="utf-8"), "original\n")

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / "agents").mkdir()
            actions = _skill_layout.place_skills(target, _bob_manage.templates_dir(), dry_run=True)
            self.assertTrue(any(a.kind == "create" for a in actions))
            self.assertFalse((target / ".claude").exists())
            self.assertFalse((target / "agents" / ".bobp-inventory").exists())


if __name__ == "__main__":
    unittest.main()
