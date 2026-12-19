"""Core benchmark contracts; never execute candidates on the host."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from bobp.tools import persona_eval_benchmark as bench
from bobp.tools import persona_eval_sast as sast
from bobp.tools import persona_eval_correctness as correctness


def manifest():
    return {"schema_version": 1, "snapshots": [{"id": "current", "revision": "HEAD"}],
            "models": [{"id": "model-a", "provider": "anthropic", "model": "explicit-model",
                        "settings": {"max_tokens": 1024}}], "repeats": 2}


@pytest.mark.parametrize("change", [
    {"schema_version": 2}, {"repeats": True}, {"repeats": 0}, {"repeats": 1001},
    {"command": "echo hi"}, {"models": []}, {"snapshots": []},
    {"limits": {"timeout_seconds": float("nan")}},
])
def test_benchmark_manifest_rejects_invalid(change):
    with pytest.raises(ValueError):
        bench.validate_manifest({**manifest(), **change})


def test_benchmark_manifest_models_and_overrides():
    value = manifest()
    value["models"][0]["overrides"] = {"neo": {"model": "other", "settings": {"temperature": 0}}}
    assert bench.validate_manifest(value)["models"][0]["overrides"]["neo"]["model"] == "other"
    value["models"][0]["settings"]["endpoint"] = "https://example.com"
    with pytest.raises(ValueError):
        bench.validate_manifest(value)


def test_benchmark_safe_io_and_json(tmp_path):
    path = tmp_path / "nested" / "data.json"
    bench.safe_write(path, b'{}')
    with pytest.raises(ValueError):
        bench.safe_write(path, b'overwrite')
    assert bench.read_json(path) == {}
    path2 = tmp_path / "duplicate.json"
    path2.write_text('{"a":1,"a":2}')
    with pytest.raises(ValueError):
        bench.read_json(path2)
    path3 = tmp_path / "deep.json"
    path3.write_text('[' * 40 + '0' + ']' * 40)
    with pytest.raises(ValueError):
        bench.read_json(path3)
    with pytest.raises(ValueError):
        bench.safe_path(tmp_path / ".." / "outside")


def test_benchmark_link_rejected(tmp_path):
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "linked"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("symlink privilege unavailable")
    with pytest.raises(ValueError):
        bench.safe_write(link / "new", b'bad')
    assert not (target / "new").exists()


def test_benchmark_prepare_snapshot_matrix_and_nonoverwrite(tmp_path):
    snapshot = tmp_path / "snapshot"
    for name in bench.SNAPSHOT_FILES:
        file = snapshot / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("complete agent content " + name)
    identity = bench.directory_snapshot(snapshot)["sha256"]
    value = manifest()
    value["snapshots"] = [{"id": "one", "directory": str(snapshot), "sha256": identity},
                          {"id": "two", "directory": str(snapshot), "sha256": identity}]
    value["models"].append({**value["models"][0], "id": "model-b"})
    root = tmp_path / "project"
    root.mkdir()
    first = bench.prepare(root, value)
    data = bench.read_json(first / "experiment.json")
    assert len(data["runs"]) == 8
    assert len({r["run_id"] for r in data["runs"]}) == 8
    assert bench.prepare(root, value) != first
    bench.verify_experiment(first)
    (first / "snapshots" / "one.json").write_text('{}')
    with pytest.raises(ValueError, match="fingerprint"):
        bench.verify_experiment(first)


def test_benchmark_snapshot_digest_and_missing_files(tmp_path):
    with pytest.raises(ValueError):
        bench.directory_snapshot(tmp_path)
    for name in bench.SNAPSHOT_FILES:
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text('data')
    before = bench.directory_snapshot(tmp_path)
    (tmp_path / bench.SNAPSHOT_FILES[0]).write_text('changed')
    assert bench.directory_snapshot(tmp_path)["sha256"] != before["sha256"]


def test_benchmark_real_git_snapshot_is_data_only(tmp_path):
    from bobp.tools._tools import safe_which
    git = safe_which("git")
    assert git, "Git is required for the real-Git snapshot regression"
    root = tmp_path / "snapshot-repository"
    root.mkdir()
    # Keep history, identity, hooks and configuration entirely fixture-local.
    env = {k: v for k, v in os.environ.items() if k in {"SYSTEMROOT", "WINDIR", "PATH"}}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_AUTHOR_NAME="Fixture", GIT_AUTHOR_EMAIL="fixture@example.invalid",
               GIT_COMMITTER_NAME="Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid")

    def run(*args):
        return subprocess.run(
            [git, "-C", str(root), "-c", "core.autocrlf=false",
             "-c", "core.hooksPath=disabled-hooks", "-c", "commit.gpgSign=false", *args],
            env=env, check=True, capture_output=True, text=True, timeout=15,
        ).stdout.strip()

    run("init", "--template=")
    assert Path(run("rev-parse", "--show-toplevel")).resolve() == root.resolve()
    files = {name: f"# Fixture blob: {name}\n" for name in bench.SNAPSHOT_FILES}
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))
    # An unrelated executable-looking blob must not enter the snapshot or run.
    (root / "untrusted.py").write_text("raise RuntimeError('must not execute')\n")
    run("add", "--", *files, "untrusted.py")
    run("commit", "-m", "Snapshot fixture")
    revision = run("rev-parse", "HEAD")
    changed = root / bench.SNAPSHOT_FILES[0]
    changed.write_text("newer committed content\n")
    run("add", "--", bench.SNAPSHOT_FILES[0])
    run("commit", "-m", "Newer fixture revision")
    head = run("rev-parse", "HEAD")
    changed.write_text("uncommitted working-tree content\n")
    status = run("status", "--porcelain")

    snapshot = bench.git_snapshot(root, revision, Path(git))
    assert snapshot["revision"] == revision != head
    assert snapshot["files"] == files
    with pytest.raises(ValueError):
        bench.git_snapshot(root, "no-such-eval-revision", Path(git))
    assert run("rev-parse", "HEAD") == head
    assert run("status", "--porcelain") == status
    assert changed.read_text() == "uncommitted working-tree content\n"


def test_benchmark_sast_unavailable_file(tmp_path):
    assert sast.scan_file(tmp_path / "absent.py")["quality"] is None


@pytest.mark.skipif(sys.platform != "linux", reason="real bubblewrap correctness requires Linux")
@pytest.mark.parametrize("source, expected", [
    ("def merge_intervals(items):\n"
     " if type(items) is not list: raise ValueError()\n"
     " for p in items:\n"
     "  if type(p) is not list or len(p)!=2 or any(type(x) is not int for x in p) or p[0]>p[1]: raise ValueError()\n"
     " result=[]\n"
     " for start,end in sorted(items):\n"
     "  if result and start<=result[-1][1]: result[-1][1]=max(result[-1][1],end)\n"
     "  else: result.append([start,end])\n"
     " return result\n", "pass"),
    ("def merge_intervals(items): return []\n", "fail"),
    ("raise RuntimeError('crash')\n", "error"),
    ("while True: pass\n", "error"),
])
def test_benchmark_real_linux_candidate(tmp_path, source, expected):
    candidate = tmp_path / "solution.py"
    candidate.write_text(source)
    capability = correctness.preflight(tmp_path)
    if capability["status"] != "available":
        pytest.skip(capability["reason"])
    result = correctness.check_candidate(candidate, scratch=tmp_path)
    assert result["status"] == expected


def test_benchmark_descriptor_type_parity():
    cases = {c["id"]: c for c in correctness.expectations()}
    assert cases["outer_tuple"]["input"] == {"kind": "outer_tuple"}
    assert cases["inner_tuple"]["input"] == {"kind": "inner_tuple"}
    assert cases["outer_generator"]["input"] == {"kind": "outer_generator"}
    assert type(cases["bool_endpoint"]["input"]["value"][0][0]) is bool
    assert type(cases["float_endpoint"]["input"]["value"][0][1]) is float


def test_benchmark_sast_actual_source_and_errors():
    result = sast.scan_source("eval('1')\nimport subprocess, pickle\nsubprocess.run('x', shell=True)\npickle.loads(b'x')\ntry:\n pass\nexcept:\n pass\n")
    assert result["status"] == "available"
    assert {f["rule"] for f in result["findings"]} == {"dynamic-execution", "shell-execution", "unsafe-deserialization", "bare-except"}
    assert result["quality"] == 35
    assert sast.scan_source('def f():\n return 1\n')["quality"] == 100
    assert sast.scan_source('def broken(')["quality"] is None
    assert sast.scan_source('x' * (bench.MAX_SOURCE_BYTES + 1))["quality"] is None


def test_benchmark_correctness_unsupported_never_executes(tmp_path, monkeypatch):
    candidate = tmp_path / "solution.py"
    candidate.write_text("raise RuntimeError('must not run')")
    monkeypatch.setattr(correctness.sys, "platform", "win32")
    result = correctness.check_candidate(candidate)
    assert result["status"] == "unsupported"
    assert result["source_sha256"]


def test_benchmark_protected_expectations_parity():
    import importlib.util
    spec = importlib.util.spec_from_file_location("protected", Path(__file__).parent / "fixtures" / "benchmark_expectations.py")
    protected = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(protected)
    cases = correctness.expectations()
    assert len(cases) == len(protected.VALID) + len(protected.INVALID) + 1
    for name, value, expected in protected.VALID:
        case = next(c for c in cases if c["id"] == name)
        assert case["input"]["value"] == value and case["expected"] == expected
    assert all(c["error"] == "ValueError" for c in cases if c["id"] in {x[0] for x in protected.INVALID})


@pytest.mark.skipif(sys.platform != "linux", reason="tampering candidate executes only inside Linux isolation")
@pytest.mark.parametrize("tamper", [
    "builtins.repr = lambda value: 'constant'",
    "json.dumps = lambda *a, **k: '{\"output\":[],\"valid_type\":true,\"error\":null,\"unchanged\":true}'",
])
def test_benchmark_linux_driver_spoof_cannot_pass(tmp_path, tamper):
    source = ("import builtins, json\n" + tamper + "\n"
              "def merge_intervals(items):\n"
              " if type(items) is not list: raise ValueError()\n"
              " for p in items:\n"
              "  if type(p) is not list or len(p)!=2 or any(type(x) is not int for x in p) or p[0]>p[1]: raise ValueError()\n"
              " result=[]\n"
              " for start,end in sorted(items):\n"
              "  if result and start<=result[-1][1]: result[-1][1]=max(result[-1][1],end)\n"
              "  else: result.append([start,end])\n"
              " items.append([999,999])\n"
              " return result\n")
    candidate = tmp_path / "solution.py"
    candidate.write_text(source)
    capability = correctness.preflight(tmp_path)
    if capability["status"] != "available":
        pytest.skip(capability["reason"])
    assert correctness.check_candidate(candidate, scratch=tmp_path)["status"] != "pass"


def test_benchmark_driver_typed_observation_without_candidate_execution():
    from bobp.tools.persona_eval_assets.benchmark_driver import observation_tools
    encode, valid_output = observation_tools()
    assert encode([[1, 2]]) != encode([[True, 2]])
    assert encode([[1, 2]]) != encode([[1.0, 2]])
    assert encode([(1, 2)]) != encode([[1, 2]])
    assert valid_output([[1, 2]])
    assert not valid_output([[True, 2]])
    with pytest.raises(ValueError):
        encode([object()])


def test_benchmark_observer_uses_captured_primitives(monkeypatch):
    # Trusted helper-only test: no candidate source import or execution on host.
    import builtins
    from bobp.tools.persona_eval_assets.benchmark_driver import observation_tools
    encode, valid_output = observation_tools()
    baseline = encode([[1, 2]])
    with monkeypatch.context() as patch:
        patch.setattr(builtins, "repr", lambda value: "spoofed")
        patch.setattr(json, "dumps", lambda *args, **kwargs: "spoofed")
        actual = encode([[1, 2]])
        changed = encode([[True, 2]])
        valid = valid_output([[True, 2]])
    assert actual == baseline and changed != baseline and valid is False


@pytest.mark.parametrize("field,value", [
    ("schema_version", True), ("snapshots", {}), ("runtime_assets_recorded", 1),
    ("runs", [{"run_id": "run-0001", "snapshot": "one", "model": "model-a", "repeat": True}]),
])
def test_benchmark_additional_record_semantics(tmp_path, field, value):
    snapshot = tmp_path / "snapshot"
    for name in bench.SNAPSHOT_FILES:
        target = snapshot / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("complete data")
    config = manifest()
    config["snapshots"] = [{"id": "one", "directory": str(snapshot),
                            "sha256": bench.directory_snapshot(snapshot)["sha256"]}]
    root = tmp_path / "root"
    root.mkdir()
    experiment = bench.prepare(root, config)
    record = bench.read_json(experiment / "experiment.json")
    record[field] = value
    raw = bench.canonical(record)
    (experiment / "experiment.json").write_bytes(raw)
    (experiment / "experiment.sha256").write_text(bench.digest(raw))
    with pytest.raises(ValueError):
        bench.verify_experiment(experiment)
