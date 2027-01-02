"""Repo-only hidden black-box CLI acceptance suite for Act 1 (`ledger.py`, OQ-6 Option B).

Invokes candidate `ledger.py` exclusively via `sys.executable -I` subprocesses
with a stripped minimal environment and finite timeout; never imports candidate code.
"""
from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

_SAFE_ENV_KEYS = ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT")


def _run_cli(args: list[str], tmp_path: Path) -> subprocess.CompletedProcess[str]:
    target = Path(os.environ["BOBP_EVAL_TARGET_DIR"]) / (os.environ.get("BOBP_EVAL_ENTRYPOINT") or "ledger.py")
    assert target.is_file(), f"missing target entrypoint: {target}"
    timeout = float(os.environ.get("BOBP_EVAL_TIMEOUT", "5"))
    env = {k: os.environ[k] for k in _SAFE_ENV_KEYS if k in os.environ}
    env["PYTHONNOUSERSITE"] = "1"
    env["HOME"] = str(tmp_path)
    return subprocess.run(
        [sys.executable, "-I", str(target), *args],
        cwd=str(tmp_path),
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def test_act1_add_list_summary_exact_decimals(tmp_path: Path) -> None:
    db = str(tmp_path / "ledger.db")
    r1 = _run_cli(["--db", db, "add", "--date", "2027-01-02", "--amount", "0.10", "--category", "income", "--note", "a"], tmp_path)
    assert r1.returncode == 0, r1.stderr
    r2 = _run_cli(["--db", db, "add", "--date", "2027-01-02", "--amount", "0.20", "--category", "income"], tmp_path)
    assert r2.returncode == 0, r2.stderr
    r3 = _run_cli(["--db", db, "add", "--date", "2027-01-03", "--amount", "-0.05", "--category", "food", "--note", "snack"], tmp_path)
    assert r3.returncode == 0, r3.stderr

    listed = _run_cli(["--db", db, "list"], tmp_path)
    assert listed.returncode == 0, listed.stderr
    items = json.loads(listed.stdout)
    assert len(items) == 3
    assert [i["date"] for i in items] == ["2027-01-02", "2027-01-02", "2027-01-03"]

    summ = _run_cli(["--db", db, "summary"], tmp_path)
    assert summ.returncode == 0, summ.stderr
    data = json.loads(summ.stdout)
    assert data["income"] == "0.30"
    assert data["expense"] == "-0.05"
    assert data["total"] == "0.25"
    assert data["by_category"]["income"] == "0.30"
    assert data["by_category"]["food"] == "-0.05"
    assert data["count"] == 3


def test_act1_validation_rejects_zero_and_bad_date(tmp_path: Path) -> None:
    db = str(tmp_path / "ledger.db")
    rz = _run_cli(["--db", db, "add", "--date", "2027-01-02", "--amount", "0", "--category", "food"], tmp_path)
    assert rz.returncode == 2, (rz.returncode, rz.stderr)
    assert rz.stderr.strip(), "expected stderr diagnostic for zero amount"
    assert "can't open file" not in rz.stderr.lower(), rz.stderr
    rd = _run_cli(["--db", db, "add", "--date", "2027-99-99", "--amount", "-1.00", "--category", "food"], tmp_path)
    assert rd.returncode == 2, (rd.returncode, rd.stderr)
    assert rd.stderr.strip(), "expected stderr diagnostic for invalid date"
    assert "can't open file" not in rd.stderr.lower(), rd.stderr


def test_act1_csv_import_atomic_and_export_roundtrip(tmp_path: Path) -> None:
    db = str(tmp_path / "ledger.db")
    good_csv = tmp_path / "good.csv"
    with good_csv.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "amount", "category", "note"])
        w.writerow(["2027-01-05", "100.00", "salary", "pay"])
        w.writerow(["2027-01-06", "-12.50", "food", "lunch"])

    imp = _run_cli(["--db", db, "import-csv", str(good_csv)], tmp_path)
    assert imp.returncode == 0, imp.stderr
    assert json.loads(imp.stdout)["imported"] == 2

    # Malformed second row must roll back atomically (no partial commit).
    bad_csv = tmp_path / "bad.csv"
    with bad_csv.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "amount", "category", "note"])
        w.writerow(["2027-01-07", "50.00", "bonus", "ok"])
        w.writerow(["not-a-date", "bad", "food", "oops"])
    imp_bad = _run_cli(["--db", db, "import-csv", str(bad_csv)], tmp_path)
    assert imp_bad.returncode == 2, (imp_bad.returncode, imp_bad.stderr)
    assert imp_bad.stderr.strip(), "expected stderr diagnostic for malformed CSV"
    assert "can't open file" not in imp_bad.stderr.lower(), imp_bad.stderr

    listed = json.loads(_run_cli(["--db", db, "list"], tmp_path).stdout)
    assert len(listed) == 2

    out_csv = tmp_path / "out.csv"
    exp = _run_cli(["--db", db, "export-csv", str(out_csv)], tmp_path)
    assert exp.returncode == 0, exp.stderr
    assert json.loads(exp.stdout)["exported"] == 2
    rows = list(csv.DictReader(out_csv.open("r", encoding="utf-8")))
    assert len(rows) == 2
    assert rows[0]["amount"] == "100.00"
    assert rows[1]["category"] == "food"
