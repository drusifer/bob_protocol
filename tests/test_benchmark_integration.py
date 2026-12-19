"""Same CLI/Promptfoo execution path, with explicit credential-free fixtures."""
import copy
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from bobp.tools import persona_eval as cli
from bobp.tools import persona_eval_benchmark as b
from bobp.tools import persona_eval_execution as execution
from bobp.tools import persona_eval_workspace as workspace

PROMPTFOO = os.environ.get("BOBP_PROMPTFOO")
NODE = os.environ.get("BOBP_NODE")


def prepared(tmp_path):
    snapshot = tmp_path / "snapshot"
    for name in b.SNAPSHOT_FILES:
        b.safe_write(snapshot / name, ("snapshot content: " + name).encode())
    manifest = {"schema_version": 1, "snapshots": [{"id": "one", "directory": str(snapshot),
        "sha256": b.directory_snapshot(snapshot)["sha256"]}],
        "models": [{"id": "mock", "provider": "anthropic", "model": "explicit-mock-model"}]}
    return b.prepare(tmp_path, manifest, extra_assets=execution.code_assets())


def assigned(tmp_path, scenario="good"):
    experiment = prepared(tmp_path)
    b.safe_write(experiment / "runtime.json", b.canonical({"correctness": execution.correctness.runtime_identity()}))
    directory = experiment / "runs" / "run-0001" / "iteration-1"
    config = {"experiment": str(experiment), "run_id": "run-0001", "attempt": "iteration-1",
              "adapter": "offline", "scenario": scenario}
    b.safe_write(directory / "assignment.json", b.canonical(config))
    return experiment, directory, config


def test_benchmark_assertion_uri_is_relative_and_trusted(tmp_path):
    directory = tmp_path / "attempt"
    directory.mkdir()
    reference = execution.assertion_reference(directory)
    assert reference.startswith("file://")
    relative = reference.removeprefix("file://")
    assert ":" not in relative and "\\" not in relative
    assert (directory / relative).resolve() == (execution.ASSETS / "benchmark_assertion.py").resolve()


@pytest.mark.parametrize("launcher", ["node_modules/.bin/promptfoo.cmd", "node_modules/promptfoo/dist/src/main.js"])
def test_benchmark_runtime_package_layout(tmp_path, launcher):
    package = tmp_path / "node_modules/promptfoo"
    b.safe_write(package / "package.json", b.canonical({"name": "promptfoo"}))
    executable = tmp_path / launcher
    b.safe_write(executable, b"trusted launcher fixture")
    assert execution.promptfoo_package(executable) == package


def test_benchmark_assertion_binds_output_and_source(tmp_path):
    _, directory, config = assigned(tmp_path)
    response = execution.provider_call(config)
    result = execution.assert_result(response["output"], config)
    assert (directory / "assertion.json").exists()
    assert "correctness" in result["reason"] or result["pass"]
    forged = json.loads(response["output"])
    forged["path"] = str(tmp_path / "outside")
    assert not execution.assert_result(json.dumps(forged), config)["pass"]
    record = b.read_json(directory / "evidence.json")
    (directory / record["candidate"]).write_text("changed")
    assert not execution.assert_result(response["output"], config)["pass"]


def test_benchmark_missing_report_is_failed_attempt_and_report_stable(tmp_path):
    experiment, directory, config = assigned(tmp_path)
    execution.provider_call(config)
    first = workspace.write_benchmark_matrix(experiment)
    assert first["attempted"] == 1
    assert first["rows"][0]["status"] == "error"
    assert not first["rows"][0]["metrics"]["eligible"]
    assert first["live_rankings"] == {}
    assert first == workspace.write_benchmark_matrix(experiment)
    assert len(list((experiment / "reports").glob("*.json"))) == 1
    assert first["cells"][0]["axes"]["tokens"]["variability"] == "insufficient samples"


def test_benchmark_replay_rejects_modified_summary(tmp_path):
    experiment, _, config = assigned(tmp_path)
    execution.provider_call(config)
    workspace.write_benchmark_matrix(experiment)
    report_path = next((experiment / "reports").glob("*.json"))
    report_path.write_text("{}")
    with pytest.raises(ValueError, match="summary"):
        workspace.write_benchmark_matrix(experiment)


@pytest.mark.parametrize("flag", ["--target=codex", "--repeat=1", "--baseline=none", "--model=x", "--json"])
def test_benchmark_rejects_irrelevant_legacy_flags(flag):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--benchmark", "demo", flag])
    assert exc.value.code == 2


def test_benchmark_live_preflight_no_spend(tmp_path, monkeypatch):
    experiment = prepared(tmp_path)
    monkeypatch.setattr(execution, "runtime", lambda: ([], {}))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(ValueError, match="allow-paid"):
        execution.run_experiment(tmp_path, experiment, adapter="anthropic", allow_paid=False)
    assert not (experiment / "runs").exists()


@pytest.mark.parametrize("mutation", ["stage", "model", "event", "raw-usage", "invalid-shape"])
def test_benchmark_evidence_rejects_sidecar_disagreement(tmp_path, mutation):
    experiment, directory, config = assigned(tmp_path)
    execution.provider_call(config)
    evidence = b.read_json(directory / "evidence.json")
    if mutation == "stage":
        evidence["invocations"][0]["stage"] = "story"
    elif mutation == "model":
        evidence["invocations"][0]["requested_model"] = "other-model"
    elif mutation == "event":
        evidence["events"][0]["timestamp"] += .01
    elif mutation == "raw-usage":
        raw_path = directory / "calls/call-0001.json"
        raw = b.read_json(raw_path)
        raw["usage"]["input_tokens"] += 1
        raw_path.write_bytes(b.canonical(raw))
    else:
        evidence["invocations"] = [None]
    (directory / "evidence.json").write_bytes(b.canonical(evidence))
    report = workspace.write_benchmark_matrix(experiment)
    assert not report["rows"][0]["metrics"]["eligible"]
    assert report["rows"][0]["metrics"]["tokens"] is None


def test_benchmark_report_cannot_retarget_assignment(tmp_path):
    experiment, directory, config = assigned(tmp_path)
    execution.provider_call(config)
    other = directory.parent / "iteration-2"
    b.safe_write(other / "assignment.json", b.canonical(config))
    report = workspace.write_benchmark_matrix(experiment)
    assert report["attempted"] == 2
    assert report["rows"][1]["metrics"]["tokens"] is None


def test_benchmark_execute_rejects_outside_build_before_runtime(tmp_path, monkeypatch):
    outside = tmp_path / "outside"
    outside.mkdir()
    def forbidden():
        pytest.fail("runtime must not start for an outside path")
    monkeypatch.setattr(execution, "runtime", forbidden)
    with pytest.raises(ValueError, match="build"):
        execution.execute(tmp_path, outside, {}, outside / "report.json", {})


def test_benchmark_controlled_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "SECRET-SENTINEL")
    monkeypatch.setenv("UNRELATED_SECRET", "SECRET-SENTINEL")
    monkeypatch.setenv("HTTP_PROXY", "http://untrusted")
    env = execution.controlled_environment(tmp_path, paid=False)
    assert not any("SECRET-SENTINEL" in value for value in env.values())
    assert "HTTP_PROXY" not in env and "PATH" not in env
    assert Path(env["HOME"]).is_relative_to(tmp_path)
    assert execution.controlled_environment(tmp_path, paid=True)["ANTHROPIC_API_KEY"] == "SECRET-SENTINEL"


def test_benchmark_executor_failure_retained(tmp_path, monkeypatch):
    experiment = prepared(tmp_path)
    monkeypatch.setattr(execution, "runtime", lambda: ([], {"test": "runtime"}))
    def failure(*args, **kwargs):
        raise OSError("SECRET-SENTINEL")
    monkeypatch.setattr(cli, "_execute_promptfoo", failure)
    report = execution.run_experiment(tmp_path, experiment, adapter="offline", allow_paid=False)
    assert report["attempted"] == 1 and not report["rows"][0]["metrics"]["eligible"]
    dispatch = experiment / "runs/run-0001/iteration-1/dispatch.json"
    assert "SECRET-SENTINEL" not in dispatch.read_text()
    assert b.read_json(dispatch)["exit_code"] == 1
    assert b.read_json(dispatch)["child_returncode"] is None
    assert b.read_json(dispatch)["executor_status"] == "failed"
    assert b.read_json(dispatch)["failure"] == {
        "category": "filesystem", "stage": "dispatch", "exception_class": "OSError"}


def test_benchmark_output_budget_is_total(tmp_path):
    (tmp_path / "one").write_bytes(b"1234")
    (tmp_path / "two").write_bytes(b"1234")
    assert execution.output_within_budget(tmp_path, limit=8)
    assert not execution.output_within_budget(tmp_path, limit=7)


@pytest.mark.parametrize("scenario", ["wrong", "duplicate", "missing-usage", "missing-scan",
    "incomplete", "fingerprint-mismatch", "bad-json", "api-error", "repair", "exhausted"])
@pytest.mark.skipif(not PROMPTFOO, reason="explicit pinned Promptfoo runtime required")
def test_benchmark_actual_promptfoo_scenarios(tmp_path, monkeypatch, scenario):
    monkeypatch.setenv("BOBP_PROMPTFOO", PROMPTFOO)
    if NODE:
        monkeypatch.setenv("BOBP_NODE", NODE)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    experiment = prepared(tmp_path)
    report = execution.run_experiment(tmp_path, experiment, adapter="offline", allow_paid=False, scenario=scenario)
    attempt = experiment / "runs/run-0001/iteration-1"
    assert (attempt / "assertion.json").is_file()
    assert (attempt / "promptfoo.json").is_file()
    assert b.read_json(attempt / "evidence.json")["invocations"]
    dispatch = b.read_json(attempt / "dispatch.json")
    assert dispatch["executor_status"] == "completed"
    assert dispatch["child_returncode"] == dispatch["exit_code"]
    assert dispatch["child_returncode"] in {0, 100}
    assert "failure" not in dispatch and "reason" not in dispatch
    if scenario == "missing-scan":
        assert dispatch["child_returncode"] == 100
        assert b.read_json(attempt / "assertion.json")["pass"] is False
    metrics = report["rows"][0]["metrics"]
    assert report["live_rankings"] == {} and report["rows"][0]["synthetic"]
    if scenario in {"missing-usage", "api-error"}:
        assert metrics["tokens"] is None
    elif scenario in {"good", "wrong", "duplicate", "missing-scan", "fingerprint-mismatch"}:
        assert metrics["tokens"] == 285
    elif scenario == "bad-json":
        assert metrics["tokens"] == 38
    elif scenario == "repair":
        assert metrics["tokens"] == 380
    if scenario == "missing-scan":
        assert metrics["quality"] is None
    if scenario == "fingerprint-mismatch":
        assert any("fingerprint mismatch" in reason for reason in metrics["reasons"])
    assert report == workspace.write_benchmark_matrix(experiment)


@pytest.mark.skipif(not os.environ.get("BOBP_PROMPTFOO"), reason="explicit pinned Promptfoo runtime required")
def test_benchmark_actual_promptfoo_offline(tmp_path, monkeypatch):
    monkeypatch.setenv("BOBP_PROMPTFOO", PROMPTFOO)
    if NODE:
        monkeypatch.setenv("BOBP_NODE", NODE)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)
    experiment = prepared(tmp_path)
    report = execution.run_experiment(tmp_path, experiment, adapter="offline", allow_paid=False)
    attempt = experiment / "runs" / "run-0001" / "iteration-1"
    assert (attempt / "promptfoo.json").is_file()
    assert (attempt / "assertion.json").is_file()
    evidence = b.read_json(attempt / "evidence.json")
    assert len(evidence["invocations"]) == 15
    assert report["rows"][0]["metrics"]["tokens"] == 285
    assert report["rows"][0]["synthetic"]
    assert report["live_rankings"] == {}
    if os.name == "nt":
        assert report["rows"][0]["correctness"] == "unsupported"
        assert not report["rows"][0]["metrics"]["eligible"]
