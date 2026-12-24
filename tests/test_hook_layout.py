"""Tests for multi-harness compact-blocking hook layout (`_hook_layout.py`) and CLI integration."""

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from bobp.tools import _bob_manage, _hook_layout, _subagent_layout


_REPO_ROOT = str(Path(__file__).resolve().parent.parent)


def _run_cli(*args: str, cwd: "Path | None" = None, env: "dict[str, str] | None" = None):
    merged_env = os.environ.copy()
    merged_env["BOBP_NO_VERSION_CHECK"] = "1"
    existing = merged_env.get("PYTHONPATH", "")
    merged_env["PYTHONPATH"] = _REPO_ROOT if not existing else f"{_REPO_ROOT}{os.pathsep}{existing}"
    if env:
        merged_env.update(env)
    return subprocess.run(
        [sys.executable, "-m", "bobp.cli", *args],
        cwd=cwd,
        env=merged_env,
        capture_output=True,
        text=True,
        timeout=20,
    )


class TestHookLayoutUnit(unittest.TestCase):
    def _tmp_project(self, name: str) -> Path:
        base = Path("build/pytest/hook_layout").resolve() / name
        if base.exists():
            shutil.rmtree(base)
        base.mkdir(parents=True)
        return base

    def test_creates_all_three_harness_configs_and_is_idempotent(self) -> None:
        proj = self._tmp_project("create_idempotent")
        actions = _hook_layout.place_hooks(proj)
        self.assertEqual(
            [(a.kind, a.path) for a in actions],
            [
                ("create", ".claude/settings.json"),
                ("create", ".gemini/settings.json"),
                ("create", ".codex/hooks.json"),
            ],
        )

        claude = json.loads((proj / ".claude/settings.json").read_text(encoding="utf-8"))
        self.assertNotIn("env", claude)
        self.assertEqual(
            claude["hooks"]["PreCompact"],
            [{"hooks": [{"type": "command", "command": "bobp block-compact"}]}],
        )
        self.assertEqual(
            claude["hooks"]["Stop"],
            [{"hooks": [{"type": "command", "command": "bobp block-compact --on-stop"}]}],
        )

        gemini = json.loads((proj / ".gemini/settings.json").read_text(encoding="utf-8"))
        self.assertEqual(gemini["model"]["compressionThreshold"], 0.99)
        self.assertEqual(
            gemini["hooks"]["PreCompress"],
            [{"hooks": [{"type": "command", "command": "bobp block-compact"}]}],
        )

        codex = json.loads((proj / ".codex/hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(
            codex["hooks"]["PreCompact"],
            [{"hooks": [{"type": "command", "command": "bobp block-compact"}]}],
        )

        # Second run is a complete no-op.
        self.assertEqual(_hook_layout.place_hooks(proj), [])
        self.assertEqual(_hook_layout.diff_hooks(proj), [])

    def test_merges_preserving_user_settings_and_existing_hooks(self) -> None:
        proj = self._tmp_project("merge_preserve")
        (proj / ".claude").mkdir()
        (proj / ".claude/settings.json").write_text(
            json.dumps(
                {
                    "permissions": {"allow": ["Read"]},
                    "env": {"MY_VAR": "keep", "DISABLE_AUTO_COMPACT": "0"},
                    "hooks": {
                        "PreToolUse": [{"hooks": [{"type": "command", "command": "echo hi"}]}],
                        "PreCompact": [{"hooks": [{"type": "command", "command": "echo custom"}]}],
                    },
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        (proj / ".gemini").mkdir()
        (proj / ".gemini/settings.json").write_text(
            json.dumps(
                {
                    "theme": "dark",
                    "model": {"name": "gemini-2.5-pro", "compressionThreshold": 0.5},
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

        actions = _hook_layout.place_hooks(proj)
        self.assertEqual(
            [(a.kind, a.path) for a in actions],
            [
                ("replace", ".claude/settings.json"),
                ("replace", ".gemini/settings.json"),
                ("create", ".codex/hooks.json"),
            ],
        )

        claude = json.loads((proj / ".claude/settings.json").read_text(encoding="utf-8"))
        self.assertEqual(claude["permissions"], {"allow": ["Read"]})
        self.assertEqual(claude["env"], {"MY_VAR": "keep"})
        self.assertNotIn("DISABLE_AUTO_COMPACT", claude["env"])
        self.assertEqual(len(claude["hooks"]["PreToolUse"]), 1)
        self.assertEqual(len(claude["hooks"]["PreCompact"]), 2)
        self.assertEqual(
            claude["hooks"]["PreCompact"][0],
            {"hooks": [{"type": "command", "command": "echo custom"}]},
        )
        self.assertEqual(
            claude["hooks"]["PreCompact"][1],
            {"hooks": [{"type": "command", "command": "bobp block-compact"}]},
        )
        self.assertEqual(
            claude["hooks"]["Stop"],
            [{"hooks": [{"type": "command", "command": "bobp block-compact --on-stop"}]}],
        )

        gemini = json.loads((proj / ".gemini/settings.json").read_text(encoding="utf-8"))
        self.assertEqual(gemini["theme"], "dark")
        self.assertEqual(gemini["model"]["name"], "gemini-2.5-pro")
        self.assertEqual(gemini["model"]["compressionThreshold"], 0.99)
        self.assertEqual(len(gemini["hooks"]["PreCompress"]), 1)

    def test_semantically_compliant_file_is_not_rewritten(self) -> None:
        proj = self._tmp_project("semantic_noop")
        (proj / ".claude").mkdir()
        # Custom compact single-line JSON formatting that is semantically compliant.
        custom_text = (
            '{"z_custom":true,"hooks":{"PreCompact":[{"matcher":"*","hooks":['
            '{"type":"command","command":"bobp block-compact"}]}],'
            '"Stop":[{"hooks":[{"type":"command","command":"bobp block-compact --on-stop"}]}]}}\n'
        )
        (proj / ".claude/settings.json").write_text(custom_text, encoding="utf-8", newline="\n")

        actions = _hook_layout.place_hooks(proj)
        self.assertNotIn(".claude/settings.json", [a.path for a in actions])
        # Formatting and key order must remain untouched.
        self.assertEqual((proj / ".claude/settings.json").read_text(encoding="utf-8"), custom_text)

    def test_guards_non_dict_items_and_non_list_nested_hooks(self) -> None:
        proj = self._tmp_project("non_dict_entries")
        (proj / ".codex").mkdir()
        (proj / ".codex/hooks.json").write_text(
            json.dumps(
                {
                    "hooks": {
                        "PreCompact": [
                            "not-a-dict",
                            42,
                            {"hooks": "not-a-list"},
                            {"hooks": ["also-not-a-dict"]},
                        ]
                    }
                }
            ),
            encoding="utf-8",
        )
        # Preflight & place_hooks must not crash on malformed list elements.
        _hook_layout.preflight(proj)
        actions = _hook_layout.place_hooks(proj)
        self.assertIn(".codex/hooks.json", [a.path for a in actions])
        codex = json.loads((proj / ".codex/hooks.json").read_text(encoding="utf-8"))
        # Original entries preserved and block-compact group appended.
        self.assertEqual(len(codex["hooks"]["PreCompact"]), 5)
        self.assertEqual(
            codex["hooks"]["PreCompact"][-1],
            {"hooks": [{"type": "command", "command": "bobp block-compact"}]},
        )
        # Second pass sees it as compliant.
        self.assertEqual(_hook_layout.place_hooks(proj), [])

    def test_dry_run_writes_nothing(self) -> None:
        proj = self._tmp_project("dry_run")
        actions = _hook_layout.place_hooks(proj, dry_run=True)
        self.assertEqual(len(actions), 3)
        self.assertFalse((proj / ".claude").exists())
        self.assertFalse((proj / ".gemini").exists())
        self.assertFalse((proj / ".codex").exists())

    def _local_settings(self, proj: Path) -> Path:
        return proj / _hook_layout.LOCAL_SETTINGS_RELPATH

    def test_allow_rules_create_missing_local_settings_and_idempotent(self) -> None:
        proj = self._tmp_project("allow_create")
        actions = _hook_layout.place_allow_rules(proj)
        self.assertEqual(
            [(a.kind, a.path) for a in actions], [("create", ".claude/settings.local.json")]
        )
        path = self._local_settings(proj)
        raw = path.read_bytes()
        self.assertTrue(raw.endswith(b"}\n"))
        self.assertNotIn(b"\r\n", raw)
        self.assertEqual(
            json.loads(raw.decode("utf-8")),
            {"permissions": {"allow": ["Bash(bobp *)", "PowerShell(bobp *)"]}},
        )
        # No settings.json is touched by this merge.
        self.assertFalse((proj / ".claude/settings.json").exists())
        # Repeat run: no action, file byte-identical.
        self.assertEqual(_hook_layout.place_allow_rules(proj), [])
        self.assertEqual(path.read_bytes(), raw)

    def test_allow_rules_keep_existing_entries_without_duplicates(self) -> None:
        proj = self._tmp_project("allow_merge")
        (proj / ".claude").mkdir()
        existing = {
            "model": "opus",
            "permissions": {
                "allow": ["Read", "Bash(bobp *)"],
                "deny": ["Bash(rm *)"],
                "ask": ["WebFetch"],
            },
        }
        self._local_settings(proj).write_text(json.dumps(existing), encoding="utf-8")

        actions = _hook_layout.place_allow_rules(proj)
        self.assertEqual(
            [(a.kind, a.path) for a in actions], [("replace", ".claude/settings.local.json")]
        )
        merged = json.loads(self._local_settings(proj).read_text(encoding="utf-8"))
        self.assertEqual(merged["model"], "opus")
        self.assertEqual(
            merged["permissions"],
            {
                "allow": ["Read", "Bash(bobp *)", "PowerShell(bobp *)"],
                "deny": ["Bash(rm *)"],
                "ask": ["WebFetch"],
            },
        )
        self.assertEqual(_hook_layout.place_allow_rules(proj), [])

    def test_allow_rules_compliant_file_left_byte_identical(self) -> None:
        proj = self._tmp_project("allow_noop")
        (proj / ".claude").mkdir()
        text = '{"permissions":{"allow":["PowerShell(bobp *)","Bash(bobp *)"]}}'
        self._local_settings(proj).write_text(text, encoding="utf-8", newline="\n")
        self.assertEqual(_hook_layout.place_allow_rules(proj), [])
        self.assertEqual(self._local_settings(proj).read_text(encoding="utf-8"), text)

    def test_allow_rules_skip_invalid_or_misshapen_file(self) -> None:
        cases = [
            ("invalid_json", '{"permissions": ', "invalid JSON"),
            ("non_object", "[1, 2]", "not a JSON object"),
            ("permissions_not_dict", '{"permissions": []}', "'permissions'"),
            ("allow_not_list", '{"permissions": {"allow": "Bash(*)"}}', "'permissions.allow'"),
            ("utf8_bom", "\ufeff" + '{"permissions": {"allow": []}}', "has a UTF-8 BOM"),
        ]
        for name, text, reason in cases:
            with self.subTest(name=name):
                proj = self._tmp_project(f"allow_skip_{name}")
                (proj / ".claude").mkdir()
                self._local_settings(proj).write_text(text, encoding="utf-8", newline="\n")
                actions = _hook_layout.place_allow_rules(proj)
                self.assertEqual(
                    [(a.kind, a.path) for a in actions],
                    [("skipped", ".claude/settings.local.json")],
                )
                self.assertIn(reason, actions[0].note)
                self.assertIn("left unchanged", actions[0].note)
                self.assertEqual(self._local_settings(proj).read_text(encoding="utf-8"), text)

    def test_allow_rules_note_when_deny_holds_the_rule(self) -> None:
        proj = self._tmp_project("allow_deny_note")
        (proj / ".claude").mkdir()
        self._local_settings(proj).write_text(
            json.dumps({"permissions": {"deny": ["Bash(bobp *)"]}}), encoding="utf-8"
        )
        actions = _hook_layout.place_allow_rules(proj)
        self.assertEqual([a.kind for a in actions], ["replace", "note"])
        self.assertIn("permissions.deny holds Bash(bobp *)", actions[1].note)
        # Once compliant, the note still appears so the user keeps being told.
        again = _hook_layout.place_allow_rules(proj)
        self.assertEqual([a.kind for a in again], ["note"])

    def test_gitignore_ignore_paths_added_only_when_not_already_ignored(self) -> None:
        local = (_hook_layout.LOCAL_SETTINGS_RELPATH,)
        cases = [
            ("missing_file", None, [".claude/settings.local.json"]),
            ("unrelated_rules", "node_modules/\n", [".claude/settings.local.json"]),
            ("claude_star", ".claude/*\n!.claude/agents/\n!.claude/agents/**\n", []),
            ("explicit", "**/.claude/settings.local.json\n", []),
            ("negated", ".claude/*\n!.claude/settings.local.json\n", [".claude/settings.local.json"]),
        ]
        for name, text, expected in cases:
            with self.subTest(name=name):
                proj = self._tmp_project(f"gi_ignore_{name}")
                if text is not None:
                    (proj / ".gitignore").write_text(text, encoding="utf-8", newline="\n")
                added, warning = _subagent_layout.fix_gitignore(
                    proj, extra_paths=_hook_layout.MANAGED_RELPATHS, ignore_paths=local
                )
                self.assertEqual(warning, "")
                self.assertEqual(
                    [rule for rule in added if "settings.local" in rule], expected
                )
                self.assertTrue((proj / ".gitignore").is_file())
                self.assertNotIn(b"\r\n", (proj / ".gitignore").read_bytes())
                # Idempotent.
                self.assertEqual(
                    _subagent_layout.fix_gitignore(
                        proj, extra_paths=_hook_layout.MANAGED_RELPATHS, ignore_paths=local
                    ),
                    ([], ""),
                )

    def test_allow_rules_dry_run_writes_nothing(self) -> None:
        proj = self._tmp_project("allow_dry_run")
        actions = _hook_layout.place_allow_rules(proj, dry_run=True)
        self.assertEqual([a.kind for a in actions], ["create"])
        self.assertFalse((proj / ".claude").exists())

    def test_diff_hooks_reports_missing_mismatched_and_invalid(self) -> None:
        proj = self._tmp_project("diff_hooks")
        lines = _hook_layout.diff_hooks(proj)
        self.assertEqual(
            lines,
            [
                "Only in template: .claude/settings.json",
                "Only in template: .gemini/settings.json",
                "Only in template: .codex/hooks.json",
            ],
        )

        _hook_layout.place_hooks(proj)
        self.assertEqual(_hook_layout.diff_hooks(proj), [])

        # Drift Claude (stale DISABLE_AUTO_COMPACT + missing Stop), Gemini threshold, and break Codex JSON.
        (proj / ".claude/settings.json").write_text(
            json.dumps(
                {
                    "env": {"DISABLE_AUTO_COMPACT": "1"},
                    "hooks": {
                        "PreCompact": [{"hooks": [{"type": "command", "command": "bobp block-compact"}]}]
                    },
                }
            ),
            encoding="utf-8",
        )
        (proj / ".gemini/settings.json").write_text(
            json.dumps({"model": {"compressionThreshold": 0.5}}), encoding="utf-8"
        )
        (proj / ".codex/hooks.json").write_text("{bad json", encoding="utf-8", newline="\n")
        diff_lines = _hook_layout.diff_hooks(proj)
        self.assertEqual(len(diff_lines), 3)
        self.assertIn("Files differ: .claude/settings.json", diff_lines[0])
        self.assertIn("env.DISABLE_AUTO_COMPACT", diff_lines[0])
        self.assertIn("hooks.Stop", diff_lines[0])
        self.assertIn("Files differ: .gemini/settings.json", diff_lines[1])
        self.assertIn("model.compressionThreshold", diff_lines[1])
        self.assertIn("hooks.PreCompress", diff_lines[1])
        self.assertIn("Files differ: .codex/hooks.json", diff_lines[2])
        self.assertNotIn("{bad json", diff_lines[2])

        # Upgrading Claude with only DISABLE_AUTO_COMPACT removes empty env dict cleanly.
        (proj / ".codex/hooks.json").unlink()
        _hook_layout.place_hooks(proj)
        upgraded_claude = json.loads((proj / ".claude/settings.json").read_text(encoding="utf-8"))
        self.assertNotIn("env", upgraded_claude)
        self.assertEqual(
            upgraded_claude["hooks"]["Stop"],
            [{"hooks": [{"type": "command", "command": "bobp block-compact --on-stop"}]}],
        )

    def test_preflight_rejects_malformed_non_object_deep_json_and_wrong_containers(self) -> None:
        cases = [
            ("malformed_json", '{"env": ', "invalid JSON"),
            ("non_object_root", '["not", "an", "object"]', "JSON object"),
            ("hooks_not_dict", '{"hooks": []}', "'hooks'"),
            ("event_not_list", '{"hooks": {"PreCompact": {}}}', "hooks.PreCompact"),
            ("stop_event_not_list", '{"hooks": {"Stop": {}}}', "hooks.Stop"),
            ("env_not_dict", '{"env": "bad"}', "'env'"),
        ]
        for name, payload, expected_hint in cases:
            with self.subTest(case=name):
                proj = self._tmp_project(f"bad_{name}")
                (proj / ".claude").mkdir()
                (proj / ".claude/settings.json").write_text(payload, encoding="utf-8", newline="\n")
                with self.assertRaises(_hook_layout.HookLayoutError) as cm:
                    _hook_layout.preflight(proj)
                msg = str(cm.exception)
                self.assertIn(".claude/settings.json", msg)
                self.assertIn(expected_hint, msg)
                self.assertIn("No files were modified", msg)
                # Never echo raw file content.
                if name == "malformed_json":
                    self.assertNotIn('{"env":', msg)

        # Deterministic RecursionError coverage: CPython may parse deep JSON
        # iteratively instead of raising, so verify the handler directly.
        proj_rec = self._tmp_project("bad_recursion")
        (proj_rec / ".claude").mkdir()
        (proj_rec / ".claude/settings.json").write_text("{}", encoding="utf-8", newline="\n")
        with (
            patch.object(_hook_layout.json, "loads", side_effect=RecursionError("depth")),
            self.assertRaises(_hook_layout.HookLayoutError) as cm,
        ):
            _hook_layout.preflight(proj_rec)
        self.assertIn(".claude/settings.json", str(cm.exception))
        self.assertIn("deeply nested", str(cm.exception))
        self.assertIn("No files were modified", str(cm.exception))

    def test_preflight_rejects_symlink_fifo_oversized_and_invalid_utf8(self) -> None:
        # 1. Symlinked parent directory
        proj_sp = self._tmp_project("symlink_parent")
        outside = proj_sp.parent / "outside_dir"
        outside.mkdir(exist_ok=True)
        (proj_sp / ".gemini").symlink_to(outside)
        with self.assertRaises(_hook_layout.HookLayoutError) as cm:
            _hook_layout.preflight(proj_sp)
        self.assertIn("symlink", str(cm.exception).lower())

        # 2. Symlinked config file (both valid target and broken target)
        proj_sf = self._tmp_project("symlink_file")
        (proj_sf / ".claude").mkdir()
        secret = proj_sf.parent / "outside_secret.json"
        secret.write_text('{"secret": true}\n', encoding="utf-8", newline="\n")
        (proj_sf / ".claude/settings.json").symlink_to(secret)
        with self.assertRaises(_hook_layout.HookLayoutError) as cm:
            _hook_layout.preflight(proj_sf)
        self.assertIn("symlink", str(cm.exception).lower())

        proj_broken = self._tmp_project("broken_symlink_file")
        (proj_broken / ".codex").mkdir()
        (proj_broken / ".codex/hooks.json").symlink_to(proj_broken.parent / "does_not_exist.json")
        with self.assertRaises(_hook_layout.HookLayoutError) as cm:
            _hook_layout.preflight(proj_broken)
        self.assertIn("symlink", str(cm.exception).lower())

        # 3. FIFO (non-regular file) — must fail immediately without hanging
        if hasattr(os, "mkfifo"):
            proj_fifo = self._tmp_project("fifo_file")
            (proj_fifo / ".codex").mkdir()
            os.mkfifo(proj_fifo / ".codex/hooks.json")
            with self.assertRaises(_hook_layout.HookLayoutError) as cm:
                _hook_layout.preflight(proj_fifo)
            self.assertIn("regular file", str(cm.exception).lower())

        # 4. Directory where config file should be
        proj_dir = self._tmp_project("dir_as_file")
        (proj_dir / ".gemini/settings.json").mkdir(parents=True)
        with self.assertRaises(_hook_layout.HookLayoutError) as cm:
            _hook_layout.preflight(proj_dir)
        self.assertIn("regular file", str(cm.exception).lower())

        # 5. Oversized > 256 KiB
        proj_big = self._tmp_project("oversized_file")
        (proj_big / ".claude").mkdir()
        big_payload = '{"pad": "' + ("a" * (_hook_layout.MAX_CONFIG_BYTES + 100)) + '"}'
        (proj_big / ".claude/settings.json").write_text(big_payload, encoding="utf-8", newline="\n")
        with self.assertRaises(_hook_layout.HookLayoutError) as cm:
            _hook_layout.preflight(proj_big)
        self.assertIn("limit", str(cm.exception).lower())

        # 6. Invalid UTF-8
        proj_utf8 = self._tmp_project("invalid_utf8")
        (proj_utf8 / ".gemini").mkdir()
        (proj_utf8 / ".gemini/settings.json").write_bytes(b"\xff\xfe\x00invalid")
        with self.assertRaises(_hook_layout.HookLayoutError) as cm:
            _hook_layout.preflight(proj_utf8)
        self.assertIn("UTF-8", str(cm.exception))


class TestHookLayoutCliIntegration(unittest.TestCase):
    def _tmp_env(self, name: str) -> "tuple[Path, dict[str, str]]":
        base = Path("build/pytest/hook_cli").resolve() / name
        if base.exists():
            shutil.rmtree(base)
        proj = base / "project"
        home = base / "home"
        proj.mkdir(parents=True)
        home.mkdir()
        return proj, {"HOME": str(home)}

    def test_install_update_dry_run_codex_notice_gating_and_diff(self) -> None:
        proj, env = self._tmp_env("e2e_hooks")
        # Mirror this repo's .gitignore pattern: .claude/* with !.claude/agents/ already present.
        (proj / ".gitignore").write_text(
            ".claude/*\n!.claude/agents/\n!.claude/agents/**\n", encoding="utf-8"
        )

        # 1. Install creates all 3 hook configs, prints Codex /hooks notice once, and un-ignores .claude/settings.json
        r_inst = _run_cli("install", str(proj), env=env)
        self.assertEqual(r_inst.returncode, 0, r_inst.stderr)
        self.assertEqual(r_inst.stdout.count("Note (Codex):"), 1)
        self.assertIn("/hooks", r_inst.stdout)
        self.assertTrue((proj / ".claude/settings.json").is_file())
        self.assertTrue((proj / ".gemini/settings.json").is_file())
        self.assertTrue((proj / ".codex/hooks.json").is_file())

        # .gitignore must append ONLY !.claude/settings.json (never .claude/* after !.claude/agents/)
        gi_lines = (proj / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertEqual(
            gi_lines,
            [".claude/*", "!.claude/agents/", "!.claude/agents/**", "!.claude/settings.json",
             "!.claude/skills/", "!.claude/skills/**"],
        )

        # Shared harness configs must NOT appear in agents/.bobp-inventory
        inv_text = (proj / "agents/.bobp-inventory").read_text(encoding="utf-8")
        for rel in _hook_layout.MANAGED_RELPATHS:
            self.assertNotIn(rel, inv_text)

        # Per-user allow rules go to settings.local.json (not settings.json), which stays
        # git-ignored, uninventoried, and untouched by a later update.
        local = proj / _hook_layout.LOCAL_SETTINGS_RELPATH
        self.assertEqual(
            json.loads(local.read_text(encoding="utf-8")),
            {"permissions": {"allow": list(_hook_layout.ALLOW_RULES)}},
        )
        shared = json.loads((proj / ".claude/settings.json").read_text(encoding="utf-8"))
        self.assertNotIn("permissions", shared)
        self.assertNotIn("settings.local.json", inv_text)
        self.assertNotIn("!.claude/settings.local.json", gi_lines)
        local_before = local.read_bytes()

        # 2. Clean update --dry-run is quiet (NO Codex notice on no-op!)
        r_dry_clean = _run_cli("update", "--dry-run", str(proj), env=env)
        self.assertEqual(r_dry_clean.returncode, 0, r_dry_clean.stderr)
        self.assertIn("No changes.", r_dry_clean.stdout)
        self.assertNotIn("Note (Codex):", r_dry_clean.stdout)

        # 3. Clean real update is also quiet (NO Codex notice on no-op!)
        r_upd_clean = _run_cli("update", str(proj), env=env)
        self.assertEqual(r_upd_clean.returncode, 0, r_upd_clean.stderr)
        self.assertNotIn("Note (Codex):", r_upd_clean.stdout)
        self.assertEqual(local.read_bytes(), local_before)

        # 4. Removing .codex/hooks.json causes --dry-run to show planned tense + Codex notice once
        (proj / ".codex/hooks.json").unlink()
        r_dry_codex = _run_cli("update", "--dry-run", str(proj), env=env)
        self.assertEqual(r_dry_codex.returncode, 0, r_dry_codex.stderr)
        self.assertIn("Plan: 1 to add", r_dry_codex.stdout)
        self.assertEqual(r_dry_codex.stdout.count("Note (Codex):"), 1)
        self.assertFalse((proj / ".codex/hooks.json").exists())

        # 5. Diff detects missing .codex/hooks.json
        r_diff = _run_cli("diff", str(proj), env=env)
        self.assertEqual(r_diff.returncode, 0, r_diff.stderr)
        self.assertIn("Only in template: .codex/hooks.json", r_diff.stdout)

        # 6. Update restores .codex/hooks.json and prints Codex notice once
        r_upd = _run_cli("update", str(proj), env=env)
        self.assertEqual(r_upd.returncode, 0, r_upd.stderr)
        self.assertEqual(r_upd.stdout.count("Note (Codex):"), 1)
        self.assertTrue((proj / ".codex/hooks.json").is_file())

    def test_all_or_nothing_preflight_writes_zero_files_on_bad_json(self) -> None:
        proj, env = self._tmp_env("all_or_nothing")
        (proj / ".gemini").mkdir()
        (proj / ".gemini/settings.json").write_text("{broken json\n", encoding="utf-8", newline="\n")

        r = _run_cli("install", str(proj), env=env)
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn(".gemini/settings.json", r.stderr)
        self.assertIn("No files were modified", r.stderr)
        # Zero files written anywhere in project!
        self.assertFalse((proj / "agents").exists())
        self.assertFalse((proj / ".agents").exists())
        self.assertFalse((proj / ".claude").exists())
        self.assertFalse((proj / ".codex").exists())
        self.assertEqual(
            (proj / ".gemini/settings.json").read_text(encoding="utf-8"), "{broken json\n"
        )

    @unittest.skipUnless(shutil.which("git"), "git not installed")
    def test_install_git_ignores_settings_local_without_global_excludes(self) -> None:
        proj, env = self._tmp_env("local_ignored_no_global")
        subprocess.run(["git", "init", "-q"], cwd=proj, check=True)
        empty_excludes = proj.parent / "empty-excludes"
        empty_excludes.write_text("", encoding="utf-8")

        r = _run_cli("install", str(proj), env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((proj / _hook_layout.LOCAL_SETTINGS_RELPATH).is_file())

        status = subprocess.run(
            [
                "git",
                "-c",
                f"core.excludesFile={empty_excludes}",
                "status",
                "--porcelain",
                "--untracked-files=all",
            ],
            cwd=proj,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        self.assertNotIn("settings.local.json", status)
        self.assertIn(".claude/settings.json", status)
        self.assertIn(".gitignore", status)

    def test_gitignore_extra_paths_keeps_settings_local_ignored(self) -> None:
        proj, _ = self._tmp_env("gi_local_ignored")
        (proj / ".gitignore").write_text(".claude\n", encoding="utf-8", newline="\n")

        added, warning = _subagent_layout.fix_gitignore(
            proj, extra_paths=_hook_layout.MANAGED_RELPATHS
        )
        self.assertEqual(warning, "")
        self.assertEqual(
            added,
            [
                "!.claude/",
                ".claude/*",
                "!.claude/agents/",
                "!.claude/agents/**",
                "!.claude/settings.json",
                "!.claude/skills/",
                "!.claude/skills/**",
            ],
        )
        # Second run is idempotent.
        self.assertEqual(
            _subagent_layout.fix_gitignore(proj, extra_paths=_hook_layout.MANAGED_RELPATHS),
            ([], ""),
        )
        # Verify with real git check-ignore if git is available.
        if shutil.which("git"):
            subprocess.run(["git", "init", "-q"], cwd=proj, check=True)
            chk_settings = subprocess.run(
                ["git", "check-ignore", ".claude/settings.json"],
                cwd=proj,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(chk_settings.returncode, 0, ".claude/settings.json must be visible")
            chk_local = subprocess.run(
                ["git", "check-ignore", ".claude/settings.local.json"],
                cwd=proj,
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                chk_local.returncode, 0, ".claude/settings.local.json must stay ignored"
            )
            chk_agent = subprocess.run(
                ["git", "check-ignore", ".claude/agents/neo.md"],
                cwd=proj,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(chk_agent.returncode, 0, ".claude/agents/neo.md must be visible")


if __name__ == "__main__":
    unittest.main()
