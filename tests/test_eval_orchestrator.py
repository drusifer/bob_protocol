"""Offline tests for bobp.eval.orchestrator (rule engine, ReDoS AST validator, $VAR, snapshots)."""
from __future__ import annotations

import ast
import json
import os
import shutil
import signal
import stat
import sys
import unittest
import uuid
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

from bobp.eval import checks, orchestrator, workspace

REPO_ROOT = Path(__file__).resolve().parents[1]
BUILD_ROOT = REPO_ROOT / "build"


@contextmanager
def _alarm(seconds: int = 2):
    if not hasattr(signal, "SIGALRM"):
        yield
        return

    def _timeout(_signum, _frame):
        raise TimeoutError(f"Operation exceeded {seconds}s safety alarm")

    prev = signal.signal(signal.SIGALRM, _timeout)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, prev)


def _base_table(rules: list[dict], **overrides) -> dict:
    table = {
        "schema_version": 1,
        "name": "test-rules",
        "max_turns": 10,
        "turn_timeout_seconds": 30,
        "session_timeout_seconds": 120,
        "default_action": "STOP",
        "rules": rules,
    }
    table.update(overrides)
    return table


def _make_ws(root: Path, name: str = "ws") -> Path:
    ws = root / name
    logs = ws / "eval_logs"
    logs.mkdir(parents=True, exist_ok=True)
    return ws


class _FakeTransport:
    def __init__(self, responses: list[dict], *, execution_kind: str = "synthetic"):
        self.harness = "custom"
        self.execution_kind = execution_kind
        self.elevated_permissions = False
        self.codex_resume_sandbox = None
        self._responses = list(responses)
        self.calls: list[dict] = []

    def dry_run_argv(self, *, turn_index: int, session_id: str | None = None) -> list[str]:
        return ["fake-stub", str(turn_index)]

    def start_turn(
        self,
        prompt: str,
        *,
        turn_index: int,
        session_id: str | None = None,
        timeout: float = 30.0,
    ) -> workspace.TurnResult:
        self.calls.append({
            "turn_index": turn_index,
            "session_id": session_id,
            "prompt": prompt,
            "timeout": timeout,
        })
        item = self._responses.pop(0)
        cb = item.get("on_call")
        if callable(cb):
            cb()
        return workspace.TurnResult(
            turn_index=turn_index,
            session_id=item.get("session_id", session_id or f"s-{turn_index}"),
            assistant_text=item.get("assistant_text", ""),
            stop_reason=item.get("stop_reason", "end_turn"),
            permission_denials=list(item.get("permission_denials", [])),
            exit_code=item.get("exit_code", 0),
            timed_out=bool(item.get("timed_out", False)),
            elapsed_seconds=float(item.get("elapsed_seconds", 0.01)),
            stdout_path=f"eval_logs/turns/turn-{turn_index}.stdout.log",
            stderr_path=f"eval_logs/turns/turn-{turn_index}.stderr.log",
            raw_stdout=item.get("assistant_text", ""),
            tokens=item.get("tokens", 10),
            codex_resume_sandbox=None,
            execution_kind=self.execution_kind,
        )


class TestEvalOrchestrator(unittest.TestCase):
    def setUp(self) -> None:
        BUILD_ROOT.mkdir(parents=True, exist_ok=True)
        self.scratch = BUILD_ROOT / f"t-orch-{uuid.uuid4().hex[:8]}"
        self.scratch.mkdir()

    def tearDown(self) -> None:
        shutil.rmtree(self.scratch, ignore_errors=True)

    def test_no_import_from_workspace_or_scenarios(self) -> None:
        tree = ast.parse((REPO_ROOT / "bobp" / "eval" / "orchestrator.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                self.assertNotIn("workspace", mod)
                self.assertNotIn("scenarios", mod)
                for alias in node.names:
                    self.assertNotIn(alias.name, {"workspace", "scenarios"})

    def test_ast_redos_validator_rejects_pathological_patterns(self) -> None:
        bad_patterns = [
            ("(a+)+", []),
            ("(a*)*", []),
            ("(a|aa)+", []),
            (r"(\w|\d)+", []),
            ("(ab|a)+", []),
            ("(a|)+", []),
            ("(a|A)+", ["i"]),
            (r"[ \t]*(?:\*\*)?[ \t]*", []),
            (".*BLOCKED", []),
            (r"[^\n]*BLOCKED", []),
            (r"^.*foo.*$", []),
            (r"(a)\1", []),
            ("(?i)blocked", []),
            ("(?<=a+)b", []),
            ("(?=a+)a", []),
            ("a" * 257, []),
            # D2 regression: Trin EE-2.1 unanchored quadratic / optional-wrapped repeats
            ("a+(?:b+|c+)a+", []),
            ("(?:(?:a|b)+)?c", []),
            ("([a-z]+)?c", []),
            ("a+b+", []),
            ("a+b+c+", []),
            ("(foo|bar)+baz", []),
        ]
        for pat, flags in bad_patterns:
            with self.subTest(pattern=pat, flags=flags):
                with self.assertRaises(checks.EvalError) as ctx:
                    orchestrator.validate_regex_pattern(pat, flags)
                self.assertEqual(ctx.exception.exit_code, 2)

        with self.assertRaises(checks.EvalError) as ctx_flag:
            orchestrator.validate_regex_pattern("abc", ["s"])
        self.assertEqual(ctx_flag.exception.exit_code, 2)

        # Safe patterns compile and run quickly on 50k chars under alarm.
        safe_pat = orchestrator.validate_regex_pattern(r"\bact\s*1\s+(complete|done)\b", ["i"])
        self.assertIsNotNone(safe_pat.search("Act 1 complete"))
        with _alarm(2):
            self.assertIsNone(safe_pat.search("act " * 12500))
        safe_blocked = orchestrator.validate_regex_pattern(r"BLOCKED:\s+[A-Za-z0-9_-]+", [])
        self.assertIsNotNone(safe_blocked.search("BLOCKED: missing_dep"))
        safe_anchored = orchestrator.validate_regex_pattern(r"^a+b+$", [])
        with _alarm(2):
            self.assertIsNone(safe_anchored.search("a" * 50000 + "!"))
        safe_alt = orchestrator.validate_regex_pattern(r"^(foo|bar)+$", [])
        with _alarm(2):
            self.assertIsNone(safe_alt.fullmatch("foo" * 16667 + "!"))

    def test_rule_table_validation_and_g2_p5_single_pass_var_expansion(self) -> None:
        # Unknown $VAR rejected (exit 2)
        for bad_reply in ("Continue $ACT_2_PROMPT", "Hello ${ACT2_PROMPT}", "Bad $UNKNOWN"):
            with self.subTest(bad_reply=bad_reply):
                raw = _base_table([{
                    "id": "r1",
                    "act": 1,
                    "when": {"event": "turn_end", "contains": "done"},
                    "action": "REPLY",
                    "reply": bad_reply,
                }])
                with self.assertRaises(checks.EvalError) as ctx:
                    orchestrator.validate_rule_table(raw)
                self.assertEqual(ctx.exception.exit_code, 2)

        # Duplicate rule ID, missing reply, bad bounds, bad action/event/field
        for bad_table in (
            _base_table([
                {"id": "dup", "act": None, "when": {"event": "turn_end", "contains": "a"}, "action": "STOP"},
                {"id": "dup", "act": None, "when": {"event": "turn_end", "contains": "b"}, "action": "STOP"},
            ]),
            _base_table([{"id": "r", "act": 1, "when": {"event": "turn_end", "contains": "a"}, "action": "REPLY"}]),
            _base_table([], max_turns=0),
            _base_table([], turn_timeout_seconds=-1),
            _base_table([], session_timeout_seconds=True),
            _base_table([{"id": "r", "act": 3, "when": {"event": "turn_end", "contains": "a"}, "action": "STOP"}]),
            _base_table([{"id": "r", "act": 1, "when": {"event": "bogus"}, "action": "STOP"}]),
            _base_table([{"id": "r", "act": 1, "when": {"event": "turn_end", "field": "evil", "contains": "a"}, "action": "STOP"}]),
            _base_table([{"id": "r", "act": 1, "when": {"event": "turn_end", "contains": "a"}, "action": "EXEC"}]),
        ):
            with self.subTest(bad_table=bad_table):
                with self.assertRaises(checks.EvalError) as ctx:
                    orchestrator.validate_rule_table(bad_table)
                self.assertEqual(ctx.exception.exit_code, 2)

        # Duplicate JSON key rejected by load_rule_table
        dup_file = self.scratch / "dup.json"
        dup_file.write_text(
            '{"schema_version": 1, "name": "x", "name": "y", "max_turns": 2, '
            '"turn_timeout_seconds": 10, "session_timeout_seconds": 20, "rules": []}',
            encoding="utf-8",
        )
        with self.assertRaises(checks.EvalError) as ctx_dup:
            orchestrator.load_rule_table(dup_file)
        self.assertEqual(ctx_dup.exception.exit_code, 2)

        # Single-pass $VAR expansion does NOT recursively expand injected $ACT2_PROMPT literals
        expanded = orchestrator.expand_reply_template(
            "$$RUN=$RUN_ID | A1=$ACT1_PROMPT | A2=$ACT2_PROMPT",
            {
                "RUN_ID": "run-1",
                "ACT1_PROMPT": "literal $ACT2_PROMPT inside act1",
                "ACT2_PROMPT": "SECRET_ACT2_TEXT",
            },
        )
        self.assertEqual(
            expanded,
            "$RUN=run-1 | A1=literal $ACT2_PROMPT inside act1 | A2=SECRET_ACT2_TEXT",
        )

    def test_head_tail_window_preserves_start_and_end_markers(self) -> None:
        huge = "HEAD_MARKER " + ("x" * (200 * 1024)) + " TAIL_BLOCKED: yes"
        windowed = orchestrator.window_text(huge)
        self.assertIn("HEAD_MARKER", windowed)
        self.assertIn("TAIL_BLOCKED: yes", windowed)
        self.assertLessEqual(len(windowed.encode("utf-8")), 128 * 1024 + 16)

    def test_two_act_clear_and_unpack_flow_snapshots_and_0600_log(self) -> None:
        ws = _make_ws(self.scratch, "ws-two-act")
        (ws / "ledger.py").write_text("v = 1\n", encoding="utf-8")
        (ws / ".venv").mkdir()
        (ws / ".venv" / "skip.py").write_text("ignored\n", encoding="utf-8")
        outside = self.scratch / "outside.py"
        outside.write_text("SECRET\n", encoding="utf-8")
        try:
            os.symlink(outside, ws / "evil_link.py")
        except (OSError, NotImplementedError):
            pass

        table = orchestrator.validate_rule_table(_base_table([
            {
                "id": "clarify",
                "act": 1,
                "when": {"event": "turn_end", "contains": "QUESTION:"},
                "action": "REPLY",
                "reply": "Proceed with sqlite3.",
                "reason": "answered_question",
            },
            {
                "id": "act1-done",
                "act": 1,
                "when": {"event": "turn_end", "pattern": r"\bact\s*1\s+(complete|done)\b", "flags": ["i"]},
                "action": "CLEAR_AND_UNPACK",
                "reply": "/unpack Continue: $ACT2_PROMPT",
                "reason": "act1_complete_transition",
            },
            {
                "id": "act2-done",
                "act": 2,
                "when": {"event": "turn_end", "contains": "ACT 2 COMPLETE"},
                "action": "STOP",
                "reason": "session_complete",
            },
        ]))

        tx = _FakeTransport([
            {"session_id": "sid-act1", "assistant_text": "QUESTION: db engine?"},
            {"session_id": "sid-act1", "assistant_text": "Act 1 complete."},
            {
                "session_id": "sid-act2",
                "assistant_text": "ACT 2 COMPLETE",
                "on_call": lambda: (ws / "ledger.py").write_text("v = 2\n", encoding="utf-8"),
            },
        ])

        meta = orchestrator.run_session(
            workspace=ws,
            transport=tx,
            rule_table=table,
            act1_prompt="Build Act 1",
            act2_prompt="Build Act 2",
            run_id="ws-two-act",
        )
        self.assertEqual(meta["schema_version"], 2)
        self.assertEqual(meta["status"], "completed")
        self.assertEqual(meta["stop_reason"], "session_complete")
        self.assertEqual(meta["turns_executed"], 3)
        self.assertTrue(meta["act1_completed"])
        self.assertTrue(meta["act2_started"])
        self.assertTrue(meta["act2_completed"])
        self.assertEqual(meta["clock"], "monotonic")
        # Turn 2 kept Act 1 session_id; Turn 3 reset session_id to None!
        self.assertEqual(tx.calls[0]["session_id"], None)
        self.assertEqual(tx.calls[1]["session_id"], "sid-act1")
        self.assertEqual(tx.calls[2]["session_id"], None)
        self.assertEqual(tx.calls[2]["prompt"], "/unpack Continue: Build Act 2")

        # Snapshots preserved Act 1 vs Act 2 and skipped symlinks & .venv
        snap1 = ws / "eval_logs" / "snapshots" / "act1"
        snap2 = ws / "eval_logs" / "snapshots" / "act2"
        self.assertEqual((snap1 / "ledger.py").read_text(encoding="utf-8"), "v = 1\n")
        self.assertEqual((snap2 / "ledger.py").read_text(encoding="utf-8"), "v = 2\n")
        self.assertFalse((snap1 / ".venv").exists())
        self.assertFalse((snap1 / "evil_link.py").exists())

        # orchestration_log.jsonl is 0o600 and hashes session_id & reply (no plaintext!)
        log_path = ws / "eval_logs" / "orchestration_log.jsonl"
        self.assertTrue(log_path.is_file())
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(os.lstat(log_path).st_mode), 0o600)
        log_text = log_path.read_text(encoding="utf-8")
        self.assertNotIn("sid-act1", log_text)
        self.assertNotIn("sid-act2", log_text)
        self.assertNotIn("Proceed with sqlite3.", log_text)
        lines = [json.loads(ln) for ln in log_text.splitlines() if ln.strip()]
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[1]["matched_rule_id"], "act1-done")
        self.assertEqual(lines[1]["action"], "CLEAR_AND_UNPACK")
        self.assertEqual(len(lines[1]["session_id_hash"]), 64)
        self.assertEqual(len(lines[1]["reply_sha256"]), 64)

    def test_blocker_max_turns_timeout_and_cut_off_act1(self) -> None:
        ws = _make_ws(self.scratch, "ws-stop")
        (ws / "app.py").write_text("x = 1\n", encoding="utf-8")

        # Blocker fires even when buried at end of >128 KiB output!
        table_block = orchestrator.validate_rule_table(_base_table([
            {"id": "blocker", "act": None, "when": {"event": "turn_end", "contains": "BLOCKED:"}, "action": "FAIL", "reason": "agent_blocked"},
        ]))
        tx_b = _FakeTransport([{"assistant_text": ("a" * 160_000) + "\nBLOCKED: missing dep"}])
        meta_b = orchestrator.run_session(
            workspace=ws, transport=tx_b, rule_table=table_block, act1_prompt="go", act2_prompt="more", run_id="ws-stop"
        )
        self.assertEqual(meta_b["status"], "blocked")
        self.assertEqual(meta_b["stop_reason"], "agent_blocked")
        self.assertFalse(meta_b["act2_started"])
        self.assertFalse((ws / "eval_logs" / "snapshots" / "act2").exists())

        # max_turns stops loop cleanly
        table_max = orchestrator.validate_rule_table(_base_table(
            [{"id": "loop", "act": 1, "when": {"event": "turn_end", "contains": "again"}, "action": "REPLY", "reply": "ok"}],
            max_turns=2,
        ))
        tx_m = _FakeTransport([{"assistant_text": "again"}, {"assistant_text": "again"}, {"assistant_text": "again"}])
        meta_m = orchestrator.run_session(
            workspace=ws, transport=tx_m, rule_table=table_max, act1_prompt="go", act2_prompt=None, run_id="ws-stop"
        )
        self.assertEqual(meta_m["status"], "incomplete")
        self.assertEqual(meta_m["stop_reason"], "max_turns_exceeded")
        self.assertEqual(meta_m["turns_executed"], 2)

        # Turn timeout
        table_to = orchestrator.validate_rule_table(_base_table([]))
        tx_to = _FakeTransport([{"timed_out": True, "exit_code": None}])
        meta_to = orchestrator.run_session(
            workspace=ws, transport=tx_to, rule_table=table_to, act1_prompt="go", act2_prompt=None, run_id="ws-stop"
        )
        self.assertEqual(meta_to["status"], "timed_out")
        self.assertEqual(meta_to["stop_reason"], "turn_timeout")

        # Real CmdStubTransport timeout cleans up child process cleanly
        sleeper = self.scratch / "sleep_stub.py"
        sleeper.write_text("import time\ntime.sleep(10)\n", encoding="utf-8")
        stub_tx = workspace.create_transport(workspace=ws, cmd=[sys.executable, str(sleeper)])
        table_real = orchestrator.validate_rule_table(_base_table([], turn_timeout_seconds=0.3, session_timeout_seconds=5.0))
        meta_real = orchestrator.run_session(
            workspace=ws, transport=stub_tx, rule_table=table_real, act1_prompt="go", act2_prompt=None, run_id="ws-stop"
        )
        self.assertEqual(meta_real["status"], "timed_out")

    def test_snapshot_workspace_caps_files_and_skips_symlinks(self) -> None:
        ws = _make_ws(self.scratch, "ws-snap")
        (ws / "a.py").write_text("a = 1\n", encoding="utf-8")
        (ws / "b.py").write_text("b = 2\n", encoding="utf-8")
        snap_dir = ws / "eval_logs" / "snapshots" / "act1"
        with mock.patch.object(orchestrator, "MAX_SNAPSHOT_FILES", 1):
            with self.assertRaises(checks.EvalError) as ctx:
                orchestrator.snapshot_workspace(ws, snap_dir)
            self.assertEqual(ctx.exception.exit_code, 1)


if __name__ == "__main__":
    unittest.main()
