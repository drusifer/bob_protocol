"""Tests for Drop-and-Drain leader election in bobp.tools.chat."""

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from bobp.tools import chat, chat_diagram

REPO_ROOT = str(Path(__file__).resolve().parent.parent)


def _chat_env() -> dict[str, str]:
    env = {**os.environ, "BOBP_NO_VERSION_CHECK": "1"}
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = REPO_ROOT if not existing else f"{REPO_ROOT}{os.pathsep}{existing}"
    return env


def _run_chat(
    proj: Path,
    message: str,
    *,
    persona: str = "Neo",
    cmd: str = "chat",
    to: str = "all",
    timeout: float = 15.0,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "bobp.tools.chat",
            message,
            "--persona",
            persona,
            "--cmd",
            cmd,
            "--to",
            to,
        ],
        cwd=proj,
        env=_chat_env(),
        capture_output=True,
        text=True,
        timeout=timeout,
    )


class ChatLeaderElectionTests(unittest.TestCase):
    def _make_project(self, root: Path, *, create_chat: bool = True) -> Path:
        agents = root / "agents"
        agents.mkdir(parents=True, exist_ok=True)
        chat_md = agents / "CHAT.md"
        if create_chat:
            chat_md.write_text("# Chat Log\n", encoding="utf-8", newline="\n")
        return chat_md

    def _symlink_or_skip(self, src: "Path | str", dst: Path) -> None:
        try:
            os.symlink(src, dst)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks not available")

    def test_ten_concurrent_subprocesses_drop_and_drain_cleanly(self):
        personas = [
            "Bob", "Cypher", "Morpheus", "Mouse", "Neo",
            "Oracle", "Smith", "Switch", "Tank", "Trin",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            chat_md = self._make_project(proj)
            diagram_md = proj / "agents" / "CHAT.diagram.md"
            inbox_dir = proj / "agents" / chat.INBOX_DIR_NAME

            tokens = [f"CONC-MSG-{i:02d}" for i in range(10)]
            procs = [
                subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "bobp.tools.chat",
                        f"Warm boot greeting {tokens[i]}",
                        "--persona",
                        personas[i],
                        "--cmd",
                        "greeting",
                        "--to",
                        "all",
                    ],
                    cwd=proj,
                    env=_chat_env(),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                for i in range(10)
            ]

            for idx, proc in enumerate(procs):
                stdout, stderr = proc.communicate(timeout=60)
                self.assertEqual(
                    proc.returncode,
                    0,
                    f"proc {idx} failed (rc={proc.returncode}): stdout={stdout!r} stderr={stderr!r}",
                )
                self.assertIn("Appended to", stdout)

            chat_text = chat_md.read_text(encoding="utf-8")
            entries = chat_diagram.parse_entries(chat_text)
            self.assertEqual(len(entries), 10, f"expected 10 parsed entries, got:\n{chat_text}")
            for token in tokens:
                self.assertEqual(
                    chat_text.count(token),
                    1,
                    f"expected {token} exactly once in CHAT.md",
                )

            self.assertTrue(diagram_md.is_file())
            diagram_text = diagram_md.read_text(encoding="utf-8")
            self.assertIn("sequenceDiagram", diagram_text)
            diagram_unwrapped = diagram_text.replace("<br/>", "")
            for token in tokens:
                self.assertIn(token, diagram_unwrapped)

            self.assertFalse(inbox_dir.exists(), ".chat-inbox should be cleaned up after drain")

    def test_orphan_crash_recovery_drains_in_timestamp_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            chat_md = self._make_project(proj)
            diagram_md = proj / "agents" / "CHAT.diagram.md"
            inbox_dir = proj / "agents" / chat.INBOX_DIR_NAME
            inbox_dir.mkdir(mode=0o700)

            orphan_entry = (
                "\n---\n"
                "[<small>2026-12-17 00:00:01</small>] [**Oracle**]->[**all**] *note*:\n"
                " ORPHAN-RECOVERED-MSG\n"
            )
            orphan_file = inbox_dir / "00000000000000000001-99999-aabbccddeeff.msg"
            orphan_file.write_text(orphan_entry, encoding="utf-8", newline="\n")

            res = _run_chat(proj, "NEW-FOLLOWUP-MSG", persona="Neo", cmd="chat", to="Oracle")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

            chat_text = chat_md.read_text(encoding="utf-8")
            orphan_pos = chat_text.find("ORPHAN-RECOVERED-MSG")
            new_pos = chat_text.find("NEW-FOLLOWUP-MSG")
            self.assertGreater(orphan_pos, -1, "orphan message missing from CHAT.md")
            self.assertGreater(new_pos, -1, "new message missing from CHAT.md")
            self.assertLess(orphan_pos, new_pos, "orphan message must appear before newer message")

            diagram_text = diagram_md.read_text(encoding="utf-8").replace("<br/>", "")
            self.assertIn("ORPHAN-RECOVERED-MSG", diagram_text)
            self.assertIn("NEW-FOLLOWUP-MSG", diagram_text)
            self.assertFalse(inbox_dir.exists(), ".chat-inbox should be cleaned up")

    def test_non_blocking_loser_exits_immediately_and_next_leader_drains_both(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            chat_md = self._make_project(proj)
            diagram_md = proj / "agents" / "CHAT.diagram.md"
            inbox_dir = proj / "agents" / chat.INBOX_DIR_NAME

            lock_fd = os.open(chat_md, os.O_RDWR | getattr(os, "O_BINARY", 0))
            try:
                chat._try_lock(lock_fd)

                start = time.monotonic()
                loser_res = _run_chat(
                    proj,
                    "LOSER-QUEUED-MSG",
                    persona="Trin",
                    cmd="greeting",
                    to="all",
                    timeout=10.0,
                )
                elapsed = time.monotonic() - start

                self.assertEqual(loser_res.returncode, 0, loser_res.stdout + loser_res.stderr)
                max_elapsed = 5.0 if os.name == "nt" else 1.0
                self.assertLess(
                    elapsed,
                    max_elapsed,
                    f"loser must not block on held leader lock (took {elapsed:.3f}s)",
                )
                self.assertIn("Appended to", loser_res.stdout)

                # Message must be queued in .chat-inbox and NOT written to locked CHAT.md yet.
                queued = list(inbox_dir.glob("*.msg"))
                self.assertEqual(len(queued), 1)
                self.assertIn("LOSER-QUEUED-MSG", queued[0].read_text(encoding="utf-8"))
                self.assertNotIn("LOSER-QUEUED-MSG", chat_md.read_text(encoding="utf-8"))
            finally:
                chat._unlock(lock_fd)
                os.close(lock_fd)

            leader_res = _run_chat(
                proj,
                "LEADER-DRAIN-MSG",
                persona="Neo",
                cmd="greeting",
                to="all",
            )
            self.assertEqual(leader_res.returncode, 0, leader_res.stdout + leader_res.stderr)

            chat_text = chat_md.read_text(encoding="utf-8")
            loser_pos = chat_text.find("LOSER-QUEUED-MSG")
            leader_pos = chat_text.find("LEADER-DRAIN-MSG")
            self.assertGreater(loser_pos, -1)
            self.assertGreater(leader_pos, -1)
            self.assertLess(loser_pos, leader_pos)

            diagram_text = diagram_md.read_text(encoding="utf-8").replace("<br/>", "")
            self.assertIn("LOSER-QUEUED-MSG", diagram_text)
            self.assertIn("LEADER-DRAIN-MSG", diagram_text)
            self.assertFalse(inbox_dir.exists())

    def test_symlinked_chat_inbox_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "proj"
            outside = root / "outside"
            outside.mkdir()
            self._make_project(proj)
            self._symlink_or_skip(outside, proj / "agents" / chat.INBOX_DIR_NAME)

            res = _run_chat(proj, "should fail", persona="Neo")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("symlink", (res.stderr + res.stdout).lower())
            self.assertEqual(list(outside.iterdir()), [])

    def test_symlinked_chat_md_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "proj"
            victim = root / "victim.md"
            victim.write_text("DO NOT TOUCH\n", encoding="utf-8", newline="\n")
            self._make_project(proj, create_chat=False)
            self._symlink_or_skip(victim, proj / "agents" / "CHAT.md")

            res = _run_chat(proj, "should fail", persona="Neo")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("symlink", (res.stderr + res.stdout).lower())
            self.assertEqual(victim.read_text(encoding="utf-8"), "DO NOT TOUCH\n")
            self.assertFalse((proj / "agents" / chat.INBOX_DIR_NAME).exists())

    def test_non_directory_chat_inbox_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            self._make_project(proj)
            (proj / "agents" / chat.INBOX_DIR_NAME).write_text("not a dir\n", encoding="utf-8", newline="\n")

            res = _run_chat(proj, "should fail", persona="Neo")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("not a directory", (res.stderr + res.stdout).lower())

    def test_symlinked_queued_msg_fails_closed_without_exfiltration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj = root / "proj"
            secret = root / "secret.txt"
            secret.write_text("TOP-SECRET-CONTENT\n", encoding="utf-8", newline="\n")
            chat_md = self._make_project(proj)
            inbox_dir = proj / "agents" / chat.INBOX_DIR_NAME
            inbox_dir.mkdir(mode=0o700)
            self._symlink_or_skip(secret, inbox_dir / "00000000000000000001-1-aabbccddeeff.msg")

            res = _run_chat(proj, "normal post", persona="Neo")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("symlink", (res.stderr + res.stdout).lower())
            self.assertNotIn("TOP-SECRET-CONTENT", chat_md.read_text(encoding="utf-8"))

    def test_oversized_queued_msg_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            chat_md = self._make_project(proj)
            inbox_dir = proj / "agents" / chat.INBOX_DIR_NAME
            inbox_dir.mkdir(mode=0o700)
            (inbox_dir / "00000000000000000001-1-aabbccddeeff.msg").write_bytes(
                b"A" * (chat.MAX_MSG_BYTES + 1)
            )

            res = _run_chat(proj, "normal post", persona="Neo")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("safety limit", (res.stderr + res.stdout).lower())
            self.assertNotIn("AAAA", chat_md.read_text(encoding="utf-8"))

    def test_creates_chat_md_if_missing_and_appends_make_build_entries(self):
        self.assertFalse(hasattr(chat, "is_make_build"))
        self.assertFalse(hasattr(chat, "entry_is_make_build"))
        self.assertFalse(hasattr(chat, "last_entry_is_make_build"))

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            chat_md = self._make_project(proj, create_chat=False)

            res1 = _run_chat(proj, "Build PASSED | make test | 1", persona="make", cmd="build")
            self.assertEqual(res1.returncode, 0, res1.stdout + res1.stderr)
            self.assertIn("Appended to", res1.stdout)
            self.assertTrue(chat_md.is_file())

            res2 = _run_chat(proj, "Build PASSED | make test | 2", persona="make", cmd="build")
            self.assertEqual(res2.returncode, 0, res2.stdout + res2.stderr)
            self.assertIn("Appended to", res2.stdout)

            chat_text = chat_md.read_text(encoding="utf-8")
            self.assertIn("make test | 1", chat_text)
            self.assertIn("make test | 2", chat_text)


if __name__ == "__main__":
    unittest.main()
