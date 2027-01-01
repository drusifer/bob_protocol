import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import bobp
from bobp.tools import _bob_manage


def _install(target: Path, **kwargs) -> None:
    """install() with the real (global-state-touching) skill-link setup mocked out."""
    _bob_manage.install(target, **kwargs)


class InstallTests(unittest.TestCase):
    def test_install_creates_real_skill_files_and_blank_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)

            self.assertTrue((target / ".agents" / "skills" / "prompt" / "SKILL.md").is_file())
            self.assertFalse((target / ".agents" / "skills" / "prompt" / "SKILL.md.txt").exists())
            self.assertFalse(list((target / "agents").rglob("*.txt")))
            self.assertFalse(list((target / ".claude").rglob("*.txt")))

            chat = (target / "agents" / "CHAT.md").read_text(encoding="utf-8")
            self.assertIn("Chat Message Template", chat)

            lessons = (target / "agents" / "oracle" / "lessons.md").read_text(encoding="utf-8")
            self.assertNotIn("2026-05-06", lessons)  # no leaked project-specific history

            project_md = (target / "agents" / "PROJECT.md").read_text(encoding="utf-8")
            self.assertIn(f"# Project: {target.resolve().name}", project_md)
            self.assertIn("## Working rules", project_md)
            self.assertFalse((target / "agents" / "PROJECT.md.template").exists())

    def test_install_does_not_touch_the_target_projects_makefile(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            self.assertFalse((target / "Makefile").exists())

    def test_install_refuses_to_clobber_an_existing_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            (target / "agents" / "CHAT.md").write_text("real history, do not destroy\n", encoding="utf-8", newline="\n")

            with self.assertRaises(SystemExit):
                _install(target)

            self.assertEqual(
                (target / "agents" / "CHAT.md").read_text(encoding="utf-8"), "real history, do not destroy\n"
            )

    def test_install_force_reinstalls_and_keeps_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            (target / "agents" / "CHAT.md").write_text("real history\n", encoding="utf-8", newline="\n")
            (target / "agents" / "neo" / "state.md").write_text("real state\n", encoding="utf-8", newline="\n")
            (target / "agents" / "bob" / "HELP.md").write_text("old help\n", encoding="utf-8", newline="\n")

            _install(target, force=True)

            self.assertIn("real history", (target / "agents" / "CHAT.md").read_text(encoding="utf-8"))
            self.assertEqual((target / "agents" / "neo" / "state.md").read_text(encoding="utf-8"), "real state\n")
            self.assertNotEqual((target / "agents" / "bob" / "HELP.md").read_text(encoding="utf-8"), "old help\n")

    def test_install_errors_on_missing_target(self):
        with self.assertRaises(SystemExit):
            _install(Path("/nonexistent/definitely/not/a/real/path"))


class UpdateTests(unittest.TestCase):
    def test_update_refreshes_skills_but_preserves_state_and_chat(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)

            # Simulate real accumulated project history since the install.
            state_file = target / "agents" / "neo" / "state.md"
            state_file.write_text("## Current Task\nreal in-progress work\n", encoding="utf-8", newline="\n")
            chat_file = target / "agents" / "CHAT.md"
            chat_file.write_text("real chat history\n", encoding="utf-8", newline="\n")
            skill_file = target / ".agents" / "skills" / "swe" / "SKILL.md"
            skill_file.write_text("stale persona content from an older bobp version\n", encoding="utf-8", newline="\n")

            _bob_manage.update(target)

            self.assertEqual(state_file.read_text(encoding="utf-8"), "## Current Task\nreal in-progress work\n")
            self.assertEqual(chat_file.read_text(encoding="utf-8"), "real chat history\n")
            self.assertIn("Software Engineering Role Skill", skill_file.read_text(encoding="utf-8"))  # refreshed from template
            self.assertTrue((target / ".agents" / "skills" / "make" / "SKILL.md").is_file())
            self.assertFalse(list((target / "agents").rglob("*.txt")))

    def test_update_refuses_to_downgrade_a_newer_install_unless_forced(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            inventory = target / "agents" / ".bobp-inventory"
            lines = inventory.read_text(encoding="utf-8").splitlines()
            lines[0] = "version: 99.0.0"
            inventory.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
            state_file = target / "agents" / "neo" / "state.md"
            state_file.write_text("keep\n", encoding="utf-8", newline="\n")

            for dry_run in (False, True):
                with self.subTest(dry_run=dry_run), self.assertRaises(SystemExit) as raised:
                    _bob_manage.update(target, dry_run=dry_run)
                self.assertEqual(raised.exception.code, 1)
            self.assertEqual(inventory.read_text(encoding="utf-8").splitlines()[0], "version: 99.0.0")

            _bob_manage.update(target, force=True)
            self.assertEqual(inventory.read_text(encoding="utf-8").splitlines()[0], f"version: {bobp.__version__}")
            self.assertEqual(state_file.read_text(encoding="utf-8"), "keep\n")

    def test_update_allows_same_older_or_unrecorded_versions(self):
        for recorded in (bobp.__version__, "0.0.1", "not-a-version", None):
            with self.subTest(recorded=recorded), tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp)
                _install(target)
                inventory = target / "agents" / ".bobp-inventory"
                lines = inventory.read_text(encoding="utf-8").splitlines()
                lines[0] = f"version: {recorded}" if recorded else "no version line"
                inventory.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
                _bob_manage.update(target)

    def test_update_initialises_state_when_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            state_file = target / "agents" / "neo" / "state.md"
            state_file.unlink()

            _bob_manage.update(target)

            self.assertTrue(state_file.exists())


    def test_update_converts_an_older_docs_layout_project_in_place(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            agents_dir = target / "agents"
            # An older project kept each persona's SKILL.md beside its memory, in <name>.docs/.
            for state in sorted(agents_dir.glob("*/state.md")):
                persona = state.parent
                persona.rename(agents_dir / f"{persona.name}.docs")
                (agents_dir / f"{persona.name}.docs" / "SKILL.md").write_text("stale\n", encoding="utf-8", newline="\n")
            (agents_dir / "neo.docs" / "state.md").write_text("real in-progress work\n", encoding="utf-8", newline="\n")

            with redirect_stdout(io.StringIO()):
                _bob_manage.update(target)

            self.assertFalse(list(agents_dir.glob("*.docs")))
            self.assertEqual(
                (agents_dir / "neo" / "state.md").read_text(encoding="utf-8"), "real in-progress work\n"
            )
            self.assertIn(
                "Software Engineering Role Skill",
                (target / ".agents" / "skills" / "swe" / "SKILL.md").read_text(encoding="utf-8"),
            )


class LeftoverDocsFolderTests(unittest.TestCase):
    """`<name>.docs/` folders beside an existing `agents/<name>/` are removed by an update."""

    def test_old_folder_is_removed_when_the_new_one_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            agents_dir = target / "agents"
            (agents_dir / "neo" / "state.md").write_text("current work\n", encoding="utf-8", newline="\n")
            (agents_dir / "neo.docs").mkdir()
            (agents_dir / "neo.docs" / "state.md").write_text("old work\n", encoding="utf-8", newline="\n")
            (agents_dir / "neo.docs" / "SKILL.md").write_text("stale\n", encoding="utf-8", newline="\n")
            (agents_dir / "cypher.docs").mkdir()
            (agents_dir / "cypher.docs" / "state.md").write_text("# Agent State Template\n", encoding="utf-8", newline="\n")

            out = io.StringIO()
            with redirect_stdout(out):
                _bob_manage.update(target)

            self.assertFalse(list(agents_dir.glob("*.docs")))
            self.assertEqual((agents_dir / "neo" / "state.md").read_text(encoding="utf-8"), "current work\n")
            self.assertFalse((agents_dir / "neo" / "SKILL.md").exists())
            self.assertFalse((agents_dir / "neo" / "legacy-docs").exists())
            self.assertIn("Removed agents/neo.docs/", out.getvalue())


class PullTests(unittest.TestCase):
    def test_pull_copies_only_files_already_present_at_destination(self):
        with tempfile.TemporaryDirectory() as src_tmp, tempfile.TemporaryDirectory() as dst_tmp:
            src, dst = Path(src_tmp), Path(dst_tmp)
            _install(src)
            _install(dst)

            (src / ".agents" / "skills" / "swe" / "SKILL.md").write_text("updated persona text\n", encoding="utf-8", newline="\n")
            (src / "AGENTS.md").write_text("updated root agents rules\n", encoding="utf-8", newline="\n")
            (src / "CLAUDE.md").write_text("peer claude stub\n", encoding="utf-8", newline="\n")
            dst_claude_before = (dst / "CLAUDE.md").read_text(encoding="utf-8")
            new_file = src / ".agents" / "skills" / "chat" / "brand_new_file.md"
            new_file.write_text("should not be pulled in\n", encoding="utf-8", newline="\n")

            with patch.object(_bob_manage, "find_project_root", return_value=dst):
                _bob_manage.pull(src)

            self.assertEqual(
                (dst / ".agents" / "skills" / "swe" / "SKILL.md").read_text(encoding="utf-8"),
                "updated persona text\n",
            )
            self.assertEqual(
                (dst / "AGENTS.md").read_text(encoding="utf-8"),
                "updated root agents rules\n",
            )
            self.assertEqual(
                (dst / "CLAUDE.md").read_text(encoding="utf-8"),
                dst_claude_before,
            )
            self.assertFalse(
                (dst / ".agents" / "skills" / "chat" / "brand_new_file.md").exists()
            )


class CleanTests(unittest.TestCase):
    def test_clean_resets_state_and_chat_to_templates(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            (target / "agents" / "neo" / "state.md").write_text("real work in progress\n", encoding="utf-8", newline="\n")
            (target / "agents" / "CHAT.md").write_text("real chat history\n", encoding="utf-8", newline="\n")

            with patch("subprocess.run") as run:
                with patch.object(_bob_manage, "find_project_root", return_value=target):
                    _bob_manage.clean(yes=True)

            self.assertIn(
                "Not started", (target / "agents" / "neo" / "state.md").read_text(encoding="utf-8")
            )
            self.assertNotIn(
                "RUBRIC-START", (target / "agents" / "neo" / "state.md").read_text(encoding="utf-8")
            )
            chat = (target / "agents" / "CHAT.md").read_text(encoding="utf-8")
            self.assertIn(
                "Chat Log Format", chat
            )
            self.assertNotIn("RUBRIC-START", chat)


class DiffTests(unittest.TestCase):
    def test_diff_reports_modified_and_missing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            _install(target)
            (target / ".agents" / "skills" / "swe" / "SKILL.md").write_text("locally modified\n", encoding="utf-8", newline="\n")
            (target / "AGENTS.md").write_text("modified root rules\n", encoding="utf-8", newline="\n")
            (target / "GEMINI.md").unlink()
            import shutil

            shutil.rmtree(target / "agents" / "templates")

            buf = io.StringIO()
            with redirect_stdout(buf):
                _bob_manage.diff(target)

            output = buf.getvalue()
            self.assertIn("Files differ: .agents/skills/swe/SKILL.md", output)
            self.assertIn("Files differ: AGENTS.md", output)
            self.assertIn("Only in template: GEMINI.md", output)
            self.assertNotIn("BOB_AGENTS.md", output)
            self.assertIn("Only in template: agents/templates/", output)


class InstallCliIntegrationTests(unittest.TestCase):
    """Runs the real `bobp install` CLI end-to-end to catch wiring bugs the unit tests
    above can't see: argparse plumbing, module dispatch, the templates_dir() lookup."""

    def test_install_via_the_real_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            # CODEX_HOME is redirected so the real setup_agent_links run can't
            # repoint the developer's own ~/.codex skills / MCP config at tmp.
            env = {**os.environ, "CODEX_HOME": str(target / ".codex-home")}
            result = subprocess.run(
                [sys.executable, "-m", "bobp.cli", "install", str(target)],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((target / ".agents" / "skills" / "prompt" / "SKILL.md").is_file())
            self.assertTrue((target / "AGENTS.md").is_file())
            self.assertTrue((target / "CLAUDE.md").is_file())
            self.assertTrue((target / "GEMINI.md").is_file())
            self.assertFalse((target / "agents" / "BOB_AGENTS.md").exists())

    def test_install_dry_run_via_cli_writes_nothing_and_skips_tldr_hint(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            (target / "CLAUDE.md").write_text("existing claude\n", encoding="utf-8", newline="\n")
            env = {**os.environ, "CODEX_HOME": str(target / ".codex-home"), "BOBP_NO_VERSION_CHECK": "1"}
            result = subprocess.run(
                [sys.executable, "-m", "bobp.cli", "install", "--dry-run", str(target)],
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("previewing BobProtocol install", result.stdout)
            self.assertIn("Will replace CLAUDE.md", result.stdout)
            self.assertNotIn("Run `bobp tldr`", result.stdout)
            self.assertFalse((target / "agents").exists())
            self.assertEqual((target / "CLAUDE.md").read_text(encoding="utf-8"), "existing claude\n")


if __name__ == "__main__":
    unittest.main()
