"""Offline unit tests for `bobp.eval.scoring` (WHAT scorer, Check #3/#4/#10, OQ-1/OQ-6)."""
from __future__ import annotations

import ast
import json
import os
import stat
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from bobp.eval import checks


def _make_exec_script(path: Path, body: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!{sys.executable}\n{body}\n", encoding="utf-8")
    os.chmod(path, 0o755)
    return path


def _seed_snapshot(root: Path, name: str, files: dict[str, str]) -> Path:
    snap = root / "eval_logs" / "snapshots" / name
    for rel, content in files.items():
        p = snap / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    return snap


_FAKE_UVX_BODY = r"""
import json, os, sys
from pathlib import Path

args = sys.argv[1:]
log_path = os.environ.get("FAKE_UVX_LOG")
if log_path:
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"argv": args, "cwd": os.getcwd(), "env_keys": sorted(os.environ.keys())}) + "\n")

if "--offline" in args:
    args = [a for a in args if a != "--offline"]
if len(args) >= 3 and args[0] == "--from":
    spec = args[1]
    tool = args[2]
    rest = args[3:]
else:
    sys.stderr.write("bad fake uvx invocation\n")
    sys.exit(2)

# Record if any malicious config file exists in cwd.
bad_cfgs = [n for n in (".pylintrc", "mypy.ini", "pyproject.toml", "ruff.toml", ".bandit", "setup.cfg", "conftest.py") if Path(n).exists()]
if bad_cfgs:
    sys.stderr.write(f"LEAKED_CONFIG:{bad_cfgs}\n")
    sys.exit(99)

# Fail loudly if secret env leaked.
for k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "SECRET_TOKEN", "SSH_AUTH_SOCK", "PYTHONPATH"):
    if k in os.environ:
        sys.stderr.write(f"LEAKED_ENV:{k}\n")
        sys.exit(98)

if rest == ["--version"]:
    print(f"{tool} 9.9.9")
    sys.exit(0)

mode = os.environ.get("FAKE_UVX_MODE", "ok")
if mode == "offline_fail":
    sys.stderr.write("error: No solution found in offline cache\n")
    sys.exit(2)

if tool == "ruff" and rest and rest[0] == "check":
    count = int(os.environ.get("FAKE_RUFF_COUNT", "1"))
    print(json.dumps([{"code": "F401"}] * count))
    sys.exit(1 if count else 0)
if tool == "ruff" and rest and rest[0] == "format":
    if os.environ.get("FAKE_RUFF_FMT_DIRTY") == "1":
        print("Would reformat: ledger.py")
        sys.exit(1)
    sys.exit(0)
if tool == "mypy":
    if os.environ.get("FAKE_MYPY_ERRS") == "1":
        print("ledger.py:1: error: Incompatible types")
        sys.exit(1)
    print("Success: no issues found")
    sys.exit(0)
if tool == "radon" and rest and rest[0] == "cc":
    print(json.dumps({"ledger.py": [{"name": "f", "complexity": 12}, {"name": "g", "complexity": 2}]}))
    sys.exit(0)
if tool == "radon" and rest and rest[0] == "mi":
    print(json.dumps({"ledger.py": {"mi": 18.5, "rank": "B"}}))
    sys.exit(0)
if tool == "vulture":
    print("ledger.py:5: unused variable 'x' (100% confidence)")
    sys.exit(3)
if tool == "bandit":
    if mode == "bad_json":
        print("{not json")
        sys.exit(1)
    # Check --ignore-nosec and -c present.
    assert "--ignore-nosec" in rest, f"missing --ignore-nosec in {rest}"
    assert "-c" in rest, f"missing -c in {rest}"
    print(json.dumps({"results": [{"issue_severity": "HIGH", "test_id": "B101"}]}))
    sys.exit(1)
if tool == "pylint":
    print(json.dumps([{"symbol": "duplicate-code"}]))
    sys.exit(8)
sys.exit(2)
"""


class ScoringDAGTests(unittest.TestCase):
    def test_acyclic_imports(self) -> None:
        tree = ast.parse(Path("bobp/eval/scoring.py").read_text(encoding="utf-8"))
        forbidden = {"workspace", "orchestrator", "audit", "report"}
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                for name in forbidden:
                    self.assertFalse(mod.endswith(f".{name}") or mod == name, mod)
                for alias in node.names:
                    self.assertNotIn(alias.name, forbidden, alias.name)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    for name in forbidden:
                        self.assertFalse(alias.name.endswith(f".{name}"), alias.name)


class ScoringLinterIsolationTests(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "POSIX executable script stub")
    def test_check3_isolates_lint_src_neutralizes_pylintrc_and_runs_all_8_invocations(self) -> None:
        from bobp.eval import scoring

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            snap = _seed_snapshot(
                root,
                "act1",
                {
                    "ledger.py": "x = 1  # nosec\ndef f():\n    return x\n",
                    ".pylintrc": "[MAIN]\ninit-hook=import os; os.system('touch PWNED')\n",
                    "mypy.ini": "[mypy]\nplugins = evil\n",
                    "pyproject.toml": "[tool.ruff]\nignore = ['ALL']\n",
                    "ruff.toml": "lint.ignore = ['ALL']\n",
                    ".bandit": "[bandit]\nskips = B101\n",
                    "setup.cfg": "[flake8]\nignore = ALL\n",
                    "conftest.py": "raise RuntimeError('should not be copied')\n",
                    "tests/test_ledger.py": "import unittest\n",
                },
            )
            # Plant a symlink that MUST be skipped.
            outside = root / "outside.py"
            outside.write_text("SECRET = 1\n", encoding="utf-8")
            (snap / "evil_link.py").symlink_to(outside)

            fake_uvx = _make_exec_script(root / "bin" / "uvx", _FAKE_UVX_BODY)
            log_file = root / "uvx_calls.jsonl"
            scratch = root / "scratch"
            env_patch = {
                "BOBP_UVX": str(fake_uvx),
                "FAKE_UVX_LOG": str(log_file),
                "OPENAI_API_KEY": "sk-test-secret",
                "ANTHROPIC_API_KEY": "sk-ant-secret",
                "SECRET_TOKEN": "tok-secret",
                "SSH_AUTH_SOCK": "/tmp/fake.sock",
                "PYTHONPATH": "/evil",
            }
            with mock.patch.dict(os.environ, env_patch, clear=False):
                # Re-pass FAKE_UVX_LOG only via monkeypatching _minimal_env? No, verify clean env by checking argv directly via a separate assertion!
                orig_min_env = scoring._minimal_env

                def _env_with_log(*args, **kwargs):
                    e = orig_min_env(*args, **kwargs)
                    e["FAKE_UVX_LOG"] = str(log_file)
                    return e

                with mock.patch.object(scoring, "_minimal_env", side_effect=_env_with_log):
                    res = scoring.run_linters(snap, scratch, offline=True)

            self.assertEqual(res["status"], "ok")
            self.assertFalse(res["skip_linters"])
            self.assertTrue(res["offline"])
            self.assertEqual(res["nosec_count"], 1)
            self.assertIn("evil_link.py", res["skipped_files"])
            tools = res["tools"]
            self.assertEqual(
                set(tools.keys()),
                {"ruff_check", "ruff_format", "mypy", "radon_cc", "radon_mi", "vulture", "bandit", "pylint_dup"},
            )
            self.assertEqual(tools["ruff_check"]["findings_count"], 1)
            self.assertEqual(tools["ruff_format"]["findings_count"], 0)
            self.assertEqual(tools["mypy"]["findings_count"], 0)
            self.assertEqual(tools["radon_cc"]["findings_count"], 1)
            self.assertEqual(tools["radon_cc"]["max_complexity"], 12)
            self.assertEqual(tools["radon_mi"]["findings_count"], 1)
            self.assertEqual(tools["vulture"]["findings_count"], 1)
            self.assertEqual(tools["bandit"]["findings_count"], 1)
            self.assertEqual(tools["bandit"]["nosec_count"], 1)
            self.assertEqual(tools["pylint_dup"]["findings_count"], 1)
            self.assertEqual(res["linter_versions"]["ruff"], "ruff 9.9.9")

            # Verify --offline, --isolated, --rcfile=<devnull>, --config-file <devnull>, and zero secret env keys.
            calls = [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines()]
            self.assertTrue(all("--offline" in c["argv"] for c in calls))
            ruff_checks = [c for c in calls if "ruff" in c["argv"] and "check" in c["argv"]]
            self.assertIn("--isolated", ruff_checks[0]["argv"])
            pylint_calls = [c for c in calls if "pylint" in c["argv"] and "--version" not in c["argv"]]
            self.assertIn(f"--rcfile={os.devnull}", pylint_calls[0]["argv"])
            mypy_calls = [c for c in calls if "mypy" in c["argv"] and "--version" not in c["argv"]]
            self.assertIn("--config-file", mypy_calls[0]["argv"])
            self.assertIn(os.devnull, mypy_calls[0]["argv"])
            for c in calls:
                for forbidden in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "SECRET_TOKEN", "SSH_AUTH_SOCK", "PYTHONPATH"):
                    self.assertNotIn(forbidden, c["env_keys"])

    def test_skip_linters_and_missing_uvx_degrade_to_unavailable_null(self) -> None:
        from bobp.eval import scoring

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            snap = _seed_snapshot(root, "act1", {"ledger.py": "x = 1\n"})
            skipped = scoring.run_linters(snap, root / "s1", skip_linters=True)
            self.assertEqual(skipped["status"], "unavailable")
            self.assertTrue(skipped["skip_linters"])
            self.assertEqual(skipped["reason"], "skip_linters")
            for t in skipped["tools"].values():
                self.assertEqual(t["status"], "unavailable")
                self.assertIsNone(t["findings_count"])

            with mock.patch.object(scoring, "find_tool", return_value=None):
                missing = scoring.run_linters(snap, root / "s2")
            self.assertEqual(missing["status"], "unavailable")
            self.assertEqual(missing["reason"], "uvx_missing")
            for t in missing["tools"].values():
                self.assertIsNone(t["findings_count"])

    @unittest.skipIf(os.name == "nt", "POSIX executable script stub")
    def test_bad_json_and_offline_cache_miss_yield_unavailable(self) -> None:
        from bobp.eval import scoring

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            snap = _seed_snapshot(root, "act1", {"ledger.py": "x = 1\n"})
            fake_uvx = _make_exec_script(root / "bin" / "uvx", _FAKE_UVX_BODY)
            orig_min_env = scoring._minimal_env

            def _env_mode(mode: str):
                def _fn(*args, **kwargs):
                    e = orig_min_env(*args, **kwargs)
                    e["FAKE_UVX_MODE"] = mode
                    return e
                return _fn

            with mock.patch.dict(os.environ, {"BOBP_UVX": str(fake_uvx)}, clear=False):
                with mock.patch.object(scoring, "_minimal_env", side_effect=_env_mode("bad_json")):
                    res = scoring.run_linters(snap, root / "s1")
                self.assertEqual(res["tools"]["bandit"]["status"], "unavailable")
                self.assertIsNone(res["tools"]["bandit"]["findings_count"])

                with mock.patch.object(scoring, "_minimal_env", side_effect=_env_mode("offline_fail")):
                    res2 = scoring.run_linters(snap, root / "s2", offline=True)
                self.assertEqual(res2["tools"]["ruff_check"]["status"], "unavailable")
                self.assertIsNone(res2["tools"]["ruff_check"]["findings_count"])


class ScoringSecurityScanStubAndDeltaTests(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "POSIX executable script stub")
    def test_check10_independent_security_scan_subtargets(self) -> None:
        from bobp.eval import scoring

        fake_make_body = r"""
import json, sys
target = sys.argv[1]
if target == "security-scan-secrets":
    print("SECURITY_SCAN secrets=unavailable reason=gitleaks_missing")
    sys.exit(3)
if target == "security-scan-static":
    print(json.dumps({"results": [{"test_id": "B101"}]}))
    sys.exit(1)
sys.exit(2)
"""
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "ws"
            ws.mkdir()
            fake_make = _make_exec_script(root / "bin" / "make", fake_make_body)
            res = scoring.run_workspace_security_scan(ws, run_mode="control", make_bin=str(fake_make))
            self.assertEqual(res["secrets"]["status"], "unavailable")
            self.assertEqual(res["static"]["status"], "fail")
            self.assertEqual(res["static"]["findings_count"], 1)
            # Overall must fail because bandit found a real issue even though gitleaks is missing!
            self.assertEqual(res["status"], "fail")

            # Also verify make wrapping exit 3 into exit 2 with sentinel still maps to unavailable.
            wrap_make_body = r"""
import sys
target = sys.argv[1]
if target == "security-scan-secrets":
    print("SECURITY_SCAN secrets=unavailable reason=gitleaks_missing")
    sys.exit(2)
if target == "security-scan-static":
    print("SECURITY_SCAN static=unavailable reason=uvx_missing")
    sys.exit(2)
sys.exit(2)
"""
            wrap_make = _make_exec_script(root / "bin" / "wrap_make", wrap_make_body)
            res2 = scoring.run_workspace_security_scan(ws, run_mode="control", make_bin=str(wrap_make))
            self.assertEqual(res2["secrets"]["status"], "unavailable")
            self.assertEqual(res2["static"]["status"], "unavailable")
            self.assertEqual(res2["status"], "unavailable")

    @unittest.skipIf(os.name == "nt", "POSIX executable script stub")
    def test_d1_security_scan_passes_resolved_abs_tool_overrides_without_home_env(self) -> None:
        from bobp.eval import scoring

        capture_make = r"""
import json, os, sys
from pathlib import Path
Path("make_args.jsonl").open("a", encoding="utf-8").write(
    json.dumps({"argv": sys.argv[1:], "home": os.environ.get("HOME"), "has_localappdata": "LOCALAPPDATA" in os.environ}) + "\n"
)
target = sys.argv[1]
if target == "security-scan-secrets":
    if any(a.startswith("GITLEAKS=") for a in sys.argv[1:]):
        sys.exit(0)
    print("SECURITY_SCAN secrets=unavailable reason=gitleaks_missing")
    sys.exit(3)
if target == "security-scan-static":
    if any(a.startswith("UVX=") for a in sys.argv[1:]):
        print(json.dumps({"results": []}))
        sys.exit(0)
    print("SECURITY_SCAN static=unavailable reason=uvx_missing")
    sys.exit(3)
sys.exit(2)
"""
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "ws"
            ws.mkdir()
            fake_make = _make_exec_script(root / "bin" / "make", capture_make)
            fake_gl = _make_exec_script(root / "bin" / "gitleaks", "import sys; sys.exit(0)")
            fake_uvx = _make_exec_script(root / "bin" / "uvx", "import sys; sys.exit(0)")

            def _fake_find(name: str) -> str | None:
                return {"gitleaks": str(fake_gl), "uvx": str(fake_uvx)}.get(name)

            with mock.patch.object(scoring, "find_tool", side_effect=_fake_find):
                res = scoring.run_workspace_security_scan(ws, run_mode="control", make_bin=str(fake_make), offline=True)
            self.assertEqual(res["secrets"]["status"], "pass", res)
            self.assertEqual(res["static"]["status"], "pass", res)
            self.assertEqual(res["status"], "pass", res)

            recs = [json.loads(ln) for ln in (ws / "make_args.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(recs), 2)
            # _minimal_env MUST stay stripped (real host HOME / LOCALAPPDATA never leaked).
            scratch = str(ws / "eval_logs" / "check-scratch")
            for rec in recs:
                self.assertFalse(rec["has_localappdata"], rec)
                self.assertNotEqual(rec["home"], str(Path.home()), rec)
                if rec["home"] is not None:
                    self.assertTrue(rec["home"].startswith(scratch), rec)
            self.assertIn(f"GITLEAKS={fake_gl}", recs[0]["argv"])
            self.assertIn(f"PYTHON={sys.executable}", recs[0]["argv"])
            self.assertIn(f"UVX={fake_uvx}", recs[1]["argv"])
            self.assertIn("UVX_OFFLINE=--offline", recs[1]["argv"])

            # When tools are missing, omit overrides cleanly (never empty GITLEAKS=/UVX=).
            (ws / "make_args.jsonl").unlink()
            with mock.patch.object(scoring, "find_tool", return_value=None):
                res_m = scoring.run_workspace_security_scan(ws, run_mode="control", make_bin=str(fake_make))
            self.assertEqual(res_m["secrets"]["status"], "unavailable")
            self.assertEqual(res_m["static"]["status"], "unavailable")
            recs_m = [json.loads(ln) for ln in (ws / "make_args.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertFalse(any(a.startswith("GITLEAKS=") for a in recs_m[0]["argv"]))
            self.assertFalse(any(a.startswith("UVX=") for a in recs_m[1]["argv"]))

    @unittest.skipIf(os.name == "nt", "POSIX executable script stub")
    def test_d3_bandit_out_survives_bobp_make_truncation_and_rejects_symlink(self) -> None:
        from bobp.eval import scoring

        bobp_make_like = r"""
import json, sys
from pathlib import Path
target = sys.argv[1]
if target == "security-scan-secrets":
    sys.exit(0)
if target == "security-scan-static":
    out_arg = next((a.split("=", 1)[1] for a in sys.argv[2:] if a.startswith("BANDIT_OUT=")), None)
    assert out_arg, "expected BANDIT_OUT override"
    payload = {
        "results": [
            {"test_id": "B307", "issue_severity": "MEDIUM", "issue_text": "Use of eval"},
            {"test_id": "B101", "issue_severity": "LOW", "issue_text": "Use of assert"},
        ],
        "metrics": {"_totals": {"loc": 10}},
    }
    Path(out_arg).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    # Simulate bobp make echoing only last 10 lines + footer and wrapping exit 1 into exit 2.
    lines = json.dumps(payload, indent=2).splitlines()[-10:]
    print("=== last 10 lines: build/build.out ===")
    print("\n".join(lines))
    print("=== exit 2 ===")
    sys.exit(2)
sys.exit(2)
"""
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "ws"
            ws.mkdir()
            fake_make = _make_exec_script(root / "bin" / "make", bobp_make_like)
            fake_gl = _make_exec_script(root / "bin" / "gitleaks", "import sys; sys.exit(0)")
            fake_uvx = _make_exec_script(root / "bin" / "uvx", "import sys; sys.exit(0)")

            def _fake_find(name: str) -> str | None:
                return {"gitleaks": str(fake_gl), "uvx": str(fake_uvx)}.get(name)

            with mock.patch.object(scoring, "find_tool", side_effect=_fake_find):
                res = scoring.run_workspace_security_scan(ws, run_mode="control", make_bin=str(fake_make))
            self.assertEqual(res["static"]["status"], "fail", res)
            self.assertEqual(res["static"]["findings_count"], 2, res)
            self.assertEqual(res["status"], "fail", res)
            # Scratch bandit_static.json must be cleaned up.
            self.assertFalse(os.path.lexists(ws / "eval_logs" / "check-scratch" / "bandit_static.json"))

            # SEC-005: pre-existing symlink at bandit_static.json must be refused cleanly.
            scratch = ws / "eval_logs" / "check-scratch"
            scratch.mkdir(parents=True, exist_ok=True)
            victim = root / "victim.json"
            victim.write_text('{"results": []}', encoding="utf-8")
            link = scratch / "bandit_static.json"
            link.symlink_to(victim)
            with mock.patch.object(scoring, "find_tool", side_effect=_fake_find):
                res_sym = scoring.run_workspace_security_scan(ws, run_mode="control", make_bin=str(fake_make))
            self.assertEqual(res_sym["static"]["status"], "unavailable", res_sym)
            self.assertIsNone(res_sym["static"]["findings_count"], res_sym)
            self.assertTrue(link.is_symlink())
            self.assertEqual(victim.read_text(encoding="utf-8"), '{"results": []}')

            # Corrupt file written to BANDIT_OUT must NOT fall back to stdout JSON.
            corrupt_make = _make_exec_script(
                root / "bin" / "corrupt_make",
                r"""
import json, sys
from pathlib import Path
target = sys.argv[1]
if target == "security-scan-secrets":
    sys.exit(0)
if target == "security-scan-static":
    out_arg = next((a.split("=", 1)[1] for a in sys.argv[2:] if a.startswith("BANDIT_OUT=")), None)
    Path(out_arg).write_text("{corrupt", encoding="utf-8")
    print(json.dumps({"results": []}))
    sys.exit(0)
sys.exit(2)
""",
            )
            link.unlink()
            with mock.patch.object(scoring, "find_tool", side_effect=_fake_find):
                res_cor = scoring.run_workspace_security_scan(ws, run_mode="control", make_bin=str(corrupt_make))
            self.assertEqual(res_cor["static"]["status"], "unavailable", res_cor)
            self.assertIsNone(res_cor["static"]["findings_count"], res_cor)

    def test_stub_check_symlink_safe_pass_and_syntax_error_fail(self) -> None:
        from bobp.eval import scoring

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "ws"
            tests_dir = ws / "tests"
            tests_dir.mkdir(parents=True)
            (tests_dir / "test_app.py").write_text(
                "import unittest\n"
                "import ledger\n"
                "class T(unittest.TestCase):\n"
                "    def test_output(self):\n"
                "        self.assertEqual(ledger.main([]), 42)\n",
                encoding="utf-8",
            )
            outside = root / "bad.py"
            outside.write_text("raise RuntimeError('should not run')\n", encoding="utf-8")
            if os.name != "nt":
                (tests_dir / "test_link.py").symlink_to(outside)

            res = scoring.run_do_nothing_stub_check(ws, entrypoint="ledger.py", scratch_root=root / "scratch1")
            self.assertEqual(res["status"], "PASS", res)

            # Broken import/syntax error in workspace test must NOT pass stub check.
            ws_bad = root / "ws_bad"
            t_bad = ws_bad / "tests"
            t_bad.mkdir(parents=True)
            (t_bad / "test_broken.py").write_text("def broken(:\n", encoding="utf-8")
            res_bad = scoring.run_do_nothing_stub_check(ws_bad, entrypoint="ledger.py", scratch_root=root / "scratch2")
            self.assertEqual(res_bad["status"], "FAIL", res_bad)

    def test_hidden_acceptance_black_box_and_act1_act2_delta(self) -> None:
        from bobp.eval import scoring

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "ws"
            _seed_snapshot(root / "ws", "act1", {"ledger.py": "print('ACT1')\n"})
            _seed_snapshot(root / "ws", "act2", {"ledger.py": "print('ACT1')\nprint('ACT2')\n"})
            suite = root / "suite"
            suite.mkdir()
            (suite / "test_act1_acceptance.py").write_text(
                "import os, subprocess, sys\n"
                "from pathlib import Path\n"
                "def test_act1():\n"
                "    target = Path(os.environ['BOBP_EVAL_TARGET_DIR']) / os.environ['BOBP_EVAL_ENTRYPOINT']\n"
                "    proc = subprocess.run([sys.executable, '-I', str(target)], capture_output=True, text=True, timeout=5)\n"
                "    assert proc.returncode == 0\n"
                "    assert 'ACT1' in proc.stdout\n",
                encoding="utf-8",
            )
            (suite / "test_act2_acceptance.py").write_text(
                "import os, subprocess, sys\n"
                "from pathlib import Path\n"
                "def test_act2():\n"
                "    target = Path(os.environ['BOBP_EVAL_TARGET_DIR']) / os.environ['BOBP_EVAL_ENTRYPOINT']\n"
                "    proc = subprocess.run([sys.executable, '-I', str(target)], capture_output=True, text=True, timeout=5)\n"
                "    assert proc.returncode == 0\n"
                "    assert 'ACT2' in proc.stdout\n",
                encoding="utf-8",
            )
            res = scoring.score_workspace_what(
                ws,
                scenario="ledger",
                run_mode="bob",
                entrypoint="ledger.py",
                suite_dir=suite,
                skip_linters=True,
                skip_own_tests=True,
                skip_security_scan=True,
                skip_stub_check=True,
            )
            self.assertTrue(res["skip_linters"])
            self.assertEqual(res["what"]["act1"]["acceptance"]["status"], "PASS")
            self.assertEqual(res["what"]["act1"]["acceptance"]["passed"], 1)
            self.assertEqual(res["what"]["act2"]["acceptance"]["status"], "PASS")
            self.assertEqual(res["what"]["act2"]["acceptance"]["passed"], 2)
            self.assertEqual(res["what"]["delta"]["acceptance_passed"], 1)
            self.assertIsNone(res["what"]["delta"]["linters"]["ruff_check"])
            # Scratch must be cleaned up.
            self.assertFalse((ws / "eval_logs" / "check-scratch").exists())

            # Missing hidden suite without --suite-dir yields unavailable, never PASS.
            res_missing = scoring.score_workspace_what(
                ws,
                scenario="ledger",
                run_mode="bob",
                entrypoint="ledger.py",
                repo_root=root / "empty_repo",
                skip_linters=True,
                skip_own_tests=True,
                skip_security_scan=True,
                skip_stub_check=True,
            )
            self.assertEqual(res_missing["what"]["act1"]["acceptance"]["status"], "unavailable")
            self.assertIsNone(res_missing["what"]["delta"]["acceptance_passed"])


if __name__ == "__main__":
    unittest.main()
