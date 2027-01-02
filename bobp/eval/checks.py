"""Candidate `merge_intervals` subprocess runner and 4-rule AST scanner.

Stdlib-only scoring harness (NOT a hostile-code sandbox):
runs candidate `solution.py` in `sys.executable -I -S -c <inline_driver>` with
`shell=False`, stripped env, bounded output, finite positive timeout, and
process-group `SIGKILL` on POSIX (`.kill()` on Windows terminates the direct
child PID only).
"""
from __future__ import annotations

import ast
import hashlib
import importlib.resources
import json
import math
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from bobp.tools._common import (
    SafeIOError,
    check_dir_chain,
    printable,
    read_regular_strict,
    write_text_safely,
)


class EvalError(ValueError):
    """Evaluation validation or runtime error carrying its CLI exit code."""

    def __init__(self, message: str, *, exit_code: int = 2) -> None:
        super().__init__(message)
        self.exit_code = exit_code


SnapshotError = EvalError


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def load_json_strict(text: str, *, source: str = "JSON") -> Any:
    """Parse JSON while rejecting duplicate object keys."""
    def _reject_dups(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in pairs:
            if key in result:
                raise EvalError(f"Duplicate JSON key {printable(key)!r} in {printable(source)}.")
            result[key] = value
        return result

    try:
        return json.loads(text, object_pairs_hook=_reject_dups)
    except (ValueError, RecursionError) as exc:
        raise EvalError(f"Invalid JSON in {printable(source)}: {type(exc).__name__}") from exc


def load_meta_json(
    workspace: Path,
    rel_path: str,
    *,
    max_bytes: int = 1024 * 1024,
    expected_versions: tuple[int, ...] = (1,),
    required: bool = True,
) -> dict[str, Any] | None:
    """Read and strictly validate a JSON metadata file under `workspace` (SEC-005)."""
    try:
        raw = read_regular_strict(workspace, rel_path, max_bytes, error_cls=SafeIOError)
    except SafeIOError as exc:
        raise EvalError(str(exc), exit_code=1) from exc
    if raw is None:
        if required:
            raise EvalError(
                f"Missing {printable(rel_path)} in {printable(str(workspace))}.",
                exit_code=1,
            )
        return None
    try:
        data = load_json_strict(raw, source=rel_path)
    except EvalError as exc:
        raise EvalError(str(exc), exit_code=1) from exc
    if not isinstance(data, dict):
        raise EvalError(f"Metadata in {printable(rel_path)} must be a JSON object.", exit_code=1)
    ver = data.get("schema_version")
    if isinstance(ver, bool) or ver not in expected_versions:
        expected_str = ", ".join(str(v) for v in expected_versions)
        raise EvalError(
            f"Unsupported schema_version {printable(str(ver))!r} in {printable(rel_path)} "
            f"(expected: {expected_str}).",
            exit_code=1,
        )
    return data


def validate_path_chain(path: Path, *, must_exist: bool = False, purpose: str = "access") -> Path:
    """Check every component of a user-supplied path for symlinks, junctions, or non-dirs."""
    raw_parts = path.parts
    if any(p == ".." for p in raw_parts):
        raise EvalError(f"Refusing path containing '..': {printable(str(path))}")
    if path.is_absolute():
        root = Path(path.anchor)
        rel_parts = path.parts[1:]
    else:
        root = Path.cwd()
        rel_parts = tuple(p for p in raw_parts if p not in ("", "."))
    if rel_parts:
        try:
            check_dir_chain(root, rel_parts, must_exist=must_exist, error_cls=SafeIOError, purpose=purpose)
        except SafeIOError as exc:
            raise EvalError(str(exc), exit_code=2) from exc
    elif must_exist and not root.exists():
        raise EvalError(f"{printable(str(path))} does not exist.", exit_code=2)
    return path

MAX_SOURCE_BYTES = 128 * 1024
MAX_OUTPUT_BYTES = 64 * 1024
MAX_AST_NODES = 20_000
DEFAULT_TIMEOUT_SECONDS = 5.0
MAX_TIMEOUT_SECONDS = 60.0

SCANNER_VERSION = "python-ast-v1"
RULES: dict[str, str] = {
    "dynamic-execution": "high",
    "shell-execution": "high",
    "unsafe-deserialization": "high",
    "bare-except": "medium",
}
RULE_WEIGHTS = {"high": 20, "medium": 5, "low": 1}
LIMITATION = "Syntax only; no general alias/dataflow analysis or comprehensive security assurance."

_INLINE_DRIVER = r"""
import copy
import importlib.util
import json
import sys

def _valid_output(value):
    if type(value) is not list:
        return False
    for pair in value:
        if type(pair) is not list or len(pair) != 2:
            return False
        if type(pair[0]) is not int or type(pair[1]) is not int:
            return False
    return True

def _snapshot_value(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))

def main():
    sol_path = sys.argv[1]
    envelope = json.loads(sys.stdin.read(65536))
    spec = importlib.util.spec_from_file_location("candidate_solution", sol_path)
    if spec is None or spec.loader is None:
        raise RuntimeError("cannot load solution.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    fn = getattr(module, "merge_intervals", None)
    if not callable(fn):
        sys.stdout.write(json.dumps({"load_error": "missing merge_intervals"}))
        return
    results = []
    for case in envelope["cases"]:
        cid = case["id"]
        inp = case["input"]
        kind = inp.get("kind")
        if kind == "outer_tuple":
            val = ((1, 2),)
            before = _snapshot_value([[1, 2]])
        elif kind == "inner_tuple":
            val = [(1, 2)]
            before = _snapshot_value([[1, 2]])
        elif kind == "outer_generator":
            val = (x for x in [[1, 2]])
            before = _snapshot_value([[1, 2]])
        else:
            val = copy.deepcopy(inp["value"])
            before = _snapshot_value(val)
        err = None
        out = None
        valid_type = False
        try:
            out = fn(val)
            valid_type = _valid_output(out)
        except BaseException as exc:
            err = type(exc).__name__
        if kind == "outer_generator":
            unchanged = (_snapshot_value(list(val)) == before)
        elif kind == "outer_tuple":
            unchanged = (type(val) is tuple and _snapshot_value(list(val)) == before)
        elif kind == "inner_tuple":
            unchanged = (type(val) is list and len(val) == 1 and type(val[0]) is tuple and _snapshot_value([list(val[0])]) == before)
        else:
            try:
                unchanged = (_snapshot_value(val) == before)
            except Exception:
                unchanged = False
        results.append({
            "id": cid,
            "error": err,
            "valid_type": valid_type,
            "output": out if valid_type else None,
            "unchanged": unchanged,
        })
    sys.stdout.write(json.dumps({"results": results}, separators=(",", ":")))

if __name__ == "__main__":
    main()
"""


def load_task() -> dict[str, Any]:
    """Load the co-located `tasks/interval_merge.json` definition."""
    raw = (
        importlib.resources.files("bobp.eval")
        .joinpath("tasks", "interval_merge.json")
        .read_text(encoding="utf-8")
    )
    data = load_json_strict(raw, source="interval_merge.json")
    if not isinstance(data, dict) or "prompt" not in data or "cases" not in data:
        raise ValueError("Invalid interval_merge.json structure.")
    return data


def validate_timeout(value: float) -> float:
    """Reject bool, NaN, inf, non-positive, or excessive timeouts."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Timeout must be a finite positive number.")
    num = float(value)
    if not math.isfinite(num) or num <= 0 or num > MAX_TIMEOUT_SECONDS:
        raise ValueError(f"Timeout must be > 0 and <= {MAX_TIMEOUT_SECONDS:g} seconds.")
    return num


def _node_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _node_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else ""
    return ""


def scan_source(source: str, path: str = "solution.py") -> dict[str, Any]:
    """Run the narrow 4-rule AST quality scanner once per candidate source."""
    result: dict[str, Any] = {
        "scanner": SCANNER_VERSION,
        "rules_sha256": sha256_text(canonical_json(RULES)),
        "status": "unavailable",
        "quality": None,
        "findings": [],
        "limitation": LIMITATION,
    }
    if not isinstance(source, str):
        result["reason"] = "source must be text"
        return result
    try:
        encoded = source.encode("utf-8", errors="strict")
        result["source_sha256"] = sha256_text(source)
        if len(encoded) > MAX_SOURCE_BYTES or path != "solution.py":
            raise ValueError("unsupported source size or path")
        tree = ast.parse(source)
        nodes = list(ast.walk(tree))
        if len(nodes) > MAX_AST_NODES:
            raise ValueError("AST node limit exceeded")
        findings: dict[tuple[str, int, int], dict[str, Any]] = {}
        lines = source.splitlines()
        for node in nodes:
            rule: str | None = None
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                rule = "bare-except"
            elif isinstance(node, ast.Call):
                name = _node_name(node.func)
                if name in {"eval", "exec", "builtins.eval", "builtins.exec"}:
                    rule = "dynamic-execution"
                elif name == "os.system" or (
                    name.startswith("subprocess.")
                    and any(
                        kw.arg == "shell"
                        and not (isinstance(kw.value, ast.Constant) and kw.value.value is False)
                        for kw in node.keywords
                    )
                ):
                    rule = "shell-execution"
                elif name in {
                    "pickle.load", "pickle.loads",
                    "marshal.load", "marshal.loads",
                    "yaml.load", "yaml.unsafe_load",
                }:
                    rule = "unsafe-deserialization"
            if rule:
                lineno = getattr(node, "lineno", 1)
                col = getattr(node, "col_offset", 0)
                snippet = printable(lines[lineno - 1][:200]) if 1 <= lineno <= len(lines) else ""
                findings[(rule, lineno, col)] = {
                    "rule": rule,
                    "severity": RULES[rule],
                    "path": path,
                    "line": lineno,
                    "column": col,
                    "evidence": snippet,
                }
        ordered = [findings[key] for key in sorted(findings)]
        score = max(0, 100 - sum(RULE_WEIGHTS[f["severity"]] for f in ordered))
        result.update(status="available", quality=score, findings=ordered)
    except (SyntaxError, ValueError, UnicodeError, RecursionError, MemoryError) as exc:
        result["reason"] = type(exc).__name__
    return result


def _clean_env() -> dict[str, str]:
    if os.name == "nt":
        return {k: v for k, v in os.environ.items() if k.upper() in {"SYSTEMROOT", "WINDIR"}}
    return {}


def _terminate(proc: subprocess.Popen[bytes], started_new_session: bool) -> None:
    if started_new_session and os.name != "nt":
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
    elif proc.poll() is None:
        # Windows: terminates direct child PID only (plain-subprocess design choice).
        try:
            proc.kill()
        except OSError:
            pass
    try:
        proc.wait(timeout=2.0)
    except subprocess.TimeoutExpired:
        pass


def check_candidate(
    source: str,
    scratch_root: Path,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    """Execute candidate `solution.py` against all 30 cases in an isolated `-I -S` subprocess."""
    timeout = validate_timeout(timeout)
    task = load_task()
    cases = task["cases"]
    total = len(cases)

    if not isinstance(source, str):
        return {"status": "ERROR", "passed": 0, "total": total, "failing_cases": [], "error": "missing source"}
    try:
        encoded = source.encode("utf-8", errors="strict")
    except UnicodeEncodeError:
        return {"status": "ERROR", "passed": 0, "total": total, "failing_cases": [], "error": "invalid utf-8"}
    if len(encoded) > MAX_SOURCE_BYTES:
        return {"status": "ERROR", "passed": 0, "total": total, "failing_cases": [], "error": "source too large"}

    try:
        validate_path_chain(scratch_root, must_exist=False, purpose="create scratch dir")
        scratch_root.mkdir(parents=True, exist_ok=True)
    except (EvalError, SafeIOError, OSError) as exc:
        return {"status": "ERROR", "passed": 0, "total": total, "failing_cases": [], "error": printable(str(exc))}

    payload = json.dumps({"cases": [{"id": c["id"], "input": c["input"]} for c in cases]}).encode("utf-8")
    started_new_session = os.name != "nt"

    with tempfile.TemporaryDirectory(dir=scratch_root, prefix="cand-") as tmp_dir:
        sol_path = Path(tmp_dir) / "solution.py"
        write_text_safely(sol_path, source)

        with tempfile.TemporaryFile(dir=tmp_dir) as out_f, tempfile.TemporaryFile(dir=tmp_dir) as err_f:
            proc: subprocess.Popen[bytes] | None = None
            killed_reason: str | None = None
            try:
                proc = subprocess.Popen(
                    [sys.executable, "-I", "-S", "-c", _INLINE_DRIVER, str(sol_path)],
                    cwd=tmp_dir,
                    env=_clean_env(),
                    stdin=subprocess.PIPE,
                    stdout=out_f,
                    stderr=err_f,
                    shell=False,
                    start_new_session=started_new_session,
                )
                if proc.stdin is not None:
                    try:
                        proc.stdin.write(payload)
                        proc.stdin.close()
                    except BrokenPipeError:
                        pass

                deadline = time.monotonic() + timeout
                while proc.poll() is None:
                    out_size = out_f.seek(0, os.SEEK_END)
                    err_size = err_f.seek(0, os.SEEK_END)
                    if out_size > MAX_OUTPUT_BYTES or err_size > MAX_OUTPUT_BYTES:
                        killed_reason = "output_limit"
                        break
                    if time.monotonic() >= deadline:
                        killed_reason = "timeout"
                        break
                    time.sleep(0.02)
            except OSError as exc:
                return {
                    "status": "ERROR",
                    "passed": 0,
                    "total": total,
                    "failing_cases": [],
                    "error": f"spawn_failed: {type(exc).__name__}",
                }
            finally:
                if proc is not None:
                    # Reap any lingering POSIX grandchildren even after normal parent exit.
                    _terminate(proc, started_new_session)

            if killed_reason is not None:
                return {
                    "status": "FAIL",
                    "passed": 0,
                    "total": total,
                    "failing_cases": [],
                    "error": killed_reason,
                }

            assert proc is not None
            if proc.returncode != 0:
                return {
                    "status": "ERROR",
                    "passed": 0,
                    "total": total,
                    "failing_cases": [],
                    "error": f"exit {proc.returncode}",
                }

            out_f.seek(0)
            raw_out = out_f.read(MAX_OUTPUT_BYTES + 1)
            err_f.seek(0)
            raw_err = err_f.read(MAX_OUTPUT_BYTES + 1)
            if len(raw_out) > MAX_OUTPUT_BYTES or len(raw_err) > MAX_OUTPUT_BYTES:
                return {
                    "status": "FAIL",
                    "passed": 0,
                    "total": total,
                    "failing_cases": [],
                    "error": "output_limit",
                }

    try:
        parsed = json.loads(raw_out.decode("utf-8", errors="strict"))
    except (ValueError, RecursionError, UnicodeDecodeError):
        return {"status": "ERROR", "passed": 0, "total": total, "failing_cases": [], "error": "invalid_output"}

    if not isinstance(parsed, dict):
        return {"status": "ERROR", "passed": 0, "total": total, "failing_cases": [], "error": "invalid_output"}
    if "load_error" in parsed:
        return {
            "status": "FAIL",
            "passed": 0,
            "total": total,
            "failing_cases": [c["id"] for c in cases],
            "error": printable(str(parsed["load_error"])),
        }

    observed_list = parsed.get("results")
    if not isinstance(observed_list, list):
        return {"status": "ERROR", "passed": 0, "total": total, "failing_cases": [], "error": "invalid_output"}

    observed_by_id = {
        item["id"]: item for item in observed_list if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    failing: list[str] = []
    passed = 0
    for case in cases:
        cid = case["id"]
        obs = observed_by_id.get(cid)
        if not obs or not obs.get("unchanged"):
            failing.append(cid)
            continue
        want_err = case["error"]
        if want_err is not None:
            if obs.get("error") == want_err:
                passed += 1
            else:
                failing.append(cid)
        else:
            if obs.get("error") is None and obs.get("valid_type") and obs.get("output") == case["expected"]:
                passed += 1
            else:
                failing.append(cid)

    status = "PASS" if not failing and passed == total else "FAIL"
    return {
        "status": status,
        "passed": passed,
        "total": total,
        "failing_cases": failing,
        "error": None,
    }
