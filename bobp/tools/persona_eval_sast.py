"""Narrow syntax-based SAST, not a sandbox or comprehensive security claim."""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

from bobp.tools.persona_eval_benchmark import MAX_SOURCE_BYTES, canonical, digest, safe_read

VERSION = "python-ast-v1"
RULES = {"dynamic-execution": "high", "shell-execution": "high",
         "unsafe-deserialization": "high", "bare-except": "medium"}
LIMITATION = "Syntax only; no general alias/dataflow analysis or comprehensive security assurance."


def scan_source(source: str, path: str = "solution.py") -> dict[str, Any]:
    result: dict[str, Any] = {"scanner": VERSION, "rules_sha256": digest(canonical(RULES)),
                             "scanner_sha256": digest(safe_read(Path(__file__))),
                             "status": "unavailable", "quality": None, "findings": [],
                             "limitation": LIMITATION}
    if not isinstance(source, str):
        result["reason"] = "source must be text"
        return result
    try:
        encoded = source.encode("utf-8", errors="strict")
        result["source_sha256"] = digest(encoded)
        if len(encoded) > MAX_SOURCE_BYTES or path != "solution.py":
            raise ValueError("unsupported source size/path")
        tree = ast.parse(source)
        nodes = list(ast.walk(tree))
        if len(nodes) > 20000:
            raise ValueError("AST node limit exceeded")
        findings = {}
        for node in nodes:
            rule = None
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                rule = "bare-except"
            if isinstance(node, ast.Call):
                name = _name(node.func)
                if name in {"eval", "exec", "builtins.eval", "builtins.exec"}:
                    rule = "dynamic-execution"
                elif name == "os.system" or (name.startswith("subprocess.") and any(
                        k.arg == "shell" and not (isinstance(k.value, ast.Constant) and k.value.value is False)
                        for k in node.keywords)):
                    rule = "shell-execution"
                elif name in {"pickle.load", "pickle.loads", "marshal.load", "marshal.loads", "yaml.load", "yaml.unsafe_load"}:
                    rule = "unsafe-deserialization"
            if rule:
                key = (rule, node.lineno, node.col_offset)
                findings[key] = {"rule": rule, "severity": RULES[rule], "path": path,
                                 "line": node.lineno, "column": node.col_offset,
                                 "evidence": source.splitlines()[node.lineno - 1][:200]}
        result["findings"] = [findings[key] for key in sorted(findings)]
        weights = {"high": 20, "medium": 5, "low": 1}
        result.update(status="available", quality=max(0, 100 - sum(weights[f["severity"]] for f in findings.values())))
    except (SyntaxError, ValueError, UnicodeError, RecursionError, MemoryError) as exc:
        result["reason"] = type(exc).__name__
    return result


def _name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return _name(node.value) + "." + node.attr
    return ""


def scan_file(path: Path) -> dict[str, Any]:
    try:
        return scan_source(safe_read(path).decode("utf-8"), path.name)
    except (ValueError, UnicodeError):
        return {"scanner": VERSION, "status": "unavailable", "quality": None,
                "findings": [], "reason": "missing/unsafe source", "limitation": LIMITATION}
