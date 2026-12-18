"""Tests for bobp tldr: file discovery with git, TLDR block parsing."""

import io
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from bobp.tools import tldr

WITH_TLDR = '''"""Module docstring."""

One-line summary of the module.

TLDR:
    First line of the block.
    Second line of the block.

Rest of the file.
'''


class DiscoverFilesTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for rel in ("a.py", "b.md", "data.json", "ignored/c.py", ".hidden/d.md", "build/e.py"):
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text("x\n", encoding="utf-8", newline="\n")
        os.symlink("/etc/hosts", self.root / "link.md")

    def names(self):
        return [Path(f).relative_to(self.root).as_posix() for f in tldr.discover_files(self.root)]

    def test_git_repository_lists_tracked_and_unignored_files_only(self):
        (self.root / ".gitignore").write_text("ignored/\nbuild/\n", encoding="utf-8", newline="\n")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.assertEqual(self.names(), [".hidden/d.md", "a.py", "b.md"])

    def test_without_git_the_tree_is_walked_and_links_are_not_followed(self):
        with patch.object(tldr, "find_tool", return_value=None):
            self.assertEqual(self.names(), [".hidden/d.md", "a.py", "b.md", "ignored/c.py"])


class MainTests(unittest.TestCase):
    def test_prints_blocks_for_the_project_in_the_current_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "agents").mkdir()
            (root / "has.py").write_text(WITH_TLDR, encoding="utf-8", newline="\n")
            (root / "none.md").write_text("# Nothing here\n", encoding="utf-8", newline="\n")
            out = io.StringIO()
            with patch.object(tldr, "find_project_root", return_value=root), \
                    patch.object(tldr, "discover_files",
                                 return_value=[str(root / "has.py"), str(root / "none.md")]), \
                    redirect_stdout(out):
                tldr.main([])

        text = out.getvalue()
        self.assertIn("has.py:\nOne-line summary of the module.\nTLDR:\n    First line of the block.", text)
        self.assertNotIn("none.md", text)

    def test_no_files_explains_what_happened(self):
        err = io.StringIO()
        with patch.object(tldr, "find_project_root", return_value=Path("/p")), \
                patch.object(tldr, "discover_files", return_value=[]), redirect_stderr(err):
            with self.assertRaises(SystemExit):
                tldr.main([])
        self.assertIn("no .py or .md files", err.getvalue())


if __name__ == "__main__":
    unittest.main()
