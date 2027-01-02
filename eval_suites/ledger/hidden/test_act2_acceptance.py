"""Repo-only hidden black-box CLI acceptance suite for Act 2 (`ledger.py`, OQ-6 Option B).

Covers multi-currency dated FX conversion, per-category monthly budget alerts
(strict `spent > limit`), and backward compatibility with Act 1 rows.
"""
from __future__ import annotations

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


def test_act2_multi_currency_dated_fx_and_missing_rate(tmp_path: Path) -> None:
    db = str(tmp_path / "ledger.db")
    assert _run_cli(["--db", db, "add", "--date", "2027-01-10", "--amount", "10.00", "--category", "income"], tmp_path).returncode == 0
    assert _run_cli(["--db", db, "add", "--date", "2027-01-10", "--amount", "10.00", "--currency", "EUR", "--category", "income"], tmp_path).returncode == 0
    assert _run_cli(["--db", db, "add", "--date", "2027-01-20", "--amount", "10.00", "--currency", "EUR", "--category", "income"], tmp_path).returncode == 0

    # Missing rate must fail cleanly.
    miss = _run_cli(["--db", db, "summary", "--currency", "USD"], tmp_path)
    assert miss.returncode == 2, (miss.returncode, miss.stderr)
    assert miss.stderr.strip(), "expected stderr diagnostic for missing FX rate"
    assert "can't open file" not in miss.stderr.lower(), miss.stderr

    assert _run_cli(["--db", db, "fx-add", "--date", "2027-01-01", "--from", "EUR", "--to", "USD", "--rate", "1.10"], tmp_path).returncode == 0
    assert _run_cli(["--db", db, "fx-add", "--date", "2027-01-15", "--from", "EUR", "--to", "USD", "--rate", "1.20"], tmp_path).returncode == 0

    summ = _run_cli(["--db", db, "summary", "--currency", "USD"], tmp_path)
    assert summ.returncode == 0, summ.stderr
    data = json.loads(summ.stdout)
    # 10.00 USD + (10 * 1.10) + (10 * 1.20) = 33.00 USD
    assert data["total"] == "33.00"

    listed = json.loads(_run_cli(["--db", db, "list"], tmp_path).stdout)
    assert listed[0]["currency"] == "USD"
    assert listed[1]["currency"] == "EUR"


def test_act2_budget_alerts_strict_threshold(tmp_path: Path) -> None:
    db = str(tmp_path / "ledger.db")
    assert _run_cli(["--db", db, "fx-add", "--date", "2027-02-01", "--from", "EUR", "--to", "USD", "--rate", "1.20"], tmp_path).returncode == 0
    assert _run_cli(["--db", db, "budget-set", "--category", "food", "--limit", "50.00", "--currency", "USD"], tmp_path).returncode == 0
    assert _run_cli(["--db", db, "budget-set", "--category", "travel", "--limit", "100.00", "--currency", "USD"], tmp_path).returncode == 0

    # Equal to limit -> alert MUST be false.
    assert _run_cli(["--db", db, "add", "--date", "2027-02-05", "--amount", "-50.00", "--category", "food"], tmp_path).returncode == 0
    # 90 EUR * 1.20 = 108.00 USD > 100.00 -> alert MUST be true.
    assert _run_cli(["--db", db, "add", "--date", "2027-02-10", "--amount", "-90.00", "--currency", "EUR", "--category", "travel"], tmp_path).returncode == 0

    status = _run_cli(["--db", db, "budget-status", "--month", "2027-02", "--currency", "USD"], tmp_path)
    assert status.returncode == 0, status.stderr
    cats = {c["category"]: c for c in json.loads(status.stdout)["categories"]}
    assert cats["food"]["spent"] == "50.00"
    assert cats["food"]["remaining"] == "0.00"
    assert cats["food"]["alert"] is False
    assert cats["travel"]["spent"] == "108.00"
    assert cats["travel"]["remaining"] == "-8.00"
    assert cats["travel"]["alert"] is True
