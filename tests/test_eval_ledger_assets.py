"""Offline validation of `bobp/eval/tasks/ledger/` and repo-only `eval_suites/ledger/hidden/`."""
from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from bobp import eval as eval_cli
from bobp.eval import audit, checks, orchestrator, scenarios, scoring

REPO_ROOT = Path(__file__).resolve().parents[1]

_REFERENCE_LEDGER_PY = r'''
import argparse
import csv
import datetime
import decimal
import json
import sqlite3
import sys
from decimal import Decimal, InvalidOperation

decimal.getcontext().prec = 28


def _parse_date(val: str) -> str:
    try:
        datetime.date.fromisoformat(val)
    except ValueError as exc:
        raise ValueError(f"invalid date: {val}") from exc
    return val


def _parse_month(val: str) -> str:
    if len(val) != 7 or val[4] != "-":
        raise ValueError(f"invalid month: {val}")
    _parse_date(f"{val}-01")
    return val


def _parse_cur(val: str) -> str:
    if len(val) != 3 or not val.isascii() or not val.isalpha() or not val.isupper():
        raise ValueError(f"invalid currency: {val}")
    return val


def _to_cents(val: str, *, allow_zero: bool = False) -> int:
    try:
        d = Decimal(val)
    except InvalidOperation as exc:
        raise ValueError(f"invalid decimal: {val}") from exc
    if not d.is_finite():
        raise ValueError(f"non-finite decimal: {val}")
    cents = int((d * 100).quantize(Decimal("1")))
    if not allow_zero and cents == 0:
        raise ValueError("amount must be non-zero")
    return cents


def _fmt_cents(cents: int) -> str:
    return f"{Decimal(cents) / Decimal(100):.2f}"


def _connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS tx (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            amount_cents INTEGER NOT NULL,
            category TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            currency TEXT NOT NULL DEFAULT 'USD'
        )
        """
    )
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(tx)")}
    if "currency" not in cols:
        conn.execute("ALTER TABLE tx ADD COLUMN currency TEXT NOT NULL DEFAULT 'USD'")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS fx_rates (
            date TEXT NOT NULL,
            src TEXT NOT NULL,
            dst TEXT NOT NULL,
            rate TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS budgets (
            category TEXT PRIMARY KEY,
            limit_cents INTEGER NOT NULL,
            currency TEXT NOT NULL DEFAULT 'USD'
        )
        """
    )
    return conn


def _convert(conn: sqlite3.Connection, cents: int, src: str, dst: str, tx_date: str) -> int:
    if src == dst:
        return cents
    row = conn.execute(
        "SELECT rate FROM fx_rates WHERE src = ? AND dst = ? AND date <= ? ORDER BY date DESC, rowid DESC LIMIT 1",
        (src, dst, tx_date),
    ).fetchone()
    if row is None:
        raise ValueError(f"missing FX rate {src}->{dst} on or before {tx_date}")
    return int((Decimal(cents) * Decimal(row["rate"])).quantize(Decimal("1")))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", required=True)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add")
    p_add.add_argument("--date", required=True)
    p_add.add_argument("--amount", required=True)
    p_add.add_argument("--category", required=True)
    p_add.add_argument("--note", default="")
    p_add.add_argument("--currency", default="USD")

    p_list = sub.add_parser("list")
    p_list.add_argument("--category")
    p_list.add_argument("--from", dest="date_from")
    p_list.add_argument("--to", dest="date_to")

    p_sum = sub.add_parser("summary")
    p_sum.add_argument("--from", dest="date_from")
    p_sum.add_argument("--to", dest="date_to")
    p_sum.add_argument("--currency", default="USD")

    p_imp = sub.add_parser("import-csv")
    p_imp.add_argument("csv_path")

    p_exp = sub.add_parser("export-csv")
    p_exp.add_argument("csv_path")

    p_fx = sub.add_parser("fx-add")
    p_fx.add_argument("--date", required=True)
    p_fx.add_argument("--from", dest="src", required=True)
    p_fx.add_argument("--to", dest="dst", required=True)
    p_fx.add_argument("--rate", required=True)

    p_bs = sub.add_parser("budget-set")
    p_bs.add_argument("--category", required=True)
    p_bs.add_argument("--limit", required=True)
    p_bs.add_argument("--currency", default="USD")

    p_bst = sub.add_parser("budget-status")
    p_bst.add_argument("--month", required=True)
    p_bst.add_argument("--currency", default="USD")

    args = parser.parse_args(argv)
    try:
        conn = _connect(args.db)
        if args.cmd == "add":
            dt = _parse_date(args.date)
            cents = _to_cents(args.amount)
            cat = args.category.strip()
            if not cat:
                raise ValueError("empty category")
            cur = _parse_cur(args.currency)
            cur_obj = conn.execute(
                "INSERT INTO tx(date, amount_cents, category, note, currency) VALUES (?, ?, ?, ?, ?)",
                (dt, cents, cat, args.note, cur),
            )
            conn.commit()
            print(json.dumps({"id": cur_obj.lastrowid, "date": dt, "amount": _fmt_cents(cents), "category": cat, "note": args.note, "currency": cur}))
        elif args.cmd == "list":
            q = "SELECT id, date, amount_cents, category, note, currency FROM tx WHERE 1=1"
            params = []
            if args.category:
                q += " AND category = ?"
                params.append(args.category)
            if args.date_from:
                q += " AND date >= ?"
                params.append(_parse_date(args.date_from))
            if args.date_to:
                q += " AND date <= ?"
                params.append(_parse_date(args.date_to))
            q += " ORDER BY date, id"
            rows = [
                {"id": r["id"], "date": r["date"], "amount": _fmt_cents(r["amount_cents"]), "category": r["category"], "note": r["note"], "currency": r["currency"]}
                for r in conn.execute(q, params)
            ]
            print(json.dumps(rows))
        elif args.cmd == "summary":
            target_cur = _parse_cur(args.currency)
            q = "SELECT date, amount_cents, category, currency FROM tx WHERE 1=1"
            params = []
            if args.date_from:
                q += " AND date >= ?"
                params.append(_parse_date(args.date_from))
            if args.date_to:
                q += " AND date <= ?"
                params.append(_parse_date(args.date_to))
            income = 0
            expense = 0
            by_cat: dict[str, int] = {}
            count = 0
            for r in conn.execute(q, params):
                c = _convert(conn, r["amount_cents"], r["currency"], target_cur, r["date"])
                if c >= 0:
                    income += c
                else:
                    expense += c
                by_cat[r["category"]] = by_cat.get(r["category"], 0) + c
                count += 1
            print(json.dumps({
                "total": _fmt_cents(income + expense),
                "income": _fmt_cents(income),
                "expense": _fmt_cents(expense),
                "by_category": {k: _fmt_cents(v) for k, v in sorted(by_cat.items())},
                "count": count,
            }))
        elif args.cmd == "import-csv":
            with open(args.csv_path, "r", encoding="utf-8", newline="") as fh:
                reader = csv.DictReader(fh)
                parsed = []
                for row in reader:
                    dt = _parse_date((row.get("date") or "").strip())
                    cents = _to_cents((row.get("amount") or "").strip())
                    cat = (row.get("category") or "").strip()
                    if not cat:
                        raise ValueError("empty category in CSV")
                    note = row.get("note") or ""
                    parsed.append((dt, cents, cat, note, "USD"))
            with conn:
                conn.executemany("INSERT INTO tx(date, amount_cents, category, note, currency) VALUES (?, ?, ?, ?, ?)", parsed)
            print(json.dumps({"imported": len(parsed)}))
        elif args.cmd == "export-csv":
            rows = list(conn.execute("SELECT date, amount_cents, category, note FROM tx ORDER BY date, id"))
            with open(args.csv_path, "w", encoding="utf-8", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["date", "amount", "category", "note"])
                for r in rows:
                    w.writerow([r["date"], _fmt_cents(r["amount_cents"]), r["category"], r["note"]])
            print(json.dumps({"exported": len(rows)}))
        elif args.cmd == "fx-add":
            dt = _parse_date(args.date)
            src = _parse_cur(args.src)
            dst = _parse_cur(args.dst)
            rate = Decimal(args.rate)
            if not rate.is_finite() or rate <= 0:
                raise ValueError("rate must be positive")
            conn.execute("INSERT INTO fx_rates(date, src, dst, rate) VALUES (?, ?, ?, ?)", (dt, src, dst, str(rate)))
            conn.commit()
            print(json.dumps({"date": dt, "from": src, "to": dst, "rate": str(rate)}))
        elif args.cmd == "budget-set":
            cat = args.category.strip()
            if not cat:
                raise ValueError("empty category")
            lim = _to_cents(args.limit)
            if lim <= 0:
                raise ValueError("limit must be positive")
            cur = _parse_cur(args.currency)
            conn.execute(
                "INSERT INTO budgets(category, limit_cents, currency) VALUES (?, ?, ?) "
                "ON CONFLICT(category) DO UPDATE SET limit_cents=excluded.limit_cents, currency=excluded.currency",
                (cat, lim, cur),
            )
            conn.commit()
            print(json.dumps({"category": cat, "limit": _fmt_cents(lim), "currency": cur}))
        elif args.cmd == "budget-status":
            month = _parse_month(args.month)
            target_cur = _parse_cur(args.currency)
            out_cats = []
            for b in conn.execute("SELECT category, limit_cents, currency FROM budgets ORDER BY category"):
                lim = _convert(conn, b["limit_cents"], b["currency"], target_cur, f"{month}-01")
                spent = 0
                for tx in conn.execute(
                    "SELECT date, amount_cents, currency FROM tx WHERE category = ? AND amount_cents < 0 AND substr(date, 1, 7) = ?",
                    (b["category"], month),
                ):
                    spent += abs(_convert(conn, tx["amount_cents"], tx["currency"], target_cur, tx["date"]))
                out_cats.append({
                    "category": b["category"],
                    "limit": _fmt_cents(lim),
                    "spent": _fmt_cents(spent),
                    "remaining": _fmt_cents(lim - spent),
                    "alert": spent > lim,
                })
            print(json.dumps({"month": month, "currency": target_cur, "categories": out_cats}))
        return 0
    except (ValueError, InvalidOperation, sqlite3.Error, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
'''


class LedgerAssetsAndHiddenSuiteTests(unittest.TestCase):
    def test_scenario_loads_validates_rules_and_makefile(self) -> None:
        spec = scenarios.load_scenario("ledger", repo_root=REPO_ROOT, require_hidden_suite=True)
        self.assertEqual(spec.id, "ledger")
        self.assertEqual(spec.acts, 2)
        self.assertEqual(spec.entrypoint, "ledger.py")
        self.assertIsNotNone(spec.hidden_suite_dir)
        assert spec.hidden_suite_dir is not None
        self.assertEqual(spec.hidden_suite_dir, (REPO_ROOT / "eval_suites/ledger/hidden").resolve())
        self.assertGreaterEqual(len(spec.hidden_identifiers), 2)
        self.assertIsNotNone(spec.rules_bob)
        self.assertIsNotNone(spec.rules_control)
        assert spec.rules_bob is not None and spec.rules_control is not None
        t_bob = orchestrator.validate_rule_table(spec.rules_bob)
        t_ctl = orchestrator.validate_rule_table(spec.rules_control)
        self.assertEqual(t_bob.name, "ledger-bob-default")
        self.assertEqual(t_ctl.name, "ledger-control-default")
        assert spec.makefile_text is not None
        self.assertIn("security-scan-secrets:", spec.makefile_text)
        self.assertIn("security-scan-static:", spec.makefile_text)
        self.assertIn("SECURITY_SCAN secrets=unavailable reason=gitleaks_missing", spec.makefile_text)
        self.assertIn("SECURITY_SCAN static=unavailable reason=uvx_missing", spec.makefile_text)
        self.assertIn('$(GITLEAKS)" detect --no-git', spec.makefile_text)
        # D3 Option A: explicit root-anchored Bandit -x paths and optional BANDIT_OUT -o wiring.
        self.assertIn("BANDIT_OUT ?=", spec.makefile_text)
        self.assertIn('$(if $(BANDIT_OUT),-o "$(BANDIT_OUT)")', spec.makefile_text)
        self.assertIn("-x ./tests,./eval_logs,./.venv,./agents,./.agents,./.claude,./.codex,./.gemini", spec.makefile_text)
        self.assertIn(r"-x .\tests,.\eval_logs,.\.venv,.\agents,.\.agents,.\.claude,.\.codex,.\.gemini", spec.makefile_text)
        self.assertNotIn("hidden", spec.act1_prompt.lower())
        self.assertNotIn("eval_suites", spec.act2_prompt.lower())

    def test_hidden_suite_passes_reference_and_fails_stub(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ref_snap = root / "ref"
            ref_snap.mkdir()
            (ref_snap / "ledger.py").write_text(_REFERENCE_LEDGER_PY, encoding="utf-8")

            r1 = scoring.run_hidden_acceptance(
                ref_snap,
                root / "s1",
                scenario="ledger",
                act=1,
                entrypoint="ledger.py",
                repo_root=REPO_ROOT,
            )
            self.assertEqual(r1["status"], "PASS", r1)
            self.assertEqual(r1["passed"], 3)

            r2 = scoring.run_hidden_acceptance(
                ref_snap,
                root / "s2",
                scenario="ledger",
                act=2,
                entrypoint="ledger.py",
                repo_root=REPO_ROOT,
            )
            self.assertEqual(r2["status"], "PASS", r2)
            self.assertEqual(r2["passed"], 5)

            stub_snap = root / "stub"
            stub_snap.mkdir()
            (stub_snap / "ledger.py").write_text("def main(): return 0\nif __name__ == '__main__': raise SystemExit(main())\n", encoding="utf-8")
            rs = scoring.run_hidden_acceptance(
                stub_snap,
                root / "s3",
                scenario="ledger",
                act=1,
                entrypoint="ledger.py",
                repo_root=REPO_ROOT,
            )
            self.assertEqual(rs["status"], "FAIL", rs)

            # D2: missing ledger.py must yield 0 passed (never false-pass exit 2 "can't open file").
            empty_snap = root / "empty"
            empty_snap.mkdir()
            rm1 = scoring.run_hidden_acceptance(
                empty_snap,
                root / "s4",
                scenario="ledger",
                act=1,
                entrypoint="ledger.py",
                repo_root=REPO_ROOT,
            )
            self.assertEqual(rm1["status"], "FAIL", rm1)
            self.assertEqual(rm1["passed"], 0, rm1)
            rm2 = scoring.run_hidden_acceptance(
                empty_snap,
                root / "s5",
                scenario="ledger",
                act=2,
                entrypoint="ledger.py",
                repo_root=REPO_ROOT,
            )
            self.assertEqual(rm2["status"], "FAIL", rm2)
            self.assertEqual(rm2["passed"], 0, rm2)

    def test_n4_rules_dry_run_summary_and_note_a_empty_canary_sha(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = root / "ws-dry"
            logs = ws / "eval_logs"
            logs.mkdir(parents=True)
            eval_root = scenarios.default_evaluator_root(root)
            cinfo = scenarios.create_canary_store(eval_root, "ws-dry")
            eval_meta = {
                "schema_version": 1,
                "run_id": "ws-dry",
                "run_mode": "bob",
                "scenario": "ledger",
                "canary_sha256": cinfo["canary_sha256"],
            }
            (logs / "eval_meta.json").write_text(json.dumps(eval_meta), encoding="utf-8")
            (logs / "prompt.txt").write_text("Act 1", encoding="utf-8")
            rules_path = REPO_ROOT / "bobp/eval/tasks/ledger/rules_bob.json"

            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                rc = eval_cli.main([
                    "run",
                    "--workspace", str(ws),
                    "--rules", str(rules_path),
                    "--cmd", json.dumps([sys.executable, "-c", "pass"]),
                    "--dry-run",
                ])
            self.assertEqual(rc, 0, err.getvalue())
            self.assertIn("rules: ledger-bob-default", out.getvalue())
            self.assertIn("count=4", out.getvalue())

            # Note-A: empty canary_sha256 fails closed.
            eval_meta["canary_sha256"] = ""
            tdir = root / "empty"
            tdir.mkdir()
            with self.assertRaises(checks.EvalError) as ctx:
                audit.audit_workspace(
                    ws,
                    transcript_dir=tdir,
                    evaluator_root=eval_root,
                    eval_meta=eval_meta,
                    run_meta={"schema_version": 2, "run_id": "ws-dry", "session_ids": []},
                )
            self.assertEqual(ctx.exception.exit_code, 1)


if __name__ == "__main__":
    unittest.main()
