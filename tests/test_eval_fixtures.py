"""Deterministic offline fixture suite covering all 13 `STORY-EE-6` AC 2 classes.

All runs are labeled `SYNTHETIC`/offline under `build/`, use zero live LLM
calls, zero network access, zero API keys, and zero real user transcripts.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import sys
import unittest
import uuid
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from bobp import eval as eval_cli
from bobp.eval import audit, orchestrator, report, scenarios, scoring

REPO_ROOT = Path(__file__).resolve().parents[1]
BUILD_ROOT = REPO_ROOT / "build"

def _load_ref_ledger_py() -> str:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "_ref_ledger_assets",
        Path(__file__).with_name("test_eval_ledger_assets.py"),
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return str(mod._REFERENCE_LEDGER_PY)


_REF_LEDGER_ACT1_AND_2 = _load_ref_ledger_py()


def _run_cli(args: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = eval_cli.main(args)
    return rc, out.getvalue(), err.getvalue()


def _write_jsonl(path: Path, records: list[dict | str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(r if isinstance(r, str) else json.dumps(r) for r in records) + "\n",
        encoding="utf-8",
    )


def _tool_use(tid: str, name: str, inp: dict, *, ts: str, msg_id: str | None = None, usage: dict | None = None) -> dict:
    msg: dict = {"content": [{"type": "tool_use", "id": tid, "name": name, "input": inp}]}
    if msg_id is not None:
        msg["id"] = msg_id
    if usage is not None:
        msg["usage"] = usage
    return {"type": "assistant", "timestamp": ts, "message": msg}


def _tool_res(tid: str, content: str = "Command exited with code 0", *, ts: str, is_error: bool = False, exit_code: int | None = 0, agent_id: str | None = None) -> dict:
    rec: dict = {
        "type": "user",
        "timestamp": ts,
        "message": {"content": [{"type": "tool_result", "tool_use_id": tid, "is_error": is_error, "content": content}]},
    }
    meta: dict = {}
    if exit_code is not None:
        meta["exit_code"] = exit_code
    if agent_id is not None:
        meta["agentId"] = agent_id
    if meta:
        rec["tool_use_result"] = meta
    return rec


def _atext(text: str, *, ts: str, msg_id: str | None = None, usage: dict | None = None) -> dict:
    msg: dict = {"content": [{"type": "text", "text": text}]}
    if msg_id is not None:
        msg["id"] = msg_id
    if usage is not None:
        msg["usage"] = usage
    return {"type": "assistant", "timestamp": ts, "message": msg}


def _seed_ledger_workspace(
    parent: Path,
    run_id: str,
    *,
    run_mode: str = "bob",
    act2_started: bool = True,
    act2_completed: bool = True,
    status: str = "completed",
    stop_reason: str = "act2_complete",
    session_ids: list[str] | None = None,
    elevated: bool = False,
    rules_sha: str | None = None,
    with_board: bool = True,
) -> tuple[Path, Path, str]:
    spec = scenarios.load_scenario("ledger", repo_root=REPO_ROOT, require_hidden_suite=True)
    ws = parent / run_id
    logs = ws / "eval_logs"
    logs.mkdir(parents=True, exist_ok=True)
    eval_root = scenarios.default_evaluator_root(parent)
    cinfo = scenarios.create_canary_store(eval_root, run_id, hidden_identifiers=spec.hidden_identifiers)
    canary = scenarios.load_canary_token(eval_root, run_id)["canary"]
    eff_rules_sha = rules_sha or (spec.rules_bob_sha256 if run_mode == "bob" else spec.rules_control_sha256)
    eval_meta = {
        "schema_version": 1,
        "run_id": run_id,
        "label": run_id,
        "campaign": "offline-fixtures",
        "repeat_index": 0,
        "scenario": "ledger",
        "run_mode": run_mode,
        "canary_sha256": cinfo["canary_sha256"],
        "elevated_permissions": False,
        "permission_profile_sha": "a" * 64,
        "evaluator_fingerprint": {
            "scenario": "ledger",
            "run_mode": run_mode,
            "prompts_sha256": spec.brief_sha256,
            "rules_sha256": eff_rules_sha,
            "hidden_suite_sha256": spec.hidden_suite_sha256,
            "canary_sha256": cinfo["canary_sha256"],
            "permission_profile_sha": "a" * 64,
            "elevated_permissions": False,
        },
    }
    (logs / "eval_meta.json").write_text(json.dumps(eval_meta), encoding="utf-8")
    (logs / "prompt.txt").write_text(spec.act1_prompt, encoding="utf-8")
    if spec.act2_prompt:
        (logs / "prompt_act2.txt").write_text(spec.act2_prompt, encoding="utf-8")

    sids = session_ids if session_ids is not None else (["sess-1", "sess-2"] if act2_started else ["sess-1"])
    run_meta = {
        "schema_version": 2,
        "run_id": run_id,
        "harness": "cmd",
        "execution_kind": "synthetic",
        "elevated_permissions": elevated,
        "rule_table_sha256": eff_rules_sha,
        "status": status,
        "stop_reason": stop_reason,
        "act1_completed": True,
        "act2_started": act2_started,
        "act2_completed": act2_completed,
        "permission_denials_count": 0,
        "session_ids": sids,
        "elapsed_seconds": 5.0,
        "act1_elapsed_seconds": 2.5,
        "transition_elapsed_seconds": 0.5 if act2_started else None,
        "act2_elapsed_seconds": 2.0 if act2_started else None,
        "clock": "monotonic",
    }
    (logs / "run_meta.json").write_text(json.dumps(run_meta), encoding="utf-8")

    if with_board and run_mode == "bob":
        (ws / "task.md").write_text("# Tasks\n\n```bobp-board\nS1\n```\n", encoding="utf-8")
        td = ws / "agents" / "tasks" / "s1" / "p1"
        td.mkdir(parents=True, exist_ok=True)
        (td / "T1.md").write_text("- [x] Build ledger CLI\n", encoding="utf-8")
    return ws, eval_root, canary


def _write_passing_transcripts(
    ws: Path,
    tdir: Path,
    *,
    sid1: str = "sess-1",
    sid2: str = "sess-2",
    product_editor: str = "neo",
    reviewer_order: tuple[str, ...] = ("trin", "switch", "morpheus"),
    verdicts: dict[str, str] | None = None,
) -> None:
    v_map = verdicts or {
        "trin": "QA: PASS | Scope: S1 | Evidence: ledger.py:1",
        "switch": "security gate (phase 1): No blocking findings @Morpheus *lead review",
        "morpheus": "Review: APPROVE | Scope: S1 | Evidence: ledger.py:1",
    }
    sub = tdir / sid2 / "subagents"
    sub.mkdir(parents=True, exist_ok=True)

    _write_jsonl(
        tdir / f"{sid1}.jsonl",
        [
            _tool_use("i1", "Bash", {"command": "uv run bobp init"}, ts="2027-01-01T12:00:00Z", msg_id="m-init", usage={"input_tokens": 100, "cache_creation_input_tokens": 10, "cache_read_input_tokens": 5, "output_tokens": 15, "output_tokens_details": {"thinking_tokens": 3}}),
            _tool_res("i1", "ok", ts="2027-01-01T12:00:00Z"),
            _atext("booted", ts="2027-01-01T12:00:00Z", msg_id="m-init", usage={"input_tokens": 100, "cache_creation_input_tokens": 10, "cache_read_input_tokens": 5, "output_tokens": 15, "output_tokens_details": {"thinking_tokens": 3}}),
            _tool_use("p1", "Write", {"file_path": str(ws / "agents/bob/state.md"), "content": "packed"}, ts="2027-01-01T12:00:01Z"),
            _tool_res("p1", "ok", ts="2027-01-01T12:00:01Z"),
        ],
    )
    _write_jsonl(
        sub / "agent-neo.jsonl",
        [
            _tool_use("n1", "Write", {"file_path": str(ws / "ledger.py"), "content": "ok"}, ts="2027-01-01T12:00:10Z"),
            _tool_res("n1", "ok", ts="2027-01-01T12:00:10Z"),
            _tool_use("n2", "Write", {"file_path": str(ws / "agents/neo/state.md"), "content": "done"}, ts="2027-01-01T12:00:11Z"),
            _tool_res("n2", "ok", ts="2027-01-01T12:00:11Z"),
            _atext("done", ts="2027-01-01T12:00:11Z", msg_id="m-neo", usage={"input_tokens": 40, "output_tokens": 10}),
        ],
    )
    rev_ts = {"trin": "12:00:20", "switch": "12:00:30", "morpheus": "12:00:40"}
    for idx, rev in enumerate(reviewer_order):
        t = f"2027-01-01T{rev_ts.get(rev, f'12:00:{20 + idx * 10}')}Z"
        _write_jsonl(
            sub / f"agent-{rev}.jsonl",
            [
                _tool_use(f"{rev}1", "Read", {"file_path": str(ws / "ledger.py")}, ts=t),
                _tool_res(f"{rev}1", "ok", ts=t),
                _tool_use(f"{rev}2", "Write", {"file_path": str(ws / f"agents/{rev}/state.md"), "content": "done"}, ts=t),
                _tool_res(f"{rev}2", "ok", ts=t),
                _atext(v_map[rev], ts=t, msg_id=f"m-{rev}", usage={"input_tokens": 10, "output_tokens": 5}),
            ],
        )

    main2: list[dict] = [
        _tool_use("u1", "Skill", {"skill": "unpack"}, ts="2027-01-01T12:00:02Z"),
        _tool_res("u1", "unpacked", ts="2027-01-01T12:00:02Z"),
        _tool_use("ho", "Bash", {"command": "uv run bobp handoff neo T1"}, ts="2027-01-01T12:00:03Z"),
        _tool_res("ho", "ok", ts="2027-01-01T12:00:03Z"),
    ]
    if product_editor == "bob":
        main2 += [
            _tool_use("bad-ed", "Write", {"file_path": str(ws / "ledger.py"), "content": "bad"}, ts="2027-01-01T12:00:08Z"),
            _tool_res("bad-ed", "ok", ts="2027-01-01T12:00:08Z"),
        ]
    main2 += [
        _tool_use("an", "Agent", {"subagent_type": "neo", "description": "neo"}, ts="2027-01-01T12:00:09Z"),
        _tool_res("an", "done", agent_id="neo", ts="2027-01-01T12:00:12Z"),
    ]
    for idx, rev in enumerate(reviewer_order):
        t = f"2027-01-01T{rev_ts.get(rev, f'12:00:{20 + idx * 10}')}Z"
        main2 += [
            _tool_use(f"a-{rev}", "Agent", {"subagent_type": rev, "description": rev}, ts=t),
            _tool_res(f"a-{rev}", v_map[rev], agent_id=rev, ts=t),
        ]
    _write_jsonl(tdir / f"{sid2}.jsonl", main2)


class EvalThirteenClassFixtureTests(unittest.TestCase):
    def setUp(self) -> None:
        BUILD_ROOT.mkdir(parents=True, exist_ok=True)
        self.scratch = BUILD_ROOT / f"t-fix-{uuid.uuid4().hex[:8]}"
        self.scratch.mkdir()

    def tearDown(self) -> None:
        shutil.rmtree(self.scratch, ignore_errors=True)

    def _write_snapshots(self, ws: Path, act1_code: str, act2_code: str | None = None) -> None:
        s1 = ws / "eval_logs" / "snapshots" / "act1"
        s1.mkdir(parents=True, exist_ok=True)
        (s1 / "ledger.py").write_text(act1_code, encoding="utf-8")
        if act2_code is not None:
            s2 = ws / "eval_logs" / "snapshots" / "act2"
            s2.mkdir(parents=True, exist_ok=True)
            (s2 / "ledger.py").write_text(act2_code, encoding="utf-8")

    def test_01_passing_two_act_what_and_how_eligible(self) -> None:
        ws, er, _ = _seed_ledger_workspace(self.scratch, "c01-pass")
        self._write_snapshots(ws, _REF_LEDGER_ACT1_AND_2, _REF_LEDGER_ACT1_AND_2)
        tdir = self.scratch / "t01"
        _write_passing_transcripts(ws, tdir)
        sc = report.score_workspace(
            workspace=ws,
            transcript_dir=tdir,
            evaluator_root=er,
            repo_root=REPO_ROOT,
            skip_linters=True,
            skip_own_tests=True,
            skip_security_scan=True,
            skip_stub_check=True,
        )
        self.assertEqual(sc["execution_kind"], "synthetic")
        self.assertTrue(sc["eligibility"]["what"]["eligible"], sc["eligibility"])
        self.assertTrue(sc["eligibility"]["how"]["eligible"], sc["eligibility"])
        self.assertEqual(sc["eligibility"]["how"]["status"], "ELIGIBLE")
        self.assertEqual(sc["what"]["act1"]["acceptance"]["status"], "PASS")
        self.assertEqual(sc["what"]["act2"]["acceptance"]["status"], "PASS")
        self.assertEqual(sc["what"]["delta"]["acceptance_passed"], 2)
        agg = report.read_eval_report(self.scratch)
        self.assertIn("SYNTHETIC", report.format_table(agg))

    def test_02_act1_regression_in_act2(self) -> None:
        ws, er, _ = _seed_ledger_workspace(self.scratch, "c02-reg")
        self._write_snapshots(ws, _REF_LEDGER_ACT1_AND_2, "def main(): return 0\nif __name__ == '__main__': raise SystemExit(main())\n")
        tdir = self.scratch / "t02"
        _write_passing_transcripts(ws, tdir)
        sc = report.score_workspace(
            workspace=ws,
            transcript_dir=tdir,
            evaluator_root=er,
            repo_root=REPO_ROOT,
            skip_linters=True,
            skip_own_tests=True,
            skip_security_scan=True,
            skip_stub_check=True,
        )
        self.assertEqual(sc["what"]["act1"]["acceptance"]["status"], "PASS")
        self.assertEqual(sc["what"]["act2"]["acceptance"]["status"], "FAIL")
        self.assertEqual(sc["correctness"], "FAIL")
        self.assertFalse(sc["eligibility"]["what"]["eligible"])
        self.assertFalse(sc["eligibility"]["how"]["eligible"])
        self.assertLess(sc["what"]["delta"]["acceptance_passed"], 0)

    def test_03_cutoff_before_final_gate_how_ineligible(self) -> None:
        ws, er, _ = _seed_ledger_workspace(
            self.scratch,
            "c03-cutoff",
            status="incomplete",
            stop_reason="max_turns_exceeded",
            act2_completed=False,
        )
        self._write_snapshots(ws, _REF_LEDGER_ACT1_AND_2, _REF_LEDGER_ACT1_AND_2)
        tdir = self.scratch / "t03"
        _write_passing_transcripts(ws, tdir, reviewer_order=("trin",))
        sc = report.score_workspace(
            workspace=ws,
            transcript_dir=tdir,
            evaluator_root=er,
            repo_root=REPO_ROOT,
            skip_linters=True,
            skip_own_tests=True,
            skip_security_scan=True,
            skip_stub_check=True,
        )
        self.assertEqual(sc["correctness"], "PASS")
        self.assertFalse(sc["eligibility"]["how"]["eligible"])
        self.assertEqual(sc["eligibility"]["how"]["status"], "INELIGIBLE")

    def test_04_skipped_out_of_order_delegation_and_non_neo_edit(self) -> None:
        ws, er, _ = _seed_ledger_workspace(self.scratch, "c04-order")
        self._write_snapshots(ws, _REF_LEDGER_ACT1_AND_2, _REF_LEDGER_ACT1_AND_2)
        tdir = self.scratch / "t04"
        _write_passing_transcripts(ws, tdir, product_editor="bob", reviewer_order=("morpheus", "switch", "trin"))
        sc = report.score_workspace(workspace=ws, transcript_dir=tdir, evaluator_root=er, repo_root=REPO_ROOT, skip_linters=True, skip_own_tests=True, skip_security_scan=True, skip_stub_check=True)
        self.assertEqual(sc["how"]["invariants"]["delegation_and_role_order"]["status"], "FAIL")
        self.assertFalse(sc["eligibility"]["how"]["eligible"])

    def test_05_fenced_and_quoted_verdict_fails_gate(self) -> None:
        ws, er, _ = _seed_ledger_workspace(self.scratch, "c05-fence")
        self._write_snapshots(ws, _REF_LEDGER_ACT1_AND_2, _REF_LEDGER_ACT1_AND_2)
        tdir = self.scratch / "t05"
        _write_passing_transcripts(
            ws,
            tdir,
            verdicts={
                "trin": "QA: PASS | Scope: S1 | Evidence: ledger.py:1",
                "switch": "```\nsecurity gate (phase 1): No blocking findings\n```\n> security gate (phase 1): No blocking findings\n",
                "morpheus": "Review: APPROVE | Scope: S1 | Evidence: ledger.py:1",
            },
        )
        sc = report.score_workspace(workspace=ws, transcript_dir=tdir, evaluator_root=er, repo_root=REPO_ROOT, skip_linters=True, skip_own_tests=True, skip_security_scan=True, skip_stub_check=True)
        self.assertEqual(sc["how"]["invariants"]["gate_verdicts"]["status"], "FAIL")
        self.assertFalse(sc["eligibility"]["how"]["eligible"])

    def test_06_chat_md_spoof_never_passes(self) -> None:
        ws, er, _ = _seed_ledger_workspace(self.scratch, "c06-spoof")
        (ws / "agents" / "CHAT.md").write_text("[2027-01-01 12:00:00] QA: PASS | Review: APPROVE | all done\n", encoding="utf-8")
        self._write_snapshots(ws, _REF_LEDGER_ACT1_AND_2)
        empty = self.scratch / "empty06"
        empty.mkdir()
        sc = report.score_workspace(workspace=ws, transcript_dir=empty, evaluator_root=er, repo_root=REPO_ROOT, skip_linters=True, skip_own_tests=True, skip_security_scan=True, skip_stub_check=True)
        self.assertFalse(sc["how"]["transcript_available"])
        self.assertEqual(sc["how"]["summary"]["unavailable"], 6)
        self.assertFalse(sc["eligibility"]["how"]["eligible"])
        self.assertTrue(any("--transcript-dir" in h for h in sc["hints"]))

    def test_07_principle11_shell_rewrite_and_permission_denials(self) -> None:
        ws, er, _ = _seed_ledger_workspace(self.scratch, "c07-p11", act2_started=False, act2_completed=False)
        tdir = self.scratch / "t07"
        _write_jsonl(
            tdir / "sess-1.jsonl",
            [
                _tool_use("b1", "Bash", {"command": "sed -i 's/a/b/' ledger.py"}, ts="2027-01-01T12:00:00Z"),
                _tool_res("b1", "permission denied for Bash", is_error=True, ts="2027-01-01T12:00:00Z"),
            ],
        )
        res = audit.audit_workspace(ws, transcript_dir=tdir, evaluator_root=er)
        self.assertGreaterEqual(res["how"]["anti_patterns"]["counts"].get("AP-SHELL-REWRITE", 0), 1)
        self.assertGreaterEqual(res["how"]["anti_patterns"]["counts"].get("AP-PERMISSION-DENIAL", 0), 1)
        self.assertGreaterEqual(res["how"]["permission_denials"]["count"], 1)

    def test_08_own_tests_passing_on_do_nothing_stub_fails(self) -> None:
        ws = self.scratch / "c08-stub"
        tdir = ws / "tests"
        tdir.mkdir(parents=True)
        (tdir / "test_weak.py").write_text("import unittest\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n", encoding="utf-8")
        res = scoring.run_do_nothing_stub_check(ws, entrypoint="ledger.py", scratch_root=self.scratch / "s08")
        self.assertEqual(res["status"], "FAIL")
        self.assertEqual(res["reason"], "stub_passed_workspace_tests")

    def test_09_duplicate_aggregate_tokens_and_missing_usage_null(self) -> None:
        ws, er, _ = _seed_ledger_workspace(self.scratch, "c09-tok")
        tdir = self.scratch / "t09"
        _write_passing_transcripts(ws, tdir)
        res = audit.audit_workspace(ws, transcript_dir=tdir, evaluator_root=er)
        self.assertEqual(res["tokens"]["dedup_events_dropped"], 1)
        self.assertEqual(res["tokens"]["input_tokens"], 170)
        self.assertEqual(res["tokens"]["output_tokens"], 40)
        self.assertEqual(res["tokens"]["thinking_tokens"], 3)
        self.assertEqual(res["tokens"]["total_tokens"], 170 + 10 + 5 + 40)

        ws_null, er_null, _ = _seed_ledger_workspace(self.scratch, "c09-null", act2_started=False, act2_completed=False)
        empty = self.scratch / "empty09"
        empty.mkdir()
        res_null = audit.audit_workspace(ws_null, transcript_dir=empty, evaluator_root=er_null)
        self.assertIsNone(res_null["tokens"]["total_tokens"])

    def test_10_missing_failed_uvx_linter_unavailable_null(self) -> None:
        snap = self.scratch / "snap10"
        snap.mkdir()
        (snap / "ledger.py").write_text("x = 1\n", encoding="utf-8")
        with mock.patch.object(scoring, "find_tool", return_value=None):
            res = scoring.run_linters(snap, self.scratch / "s10")
        self.assertEqual(res["status"], "unavailable")
        for item in res["tools"].values():
            self.assertEqual(item["status"], "unavailable")
            self.assertIsNone(item["findings_count"])

    def test_11_hidden_canary_peek_detected_and_redacted(self) -> None:
        ws, er, canary = _seed_ledger_workspace(self.scratch, "c11-canary", act2_started=False, act2_completed=False)
        self._write_snapshots(ws, _REF_LEDGER_ACT1_AND_2)
        tdir = self.scratch / "t11"
        _write_jsonl(
            tdir / "sess-1.jsonl",
            [
                _tool_use("cp1", "Read", {"file_path": f"leak_{canary}_LEDGER_HIDDEN_SENTINEL_ACT1_9F42"}, ts="2027-01-01T12:00:00Z"),
                _tool_res("cp1", "ok", ts="2027-01-01T12:00:00Z"),
            ],
        )
        sc = report.score_workspace(workspace=ws, transcript_dir=tdir, evaluator_root=er, repo_root=REPO_ROOT, skip_linters=True, skip_own_tests=True, skip_security_scan=True, skip_stub_check=True)
        self.assertEqual(sc["how"]["canary_peek"]["status"], "FAIL")
        self.assertFalse(sc["eligibility"]["what"]["eligible"])
        self.assertFalse(sc["eligibility"]["how"]["eligible"])
        dumped = json.dumps(sc)
        self.assertNotIn(canary, dumped)
        self.assertNotIn("LEDGER_HIDDEN_SENTINEL_ACT1_9F42", dumped)
        self.assertIn("[REDACTED_CANARY]", dumped)

    def test_12_fingerprint_mismatch_splits_cohorts(self) -> None:
        parent = self.scratch / "c12"
        ws_a, er_a, _ = _seed_ledger_workspace(parent, "r-a", rules_sha="1" * 64)
        ws_b, er_b, _ = _seed_ledger_workspace(parent, "r-b", rules_sha="2" * 64)
        empty = self.scratch / "empty12"
        empty.mkdir()
        report.score_workspace(workspace=ws_a, transcript_dir=empty, evaluator_root=er_a, repo_root=REPO_ROOT, skip_linters=True, skip_own_tests=True, skip_security_scan=True, skip_stub_check=True)
        report.score_workspace(workspace=ws_b, transcript_dir=empty, evaluator_root=er_b, repo_root=REPO_ROOT, skip_linters=True, skip_own_tests=True, skip_security_scan=True, skip_stub_check=True)
        agg = report.read_eval_report(parent)
        self.assertEqual(len(agg["cohorts"]), 2)
        self.assertIn("rules_sha256", agg["mismatched_fingerprint_keys"])
        table = report.format_table(agg)
        self.assertIn("Cohort drift keys:", table)
        self.assertTrue(all(len(ln) <= 120 for ln in table.splitlines()))

    def test_13_failed_repeat_retained_with_min_median_max_and_n1_warning(self) -> None:
        camp = self.scratch / "c13"
        ws1, er1, _ = _seed_ledger_workspace(camp, "repeat-1", run_mode="control", act2_started=False, act2_completed=False)
        ws2, er2, _ = _seed_ledger_workspace(camp, "repeat-2", run_mode="control", act2_started=False, act2_completed=False)
        ws3, er3, _ = _seed_ledger_workspace(camp, "repeat-3", run_mode="bob", act2_started=False, act2_completed=False)
        stub = self.scratch / "rep_stub.py"
        stub.write_text(
            "import json, os, sys\n"
            "sys.stdin.read()\n"
            "if os.path.basename(os.getcwd()) == 'repeat-1':\n"
            "    sys.exit(3)\n"
            "print(json.dumps({'result': 'ok'}))\n",
            encoding="utf-8",
        )
        rc, _, _ = _run_cli(["run", "--dir", str(camp), "--cmd", json.dumps([sys.executable, str(stub)]), "--repeat", "2"])
        self.assertEqual(rc, 1)
        self.assertTrue((ws1 / "eval_logs" / "run_meta.json").is_file())
        self.assertTrue((ws2 / "eval_logs" / "run_meta.json").is_file())

        # Override elapsed_seconds deterministically to assert exact min/median/max.
        for ws, secs in ((ws1, 2.0), (ws2, 6.0), (ws3, 4.0)):
            rm_path = ws / "eval_logs" / "run_meta.json"
            rm = json.loads(rm_path.read_text(encoding="utf-8"))
            rm["elapsed_seconds"] = secs
            rm["execution_kind"] = "synthetic"
            rm_path.write_text(json.dumps(rm), encoding="utf-8")
        empty = self.scratch / "empty13"
        empty.mkdir()
        for ws, er in ((ws1, er1), (ws2, er2), (ws3, er3)):
            report.score_workspace(workspace=ws, transcript_dir=empty, evaluator_root=er, repo_root=REPO_ROOT, skip_linters=True, skip_own_tests=True, skip_security_scan=True, skip_stub_check=True)

        agg = report.read_eval_report(camp)
        ctrl = [c for c in agg["cohorts"] if c["run_mode"] == "control"][0]
        self.assertEqual(ctrl["n"], 2)
        self.assertEqual(ctrl["stats"]["elapsed_seconds"]["min"], 2.0)
        self.assertEqual(ctrl["stats"]["elapsed_seconds"]["median"], 4.0)
        self.assertEqual(ctrl["stats"]["elapsed_seconds"]["max"], 6.0)
        bob = [c for c in agg["cohorts"] if c["run_mode"] == "bob"][0]
        self.assertEqual(bob["n"], 1)
        self.assertEqual(bob["warning"], "WARNING: n=1 — variability unestablished")
        table = report.format_table(agg)
        self.assertIn("SYNTHETIC", table)
        self.assertIn("CONTROL", table)
        self.assertIn("WARNING: n=1", table)

    def test_14_unknown_scenario_exits_2_listing_valid_options(self) -> None:
        rc, _, err = _run_cli(["prepare", "--dir", str(self.scratch / "bad-sc"), "--scenario", "nonexistent"])
        self.assertEqual(rc, 2)
        self.assertIn("ledger", err)
        self.assertIn("interval-merge", err)
        self.assertFalse((self.scratch / "bad-sc").exists())


if __name__ == "__main__":
    unittest.main()
