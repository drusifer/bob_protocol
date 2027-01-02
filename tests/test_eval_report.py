"""Offline unit tests for `bobp.eval.report` (`score.json` v2, cohorts, eligibility, D3, G2-P3/P4)."""
from __future__ import annotations

import ast
import json
import os
import stat
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from bobp.eval import report, scenarios


def _seed_v2_workspace(
    parent: Path,
    name: str,
    *,
    run_mode: str = "bob",
    scenario: str = "interval-merge",
    harness: str = "claude",
    execution_kind: str = "synthetic",
    status: str = "completed",
    act1_completed: bool = True,
    act2_started: bool = False,
    act2_completed: bool | None = None,
    stop_reason: str = "default_stop",
    denials_count: int = 0,
    eval_elevated: bool = False,
    run_elevated: bool = False,
    exit_code: int = 0,
    timed_out: bool = False,
    solution: str | None = None,
    campaign: str | None = "camp-1",
    repeat_index: int = 0,
) -> tuple[Path, Path]:
    ws = parent / name
    logs = ws / "eval_logs"
    logs.mkdir(parents=True, exist_ok=True)
    eval_root = scenarios.default_evaluator_root(parent)
    cinfo = scenarios.create_canary_store(eval_root, name)
    eval_meta = {
        "schema_version": 1,
        "run_id": name,
        "label": name,
        "campaign": campaign,
        "repeat_index": repeat_index,
        "scenario": scenario,
        "run_mode": run_mode,
        "canary_sha256": cinfo["canary_sha256"],
        "elevated_permissions": eval_elevated,
        "permission_profile_sha": "a" * 64,
        "evaluator_fingerprint": {
            "scenario": scenario,
            "run_mode": run_mode,
            "prompts_sha256": "b" * 64,
            "permission_profile_sha": "a" * 64,
            "elevated_permissions": eval_elevated,
        },
    }
    (logs / "eval_meta.json").write_text(json.dumps(eval_meta), encoding="utf-8")
    run_meta = {
        "schema_version": 2,
        "run_id": name,
        "harness": harness,
        "model": "sonnet-test",
        "execution_kind": execution_kind,
        "elevated_permissions": run_elevated,
        "status": status,
        "stop_reason": stop_reason,
        "act1_completed": act1_completed,
        "act2_started": act2_started,
        "act2_completed": act2_completed,
        "permission_denials_count": denials_count,
        "session_ids": ["sess-1"],
        "elapsed_seconds": 3.5 + repeat_index,
        "act1_elapsed_seconds": 3.5 + repeat_index,
        "transition_elapsed_seconds": None,
        "act2_elapsed_seconds": None,
        "clock": "monotonic",
        "exit_code": exit_code,
        "timed_out": timed_out,
    }
    (logs / "run_meta.json").write_text(json.dumps(run_meta), encoding="utf-8")
    if solution is not None:
        (ws / "solution.py").write_text(solution, encoding="utf-8")
    return ws, eval_root


class ReportDAGAndSafetyTests(unittest.TestCase):
    def test_acyclic_imports(self) -> None:
        tree = ast.parse(Path("bobp/eval/report.py").read_text(encoding="utf-8"))
        forbidden = {"workspace", "orchestrator"}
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

    def test_schema_v1_rejected_with_upgrade_diagnostic_g2_p4(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "old-run"
            (ws / "eval_logs").mkdir(parents=True)
            (ws / "eval_logs" / "score.json").write_text(
                json.dumps({"schema_version": 1, "run_id": "old-run"}),
                encoding="utf-8",
            )
            with self.assertRaises(report.ReportError) as ctx:
                report.read_eval_report(ws)
            msg = str(ctx.exception).lower()
            self.assertIn("schema_version", msg)
            self.assertIn("1", msg)
            self.assertIn("bobp eval score", msg)

    def test_discover_score_files_checks_isjunction_on_direct_parent(self) -> None:
        from unittest import mock

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            logs = root / "eval_logs"
            logs.mkdir()
            sc = logs / "score.json"
            sc.write_text("{}", encoding="utf-8")
            with mock.patch("bobp.eval.report.os.path.isjunction", side_effect=lambda p: Path(p) == logs):
                found = report._discover_score_files(root)
            self.assertEqual(found, [])


class ReportV2EligibilityAndCohortTests(unittest.TestCase):
    def test_note3_elevated_permissions_comes_from_run_meta_and_splits_cohorts(self) -> None:
        with TemporaryDirectory() as tmp:
            parent = Path(tmp)
            ws_norm, er1 = _seed_v2_workspace(parent, "r-norm", eval_elevated=False, run_elevated=False)
            ws_elev, er2 = _seed_v2_workspace(parent, "r-elev", eval_elevated=False, run_elevated=True)
            tdir = parent / "empty-tdir"
            tdir.mkdir()
            s_norm = report.score_workspace(
                workspace=ws_norm,
                transcript_dir=tdir,
                evaluator_root=er1,
                skip_linters=True,
                skip_own_tests=True,
                skip_security_scan=True,
                skip_stub_check=True,
            )
            s_elev = report.score_workspace(
                workspace=ws_elev,
                transcript_dir=tdir,
                evaluator_root=er2,
                skip_linters=True,
                skip_own_tests=True,
                skip_security_scan=True,
                skip_stub_check=True,
            )
            self.assertFalse(s_norm["evaluator_fingerprint"]["elevated_permissions"])
            self.assertTrue(s_elev["evaluator_fingerprint"]["elevated_permissions"])
            self.assertNotEqual(s_norm["cohort_id"], s_elev["cohort_id"])
            if os.name != "nt":
                mode = stat.S_IMODE((ws_norm / "eval_logs" / "score.json").stat().st_mode)
                self.assertEqual(mode, 0o600)

            agg = report.read_eval_report(parent)
            self.assertEqual(agg["schema_version"], 2)
            self.assertEqual(len(agg["cohorts"]), 2)
            self.assertIn("elevated_permissions", agg["mismatched_fingerprint_keys"])

    def test_eligibility_gates_on_act1_completed_and_denials_and_control_na(self) -> None:
        good_sol = "def merge_intervals(items):\n    return []\n"
        with TemporaryDirectory() as tmp:
            parent = Path(tmp)
            # Completed status, but act1_completed=False and permission_denials_count=1 -> BOTH ineligible!
            ws_cut, er1 = _seed_v2_workspace(
                parent,
                "r-cutoff",
                status="completed",
                act1_completed=False,
                stop_reason="default_stop",
                denials_count=1,
                solution=good_sol,
            )
            # Control run completed cleanly with passing solution -> what eligible, how N/A.
            ws_ctrl, er2 = _seed_v2_workspace(parent, "r-ctrl", run_mode="control", solution=good_sol)
            # Non-Claude / missing transcript Bob run with passing solution -> what eligible, how INELIGIBLE (OQ-4).
            ws_nolog, er3 = _seed_v2_workspace(parent, "r-nolog", harness="codex", run_mode="bob", solution=good_sol)
            tdir = parent / "empty"
            tdir.mkdir()
            pass_chk = {"status": "PASS", "failing_cases": []}
            pass_scan = {"quality": 100, "findings": []}
            from unittest import mock
            with (
                mock.patch("bobp.eval.checks.check_candidate", return_value=pass_chk),
                mock.patch("bobp.eval.checks.scan_source", return_value=pass_scan),
            ):
                s_cut = report.score_workspace(workspace=ws_cut, transcript_dir=tdir, evaluator_root=er1, skip_linters=True, skip_own_tests=True, skip_security_scan=True, skip_stub_check=True)
                s_ctrl = report.score_workspace(workspace=ws_ctrl, transcript_dir=tdir, evaluator_root=er2, skip_linters=True, skip_own_tests=True, skip_security_scan=True, skip_stub_check=True)
                s_nolog = report.score_workspace(workspace=ws_nolog, transcript_dir=tdir, evaluator_root=er3, skip_linters=True, skip_own_tests=True, skip_security_scan=True, skip_stub_check=True)

            self.assertFalse(s_cut["eligibility"]["what"]["eligible"])
            self.assertIn("act1_incomplete", s_cut["eligibility"]["what"]["failed_conditions"])
            self.assertIn("permission_denials_present", s_cut["eligibility"]["what"]["failed_conditions"])
            self.assertFalse(s_cut["eligibility"]["how"]["eligible"])
            self.assertEqual(s_cut["eligibility"]["how"]["status"], "INELIGIBLE")

            self.assertTrue(s_ctrl["eligibility"]["what"]["eligible"])
            self.assertIsNone(s_ctrl["eligibility"]["how"]["eligible"])
            self.assertEqual(s_ctrl["eligibility"]["how"]["status"], "N/A")

            self.assertTrue(s_nolog["eligibility"]["what"]["eligible"])
            self.assertFalse(s_nolog["eligibility"]["how"]["eligible"])
            self.assertIn("transcript_unavailable", s_nolog["eligibility"]["how"]["failed_conditions"])

    def test_d1_eligibility_rejects_failing_what_how_and_act2_regression(self) -> None:
        from unittest import mock

        with TemporaryDirectory() as tmp:
            parent = Path(tmp)
            tdir = parent / "empty"
            tdir.mkdir()

            # (a) All-fail ledger Bob run -> what ineligible, how ineligible.
            ws_allfail, er_a = _seed_v2_workspace(parent, "r-allfail", scenario="ledger", run_mode="bob")
            all_fail_what = {
                "what": {
                    "act1": {
                        "acceptance": {"status": "FAIL", "passed": 0, "failed": 2},
                        "linters": {"status": "unavailable", "tools": {}},
                        "own_tests": {"status": "FAIL"},
                        "security_scan": {"status": "fail"},
                        "stub_check": {"status": "FAIL"},
                    },
                    "act2": {
                        "acceptance": {"status": "FAIL", "passed": 0, "failed": 3},
                        "linters": {"status": "unavailable", "tools": {}},
                        "own_tests": {"status": "FAIL"},
                        "security_scan": {"status": "fail"},
                        "stub_check": {"status": "FAIL"},
                    },
                    "delta": None,
                },
                "linter_config_sha256": "c" * 64,
                "linter_versions": {},
                "hints": [],
            }
            all_fail_audit = {
                "how": {
                    "invariants": {},
                    "summary": {"pass": 0, "fail": 6, "na": 0, "unavailable": 0, "incomplete": 0},
                    "anti_patterns": {"counts": {}, "items": []},
                    "permission_denials": {"count": 0, "items": []},
                    "canary_peek": {"status": "PASS", "matches": []},
                    "transcript_available": True,
                },
                "tokens": {"total_tokens": None},
                "timing": {"elapsed_seconds": 1.0},
                "rework_cycles": 0,
                "hints": [],
            }
            with (
                mock.patch("bobp.eval.scoring.score_workspace_what", return_value=all_fail_what),
                mock.patch("bobp.eval.audit.audit_workspace", return_value=all_fail_audit),
            ):
                s_a = report.score_workspace(workspace=ws_allfail, transcript_dir=tdir, evaluator_root=er_a)
            self.assertEqual(s_a["correctness"], "FAIL")
            self.assertFalse(s_a["eligibility"]["what"]["eligible"])
            self.assertFalse(s_a["eligibility"]["how"]["eligible"])
            self.assertEqual(s_a["eligibility"]["how"]["status"], "INELIGIBLE")
            self.assertIn("how_invariants_failed", s_a["eligibility"]["how"]["failed_conditions"])

            # (b) Failing interval-merge run -> what ineligible.
            ws_im, er_b = _seed_v2_workspace(parent, "r-im-fail", scenario="interval-merge", solution="def merge_intervals(x): return [[999]]\n")
            with mock.patch("bobp.eval.checks.check_candidate", return_value={"status": "FAIL", "failing_cases": ["c1"]}):
                s_b = report.score_workspace(workspace=ws_im, transcript_dir=tdir, evaluator_root=er_b)
            self.assertEqual(s_b["correctness"], "FAIL")
            self.assertFalse(s_b["eligibility"]["what"]["eligible"])
            self.assertFalse(s_b["eligibility"]["how"]["eligible"])

            # (c) Act 2 regression (act1=PASS, act2=FAIL) -> correctness=FAIL, what ineligible.
            ws_reg, er_c = _seed_v2_workspace(parent, "r-reg", scenario="ledger", run_mode="bob", act2_started=True, act2_completed=True)
            reg_what = {
                "what": {
                    "act1": {
                        "acceptance": {"status": "PASS", "passed": 2, "failed": 0},
                        "linters": {"status": "unavailable", "tools": {}},
                        "own_tests": {"status": "PASS"},
                        "security_scan": {"status": "unavailable"},
                        "stub_check": {"status": "PASS"},
                    },
                    "act2": {
                        "acceptance": {"status": "FAIL", "passed": 1, "failed": 1},
                        "linters": {"status": "unavailable", "tools": {}},
                        "own_tests": {"status": "PASS"},
                        "security_scan": {"status": "unavailable"},
                        "stub_check": {"status": "PASS"},
                    },
                    "delta": None,
                },
                "linter_config_sha256": "c" * 64,
                "linter_versions": {},
                "hints": [],
            }
            pass_audit = {
                "how": {
                    "invariants": {},
                    "summary": {"pass": 6, "fail": 0, "na": 0, "unavailable": 0, "incomplete": 0},
                    "anti_patterns": {"counts": {}, "items": []},
                    "permission_denials": {"count": 0, "items": []},
                    "canary_peek": {"status": "PASS", "matches": []},
                    "transcript_available": True,
                },
                "tokens": {"total_tokens": 100},
                "timing": {"elapsed_seconds": 2.0},
                "rework_cycles": 0,
                "hints": [],
            }
            with (
                mock.patch("bobp.eval.scoring.score_workspace_what", return_value=reg_what),
                mock.patch("bobp.eval.audit.audit_workspace", return_value=pass_audit),
            ):
                s_c = report.score_workspace(workspace=ws_reg, transcript_dir=tdir, evaluator_root=er_c)
            self.assertEqual(s_c["correctness"], "FAIL")
            self.assertFalse(s_c["eligibility"]["what"]["eligible"])
            self.assertFalse(s_c["eligibility"]["how"]["eligible"])

            # (d) Valid passing ledger run (unavailable security_scan stays non-blocking) + N1 bobp_bin forwarding.
            ws_ok, er_d = _seed_v2_workspace(parent, "r-ok", scenario="ledger", run_mode="bob", act2_started=True, act2_completed=True)
            fake_bobp = ws_ok / ".venv" / "bin" / "bobp"
            fake_bobp.parent.mkdir(parents=True, exist_ok=True)
            fake_bobp.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            ok_what = json.loads(json.dumps(reg_what))
            ok_what["what"]["act2"]["acceptance"] = {"status": "PASS", "passed": 3, "failed": 0}
            seen_bobp: list[Path | None] = []

            def _capture_what(*args, **kwargs):
                seen_bobp.append(kwargs.get("bobp_bin"))
                return ok_what

            with (
                mock.patch("bobp.eval.scoring.score_workspace_what", side_effect=_capture_what),
                mock.patch("bobp.eval.audit.audit_workspace", return_value=pass_audit),
            ):
                s_d = report.score_workspace(workspace=ws_ok, transcript_dir=tdir, evaluator_root=er_d)
            self.assertEqual(s_d["correctness"], "PASS")
            self.assertTrue(s_d["eligibility"]["what"]["eligible"])
            self.assertTrue(s_d["eligibility"]["how"]["eligible"])
            self.assertEqual(s_d["eligibility"]["how"]["status"], "ELIGIBLE")
            self.assertEqual(seen_bobp, [fake_bobp])

    def test_repeat_aggregation_n1_warning_and_120_col_table_g2_p3(self) -> None:
        with TemporaryDirectory() as tmp:
            parent = Path(tmp)
            ws1, er1 = _seed_v2_workspace(parent, "r1", repeat_index=0, run_mode="control", execution_kind="synthetic")
            ws2, er2 = _seed_v2_workspace(parent, "r2", repeat_index=1, run_mode="control", execution_kind="synthetic")
            ws3, er3 = _seed_v2_workspace(parent, "r3", repeat_index=2, run_mode="bob", execution_kind="live")
            tdir = parent / "empty"
            tdir.mkdir()
            for ws, er in ((ws1, er1), (ws2, er2), (ws3, er3)):
                report.score_workspace(workspace=ws, transcript_dir=tdir, evaluator_root=er, skip_linters=True, skip_own_tests=True, skip_security_scan=True, skip_stub_check=True)
            # Align r1 & r2 canary_sha? Actually canary_sha256 is per-run unique, so cohort_id must IGNORE canary_sha256!
            agg = report.read_eval_report(parent)
            ctrl_cohorts = [c for c in agg["cohorts"] if c["run_mode"] == "control"]
            self.assertEqual(len(ctrl_cohorts), 1, f"per-run canary_sha256 must not split repeats: {agg['cohorts']}")
            self.assertEqual(ctrl_cohorts[0]["n"], 2)
            self.assertEqual(ctrl_cohorts[0]["stats"]["elapsed_seconds"]["min"], 3.5)
            self.assertEqual(ctrl_cohorts[0]["stats"]["elapsed_seconds"]["median"], 4.0)
            self.assertEqual(ctrl_cohorts[0]["stats"]["elapsed_seconds"]["max"], 4.5)
            self.assertIsNone(ctrl_cohorts[0]["warning"])

            bob_cohorts = [c for c in agg["cohorts"] if c["run_mode"] == "bob"]
            self.assertEqual(len(bob_cohorts), 1)
            self.assertEqual(bob_cohorts[0]["n"], 1)
            self.assertEqual(bob_cohorts[0]["warning"], "WARNING: n=1 — variability unestablished")

            table = report.format_table(agg)
            self.assertIn("SYNTHETIC", table)
            self.assertIn("CONTROL", table)
            self.assertIn("LIVE", table)
            self.assertIn("WARNING: n=1", table)
            self.assertNotIn("token × time", table.lower())
            self.assertNotIn("composite", table.lower())
            for line in table.splitlines():
                self.assertLessEqual(len(line), 120, f"line exceeds 120 cols ({len(line)}): {line!r}")

    def test_check7_redacts_secrets_and_control_chars_in_report_table_and_json(self) -> None:
        with TemporaryDirectory() as tmp:
            parent = Path(tmp)
            ws, er = _seed_v2_workspace(parent, "r-sec", run_mode="control")
            tdir = parent / "empty"
            tdir.mkdir()
            score = report.score_workspace(
                workspace=ws,
                transcript_dir=tdir,
                evaluator_root=er,
                skip_linters=True,
                skip_own_tests=True,
                skip_security_scan=True,
                skip_stub_check=True,
            )
            score["notes"] = ["leaked sk-ant-SECRETKEY1234567890\x1b[31m"]
            (ws / "eval_logs" / "score.json").write_text(json.dumps(score), encoding="utf-8")
            agg = report.read_eval_report(parent)
            dumped = json.dumps(agg)
            self.assertNotIn("sk-ant-", dumped)
            self.assertNotIn("SECRETKEY1234567890", dumped)
            self.assertNotIn("\x1b", dumped)
            table = report.format_table(agg)
            self.assertNotIn("\x1b", table)
            out_json = parent / "report.json"
            report.write_json_report(agg, out_json)
            if os.name != "nt":
                self.assertEqual(stat.S_IMODE(out_json.stat().st_mode), 0o600)


if __name__ == "__main__":
    unittest.main()
