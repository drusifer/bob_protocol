"""Opt-in inspection of actual built distributions, never a simulated package."""
import os
from pathlib import Path
import tarfile
import zipfile

import pytest

DIST = os.environ.get("BOBP_BENCHMARK_DISTRIBUTIONS")


@pytest.mark.skipif(not DIST, reason="build distributions before explicit package inspection")
def test_benchmark_distribution_assets():
    root = Path(DIST)
    wheels = list(root.glob("bobp-*.whl"))
    sources = list(root.glob("bobp-*.tar.gz"))
    assert len(wheels) == len(sources) == 1, "select a single current build"
    required = {"bobp/tools/" + name for name in (
        "persona_eval_execution.py", "persona_eval_workflow.py", "persona_eval_benchmark.py",
        "persona_eval_correctness.py", "persona_eval_sast.py",
        "persona_eval_assets/workflow_provider.py", "persona_eval_assets/benchmark_assertion.py",
        "persona_eval_assets/benchmark_driver.py", "persona_eval_assets/benchmark_cases.json",
        "persona_eval_assets/package.json", "persona_eval_assets/package-lock.json")}
    with zipfile.ZipFile(wheels[0]) as archive:
        names = set(archive.namelist())
        assert required <= names
        assert not any("node_modules" in name or name.startswith("tests/") for name in names)
    with tarfile.open(sources[0]) as archive:
        names = {member.name.split("/", 1)[-1] for member in archive.getmembers()}
        assert required <= names
        assert not any("node_modules" in name for name in names)
