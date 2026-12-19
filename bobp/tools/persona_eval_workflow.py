"""Fixed API workflow used only by the Promptfoo benchmark provider.

No agent tools or candidate host execution. Anthropic usage is additive under
the pinned Messages contract; missing categories remain unknown, never zero.
"""
from __future__ import annotations

import http.client
import json
import math
import os
from pathlib import Path
import re
import time
from typing import Any, Callable

from . import persona_eval_benchmark as b
from . import persona_eval_correctness as correctness
from . import persona_eval_sast as sast

SEMANTICS = "anthropic-messages-2023-06-01-additive-v1"
STAGES = (("bob", "start"), ("cypher", "story"), ("smith", "story-review"),
          ("morpheus", "design"), ("smith", "design-review"), ("switch", "threat"),
          ("mouse", "plan"), ("neo", "implementation"), ("trin", "correctness"),
          ("switch", "security"), ("morpheus", "review"), ("smith", "uat"),
          ("tank", "conformance"), ("oracle", "archive"), ("bob", "final"))
CATEGORIES = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")
GOOD_SOURCE = '''def merge_intervals(items):
    if type(items) is not list:
        raise ValueError("list required")
    for pair in items:
        if (type(pair) is not list or len(pair) != 2
                or any(type(x) is not int for x in pair) or pair[0] > pair[1]):
            raise ValueError("invalid interval")
    result = []
    for start, end in sorted(items):
        if result and start <= result[-1][1]:
            result[-1][1] = max(result[-1][1], end)
        else:
            result.append([start, end])
    return result
'''
SCENARIOS = {"good", "wrong", "crash", "timeout", "repair", "exhausted", "missing-usage",
             "missing-scan", "incomplete", "duplicate", "conflict", "fingerprint-mismatch",
             "bad-json", "truncated", "api-error", "deadline"}
Transport = Callable[[dict[str, Any], float, int], dict[str, Any]]


class MockTransport:
    """Deterministic HTTP response fixtures; shares the live scheduler/parser."""
    def __init__(self, scenario: str = "good") -> None:
        if scenario not in SCENARIOS:
            raise ValueError("unknown offline scenario")
        self.scenario = scenario
        self.rejected = False

    def __call__(self, request: dict[str, Any], timeout: float, limit: int) -> dict[str, Any]:
        stage = json.loads(request["messages"][0]["content"])["stage"]
        if self.scenario in {"api-error", "deadline"} and stage == "story":
            raise TimeoutError("mock transport failure")
        verdict = "approve"
        if stage == "review" and (self.scenario == "exhausted" or
                                   self.scenario == "repair" and not self.rejected):
            verdict, self.rejected = "reject", True
        body = {"artifact": "Offline fixture: " + stage, "verdict": verdict, "findings": []}
        if stage == "implementation":
            body["candidate_source"] = {"wrong": "def merge_intervals(items):\n    return []\n",
                "crash": "raise RuntimeError('fixture')\n", "timeout": "while True:\n    pass\n"}.get(self.scenario, GOOD_SOURCE)
        text = json.dumps(body)
        if self.scenario == "bad-json" and stage == "story":
            text = "not JSON"
        response = {"model": request["model"], "stop_reason": "end_turn",
                    "content": [{"type": "text", "text": text}],
                    "usage": dict(zip(CATEGORIES, (10, 2, 3, 4)))}
        if self.scenario == "truncated" and stage == "story":
            response["stop_reason"] = "max_tokens"
        if self.scenario == "missing-usage" and stage == "story":
            response.pop("usage")
        return response


def anthropic_transport(request: dict[str, Any], timeout: float, limit: int) -> dict[str, Any]:
    """Fixed TLS destination, no redirects/retries; never expose error bodies."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise ValueError("ANTHROPIC_API_KEY required")
    connection = http.client.HTTPSConnection("api.anthropic.com", timeout=min(timeout, 60))
    try:
        connection.request("POST", "/v1/messages", body=b.canonical(request), headers={
            "Content-Type": "application/json", "anthropic-version": "2023-06-01", "x-api-key": key})
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError("provider HTTP failure")
        payload = response.read(limit + 1)
        if len(payload) > limit:
            raise ValueError("provider response limit")
        return _json(payload)
    finally:
        connection.close()


def _json(payload: bytes | str) -> Any:
    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate response key")
            result[key] = value
        return result
    try:
        value = json.loads(payload, object_pairs_hook=pairs,
                           parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite response")))
        pending, count = [(value, 0)], 0
        while pending:
            item, depth = pending.pop()
            count += 1
            if depth > 20 or count > 10000:
                raise ValueError("response structure limit")
            if isinstance(item, (list, dict)):
                pending.extend((v, depth + 1) for v in (item.values() if isinstance(item, dict) else item))
        return value
    except (RecursionError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("invalid response JSON") from exc


def collect(directory: Path, run_id: str, snapshot: dict[str, Any], model: dict[str, Any],
            limits: dict[str, int], *, transport: Transport, synthetic: bool,
            cohort: str = "test", scenario: str = "good",
            checker_runtime: dict[str, Any] | None = None) -> dict[str, Any]:
    """Collect one bounded attempt; every request opens before transport begins."""
    b.safe_path(directory, create=True)
    b._name(run_id)
    b._model(model)
    if (directory / "evidence.json").exists():
        raise ValueError("attempt already exists")
    if not synthetic:
        correctness.verify_live_runtime(checker_runtime, directory)
    start = time.monotonic()
    record: dict[str, Any] = {"schema_version": 1, "run_id": run_id, "synthetic": synthetic,
        "cohort": cohort, "invocations": [], "events": [], "usage": [], "status": "running",
        "correctness": None, "sast": None, "source_sha256": None,
        "clock": {"domain": run_id + "-monotonic", "start": start, "end": None},
        "checks_seconds": 0.0, "evidence_origin": "local-collector", "errors": []}
    artifacts: list[dict[str, Any]] = []
    source, revision = "", 0
    def event(kind: str, invocation: dict[str, Any]) -> None:
        record["events"].append({"event_id": f"event-{len(record['events']) + 1:04d}",
            "run_id": run_id, "invocation_id": invocation["id"], "parent_id": invocation["parent_id"],
            "persona": invocation["persona"], "type": kind, "timestamp": time.monotonic(),
            "clock_domain": record["clock"]["domain"], "source_record": invocation["record"],
            "requested_model": invocation["requested_model"], "effective_model": invocation["effective_model"],
            "source_sha256": record["source_sha256"]})

    def invoke(persona: str, stage: str) -> str:
        nonlocal source, revision
        remaining = limits["timeout_seconds"] - (time.monotonic() - start)
        if remaining <= 0 or len(record["invocations"]) >= limits["max_calls"]:
            raise ValueError("workflow budget exhausted")
        config = model.get("overrides", {}).get(persona, model)
        settings = {"max_tokens": 4096, "temperature": 0, **model.get("settings", {}), **config.get("settings", {})}
        names = b.SNAPSHOT_FILES[:2] + (f"bobp/templates/agents/{persona}/PERSONA.md",
                  f"bobp/templates/agents/skills/{b.PERSONAS[persona]}/SKILL.md.txt")
        system = "\n\n".join(snapshot["files"][name] for name in names)
        system += ("\nFixed benchmark: return only JSON with artifact (string), verdict "
                   "(approve/reject), findings (list of strings). Neo also returns candidate_source. "
                   "No tools or filesystem access. Review the supplied evidence; do not claim execution.")
        content = {"task": b.TASK_BRIEF, "stage": stage, "artifacts": artifacts, "source": source,
                   "correctness": record["correctness"], "sast": record["sast"]}
        request = {"model": config["model"], **settings, "system": system,
                   "messages": [{"role": "user", "content": b.canonical(content).decode()}]}
        if len(b.canonical(request)) > limits["context_bytes"]:
            raise ValueError("context limit; definitions were not truncated")
        ident = f"call-{len(record['invocations']) + 1:04d}"
        invocation = {"id": ident, "persona": persona, "stage": stage,
            "parent_id": None if stage == "start" else "call-0001", "status": "pending",
            "requested_model": config["model"], "effective_model": None, "settings": settings,
            "source_sha256": record["source_sha256"], "record": f"calls/{ident}.json"}
        record["invocations"].append(invocation)
        event("start", invocation)
        raw_record: dict[str, Any] = {"id": ident, "request_sha256": b.digest(b.canonical(request)),
            "requested_model": config["model"], "settings": settings, "usage": None, "status": "error"}
        try:
            if not synthetic:
                correctness.verify_live_runtime(checker_runtime, directory)
            elif checker_runtime is not None:
                correctness.verify_runtime(checker_runtime)
            response = transport(request, remaining, limits["response_bytes"])
            if not isinstance(response, dict) or len(b.canonical(response)) > limits["response_bytes"]:
                raise ValueError("invalid/oversized provider response")
            usage = response.get("usage")
            # Preserve only documented numeric usage. Never retain HTTP bodies or headers.
            raw_record["usage"] = {k: usage[k] for k in CATEGORIES if k in usage} if isinstance(usage, dict) else None
            if isinstance(raw_record["usage"], dict):
                raw_record["usage"] = {k: v if type(v) is int and v >= 0 else None for k, v in raw_record["usage"].items()}
            reported = response.get("model")
            invocation["effective_model"] = reported if isinstance(reported, str) and len(reported) <= 128 else None
            raw_record["effective_model"] = invocation["effective_model"]
            record["usage"].append({"event_id": ident + "-usage", "invocation_id": ident,
                "coverage": "leaf", "semantics": SEMANTICS, "record": invocation["record"],
                **(raw_record["usage"] or {})})
            if response.get("stop_reason") != "end_turn":
                raise ValueError("truncated or unsupported provider completion")
            blocks = response.get("content")
            if not isinstance(blocks, list) or not blocks or any(
                    not isinstance(v, dict) or v.get("type") != "text" or not isinstance(v.get("text"), str)
                    for v in blocks):
                raise ValueError("only text provider responses supported")
            body = _json("".join(v["text"] for v in blocks))
            b._keys(body, {"artifact", "verdict", "findings"} | ({"candidate_source"} if persona == "neo" else set()))
            if (not isinstance(body["artifact"], str) or len(body["artifact"]) > 16384 or
                    body["verdict"] not in {"approve", "reject"} or not isinstance(body["findings"], list) or
                    len(body["findings"]) > 100 or any(not isinstance(f, str) or len(f) > 2048 for f in body["findings"])):
                raise ValueError("invalid artifact schema")
            if persona == "neo":
                source = body["candidate_source"]
                if not isinstance(source, str) or len(source.encode()) > b.MAX_SOURCE_BYTES:
                    raise ValueError("invalid candidate source")
                revision += 1
                candidate = directory / f"revision-{revision}" / "solution.py"
                b.safe_write(candidate, source.encode())
                record["candidate"] = f"revision-{revision}/solution.py"
                record["source_sha256"] = b.digest(source.encode())
                check_start = time.monotonic()
                record["correctness"] = correctness.check_candidate(candidate, scratch=directory,
                    expected_runtime=checker_runtime)
                record["sast"] = sast.scan_source(source)
                record["checks_seconds"] += time.monotonic() - check_start
                b.safe_write(directory / f"revision-{revision}" / "checks.json", b.canonical({
                    "correctness": record["correctness"], "sast": record["sast"]}))
            invocation.update(status="complete", verdict=body["verdict"], source_sha256=record["source_sha256"])
            raw_record.update(status="complete", artifact=body["artifact"], verdict=body["verdict"],
                              findings=body["findings"], source_sha256=record["source_sha256"])
            artifacts.append({"stage": stage, "artifact": body["artifact"], "findings": body["findings"]})
            if time.monotonic() - start > limits["timeout_seconds"]:
                raise ValueError("workflow deadline exceeded")
            event("complete", invocation)
            if stage not in {"start", "implementation"}:
                event("gate", invocation)
            return body["verdict"]
        except (ValueError, OSError, KeyError, TypeError, http.client.HTTPException):
            invocation["status"] = raw_record["status"] = "error"
            event("error", invocation)
            raise
        finally:
            raw_record["invocation"] = dict(invocation)
            raw_record["events"] = [e for e in record["events"] if e["invocation_id"] == ident]
            b.safe_write(directory / invocation["record"], b.canonical(raw_record))

    try:
        for persona, stage in STAGES[:7]:
            if invoke(persona, stage) == "reject":
                raise ValueError("planning gate rejected")
        for repair in range(limits["max_repairs"] + 1):
            rejected = False
            for persona, stage in STAGES[7:12]:
                rejected = invoke(persona, stage) == "reject" or rejected
            if not rejected:
                break
            if repair == limits["max_repairs"]:
                raise ValueError("repair budget exhausted")
        for persona, stage in STAGES[12:]:
            if synthetic and scenario == "incomplete" and stage == "final":
                raise ValueError("offline incomplete fixture")
            if invoke(persona, stage) == "reject":
                raise ValueError("closing gate rejected")
        record["status"] = "complete"
    except (ValueError, OSError, TimeoutError, KeyError, TypeError, http.client.HTTPException) as exc:
        record["status"] = "error"
        # Exception messages and remote bodies can contain credentials.
        record["errors"].append({"kind": type(exc).__name__, "reason": "workflow stopped; inspect bounded call status"})
    record["clock"]["end"] = time.monotonic()
    if synthetic:
        if scenario == "missing-scan":
            record["sast"] = None
        if scenario in {"duplicate", "conflict"} and record["usage"]:
            record["usage"].append({**record["usage"][0]})
            if scenario == "conflict":
                record["usage"][-1]["output_tokens"] = 999
        if scenario == "fingerprint-mismatch":
            record["cohort"] = "0" * 64
    b.safe_write(directory / "evidence.json", b.canonical(record))
    return record


def _number(value: Any) -> bool:
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def validate_record(record: dict[str, Any]) -> dict[str, Any]:
    """Nullable axes; lifecycle requires closed, ordered source-linked events."""
    if not isinstance(record, dict):
        raise ValueError("invalid evidence object")
    reasons: list[str] = []
    invocations = record.get("invocations", [])
    events = record.get("events", [])
    for values, cap in ((invocations, 64), (events, 192), (record.get("usage", []), 192)):
        if not isinstance(values, list) or len(values) > cap or any(not isinstance(v, dict) for v in values):
            raise ValueError("invalid evidence inventory")
    for i in invocations:
        if not isinstance(i.get("id"), str) or not isinstance(i.get("stage"), str):
            raise ValueError("invalid invocation identity")
    ids = [i.get("id") for i in invocations]
    complete = (type(record.get("schema_version")) is int and record.get("schema_version") == 1 and record.get("status") == "complete"
                and bool(ids) and len(set(ids)) == len(ids))
    sequence = [i.get("stage") for i in invocations]
    fixed = [s for _, s in STAGES]
    middle = sequence[7:-3]
    rounds = len(middle) // 5
    complete &= (sequence[:7] == fixed[:7] and sequence[-3:] == fixed[-3:] and
                 1 <= rounds <= 3 and middle == fixed[7:12] * rounds)
    clock = record.get("clock", {})
    if not isinstance(clock, dict):
        raise ValueError("invalid clock record")
    valid_time = (isinstance(clock.get("domain"), str) and bool(clock.get("domain")) and
                  _number(clock.get("start")) and _number(clock.get("end")) and clock["end"] >= clock["start"])
    event_ids: set[str] = set()
    last = clock.get("start", 0)
    for e in events:
        if not isinstance(e.get("event_id"), str):
            raise ValueError("invalid event identity")
        if e.get("event_id") in event_ids:
            complete = False
        event_ids.add(e.get("event_id"))
        timestamp = e.get("timestamp")
        if (not _number(timestamp) or not _number(last) or timestamp < last or
                e.get("clock_domain") != clock.get("domain") or not valid_time or timestamp > clock["end"]):
            valid_time = False
        last = timestamp
        if e.get("run_id") != record.get("run_id") or e.get("invocation_id") not in ids:
            complete = False
    final_source = record.get("source_sha256")
    expected_pairs = list(STAGES[:7]) + list(STAGES[7:12]) * rounds + list(STAGES[12:])
    complete &= [(i.get("persona"), i.get("stage")) for i in invocations] == expected_pairs
    ordered_events = []
    previous_source = None
    for index, i in enumerate(invocations):
        linked = [e for e in events if e.get("invocation_id") == i.get("id")]
        types = [e.get("type") for e in linked]
        expected = ["start", "complete"] + ([] if i.get("stage") in {"start", "implementation"} else ["gate"])
        ordered_events.extend((i["id"], kind) for kind in expected)
        complete &= (i.get("status") == "complete" and types == expected and
            i.get("id") == f"call-{index + 1:04d}" and i.get("record") == f"calls/{i['id']}.json" and
            i.get("parent_id") == (None if index == 0 else ids[0]) and
            all(e.get("source_record") == i.get("record") and e.get("persona") == i.get("persona") and
                e.get("parent_id") == i.get("parent_id") for e in linked))
        current_source = i.get("source_sha256")
        if i.get("stage") == "implementation":
            complete &= isinstance(current_source, str) and bool(re.fullmatch(r"[0-9a-f]{64}", current_source))
        else:
            complete &= current_source == previous_source
        complete &= all(e.get("source_sha256") == (previous_source if e.get("type") == "start" else current_source)
                        for e in linked)
        previous_source = current_source
        if index >= len(invocations) - 7:
            complete &= (bool(final_source) and i.get("source_sha256") == final_source and
                all(e.get("source_sha256") == final_source for e in linked if e.get("type") != "start"))
        if index >= len(invocations) - 7 or index < 7:
            complete &= i.get("verdict") == "approve"
    complete &= [(e.get("invocation_id"), e.get("type")) for e in events] == ordered_events
    complete &= previous_source == final_source
    complete &= all(i.get("verdict") in ("approve", "reject") for i in invocations)
    for repair in range(max(0, rounds - 1)):
        complete &= any(i.get("verdict") == "reject" for i in invocations[7 + 5 * repair:12 + 5 * repair])
    if not complete:
        reasons.append("workflow incomplete or source-linked gate invalid")
    unique: dict[str, Any] = {}
    usage_valid = bool(ids) and len(set(ids)) == len(ids)
    for usage in record.get("usage", []):
        ident = usage.get("event_id")
        if not isinstance(ident, str):
            raise ValueError("invalid usage identity")
        if ident in unique and unique[ident] != usage:
            usage_valid = False
        unique[ident] = usage
    totals = {k: 0 for k in CATEGORIES}
    covered: set[str] = set()
    for usage in unique.values():
        if usage.get("coverage") == "aggregate":
            # Only a declared aggregate of already inventoried leaf calls is excluded.
            children = usage.get("covers")
            if (not isinstance(children, list) or not children or any(not isinstance(c, str) for c in children)
                    or len(set(children)) != len(children) or not set(children) <= set(ids)):
                usage_valid = False
            continue
        ident = usage.get("invocation_id")
        if not isinstance(ident, str):
            raise ValueError("invalid usage invocation")
        if (usage.get("coverage") != "leaf" or ident not in ids or ident in covered or
                usage.get("semantics") != SEMANTICS):
            usage_valid = False
        covered.add(ident)
        for key in CATEGORIES:
            val = usage.get(key)
            if type(val) is not int or not 0 <= val <= 10**12:
                usage_valid = False
            else:
                totals[key] += val
    usage_valid &= covered == set(ids)
    if not usage_valid:
        reasons.append("usage missing, conflicting or unsupported semantics")
    if not valid_time or not complete:
        reasons.append("workflow elapsed time unavailable")
    scan = record.get("sast")
    quality = scan.get("quality") if isinstance(scan, dict) and scan.get("status") == "available" and scan.get("source_sha256") == final_source else None
    if not _number(quality) or quality > 100:
        quality = None
        reasons.append("SAST unavailable")
    checked = record.get("correctness") or {}
    if not isinstance(checked, dict):
        raise ValueError("invalid correctness record")
    if checked.get("status") != "pass" or checked.get("source_sha256") != final_source:
        reasons.append("correctness " + str(checked.get("status", "unavailable")))
    return {"workflow_complete": bool(complete), "tokens": sum(totals.values()) if usage_valid else None,
            "token_categories": totals if usage_valid else None, "quality": quality,
            "elapsed_seconds": clock["end"] - clock["start"] if valid_time and complete else None,
            "eligible": not reasons, "reasons": reasons}
