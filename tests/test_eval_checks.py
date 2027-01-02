"""Tests for bobp.eval.checks (merge_intervals runner + 4-rule AST scanner)."""
from __future__ import annotations

import shutil
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

from bobp.eval import checks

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


class TestEvalChecks(unittest.TestCase):
    def setUp(self) -> None:
        BUILD_ROOT.mkdir(parents=True, exist_ok=True)
        self.scratch = BUILD_ROOT / f"t-chk-{uuid.uuid4().hex[:8]}"
        self.scratch.mkdir()

    def tearDown(self) -> None:
        shutil.rmtree(self.scratch, ignore_errors=True)

    def test_task_has_30_cases_and_plain_english_prompt(self) -> None:
        task = checks.load_task()
        self.assertEqual(task["id"], "interval_merge")
        self.assertEqual(len(task["cases"]), 30)
        self.assertNotIn("endpoint", task["prompt"].lower())

    def test_good_solution_passes_all_30_cases_and_scores_100(self) -> None:
        result = checks.check_candidate(GOOD_SOLUTION, self.scratch, timeout=5.0)
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(result["passed"], 30)
        self.assertEqual(result["total"], 30)
        self.assertEqual(result["failing_cases"], [])

        scan = checks.scan_source(GOOD_SOLUTION)
        self.assertEqual(scan["status"], "available")
        self.assertEqual(scan["quality"], 100)
        self.assertEqual(scan["findings"], [])

    def test_wrong_solution_reports_failing_case_ids(self) -> None:
        wrong = GOOD_SOLUTION.replace("start <= merged[-1][1]", "start < merged[-1][1]")
        result = checks.check_candidate(wrong, self.scratch, timeout=5.0)
        self.assertEqual(result["status"], "FAIL")
        self.assertIn("touch", result["failing_cases"])

    def test_generator_not_consumed_and_mutation_detected(self) -> None:
        consuming = '''
def merge_intervals(items):
    list(items)
    raise ValueError("late")
'''
        res_gen = checks.check_candidate(consuming, self.scratch, timeout=5.0)
        self.assertEqual(res_gen["status"], "FAIL")
        self.assertIn("outer_generator", res_gen["failing_cases"])

        mutating = '''
def merge_intervals(items):
    if type(items) is list and items:
        items.append([99, 100])
    raise ValueError("nope")
'''
        res_mut = checks.check_candidate(mutating, self.scratch, timeout=5.0)
        self.assertEqual(res_mut["status"], "FAIL")
        self.assertTrue(res_mut["failing_cases"])

    def test_crash_timeout_and_output_cap(self) -> None:
        crash_res = checks.check_candidate("def merge_intervals(x):\n    raise RuntimeError('boom')\n", self.scratch)
        self.assertEqual(crash_res["status"], "FAIL")

        exit_res = checks.check_candidate("import os\nos._exit(7)\n", self.scratch)
        self.assertEqual(exit_res["status"], "ERROR")
        self.assertIn("exit", (exit_res["error"] or "").lower())

        timeout_res = checks.check_candidate("def merge_intervals(x):\n    while True:\n        pass\n", self.scratch, timeout=0.4)
        self.assertEqual(timeout_res["status"], "FAIL")
        self.assertEqual(timeout_res["error"], "timeout")

        noisy = "def merge_intervals(x):\n    print('A' * 200000)\n    return []\n"
        noisy_res = checks.check_candidate(noisy, self.scratch, timeout=2.0)
        self.assertEqual(noisy_res["status"], "FAIL")
        self.assertEqual(noisy_res["error"], "output_limit")

    def test_candidate_env_is_stripped(self) -> None:
        import os
        secret_key = "ANTHROPIC_API_KEY"
        old = os.environ.get(secret_key)
        os.environ[secret_key] = "sk-test-secret-should-not-leak"
        try:
            probe = f'''
import os
def merge_intervals(items):
    if "{secret_key}" in os.environ:
        raise RuntimeError("LEAKED")
    return []
'''
            res = checks.check_candidate(probe, self.scratch, timeout=2.0)
            # No LEAKED error; empty case returns [] (PASS for empty, FAIL for others).
            self.assertNotIn("LEAKED", str(res))
            self.assertIn("empty", [c for c in ["empty"] if c not in res["failing_cases"]])
        finally:
            if old is None:
                os.environ.pop(secret_key, None)
            else:
                os.environ[secret_key] = old

    def test_timeout_validation_rejects_bad_values(self) -> None:
        for bad in (0, -1, float("nan"), float("inf"), float("-inf"), True, 9999.0):
            with self.subTest(timeout=bad):
                with self.assertRaises(ValueError):
                    checks.validate_timeout(bad)

    def test_ast_scanner_rules_and_unavailable_cases(self) -> None:
        risky = """
import os, pickle, subprocess
def f():
    eval("1")
    os.system("true")
    subprocess.run(["ls"], shell=True)
    pickle.loads(b"x")
    try:
        pass
    except:
        pass
"""
        scan = checks.scan_source(risky)
        self.assertEqual(scan["status"], "available")
        rules = {f["rule"] for f in scan["findings"]}
        self.assertEqual(rules, {"dynamic-execution", "shell-execution", "unsafe-deserialization", "bare-except"})
        # 4 high (-80) + 1 medium (-5) = 15
        self.assertEqual(scan["quality"], 15)

        for bad_src in (None, "def broken(\n", "a" * (checks.MAX_SOURCE_BYTES + 1)):
            with self.subTest(bad_src_type=type(bad_src).__name__):
                res = checks.scan_source(bad_src)  # type: ignore[arg-type]
                self.assertEqual(res["status"], "unavailable")
                self.assertIsNone(res["quality"])

    def test_tempfiles_created_under_scratch_dir(self) -> None:
        with mock.patch.object(checks.tempfile, "TemporaryFile", wraps=tempfile.TemporaryFile) as spy:
            result = checks.check_candidate(GOOD_SOLUTION, self.scratch, timeout=5.0)
        self.assertEqual(result["status"], "PASS", result)
        self.assertEqual(spy.call_count, 2)
        scratch_resolved = self.scratch.resolve()
        for call in spy.call_args_list:
            temp_dir = call.kwargs.get("dir")
            self.assertIsNotNone(temp_dir)
            self.assertIn(scratch_resolved, Path(temp_dir).resolve().parents)

    def test_load_meta_json_strict_validation(self) -> None:
        import json
        import os

        logs = self.scratch / "eval_logs"
        logs.mkdir()
        meta_path = logs / "meta.json"
        meta_path.write_text(json.dumps({"schema_version": 2, "ok": True}), encoding="utf-8")

        loaded = checks.load_meta_json(self.scratch, "eval_logs/meta.json", expected_versions=(1, 2))
        self.assertEqual(loaded, {"schema_version": 2, "ok": True})

        self.assertIsNone(checks.load_meta_json(self.scratch, "eval_logs/missing.json", required=False))
        with self.assertRaises(checks.EvalError) as ctx_miss:
            checks.load_meta_json(self.scratch, "eval_logs/missing.json", required=True)
        self.assertEqual(ctx_miss.exception.exit_code, 1)

        with self.assertRaises(checks.EvalError) as ctx_ver:
            checks.load_meta_json(self.scratch, "eval_logs/meta.json", expected_versions=(1,))
        self.assertEqual(ctx_ver.exception.exit_code, 1)

        meta_path.write_text('{"schema_version": 1, "a": 1, "a": 2}', encoding="utf-8")
        with self.assertRaises(checks.EvalError) as ctx_dup:
            checks.load_meta_json(self.scratch, "eval_logs/meta.json", expected_versions=(1,))
        self.assertEqual(ctx_dup.exception.exit_code, 1)

        outside = self.scratch / "outside.json"
        outside.write_text('{"schema_version": 1}', encoding="utf-8")
        sym = logs / "sym.json"
        try:
            os.symlink(outside, sym)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks not available")
        with self.assertRaises(checks.EvalError) as ctx_sym:
            checks.load_meta_json(self.scratch, "eval_logs/sym.json", expected_versions=(1,))
        self.assertEqual(ctx_sym.exception.exit_code, 1)


if __name__ == "__main__":
    unittest.main()
