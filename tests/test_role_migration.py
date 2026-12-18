"""Sprint 6: persona skill directories give way to role skills, safely."""

import io
import os
import shutil
import signal
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from bobp.tools import _bob_manage, _skill_layout, _subagent_layout

PERSONAS = sorted(_skill_layout.PERSONA_ROLE_SKILLS)


def _run(func, *args, **kwargs) -> "tuple[int, str, str]":
    out, err, code = io.StringIO(), io.StringIO(), 0
    with redirect_stdout(out), redirect_stderr(err):
        try:
            func(*args, **kwargs)
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue(), err.getvalue()


def _snapshot(root: Path) -> "dict[str, str]":
    found = {}
    for dirpath, dirnames, filenames in os.walk(root):
        for name in dirnames + filenames:
            path = Path(dirpath) / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                found[rel] = "link:" + os.readlink(path)
            elif path.is_file():
                found[rel] = path.read_bytes().decode("utf-8", "replace")
            else:
                found[rel] = "other"
    return found


class _Project(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root = self.tmp / "proj"
        self.root.mkdir()
        self.assertEqual(_run(_bob_manage.install, self.root)[0], 0)
        self.skills = self.root / ".agents" / "skills"
        self.manifest = self.root / "agents" / ".bobp-inventory"

    def make_sprint5(self, names=PERSONAS):
        """Add the bobp-owned persona skill directories an older version installed."""
        for name in names:
            (self.skills / name).mkdir()
            (self.skills / name / "SKILL.md").write_text("old persona skill\n", encoding="utf-8", newline="\n")
        _skill_layout.write_manifest(
            self.root / "agents", _skill_layout.read_manifest(self.root / "agents") | set(names)
        )


class RemovalTests(_Project):
    def test_owned_persona_dirs_are_removed_and_pruned_from_the_manifest(self):
        self.make_sprint5()
        code, out, _ = _run(_bob_manage.update, self.root)
        self.assertEqual(code, 0)
        for name in PERSONAS:
            self.assertFalse((self.skills / name).exists(), name)
            self.assertIn(f"  - .agents/skills/{name}", out)
        self.assertFalse(_skill_layout.read_manifest(self.root / "agents") & set(PERSONAS))
        self.assertEqual(len([p for p in self.skills.iterdir()]), 34)
        self.assertIn("No changes.", _run(_bob_manage.update, self.root)[1])

    def test_dry_run_previews_removal_and_writes_nothing(self):
        self.make_sprint5()
        before = _snapshot(self.root)
        code, out, _ = _run(_bob_manage.update, self.root, dry_run=True)
        self.assertEqual(code, 0)
        self.assertIn("  - .agents/skills/neo", out)
        self.assertIn("10 to destroy", out)
        self.assertEqual(_snapshot(self.root), before)

    def test_persona_names_are_removed_whatever_they_are_without_following_links(self):
        outside = self.tmp / "outside"
        outside.mkdir()
        (outside / "SKILL.md").write_text("outside\n", encoding="utf-8", newline="\n")
        (self.skills / "neo").mkdir()
        (self.skills / "neo" / "SKILL.md").write_text("not in the manifest\n", encoding="utf-8", newline="\n")
        os.symlink(outside, self.skills / "trin")
        (self.skills / "mouse").write_text("a file\n", encoding="utf-8", newline="\n")
        self.assertEqual(_run(_bob_manage.update, self.root)[0], 0)
        for name in ("neo", "trin", "mouse"):
            self.assertFalse(os.path.lexists(self.skills / name), name)
        self.assertEqual((outside / "SKILL.md").read_text(encoding="utf-8"), "outside\n")

    def test_update_paves_over_everything_bobp_ships_and_keeps_memory(self):
        outside = self.tmp / "outside"
        outside.write_text("outside\n", encoding="utf-8", newline="\n")
        keep = {
            "agents/neo/state.md": "neo memory\n",
            "agents/neo/notes.md": "neo notes\n",
            "agents/oracle/lessons.md": "lessons\n",
            "agents/oracle/memory.md": "memory\n",
            "agents/CHAT.md": "chat history\n",
            "agents/chat_archive/old.md": "archive\n",
            "agents/PROJECT.md": "via: disabled\n",
            ".agents/skills/mine/SKILL.md": "my own skill\n",
            ".claude/agents/mine.md": "my own subagent\n",
        }
        paved = (
            ".agents/skills/make/SKILL.md",
            ".claude/agents/neo.md",
            ".codex/agents/neo.toml",
            ".gemini/agents/neo.md",
            "CLAUDE.md",
            "GEMINI.md",
            "agents/bob/HELP.md",
            "agents/docs/STARTUP.md",
            "AGENTS.md",
            "agents/templates/_template_task.md",
        )
        original = {rel: (self.root / rel).read_text(encoding="utf-8") for rel in paved}
        for rel, text in keep.items():
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text(text, encoding="utf-8", newline="\n")
        for rel in paved:
            (self.root / rel).write_text("stale or edited\n", encoding="utf-8", newline="\n")
        # Nothing bobp ships is skipped because the manifests are gone or a link sits there.
        self.manifest.unlink()
        linked = self.root / ".agents" / "skills" / "chat" / "SKILL.md"
        shutil.rmtree(linked.parent)
        os.symlink(self.tmp, linked.parent)
        (self.root / "agents" / "bob" / "HELP.md").unlink()
        os.symlink(outside, self.root / "agents" / "bob" / "HELP.md")

        code, out, err = _run(_bob_manage.update, self.root)

        self.assertEqual((code, err), (0, ""))
        self.assertNotIn("not installed by bobp", out)
        for rel, text in original.items():
            self.assertEqual((self.root / rel).read_text(encoding="utf-8"), text, rel)
        for rel, text in keep.items():
            if rel == "agents/CHAT.md":
                self.assertIn("chat history", (self.root / rel).read_text(encoding="utf-8"))
            else:
                self.assertEqual((self.root / rel).read_text(encoding="utf-8"), text, rel)
        self.assertTrue(linked.is_file() and not linked.parent.is_symlink())
        self.assertEqual(outside.read_text(encoding="utf-8"), "outside\n")

    def test_skills_bobp_no_longer_ships_are_removed(self):
        (self.skills / "retired").mkdir()
        _skill_layout.write_manifest(
            self.root / "agents", _skill_layout.read_manifest(self.root / "agents") | {"retired"}
        )
        self.assertEqual(_run(_bob_manage.update, self.root)[0], 0)
        self.assertFalse((self.skills / "retired").exists())

    def test_links_inside_a_removed_directory_are_not_followed(self):
        victim = self.tmp / "victim"
        victim.mkdir()
        (victim / "keep").write_text("keep\n", encoding="utf-8", newline="\n")
        self.make_sprint5(["neo"])
        os.symlink(victim, self.skills / "neo" / "link")
        self.assertEqual(_run(_bob_manage.update, self.root)[0], 0)
        self.assertEqual((victim / "keep").read_text(encoding="utf-8"), "keep\n")

    def test_diff_and_pull_work_on_a_project_not_yet_migrated(self):
        self.make_sprint5()
        code, out, err = _run(_bob_manage.diff, self.root)
        self.assertEqual((code, err), (0, ""))
        with patch.object(_bob_manage, "find_project_root", return_value=self.root):
            src = self.tmp / "src"
            src.mkdir()
            self.assertEqual(_run(_bob_manage.pull, src)[0], 0)


    def test_update_leaves_everything_outside_the_project_alone(self):
        home = self.tmp / "home"
        (home / ".codex" / "skills").mkdir(parents=True)
        (home / ".codex" / "config.toml").write_text("mine\n", encoding="utf-8", newline="\n")
        os.symlink(self.root / "agents" / "neo", home / ".codex" / "skills" / "neo")
        before = _snapshot(home)
        with patch.dict(os.environ, {"HOME": str(home), "CODEX_HOME": str(home / ".codex")}):
            self.assertEqual(_run(_bob_manage.update, self.root)[0], 0)
        self.assertEqual(_snapshot(home), before)


class PackageTests(_Project):
    def test_every_packaged_file_is_installed(self):
        tmpl = _bob_manage.templates_dir()
        for path in (tmpl / "agents").rglob("*"):
            rel = path.relative_to(tmpl / "agents")
            if not path.is_file() or rel.parts[0] == "skills" or "evals" in rel.parts:
                continue
            if path.name == "PERSONA.md":
                self.assertTrue((self.root / ".claude" / "agents" / f"{rel.parts[0]}.md").is_file())
            else:
                self.assertTrue((self.root / "agents" / rel).is_file(), rel.as_posix())

    def test_old_instructions_and_dropped_files_are_destroyed(self):
        old = (
            "agents/BOB_AGENTS.md",
            "agents/DOCUMENTATION_INDEX.md",
            "agents/oracle/.archive_COMMANDS.md",
            "agents/_CORE_PROTOCOL.md",
            "agents/templates/_template_context.md",
            "agents/tools/neo_mcp.md",
            "agents/neo/SKILL.md",
            "agents/skills/loops/SKILL.md",
            ".agents/skills/loops/SKILL.md",
            "agents/templates/dropped_later.md",
        )
        mine = ("agents/neo/context.md", "agents/tools/mine.py", "agents/templates/mine.md")
        for rel in old + mine:
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text("old\n", encoding="utf-8", newline="\n")
        manifest = self.manifest
        manifest.write_text(
            manifest.read_text(encoding="utf-8")
            + "agents/templates/dropped_later.md\nagents/neo/state.md\n../outside\nagents/../x\n"
        , encoding="utf-8", newline="\n")
        outside = self.tmp / "outside"
        outside.write_text("outside\n", encoding="utf-8", newline="\n")
        self.assertEqual(_run(_bob_manage.update, self.root)[0], 0)
        for rel in old:
            self.assertFalse((self.root / rel).exists(), rel)
        for rel in mine + ("agents/neo/state.md",):
            self.assertTrue((self.root / rel).is_file(), rel)
        self.assertTrue(outside.is_file())


class HostileTreeTests(_Project):
    def assert_aborts_without_writing(self):
        before = _snapshot(self.tmp)

        def fail(*_):
            raise AssertionError("blocked")

        previous = signal.signal(signal.SIGALRM, fail)
        signal.alarm(20)
        try:
            for dry_run in (True, False):
                code, _, err = _run(_bob_manage.update, self.root, dry_run=dry_run)
                self.assertEqual(code, 1)
                self.assertIn("Error:", err)
            self.assertEqual(_run(_bob_manage.install, self.root, force=True)[0], 1)
        finally:
            signal.alarm(0)
            signal.signal(signal.SIGALRM, previous)
        self.assertEqual(_snapshot(self.tmp).keys(), before.keys())

    def test_symlinked_manifest(self):
        victim = self.tmp / "victim"
        victim.write_text("neo\n", encoding="utf-8", newline="\n")
        self.manifest.unlink()
        os.symlink(victim, self.manifest)
        self.assert_aborts_without_writing()
        self.assertEqual(victim.read_text(encoding="utf-8"), "neo\n")

    def test_fifo_manifest(self):
        self.manifest.unlink()
        os.mkfifo(self.manifest)
        self.assert_aborts_without_writing()

    def test_oversized_manifest(self):
        self.manifest.write_text("neo\n" * 20000, encoding="utf-8", newline="\n")
        self.assertEqual(_skill_layout.read_manifest(self.root / "agents"), set())
        self.assert_aborts_without_writing()

    def test_symlinked_skills_directory(self):
        outside = self.tmp / "outside"
        shutil.move(self.skills, outside)
        os.symlink(outside, self.skills)
        self.assert_aborts_without_writing()

    def test_symlinked_harness_directory_aborts_before_any_removal(self):
        self.make_sprint5(["neo"])
        outside = self.tmp / "outside"
        shutil.move(self.root / ".gemini", outside)
        os.symlink(outside, self.root / ".gemini")
        self.assert_aborts_without_writing()
        self.assertTrue((self.skills / "neo").is_dir())


class PersonaSourceTests(unittest.TestCase):
    def _template(self, tmp: str) -> Path:
        tmpl = Path(tmp) / "templates"
        shutil.copytree(_bob_manage.templates_dir(), tmpl)
        return tmpl

    def test_bad_persona_source_names_the_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmpl = self._template(tmp)
            persona = tmpl / "agents" / "neo" / "PERSONA.md"
            persona.write_text("no frontmatter\n", encoding="utf-8", newline="\n")
            with self.assertRaisesRegex(ValueError, r"neo/PERSONA\.md"):
                _subagent_layout.compile_subagents(tmpl)
            persona.unlink()
            os.symlink("/etc/hosts", persona)
            with self.assertRaisesRegex(ValueError, "symlink"):
                _subagent_layout.compile_subagents(tmpl)


if __name__ == "__main__":
    unittest.main()
