"""Files bobp writes get ordinary permissions; earlier owner-only ones are repaired."""

import io
import os
import stat
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from bobp.tools import _bob_manage
from bobp.tools._common import write_text_safely

CHECK = (
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    "agents/docs/STARTUP.md",
    "agents/templates/_template_task.md",
    "agents/.bobp-inventory",
    "agents/PROJECT.md",
    "agents/CHAT.md",
    "agents/oracle/lessons.md",
    "agents/neo/state.md",
    ".claude/agents/neo.md",
    ".agents/skills/make/SKILL.md",
)


def _mode(path: Path) -> int:
    return stat.S_IMODE(os.lstat(path).st_mode)


def _run(func, *args, **kwargs) -> str:
    out = io.StringIO()
    with redirect_stdout(out):
        func(*args, **kwargs)
    return out.getvalue()


class PermissionTests(unittest.TestCase):
    def setUp(self):
        previous = os.umask(0o022)
        self.addCleanup(os.umask, previous)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_new_files_follow_the_umask_and_existing_ones_keep_their_mode(self):
        path = self.root / "f"
        write_text_safely(path, "a")
        self.assertEqual(_mode(path), 0o644)
        os.chmod(path, 0o640)
        write_text_safely(path, "b")
        self.assertEqual((_mode(path), path.read_text(encoding="utf-8")), (0o640, "b"))
        self.assertEqual(list(self.root.glob(".*.tmp")), [])

    def test_install_writes_readable_files(self):
        _run(_bob_manage.install, self.root)
        for rel in CHECK:
            self.assertEqual(_mode(self.root / rel), 0o644, rel)

    def test_update_repairs_owner_only_files_once_without_touching_contents(self):
        _run(_bob_manage.install, self.root)
        mine = self.root / "agents" / "neo" / "private-notes.md"
        mine.write_text("mine\n", encoding="utf-8", newline="\n")
        for rel in CHECK:
            os.chmod(self.root / rel, 0o600)
        os.chmod(mine, 0o600)
        state = (self.root / "agents" / "neo" / "state.md").read_text(encoding="utf-8")

        plan = _run(_bob_manage.update, self.root, dry_run=True)
        self.assertEqual(_mode(self.root / "AGENTS.md"), 0o600)
        applied = _run(_bob_manage.update, self.root)

        for rel in CHECK:
            self.assertIn(f"~ {rel}  (permissions 600 -> 644)", plan)
            self.assertIn(f"~ {rel}  (permissions 600 -> 644)", applied)
            self.assertEqual(_mode(self.root / rel), 0o644, rel)
        self.assertEqual((self.root / "agents" / "neo" / "state.md").read_text(encoding="utf-8"), state)
        self.assertEqual(_mode(mine), 0o600)
        self.assertIn("No changes.", _run(_bob_manage.update, self.root))

    def test_an_owner_only_umask_is_respected(self):
        os.umask(0o077)
        _run(_bob_manage.install, self.root)
        self.assertEqual(_mode(self.root / "AGENTS.md"), 0o600)
        self.assertIn("No changes.", _run(_bob_manage.update, self.root))


if __name__ == "__main__":
    unittest.main()
