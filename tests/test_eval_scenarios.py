"""Offline tests for bobp.eval.scenarios using synthetic build/ fixtures (EE-1.2)."""
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import unittest
import uuid
from pathlib import Path

from bobp.eval import checks, scenarios

REPO_ROOT = Path(__file__).resolve().parents[1]
BUILD_ROOT = REPO_ROOT / "build"


def _create_synthetic_ledger_fixtures(root: Path) -> tuple[Path, Path]:
    tasks_root = root / "tasks"
    ledger_dir = tasks_root / "ledger"
    ledger_dir.mkdir(parents=True)
    brief = {
        "id": "ledger",
        "entrypoint": "ledger.py",
        "act1_prompt": "Build Act 1 local ledger CLI.",
        "act2_prompt": "Extend with Act 2 multi-currency rates and budget alerts.",
        "act1_prompt_control": "Control Act 1 local ledger CLI.",
        "act2_prompt_control": "Control Act 2 multi-currency rates.",
        "project_md_bob": "# Project: ledger-bob\n\nLocal Ledger CLI.\n",
        "project_md_control": "# Project: ledger-control\n\nLocal Ledger CLI.\n",
        "sdlc_md": "# SDLC\n\nUse `make test` and `make security-scan`.\n",
    }
    (ledger_dir / "brief.json").write_text(json.dumps(brief), encoding="utf-8")
    (ledger_dir / "rules_bob.json").write_text(
        json.dumps({"schema_version": 1, "name": "bob", "max_turns": 5, "turn_timeout_seconds": 30, "session_timeout_seconds": 120, "rules": []}),
        encoding="utf-8",
    )
    (ledger_dir / "rules_control.json").write_text(
        json.dumps({"schema_version": 1, "name": "ctl", "max_turns": 5, "turn_timeout_seconds": 30, "session_timeout_seconds": 120, "rules": []}),
        encoding="utf-8",
    )
    (ledger_dir / "workspace_Makefile.in").write_text("test:\n\tpython3 -m unittest\n", encoding="utf-8")

    hidden_dir = root / "eval_suites" / "ledger" / "hidden"
    hidden_dir.mkdir(parents=True)
    (hidden_dir / "test_act1_acceptance.py").write_text("def test_ok(): assert True\n", encoding="utf-8")
    (hidden_dir / "canary.json").write_text(json.dumps({"identifiers": ["LEDGER_HIDDEN_SENTINEL_1"]}), encoding="utf-8")
    return tasks_root, hidden_dir


class TestEvalScenarios(unittest.TestCase):
    def setUp(self) -> None:
        BUILD_ROOT.mkdir(parents=True, exist_ok=True)
        self.scratch = BUILD_ROOT / f"t-scn-{uuid.uuid4().hex[:8]}"
        self.scratch.mkdir()

    def tearDown(self) -> None:
        shutil.rmtree(self.scratch, ignore_errors=True)

    def test_defaults_and_unknown_scenario_rejection(self) -> None:
        self.assertEqual(scenarios.DEFAULT_SCENARIO, "ledger")
        self.assertEqual(scenarios.SCENARIOS, ("ledger", "interval-merge"))
        with self.assertRaises(checks.EvalError) as ctx:
            scenarios.validate_scenario_id("bogus")
        self.assertEqual(ctx.exception.exit_code, 2)
        self.assertIn("ledger", str(ctx.exception))
        self.assertIn("interval-merge", str(ctx.exception))

    def test_load_interval_merge_legacy_scenario(self) -> None:
        spec = scenarios.load_scenario("interval-merge")
        self.assertEqual(spec.id, "interval-merge")
        self.assertEqual(spec.acts, 1)
        self.assertIn("merge_intervals", spec.act1_prompt)
        self.assertIsNone(spec.act2_prompt)
        self.assertEqual(len(spec.brief_sha256), 64)

    def test_load_synthetic_ledger_scenario_and_hidden_suite_option_b(self) -> None:
        tasks_root, hidden_dir = _create_synthetic_ledger_fixtures(self.scratch)
        spec = scenarios.load_scenario(
            "ledger",
            tasks_root=tasks_root,
            suite_dir=hidden_dir,
            require_hidden_suite=True,
        )
        self.assertEqual(spec.id, "ledger")
        self.assertEqual(spec.acts, 2)
        self.assertEqual(spec.entrypoint, "ledger.py")
        self.assertIn("Act 1", spec.act1_prompt)
        self.assertIn("Act 2", spec.act2_prompt or "")
        self.assertEqual(spec.hidden_suite_dir, hidden_dir.resolve())
        self.assertEqual(len(spec.hidden_suite_sha256 or ""), 64)
        self.assertEqual(len(spec.rules_bob_sha256 or ""), 64)
        self.assertEqual(len(spec.rules_control_sha256 or ""), 64)
        self.assertEqual(len(spec.makefile_sha256 or ""), 64)
        self.assertEqual(spec.hidden_identifiers, ("LEDGER_HIDDEN_SENTINEL_1",))

        # OQ-6 Option B: missing repo-only hidden suite fails closed with exit 1 when required.
        empty_repo = self.scratch / "wheel_only"
        empty_repo.mkdir()
        with self.assertRaises(checks.EvalError) as ctx:
            scenarios.resolve_hidden_suite_dir("ledger", repo_root=empty_repo, required=True)
        self.assertEqual(ctx.exception.exit_code, 1)
        self.assertIn("--suite-dir", str(ctx.exception))

    def test_canary_store_permissions_hex16_and_deterministic_path(self) -> None:
        eval_root = self.scratch / ".evaluator"
        info = scenarios.create_canary_store(
            eval_root,
            "run-abc_1",
            hidden_identifiers=("LEDGER_HIDDEN_SENTINEL_1",),
        )
        self.assertNotIn("canary", info)
        self.assertEqual(len(info["canary_sha256"]), 64)

        canary_file = scenarios.canary_store_path(eval_root, "run-abc_1")
        self.assertEqual(canary_file, eval_root / "run-abc_1" / "canary.json")
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(os.lstat(eval_root).st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(os.lstat(canary_file.parent).st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(os.lstat(canary_file).st_mode), 0o600)

        loaded = scenarios.load_canary_token(eval_root, "run-abc_1")
        self.assertRegex(loaded["canary"], r"^BOBP_CANARY_[0-9a-f]{32}$")
        self.assertEqual(loaded["canary_sha256"], info["canary_sha256"])
        self.assertEqual(loaded["hidden_identifiers"], ["LEDGER_HIDDEN_SENTINEL_1"])

        for bad_id in ("", "../evil", "a/b", "a\\b", "-flag", ".hidden", "x" * 65):
            with self.subTest(run_id=bad_id):
                with self.assertRaises(checks.EvalError) as ctx:
                    scenarios.validate_run_id(bad_id)
                self.assertEqual(ctx.exception.exit_code, 2)


if __name__ == "__main__":
    unittest.main()
