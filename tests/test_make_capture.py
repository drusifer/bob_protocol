"""Wrapper capture regressions; real cleanup is confined to retained build fixtures."""
import io
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

import pytest

from bobp.tools import make


ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("clean_guard", ROOT / "tools/check_windows_clean.py")
_guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_guard)
check_path, digest = _guard.check_path, _guard.digest


@pytest.mark.parametrize("args, cleanup", [
    (["clean"], True), (["distclean"], True),
    (["-n", "clean"], True), (["help", "distclean"], True),
    (["FLAG=1", "clean"], True), (["--", "clean"], True),
    (["-f", "clean", "test"], True),  # deliberately conservative option operand
    (["test"], False), (["clean-cache"], False),
    (["test", "ARGS=clean"], False), (["CLEAN=distclean"], False),
])
def test_make_capture_mode(monkeypatch, tmp_path, capsys, args, cleanup):
    """No cleanup request may open/create build.out, even among other goals."""
    monkeypatch.setattr(make, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(make, "find_make", lambda: "make")
    monkeypatch.setattr(sys, "argv", ["bobp make", *args])
    messages = []
    monkeypatch.setattr(make, "post_chat", lambda message, root: messages.append(message))

    def popen(cmd, **kwargs):
        assert cmd == ["make", *args]
        assert (tmp_path / "build/build.out").exists() is (not cleanup)
        return type("Process", (), {
            "stdout": io.BytesIO(b"ordinary output\n"),
            "stderr": io.BytesIO(b"Error: retained failure\n"),
            "wait": lambda self: None, "returncode": 2,
        })()

    monkeypatch.setattr(make.subprocess, "Popen", popen)
    with pytest.raises(SystemExit) as result:
        make.main()
    assert result.value.code == 2
    output = capsys.readouterr().out
    assert "ordinary output" in output and "Error: retained failure" in output
    assert "FAILED exit=2" in messages[0]
    if cleanup:
        assert not (tmp_path / "build").exists()
        assert "memory only" in output and "memory only" in messages[0]
    else:
        log = (tmp_path / "build/build.out").read_text(encoding="utf-8")
        assert "ordinary output" in log and "Error: retained failure" in log


def test_make_cleanup_bounded_tail_and_live_streams(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(make, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(make, "find_make", lambda: "make")
    monkeypatch.setattr(make, "post_chat", lambda *args: None)
    monkeypatch.setattr(sys, "argv", ["bobp make", "-vvv", "clean"])
    monkeypatch.setattr(make.subprocess, "Popen", lambda *args, **kwargs: type("Process", (), {
        "stdout": io.BytesIO(b"".join(f"line {i}\n".encode() for i in range(100))),
        "stderr": io.BytesIO(b"Error: live stderr\n"),
        "wait": lambda self: None, "returncode": 7,
    })())
    with pytest.raises(SystemExit) as result:
        make.main()
    assert result.value.code == 7
    captured = capsys.readouterr()
    assert "line 0\n" in captured.out and "Error: live stderr" in captured.err
    tail = captured.out.split("=== last 10 lines:")[1].split("=== exit")[0].splitlines()[1:]
    assert len(tail) == make.TAIL_LINES
    assert "line 0" not in tail and "line 99" in tail
    assert not (tmp_path / "build").exists()


@pytest.mark.parametrize("missing", [True, False])
def test_make_cleanup_startup_errors_do_not_create_logs(monkeypatch, tmp_path, capsys, missing):
    monkeypatch.setattr(make, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(make, "find_make", lambda: None if missing else "make")
    monkeypatch.setattr(sys, "argv", ["bobp make", "distclean"])

    def cannot_launch(*args, **kwargs):
        raise OSError("launch denied")

    monkeypatch.setattr(make.subprocess, "Popen", cannot_launch)
    if missing:
        with pytest.raises(SystemExit) as result:
            make.main()
        assert result.value.code == 127
        assert "make" in capsys.readouterr().err
    else:
        with pytest.raises(OSError, match="launch denied"):
            make.main()
    assert not (tmp_path / "build").exists()


@pytest.mark.skipif(os.name != "nt", reason="native Windows cleanup postconditions")
@pytest.mark.parametrize("target, locked", [("clean", False), ("distclean", False), ("clean", True)])
def test_make_actual_disposable_cleanup(target, locked):
    """Use the real Makefile and CLI, external interpreter, guarded absolute targets."""
    run = check_path(ROOT / "build" / ("make-capture-" + uuid.uuid4().hex))
    run.mkdir()
    work = run / "fixture"
    work.mkdir()
    (work / "agents").mkdir()
    (work / "Makefile").write_bytes((ROOT / "Makefile").read_bytes())
    targets = [work / name for name in ("dist", "build", "sample.egg-info", ".venv")]
    for path in targets:
        path.mkdir()
        (path / "sentinel.txt").write_text("retained if cleanup fails\n", encoding="utf-8")
    protected = [ROOT / ".venv/Scripts/python.exe"]
    for folder in ("eval-conformance", "eval-briefs", "eval-linux", "eval-c-entry"):
        protected.extend(p for p in (ROOT / "build" / folder).rglob("*") if p.is_file())
    before = {str(p): digest(p) for p in protected}
    (run / "preservation-before.json").write_text(json.dumps(before), encoding="utf-8")
    assert not Path(sys.executable).resolve().is_relative_to(work)
    check_path(work)
    for path in targets:
        check_path(path)
    env = dict(os.environ, PYTHONPATH=str(ROOT), PYTHONDONTWRITEBYTECODE="1", BOBP_NO_VERSION_CHECK="1")
    handle = (work / "build/sentinel.txt").open("r") if locked else None
    try:
        result = subprocess.run(
            [sys.executable, "-m", "bobp.cli", "make", "-vvv", target],
            cwd=work, env=env, capture_output=True, text=True, timeout=30,
        )
    finally:
        if handle:
            handle.close()
    (run / "stdout.out").write_text(result.stdout, encoding="utf-8")
    (run / "stderr.out").write_text(result.stderr, encoding="utf-8")
    after = {str(p): digest(p) for p in protected}
    (run / "preservation-after.json").write_text(json.dumps(after), encoding="utf-8")
    assert before == after
    assert not (work / "build/build.out").exists()
    assert "memory only" in result.stdout
    if locked:
        assert result.returncode == 2
        assert "Error" in result.stderr or "Failed" in result.stdout
        assert not targets[0].exists()
        assert all((p / "sentinel.txt").exists() for p in targets[1:])
        assert "FAILED exit=2" in (work / "agents/CHAT.md").read_text(encoding="utf-8")
    else:
        assert result.returncode == 0, result.stdout + result.stderr
        assert all(not p.exists() for p in targets)
        assert "Build PASSED" in (work / "agents/CHAT.md").read_text(encoding="utf-8")
