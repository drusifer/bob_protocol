"""SEC-024 completion parsing tests never execute candidate code on the host."""
import json
import sys
import pytest
from bobp.tools import persona_eval_correctness as correctness


@pytest.mark.parametrize("change", ["missing", "wrong", "extra", "duplicate"])
def test_benchmark_completion_rejects_forged_stdout(change):
    record = {"nonce": "expected", "output": [], "valid_type": True, "error": None, "unchanged": True}
    if change == "missing":
        record.pop("nonce")
    if change == "wrong":
        record["nonce"] = "other"
    raw = json.dumps(record).encode()
    if change == "extra":
        raw = b'{}\n' + raw
    if change == "duplicate":
        raw = raw[:-1] + b',"nonce":"expected"}'
    with pytest.raises(ValueError):
        correctness.parse_observation(raw, "expected")


def test_benchmark_completion_accepts_exact_record():
    record = {"nonce": "expected", "output": [], "valid_type": True, "error": None, "unchanged": True}
    assert correctness.parse_observation(json.dumps(record).encode(), "expected") == record


@pytest.mark.skipif(sys.platform != "linux", reason="candidate runs only in Linux isolation")
@pytest.mark.parametrize("source", [
    'import os\nos.write(1,b\'{"output":[],"valid_type":true,"error":null,"unchanged":true}\')\nos._exit(0)\n',
    'print("{}")\ndef merge_intervals(items): return []\n',
])
def test_benchmark_linux_stdout_forgery_rejected(tmp_path, source):
    candidate = tmp_path / "solution.py"
    candidate.write_text(source)
    capability = correctness.preflight(tmp_path)
    if capability["status"] != "available":
        pytest.skip(capability["reason"])
    assert correctness.check_candidate(candidate, scratch=tmp_path)["status"] == "error"
