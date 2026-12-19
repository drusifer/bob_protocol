"""Independent EVAL-8 acceptance additions; no host candidate execution."""
import copy
import os
from pathlib import Path
import shutil
import socket

import pytest

from bobp.tools import persona_eval_benchmark as b
from bobp.tools import persona_eval_execution as execution
from bobp.tools import persona_eval_workflow as w
from bobp.tools import persona_eval_workspace as workspace

PROMPTFOO = os.environ.get("BOBP_PROMPTFOO")
NODE = os.environ.get("BOBP_NODE")


def prepare(root, matrix=False):
    snapshot = root / "snapshot"
    for name in b.SNAPSHOT_FILES:
        b.safe_write(snapshot / name, ("Independent UAT data " + name).encode())
    definition = {"id": "one", "directory": str(snapshot),
                  "sha256": b.directory_snapshot(snapshot)["sha256"]}
    model = {"id": "first", "provider": "anthropic", "model": "explicit-offline-model"}
    manifest = {"schema_version": 1, "snapshots": [definition], "models": [model]}
    if matrix:
        manifest.update(snapshots=[definition, {**definition, "id": "two"}],
                        models=[model, {**model, "id": "second", "model": "different-model"}], repeats=2)
    return b.prepare(root, manifest, extra_assets=execution.code_assets())


def collect(root, transport=None):
    snapshot = {"files": {name: "Independent " + name for name in b.SNAPSHOT_FILES}}
    return w.collect(root, "run-0001", snapshot,
        {"id": "model", "provider": "anthropic", "model": "explicit-offline-model"},
        b.LIMITS, transport=transport or w.MockTransport(), synthetic=True)


def test_benchmark_uat_network_denied_and_nested_cache_not_counted(tmp_path, monkeypatch):
    def denied(*args, **kwargs):
        pytest.fail("offline workflow attempted a network connection")
    monkeypatch.setattr(socket, "create_connection", denied)
    mock = w.MockTransport()
    def transport(*args):
        response = mock(*args)
        response["usage"]["cache_creation"] = {"ephemeral_5m_input_tokens": 3}
        return response
    record = collect(tmp_path, transport)
    metrics = w.validate_record(record)
    assert metrics["tokens"] == 285
    assert metrics["token_categories"] == dict(zip(w.CATEGORIES, (150, 30, 45, 60)))
    assert metrics["elapsed_seconds"] == record["clock"]["end"] - record["clock"]["start"]
    for category in w.CATEGORIES:
        damaged = copy.deepcopy(record)
        damaged["usage"][0].pop(category)
        assert w.validate_record(damaged)["tokens"] is None
    damaged = copy.deepcopy(record)
    damaged["usage"][0]["semantics"] = "unknown-provider"
    assert w.validate_record(damaged)["tokens"] is None


def test_benchmark_uat_matrix_repeats_and_failed_attempt_preservation(tmp_path):
    experiment = prepare(tmp_path, matrix=True)
    b.safe_write(experiment / "runtime.json", b.canonical({"correctness": execution.correctness.runtime_identity()}))
    fixed = b.read_json(experiment / "experiment.json")
    originals = {}
    for run in fixed["runs"]:
        attempt = experiment / "runs" / run["run_id"] / "iteration-1"
        config = {"experiment": str(experiment), "run_id": run["run_id"],
                  "attempt": "iteration-1", "adapter": "offline", "scenario": "good"}
        b.safe_write(attempt / "assignment.json", b.canonical(config))
        execution.provider_call(config)
        originals[attempt / "evidence.json"] = (attempt / "evidence.json").read_bytes()
    first = workspace.write_benchmark_matrix(experiment)
    assert first["planned_runs"] == first["attempted"] == 8
    assert len(first["cells"]) == 4
    for cell in first["cells"]:
        assert cell["attempted"] == 2 and cell["successful"] == 0
        assert cell["axes"]["tokens"] == {"n": 2, "values": [285, 285],
            "min": 285, "median": 285.0, "max": 285, "variability": "observed range only"}
    assert len({r["cohort"] for r in first["rows"]}) == 2
    config = {"experiment": str(experiment), "run_id": "run-0001",
              "attempt": "iteration-2", "adapter": "offline", "scenario": "bad-json"}
    attempt = experiment / "runs/run-0001/iteration-2"
    b.safe_write(attempt / "assignment.json", b.canonical(config))
    execution.provider_call(config)
    second = workspace.write_benchmark_matrix(experiment)
    assert second["attempted"] == 9 and second["live_rankings"] == {}
    cell = next(c for c in second["cells"] if c["snapshot"] == "one" and c["model"] == "first")
    assert cell["axes"]["tokens"]["n"] == 3
    assert (cell["axes"]["tokens"]["min"], cell["axes"]["tokens"]["median"],
            cell["axes"]["tokens"]["max"]) == (38, 285, 285)
    assert workspace.write_benchmark_matrix(experiment) == second
    assert all(path.read_bytes() == original for path, original in originals.items())
    # Deliberately missing dispatcher artifacts stay failures, never fabricated integration passes.
    assert all(not row["metrics"]["eligible"] for row in second["rows"])


def test_benchmark_uat_actual_deadline_accounting(tmp_path, monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(w.time, "monotonic", lambda: clock[0])
    mock = w.MockTransport()
    def slow_response(*args):
        clock[0] += b.LIMITS["timeout_seconds"] + 1
        return mock(*args)
    record = collect(tmp_path, slow_response)
    assert len(record["invocations"]) == 1
    assert record["invocations"][0]["status"] == "error"
    assert record["events"][-1]["type"] == "error"
    metrics = w.validate_record(record)
    assert metrics["tokens"] == 19 and metrics["elapsed_seconds"] is None
    assert not metrics["workflow_complete"]


@pytest.mark.skipif(not os.environ.get("BOBP_PROMPTFOO"), reason="explicit pinned runtime required")
@pytest.mark.parametrize("scenario", ["truncated", "deadline", "conflict", "crash", "timeout"])
def test_benchmark_uat_actual_remaining_scenarios(tmp_path, monkeypatch, scenario):
    # Repository autouse isolation clears runtime overrides after collection.
    monkeypatch.setenv("BOBP_PROMPTFOO", PROMPTFOO)
    if NODE:
        monkeypatch.setenv("BOBP_NODE", NODE)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)
    experiment = prepare(tmp_path)
    report = execution.run_experiment(tmp_path, experiment, adapter="offline", allow_paid=False, scenario=scenario)
    attempt = experiment / "runs/run-0001/iteration-1"
    assert (attempt / "assertion.json").is_file() and (attempt / "promptfoo.json").is_file()
    row = report["rows"][0]
    assert row["synthetic"] and not row["metrics"]["eligible"] and not report["live_rankings"]
    assert row["metrics"]["tokens"] == (38 if scenario == "truncated" else
        None if scenario in {"deadline", "conflict"} else 285)
    if scenario in {"truncated", "deadline"}:
        assert row["workflow_status"] == "error" and row["metrics"]["elapsed_seconds"] is None
    if os.name == "nt" and scenario in {"crash", "timeout"}:
        assert row["correctness"] == "unsupported"
    assert report == workspace.write_benchmark_matrix(experiment)
    # Preserve actual runtime artifacts independently of pytest's next basetemp cleanup.
    parent = Path(__file__).resolve().parents[1] / "build/eval-uat" / ("EVAL-8-" + scenario)
    b.safe_path(parent, create=True)
    destination = workspace.make_iteration(parent)
    shutil.copytree(experiment, destination / "experiment")
