"""Repeatable live verification of Bob Protocol compact-blocking and auto-checkpoint against real Claude Code.

Opt-in only so `bobp make test` remains fast and offline by default.

Run live (<= 60s wall-clock using Haiku):
    BOBP_LIVE_CLAUDE_COMPACT=1 uv run bobp make test-q ARGS="-k claude_compact_live -v"

Verify default opt-in skip:
    uv run bobp make test-q ARGS="-k claude_compact_live -v"

What this proves against the real `claude` CLI binary:
1. Full end-to-end auto-compact prevention + recovery loop:
   auto-compact threshold hit -> `PreCompact:auto` (`bobp block-compact`, exit 2)
   blocks compaction (zero `compact_boundary`) -> `Stop` (`bobp block-compact --on-stop`)
   auto-triggers `/pack` in-turn (saves `agents/<persona>/state.md` and
   `agents/CHAT.md` checkpoint, tells user to run `/clear` + `/unpack`, cleans up
   the pending marker) -> fresh session (`/clear` equivalent) running `/unpack`
   loads the checkpoint and picks up the exact next step without a fresh-session
   greeting.
2. Manual `/compact` invokes `PreCompact:manual` (`bobp block-compact`, exit 2),
   blocks compaction (`compact_result == "failed"`, zero `compact_boundary`),
   surfaces `/pack` in `compact_error`, and does not create a pending marker.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

LIVE_ENV_VAR = "BOBP_LIVE_CLAUDE_COMPACT"
CLAUDE_TIMEOUT_S = 45
_SCRATCH_ROOT = Path("build/pytest/claude_compact_live").resolve()

pytestmark = [
    pytest.mark.skipif(
        os.environ.get(LIVE_ENV_VAR) != "1",
        reason=f"Set {LIVE_ENV_VAR}=1 to run live Claude Code compact-blocking tests",
    ),
    pytest.mark.skipif(
        shutil.which("claude") is None,
        reason="claude CLI not found on PATH",
    ),
]


def _setup_bobp_project(name: str) -> Path:
    """Create an isolated git-rooted scratch project under `build/` and run `bobp install`."""
    proj = _SCRATCH_ROOT / name
    if proj.exists():
        shutil.rmtree(proj)
    proj.mkdir(parents=True)

    # Isolate git root so Claude does not walk up to the parent repo's `.claude/settings.json`.
    if shutil.which("git"):
        subprocess.run(["git", "init", "-q"], cwd=proj, check=True, timeout=10)

    env = os.environ.copy()
    env["BOBP_NO_VERSION_CHECK"] = "1"
    install = subprocess.run(
        [sys.executable, "-m", "bobp.cli", "install", str(proj)],
        env=env,
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert install.returncode == 0, f"bobp install failed:\n{install.stderr}"
    assert (proj / ".claude/settings.json").is_file()
    return proj


def _claude_env(*, state_dir: Path, force_low_autocompact: bool) -> dict[str, str]:
    """Build a deterministic environment for live `claude` invocations."""
    env = os.environ.copy()
    # Prepend current Python's bin dir so `bobp block-compact` and `bobp chat` use the workspace's bobp.
    venv_bin = str(Path(sys.executable).resolve().parent)
    env["PATH"] = f"{venv_bin}{os.pathsep}{env.get('PATH', '')}"
    # Remove any ambient DISABLE_AUTO_COMPACT so `.claude/settings.json` + hooks control behavior.
    env.pop("DISABLE_AUTO_COMPACT", None)
    env["BOBP_COMPACT_STATE_DIR"] = str(state_dir)
    env["BOBP_NO_VERSION_CHECK"] = "1"
    if force_low_autocompact:
        # 1% of `--autocompact 100k` (effective window ~80k -> ~800 tokens) is crossed
        # immediately by the base system/agent prompt (~4.8k tokens) with zero extra payload.
        env["CLAUDE_AUTOCOMPACT_PCT_OVERRIDE"] = "1"
    else:
        env.pop("CLAUDE_AUTOCOMPACT_PCT_OVERRIDE", None)
    return env


def _run_claude(
    proj: Path,
    prompt: str,
    *,
    debug_log: Path,
    state_dir: Path,
    resume_session_id: str | None = None,
    enable_tools: bool = False,
    force_low_autocompact: bool = True,
) -> tuple[list[dict[str, object]], str, subprocess.CompletedProcess[str]]:
    """Run one fast non-interactive Haiku turn and return (jsonl_events, debug_text, proc)."""
    cmd = [
        "claude",
        "-p",
        prompt,
        "--model",
        "haiku",
        "--strict-mcp-config",
        "--setting-sources",
        "project",
        "--output-format",
        "stream-json",
        "--verbose",
        "--include-hook-events",
        "--debug-file",
        str(debug_log),
    ]
    if enable_tools:
        cmd.extend(["--permission-mode", "bypassPermissions", "--allowedTools", "Read,Edit,Write,Bash"])
    else:
        cmd.extend(["--tools", ""])

    if force_low_autocompact:
        cmd.extend(["--autocompact", "100k", "--settings", '{"autoCompactEnabled": true}'])

    if resume_session_id is not None:
        cmd[1:1] = ["-r", resume_session_id]

    proc = subprocess.run(
        cmd,
        cwd=proj,
        env=_claude_env(state_dir=state_dir, force_low_autocompact=force_low_autocompact),
        capture_output=True,
        text=True,
        timeout=CLAUDE_TIMEOUT_S,
        check=False,
    )
    assert proc.returncode == 0, (
        f"claude exited {proc.returncode}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    )
    events = [json.loads(line) for line in proc.stdout.splitlines() if line.strip().startswith("{")]
    debug_text = debug_log.read_text(encoding="utf-8", errors="replace") if debug_log.exists() else ""
    return events, debug_text, proc


def _session_id(events: list[dict[str, object]]) -> str:
    for ev in events:
        if ev.get("type") == "system" and ev.get("subtype") == "init":
            sid = ev.get("session_id")
            if isinstance(sid, str) and sid:
                return sid
    raise AssertionError(f"No init session_id in events: {events[:3]}")


def _has_compact_boundary(events: list[dict[str, object]]) -> bool:
    return any(ev.get("subtype") == "compact_boundary" for ev in events)


def _has_compacting_status(events: list[dict[str, object]]) -> bool:
    return any(
        ev.get("type") == "system"
        and ev.get("subtype") == "status"
        and ev.get("status") == "compacting"
        for ev in events
    )


def _result_event(events: list[dict[str, object]]) -> dict[str, object]:
    for ev in reversed(events):
        if ev.get("type") == "result":
            return ev
    raise AssertionError("No result event emitted by claude")


def _assistant_text(events: list[dict[str, object]]) -> str:
    """Return concatenated text from all assistant messages and the final result event."""
    parts: list[str] = []
    for ev in events:
        if ev.get("type") == "assistant":
            msg = ev.get("message")
            if isinstance(msg, dict):
                content = msg.get("content")
                if isinstance(content, list):
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "text":
                            text = block.get("text")
                            if isinstance(text, str):
                                parts.append(text)
        elif ev.get("type") == "result":
            res = ev.get("result")
            if isinstance(res, str):
                parts.append(res)
    return "\n".join(parts)


@pytest.fixture
def bobp_scratch_project(request: pytest.FixtureRequest):
    proj = _setup_bobp_project(request.node.name)
    try:
        yield proj
    finally:
        shutil.rmtree(proj, ignore_errors=True)


def test_full_auto_compact_block_pack_clear_unpack_loop(
    bobp_scratch_project: Path,
) -> None:
    """Verify full E2E: auto-compact block -> Stop auto-/pack -> fresh session /unpack."""
    proj = bobp_scratch_project
    state_dir = proj / ".compact_state"
    chat_path = proj / "agents/CHAT.md"
    initial_chat = chat_path.read_text(encoding="utf-8") if chat_path.exists() else ""

    # Turn 1: seed active work with a unique sentinel token (no file edits yet).
    t1_events, _, _ = _run_claude(
        proj,
        (
            "Skip *init for this quick check. You are Bob working on task `SENTINEL-7742`: "
            "the next step is to edit `README_NOTE.txt` with `DONE-7742`. "
            "Acknowledge briefly with `ACK-7742` and do NOT edit any file yet."
        ),
        debug_log=proj / "debug_t1.log",
        state_dir=state_dir,
        enable_tools=True,
        force_low_autocompact=True,
    )
    assert not _result_event(t1_events).get("is_error")
    sid = _session_id(t1_events)

    # Turn 2: context exceeds 1% threshold -> PreCompact:auto blocks compaction (exit 2)
    # -> Stop hook (`bobp block-compact --on-stop`) auto-triggers `/pack` in-turn.
    t2_events, t2_debug, _ = _run_claude(
        proj,
        "Confirm you are ready for the next step.",
        debug_log=proj / "debug_t2.log",
        state_dir=state_dir,
        resume_session_id=sid,
        enable_tools=True,
        force_low_autocompact=True,
    )
    assert not _result_event(t2_events).get("is_error")
    assert _has_compacting_status(t2_events), "Expected auto-compact to trigger on Turn 2"
    assert not _has_compact_boundary(t2_events), (
        "Auto-compact must NOT produce a compact_boundary when blocked by PreCompact hook"
    )
    assert "PreCompact:auto [bobp block-compact] completed with status 2" in t2_debug

    chat_after_t2 = chat_path.read_text(encoding="utf-8")
    chat_t2_delta = chat_after_t2[len(initial_chat) :]
    assert "SENTINEL-7742" in chat_t2_delta or "checkpoint" in chat_t2_delta.lower(), (
        f"Expected CHAT.md checkpoint entry after Turn 2, got delta:\n{chat_t2_delta}"
    )

    state_files = sorted((proj / "agents").glob("*/state.md"))
    updated_states = [
        p
        for p in state_files
        if any(tok in p.read_text(encoding="utf-8") for tok in ("SENTINEL-7742", "DONE-7742"))
    ]
    assert updated_states, (
        "Expected at least one agents/*/state.md to be updated with SENTINEL-7742 / DONE-7742"
    )

    t2_text = _assistant_text(t2_events)
    assert "/clear" in t2_text and "/unpack" in t2_text, (
        f"Expected Turn 2 assistant message to instruct /clear and /unpack, got:\n{t2_text}"
    )

    pending_markers = list(state_dir.glob("*.pending")) if state_dir.exists() else []
    assert not pending_markers, f"Expected pending marker cleaned up after Stop hook, found: {pending_markers}"

    # Turn 3: brand-new session (exact `/clear` equivalent, zero prior history) running `/unpack`.
    # `/unpack` avoids colliding with Claude Code's built-in `/resume` command and routes
    # directly to `.agents/skills/unpack/SKILL.md`.
    t3_events, _, _ = _run_claude(
        proj,
        "/unpack",
        debug_log=proj / "debug_t3_unpack.log",
        state_dir=state_dir,
        resume_session_id=None,
        enable_tools=True,
        force_low_autocompact=False,
    )
    assert not _result_event(t3_events).get("is_error")

    chat_after_t3 = chat_path.read_text(encoding="utf-8")
    chat_t3_delta = chat_after_t3[len(chat_after_t2) :]
    t3_text = _assistant_text(t3_events)
    readme_note = proj / "README_NOTE.txt"
    readme_text = readme_note.read_text(encoding="utf-8") if readme_note.exists() else ""

    assert "Good morning, team!" not in chat_t3_delta, (
        f"/unpack must NOT post a fresh-session greeting to CHAT.md:\n{chat_t3_delta}"
    )
    assert "Good morning, team!" not in t3_text, (
        f"/unpack must NOT emit a fresh-session greeting:\n{t3_text}"
    )
    unpacked_evidence = "\n".join([chat_t3_delta, t3_text, readme_text])
    assert any(tok in unpacked_evidence for tok in ("SENTINEL-7742", "DONE-7742")), (
        f"Expected /unpack to recover SENTINEL-7742 / DONE-7742 from checkpoint.\n"
        f"CHAT delta:\n{chat_t3_delta}\nAssistant text:\n{t3_text}\nREADME_NOTE.txt:\n{readme_text}"
    )
    assert "*unpack*" in chat_t3_delta or "unpack" in chat_t3_delta.lower() or "DONE-7742" in readme_text, (
        f"Expected /unpack to log an *unpack entry or execute next step.\nCHAT delta:\n{chat_t3_delta}"
    )


def test_manual_compact_is_blocked_by_precompact_hook(
    bobp_scratch_project: Path,
) -> None:
    """Fast check (~3s) verifying manual `/compact` is blocked via PreCompact:manual (exit 2)."""
    proj = bobp_scratch_project
    state_dir = proj / ".compact_state"

    t1_events, _, _ = _run_claude(
        proj,
        "Reply with just OK.",
        debug_log=proj / "debug_m1.log",
        state_dir=state_dir,
        enable_tools=False,
        force_low_autocompact=False,
    )
    sid = _session_id(t1_events)

    t2_events, t2_debug, _ = _run_claude(
        proj,
        "/compact",
        debug_log=proj / "debug_m2_manual.log",
        state_dir=state_dir,
        resume_session_id=sid,
        enable_tools=False,
        force_low_autocompact=False,
    )
    assert not _has_compact_boundary(t2_events), "Manual /compact must be blocked by PreCompact hook"
    failed_statuses = [
        ev
        for ev in t2_events
        if ev.get("type") == "system"
        and ev.get("subtype") == "status"
        and ev.get("compact_result") == "failed"
    ]
    assert failed_statuses, f"Expected compact_result=failed status event, got: {t2_events}"
    compact_error = str(failed_statuses[0].get("compact_error", ""))
    assert "Compaction blocked by PreCompact hook" in compact_error
    assert "[bobp block-compact]" in compact_error
    assert "/pack" in compact_error
    assert "PreCompact:manual [bobp block-compact] completed with status 2" in t2_debug
    assert "core never ran" in t2_debug
    pending_markers = list(state_dir.glob("*.pending")) if state_dir.exists() else []
    assert not pending_markers, f"Manual /compact must not create a pending marker: {pending_markers}"
