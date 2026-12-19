"""SEC-025: checker provenance must change independently of collector Python."""
from copy import deepcopy

import pytest

from bobp.tools import persona_eval_correctness as c


@pytest.mark.parametrize("field", ["python", "bubblewrap", "mounts", "config"])
def test_benchmark_checker_drift_rejected_before_candidate(tmp_path, monkeypatch, field):
    frozen = {"status": "available", "python": "old", "bubblewrap": "old",
              "mounts": "old", "config": "old"}
    changed = deepcopy(frozen)
    changed[field] = "new"
    monkeypatch.setattr(c, "runtime_identity", lambda: changed)
    monkeypatch.setattr(c, "_bounded_process", lambda *a, **k: pytest.fail("executed after drift"))
    candidate = tmp_path / "solution.py"
    candidate.write_text("def merge_intervals(x): return x")
    with pytest.raises(ValueError, match="runtime fingerprint mismatch"):
        c.check_candidate(candidate, scratch=tmp_path, expected_runtime=frozen)


def test_benchmark_unsupported_runtime_has_null_execution_identities(monkeypatch):
    monkeypatch.setattr(c.sys, "platform", "win32")
    monkeypatch.setattr(c.subprocess, "run", lambda *a, **k: pytest.fail("Windows execution"))
    result = c.runtime_identity()
    assert result["status"] == "unsupported"
    assert all(result[k] is None for k in ("python", "bubblewrap", "mounts", "config"))


def test_benchmark_mounted_runtime_content_drift(tmp_path):
    library = tmp_path / "library.so"
    library.write_bytes(b"first")
    before = c._mounted_identity(tmp_path)
    library.write_bytes(b"other")
    assert c._mounted_identity(tmp_path)["sha256"] != before["sha256"]


def test_benchmark_missing_executed_identity_rejected(tmp_path):
    from test_benchmark_integration import assigned
    from bobp.tools import persona_eval_execution as e
    from bobp.tools import persona_eval_benchmark as b
    _, directory, config = assigned(tmp_path)
    e.provider_call(config)
    record = b.read_json(directory / "evidence.json")
    record["correctness"].pop("runtime")
    record["correctness"]["status"] = "pass"
    checks_path = (directory / record["candidate"]).parent / "checks.json"
    checks = b.read_json(checks_path)
    checks["correctness"] = record["correctness"]
    checks_path.write_bytes(b.canonical(checks))
    (directory / "evidence.json").write_bytes(b.canonical(record))
    _, metrics = e.inspect_evidence(config)
    assert "correctness runtime identity missing/mismatched" in metrics["reasons"]


def test_benchmark_provider_drift_prevents_transport(tmp_path, monkeypatch):
    from test_benchmark_integration import assigned
    from bobp.tools import persona_eval_execution as e
    _, _, config = assigned(tmp_path)
    monkeypatch.setattr(c, "runtime_identity", lambda: {"status": "changed"})
    monkeypatch.setattr(e.workflow, "collect", lambda *a, **k: pytest.fail("provider spent after drift"))
    with pytest.raises(ValueError, match="runtime fingerprint mismatch"):
        e.provider_call(config)
