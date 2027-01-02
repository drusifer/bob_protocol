"""Wrapper capture, per-persona log, safe-I/O, and inspect-mode regressions."""
from contextlib import contextmanager
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import signal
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


@contextmanager
def _alarm(seconds: int):
    if not hasattr(signal, "SIGALRM"):
        yield
        return

    def _timeout(_signum, _frame):
        raise TimeoutError(f"operation exceeded {seconds}s")

    old = signal.signal(signal.SIGALRM, _timeout)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)


def _fake_proc(stdout: bytes = b"ordinary output\n", stderr: bytes = b"Error: retained failure\n", rc: int = 2):
    return type("Process", (), {
        "stdout": io.BytesIO(stdout),
        "stderr": io.BytesIO(stderr),
        "wait": lambda self: None,
        "returncode": rc,
    })()


@pytest.mark.parametrize("args, cleanup", [
    (["clean"], True), (["distclean"], True),
    (["-n", "clean"], True), (["help", "distclean"], True),
    (["FLAG=1", "clean"], True), (["--", "clean"], True),
    (["-f", "clean", "test"], True),  # deliberately conservative option operand
    (["test"], False), (["clean-cache"], False),
    (["test", "ARGS=clean"], False), (["CLEAN=distclean"], False),
])
def test_make_capture_mode(monkeypatch, tmp_path, capsys, args, cleanup):
    """No cleanup request may open/create build.out, and bobp make never touches CHAT.md."""
    agents = tmp_path / "agents"
    agents.mkdir()
    chat_md = agents / "CHAT.md"
    chat_md.write_text("# Original Chat\n", encoding="utf-8")
    monkeypatch.setattr(make, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(make, "find_make", lambda: "make")
    monkeypatch.setattr(sys, "argv", ["bobp make", *args])

    def popen(cmd, **kwargs):
        assert cmd == ["make", *args]
        assert (tmp_path / "build/build.out").exists() is (not cleanup)
        return _fake_proc()

    monkeypatch.setattr(make.subprocess, "Popen", popen)
    with pytest.raises(SystemExit) as result:
        make.main()
    assert result.value.code == 2
    output = capsys.readouterr().out
    assert "ordinary output" in output and "Error: retained failure" in output
    assert chat_md.read_text(encoding="utf-8") == "# Original Chat\n"
    assert not (agents / "CHAT.diagram.md").exists()
    assert not hasattr(make, "post_chat")
    assert not hasattr(make, "build_chat_message")
    if cleanup:
        assert not (tmp_path / "build").exists()
        assert "memory only" in output
    else:
        log = (tmp_path / "build/build.out").read_text(encoding="utf-8")
        assert "ordinary output" in log and "Error: retained failure" in log


def test_make_cleanup_bounded_tail_and_live_streams(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(make, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(make, "find_make", lambda: "make")
    monkeypatch.setattr(sys, "argv", ["bobp make", "-vvv", "clean"])
    monkeypatch.setattr(
        make.subprocess,
        "Popen",
        lambda *args, **kwargs: _fake_proc(
            stdout=b"".join(f"line {i}\n".encode() for i in range(100)),
            stderr=b"Error: live stderr\n",
            rc=7,
        ),
    )
    with pytest.raises(SystemExit) as result:
        make.main()
    assert result.value.code == 7
    captured = capsys.readouterr()
    assert "line 0\n" in captured.out and "Error: live stderr" in captured.err
    tail = captured.out.split("=== last 10 lines:")[1].split("=== exit")[0].splitlines()[1:]
    assert len(tail) == make.TAIL_LINES
    assert "line 0" not in tail and "line 99" in tail
    assert not (tmp_path / "build").exists()


def test_persona_isolation_and_clean_preserves_persona_log(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(make, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(make, "find_make", lambda: "make")

    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "Neo", "test"])
    monkeypatch.setattr(make.subprocess, "Popen", lambda cmd, **kw: _fake_proc(b"neo-build-marker\n", b"", 0))
    with pytest.raises(SystemExit) as r1:
        make.main()
    assert r1.value.code == 0

    monkeypatch.setattr(sys, "argv", ["bobp make", "--persona=Trin", "test"])
    monkeypatch.setattr(make.subprocess, "Popen", lambda cmd, **kw: _fake_proc(b"trin-build-marker\n", b"", 0))
    with pytest.raises(SystemExit) as r2:
        make.main()
    assert r2.value.code == 0

    neo_log = tmp_path / "agents/neo/build.out"
    trin_log = tmp_path / "agents/trin/build.out"
    assert "neo-build-marker" in neo_log.read_text(encoding="utf-8")
    assert "trin-build-marker" not in neo_log.read_text(encoding="utf-8")
    assert "trin-build-marker" in trin_log.read_text(encoding="utf-8")
    assert not (tmp_path / "build").exists()
    assert not (tmp_path / "agents/CHAT.md").exists()

    # Memory-only clean must leave existing persona log untouched.
    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "neo", "clean"])
    monkeypatch.setattr(make.subprocess, "Popen", lambda cmd, **kw: _fake_proc(b"cleaning\n", b"", 0))
    with pytest.raises(SystemExit) as r3:
        make.main()
    assert r3.value.code == 0
    assert "neo-build-marker" in neo_log.read_text(encoding="utf-8")
    assert "cleaning" not in neo_log.read_text(encoding="utf-8")
    assert not (tmp_path / "build").exists()


@pytest.mark.parametrize("bad_persona", [
    "", "../evil", "neo/sub", "neo\\sub", ".hidden", "1bad", "con", "AUX", "com1", "lpt9", "bad name", "a" * 65,
])
def test_invalid_persona_exits_2(monkeypatch, tmp_path, capsys, bad_persona):
    monkeypatch.setattr(make, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["bobp make", "--persona", bad_persona, "test"])
    with pytest.raises(SystemExit) as res:
        make.main()
    assert res.value.code == 2
    assert "Invalid persona" in capsys.readouterr().err


@pytest.mark.parametrize("argv", [
    ["--tail", "test"],
    ["--grep", "err", "test"],
    ["-v", "--tail"],
    ["-vv", "--grep", "err"],
    ["-i"],
    ["-F"],
    ["-C", "2"],
    ["--max-matches", "10"],
    ["--tail", "0"],
    ["--tail", "-5"],
    ["--tail", "501"],
    ["--context", "11"],
    ["--max-matches", "0"],
    ["--max-matches", "201"],
    ["--grep", ""],
    [],
])
def test_invalid_flag_combinations_exit_2(monkeypatch, tmp_path, capsys, argv):
    monkeypatch.setattr(make, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["bobp make", *argv])
    with pytest.raises(SystemExit) as res:
        make.main()
    assert res.value.code == 2


def test_help_and_make_help_target(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sys, "argv", ["bobp make", "--help"])
    with pytest.raises(SystemExit) as r_help:
        make.main()
    assert r_help.value.code == 0
    help_out = capsys.readouterr().out
    assert "usage:" in help_out and "Exit codes:" in help_out and "--persona" in help_out and "--grep" in help_out

    monkeypatch.setattr(make, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(make, "find_make", lambda: "make")
    monkeypatch.setattr(sys, "argv", ["bobp make", "help"])
    monkeypatch.setattr(make.subprocess, "Popen", lambda cmd, **kw: _fake_proc(b"Targets: test\n", b"", 0))
    with pytest.raises(SystemExit) as r_mk:
        make.main()
    assert r_mk.value.code == 0
    assert "Targets: test" in capsys.readouterr().out


def test_inspect_tail_and_grep_features_and_bounds(monkeypatch, tmp_path, capsys):
    neo_dir = tmp_path / "agents/neo"
    neo_dir.mkdir(parents=True)
    log_path = neo_dir / "build.out"
    content = "\n".join([
        "alpha ok",
        "\x1b[31mERROR: first failure\x1b[0m\x00\ttabbed",
        "context after 1",
        "middle ok",
        "literal a+b match",
        "ERROR: second failure",
        "ERROR: third failure",
    ]) + "\n"
    log_path.write_text(content, encoding="utf-8")
    monkeypatch.setattr(make, "find_project_root", lambda: tmp_path)

    # --tail N
    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "neo", "--tail", "3"])
    with pytest.raises(SystemExit) as r_tail:
        make.main()
    assert r_tail.value.code == 0
    tail_out = capsys.readouterr().out
    assert "literal a+b match" in tail_out and "third failure" in tail_out and "alpha ok" not in tail_out

    # --grep -i -C 1 (ANSI + control char stripped, tab preserved)
    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "neo", "--grep", "error:", "-i", "-C", "1"])
    with pytest.raises(SystemExit) as r_grep:
        make.main()
    assert r_grep.value.code == 0
    grep_out = capsys.readouterr().out
    assert "1- alpha ok" in grep_out
    assert "2: ERROR: first failure\ttabbed" in grep_out
    assert "\x1b" not in grep_out and "\x00" not in grep_out
    assert "3- context after 1" in grep_out

    # --grep -F literal substring
    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "neo", "--grep", "a+b", "-F"])
    with pytest.raises(SystemExit) as r_fix:
        make.main()
    assert r_fix.value.code == 0
    assert "5: literal a+b match" in capsys.readouterr().out

    # --grep --tail N returns last N matches
    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "neo", "--grep", "ERROR:", "--tail", "2"])
    with pytest.raises(SystemExit) as r_gt:
        make.main()
    assert r_gt.value.code == 0
    gt_out = capsys.readouterr().out
    assert "first failure" not in gt_out and "second failure" in gt_out and "third failure" in gt_out

    # --max-matches caps shown matches
    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "neo", "--grep", "ERROR:", "--max-matches", "1"])
    with pytest.raises(SystemExit) as r_mm:
        make.main()
    assert r_mm.value.code == 0
    mm_out = capsys.readouterr().out
    assert "first failure" in mm_out and "omitted" in mm_out and "second failure" not in mm_out

    # 0 matches exits 0
    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "neo", "--grep", "NO_SUCH_TOKEN"])
    with pytest.raises(SystemExit) as r_zero:
        make.main()
    assert r_zero.value.code == 0
    assert "0 matches" in capsys.readouterr().out

    # Missing log exits 1
    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "oracle", "--tail", "5"])
    with pytest.raises(SystemExit) as r_miss:
        make.main()
    assert r_miss.value.code == 1


@pytest.mark.parametrize("bad_pattern", [
    "(a+)+$",
    "(a*)*",
    "([a-z]+)?c",
    "a+b+",
    "a+(?:b+|c+)a+",
    "(.*)(.*)",
    "(a|aa)+$",
    "(a|ab)*!",
    "(?:foo|foobar){2,10}",
    "((a|aa)?)+",
    r"(foo)\1",
    "[unclosed",
    "x" * (make.MAX_PATTERN_LEN + 1),
])
def test_grep_rejects_redos_and_invalid_patterns_exit_2(monkeypatch, tmp_path, capsys, bad_pattern):
    monkeypatch.setattr(make, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "neo", "--grep", bad_pattern])
    with pytest.raises(SystemExit) as res:
        make.main()
    assert res.value.code == 2
    assert "Error:" in capsys.readouterr().err


@pytest.mark.parametrize("safe_pattern, expected_hit", [
    ("error|fail", "first failure"),
    ("(foo|bar)?", "bar line"),
])
def test_grep_allows_top_level_and_single_optional_alternation(monkeypatch, tmp_path, capsys, safe_pattern, expected_hit):
    neo_dir = tmp_path / "agents/neo"
    neo_dir.mkdir(parents=True)
    (neo_dir / "build.out").write_text("first failure\nbar line\n", encoding="utf-8")
    monkeypatch.setattr(make, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "neo", "--grep", safe_pattern])
    with _alarm(2):
        with pytest.raises(SystemExit) as res:
            make.main()
    assert res.value.code == 0
    assert expected_hit in capsys.readouterr().out


def test_run_summary_tail_sanitizes_ansi_and_controls_preserving_tab(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(make, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(make, "find_make", lambda: "make")
    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "neo", "test"])
    monkeypatch.setattr(
        make.subprocess,
        "Popen",
        lambda *args, **kwargs: _fake_proc(
            stdout=b"\x1b[31mred\x1b[0m\x00\x07\tok\n",
            stderr=b"",
            rc=0,
        ),
    )
    with pytest.raises(SystemExit) as res:
        make.main()
    assert res.value.code == 0
    out = capsys.readouterr().out
    assert "red\tok" in out
    assert "\x1b" not in out
    assert "\x00" not in out
    assert "\x07" not in out


def test_grep_50k_line_and_output_cap(monkeypatch, tmp_path, capsys):
    neo_dir = tmp_path / "agents/neo"
    neo_dir.mkdir(parents=True)
    log_path = neo_dir / "build.out"
    # Single 50k-char line + many matching lines exceeding MAX_OUTPUT_CHARS.
    giant = "HIT " + ("A" * 50_000) + "\n"
    log_path.write_text(giant + ("HIT row\n" * 20), encoding="utf-8")
    monkeypatch.setattr(make, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "neo", "--grep", "HIT"])
    with _alarm(3):
        with pytest.raises(SystemExit) as res:
            make.main()
    assert res.value.code == 0
    out = capsys.readouterr().out
    assert "output truncated at 32768 chars" in out
    assert len(out) <= make.MAX_OUTPUT_CHARS + 128


@pytest.mark.skipif(os.name == "nt", reason="POSIX symlinks and FIFOs")
def test_safe_io_rejects_symlink_and_fifo_write_and_read(monkeypatch, tmp_path, capsys):
    victim = tmp_path / "victim.txt"
    victim.write_text("KEEP ME\n", encoding="utf-8")
    neo_dir = tmp_path / "agents/neo"
    neo_dir.mkdir(parents=True)
    log_path = neo_dir / "build.out"
    log_path.symlink_to(victim)

    monkeypatch.setattr(make, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(make, "find_make", lambda: "make")
    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "neo", "test"])
    with _alarm(2):
        with pytest.raises(SystemExit) as rw_sym:
            make.main()
    assert rw_sym.value.code == 1
    assert victim.read_text(encoding="utf-8") == "KEEP ME\n"

    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "neo", "--tail", "5"])
    with _alarm(2):
        with pytest.raises(SystemExit) as rr_sym:
            make.main()
    assert rr_sym.value.code == 1

    # FIFO write & read must fail closed immediately without blocking.
    log_path.unlink()
    os.mkfifo(log_path)
    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "neo", "test"])
    with _alarm(2):
        with pytest.raises(SystemExit) as rw_fifo:
            make.main()
    assert rw_fifo.value.code == 1

    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "neo", "--tail", "5"])
    with _alarm(2):
        with pytest.raises(SystemExit) as rr_fifo:
            make.main()
    assert rr_fifo.value.code == 1
    with _alarm(2):
        assert make.tail(log_path, 5) == []

    # Symlinked persona directory must fail closed too.
    outside = tmp_path / "outside"
    outside.mkdir()
    (tmp_path / "agents/evil").symlink_to(outside)
    monkeypatch.setattr(sys, "argv", ["bobp make", "-p", "evil", "test"])
    with pytest.raises(SystemExit) as rd_sym:
        make.main()
    assert rd_sym.value.code == 1
    assert list(outside.iterdir()) == []


@pytest.mark.skipif(not shutil.which("git"), reason="git required")
def test_gitignore_and_root_ignore_for_persona_build_out():
    chk = subprocess.run(
        ["git", "check-ignore", "-v", "agents/neo/build.out"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert chk.returncode == 0, chk.stdout + chk.stderr
    assert "agents/*/build.out" in chk.stdout

    rg = shutil.which("rg")
    if rg:
        probe = ROOT / "agents/_make1_rg_probe/build.out"
        probe.parent.mkdir(parents=True, exist_ok=True)
        token = f"MAKE1_RG_PROBE_{uuid.uuid4().hex}"
        probe.write_text(f"{token}\n", encoding="utf-8")
        try:
            res = subprocess.run([rg, token, "agents"], cwd=ROOT, capture_output=True, text=True, check=False)
            assert res.returncode == 0, f"rg did not find {probe}: stdout={res.stdout!r} stderr={res.stderr!r}"
            assert token in res.stdout
        finally:
            probe.unlink(missing_ok=True)
            probe.parent.rmdir()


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
    assert not (work / "agents/CHAT.md").exists()
    assert "memory only" in result.stdout
    if locked:
        assert result.returncode == 2
        assert "Error" in result.stderr or "Failed" in result.stdout
        assert not targets[0].exists()
        assert all((p / "sentinel.txt").exists() for p in targets[1:])
    else:
        assert result.returncode == 0, result.stdout + result.stderr
        assert all(not p.exists() for p in targets)
