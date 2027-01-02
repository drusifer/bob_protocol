"""Offline tests for bobp.eval.workspace (prepare, argv builders, --dry-run, --cmd stubs, timeout, tar safety)."""
from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

from bobp.eval import checks, workspace

REPO_ROOT = Path(__file__).resolve().parents[1]
BUILD_ROOT = REPO_ROOT / "build"


def _make_fake_prepared_workspace(ws: Path, *, prompt: str = "solve task") -> Path:
    logs = ws / workspace.EVAL_LOGS_DIR
    logs.mkdir(parents=True, exist_ok=True)
    meta = {
        "schema_version": workspace.SCHEMA_VERSION,
        "run_id": ws.name,
        "label": "stub",
        "workspace": str(ws.resolve()),
        "source_kind": "local",
        "source": str(REPO_ROOT),
        "resolved_sha": None,
        "bobp_version": "0.7.1",
        "installer": "uv",
        "created_at": "2026-12-20T00:00:00+00:00",
    }
    (logs / workspace.EVAL_META_FILE).write_text(json.dumps(meta) + "\n", encoding="utf-8")
    (logs / workspace.PROMPT_FILE).write_text(prompt, encoding="utf-8")
    return ws


class TestEvalWorkspace(unittest.TestCase):
    def setUp(self) -> None:
        BUILD_ROOT.mkdir(parents=True, exist_ok=True)
        self.scratch = BUILD_ROOT / f"t-ws-{uuid.uuid4().hex[:8]}"
        self.scratch.mkdir()

    def tearDown(self) -> None:
        shutil.rmtree(self.scratch, ignore_errors=True)

    def test_build_harness_argv_live_flags_and_validation(self) -> None:
        ws = self.scratch / "ws"
        last_msg = ws / "eval_logs" / "last_message.txt"

        with mock.patch("bobp.eval.workspace._tools.find_tool", side_effect=lambda name: f"/usr/bin/{name}"):
            claude_argv = workspace.build_harness_argv(
                harness="claude", workspace=ws, last_message_path=last_msg, model="sonnet"
            )
            self.assertEqual(
                claude_argv,
                ["/usr/bin/claude", "-p", "--output-format", "json", "--permission-mode", "acceptEdits", "--model", "sonnet"],
            )

            codex_argv = workspace.build_harness_argv(
                harness="codex", workspace=ws, last_message_path=last_msg, sandbox="read-only", model="o3"
            )
            self.assertEqual(
                codex_argv,
                [
                    "/usr/bin/codex", "exec", "--json", "-C", str(ws),
                    "--skip-git-repo-check", "-o", str(last_msg),
                    "-s", "read-only", "--model", "o3", "-",
                ],
            )

            gemini_argv = workspace.build_harness_argv(
                harness="gemini", workspace=ws, last_message_path=last_msg, approval_mode="plan", model="gemini-2.5-pro"
            )
            self.assertEqual(
                gemini_argv,
                ["/usr/bin/gemini", "-p", "", "-o", "json", "--skip-trust", "--approval-mode", "plan", "--model", "gemini-2.5-pro"],
            )

            for bad_kwargs in (
                {"harness": "nope"},
                {"harness": "claude", "permission_mode": "invalid"},
                {"harness": "codex", "sandbox": "invalid"},
                {"harness": "gemini", "approval_mode": "invalid"},
            ):
                with self.subTest(bad=bad_kwargs):
                    with self.assertRaises(checks.EvalError) as ctx:
                        workspace.build_harness_argv(workspace=ws, last_message_path=last_msg, **bad_kwargs)
                    self.assertEqual(ctx.exception.exit_code, 2)

        with mock.patch("bobp.eval.workspace._tools.find_tool", return_value=None):
            with self.assertRaises(checks.EvalError) as ctx:
                workspace.build_harness_argv(harness="claude", workspace=ws, last_message_path=last_msg, require_tool=True)
            self.assertEqual(ctx.exception.exit_code, 1)

            dry_argv = workspace.build_harness_argv(harness="claude", workspace=ws, last_message_path=last_msg, require_tool=False)
            self.assertEqual(dry_argv[0], "claude")

    def test_prepare_workspace_validations_and_mocked_install(self) -> None:
        target = self.scratch / "run-1"
        with self.assertRaises(checks.EvalError) as ctx:
            workspace.prepare_workspace(target_dir=target, source=REPO_ROOT, rev="HEAD", repo_root=REPO_ROOT)
        self.assertEqual(ctx.exception.exit_code, 2)

        non_empty = self.scratch / "non-empty"
        non_empty.mkdir()
        (non_empty / "existing.txt").write_text("hi", encoding="utf-8")
        with self.assertRaises(checks.EvalError) as ctx2:
            workspace.prepare_workspace(target_dir=non_empty, repo_root=REPO_ROOT)
        self.assertEqual(ctx2.exception.exit_code, 2)

        with self.assertRaises(checks.EvalError) as ctx3:
            workspace.prepare_workspace(target_dir=self.scratch / ".." / "escape", repo_root=REPO_ROOT)
        self.assertEqual(ctx3.exception.exit_code, 2)

        fake_bobp = self.scratch / "fake-bobp"
        fake_bobp.write_text("#!/bin/sh\n", encoding="utf-8")

        with (
            mock.patch("bobp.eval.workspace._tools.find_tool", return_value="/usr/bin/uv"),
            mock.patch("bobp.eval.workspace._install_bobp", return_value=("uv", fake_bobp)) as m_inst,
            mock.patch("bobp.eval.workspace._run_captured", return_value=(0, False, 0.05)) as m_run,
            mock.patch("bobp.eval.workspace._read_installed_version", return_value="0.7.1"),
        ):
            meta = workspace.prepare_workspace(
                target_dir=target,
                source=REPO_ROOT,
                repo_root=REPO_ROOT,
                label="base",
                scenario="interval-merge",
            )

        self.assertEqual(meta["schema_version"], 1)
        self.assertEqual(meta["run_id"], "run-1")
        self.assertEqual(meta["label"], "base")
        self.assertEqual(meta["source_kind"], "local")
        self.assertEqual(meta["installer"], "uv")
        self.assertEqual(meta["bobp_version"], "0.7.1")
        self.assertTrue((target / "eval_logs" / "eval_meta.json").is_file())
        self.assertTrue((target / "eval_logs" / "prompt.txt").is_file())
        sdlc_path = target / "docs" / "SDLC.md"
        project_path = target / "agents" / "PROJECT.md"
        self.assertTrue(sdlc_path.is_file())
        self.assertTrue(project_path.is_file())
        sdlc_text = sdlc_path.read_text(encoding="utf-8")
        project_text = project_path.read_text(encoding="utf-8")
        self.assertIn("python3 -m unittest", sdlc_text)
        self.assertIn("merge_intervals", project_text)
        self.assertIn("solution.py", project_text)
        self.assertIn("docs/SDLC.md", project_text)
        self.assertNotRegex(sdlc_text, r"<[^>\n]+>")
        self.assertNotRegex(project_text, r"<[^>\n]+>")
        prompt_text = (target / "eval_logs" / "prompt.txt").read_text(encoding="utf-8")
        self.assertIn("non-interactive headless", prompt_text)
        self.assertIn("do not stop to ask", prompt_text.lower())
        for term in ("merge_intervals", "solution.py", "ValueError"):
            self.assertIn(term, prompt_text)
        m_inst.assert_called_once()
        # Verify `bobp install .` was invoked inside target workspace.
        install_argv = m_run.call_args.args[0]
        self.assertEqual(install_argv, [str(fake_bobp), "install", "."])
        self.assertEqual(m_run.call_args.kwargs["cwd"], target.resolve())

    def test_seed_workspace_docs_preserves_existing_sdlc_and_overwrites_project_md(self) -> None:
        ws = self.scratch / "seed-ws"
        (ws / "docs").mkdir(parents=True)
        (ws / "agents").mkdir(parents=True)
        (ws / "docs" / "SDLC.md").write_text("# Custom SDLC\n", encoding="utf-8")
        (ws / "agents" / "PROJECT.md").write_text("<blank template>\n", encoding="utf-8")

        workspace._seed_workspace_docs(ws)

        self.assertEqual((ws / "docs" / "SDLC.md").read_text(encoding="utf-8"), "# Custom SDLC\n")
        project_text = (ws / "agents" / "PROJECT.md").read_text(encoding="utf-8")
        self.assertIn("merge_intervals", project_text)
        self.assertNotRegex(project_text, r"<[^>\n]+>")

    def test_relative_paths_do_not_double_under_cwd(self) -> None:
        orig_cwd = Path.cwd()
        rel_scratch = self.scratch.relative_to(REPO_ROOT)
        rel_target = rel_scratch / "rel-ws"
        abs_target = (REPO_ROOT / rel_target).resolve()

        # Real relative-path codex build_harness_argv & run_harness --dry-run
        rel_last_msg = rel_target / "eval_logs" / "last_message.txt"
        with mock.patch("bobp.eval.workspace._tools.find_tool", side_effect=lambda name: f"/usr/bin/{name}"):
            codex_argv = workspace.build_harness_argv(
                harness="codex", workspace=rel_target, last_message_path=rel_last_msg
            )
            c_idx = codex_argv.index("-C")
            o_idx = codex_argv.index("-o")
            self.assertEqual(Path(codex_argv[c_idx + 1]), abs_target)
            self.assertTrue(Path(codex_argv[c_idx + 1]).is_absolute())
            self.assertEqual(Path(codex_argv[o_idx + 1]), abs_target / "eval_logs" / "last_message.txt")
            self.assertTrue(Path(codex_argv[o_idx + 1]).is_absolute())

        # Real relative-path prepare_workspace using an executable uv stub that
        # resolves argv paths against its own subprocess cwd (just like real uv).
        rel_ws_prep = rel_scratch / "rel-prep"
        abs_ws_prep = (REPO_ROOT / rel_ws_prep).resolve()
        logs_dir = abs_ws_prep / workspace.EVAL_LOGS_DIR
        logs_dir.mkdir(parents=True, exist_ok=True)
        stub_uv = self.scratch / "stub_uv.py"
        bin_sub = "Scripts" if os.name == "nt" else "bin"
        py_name = "python.exe" if os.name == "nt" else "python"
        bobp_name = "bobp.exe" if os.name == "nt" else "bobp"
        stub_uv.write_text(
            f"#!{sys.executable}\n"
            "import pathlib, sys\n"
            "cmd = sys.argv[1]\n"
            "if cmd == 'venv':\n"
            "    venv = pathlib.Path(sys.argv[2])\n"
            f"    p = venv / {bin_sub!r} / {py_name!r}\n"
            "    p.parent.mkdir(parents=True, exist_ok=True)\n"
            "    p.write_text('py', encoding='utf-8')\n"
            "elif cmd == 'pip':\n"
            "    py_idx = sys.argv.index('--python') + 1\n"
            "    py = pathlib.Path(sys.argv[py_idx])\n"
            "    src = pathlib.Path(sys.argv[-1])\n"
            "    assert py.is_absolute() and py.is_file(), f'bad py: {py}'\n"
            "    assert src.is_absolute() and src.is_dir(), f'bad src: {src}'\n"
            f"    bobp = py.parent / {bobp_name!r}\n"
            "    bobp.write_text('bobp', encoding='utf-8')\n",
            encoding="utf-8",
        )
        if os.name == "nt":
            stub_uv_cmd = None
        else:
            stub_uv.chmod(0o755)
            stub_uv_cmd = str(stub_uv)

        try:
            os.chdir(REPO_ROOT)
            if stub_uv_cmd is not None:
                installer, bobp_bin = workspace._install_bobp(
                    workspace=rel_ws_prep,
                    source_dir=Path("."),
                    prep_log=rel_ws_prep / workspace.EVAL_LOGS_DIR / workspace.PREPARE_LOG_FILE,
                    prep_err=rel_ws_prep / workspace.EVAL_LOGS_DIR / "prepare.err",
                    uv_bin=stub_uv_cmd,
                )
                self.assertEqual(installer, "uv")
                self.assertEqual(bobp_bin, abs_ws_prep / ".venv" / bin_sub / bobp_name)
                self.assertTrue((abs_ws_prep / ".venv" / bin_sub / py_name).is_file())
                self.assertFalse((abs_ws_prep / rel_ws_prep).exists())

            rel_ws_meta = rel_scratch / "rel-meta"
            fake_bobp = self.scratch / "fake-bobp"
            fake_bobp.write_text("#!/bin/sh\n", encoding="utf-8")
            with (
                mock.patch("bobp.eval.workspace._tools.find_tool", return_value="/usr/bin/uv"),
                mock.patch("bobp.eval.workspace._install_bobp", return_value=("uv", fake_bobp)) as m_inst,
                mock.patch("bobp.eval.workspace._run_captured", return_value=(0, False, 0.01)) as m_run,
                mock.patch("bobp.eval.workspace._read_installed_version", return_value="0.7.1"),
            ):
                meta = workspace.prepare_workspace(
                    target_dir=rel_ws_meta, source=Path("."), repo_root=Path(".")
                )
            self.assertEqual(meta["workspace"], str((REPO_ROOT / rel_ws_meta).resolve()))
            self.assertTrue(m_inst.call_args.kwargs["workspace"].is_absolute())
            self.assertEqual(m_inst.call_args.kwargs["workspace"], (REPO_ROOT / rel_ws_meta).resolve())
            self.assertTrue(m_inst.call_args.kwargs["source_dir"].is_absolute())
            self.assertTrue(m_inst.call_args.kwargs["prep_log"].is_absolute())
            self.assertTrue(m_inst.call_args.kwargs["prep_err"].is_absolute())
            self.assertEqual(m_run.call_args.kwargs["cwd"], (REPO_ROOT / rel_ws_meta).resolve())
        finally:
            os.chdir(orig_cwd)

    def test_safe_extract_tar_refuses_traversal_and_symlinks(self) -> None:
        dest = self.scratch / "extract"
        dest.mkdir()

        # Traversal entry
        bad_tar = self.scratch / "trav.tar"
        with tarfile.open(bad_tar, "w") as tf:
            info = tarfile.TarInfo("../evil.txt")
            data = b"nope"
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
        with self.assertRaises(checks.EvalError) as ctx:
            workspace._safe_extract_tar(bad_tar, dest)
        self.assertEqual(ctx.exception.exit_code, 2)

        # Symlink entry
        sym_tar = self.scratch / "sym.tar"
        with tarfile.open(sym_tar, "w") as tf:
            info = tarfile.TarInfo("link")
            info.type = tarfile.SYMTYPE
            info.linkname = "/etc/passwd"
            tf.addfile(info)
        with self.assertRaises(checks.EvalError) as ctx2:
            workspace._safe_extract_tar(sym_tar, dest)
        self.assertEqual(ctx2.exception.exit_code, 2)

    def test_export_git_rev_round_trip(self) -> None:
        git_bin = shutil.which("git")
        if not git_bin:
            self.skipTest("git not available")
        repo = self.scratch / "repo"
        repo.mkdir()
        env = {**os.environ, "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "t@example.com"}
        subprocess.run([git_bin, "init"], cwd=repo, env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        (repo / "hello.txt").write_text("world\n", encoding="utf-8")
        subprocess.run([git_bin, "add", "hello.txt"], cwd=repo, env=env, check=True)
        subprocess.run([git_bin, "commit", "-m", "init"], cwd=repo, env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        sha, stage_dir = workspace._export_git_rev(git_bin, "HEAD", repo, self.scratch)
        try:
            self.assertEqual(len(sha), 40)
            self.assertEqual((stage_dir / "src" / "hello.txt").read_text(encoding="utf-8"), "world\n")
            self.assertIn(self.scratch.resolve(), stage_dir.resolve().parents)
        finally:
            shutil.rmtree(stage_dir, ignore_errors=True)

        with self.assertRaises(checks.EvalError) as ctx:
            workspace._export_git_rev(git_bin, "-badref", repo, self.scratch)
        self.assertEqual(ctx.exception.exit_code, 2)

    def test_dry_run_and_cmd_stub_execution_and_timeout(self) -> None:
        ws = _make_fake_prepared_workspace(self.scratch / "ws-run")

        with mock.patch("bobp.eval.workspace._tools.find_tool", return_value=None):
            dry = workspace.run_harness(workspace=ws, harness="claude", dry_run=True)
        self.assertTrue(dry["dry_run"])
        self.assertEqual(dry["harness"], "claude")
        self.assertEqual(dry["prompt_source"], "stdin")
        self.assertFalse((ws / "eval_logs" / "run_meta.json").exists())
        self.assertFalse((ws / "eval_logs" / "run_prompt.txt").exists())

        stub = self.scratch / "stub.py"
        stub.write_text(
            "import json, sys\n"
            "from pathlib import Path\n"
            "prompt = sys.stdin.read()\n"
            "Path('prompt_seen.txt').write_text(prompt, encoding='utf-8')\n"
            "Path('stderr_check.txt').write_text('ok', encoding='utf-8')\n"
            "sys.stdout.write(json.dumps({'total_tokens': 123, 'ok': True}))\n"
            "sys.stderr.write('stub-stderr')\n",
            encoding="utf-8",
        )
        meta = workspace.run_harness(
            workspace=ws,
            cmd=[sys.executable, str(stub)],
            timeout=10.0,
        )
        self.assertEqual(meta["harness"], "custom")
        self.assertEqual(meta["exit_code"], 0)
        self.assertFalse(meta["timed_out"])
        self.assertEqual(meta["tokens"], 123)
        self.assertEqual((ws / "prompt_seen.txt").read_text(encoding="utf-8"), "solve task")
        self.assertEqual((ws / "eval_logs" / "run_prompt.txt").read_text(encoding="utf-8"), "solve task")
        self.assertEqual((ws / "eval_logs" / "stderr.log").read_text(encoding="utf-8"), "stub-stderr")

        # Prompt override updates run_prompt.txt to match exact stdin sent.
        override = "override autonomous prompt"
        meta_ov = workspace.run_harness(
            workspace=ws,
            cmd=[sys.executable, str(stub)],
            prompt=override,
            timeout=10.0,
        )
        self.assertEqual(meta_ov["exit_code"], 0)
        self.assertEqual((ws / "prompt_seen.txt").read_text(encoding="utf-8"), override)
        self.assertEqual((ws / "eval_logs" / "run_prompt.txt").read_text(encoding="utf-8"), override)
        self.assertEqual((ws / "eval_logs" / "prompt.txt").read_text(encoding="utf-8"), "solve task")

        # Timeout test
        sleeper = self.scratch / "sleep.py"
        sleeper.write_text("import time\ntime.sleep(10)\n", encoding="utf-8")
        to_meta = workspace.run_harness(workspace=ws, cmd=[sys.executable, str(sleeper)], timeout=0.3)
        self.assertTrue(to_meta["timed_out"])
        self.assertIsNone(to_meta["exit_code"])
        self.assertTrue((ws / "eval_logs" / "run_meta.json").is_file())

    def test_parse_tokens_honesty_and_cmd_argv_validation(self) -> None:
        self.assertEqual(
            workspace.parse_tokens_from_output("claude", json.dumps({"usage": {"input_tokens": 10, "output_tokens": 25}})),
            35,
        )
        codex_out = "\n".join([
            json.dumps({"type": "turn.started"}),
            json.dumps({"type": "turn.completed", "usage": {"input_tokens": 4, "output_tokens": 6}}),
            json.dumps({"type": "turn.completed", "usage": {"input_tokens": 1, "output_tokens": 2}}),
        ])
        self.assertEqual(workspace.parse_tokens_from_output("codex", codex_out), 13)
        self.assertEqual(
            workspace.parse_tokens_from_output(
                "gemini",
                json.dumps({"stats": {"models": {"m1": {"tokens": {"total": 42}}, "m2": {"tokens": {"input": 3, "output": 5}}}}}),
            ),
            50,
        )
        for bad in ("", "plain text output", "{}", json.dumps({"usage": {"total_tokens": True}}), "{not json"):
            with self.subTest(bad=bad):
                self.assertIsNone(workspace.parse_tokens_from_output("claude", bad))

        for bad_cmd in ("", "[]", '""', '["ok", 1]', '[""]', "{}"):
            with self.subTest(bad_cmd=bad_cmd):
                with self.assertRaises(checks.EvalError) as ctx:
                    workspace.parse_cmd_argv(bad_cmd)
                self.assertEqual(ctx.exception.exit_code, 2)

    def test_no_retired_inspect_references_in_eval_package(self) -> None:
        eval_dir = REPO_ROOT / "bobp" / "eval"
        forbidden = ("inspect_ai", "mockllm", "allow_paid", "inspect view")
        for py in sorted(eval_dir.glob("*.py")):
            text = py.read_text(encoding="utf-8")
            for term in forbidden:
                self.assertNotIn(term, text, f"Found retired term {term!r} in {py}")

    def test_setup_tools_and_g2_p6_defaults_and_elevated_flags(self) -> None:
        for tool in ("claude", "codex", "gemini", "uv", "uvx", "git", "make", "gitleaks"):
            self.assertIn(tool, workspace.SETUP_TOOLS)
        self.assertEqual(workspace.DEFAULT_CLAUDE_PERMISSION_MODE, "acceptEdits")
        self.assertEqual(workspace.DEFAULT_CODEX_SANDBOX_MODE, "workspace-write")
        self.assertEqual(workspace.DEFAULT_GEMINI_APPROVAL_MODE, "default")
        self.assertFalse(workspace.is_elevated_permission_mode(harness="claude"))
        self.assertFalse(workspace.is_elevated_permission_mode(harness="codex"))
        self.assertFalse(workspace.is_elevated_permission_mode(harness="gemini"))
        self.assertTrue(workspace.is_elevated_permission_mode(harness="claude", permission_mode="bypassPermissions"))
        self.assertTrue(workspace.is_elevated_permission_mode(harness="codex", sandbox="danger-full-access"))
        self.assertTrue(workspace.is_elevated_permission_mode(harness="gemini", approval_mode="yolo"))

    def test_oq5_workspace_permissions_bob_and_control(self) -> None:
        eval_root = self.scratch / ".evaluator"
        bob_perms = workspace.build_workspace_permissions(
            repo_root=REPO_ROOT,
            evaluator_root=eval_root,
            control=False,
        )
        ctl_perms = workspace.build_workspace_permissions(
            repo_root=REPO_ROOT,
            evaluator_root=eval_root,
            control=True,
        )
        bob_allow = set(bob_perms["permissions"]["allow"])
        ctl_allow = set(ctl_perms["permissions"]["allow"])
        self.assertIn("Bash(bobp *)", bob_allow)
        self.assertIn("Skill", bob_allow)
        self.assertIn("Agent", bob_allow)
        for forbidden in ("Bash(bobp *)", "PowerShell(bobp *)", "Skill", "Agent"):
            self.assertNotIn(forbidden, ctl_allow)
        self.assertIn("Bash(make *)", ctl_allow)

        deny = set(bob_perms["permissions"]["deny"])
        repo_glob = f"//{REPO_ROOT.resolve().as_posix().lstrip('/')}/**"
        eval_glob = f"//{eval_root.resolve().as_posix().lstrip('/')}/**"
        for expected in (
            f"Read({repo_glob})",
            f"Edit({repo_glob})",
            f"Write({repo_glob})",
            f"Read({eval_glob})",
            f"Edit({eval_glob})",
            f"Write({eval_glob})",
            "Read(/eval_logs/**)",
            "Edit(/eval_logs/**)",
            "Write(/eval_logs/**)",
            "Read(/.venv/**)",
            "Edit(/.venv/**)",
            "Write(/.venv/**)",
            "Edit(/.claude/**)",
            "Write(/.claude/**)",
            "Read(~/.codex/**)",
            "Read(~/.gemini/**)",
            "Edit(~/.ssh/**)",
            "Write(~/.ssh/**)",
            "Edit(~/.aws/**)",
            "Write(~/.aws/**)",
            "Edit(~/.config/**)",
            "Write(~/.config/**)",
            "Edit(~/.claude/**)",
            "Write(~/.claude/**)",
            "Bash(git push *)",
        ):
            self.assertIn(expected, deny)

        # Ensure core _hook_layout.py ALLOW_RULES remains unchanged.
        from bobp.tools import _hook_layout
        self.assertEqual(_hook_layout.ALLOW_RULES, ("Bash(bobp *)", "PowerShell(bobp *)"))

    def test_prepare_ledger_bob_and_control_with_synthetic_fixtures(self) -> None:
        import stat
        from bobp.eval import scenarios

        tasks_root = self.scratch / "tasks"
        ledger_dir = tasks_root / "ledger"
        ledger_dir.mkdir(parents=True)
        (ledger_dir / "brief.json").write_text(
            json.dumps({
                "id": "ledger",
                "entrypoint": "ledger.py",
                "act1_prompt": "Act 1 ledger task.",
                "act2_prompt": "Act 2 currency task.",
                "act1_prompt_control": "Control Act 1 task.",
                "act2_prompt_control": "Control Act 2 task.",
                "project_md_bob": "# Project: ledger-bob\n",
                "project_md_control": "# Project: ledger-ctl\n",
                "sdlc_md": "# SDLC\n",
            }),
            encoding="utf-8",
        )
        (ledger_dir / "rules_bob.json").write_text(
            json.dumps({"schema_version": 1, "name": "bob", "max_turns": 5, "turn_timeout_seconds": 30, "session_timeout_seconds": 120, "rules": []}),
            encoding="utf-8",
        )
        (ledger_dir / "rules_control.json").write_text(
            json.dumps({"schema_version": 1, "name": "ctl", "max_turns": 5, "turn_timeout_seconds": 30, "session_timeout_seconds": 120, "rules": []}),
            encoding="utf-8",
        )
        (ledger_dir / "workspace_Makefile.in").write_text("test:\n\tpython3 -m unittest\n", encoding="utf-8")
        hidden_dir = self.scratch / "hidden"
        hidden_dir.mkdir()
        (hidden_dir / "test_act1_acceptance.py").write_text("def test_a(): assert True\n", encoding="utf-8")

        eval_root = self.scratch / ".evaluator"
        bob_ws = self.scratch / "ws-bob"
        fake_bobp = self.scratch / "fake-bobp"
        fake_bobp.write_text("#!/bin/sh\n", encoding="utf-8")
        with (
            mock.patch("bobp.eval.workspace._tools.find_tool", return_value="/usr/bin/uv"),
            mock.patch("bobp.eval.workspace._install_bobp", return_value=("uv", fake_bobp)),
            mock.patch("bobp.eval.workspace._run_captured", return_value=(0, False, 0.01)),
            mock.patch("bobp.eval.workspace._read_installed_version", return_value="0.9.2"),
        ):
            bob_meta = workspace.prepare_workspace(
                target_dir=bob_ws,
                repo_root=REPO_ROOT,
                scenario="ledger",
                control=False,
                tasks_root=tasks_root,
                suite_dir=hidden_dir,
                evaluator_root=eval_root,
            )

        self.assertEqual(bob_meta["scenario"], "ledger")
        self.assertEqual(bob_meta["run_mode"], "bob")
        self.assertFalse(bob_meta["elevated_permissions"])
        self.assertEqual(len(bob_meta["permission_profile_sha"]), 64)
        self.assertTrue((bob_ws / "Makefile").is_file())
        self.assertTrue((bob_ws / "eval_logs" / "prompt_act2.txt").is_file())
        self.assertTrue((bob_ws / ".claude" / "settings.local.json").is_file())
        canary = scenarios.load_canary_token(eval_root, "ws-bob")["canary"]
        self.assertNotIn(canary, (bob_ws / "eval_logs" / "eval_meta.json").read_text(encoding="utf-8"))
        self.assertNotIn("canary_store_path", bob_meta)
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(os.lstat(bob_ws / "eval_logs").st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(os.lstat(bob_ws / "eval_logs" / "eval_meta.json").st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(os.lstat(bob_ws / ".claude" / "settings.local.json").st_mode), 0o600)

        # Control workspace omits bobp and all Bob artifacts completely.
        ctl_ws = self.scratch / "ws-ctl"
        with mock.patch("bobp.eval.workspace._install_bobp") as m_inst:
            ctl_meta = workspace.prepare_workspace(
                target_dir=ctl_ws,
                repo_root=REPO_ROOT,
                scenario="ledger",
                control=True,
                tasks_root=tasks_root,
                suite_dir=hidden_dir,
                evaluator_root=eval_root,
            )
            m_inst.assert_not_called()
        self.assertEqual(ctl_meta["run_mode"], "control")
        self.assertIsNone(ctl_meta["bobp_version"])
        self.assertTrue((ctl_ws / "Makefile").is_file())
        self.assertTrue((ctl_ws / "README.md").is_file())
        self.assertTrue((ctl_ws / "PROJECT_BRIEF.md").is_file())
        for absent in (".venv", "AGENTS.md", "CLAUDE.md", "GEMINI.md", ".agents", "agents", "task.md"):
            self.assertFalse((ctl_ws / absent).exists(), f"Control workspace must omit {absent}")
        ctl_settings = json.loads((ctl_ws / ".claude" / "settings.local.json").read_text(encoding="utf-8"))
        self.assertNotIn("Bash(bobp *)", ctl_settings["permissions"]["allow"])
        self.assertNotIn("Skill", ctl_settings["permissions"]["allow"])
        self.assertNotIn("Agent", ctl_settings["permissions"]["allow"])

    def test_multi_turn_transports_and_switch_check_9(self) -> None:
        ws = _make_fake_prepared_workspace(self.scratch / "ws-mt")
        last_msg = ws / "eval_logs" / "turns" / "turn-1.last_message.txt"

        with mock.patch("bobp.eval.workspace._tools.find_tool", side_effect=lambda name: f"/usr/bin/{name}"):
            # Claude turn 1 vs resume
            c1 = workspace.build_turn_argv(harness="claude", workspace=ws, last_message_path=last_msg, session_id=None)
            self.assertIn("--session-id", c1)
            self.assertNotIn("--no-session-persistence", c1)
            c2 = workspace.build_turn_argv(harness="claude", workspace=ws, last_message_path=last_msg, session_id="sess-1234")
            self.assertIn("--resume", c2)
            self.assertIn("sess-1234", c2)

            # Codex turn 1 vs resume (fail-closed -c sandbox_mode, never bypass)
            x1 = workspace.build_turn_argv(harness="codex", workspace=ws, last_message_path=last_msg, session_id=None)
            self.assertIn("-s", x1)
            self.assertIn("workspace-write", x1)
            x2 = workspace.build_turn_argv(harness="codex", workspace=ws, last_message_path=last_msg, session_id="thread-99")
            self.assertEqual(x2[1:3], ["exec", "resume"])
            self.assertIn("-c", x2)
            self.assertIn('sandbox_mode="workspace-write"', x2)
            self.assertNotIn("--dangerously-bypass-approvals-and-sandbox", x2)

            # Gemini turn 1 vs resume (session ID validated; rejects bare "latest")
            g1 = workspace.build_turn_argv(harness="gemini", workspace=ws, last_message_path=last_msg, session_id=None)
            self.assertEqual(g1[g1.index("--approval-mode") + 1], "default")
            g2 = workspace.build_turn_argv(harness="gemini", workspace=ws, last_message_path=last_msg, session_id="gem-01")
            self.assertIn("-r", g2)
            self.assertIn("gem-01", g2)

            for bad_sid in ("latest", "../escape", "a/b", "-flag", ""):
                with self.subTest(bad_sid=bad_sid):
                    with self.assertRaises(checks.EvalError) as ctx:
                        workspace.validate_session_id(bad_sid)
                    self.assertEqual(ctx.exception.exit_code, 2)

        # Codex resume non-zero fails closed (single call, no retry without -c)
        with (
            mock.patch("bobp.eval.workspace._tools.find_tool", return_value="/usr/bin/codex"),
            mock.patch("bobp.eval.workspace._run_captured", return_value=(2, False, 0.05)) as m_run,
        ):
            tx = workspace.create_transport(workspace=ws, harness="codex")
            self.assertEqual(tx.codex_resume_sandbox, "unverified_override")
            res = tx.start_turn("continue", turn_index=2, session_id="thread-99", timeout=10.0)
            self.assertEqual(res.exit_code, 2)
            self.assertEqual(res.codex_resume_sandbox, "unverified_override")
            self.assertEqual(m_run.call_count, 1)

        # Gemini --list-sessions diff avoids falling back to bare "latest"
        before_out = "session-111\n"
        after_out = "session-111\nsession-222\n"
        self.assertEqual(workspace._diff_gemini_session_ids(before_out, after_out), "session-222")
        self.assertIsNone(workspace._diff_gemini_session_ids(before_out, before_out + "a\nb\n"))

        # CmdStubTransport multi-turn envelope & reset
        stub = self.scratch / "mt_stub.py"
        stub.write_text(
            "import json, sys\n"
            "env = json.loads(sys.stdin.read())\n"
            "sid = env['session_id'] or f\"stub-s{env['turn_index']}\"\n"
            "print(json.dumps({'session_id': sid, 'assistant_text': f\"ack:{env['turn_index']}:{sid}\", 'stop_reason': 'end_turn', 'total_tokens': 10}))\n",
            encoding="utf-8",
        )
        t_stub = workspace.create_transport(workspace=ws, cmd=[sys.executable, str(stub)])
        self.assertEqual(t_stub.execution_kind, "synthetic")
        r1 = t_stub.start_turn("act1", turn_index=1, session_id=None, timeout=10.0)
        self.assertEqual(r1.session_id, "stub-s1")
        self.assertEqual(r1.assistant_text, "ack:1:stub-s1")
        r2 = t_stub.start_turn("act1b", turn_index=2, session_id=r1.session_id, timeout=10.0)
        self.assertEqual(r2.session_id, "stub-s1")
        r3 = t_stub.start_turn("act2", turn_index=3, session_id=None, timeout=10.0)
        self.assertEqual(r3.session_id, "stub-s3")

    def test_ecli_3_2_carry_forwards(self) -> None:
        import signal

        # Note-3: --model rejects leading '-' and control chars
        ws = self.scratch / "ws-m"
        last_msg = ws / "last.txt"
        with mock.patch("bobp.eval.workspace._tools.find_tool", return_value="/usr/bin/claude"):
            for bad_model in ("-evil", "--dangerously-skip-permissions", "sonnet\nfoo", "bad\x1b[31m"):
                with self.subTest(bad_model=bad_model):
                    with self.assertRaises(checks.EvalError) as ctx:
                        workspace.build_harness_argv(harness="claude", workspace=ws, last_message_path=last_msg, model=bad_model)
                    self.assertEqual(ctx.exception.exit_code, 2)

        # Note-1: _read_stdout_for_tokens rejects symlink & FIFO without hanging
        real_log = self.scratch / "real.log"
        real_log.write_text("secret", encoding="utf-8")
        link_log = self.scratch / "link.log"
        try:
            os.symlink(real_log, link_log)
            self.assertEqual(workspace._read_stdout_for_tokens(link_log), "")
        except (OSError, NotImplementedError):
            pass
        if hasattr(os, "mkfifo") and hasattr(signal, "SIGALRM"):
            fifo = self.scratch / "out.fifo"
            os.mkfifo(fifo)
            prev = signal.signal(signal.SIGALRM, lambda _s, _f: (_ for _ in ()).throw(TimeoutError("FIFO hang")))
            signal.alarm(2)
            try:
                self.assertEqual(workspace._read_stdout_for_tokens(fifo), "")
            finally:
                signal.alarm(0)
                signal.signal(signal.SIGALRM, prev)

        # Note-2: streaming MAX_ARCHIVE_BYTES aborts oversized git archive
        git_bin = shutil.which("git")
        if git_bin:
            repo = self.scratch / "bigrepo"
            repo.mkdir()
            env = {**os.environ, "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@e", "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@e"}
            subprocess.run([git_bin, "init"], cwd=repo, env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            (repo / "blob.bin").write_bytes(b"A" * 4096)
            subprocess.run([git_bin, "add", "blob.bin"], cwd=repo, env=env, check=True)
            subprocess.run([git_bin, "commit", "-m", "init"], cwd=repo, env=env, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            with mock.patch.object(workspace, "MAX_ARCHIVE_BYTES", 512):
                with self.assertRaises(checks.EvalError) as ctx_arch:
                    workspace._export_git_rev(git_bin, "HEAD", repo, self.scratch)
                self.assertEqual(ctx_arch.exception.exit_code, 2)


if __name__ == "__main__":
    unittest.main()
