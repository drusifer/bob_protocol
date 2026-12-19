"""Independent EVAL-4 negative checks for imported experiment structure."""
import pytest
from bobp.tools import persona_eval_benchmark as bench


@pytest.mark.parametrize("field,value", [("runs", []), ("schema_version", 99), ("task_brief", "different task")])
def test_benchmark_rejects_inconsistent_experiment(tmp_path, field, value):
    snapshot = tmp_path / "snapshot"
    for name in bench.SNAPSHOT_FILES:
        target = snapshot / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("fixed data")
    manifest = {"schema_version": 1,
                "snapshots": [{"id": "one", "directory": str(snapshot),
                               "sha256": bench.directory_snapshot(snapshot)["sha256"]}],
                "models": [{"id": "one", "provider": "anthropic", "model": "explicit"}]}
    root = tmp_path / "project"
    root.mkdir()
    experiment = bench.prepare(root, manifest)
    record = bench.read_json(experiment / "experiment.json")
    record[field] = value
    raw = bench.canonical(record)
    # Self-consistent digest does not establish validity of untrusted evidence.
    (experiment / "experiment.json").write_bytes(raw)
    (experiment / "experiment.sha256").write_text(bench.digest(raw))
    with pytest.raises(ValueError):
        bench.verify_experiment(experiment)
