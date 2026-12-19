"""Live authorization boundaries tested without network or candidate execution."""
from copy import deepcopy
from types import SimpleNamespace

import pytest

from bobp.tools import persona_eval_benchmark as b
from bobp.tools import persona_eval_correctness as c
from bobp.tools import persona_eval_execution as e
from bobp.tools import persona_eval_workflow as w


def available():
    executable = {"path": "/tool", "sha256": "a" * 64, "version": "1"}
    return {"status": "available", "adapter": c.VERSION,
            "python": executable.copy(), "bubblewrap": executable.copy(),
            "mounts": [{"path": "/lib", "resolved": "/lib", "sha256": "b" * 64, "entries": 1}],
            "config": ["/tool", "--unshare-all"]}


@pytest.mark.parametrize("field", ["status", "adapter", "python", "bubblewrap", "mounts", "config"])
def test_benchmark_sec025_live_rejects_incomplete_matching_identity(tmp_path, monkeypatch, field):
    identity = available()
    identity[field] = None
    monkeypatch.setattr(c, "runtime_identity", lambda: identity)
    monkeypatch.setattr(c, "preflight", lambda *_: {"status": "available"})
    with pytest.raises(ValueError, match="complete available"):
        c.verify_live_runtime(identity, tmp_path)


@pytest.mark.parametrize("identity", [None, {"status": "unsupported"}, {"status": "available"}])
def test_benchmark_sec025_direct_collector_blocks_missing_identity(tmp_path, monkeypatch, identity):
    from test_benchmark_workflow import setup_run
    snapshot, model = setup_run(tmp_path)
    monkeypatch.setattr(c, "runtime_identity", lambda: identity)
    monkeypatch.setattr(c, "preflight", lambda *_: {"status": "available"})
    with pytest.raises(ValueError, match="complete available"):
        w.collect(tmp_path, "run-0001", snapshot, model, b.LIMITS,
                  transport=lambda *args: pytest.fail("transport called"),
                  synthetic=False, checker_runtime=identity)


@pytest.mark.parametrize("failure", ["identity", "namespace"])
def test_benchmark_sec025_rechecks_before_each_transport(tmp_path, monkeypatch, failure):
    from test_benchmark_workflow import setup_run
    snapshot, model = setup_run(tmp_path)
    frozen = available()
    current = deepcopy(frozen)
    calls = []
    monkeypatch.setattr(c, "runtime_identity", lambda: current)
    monkeypatch.setattr(c, "preflight", lambda *_: {
        "status": "unsupported" if calls and failure == "namespace" else "available"})
    mock = w.MockTransport()

    def transport(*args):
        calls.append(True)
        if failure == "identity":
            current["python"]["version"] = "2"
        return mock(*args)

    record = w.collect(tmp_path, "run-0001", snapshot, model, b.LIMITS,
                       transport=transport, synthetic=False, checker_runtime=frozen)
    assert len(calls) == 1
    assert record["status"] == "error"
    assert record["invocations"][-1]["status"] == "error"


def test_benchmark_sec025_executor_rejects_unavailable_identity(tmp_path, monkeypatch):
    directory = tmp_path / "build" / "attempt"
    directory.mkdir(parents=True)
    identity = {"correctness": {"status": "unsupported"}}
    monkeypatch.setattr(e, "runtime", lambda: ([], identity))
    monkeypatch.setattr(e, "controlled_environment", lambda *a, **k: pytest.fail("paid dispatch"))
    with pytest.raises(ValueError, match="complete available"):
        e.execute(tmp_path, directory, {}, directory / "output.json",
                  {"runtime": identity, "paid": True})


def test_benchmark_sec025_partial_inventory_is_discarded(tmp_path, monkeypatch):
    tool = tmp_path / "tool"
    tool.write_bytes(b"trusted tool")
    good = tmp_path / "good"
    good.mkdir()
    (good / "library").write_bytes(b"library")
    denied = tmp_path / "denied"
    denied.mkdir()
    real_scandir = c.os.scandir

    def scandir(path):
        if str(path) == str(denied):
            raise PermissionError("denied mount traversal")
        return real_scandir(path)

    monkeypatch.setattr(c, "_runtime", lambda: (
        [str(tool), "--ro-bind", str(good), "/good", "--ro-bind", str(denied), "/denied"], str(tool)))
    monkeypatch.setattr(c.subprocess, "run", lambda *a, **k: SimpleNamespace(stdout=b"v1", stderr=b""))
    monkeypatch.setattr(c.os, "scandir", scandir)
    identity = c.runtime_identity()
    assert identity["status"] == "unsupported"
    assert "denied mount traversal" in identity["reason"]
    assert all(identity[key] is None for key in ("python", "bubblewrap", "mounts", "config"))
