"""Phase 2 of sprint 3: no links, legacy migration, and a real root AGENTS.md."""

import contextlib
import io
import os
import subprocess
import sys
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
    path.write_text(text, encoding="utf-8", newline="\n")


def _symlinks(root: Path) -> "list[str]":
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        for name in dirnames + filenames:
            path = Path(dirpath) / name
            if path.is_symlink():
                found.append(path.relative_to(root).as_posix())
    return sorted(found)


def _other_symlinks(root: Path) -> "list[str]":
    """Links besides the .claude/skills entries bobp makes for the skills it ships."""
    shipped = {f".claude/skills/{name}" for name, _ in _skill_layout.template_skills(_bob_manage.templates_dir())}
    return [link for link in _symlinks(root) if link not in shipped]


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
        # The project's own skill stays visible to the harnesses that could see it.
        self.assertEqual(
            _other_symlinks(self.root), [".agents/skills/myown", ".claude/skills/myown", ".cursorrules"]
        )
        self.assertTrue((self.root / ".claude" / "skills" / "myown" / "SKILL.md").is_file())
        self.assertIn("@AGENTS.md", (self.root / "GEMINI.md").read_text(encoding="utf-8"))
        self.assertEqual(os.readlink(self.root / ".cursorrules"), "/etc/hosts")
        if os.name != "nt":  # /etc/hosts is the POSIX stand-in for "somewhere outside the project"
            self.assertTrue(Path("/etc/hosts").exists())

    def test_empty_github_directory_left_by_bobp_is_removed(self):
        _update(self.root)
        self.assertFalse((self.root / ".github").exists())

    def test_github_directory_with_other_files_is_kept(self):
        _write(self.root / ".github" / "CODEOWNERS", "* @someone\n")
        _update(self.root)
        self.assertTrue((self.root / ".github" / "CODEOWNERS").is_file())
        self.assertFalse((self.root / ".github" / "copilot-instructions.md").exists())

    def test_root_agents_link_is_replaced_by_full_rules_and_old_rules_are_deleted(self):
        _update(self.root)
        agents_md = self.root / "AGENTS.md"
        self.assertTrue(agents_md.is_file() and not agents_md.is_symlink())
        text = agents_md.read_text(encoding="utf-8")
        self.assertIn("Core Operational Principles", text)
        self.assertNotIn("BOB_AGENTS", text)
        self.assertFalse((self.root / "agents" / "AGENTS.md").exists())
        self.assertFalse((self.root / "agents" / "BOB_AGENTS.md").exists())
        self.assertFalse(os.path.lexists(self.root / "agents" / "AGENT.md"))

    def test_packaged_skills_are_refreshed_and_old_copies_removed(self):
        _update(self.root)
        make = self.root / ".agents" / "skills" / "make"
        self.assertTrue(make.is_dir() and not make.is_symlink())
        self.assertNotEqual((make / "SKILL.md").read_text(encoding="utf-8"), "old make\n")
        self.assertFalse((self.root / "agents" / "skills" / "make").exists())
        self.assertIn("make", _skill_layout.read_manifest(self.root / "agents"))

    def test_project_own_files_are_left_where_they_are(self):
        _update(self.root)
        self.assertEqual(
            (self.root / "agents" / "skills" / "myown" / "SKILL.md").read_text(encoding="utf-8"), "project skill\n"
        )
        self.assertEqual((self.root / "agents" / "foo" / "SKILL.md").read_text(encoding="utf-8"), "project persona\n")
        self.assertEqual((self.root / "agents" / "foo" / "state.md").read_text(encoding="utf-8"), "foo memory\n")

    def test_persona_skill_is_deleted_and_memory_stays(self):
        _update(self.root)
        self.assertFalse((self.root / "agents" / "neo" / "SKILL.md").exists())
        self.assertEqual((self.root / "agents" / "neo" / "state.md").read_text(encoding="utf-8"), "neo memory\n")
        self.assertFalse((self.root / ".agents" / "skills" / "neo").exists())
        self.assertTrue((self.root / ".agents" / "skills" / "swe" / "SKILL.md").is_file())

    def test_chat_history_is_left_as_written(self):
        _update(self.root)
        self.assertIn("agents/skills/make/SKILL.md", (self.root / "agents" / "CHAT.md").read_text(encoding="utf-8"))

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
        outside.write_text("keep\n", encoding="utf-8", newline="\n")
        os.symlink(outside, self.root / "GEMINI.md")
        os.symlink("README.md", self.root / "CHATGPT.md")  # inside project, not agents/
        actions = _skill_layout.remove_legacy_links(self.root)
        self.assertTrue((self.root / "GEMINI.md").is_symlink())
        self.assertTrue((self.root / "CHATGPT.md").is_symlink())
        self.assertEqual(outside.read_text(encoding="utf-8"), "keep\n")
        self.assertEqual([a.kind for a in actions], ["skipped", "skipped"])

    def test_dotdot_escape_through_agents_is_not_treated_as_inside(self):
        os.symlink("agents/../../escape", self.root / "GEMINI.md")
        _skill_layout.remove_legacy_links(self.root)
        self.assertTrue(os.path.lexists(self.root / "GEMINI.md"))

    def test_real_files_and_directories_are_never_touched(self):
        for name in ("AGENT.md", "GEMINI.md", ".cursorrules", "CHATGPT.md"):
            (self.root / name).write_text("mine\n", encoding="utf-8", newline="\n")
        (self.root / ".agents").mkdir()
        (self.root / ".agents" / "keep.txt").write_text("keep\n", encoding="utf-8", newline="\n")
        _skill_layout.remove_legacy_links(self.root)
        for name in ("AGENT.md", "GEMINI.md", ".cursorrules", "CHATGPT.md"):
            self.assertEqual((self.root / name).read_text(encoding="utf-8"), "mine\n")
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
        (self.root / "agents" / "skills" / bad / "SKILL.md").write_text("x\n", encoding="utf-8", newline="\n")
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
        (self.root / "agents" / "skills" / "chat" / "SKILL.md").write_text("old chat\n", encoding="utf-8", newline="\n")
        (self.root / ".claude").mkdir()
        os.symlink("../agents/skills", self.root / ".claude" / "skills")
        _update(self.root)
        skills = self.root / ".agents" / "skills"
        self.assertTrue(skills.is_dir() and not skills.is_symlink())
        self.assertTrue((skills / "chat" / "SKILL.md").is_file())
        claude = self.root / ".claude" / "skills"
        self.assertTrue(claude.is_dir() and not claude.is_symlink())
        self.assertEqual(os.readlink(claude / "chat"), "../../.agents/skills/chat")
        self.assertEqual(_other_symlinks(self.root), [])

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

class RootRulesTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "proj"
        self.root.mkdir()

    def _capture(self, fn, *args, **kwargs) -> "tuple[int, str, str]":
        out, err, code = io.StringIO(), io.StringIO(), 0
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                fn(*args, **kwargs)
            except SystemExit as exc:
                code = int(exc.code) if exc.code is not None else 0
        return code, out.getvalue(), err.getvalue()

    def test_install_creates_all_three_root_files_no_bob_agents_and_no_notice_on_create(self):
        code, out, err = self._capture(_bob_manage.install, self.root)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(_other_symlinks(self.root), [])
        self.assertFalse((self.root / "agents" / "BOB_AGENTS.md").exists())
        self.assertFalse((self.root / "agents" / "AGENTS.md").exists())

        agents_text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("Core Operational Principles", agents_text)
        self.assertIn("bob-init", agents_text)
        self.assertIn("Delegate to Persona Subagents", agents_text)
        self.assertNotIn("BOB_AGENTS", agents_text)
        self.assertNotIn(b"\r", (self.root / "AGENTS.md").read_bytes())

        # Stub order (STORY-AGS-2 AC 1): @-free sentence, @AGENTS.md, marker.
        for name, harness in (("CLAUDE.md", "Claude Code"), ("GEMINI.md", "Gemini CLI")):
            raw = (self.root / name).read_bytes()
            self.assertNotIn(b"\r", raw)
            lines = [ln for ln in raw.decode("utf-8").splitlines() if ln.strip()]
            self.assertEqual(len(lines), 3, name)
            self.assertIn(harness, lines[0])
            self.assertIn("agents/PROJECT.md", lines[0])
            self.assertNotIn("@", lines[0])
            self.assertEqual(lines[1], "@AGENTS.md")
            self.assertIn("Installed by bobp", lines[2])

        # Pure creates never trigger an overwrite notice.
        self.assertNotIn("Replaced ", out)
        self.assertNotIn("Will replace ", out)
        # Root files are not listed in agents/.bobp-inventory (ADR-AGS-3).
        inv = (self.root / "agents" / ".bobp-inventory").read_text(encoding="utf-8")
        for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
            self.assertNotIn(name, inv)

    def test_overwrite_creates_no_bak_keeps_existing_bak_and_prints_apply_notice_in_order(self):
        _write(self.root / "CLAUDE.md", "my custom claude rules\n")
        _write(self.root / "GEMINI.md", "my custom gemini rules\n")
        _write(self.root / "CLAUDE.md.bak", "pre-existing backup\n")

        code, out, err = self._capture(_bob_manage.install, self.root)
        self.assertEqual((code, err), (0, ""))

        # Overwritten with packaged stubs, no new .bak created, existing .bak untouched.
        self.assertIn("@AGENTS.md", (self.root / "CLAUDE.md").read_text(encoding="utf-8"))
        self.assertIn("@AGENTS.md", (self.root / "GEMINI.md").read_text(encoding="utf-8"))
        self.assertEqual((self.root / "CLAUDE.md.bak").read_text(encoding="utf-8"), "pre-existing backup\n")
        self.assertFalse((self.root / "GEMINI.md.bak").exists())
        self.assertFalse((self.root / "AGENTS.md.bak").exists())

        # Root-rules lines sit last in the action list, directly above Apply complete:.
        lines = out.splitlines()
        apply_idx = next(i for i, ln in enumerate(lines) if ln.startswith("Apply complete:"))
        self.assertEqual(lines[apply_idx - 3].strip(), "+ AGENTS.md")
        self.assertEqual(lines[apply_idx - 2].strip(), "~ CLAUDE.md")
        self.assertEqual(lines[apply_idx - 1].strip(), "~ GEMINI.md")

        # Notice names ONLY replaced files (not AGENTS.md), immediately after Apply complete:
        # and before .gitignore / Codex note.
        notice_idx = next(i for i, ln in enumerate(lines) if ln.startswith("Replaced "))
        self.assertEqual(notice_idx, apply_idx + 1)
        self.assertIn("Replaced CLAUDE.md, GEMINI.md with the Bob Protocol rules.", lines[notice_idx])
        self.assertNotIn("Replaced AGENTS.md", lines[notice_idx])
        self.assertIn("If it was committed, recover your previous text from git:  git show HEAD:CLAUDE.md", out)
        self.assertIn("Keep project facts in agents/PROJECT.md (bobp never rewrites it).", out)
        self.assertIn(f"Preview this next time with: bobp update {self.root} --dry-run", out)
        codex_idx = next(i for i, ln in enumerate(lines) if ln.startswith("Note (Codex):"))
        self.assertLess(notice_idx, codex_idx)

    def test_dry_run_notice_for_update_and_install_writes_nothing_and_makes_no_git_claim(self):
        _write(self.root / "CLAUDE.md", "my claude notes\n")
        _write(self.root / "GEMINI.md", "my gemini notes\n")

        for label, fn in (
            ("update", lambda: _bob_manage.update(self.root, dry_run=True)),
            ("install", lambda: _bob_manage.install(self.root, dry_run=True)),
        ):
            with self.subTest(cmd=label):
                code, out, err = self._capture(fn)
                self.assertEqual((code, err), (0, ""))
                self.assertFalse((self.root / "agents").exists())
                self.assertEqual((self.root / "CLAUDE.md").read_text(encoding="utf-8"), "my claude notes\n")
                self.assertEqual((self.root / "GEMINI.md").read_text(encoding="utf-8"), "my gemini notes\n")

                lines = out.splitlines()
                plan_idx = next(i for i, ln in enumerate(lines) if ln.startswith("Plan:"))
                notice_idx = next(i for i, ln in enumerate(lines) if ln.startswith("Will replace "))
                self.assertEqual(notice_idx, plan_idx + 1)
                self.assertIn("Will replace CLAUDE.md, GEMINI.md with the Bob Protocol rules.", lines[notice_idx])
                self.assertIn("Commit these files first, or copy out anything you want to keep", out)
                self.assertNotIn("git show", out)
                self.assertNotIn("Run `bobp tldr`", out)
                if label == "install":
                    self.assertIn("previewing BobProtocol install", out)
                    codex_idx = next(i for i, ln in enumerate(lines) if ln.startswith("Note (Codex):"))
                    self.assertLess(notice_idx, codex_idx)

    def test_install_dry_run_over_existing_agents_refuses_with_exit_1(self):
        (self.root / "agents").mkdir()
        code, _, err = self._capture(_bob_manage.install, self.root, dry_run=True)
        self.assertEqual(code, 1)
        self.assertIn("already exists", err)

        res = subprocess.run(
            [sys.executable, "-m", "bobp.cli", "install", "--dry-run", str(self.root)],
            capture_output=True,
            text=True,
            env={**os.environ, "BOBP_NO_VERSION_CHECK": "1"},
        )
        self.assertEqual(res.returncode, 1)
        self.assertIn("already exists", res.stderr)

    def test_directory_at_root_rule_is_skipped_with_exact_message_and_exit_0(self):
        (self.root / "AGENTS.md").mkdir()
        (self.root / "AGENTS.md" / "keep.txt").write_text("keep\n", encoding="utf-8", newline="\n")

        code, out, err = self._capture(_bob_manage.install, self.root)
        self.assertEqual((code, err), (0, ""))
        self.assertTrue((self.root / "AGENTS.md" / "keep.txt").is_file())
        self.assertIn(
            "! AGENTS.md  (is a directory; rules not installed — rename it and re-run bobp update)",
            out,
        )
        self.assertTrue((self.root / "CLAUDE.md").is_file())
        self.assertTrue((self.root / "GEMINI.md").is_file())

    def test_symlink_at_root_rule_is_replaced_without_touching_target(self):
        outside = Path(self._tmp.name) / "outside_secret.md"
        _write(outside, "DO NOT TOUCH\n")
        os.symlink(outside, self.root / "CLAUDE.md")
        (self.root / "agents").mkdir()
        _write(self.root / "agents" / "AGENTS.md", "legacy\n")
        os.symlink("agents/AGENTS.md", self.root / "GEMINI.md")

        code, _, err = self._capture(_bob_manage.update, self.root)
        self.assertEqual((code, err), (0, ""))
        self.assertFalse((self.root / "CLAUDE.md").is_symlink())
        self.assertFalse((self.root / "GEMINI.md").is_symlink())
        self.assertIn("@AGENTS.md", (self.root / "CLAUDE.md").read_text(encoding="utf-8"))
        self.assertIn("@AGENTS.md", (self.root / "GEMINI.md").read_text(encoding="utf-8"))
        self.assertEqual(outside.read_text(encoding="utf-8"), "DO NOT TOUCH\n")

    def test_retired_bob_agents_md_is_deleted_on_update(self):
        _install(self.root)
        retired = self.root / "agents" / "BOB_AGENTS.md"
        _write(retired, "old rules\n")
        code, out, err = self._capture(_bob_manage.update, self.root)
        self.assertEqual((code, err), (0, ""))
        self.assertFalse(retired.exists())
        self.assertIn("  - agents/BOB_AGENTS.md", out)

    def test_crlf_checkout_is_idempotent_and_second_update_has_no_actions_or_notice(self):
        _install(self.root)
        for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
            p = self.root / name
            crlf = p.read_bytes().replace(b"\n", b"\r\n")
            p.write_bytes(crlf)

        code, out, err = self._capture(_bob_manage.update, self.root)
        self.assertEqual((code, err), (0, ""))
        self.assertIn("No changes.", out)
        self.assertNotIn("Replaced ", out)
        # CRLF bytes were not churned.
        self.assertIn(b"\r\n", (self.root / "AGENTS.md").read_bytes())

        # diff also treats CRLF-normalised root files as clean.
        diff_code, diff_out, diff_err = self._capture(_bob_manage.diff, self.root)
        self.assertEqual((diff_code, diff_err), (0, ""))
        self.assertNotIn("Files differ:", diff_out)
        self.assertNotIn("Only in template:", diff_out)


if __name__ == "__main__":
    unittest.main()
