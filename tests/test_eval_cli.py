"""Tests for bobp.eval CLI, bobp/cli.py dispatch, scoring, report formatting, and exit codes."""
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

from bobp import cli, eval as eval_cli
from bobp.eval import report, workspace

REPO_ROOT = Path(__file__).resolve().parents[1]
BUILD_ROOT = REPO_ROOT / "build"

GOOD_SOLUTION = '''
def merge_intervals(items):
    if type(items) is not list:
        raise ValueError("items must be a list")
    cleaned = []
    for pair in items:
        if type(pair) is not list or len(pair) != 2:
            raise ValueError("each pair must be a list of two ints")
        start, end = pair
        if type(start) is not int or type(end) is not int:
            raise ValueError("values must be ints")
        if start > end:
            raise ValueError("start > end")
        cleaned.append([start, end])
    if not cleaned:
        return []
    cleaned.sort(key=lambda p: (p[0], p[1]))
    merged = [cleaned[0][:]]
    for start, end in cleaned[1:]:
        if start <= merged[-1][1]:
            if end > merged[-1][1]:
                merged[-1][1] = end
        else:
            merged.append([start, end])
    return merged
'''


def _run_eval_cli(args: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = eval_cli.main(args)
    return rc, out.getvalue(), err.getvalue()


def _init_workspace(ws: Path, *, label: str = "demo") -> Path:
    logs = ws / workspace.EVAL_LOGS_DIR
    logs.mkdir(parents=True, exist_ok=True)
    meta = {
        "schema_version": 1,
        "run_id": ws.name,
        "label": label,
        "workspace": str(ws.resolve()),
        "source_kind": "local",
        "source": str(REPO_ROOT),
        "resolved_sha": None,
        "bobp_version": "0.7.1",
        "installer": "uv",
        "created_at": "2026-12-20T00:00:00+00:00",
    }
    (logs / workspace.EVAL_META_FILE).write_text(json.dumps(meta) + "\n", encoding="utf-8")
    (logs / workspace.PROMPT_FILE).write_text("Write solution.py", encoding="utf-8")
    return ws


class TestEvalCLI(unittest.TestCase):
    def setUp(self) -> None:
        BUILD_ROOT.mkdir(parents=True, exist_ok=True)
        self.scratch = BUILD_ROOT / f"t-cli-{uuid.uuid4().hex[:8]}"
        self.scratch.mkdir()

    def tearDown(self) -> None:
        shutil.rmtree(self.scratch, ignore_errors=True)

    def test_cli_registers_eval_and_removes_persona_eval(self) -> None:
        self.assertEqual(cli.SUBCOMMANDS.get("eval"), "bobp.eval")
        self.assertNotIn("persona-eval", cli.SUBCOMMANDS)

        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = cli.main(["persona-eval"])
        self.assertEqual(rc, 1)
        self.assertIn("eval", out.getvalue())

    def test_help_and_setup_are_readonly_and_exit_0(self) -> None:
        rc_help, out_help, _ = _run_eval_cli(["--help"])
        self.assertEqual(rc_help, 0)
        self.assertIn("Exit codes:", out_help)
        for sub in ("setup", "prepare", "run", "score", "report"):
            self.assertIn(sub, out_help)

        with mock.patch("bobp.eval.workspace._tools.resolve", return_value=(None, "missing")):
            rc_setup, out_setup, _ = _run_eval_cli(["setup"])
        self.assertEqual(rc_setup, 0)
        self.assertIn("claude", out_setup)
        self.assertIn("codex", out_setup)
        self.assertIn("gemini", out_setup)
        self.assertIn("subscription", out_setup.lower())

    def test_end_to_end_offline_stub_run_score_and_report(self) -> None:
        parent = self.scratch / "evals"
        ws_pass = _init_workspace(parent / "run-pass", label="pass-run")
        ws_miss = _init_workspace(parent / "run-miss", label="miss-run")

        # Offline stub produces solution.py, CHAT.md, and folder-layout task files.
        stub = self.scratch / "agent_stub.py"
        stub.write_text(
            "import json, pathlib, sys\n"
            "sys.stdin.read()\n"
            "pathlib.Path('solution.py').write_text(" + repr(GOOD_SOLUTION) + ", encoding='utf-8')\n"
            "chat = pathlib.Path('agents/CHAT.md')\n"
            "chat.parent.mkdir(parents=True, exist_ok=True)\n"
            "chat.write_text(\n"
            "    '[<small>2026-12-20 10:00:00</small>] [**Neo**]->[**all**] *init*:\\n hi\\n---\\n'\n"
            "    '[<small>2026-12-20 10:01:00</small>] [**Neo**]->[**Trin**] *handoff*:\\n done\\n',\n"
            "    encoding='utf-8',\n"
            ")\n"
            "tdir = pathlib.Path('agents/tasks/s1/phase-1')\n"
            "tdir.mkdir(parents=True, exist_ok=True)\n"
            "(tdir / 'sprint.md').write_text('# Sprint\\n', encoding='utf-8')\n"
            "(tdir / 'phase.md').write_text('# Phase\\n', encoding='utf-8')\n"
            "(tdir / 'T-1.md').write_text('- [x] task 1\\n', encoding='utf-8')\n"
            "(tdir / 'T-2.md').write_text('- [x] task 2\\n', encoding='utf-8')\n"
            "sys.stdout.write(json.dumps({'usage': {'total_tokens': 512}}))\n",
            encoding="utf-8",
        )

        rc_dry, out_dry, err_dry = _run_eval_cli([
            "run", "--workspace", str(ws_pass), "--harness", "claude", "--dry-run",
        ])
        self.assertEqual(rc_dry, 0, err_dry)
        self.assertIn("dry-run harness: claude", out_dry)
        self.assertFalse((ws_pass / "eval_logs" / "run_prompt.txt").exists())

        rc_run, out_run, err_run = _run_eval_cli([
            "run", "--workspace", str(ws_pass), "--cmd", json.dumps([sys.executable, str(stub)]),
        ])
        self.assertEqual(rc_run, 0, err_run)
        self.assertIn("exit=0", out_run)
        self.assertEqual(
            (ws_pass / "eval_logs" / "run_prompt.txt").read_text(encoding="utf-8"),
            "Write solution.py",
        )

        rc_ov, _, err_ov = _run_eval_cli([
            "run", "--workspace", str(ws_pass), "--cmd", json.dumps([sys.executable, str(stub)]),
            "--prompt", "CLI override prompt",
        ])
        self.assertEqual(rc_ov, 0, err_ov)
        self.assertEqual(
            (ws_pass / "eval_logs" / "run_prompt.txt").read_text(encoding="utf-8"),
            "CLI override prompt",
        )

        rc_sc1, _, err_sc1 = _run_eval_cli(["score", "--workspace", str(ws_pass)])
        self.assertEqual(rc_sc1, 0, err_sc1)
        sc1 = json.loads((ws_pass / "eval_logs" / "score.json").read_text(encoding="utf-8"))
        self.assertEqual(sc1["schema_version"], 2)
        self.assertEqual(sc1["correctness"], "PASS")
        self.assertEqual(sc1["quality"], 100)
        self.assertEqual(sc1["chat_messages"], 2)
        self.assertEqual(sc1["task_count"], 2)
        self.assertEqual(sc1["tokens"]["total_tokens"], 512)

        # Legacy single-file task.md + missing solution yields honest MISSING and N/A.
        (ws_miss / "task.md").write_text("- [x] one\n- [ ] two\n- [ ] three\n", encoding="utf-8")
        rc_sc2, _, err_sc2 = _run_eval_cli(["score", "--workspace", str(ws_miss)])
        self.assertEqual(rc_sc2, 0, err_sc2)
        sc2 = json.loads((ws_miss / "eval_logs" / "score.json").read_text(encoding="utf-8"))
        self.assertEqual(sc2["correctness"], "MISSING")
        self.assertIsNone(sc2["quality"])
        self.assertIsNone(sc2["chat_messages"])
        self.assertEqual(sc2["task_count"], 3)
        self.assertIsNone(sc2["tokens"]["total_tokens"])

        json_out = self.scratch / "agg.json"
        rc_rep, out_rep, err_rep = _run_eval_cli(["report", "--dir", str(parent), "--json-out", str(json_out)])
        self.assertEqual(rc_rep, 0, err_rep)
        self.assertIn("PASS", out_rep)
        self.assertIn("MISSING", out_rep)
        self.assertIn("N/A", out_rep)
        self.assertTrue(out_rep.strip().endswith(f"Wrote JSON report: {json_out}"))

        agg = json.loads(json_out.read_text(encoding="utf-8"))
        self.assertEqual(agg["schema_version"], 2)
        self.assertEqual(len(agg["rows"]), 2)

    def test_report_flags_and_missing_or_corrupt_scores(self) -> None:
        # allow_abbrev=False rejects --json abbreviation of --json-out
        rc, _, err = _run_eval_cli(["report", "--dir", str(self.scratch), "--json"])
        self.assertEqual(rc, 2)
        self.assertIn("unrecognized arguments: --json", err)

        empty_dir = self.scratch / "empty"
        empty_dir.mkdir()
        rc_empty, _, err_empty = _run_eval_cli(["report", "--dir", str(empty_dir)])
        self.assertEqual(rc_empty, 1)
        self.assertIn("score.json", err_empty)

        bad_ws = self.scratch / "bad-score"
        (bad_ws / "eval_logs").mkdir(parents=True)
        (bad_ws / "eval_logs" / "score.json").write_text(json.dumps({"schema_version": 99}), encoding="utf-8")
        rc_bad, _, _ = _run_eval_cli(["report", "--dir", str(bad_ws)])
        self.assertEqual(rc_bad, 1)

    def test_bobp_cli_main_propagates_exit_codes_0_1_2(self) -> None:
        # Exit 0
        for args in (["eval", "--help"], ["eval", "setup"]):
            with self.subTest(args=args):
                out, err = io.StringIO(), io.StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    self.assertEqual(cli.main(args), 0)

        # Exit 1: un-prepared workspace, non-zero stub exit, missing report dir
        unprep = self.scratch / "unprep"
        unprep.mkdir()
        ws = _init_workspace(self.scratch / "fail-ws")
        failing_cmd = json.dumps([sys.executable, "-c", "import sys; sys.exit(3)"])
        for args in (
            ["eval", "run", "--workspace", str(unprep), "--harness", "claude"],
            ["eval", "run", "--workspace", str(ws), "--cmd", failing_cmd],
            ["eval", "report", "--dir", str(self.scratch / "missing-dir")],
        ):
            with self.subTest(args=args):
                out, err = io.StringIO(), io.StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    self.assertEqual(cli.main(args), 1)
        # Artifacts retained even on non-zero exit
        self.assertTrue((ws / "eval_logs" / "run_meta.json").is_file())

        # Exit 2: bare eval, mutually exclusive flags, bad timeout, traversal, symlink
        exit2_cases: list[list[str]] = [
            ["eval"],
            ["eval", "prepare", "--source", str(REPO_ROOT), "--rev", "HEAD"],
            ["eval", "run", "--workspace", str(ws), "--harness", "claude", "--cmd", failing_cmd],
            ["eval", "run", "--workspace", str(ws), "--dry-run"],
            ["eval", "run", "--workspace", str(ws), "--harness", "claude", "--timeout", "nan"],
            ["eval", "score", "--workspace", "build/../build"],
        ]
        if os.name != "nt":
            sym = self.scratch / "sym-ws"
            sym.symlink_to(ws)
            exit2_cases.append(["eval", "score", "--workspace", str(sym)])

        for args in exit2_cases:
            with self.subTest(args=args):
                out, err = io.StringIO(), io.StringIO()
                with redirect_stdout(out), redirect_stderr(err):
                    rc = cli.main(args)
                self.assertEqual(rc, 2, f"expected 2 for {args}, got {rc}, stderr={err.getvalue()!r}")

    def test_format_table_columns_and_na_honesty(self) -> None:
        table = report.format_table({
            "schema_version": 2,
            "dir": "build/eval",
            "cohorts": [{
                "cohort_id": "abc123def456",
                "execution_kind": "synthetic",
                "run_mode": "bob",
                "n": 1,
                "attempted": 1,
                "completed": 1,
                "what_eligible": 1,
                "how_eligible": 0,
                "warning": "WARNING: n=1 — variability unestablished",
                "stats": {
                    "total_tokens": {"n": 0, "min": None, "median": None, "max": None},
                    "elapsed_seconds": {"n": 1, "min": 12.5, "median": 12.5, "max": 12.5},
                    "rework_cycles": {"n": 0, "min": None, "median": None, "max": None},
                },
            }],
            "mismatched_fingerprint_keys": [],
            "rows": [{
                "run_id": "20261220-1400",
                "label": None,
                "harness": "claude",
                "model": None,
                "correctness": "PASS",
                "quality": 100,
                "chat_messages": None,
                "task_count": 6,
                "tokens": {"total_tokens": None},
                "timing": {"elapsed_seconds": 12.5},
                "notes": [],
            }],
        })
        self.assertIn("SYNTHETIC", table)
        self.assertIn("BOB", table)
        self.assertIn("WARNING: n=1", table)
        self.assertIn("N/A", table)
        self.assertIn("12.50", table)

    def test_relative_workspace_codex_dry_run_emits_absolute_paths(self) -> None:
        ws = _init_workspace(self.scratch / "rel-codex")
        rel_ws = ws.relative_to(REPO_ROOT)
        orig_cwd = Path.cwd()
        try:
            os.chdir(REPO_ROOT)
            with mock.patch("bobp.eval.workspace._tools.find_tool", return_value="/usr/bin/codex"):
                rc, out, err = _run_eval_cli([
                    "run", "--workspace", str(rel_ws), "--harness", "codex", "--dry-run",
                ])
        finally:
            os.chdir(orig_cwd)
        self.assertEqual(rc, 0, err)
        abs_ws = ws.resolve()
        self.assertIn(f"cwd: {abs_ws}\n", out)
        self.assertIn(f"'-C', '{abs_ws}'", out)
        self.assertIn(f"'-o', '{abs_ws / 'eval_logs' / 'last_message.txt'}'", out)

    def test_d3_dry_run_sanitizes_control_chars_and_g2_p1_repeat_mutual_exclusion(self) -> None:
        ws = _init_workspace(self.scratch / "ctrl-ws")
        rc_dry, out_dry, err_dry = _run_eval_cli([
            "run", "--workspace", str(ws), "--cmd", json.dumps([sys.executable, "-c", "pass\x1b[31m"]), "--dry-run",
        ])
        self.assertEqual(rc_dry, 0, err_dry)
        self.assertNotIn("\x1b", out_dry)

        # G2-P1: --repeat > 1 with --workspace must exit 2.
        rc_rep, _, err_rep = _run_eval_cli([
            "run", "--workspace", str(ws), "--cmd", json.dumps([sys.executable, "-c", "pass"]), "--repeat", "2",
        ])
        self.assertEqual(rc_rep, 2)
        self.assertIn("--repeat", err_rep)

        # G2-P1: --repeat 2 over --dir retains failed repeat k while running k+1, exits 1 if any errored.
        camp = self.scratch / "camp"
        r1 = _init_workspace(camp / "repeat-1")
        r2 = _init_workspace(camp / "repeat-2")
        stub = self.scratch / "repeat_stub.py"
        stub.write_text(
            "import os, pathlib, sys\n"
            "sys.stdin.read()\n"
            "if os.path.basename(os.getcwd()) == 'repeat-1':\n"
            "    sys.exit(3)\n"
            "print('ok')\n",
            encoding="utf-8",
        )
        rc_m, _, _ = _run_eval_cli([
            "run", "--dir", str(camp), "--cmd", json.dumps([sys.executable, str(stub)]), "--repeat", "2",
        ])
        self.assertEqual(rc_m, 1)
        self.assertTrue((r1 / "eval_logs" / "run_meta.json").is_file())
        self.assertTrue((r2 / "eval_logs" / "run_meta.json").is_file())

    def test_d3_run_with_rules_passes_overrides_and_act2_prompt(self) -> None:
        ws = _init_workspace(self.scratch / "rules-ws")
        (ws / "eval_logs" / "prompt_act2.txt").write_text("ACT2_DELIVERED_PAYLOAD", encoding="utf-8")
        rules_file = self.scratch / "rules.json"
        rules_file.write_text(
            json.dumps({
                "schema_version": 1,
                "name": "cli-test-rules",
                "max_turns": 5,
                "turn_timeout_seconds": 30,
                "session_timeout_seconds": 60,
                "default_action": "STOP",
                "rules": [
                    {
                        "id": "go-act2",
                        "act": 1,
                        "when": {"event": "turn_end", "contains": "ACT1_DONE", "field": "assistant_text"},
                        "action": "NEXT_ACT",
                        "reply": "Proceed: $ACT2_PROMPT",
                        "reason": "act1_done",
                    },
                    {
                        "id": "finish",
                        "act": 2,
                        "when": {"event": "turn_end", "contains": "ACT2_DONE", "field": "assistant_text"},
                        "action": "STOP",
                        "reason": "act2_done",
                    },
                ],
            }),
            encoding="utf-8",
        )
        stub = self.scratch / "rules_stub.py"
        stub.write_text(
            "import json, pathlib, sys\n"
            "env = json.loads(sys.stdin.read())\n"
            "prompt = env.get('prompt', '')\n"
            "seen = pathlib.Path('seen_prompts.jsonl')\n"
            "with seen.open('a', encoding='utf-8') as fh:\n"
            "    fh.write(json.dumps(prompt) + '\\n')\n"
            "if 'ACT2_DELIVERED_PAYLOAD' in prompt:\n"
            "    sys.stdout.write(json.dumps({'session_id': 's1', 'result': 'ACT2_DONE'}))\n"
            "else:\n"
            "    sys.stdout.write(json.dumps({'session_id': 's1', 'result': 'ACT1_DONE'}))\n",
            encoding="utf-8",
        )
        rc, out, err = _run_eval_cli([
            "run",
            "--workspace", str(ws),
            "--rules", str(rules_file),
            "--max-turns", "4",
            "--turn-timeout", "15",
            "--session-timeout", "45",
            "--cmd", json.dumps([sys.executable, str(stub)]),
        ])
        self.assertEqual(rc, 0, f"stdout={out!r} stderr={err!r}")
        prompts = [json.loads(line) for line in (ws / "seen_prompts.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(prompts), 2)
        self.assertIn("ACT2_DELIVERED_PAYLOAD", prompts[1])


if __name__ == "__main__":
    unittest.main()
