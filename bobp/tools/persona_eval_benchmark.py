"""Fixed-harness benchmark preparation; revisions are data, never executable code.

Version 1 accepts explicit snapshot and model dimensions. Runtime integration is
owned by persona_eval; this module has no command-line entry point or API client.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
from typing import Any

from bobp.tools import persona_eval_workspace as workspace

MAX_SOURCE_BYTES = 128 * 1024
MAX_JSON_BYTES = 4 * 1024 * 1024
PERSONAS = {"bob": "prompt", "cypher": "pm", "smith": "user", "morpheus": "lead",
            "switch": "sec", "mouse": "sm", "neo": "swe", "trin": "qa", "tank": "devops", "oracle": "doc"}
SNAPSHOT_FILES = ("bobp/templates/root/AGENTS.md.txt",
                  "bobp/templates/agents/skills/bob-protocol/SKILL.md.txt") + tuple(
    name for persona, role in PERSONAS.items() for name in (
        f"bobp/templates/agents/{persona}/PERSONA.md",
        f"bobp/templates/agents/skills/{role}/SKILL.md.txt"))
TASK = "interval-merge-v1"
WORKFLOW = "fixed-team-v1"
TASK_BRIEF = """Implement solution.py with merge_intervals(items). items and each
pair must be lists; each pair has exactly two endpoints with type(value) is int
(bool is invalid). Reject every malformed or reversed interval with ValueError.
Return a list of two-int lists sorted by start, merging overlaps and equal-touching
endpoints; a positive gap does not merge. Empty input gives []. Negative endpoints
and zero-length intervals are valid. Never mutate input, including on error;
reject generator input without consuming it. No exact error message or returned
object identity is required. Use only the Python standard library."""
LIMITS = {"timeout_seconds": 300, "max_calls": 64, "max_repairs": 2,
          "response_bytes": 262144, "context_bytes": 1048576}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def safe_path(path: Path, *, create: bool = False) -> Path:
    """Validate each component before traversal; do not resolve away links."""
    path = Path(path)
    if ".." in path.parts:
        raise ValueError("parent traversal refused")
    path = path.absolute()
    chain = list(reversed(path.parents)) + [path]
    for item in chain:
        try:
            info = item.lstat()
        except FileNotFoundError:
            if create:
                item.mkdir()
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"linked/reparse path refused: {item}")
        if item != path and not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"non-directory parent: {item}")
    return path


def safe_read(path: Path, limit: int = MAX_SOURCE_BYTES) -> bytes:
    path = safe_path(path)
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(handle.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
                raise ValueError(f"not a bounded regular file: {path}")
            data = handle.read(limit + 1)
            if len(data) > limit:
                raise ValueError(f"file exceeds limit: {path}")
            return data
    except OSError as exc:
        raise ValueError(f"cannot read regular file: {path}") from exc


def safe_write(path: Path, data: bytes) -> None:
    safe_path(path.parent, create=True)
    path = safe_path(path)
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
    except OSError as exc:
        raise ValueError(f"exclusive write refused: {path}") from exc


def read_json(path: Path) -> Any:
    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result
    try:
        value = json.loads(safe_read(path, MAX_JSON_BYTES), object_pairs_hook=pairs,
                           parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("invalid bounded JSON") from exc
    pending = [(value, 0)]
    count = 0
    while pending:
        item, depth = pending.pop()
        count += 1
        if depth > 24 or count > 20000:
            raise ValueError("JSON depth/count limit exceeded")
        if isinstance(item, (dict, list)):
            pending.extend((v, depth + 1) for v in (item.values() if isinstance(item, dict) else item))
        elif isinstance(item, float) and not math.isfinite(item):
            raise ValueError("nonfinite number")
    return value


def _keys(value: Any, required: set[str], optional: set[str] = frozenset()) -> None:
    if not isinstance(value, dict) or not required <= value.keys() or value.keys() - required - optional:
        raise ValueError(f"expected fields {sorted(required)}; optional {sorted(optional)}")


def _name(value: Any) -> None:
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", value):
        raise ValueError("invalid benchmark identifier")


def _integer(value: Any, low: int, high: int) -> None:
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"expected integer in {low}..{high}")


def _model(value: Any, *, override: bool = False) -> None:
    _keys(value, {"model"} if override else {"id", "provider", "model"}, {"settings"} if override else {"settings", "overrides"})
    if not isinstance(value["model"], str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:-]{0,127}", value["model"]):
        raise ValueError("explicit supported model identifier required")
    if not override:
        _name(value["id"])
        if value["provider"] != "anthropic":
            raise ValueError("only anthropic provider supported")
    settings = value.get("settings", {})
    _keys(settings, set(), {"max_tokens", "temperature"})
    if "max_tokens" in settings:
        _integer(settings["max_tokens"], 1, 16384)
    if "temperature" in settings:
        v = settings["temperature"]
        if type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1:
            raise ValueError("temperature must be finite in 0..1")
    overrides = value.get("overrides", {})
    if not isinstance(overrides, dict) or overrides.keys() - PERSONAS.keys():
        raise ValueError("unknown persona override")
    for setting in overrides.values():
        _model(setting, override=True)


def validate_manifest(value: Any) -> dict[str, Any]:
    _keys(value, {"schema_version", "snapshots", "models"}, {"repeats", "task", "workflow", "limits"})
    if type(value["schema_version"]) is not int or value["schema_version"] != 1:
        raise ValueError("unsupported manifest schema_version")
    if value.get("task", TASK) != TASK or value.get("workflow", WORKFLOW) != WORKFLOW:
        raise ValueError("unsupported fixed task/workflow")
    _integer(value.get("repeats", 1), 1, 100)
    for key in ("snapshots", "models"):
        values = value[key]
        if not isinstance(values, list) or not 1 <= len(values) <= 20:
            raise ValueError(f"{key} must contain 1..20 entries")
        ids = set()
        for entry in values:
            if key == "models":
                _model(entry)
            else:
                if not isinstance(entry, dict):
                    raise ValueError("snapshot must be an object")
                if "revision" in entry:
                    _keys(entry, {"id", "revision"})
                    ref = entry["revision"]
                    if not isinstance(ref, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_./-]{0,199}", ref):
                        raise ValueError("unsafe revision")
                else:
                    _keys(entry, {"id", "directory", "sha256"})
                    if not isinstance(entry["directory"], str) or not Path(entry["directory"]).is_absolute():
                        raise ValueError("snapshot directory must be absolute")
                    if not isinstance(entry["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]):
                        raise ValueError("snapshot content identity required")
                _name(entry["id"])
            if entry["id"] in ids:
                raise ValueError(f"duplicate {key} id")
            ids.add(entry["id"])
    limits = value.get("limits", {})
    _keys(limits, set(), set(LIMITS))
    for key, number in limits.items():
        _integer(number, 0 if key == "max_repairs" else 1, LIMITS[key])
    if len(value["snapshots"]) * len(value["models"]) * value.get("repeats", 1) > 1000:
        raise ValueError("matrix exceeds 1000 runs")
    result = json.loads(canonical(value))
    result.update(repeats=value.get("repeats", 1), task=TASK, workflow=WORKFLOW, limits={**LIMITS, **limits})
    return result


def _snapshot(files: dict[str, str], revision: str | None) -> dict[str, Any]:
    if len(canonical(files)) > MAX_JSON_BYTES - 4096:
        raise ValueError("snapshot aggregate exceeds bounded record size")
    return {"revision": revision, "files": files, "sha256": digest(canonical(files))}


def directory_snapshot(directory: Path) -> dict[str, Any]:
    files = {}
    for name in SNAPSHOT_FILES:
        try:
            files[name] = safe_read(directory / name).decode("utf-8", errors="strict")
        except UnicodeError as exc:
            raise ValueError("snapshot must be UTF-8") from exc
    return _snapshot(files, None)


def git_snapshot(root: Path, revision: str, git: Path) -> dict[str, Any]:
    """Read allowlisted regular blobs only; never checkout historical code."""
    safe_path(root)
    if not git.is_absolute() or not git.is_file():
        raise ValueError("explicit trusted absolute Git executable required")
    env = {k: v for k, v in os.environ.items() if k in {"SYSTEMROOT", "WINDIR", "PATH"}}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_NO_REPLACE_OBJECTS="1")
    def run(*args: str) -> bytes:
        result = subprocess.run([str(git), "--no-pager", "-C", str(root), *args], env=env,
                                capture_output=True, timeout=15, check=False)
        if result.returncode:
            raise ValueError("Git revision/blob unavailable")
        return result.stdout
    commit = run("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit):
        raise ValueError("invalid resolved commit")
    files = {}
    for name in SNAPSHOT_FILES:
        record = run("ls-tree", "-z", commit, "--", name)
        fields = record.split(b"\t", 1)
        if len(fields) != 2 or not fields[0].startswith(b"100644 blob ") or fields[1] != name.encode() + b"\0":
            raise ValueError(f"missing/unsafe snapshot blob: {name}")
        oid = fields[0].split()[2].decode()
        size = int(run("cat-file", "-s", oid))
        if size > MAX_SOURCE_BYTES:
            raise ValueError("snapshot blob exceeds limit")
        try:
            files[name] = run("cat-file", "blob", oid).decode("utf-8", errors="strict")
        except UnicodeError as exc:
            raise ValueError("snapshot must be UTF-8") from exc
    return _snapshot(files, commit)


def fixed_fingerprints(extra_assets: tuple[Path, ...] = ()) -> dict[str, str]:
    """Caller supplies trusted executable/provider assets, never manifest paths."""
    base = Path(__file__).parent
    assets = [Path(__file__), base / "persona_eval_sast.py", base / "persona_eval_correctness.py",
              base / "persona_eval_workspace.py", base / "persona_eval_assets" / "package-lock.json",
              base / "persona_eval_assets" / "benchmark_cases.json", base / "persona_eval_assets" / "benchmark_driver.py"]
    result = {str(p.relative_to(base)): digest(safe_read(p, MAX_JSON_BYTES)) for p in assets}
    result.update(task=digest(TASK_BRIEF.encode()), workflow=digest(WORKFLOW.encode()))
    for number, path in enumerate(extra_assets):
        result[f"runtime-asset-{number}:{path.name}"] = digest(safe_read(path, 32 * MAX_JSON_BYTES))
    return result


def prepare(root: Path, manifest: Any, *, git: Path | None = None,
            extra_assets: tuple[Path, ...] = ()) -> Path:
    value = validate_manifest(manifest)
    snapshots = {}
    for entry in value["snapshots"]:
        if "revision" in entry:
            if git is None:
                raise ValueError("Git executable required for revision snapshots")
            snapshot = git_snapshot(root, entry["revision"], git)
        else:
            snapshot = directory_snapshot(Path(entry["directory"]))
            if snapshot["sha256"] != entry["sha256"]:
                raise ValueError("snapshot fingerprint mismatch")
        snapshots[entry["id"]] = snapshot
    fingerprints = fixed_fingerprints(extra_assets)
    fingerprints["limits"] = digest(canonical(value["limits"]))
    directory = workspace.workspace_dir(safe_path(root) / "build" / "persona-eval", "benchmark")
    safe_path(directory, create=True)
    # Reuse the legacy allocator after checking its parent chain and children.
    for child in directory.iterdir():
        safe_path(child)
    iteration = workspace.make_iteration(directory)
    identities = {}
    for name, snapshot in snapshots.items():
        data = canonical(snapshot)
        safe_write(iteration / "snapshots" / f"{name}.json", data)
        identities[name] = {"sha256": snapshot["sha256"], "revision": snapshot["revision"], "record_sha256": digest(data)}
    runs = _run_inventory(value)
    record = {"schema_version": 1, "manifest": value, "snapshots": identities, "runs": runs,
              "fingerprints": fingerprints, "cohort": digest(canonical(fingerprints)),
              "runtime_assets_recorded": bool(extra_assets), "task_brief": TASK_BRIEF}
    serialized = canonical(record)
    safe_write(iteration / "experiment.json", serialized)
    safe_write(iteration / "experiment.sha256", digest(serialized).encode("ascii"))
    return iteration


def _run_inventory(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"run_id": f"run-{n:04d}", "snapshot": s["id"], "model": m["id"], "repeat": repeat}
            for n, (s, m, repeat) in enumerate(((s, m, r) for s in manifest["snapshots"]
                for m in manifest["models"] for r in range(1, manifest["repeats"] + 1)), 1)]


def _digest_field(value: Any) -> None:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("invalid digest field")


def verify_experiment(directory: Path, *, extra_assets: tuple[Path, ...] = ()) -> dict[str, Any]:
    raw = safe_read(directory / "experiment.json", MAX_JSON_BYTES)
    if safe_read(directory / "experiment.sha256", 64) != digest(raw).encode("ascii"):
        raise ValueError("experiment fingerprint mismatch")
    record = read_json(directory / "experiment.json")
    _keys(record, {"schema_version", "manifest", "snapshots", "runs", "fingerprints", "cohort", "runtime_assets_recorded", "task_brief"})
    if type(record["schema_version"]) is not int or record["schema_version"] != 1:
        raise ValueError("unsupported experiment schema_version")
    if record["task_brief"] != TASK_BRIEF:
        raise ValueError("experiment task brief differs from fixed task")
    if type(record["runtime_assets_recorded"]) is not bool or record["runtime_assets_recorded"] != bool(extra_assets):
        raise ValueError("runtime asset inventory mismatch")
    value = validate_manifest(record["manifest"])
    if canonical(record["runs"]) != canonical(_run_inventory(value)):
        raise ValueError("experiment run inventory differs from full Cartesian matrix")
    _keys(record["snapshots"], {s["id"] for s in value["snapshots"]})
    expected = fixed_fingerprints(extra_assets)
    expected["limits"] = digest(canonical(value["limits"]))
    if record["fingerprints"] != expected or record["cohort"] != digest(canonical(record["fingerprints"])):
        raise ValueError("fixed evaluator fingerprint mismatch")
    for name, entry in record["snapshots"].items():
        _name(name)
        _keys(entry, {"sha256", "revision", "record_sha256"})
        _digest_field(entry["sha256"])
        _digest_field(entry["record_sha256"])
        definition = next(s for s in value["snapshots"] if s["id"] == name)
        if "revision" in definition:
            if not isinstance(entry["revision"], str) or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", entry["revision"]):
                raise ValueError("snapshot commit identity missing")
        elif entry["revision"] is not None or entry["sha256"] != definition["sha256"]:
            raise ValueError("directory snapshot identity mismatch")
        raw = safe_read(directory / "snapshots" / f"{name}.json", MAX_JSON_BYTES)
        if digest(raw) != entry["record_sha256"]:
            raise ValueError("snapshot fingerprint mismatch")
        snapshot = read_json(directory / "snapshots" / f"{name}.json")
        _keys(snapshot, {"files", "revision", "sha256"})
        _keys(snapshot["files"], set(SNAPSHOT_FILES))
        if snapshot["revision"] != entry["revision"] or snapshot["sha256"] != entry["sha256"]:
            raise ValueError("snapshot record identity mismatch")
        for content in snapshot["files"].values():
            if not isinstance(content, str) or len(content.encode("utf-8")) > MAX_SOURCE_BYTES:
                raise ValueError("snapshot content must be bounded UTF-8 text")
        if digest(canonical(snapshot["files"])) != entry["sha256"]:
            raise ValueError("snapshot content fingerprint mismatch")
    return record
