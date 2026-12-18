"""bobp update removes what the old `make install_bob` left in a project root."""

import io
import os
import stat
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from bobp.tools import _bob_manage
from bobp.tools._old_makefiles import remove_old_makefiles

BOB = "ifdef MKF_ACTIVE\ninstall_bob:\n\techo\nendif\ntest:\n\t./agents/tools/mkf.py $@\n"
MINE = "build:\n\techo mine\n"


class OldMakefileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, **files):
        for name, text in files.items():
            (self.root / name.replace("_", ".")).write_text(text, encoding="utf-8", newline="\n")

    def tree(self):
        return {p.name: p.read_text(encoding="utf-8") for p in self.root.iterdir() if p.is_file()}

    def apply(self):
        planned = remove_old_makefiles(self.root, dry_run=True)
        before = self.tree()
        self.assertEqual(self.tree(), before)
        applied = remove_old_makefiles(self.root)
        self.assertEqual(applied, planned)
        self.assertEqual(remove_old_makefiles(self.root, dry_run=True), [a for a in applied if a.kind == "skipped"])
        return applied

    def test_makefile_bob_and_its_include_line_are_removed_and_mode_is_kept(self):
        self.write(Makefile_bob=BOB, Makefile="include Makefile.bob\n" + MINE)
        os.chmod(self.root / "Makefile", 0o644)
        self.apply()
        self.assertEqual(self.tree(), {"Makefile": MINE})
        self.assertEqual(stat.S_IMODE(os.stat(self.root / "Makefile").st_mode), 0o644)

    def test_bobp_makefile_is_deleted(self):
        self.write(Makefile=BOB)
        self.apply()
        self.assertEqual(self.tree(), {})

    def test_renamed_project_makefile_is_restored(self):
        self.write(Makefile=BOB, Makefile_prj=MINE)
        self.apply()
        self.assertEqual(self.tree(), {"Makefile": MINE})

    def test_project_files_are_left_alone(self):
        self.write(Makefile=MINE + "# MKF_ACTIVE is mentioned\n", Makefile_prj="other:\n")
        before = self.tree()
        self.assertEqual(self.apply(), [])
        self.assertEqual(self.tree(), before)

    def test_unrecognised_makefile_bob_and_its_include_are_kept(self):
        self.write(Makefile_bob="mine:\n", Makefile="include Makefile.bob\n" + MINE)
        before = self.tree()
        self.assertEqual([a.kind for a in self.apply()], ["skipped"])
        self.assertEqual(self.tree(), before)

    def test_links_are_never_followed(self):
        outside = self.root / "elsewhere"
        outside.write_text(BOB, encoding="utf-8", newline="\n")
        os.symlink(outside, self.root / "Makefile")
        self.assertEqual(remove_old_makefiles(self.root), [])
        self.assertTrue((self.root / "Makefile").is_symlink())
        self.assertEqual(outside.read_text(encoding="utf-8"), BOB)

    def test_update_runs_the_cleanup(self):
        with redirect_stdout(io.StringIO()):
            _bob_manage.install(self.root)
        self.write(Makefile_bob=BOB, Makefile="include Makefile.bob\n" + MINE)
        out = io.StringIO()
        with redirect_stdout(out):
            _bob_manage.update(self.root)
        self.assertIn("  - Makefile.bob", out.getvalue())
        self.assertEqual((self.root / "Makefile").read_text(encoding="utf-8"), MINE)


if __name__ == "__main__":
    unittest.main()
