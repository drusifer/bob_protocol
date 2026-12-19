"""Offline workflow contracts: no candidate execution or network required."""
import copy
import json

import pytest

from bobp.tools import persona_eval_benchmark as b
from bobp.tools import persona_eval_workflow as w


def setup_run(tmp_path):
    snapshot = {"files": {name: "COMPLETE " + name for name in b.SNAPSHOT_FILES}}
    model = {"id": "a", "provider": "anthropic", "model": "explicit-model",
             "overrides": {"neo": {"model": "neo-model"}}}
    return snapshot, model


def collect(tmp_path, scenario="good", **kwargs):
    snapshot, model = setup_run(tmp_path)
    return w.collect(tmp_path, "run-0001", snapshot, model, b.LIMITS,
                     transport=w.MockTransport(scenario), synthetic=True, scenario=scenario, **kwargs)


def test_benchmark_complete_team_and_source_linked_lifecycle(tmp_path):
    record = collect(tmp_path)
    metrics = w.validate_record(record)
    assert {e["persona"] for e in record["invocations"]} == set(b.PERSONAS)
    assert metrics["workflow_complete"]
    assert metrics["tokens"] == 15 * 19
    assert metrics["elapsed_seconds"] >= 0
    assert record["synthetic"] is True
    assert record["invocations"][7]["requested_model"] == "neo-model"
    damaged = copy.deepcopy(record)
    damaged["invocations"][-1]["source_sha256"] = "0" * 64
    assert not w.validate_record(damaged)["workflow_complete"]


@pytest.mark.parametrize("scenario,reason", [("missing-usage", "usage"),
    ("incomplete", "workflow"), ("bad-json", "workflow"),
    ("truncated", "workflow"), ("api-error", "workflow")])
def test_benchmark_failed_attempts_are_retained(tmp_path, scenario, reason):
    record = collect(tmp_path, scenario)
    assert any(reason in r for r in w.validate_record(record)["reasons"])
    assert (tmp_path / "evidence.json").is_file()


def test_benchmark_repair_replays_affected_gates(tmp_path):
    record = collect(tmp_path, "repair")
    assert [i["stage"] for i in record["invocations"]].count("implementation") == 2
    assert w.validate_record(record)["workflow_complete"]
    assert w.validate_record(record)["tokens"] == 20 * 19


def test_benchmark_usage_duplicates_missing_and_aggregate(tmp_path):
    record = collect(tmp_path)
    record["usage"].append(copy.deepcopy(record["usage"][0]))
    assert w.validate_record(record)["tokens"] == 285
    record["usage"].append({**record["usage"][0], "output_tokens": 100})
    assert w.validate_record(record)["tokens"] is None


def test_benchmark_snapshot_and_settings_reach_transport(tmp_path):
    snapshot, model = setup_run(tmp_path)
    mock = w.MockTransport()
    requests = []
    def spy(request, timeout, limit):
        requests.append(request)
        return mock(request, timeout, limit)
    w.collect(tmp_path, "run-0001", snapshot, model, b.LIMITS,
              transport=spy, synthetic=True)
    assert len(requests) == 15
    assert "COMPLETE bobp/templates/agents/neo/PERSONA.md" in requests[7]["system"]
    assert "COMPLETE bobp/templates/agents/skills/swe/SKILL.md.txt" in requests[7]["system"]
    assert requests[7]["model"] == "neo-model"
    assert all("tools" not in r for r in requests)


def test_benchmark_invalid_clock_and_missing_scan(tmp_path):
    record = collect(tmp_path)
    record["clock"]["end"] = -1
    record["sast"] = None
    result = w.validate_record(record)
    assert result["elapsed_seconds"] is None
    assert result["quality"] is None


@pytest.mark.parametrize("mutation", ["persona", "event-order", "pending-child", "source-edit", "parent", "extra-event"])
def test_benchmark_rejects_invalid_lifecycle(tmp_path, mutation):
    record = collect(tmp_path)
    if mutation == "persona":
        record["invocations"][8]["persona"] = "neo"
        for event in record["events"]:
            if event["invocation_id"] == record["invocations"][8]["id"]:
                event["persona"] = "neo"
    elif mutation == "event-order":
        record["events"][0], record["events"][2] = record["events"][2], record["events"][0]
        for event in record["events"]:
            event["timestamp"] = record["clock"]["start"]
    elif mutation == "pending-child":
        record["invocations"].append({**record["invocations"][-1], "id": "extra", "status": "pending"})
    elif mutation == "source-edit":
        record["invocations"][7]["source_sha256"] = "0" * 64
    elif mutation == "parent":
        record["events"][-1]["parent_id"] = "missing"
    else:
        record["events"].append({**record["events"][-1], "event_id": "extra"})
    assert not w.validate_record(record)["workflow_complete"]


@pytest.mark.parametrize("scenario", ["bad-json", "truncated", "api-error"])
def test_benchmark_error_closes_invocation_and_preserves_known_usage(tmp_path, scenario):
    record = collect(tmp_path, scenario)
    last = record["invocations"][-1]
    assert last["status"] == "error"
    assert record["events"][-1]["type"] == "error"
    raw = b.read_json(tmp_path / last["record"])
    assert raw["invocation"] == last
    assert w.validate_record(record)["tokens"] == (None if scenario == "api-error" else 38)


def test_benchmark_malformed_content_is_retained_without_error_text(tmp_path):
    snapshot, model = setup_run(tmp_path)
    def malformed(*args):
        return {"model": "model", "usage": dict(zip(w.CATEGORIES, (1, 2, 3, 4))),
                "stop_reason": "end_turn", "content": ["SECRET-SENTINEL"]}
    record = w.collect(tmp_path, "run-0001", snapshot, model, b.LIMITS,
                       transport=malformed, synthetic=True)
    assert record["status"] == "error"
    assert "SECRET-SENTINEL" not in (tmp_path / "evidence.json").read_text()
    assert w.validate_record(record)["tokens"] == 10


def test_benchmark_aggregate_and_distinct_duplicate_usage(tmp_path):
    record = collect(tmp_path)
    record["usage"].append({"event_id": "parent-usage", "coverage": "aggregate",
                            "covers": [i["id"] for i in record["invocations"]]})
    assert w.validate_record(record)["tokens"] == 285
    record["usage"][-1]["covers"].append("unknown")
    assert w.validate_record(record)["tokens"] is None


def test_benchmark_exhaustion_and_limits(tmp_path):
    record = collect(tmp_path / "exhaustion", "exhausted")
    assert len(record["invocations"]) == 22
    assert record["status"] == "error"
    assert w.validate_record(record)["tokens"] == 22 * 19
    snapshot, model = setup_run(tmp_path)
    record = w.collect(tmp_path / "limited", "run-0001", snapshot, model,
        {**b.LIMITS, "max_calls": 1}, transport=w.MockTransport(), synthetic=True)
    assert len(record["invocations"]) == 1 and record["status"] == "error"


def test_benchmark_schema_and_repair_causality(tmp_path):
    record = collect(tmp_path, "repair")
    record["schema_version"] = True
    assert not w.validate_record(record)["workflow_complete"]
    record["schema_version"] = 1
    for invocation in record["invocations"]:
        invocation["verdict"] = "approve"
    assert not w.validate_record(record)["workflow_complete"]
