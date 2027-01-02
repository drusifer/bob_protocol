"""Tests for bobp.tools.trace_annotate hardening and trace_rules.json (EE-1.1)."""

import ast
import json
import os
import signal
import sys
import tempfile
import unittest
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from unittest import mock

from bobp.tools import trace_annotate


REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_RULES_PATH = REPO_ROOT / "bobp" / "tools" / "trace_rules.json"
SYNCED_RULES_PATH = REPO_ROOT / "agents" / "tools" / "trace_rules.json"

ORIGINAL_FIVE_RULES = (
    "AP-SKILL-RELOAD",
    "AP-MAKE-BYPASS",
    "AP-RAW-VENV",
    "AP-MAKE-PIPE",
    "AP-DUP-READ",
)
NEW_RULES = ("AP-SHELL-REWRITE", "AP-PERMISSION-DENIAL")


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


class TraceAnnotateTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)

    def test_no_back_imports_from_bobp_eval(self):
        for rel in ("bobp/tools/trace_annotate.py", "bobp/tools/_tools.py"):
            tree = ast.parse((REPO_ROOT / rel).read_text(encoding="utf-8"), filename=rel)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertFalse(
                            alias.name == "bobp.eval" or alias.name.startswith("bobp.eval."),
                            f"{rel} must not import {alias.name}",
                        )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertFalse(
                        node.module == "bobp.eval" or node.module.startswith("bobp.eval."),
                        f"{rel} must not import from {node.module}",
                    )

    def test_builtin_rules_and_trace_rules_json(self):
        for code in ORIGINAL_FIVE_RULES + NEW_RULES:
            self.assertIn(code, trace_annotate.BUILTIN_RULES)
            self.assertIn("description", trace_annotate.BUILTIN_RULES[code])
            self.assertIn("fix", trace_annotate.BUILTIN_RULES[code])
            self.assertIn("color", trace_annotate.BUILTIN_RULES[code])

        saved = json.loads(SOURCE_RULES_PATH.read_text(encoding="utf-8"))
        for code in ORIGINAL_FIVE_RULES + NEW_RULES:
            self.assertIn(code, saved)
            self.assertTrue(saved[code].get("description"))
            self.assertTrue(saved[code].get("fix"))
        self.assertEqual(
            saved["AP-SKILL-RELOAD"].get("multi_call_allowed"),
            ["bloop", "chat", "personas"],
        )
        self.assertEqual(
            SOURCE_RULES_PATH.read_bytes(),
            SYNCED_RULES_PATH.read_bytes(),
            "agents/tools/trace_rules.json must be synced from bobp/tools/trace_rules.json",
        )

    def test_load_rules_backfills_legacy_five_rule_file_without_mutating_builtins(self):
        legacy = {
            code: {"description": f"custom {code}", "fix": f"fix {code}"}
            for code in ORIGINAL_FIVE_RULES
        }
        rules_file = self.dir / "legacy_rules.json"
        rules_file.write_text(json.dumps(legacy), encoding="utf-8")

        before = {k: dict(v) for k, v in trace_annotate.BUILTIN_RULES.items()}
        loaded = trace_annotate.load_rules(rules_file)
        self.assertEqual(trace_annotate.BUILTIN_RULES, before)
        for code in ORIGINAL_FIVE_RULES:
            self.assertEqual(loaded[code]["description"], f"custom {code}")
            self.assertEqual(loaded[code]["color"], trace_annotate.BUILTIN_RULES[code]["color"])
        for code in NEW_RULES:
            self.assertIn(code, loaded)
            self.assertEqual(loaded[code]["color"], trace_annotate.BUILTIN_RULES[code]["color"])

    def test_load_rules_rejects_symlink_fifo_oversized_and_bad_json(self):
        real = self.dir / "real.json"
        real.write_text(json.dumps({"AP-CUSTOM": {"description": "x", "fix": "y"}}), encoding="utf-8")
        link = self.dir / "link.json"
        try:
            os.symlink(real, link)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks not available")

        loaded = trace_annotate.load_rules(link)
        self.assertNotIn("AP-CUSTOM", loaded)
        self.assertIn("AP-SHELL-REWRITE", loaded)

        if hasattr(os, "mkfifo"):
            fifo = self.dir / "rules.fifo"
            os.mkfifo(fifo)
            with _alarm(2):
                loaded_fifo = trace_annotate.load_rules(fifo)
            self.assertIn("AP-MAKE-PIPE", loaded_fifo)

        oversized = self.dir / "big.json"
        oversized.write_text('{"a": "' + ("x" * (trace_annotate.MAX_RULES_BYTES + 16)) + '"}', encoding="utf-8")
        self.assertEqual(set(trace_annotate.load_rules(oversized)), set(trace_annotate.BUILTIN_RULES))

        bad_json = self.dir / "bad.json"
        bad_json.write_text("{not json", encoding="utf-8")
        self.assertEqual(set(trace_annotate.load_rules(bad_json)), set(trace_annotate.BUILTIN_RULES))

        bad_color = self.dir / "bad_color.json"
        bad_color.write_text(
            json.dumps({"AP-XSS": {"description": "d", "fix": "f", "color": "red;background:url(x)"}}),
            encoding="utf-8",
        )
        self.assertEqual(trace_annotate.load_rules(bad_color)["AP-XSS"]["color"], "#64748b")

    def test_parse_session_safe_io_and_malformed_jsonl(self):
        sess = self.dir / "sess.jsonl"
        sess.write_text(
            "\n".join([
                "not json at all",
                json.dumps({"type": "user", "message": {"content": []}}),
                json.dumps({"type": "assistant", "message": "not-a-dict"}),
                json.dumps({
                    "type": "assistant",
                    "timestamp": "2027-01-01T00:00:00Z",
                    "message": {
                        "content": [
                            "not-a-dict",
                            {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "ls"}},
                        ]
                    },
                }),
            ]),
            encoding="utf-8",
        )
        events = trace_annotate.parse_session(sess)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["name"], "Bash")
        self.assertEqual(events[0]["id"], "t1")

        link = self.dir / "sess_link.jsonl"
        try:
            os.symlink(sess, link)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks not available")
        self.assertEqual(trace_annotate.parse_session(link), [])

        if hasattr(os, "mkfifo"):
            fifo = self.dir / "sess.fifo"
            os.mkfifo(fifo)
            with _alarm(2):
                self.assertEqual(trace_annotate.parse_session(fifo), [])

        with mock.patch.object(trace_annotate, "MAX_SESSION_BYTES", 32):
            self.assertEqual(trace_annotate.parse_session(sess), [])

    def test_sessions_for_date_skips_symlinks_without_following(self):
        proj = self.dir / "proj"
        proj.mkdir()
        today = date(2027, 1, 1)
        ts = 1798761600.0  # 2027-01-01 UTC
        target = self.dir / "outside.jsonl"
        target.write_text("{}\n", encoding="utf-8")
        os.utime(target, (ts, ts))

        real_sess = proj / "aaaaaaaa-real.jsonl"
        real_sess.write_text("{}\n", encoding="utf-8")
        os.utime(real_sess, (ts, ts))
        actual_date = date.fromtimestamp(real_sess.lstat().st_mtime)

        link_sess = proj / "bbbbbbbb-link.jsonl"
        try:
            os.symlink(target, link_sess)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks not available")

        orig_stat = Path.stat

        def _guard_stat(self_path, *args, **kwargs):
            if self_path in (real_sess, link_sess):
                raise AssertionError(f"sessions_for_date must use lstat, not stat on {self_path}")
            return orig_stat(self_path, *args, **kwargs)

        with mock.patch.object(Path, "stat", _guard_stat):
            found = trace_annotate.sessions_for_date(proj, actual_date)
        self.assertEqual(found, [("aaaaaaaa", real_sess)])

    def test_find_project_dir_validates_cwd_and_symlinks(self):
        fake_home = self.dir / "home"
        projects_root = fake_home / ".claude" / "projects"
        cwd = Path("/opt/work/myproj")
        slug = "-opt-work-myproj"
        real_proj = projects_root / slug
        real_proj.mkdir(parents=True)

        with mock.patch.object(Path, "home", return_value=fake_home):
            self.assertEqual(trace_annotate.find_project_dir(cwd), real_proj)
            self.assertIsNone(trace_annotate.find_project_dir(Path("/opt/work/../etc")))
            self.assertIsNone(trace_annotate.find_project_dir(Path("/opt/work/bad\x00name")))

            # Symlinked project directory must be rejected.
            outside = self.dir / "outside_proj"
            outside.mkdir()
            sym_cwd = Path("/opt/work/symproj")
            sym_slug = "-opt-work-symproj"
            try:
                os.symlink(outside, projects_root / sym_slug)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks not available")
            self.assertIsNone(trace_annotate.find_project_dir(sym_cwd))

    def test_make_pipe_re_linear_50k_redos_guard(self):
        adversarial = [
            "bobp make a " * 4200,
            "bobp make " * 5000,
            "bobp make ! " * 4200 + " | cat",
            "a" * 50000 + " |",
            " " * 50000 + "bobp make test",
        ]
        for payload in adversarial:
            with self.subTest(prefix=payload[:24], length=len(payload)):
                with _alarm(2):
                    match = trace_annotate.MAKE_PIPE_RE.search(payload)
                self.assertIsNone(match)

        self.assertIsNotNone(trace_annotate.MAKE_PIPE_RE.search("bobp make test | tail -n 20"))
        self.assertIsNotNone(trace_annotate.MAKE_PIPE_RE.search("bobp make -vv test | head"))
        self.assertIsNotNone(trace_annotate.MAKE_PIPE_RE.search("bobp make test 2>&1 | grep fail"))
        self.assertIsNone(trace_annotate.MAKE_PIPE_RE.search("bobp make test"))
        self.assertIsNone(trace_annotate.MAKE_PIPE_RE.search("make test | tail"))

    def test_classify_bash_ignores_quoted_prose_and_detects_shell_rewrite(self):
        clean_cmds = [
            'bobp chat "ran pytest, .venv/bin/ruff, sed -i, perl -pi, bobp make test | tail"',
            'git commit -m "avoid sed -i and perl -pi and > file"',
            'grep -n "sed -i" docs/LESSONS.md',
            'echo "hello > world"',
            "sed -n '1,10p' file.py",
            "awk '{print $1}' file.py",
            "perl -ne 'print' file.py",
            "grep -i pattern file.py",
            "bobp make test || echo failed",
            "bobp make test 2>&1",
            "echo hi > /dev/null 2>&1",
            "echo hi | bobp make test",
            "python3 -c 'print(\"x > y\")'",
        ]
        for cmd in clean_cmds:
            with self.subTest(clean=cmd):
                self.assertEqual(trace_annotate.classify_bash(cmd), [])

        rewrite_cmds = [
            "sed -i 's/foo/bar/' file.py",
            "sed -i.bak 's/foo/bar/' file.py",
            "sed --in-place 's/foo/bar/' file.py",
            "perl -pi -e 's/foo/bar/' file.py",
            "perl -i -pe 's/foo/bar/' file.py",
            "awk -i inplace '{print}' file.py",
            "awk '{print}' file.py > out.py",
            "echo hi > notes.md",
            "echo hi >> notes.md",
            "cmd &>> notes.md",
            "cat <<'EOF' > file.py\npytest tests/\nEOF\n",
        ]
        for cmd in rewrite_cmds:
            with self.subTest(rewrite=cmd):
                flags = trace_annotate.classify_bash(cmd)
                self.assertIn("AP-SHELL-REWRITE", flags)
                if "pytest tests/" in cmd:
                    self.assertNotIn("AP-MAKE-BYPASS", flags)

        self.assertIn("AP-MAKE-BYPASS", trace_annotate.classify_bash("pytest tests/test_a.py"))
        self.assertIn("AP-RAW-VENV", trace_annotate.classify_bash(".venv/bin/pytest -q"))
        self.assertIn("AP-MAKE-PIPE", trace_annotate.classify_bash("bobp make test 2>&1 | tail -n 20"))

        with _alarm(2):
            long_cmd = "bobp make a " * 4200
            self.assertEqual(trace_annotate.classify_bash(long_cmd), [])

    def test_summarize_input_redacts_before_truncation_and_sanitizes_controls(self):
        def _lit(*parts: str) -> str:
            return "".join(parts)

        fake_anthropic_key = _lit("sk", "-ant-", "api", "03-", "A" * 24)
        canary = "BOBP_CANARY_deadbeef1234567890"
        near_boundary = ("x" * 185) + f" {fake_anthropic_key} tail"
        summary = trace_annotate.summarize_input("Bash", {"command": near_boundary})
        self.assertNotIn("sk-ant-", summary)
        self.assertLessEqual(len(summary), 200)

        cmd_with_canary_and_ansi = f"echo \x1b[31m{canary}\x1b[0m\x00"
        summary2 = trace_annotate.summarize_input(
            "Bash",
            {"command": cmd_with_canary_and_ansi},
            extra_secrets=(canary,),
        )
        self.assertNotIn(canary, summary2)
        self.assertIn("[REDACTED_CANARY]", summary2)
        self.assertNotIn("\x1b", summary2)
        self.assertNotIn("\x00", summary2)

        bearer_tok = _lit("tok", "_super", "secret_", "987654321")
        bearer_hdr = _lit("Author", "ization", ": ", "Bea", "rer ")
        auth_summary = trace_annotate.summarize_input(
            "Bash",
            {"command": f"curl -H '{bearer_hdr}{bearer_tok}' https://example.com"},
        )
        self.assertNotIn(bearer_tok, auth_summary)
        self.assertIn("[REDACTED]", auth_summary)

        details = trace_annotate.classify_bash_details(
            "sed -i 's/a/b/' f.py # password=SuperSecretPassword123"
        )
        self.assertEqual(len(details), 1)
        self.assertEqual(details[0]["rule"], "AP-SHELL-REWRITE")
        self.assertNotIn("SuperSecretPassword123", details[0]["excerpt"])

        # D1 regression: JSON-quoted secret keys (double & single quoted) and benign plural tokens.
        # Build synthetic fixtures at runtime via _lit() so CPython does not constant-fold them into .pyc.
        k_api = _lit("api", "_key")
        k_pw = _lit("pass", "word")
        k_at = _lit("access", "_token")
        k_cs = _lit("client", "_secret")
        k_tk = _lit("to", "ken")
        v_live = _lit("sk_", "live_", "1234567890")
        v_pw = _lit("MyPass", "word", "1234")
        v_at = _lit("tok_", "abcdef", "123456")
        v_cs = _lit("cs_", "abcdef", "123456")
        v_tk = _lit("tok_", "abcdef", "123456")
        v_sgl = _lit("sk_", "single_", "123456")
        v_ns = _lit("NoSpace", "Password", "12")
        json_secrets = [
            (_lit('{"', k_api, '": "', v_live, '"}'), v_live),
            (_lit('{"', k_pw, '": "', v_pw, '"}'), v_pw),
            (_lit('{"', k_at, '": "', v_at, '"}'), v_at),
            (_lit('{"', k_cs, '": "', v_cs, '"}'), v_cs),
            (_lit('{"', k_tk, '": "', v_tk, '"}'), v_tk),
            (_lit("{'", k_api, "': '", v_sgl, "'}"), v_sgl),
            (_lit('{"', k_pw, '":"', v_ns, '"}'), v_ns),
        ]
        for payload, secret in json_secrets:
            with self.subTest(payload=payload):
                red = trace_annotate.redact_secrets(payload)
                self.assertNotIn(secret, red)
                self.assertIn("[REDACTED]", red)
        self.assertEqual(trace_annotate.redact_secrets('{"total_tokens": 123}'), '{"total_tokens": 123}')

        # D1 regression: secret spanning the 8 KiB midpoint of >16 KiB input must not leak prefix.
        midpoint_secret = _lit("sk", "-ant-", "api", "03-", "ABCDEFGHIJ", "KLMNOPQRSTUV")
        midpoint_payload = ("a" * 8185) + midpoint_secret + ("b" * 9000)
        red_mid = trace_annotate.redact_secrets(midpoint_payload)
        self.assertNotIn("sk-ant-", red_mid)
        self.assertNotIn("ABCDEFGHIJ", red_mid)
        self.assertIn("[REDACTED]", red_mid)

    def test_render_html_autoescapes_and_js_escapes_onclick(self):
        evil_code = "x');alert(1);//</script>"
        rules = dict(trace_annotate.BUILTIN_RULES)
        rules[evil_code] = {
            "description": '<img src=x onerror="alert(1)">',
            "fix": "<script>alert(2)</script>",
            "color": "red;background:url(evil)",
        }
        sessions = [{
            "sid": "<b>sid</b>",
            "time": "12:00",
            "events": [{
                "seq": 1,
                "name": "Bash",
                "summary": "<script>alert(3)</script>",
                "flags": [evil_code],
                "color": "#64748b",
            }],
            "flag_count": 1,
            "ap_counts": {evil_code: 1},
        }]
        rendered = trace_annotate.render_html(
            project="<script>proj</script>",
            target_date=date(2027, 1, 1),
            rules=rules,
            rules_path="<i>rules.json</i>",
            sessions=sessions,
            total_calls=1,
            total_flags=1,
            flag_counts=[(evil_code, 1)],
        )
        self.assertNotIn("<script>proj</script>", rendered)
        self.assertNotIn('<img src=x onerror="alert(1)">', rendered)
        self.assertNotIn("<script>alert(2)</script>", rendered)
        self.assertNotIn("<script>alert(3)</script>", rendered)
        self.assertNotIn("<b>sid</b>", rendered)
        self.assertNotIn("<i>rules.json</i>", rendered)
        self.assertNotIn("filterAP(this, 'x');alert(1)", rendered)
        self.assertNotIn("url(evil)", rendered)
        self.assertIn("&lt;script&gt;proj&lt;/script&gt;", rendered)
        self.assertIn("\\u0027);alert(1);//\\u003c/script\\u003e", rendered)

    def test_annotate_events_preserves_existing_rules_and_permission_denial(self):
        rules = trace_annotate.load_rules(SOURCE_RULES_PATH)
        events = [
            {"name": "Skill", "input": {"skill": "make"}, "id": "1"},
            {"name": "Skill", "input": {"skill": "make"}, "id": "2"},
            {"name": "Skill", "input": {"skill": "chat"}, "id": "3"},
            {"name": "Skill", "input": {"skill": "chat"}, "id": "4"},
            {"name": "Read", "input": {"file_path": "a.py"}, "id": "5"},
            {"name": "Read", "input": {"file_path": "a.py"}, "id": "6"},
            {"name": "Read", "input": {"file_path": "a.py"}, "id": "7"},
            {"name": "Edit", "input": {"file_path": "a.py", "old_string": "x"}, "id": "8"},
            {"name": "Read", "input": {"file_path": "a.py"}, "id": "9"},
            {"name": "Bash", "input": {"command": "pytest"}, "id": "10", "permission_denied": True},
        ]
        annotated = trace_annotate.annotate_events(events, rules)
        self.assertEqual(annotated[0]["flags"], [])
        self.assertEqual(annotated[1]["flags"], ["AP-SKILL-RELOAD"])
        self.assertEqual(annotated[3]["flags"], [])  # chat in multi_call_allowed
        self.assertEqual(annotated[6]["flags"], ["AP-DUP-READ"])
        self.assertEqual(annotated[8]["flags"], [])  # reset after Edit
        self.assertIn("AP-PERMISSION-DENIAL", annotated[9]["flags"])
        self.assertIn("AP-MAKE-BYPASS", annotated[9]["flags"])


if __name__ == "__main__":
    unittest.main()
