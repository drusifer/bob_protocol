"""Independent SEC-025 fail-closed regressions; no external calls/candidates."""
import pytest

from bobp.tools import persona_eval_benchmark as b
from bobp.tools import persona_eval_correctness as c
from bobp.tools import persona_eval_execution as e


def unavailable_identity():
    return {"status": "unsupported", "adapter": c.VERSION, "python": None,
            "bubblewrap": None, "mounts": None, "config": None,
            "reason": "mounted runtime byte limit"}


def test_sec025_live_run_rejects_unavailable_identity_before_dispatch(tmp_path, monkeypatch):
    from test_benchmark_integration import prepared
    experiment = prepared(tmp_path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")
    monkeypatch.setattr(e, "runtime", lambda: ([], {"correctness": unavailable_identity()}))
    monkeypatch.setattr(c, "preflight", lambda *_: {"status": "available"})
    from bobp.tools import persona_eval
    monkeypatch.setattr(persona_eval, "_execute_promptfoo",
                        lambda *a, **k: pytest.fail("dispatched with unavailable checker identity"))
    with pytest.raises(ValueError):
        e.run_experiment(tmp_path, experiment, adapter="anthropic", allow_paid=True)


def test_sec025_live_provider_rejects_unavailable_identity_before_collect(tmp_path, monkeypatch):
    from test_benchmark_integration import assigned
    identity = unavailable_identity()
    monkeypatch.setattr(c, "runtime_identity", lambda: identity)
    _, directory, config = assigned(tmp_path)
    config["adapter"] = "anthropic"
    (directory / "assignment.json").write_bytes(b.canonical(config))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")
    monkeypatch.setattr(c, "preflight", lambda *_: {"status": "available"})
    monkeypatch.setattr(e.workflow, "collect",
                        lambda *a, **k: pytest.fail("collection reached with unavailable checker identity"))
    with pytest.raises(ValueError):
        e.provider_call(config)


def test_sec025_mounted_inventory_rejects_unreadable_directory(tmp_path, monkeypatch):
    def denied_scandir(path):
        raise PermissionError("unreadable mounted runtime directory")

    with monkeypatch.context() as patch:
        patch.setattr(c.os, "scandir", denied_scandir)
        with pytest.raises(OSError):
            c._mounted_identity(tmp_path)
