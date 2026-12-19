"""EVAL-A1: deterministic reproduction of runtime output-monitor churn."""

from pathlib import Path
import errno
import os
import stat
import subprocess
from types import SimpleNamespace

import pytest

from bobp.tools import persona_eval_execution as execution


def test_a1_review_budget_allows_disappearing_regular_runtime_file(tmp_path, monkeypatch):
    """A removed runtime scratch file consumes no output budget.

    Reproduce the enumeration/stat interleaving without timing, subprocesses,
    candidate execution, or changing any retained attempt.
    """
    runtime = tmp_path / "promptfoo-home"
    runtime.mkdir()
    transient = runtime / "runtime-scratch"
    transient.write_bytes(b"temporary")
    original_iterdir = Path.iterdir

    def enumerated_then_removed(path):
        children = list(original_iterdir(path))
        if path == runtime:
            transient.unlink()
        return iter(children)

    monkeypatch.setattr(Path, "iterdir", enumerated_then_removed)
    assert execution.output_within_budget(tmp_path)


@pytest.mark.parametrize("moment", ["enumerated", "queued"])
def test_a1_budget_disappearing_directory(tmp_path, monkeypatch, moment):
    transient = tmp_path / "scratch"
    transient.mkdir()
    original = Path.iterdir

    def disappearing(path):
        if moment == "queued" and path == transient:
            transient.rmdir()
        children = list(original(path))
        if moment == "enumerated" and path == tmp_path:
            transient.rmdir()
        return iter(children)

    monkeypatch.setattr(Path, "iterdir", disappearing)
    assert execution.output_within_budget(tmp_path)


@pytest.mark.parametrize("operation", ["iterdir", "lstat"])
@pytest.mark.parametrize("error", [PermissionError(errno.EACCES, "SECRET-SENTINEL"),
                                  OSError(errno.EIO, "SECRET-SENTINEL"),
                                  NotADirectoryError(errno.ENOTDIR, "SECRET-SENTINEL")])
def test_a1_budget_real_inspection_errors_propagate(tmp_path, monkeypatch, operation, error):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    original = getattr(Path, operation)

    def denied(path):
        if path == scratch:
            raise error
        return original(path)

    monkeypatch.setattr(Path, operation, denied)
    with pytest.raises(type(error)):
        execution.output_within_budget(tmp_path)


@pytest.mark.parametrize("mode, attributes", [(stat.S_IFLNK, 0), (stat.S_IFDIR, 0x400), (stat.S_IFIFO, 0)])
def test_a1_budget_rejects_unsafe_entry_types(tmp_path, monkeypatch, mode, attributes):
    scratch = tmp_path / "scratch"
    scratch.touch()
    original = Path.lstat

    def unsafe(path):
        if path == scratch:
            return SimpleNamespace(st_mode=mode, st_file_attributes=attributes, st_size=0)
        return original(path)

    monkeypatch.setattr(Path, "lstat", unsafe)
    if mode == stat.S_IFIFO:
        assert not execution.output_within_budget(tmp_path)
    else:
        with pytest.raises(ValueError, match="linked/reparse"):
            execution.output_within_budget(tmp_path)


def test_a1_budget_counts_disappeared_entries(tmp_path, monkeypatch):
    transient = tmp_path / "gone"
    def bounded_iterator(path):
        for _ in range(4097):
            yield transient
        pytest.fail("monitor consumed entries past the file-count budget")
    monkeypatch.setattr(Path, "iterdir", bounded_iterator)
    assert not execution.output_within_budget(tmp_path)


def test_a1_budget_lazy_directory_disappearance(tmp_path, monkeypatch):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    original = Path.iterdir

    def disappearing(path):
        if path == scratch:
            scratch.rmdir()
            raise FileNotFoundError(errno.ENOENT, "transient directory")
        yield from original(path)

    monkeypatch.setattr(Path, "iterdir", disappearing)
    assert execution.output_within_budget(tmp_path)


def test_a1_budget_missing_root_is_failure(tmp_path):
    with pytest.raises(FileNotFoundError):
        execution.output_within_budget(tmp_path / "absent")


@pytest.mark.parametrize("error", [PermissionError(errno.EACCES, "SECRET-SENTINEL"),
                                  subprocess.TimeoutExpired("SECRET-SENTINEL", 1)])
def test_a1_safe_error_fields(error):
    error.winerror = 5
    result = execution.failure_details(error, "monitor")
    assert result["exception_class"] == type(error).__name__
    assert result["stage"] == "monitor" and result["winerror"] == 5
    assert "SECRET-SENTINEL" not in str(result)
    if isinstance(error, OSError):
        assert result["errno"] == errno.EACCES


def test_a1_safe_error_rejects_custom_class_and_nonnumeric_codes():
    custom = type("SECRET-SENTINEL", (OSError,), {}) ("SECRET-SENTINEL")
    custom.errno = "SECRET-SENTINEL"
    custom.winerror = "SECRET-SENTINEL"
    assert execution.failure_details(custom, "launch") == {
        "category": "filesystem", "stage": "launch", "exception_class": "OtherError"}


@pytest.mark.parametrize("case", ["launch", "containment", "monitor", "final_monitor", "cleanup",
                                  "time_limit", "output_limit", "final_output_limit", "completed"])
def test_a1_executor_status_distinguishes_wrapper_and_child(tmp_path, monkeypatch, case):
    directory = tmp_path / "build/attempt"
    directory.mkdir(parents=True)
    outcome = {}
    settings = {"runtime": {"promptfoo": "0.126.0"}, "paid": False, "timeout": 60, "outcome": outcome}
    monkeypatch.setattr(execution, "runtime", lambda: (["trusted-node"], settings["runtime"]))
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=0, stdout=b"0.126.0"))
    process = SimpleNamespace(returncode=100 if case in {"completed", "final_monitor", "final_output_limit", "cleanup"} else None, pid=123)
    process.poll = lambda: process.returncode
    stopped = []

    def stop(child):
        stopped.append(True)
        child.returncode = -9

    def launch(*args, **kwargs):
        if case == "launch":
            raise PermissionError(errno.EACCES, "SECRET-SENTINEL")
        return process

    def budget(path):
        if case in {"monitor", "final_monitor"}:
            raise PermissionError(errno.EACCES, "SECRET-SENTINEL")
        return case not in {"output_limit", "final_output_limit"}

    def containment(child):
        if case == "containment":
            raise PermissionError(errno.EACCES, "SECRET-SENTINEL")
        if case == "cleanup":
            def close():
                raise PermissionError(errno.EACCES, "SECRET-SENTINEL")
            return close
        return None

    monkeypatch.setattr(subprocess, "Popen", launch)
    monkeypatch.setattr(execution, "windows_job", containment)
    monkeypatch.setattr(execution, "_stop", stop)
    if os.name != "nt":
        monkeypatch.setattr(os, "killpg", lambda *args: None)
    monkeypatch.setattr(execution, "output_within_budget", budget)
    if case == "time_limit":
        settings["timeout"] = -1
    if case in {"launch", "containment", "monitor", "final_monitor", "cleanup"}:
        with pytest.raises(PermissionError):
            execution.execute(tmp_path, directory, {}, directory / "report.json", settings)
        assert outcome["failure"]["stage"] == case
        assert outcome["failure"]["errno"] == errno.EACCES
    else:
        result = execution.execute(tmp_path, directory, {}, directory / "report.json", settings)
        assert result == (100 if case == "completed" else 1)
    assert outcome["executor_status"] == ("completed" if case == "completed" else "failed")
    assert outcome["child_returncode"] == (None if case == "launch" else
                                           100 if case in {"completed", "final_monitor", "final_output_limit", "cleanup"} else -9)
    assert bool(stopped) == (case in {"containment", "monitor", "time_limit", "output_limit"})
    assert "SECRET-SENTINEL" not in str(outcome)


def test_a1_immutable_checker_inventory_disappearance_still_fails(tmp_path, monkeypatch):
    checker = execution.correctness
    scratch = tmp_path / "scratch"
    scratch.touch()
    original = os.walk

    def vanished(*args, **kwargs):
        for entry in original(*args, **kwargs):
            scratch.unlink()
            yield entry

    monkeypatch.setattr(os, "walk", vanished)
    with pytest.raises(ValueError, match="unsupported mounted runtime entry"):
        checker._mounted_identity(tmp_path)


def test_a1_immutable_source_disappearance_still_fails(tmp_path, monkeypatch):
    b = execution.b
    for name in b.SNAPSHOT_FILES:
        b.safe_write(tmp_path / name, b"fixture")
    original = b.safe_read

    def vanished(path, *args):
        path.unlink()
        return original(path, *args)

    monkeypatch.setattr(b, "safe_read", vanished)
    with pytest.raises(ValueError, match="cannot read regular file"):
        b.directory_snapshot(tmp_path)
