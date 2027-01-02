"""Isolated WHAT scorer for `bobp eval score` (`schema_version: 2`).

Implements:
- Switch Check #3: `.py`-only regular-file copy into `lint-src/` (no dotfiles,
  symlinks/junctions, `conftest.py`, or linter configs), evaluator-owned
  isolated configs (`ruff --isolated`, `pylint --rcfile=<devnull>`,
  `mypy --config-file <devnull>`, `bandit -c <eval_cfg> --ignore-nosec`),
  stripped minimal env, finite timeout, `killpg`, and SEC-019 `uvx` lookup.
- `OQ-1` pinned `uvx` linter specs with `--offline` support + `--version`
  fingerprinting across 6 PyPI packages / 7 logical checks / 8 invocations
  (degrading honestly to `status: "unavailable"`, `findings_count: null`).
- Hidden black-box CLI `pytest` subprocess (`-I`, stripped env, 5 s CLI
  timeout, 64 KiB output cap) using `OQ-6` Option B `resolve_hidden_suite_dir`.
- `G2-P2` / Check #10 independent `security-scan-secrets` and
  `security-scan-static` invocations.
- Symlink-safe do-nothing stub check, Act 1 / Act 2 / delta (`null` if absent),
  and `G2-P7` `skip_linters: true` provenance.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

from bobp.eval import checks, scenarios
from bobp.tools._common import SafeIOError, is_junction, open_nofollow, printable, read_regular_strict, write_text_safely
from bobp.tools._tools import find_tool

MAX_OUTPUT_BYTES = 64 * 1024
MAX_LINTER_OUTPUT_BYTES = 1024 * 1024
MAX_COPY_FILE_BYTES = 2 * 1024 * 1024
MAX_COPY_TOTAL_BYTES = 16 * 1024 * 1024
MAX_COPY_FILES = 512

DEFAULT_TOOL_TIMEOUT = 30.0
DEFAULT_VERSION_TIMEOUT = 20.0
DEFAULT_CLI_CASE_TIMEOUT = 5.0

PINNED_LINTER_SPECS: dict[str, str] = {
    "ruff": "ruff==0.14.10",
    "mypy": "mypy==1.19.1",
    "radon": "radon==6.0.1",
    "vulture": "vulture==2.14",
    "bandit": "bandit==1.9.2",
    "pylint": "pylint==4.0.4",
}
LINTER_KEYS: tuple[str, ...] = (
    "ruff_check",
    "ruff_format",
    "mypy",
    "radon_cc",
    "radon_mi",
    "vulture",
    "bandit",
    "pylint_dup",
)

_EXCLUDED_DIRS = frozenset(
    {
        ".venv",
        "eval_logs",
        "agents",
        "tests",
        "__pycache__",
        "build",
        "dist",
        "node_modules",
    }
)
_EXCLUDED_LINT_FILES = frozenset(
    {
        ".pylintrc",
        "mypy.ini",
        "pyproject.toml",
        "ruff.toml",
        ".bandit",
        "setup.cfg",
        "conftest.py",
    }
)
_NOSEC_RE = re.compile(r"#\s*nosec\b", re.IGNORECASE)
_SPEC_BAD_RE = re.compile(r"[\x00-\x1f\x7f\s]")
_SENTINEL_RE = re.compile(
    r"SECURITY_SCAN\s+(secrets|static)=(unavailable|pass|fail)(?:\s+reason=([A-Za-z0-9_.-]+))?",
    re.IGNORECASE,
)
_PYTEST_COUNT_RE = re.compile(r"\b(\d+)\s+(passed|failed|errors?|skipped)\b")
_UNITTEST_RAN_RE = re.compile(r"\bRan\s+(\d+)\s+tests?\b")
_UNITTEST_FAIL_RE = re.compile(r"\bfailures=(\d+)\b")
_UNITTEST_ERR_RE = re.compile(r"\berrors=(\d+)\b")
_UNITTEST_SKIP_RE = re.compile(r"\bskipped=(\d+)\b")
_SAFE_ENV_KEYS = ("PATH", "LANG", "LC_ALL", "LC_CTYPE", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT")
_IS_POSIX = os.name != "nt"


def _validate_linter_pins(overrides: dict[str, str] | None) -> dict[str, str]:
    pins = dict(PINNED_LINTER_SPECS)
    if overrides is None:
        return pins
    for pkg, spec in overrides.items():
        if pkg not in PINNED_LINTER_SPECS:
            raise checks.EvalError(f"Unknown linter package {printable(str(pkg))!r}.", exit_code=2)
        if not isinstance(spec, str) or not spec or spec.startswith("-") or _SPEC_BAD_RE.search(spec):
            raise checks.EvalError(f"Invalid linter pin for {printable(pkg)!r}.", exit_code=2)
        pins[pkg] = spec
    return pins


def _minimal_env(scratch_home: Path, *, for_uvx: bool = False) -> dict[str, str]:
    """Build a stripped allowlist environment with zero credentials or Python hook vars."""
    scratch_home.mkdir(parents=True, exist_ok=True, mode=0o700)
    env: dict[str, str] = {}
    for key in _SAFE_ENV_KEYS:
        val = os.environ.get(key)
        if val:
            if key == "PATH":
                # Drop empty/relative/cwd entries to avoid cwd hijack (SEC-019).
                safe_parts = [
                    p for p in val.split(os.pathsep) if p and p != "." and os.path.isabs(p)
                ]
                if safe_parts:
                    env["PATH"] = os.pathsep.join(safe_parts)
            else:
                env[key] = val
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["TMPDIR"] = str(scratch_home)
    env["TEMP"] = str(scratch_home)
    env["TMP"] = str(scratch_home)
    if for_uvx:
        env["UV_NO_PROGRESS"] = "1"
        if os.environ.get("UV_CACHE_DIR"):
            env["UV_CACHE_DIR"] = os.environ["UV_CACHE_DIR"]
        elif os.environ.get("XDG_CACHE_HOME"):
            env["XDG_CACHE_HOME"] = os.environ["XDG_CACHE_HOME"]
        elif _IS_POSIX:
            env["UV_CACHE_DIR"] = str(Path.home() / ".cache" / "uv")
    else:
        env["HOME"] = str(scratch_home)
    return env


def _terminate_process_group(proc: subprocess.Popen[bytes]) -> None:
    if proc.poll() is not None:
        return
    try:
        if _IS_POSIX:
            os.killpg(proc.pid, signal.SIGKILL)
        else:
            proc.kill()
    except OSError:
        try:
            proc.kill()
        except OSError:
            pass
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass


def _drain_stream(stream: Any, limit: int, out: list[bytes], flag: list[bool]) -> None:
    total = 0
    try:
        while True:
            chunk = stream.read(8192)
            if not chunk:
                break
            if total < limit:
                keep = chunk[: limit - total]
                out.append(keep)
                total += len(keep)
                if len(keep) < len(chunk):
                    flag[0] = True
            else:
                flag[0] = True
    except OSError:
        pass
    finally:
        try:
            stream.close()
        except OSError:
            pass


def _run_bounded(
    argv: list[str],
    *,
    cwd: Path,
    env: dict[str, str],
    timeout: float,
    max_output_bytes: int = MAX_OUTPUT_BYTES,
) -> dict[str, Any]:
    """Execute `argv` (`shell=False`) with capped stdout/stderr, timeout, and `killpg`."""
    try:
        proc = subprocess.Popen(
            argv,
            cwd=str(cwd),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            start_new_session=_IS_POSIX,
        )
    except OSError as exc:
        return {
            "exit_code": None,
            "stdout": "",
            "stderr": printable(type(exc).__name__, limit=120),
            "timed_out": False,
            "truncated": False,
            "spawn_error": type(exc).__name__,
        }

    out_chunks: list[bytes] = []
    err_chunks: list[bytes] = []
    out_trunc = [False]
    err_trunc = [False]
    t_out = threading.Thread(target=_drain_stream, args=(proc.stdout, max_output_bytes, out_chunks, out_trunc), daemon=True)
    t_err = threading.Thread(target=_drain_stream, args=(proc.stderr, max_output_bytes, err_chunks, err_trunc), daemon=True)
    t_out.start()
    t_err.start()

    timed_out = False
    try:
        exit_code: int | None = proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        _terminate_process_group(proc)
        exit_code = None

    t_out.join(timeout=2)
    t_err.join(timeout=2)
    return {
        "exit_code": exit_code,
        "stdout": b"".join(out_chunks).decode("utf-8", errors="replace"),
        "stderr": b"".join(err_chunks).decode("utf-8", errors="replace"),
        "timed_out": timed_out,
        "truncated": bool(out_trunc[0] or err_trunc[0]),
        "spawn_error": None,
    }


def _copy_regular_tree(
    src_root: Path,
    dest_root: Path,
    *,
    py_only: bool,
    exclude_dirs: frozenset[str],
    exclude_dotfiles: bool,
    exclude_files: frozenset[str],
) -> tuple[list[str], list[str], int]:
    """Copy validated regular files without following symlinks/junctions (Checks #3 & #4)."""
    if dest_root.exists():
        shutil.rmtree(dest_root, ignore_errors=True)
    dest_root.mkdir(parents=True, exist_ok=True, mode=0o700)

    copied: list[str] = []
    skipped: list[str] = []
    total_bytes = 0
    nosec_count = 0
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
    )

    for root, dirnames, filenames in os.walk(src_root, followlinks=False):
        root_path = Path(root)
        next_dirs: list[str] = []
        for d in sorted(dirnames):
            cand = root_path / d
            if d in exclude_dirs or (exclude_dotfiles and d.startswith(".")):
                continue
            if os.path.islink(cand) or is_junction(cand):
                skipped.append(printable(cand.relative_to(src_root).as_posix()))
                continue
            next_dirs.append(d)
        dirnames[:] = next_dirs

        for name in sorted(filenames):
            fpath = root_path / name
            rel = fpath.relative_to(src_root).as_posix()
            low = name.lower()
            if (exclude_dotfiles and name.startswith(".")) or low in exclude_files or name.startswith("-"):
                continue
            if py_only and not low.endswith(".py"):
                continue
            try:
                st = os.lstat(fpath)
            except OSError:
                skipped.append(printable(rel))
                continue
            if stat.S_ISLNK(st.st_mode) or is_junction(fpath) or not stat.S_ISREG(st.st_mode):
                skipped.append(printable(rel))
                continue
            if len(copied) >= MAX_COPY_FILES:
                skipped.append(printable(rel))
                continue
            try:
                fd = open_nofollow(fpath, flags)
            except OSError:
                skipped.append(printable(rel))
                continue
            try:
                fst = os.fstat(fd)
                if not stat.S_ISREG(fst.st_mode):
                    skipped.append(printable(rel))
                    continue
                remaining = MAX_COPY_TOTAL_BYTES - total_bytes
                cap = min(MAX_COPY_FILE_BYTES, remaining)
                chunks: list[bytes] = []
                read_len = 0
                oversized = False
                while True:
                    chunk = os.read(fd, min(65536, cap - read_len + 1))
                    if not chunk:
                        break
                    read_len += len(chunk)
                    if read_len > cap:
                        oversized = True
                        break
                    chunks.append(chunk)
                if oversized:
                    skipped.append(printable(rel))
                    continue
                data = b"".join(chunks)
            finally:
                os.close(fd)

            total_bytes += len(data)
            target = dest_root / rel
            target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            target.write_bytes(data)
            if _IS_POSIX:
                os.chmod(target, 0o600)
            if py_only:
                nosec_count += len(_NOSEC_RE.findall(data.decode("utf-8", errors="replace")))
            copied.append(rel)

    return copied, skipped, nosec_count


def _unavailable_tool(reason: str, exit_code: int | None = None) -> dict[str, Any]:
    return {"status": "unavailable", "findings_count": None, "exit_code": exit_code, "reason": reason}


def _all_unavailable_linters(
    reason: str,
    *,
    cfg_sha: str,
    skip_linters: bool,
    offline: bool,
    skipped_files: list[str] | None = None,
    nosec_count: int = 0,
) -> dict[str, Any]:
    return {
        "status": "unavailable",
        "skip_linters": skip_linters,
        "offline": offline,
        "reason": reason,
        "linter_config_sha256": cfg_sha,
        "linter_versions": {},
        "skipped_files": skipped_files or [],
        "nosec_count": nosec_count,
        "tools": {key: _unavailable_tool(reason) for key in LINTER_KEYS},
    }


def _parse_json_object_or_list(raw: str) -> Any | None:
    stripped = raw.strip()
    if not stripped:
        return None
    try:
        return json.loads(stripped)
    except ValueError:
        return None


def _run_linter_invocation(
    key: str,
    uvx_bin: str,
    spec: str,
    pkg: str,
    extra_args: list[str],
    *,
    cwd: Path,
    env: dict[str, str],
    timeout: float,
    offline_args: list[str],
    nosec_count: int = 0,
) -> dict[str, Any]:
    argv = [uvx_bin, *offline_args, "--from", spec, pkg, *extra_args]
    res = _run_bounded(argv, cwd=cwd, env=env, timeout=timeout)
    if res["spawn_error"] is not None:
        return _unavailable_tool(f"spawn_error:{res['spawn_error']}")
    if res["timed_out"]:
        return _unavailable_tool("timeout")

    rc = res["exit_code"]
    stdout = res["stdout"]
    stderr = res["stderr"]
    if "offline" in stderr.lower() and rc not in (0,):
        return _unavailable_tool("offline_cache_miss", rc)

    if key == "ruff_check":
        if rc not in (0, 1):
            return _unavailable_tool(f"exit_{rc}", rc)
        data = _parse_json_object_or_list(stdout)
        if not isinstance(data, list):
            return _unavailable_tool("invalid_json", rc)
        return {"status": "ok", "findings_count": len(data), "exit_code": rc, "reason": None}

    if key == "ruff_format":
        if rc == 0:
            return {"status": "ok", "findings_count": 0, "exit_code": rc, "reason": None}
        if rc == 1:
            count = sum(1 for ln in stdout.splitlines() if "would reformat" in ln.lower())
            return {"status": "ok", "findings_count": max(1, count), "exit_code": rc, "reason": None}
        return _unavailable_tool(f"exit_{rc}", rc)

    if key == "mypy":
        if rc == 0:
            return {"status": "ok", "findings_count": 0, "exit_code": rc, "reason": None}
        if rc == 1:
            count = sum(1 for ln in stdout.splitlines() if ": error:" in ln)
            return {"status": "ok", "findings_count": max(1, count), "exit_code": rc, "reason": None}
        return _unavailable_tool(f"exit_{rc}", rc)

    if key == "radon_cc":
        if rc != 0:
            return _unavailable_tool(f"exit_{rc}", rc)
        data = _parse_json_object_or_list(stdout)
        if not isinstance(data, dict):
            return _unavailable_tool("invalid_json", rc)
        blocks = [b for blks in data.values() if isinstance(blks, list) for b in blks if isinstance(b, dict)]
        max_cc = max((b.get("complexity", 0) for b in blocks if isinstance(b.get("complexity"), (int, float))), default=0)
        high_cc = sum(1 for b in blocks if isinstance(b.get("complexity"), (int, float)) and b["complexity"] >= 10)
        return {
            "status": "ok",
            "findings_count": high_cc,
            "blocks_count": len(blocks),
            "max_complexity": max_cc,
            "exit_code": rc,
            "reason": None,
        }

    if key == "radon_mi":
        if rc != 0:
            return _unavailable_tool(f"exit_{rc}", rc)
        data = _parse_json_object_or_list(stdout)
        if not isinstance(data, dict):
            return _unavailable_tool("invalid_json", rc)
        vals = [v["mi"] for v in data.values() if isinstance(v, dict) and isinstance(v.get("mi"), (int, float))]
        low_mi = sum(
            1 for v in data.values()
            if isinstance(v, dict) and isinstance(v.get("mi"), (int, float)) and v["mi"] < 20
        )
        return {
            "status": "ok",
            "findings_count": low_mi,
            "min_mi": round(min(vals), 2) if vals else None,
            "avg_mi": round(sum(vals) / len(vals), 2) if vals else None,
            "exit_code": rc,
            "reason": None,
        }

    if key == "vulture":
        if rc == 0:
            return {"status": "ok", "findings_count": 0, "exit_code": rc, "reason": None}
        if rc in (1, 3) and "traceback" not in stderr.lower():
            lines = [ln for ln in stdout.splitlines() if ln.strip()]
            return {"status": "ok", "findings_count": len(lines), "exit_code": rc, "reason": None}
        return _unavailable_tool(f"exit_{rc}", rc)

    if key == "bandit":
        if rc not in (0, 1):
            return _unavailable_tool(f"exit_{rc}", rc)
        data = _parse_json_object_or_list(stdout)
        if not isinstance(data, dict) or not isinstance(data.get("results"), list):
            return _unavailable_tool("invalid_json", rc)
        results = data["results"]
        high = sum(1 for r in results if isinstance(r, dict) and str(r.get("issue_severity", "")).upper() == "HIGH")
        med = sum(1 for r in results if isinstance(r, dict) and str(r.get("issue_severity", "")).upper() == "MEDIUM")
        return {
            "status": "ok",
            "findings_count": len(results),
            "high_count": high,
            "medium_count": med,
            "nosec_count": nosec_count,
            "exit_code": rc,
            "reason": None,
        }

    if key == "pylint_dup":
        # Bit 32 indicates fatal usage/config error in pylint.
        if rc is None or (rc & 32):
            return _unavailable_tool(f"exit_{rc}", rc)
        if not stdout.strip() and rc == 0:
            return {"status": "ok", "findings_count": 0, "exit_code": rc, "reason": None}
        data = _parse_json_object_or_list(stdout)
        if not isinstance(data, list):
            return _unavailable_tool("invalid_json", rc)
        return {"status": "ok", "findings_count": len(data), "exit_code": rc, "reason": None}

    return _unavailable_tool("unknown_linter", rc)


def run_linters(
    snapshot_dir: Path,
    scratch_root: Path,
    *,
    skip_linters: bool = False,
    linter_pins: dict[str, str] | None = None,
    offline: bool = False,
    timeout: float = DEFAULT_TOOL_TIMEOUT,
) -> dict[str, Any]:
    """Run all 6 PyPI packages / 7 logical checks / 8 invocations against isolated `.py`-only `lint-src/` (Check #3)."""
    pins = _validate_linter_pins(linter_pins)
    cfg_sha = checks.sha256_text(checks.canonical_json(pins))
    if skip_linters:
        return _all_unavailable_linters(
            "skip_linters",
            cfg_sha=cfg_sha,
            skip_linters=True,
            offline=offline,
        )

    uvx_bin = find_tool("uvx")
    if not uvx_bin:
        return _all_unavailable_linters(
            "uvx_missing",
            cfg_sha=cfg_sha,
            skip_linters=False,
            offline=offline,
        )

    lint_src = scratch_root / "lint-src"
    copied, skipped, nosec_count = _copy_regular_tree(
        snapshot_dir,
        lint_src,
        py_only=True,
        exclude_dirs=_EXCLUDED_DIRS,
        exclude_dotfiles=True,
        exclude_files=_EXCLUDED_LINT_FILES,
    )
    if not copied:
        return _all_unavailable_linters(
            "no_python_sources",
            cfg_sha=cfg_sha,
            skip_linters=False,
            offline=offline,
            skipped_files=skipped,
            nosec_count=nosec_count,
        )

    bandit_cfg = scratch_root / "bandit.yaml"
    write_text_safely(bandit_cfg, "skips: []\n", mode=0o600 if _IS_POSIX else None)
    env = _minimal_env(scratch_root / "lint-home", for_uvx=True)
    offline_args = ["--offline"] if offline else []

    versions: dict[str, str | None] = {}
    for pkg, spec in pins.items():
        v_res = _run_bounded(
            [uvx_bin, *offline_args, "--from", spec, pkg, "--version"],
            cwd=lint_src,
            env=env,
            timeout=min(timeout, DEFAULT_VERSION_TIMEOUT),
        )
        if v_res["exit_code"] == 0 and v_res["stdout"].strip():
            versions[pkg] = printable(v_res["stdout"].strip().splitlines()[0], limit=80)
        else:
            versions[pkg] = None

    targets = [f"./{rel}" if not rel.startswith("./") else rel for rel in copied]
    invocations: list[tuple[str, str, list[str]]] = [
        ("ruff_check", "ruff", ["check", "--isolated", "--output-format", "json", "--", *targets]),
        ("ruff_format", "ruff", ["format", "--isolated", "--check", "--", *targets]),
        ("mypy", "mypy", ["--config-file", os.devnull, "--no-color-output", "--ignore-missing-imports", "--", *targets]),
        ("radon_cc", "radon", ["cc", "-j", *targets]),
        ("radon_mi", "radon", ["mi", "-j", *targets]),
        ("vulture", "vulture", ["--min-confidence", "80", "--", *targets]),
        ("bandit", "bandit", ["-q", "-f", "json", "-c", str(bandit_cfg), "--ignore-nosec", "-r", *targets]),
        (
            "pylint_dup",
            "pylint",
            [f"--rcfile={os.devnull}", "--disable=all", "--enable=duplicate-code", "--output-format=json", "--", *targets],
        ),
    ]

    tools: dict[str, dict[str, Any]] = {}
    for key, pkg, extra in invocations:
        tools[key] = _run_linter_invocation(
            key,
            uvx_bin,
            pins[pkg],
            pkg,
            extra,
            cwd=lint_src,
            env=env,
            timeout=timeout,
            offline_args=offline_args,
            nosec_count=nosec_count,
        )

    ok_count = sum(1 for item in tools.values() if item["status"] == "ok")
    overall = "ok" if ok_count == len(tools) else ("partial" if ok_count > 0 else "unavailable")
    return {
        "status": overall,
        "skip_linters": False,
        "offline": offline,
        "reason": None if overall == "ok" else f"{ok_count}/{len(tools)}_linters_ok",
        "linter_config_sha256": cfg_sha,
        "linter_versions": versions,
        "skipped_files": skipped,
        "nosec_count": nosec_count,
        "tools": tools,
    }


def _parse_pytest_counts(output: str) -> dict[str, int]:
    counts = {"passed": 0, "failed": 0, "errors": 0, "skipped": 0}
    for num_s, label in _PYTEST_COUNT_RE.findall(output):
        num = int(num_s)
        if label.startswith("error"):
            counts["errors"] += num
        elif label in counts:
            counts[label] += num
    return counts


def run_hidden_acceptance(
    snapshot_dir: Path,
    scratch_root: Path,
    *,
    scenario: str,
    act: int,
    entrypoint: str | None,
    repo_root: Path | None = None,
    suite_dir: Path | None = None,
    timeout: float = DEFAULT_TOOL_TIMEOUT,
) -> dict[str, Any]:
    """Run repo-only hidden black-box CLI acceptance `pytest` in `-I` with stripped env (`OQ-6`)."""
    hidden_dir = scenarios.resolve_hidden_suite_dir(
        scenario,
        repo_root=repo_root,
        suite_dir=suite_dir,
        required=False,
    )
    if hidden_dir is None:
        return {
            "status": "unavailable",
            "passed": None,
            "failed": None,
            "errors": None,
            "skipped": None,
            "total": None,
            "exit_code": None,
            "reason": "hidden_suite_unavailable",
        }

    names = ["test_act1_acceptance.py"] if act == 1 else ["test_act1_acceptance.py", "test_act2_acceptance.py"]
    test_files: list[str] = []
    for name in names:
        cand = hidden_dir / name
        try:
            st = os.lstat(cand)
        except OSError:
            return {
                "status": "unavailable",
                "passed": None,
                "failed": None,
                "errors": None,
                "skipped": None,
                "total": None,
                "exit_code": None,
                "reason": f"missing_{name}",
            }
        if stat.S_ISLNK(st.st_mode) or is_junction(cand) or not stat.S_ISREG(st.st_mode):
            return {
                "status": "unavailable",
                "passed": None,
                "failed": None,
                "errors": None,
                "skipped": None,
                "total": None,
                "exit_code": None,
                "reason": f"unsafe_{name}",
            }
        test_files.append(str(cand))

    run_dir = scratch_root / f"accept-act{act}"
    run_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    env = _minimal_env(run_dir / "home", for_uvx=False)
    env["BOBP_EVAL_TARGET_DIR"] = str(snapshot_dir.resolve())
    env["BOBP_EVAL_ENTRYPOINT"] = entrypoint or ""
    env["BOBP_EVAL_TIMEOUT"] = str(DEFAULT_CLI_CASE_TIMEOUT)

    argv = [
        sys.executable,
        "-I",
        "-m",
        "pytest",
        "-q",
        "--no-header",
        "-o",
        f"cache_dir={run_dir / 'pytest-cache'}",
        "--basetemp",
        str(run_dir / "pytest-tmp"),
        *test_files,
    ]
    res = _run_bounded(argv, cwd=run_dir, env=env, timeout=timeout, max_output_bytes=MAX_OUTPUT_BYTES)
    if res["spawn_error"] is not None or res["timed_out"]:
        return {
            "status": "unavailable" if res["spawn_error"] else "FAIL",
            "passed": None,
            "failed": None,
            "errors": None,
            "skipped": None,
            "total": None,
            "exit_code": res["exit_code"],
            "reason": "timeout" if res["timed_out"] else f"spawn_error:{res['spawn_error']}",
        }

    combined = res["stdout"] + "\n" + res["stderr"]
    counts = _parse_pytest_counts(combined)
    total = counts["passed"] + counts["failed"] + counts["errors"] + counts["skipped"]
    status = "PASS" if res["exit_code"] == 0 and total > 0 and counts["failed"] == 0 and counts["errors"] == 0 else "FAIL"
    return {
        "status": status,
        "passed": counts["passed"],
        "failed": counts["failed"],
        "errors": counts["errors"],
        "skipped": counts["skipped"],
        "total": total,
        "exit_code": res["exit_code"],
        "reason": None if status == "PASS" else f"exit_{res['exit_code']}",
        "output_excerpt": printable(combined.strip(), limit=240),
    }


def _resolve_make_prefix(run_mode: str, bobp_bin: Path | None, make_bin: str | None) -> list[str] | None:
    if run_mode == "bob" and bobp_bin is not None:
        return [os.path.abspath(bobp_bin), "make"]
    resolved = make_bin or find_tool("make")
    if not resolved:
        return None
    return [resolved]


def _parse_sentinel(text: str, section: str) -> tuple[str | None, str | None]:
    for match in _SENTINEL_RE.finditer(text):
        if match.group(1).lower() == section:
            return match.group(2).lower(), match.group(3)
    return None, None


def _extract_json_dict_loose(text: str) -> dict[str, Any] | None:
    stripped = text.strip()
    if stripped.startswith("{"):
        parsed = _parse_json_object_or_list(stripped)
        if isinstance(parsed, dict):
            return parsed
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        parsed = _parse_json_object_or_list(text[start : end + 1])
        if isinstance(parsed, dict):
            return parsed
    return None


def _make_tool_overrides(
    *,
    include_python: bool = True,
    include_gitleaks: bool = False,
    include_uvx: bool = False,
    offline: bool = False,
) -> list[str]:
    """Resolve explicit absolute-path Make variable overrides via SEC-019 lookup."""
    overrides: list[str] = []
    if include_python and sys.executable and os.path.isabs(sys.executable) and Path(sys.executable).exists():
        overrides.append(f"PYTHON={sys.executable}")
    if include_gitleaks:
        gl = find_tool("gitleaks")
        if gl and os.path.isabs(gl):
            overrides.append(f"GITLEAKS={gl}")
    if include_uvx:
        uvx = find_tool("uvx")
        if uvx and os.path.isabs(uvx):
            overrides.append(f"UVX={uvx}")
        if offline:
            overrides.append("UVX_OFFLINE=--offline")
    return overrides


def run_workspace_security_scan(
    workspace: Path,
    *,
    run_mode: str,
    bobp_bin: Path | None = None,
    make_bin: str | None = None,
    scratch_root: Path | None = None,
    offline: bool = False,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """Invoke `security-scan-secrets` and `security-scan-static` independently (`G2-P2`, Check #10)."""
    prefix = _resolve_make_prefix(run_mode, bobp_bin, make_bin)
    if prefix is None:
        unavail = {"status": "unavailable", "exit_code": None, "reason": "make_missing"}
        return {"status": "unavailable", "secrets": dict(unavail), "static": dict(unavail)}

    base_tmp = scratch_root if scratch_root is not None else workspace / "eval_logs" / "check-scratch"
    checks.validate_path_chain(base_tmp, must_exist=False, purpose="bandit scratch output")
    base_tmp.mkdir(parents=True, exist_ok=True)
    sec_overrides = _make_tool_overrides(include_python=True, include_gitleaks=True)
    sec_res = _run_bounded(
        [*prefix, "security-scan-secrets", *sec_overrides],
        cwd=workspace,
        env=_minimal_env(base_tmp / "sec-home", for_uvx=False),
        timeout=timeout,
    )
    sec_text = sec_res["stdout"] + "\n" + sec_res["stderr"]
    sec_sent, sec_reason = _parse_sentinel(sec_text, "secrets")
    if sec_res["timed_out"] or sec_res["spawn_error"]:
        secrets_out = {"status": "unavailable", "exit_code": sec_res["exit_code"], "reason": "timeout" if sec_res["timed_out"] else sec_res["spawn_error"]}
    elif sec_sent == "unavailable" or sec_res["exit_code"] == 3:
        secrets_out = {"status": "unavailable", "exit_code": sec_res["exit_code"], "reason": sec_reason or "gitleaks_missing"}
    elif sec_res["exit_code"] == 0:
        secrets_out = {"status": "pass", "exit_code": 0, "reason": None}
    elif sec_res["exit_code"] == 1 or sec_sent == "fail":
        secrets_out = {"status": "fail", "exit_code": sec_res["exit_code"], "reason": sec_reason or "secrets_detected"}
    else:
        secrets_out = {"status": "unavailable", "exit_code": sec_res["exit_code"], "reason": sec_reason or f"exit_{sec_res['exit_code']}"}

    bandit_out = base_tmp / "bandit_static.json"
    unsafe_bandit_out = False
    if os.path.islink(bandit_out) or is_junction(bandit_out):
        unsafe_bandit_out = True
    elif os.path.lexists(bandit_out):
        try:
            bst = os.lstat(bandit_out)
            if not stat.S_ISREG(bst.st_mode):
                unsafe_bandit_out = True
            else:
                bandit_out.unlink()
        except OSError:
            unsafe_bandit_out = True

    if unsafe_bandit_out:
        static_out: dict[str, Any] = {
            "status": "unavailable",
            "findings_count": None,
            "exit_code": None,
            "reason": "unsafe_bandit_output_path",
        }
    else:
        st_overrides = [
            *_make_tool_overrides(include_python=True, include_uvx=True, offline=offline),
            f"BANDIT_OUT={bandit_out.resolve()}",
        ]
        try:
            st_res = _run_bounded(
                [*prefix, "security-scan-static", *st_overrides],
                cwd=workspace,
                env=_minimal_env(base_tmp / "static-home", for_uvx=True),
                timeout=timeout,
            )
            st_text = st_res["stdout"] + "\n" + st_res["stderr"]
            st_sent, st_reason = _parse_sentinel(st_text, "static")
            if st_res["timed_out"] or st_res["spawn_error"]:
                static_out = {"status": "unavailable", "findings_count": None, "exit_code": st_res["exit_code"], "reason": "timeout" if st_res["timed_out"] else st_res["spawn_error"]}
            elif st_sent == "unavailable" or st_res["exit_code"] == 3:
                static_out = {"status": "unavailable", "findings_count": None, "exit_code": st_res["exit_code"], "reason": st_reason or "uvx_missing"}
            else:
                bandit_file_handled = False
                if os.path.lexists(bandit_out):
                    try:
                        raw_bandit_file = read_regular_strict(
                            base_tmp,
                            bandit_out.name,
                            MAX_LINTER_OUTPUT_BYTES,
                            error_cls=SafeIOError,
                        )
                    except SafeIOError:
                        bandit_file_handled = True
                        static_out = {
                            "status": "unavailable",
                            "findings_count": None,
                            "exit_code": st_res["exit_code"],
                            "reason": "unsafe_or_oversized_bandit_output",
                        }
                    else:
                        if raw_bandit_file is not None:
                            bandit_file_handled = True
                            parsed = _parse_json_object_or_list(raw_bandit_file)
                            if isinstance(parsed, dict) and isinstance(parsed.get("results"), list):
                                cnt = len(parsed["results"])
                                static_out = {
                                    "status": "fail" if (cnt > 0 or st_res["exit_code"] == 1) else "pass",
                                    "findings_count": cnt,
                                    "exit_code": st_res["exit_code"],
                                    "reason": "findings" if cnt > 0 else None,
                                }
                            else:
                                static_out = {
                                    "status": "unavailable",
                                    "findings_count": None,
                                    "exit_code": st_res["exit_code"],
                                    "reason": "invalid_json_or_tool_error",
                                }
                if not bandit_file_handled:
                    if (
                        "offline" in st_text.lower()
                        or "network was disabled" in st_text.lower()
                        or "not found in the cache" in st_text.lower()
                    ) and st_res["exit_code"] != 0:
                        static_out = {"status": "unavailable", "findings_count": None, "exit_code": st_res["exit_code"], "reason": "offline_cache_miss"}
                    else:
                        parsed = _extract_json_dict_loose(st_res["stdout"])
                        if isinstance(parsed, dict) and isinstance(parsed.get("results"), list):
                            cnt = len(parsed["results"])
                            static_out = {
                                "status": "fail" if (cnt > 0 or st_res["exit_code"] == 1) else "pass",
                                "findings_count": cnt,
                                "exit_code": st_res["exit_code"],
                                "reason": "findings" if cnt > 0 else None,
                            }
                        elif st_res["exit_code"] == 0 and st_sent == "pass":
                            static_out = {"status": "pass", "findings_count": 0, "exit_code": 0, "reason": None}
                        else:
                            static_out = {"status": "unavailable", "findings_count": None, "exit_code": st_res["exit_code"], "reason": "invalid_json_or_tool_error"}
        finally:
            try:
                if os.path.lexists(bandit_out) and not os.path.islink(bandit_out) and not is_junction(bandit_out):
                    if stat.S_ISREG(os.lstat(bandit_out).st_mode):
                        bandit_out.unlink()
            except OSError:
                pass

    statuses = (secrets_out["status"], static_out["status"])
    if "fail" in statuses:
        overall = "fail"
    elif all(s == "pass" for s in statuses):
        overall = "pass"
    else:
        overall = "unavailable"
    return {"status": overall, "secrets": secrets_out, "static": static_out}


def run_workspace_own_tests(
    workspace: Path,
    *,
    run_mode: str,
    bobp_bin: Path | None = None,
    make_bin: str | None = None,
    scratch_root: Path | None = None,
    timeout: float = 60.0,
) -> dict[str, Any]:
    """Run workspace `make test` via `bobp` (Bob) or `make` (`control`) and parse counts."""
    prefix = _resolve_make_prefix(run_mode, bobp_bin, make_bin)
    if prefix is None:
        return {"status": "unavailable", "test_count": None, "skipped_count": None, "exit_code": None, "reason": "make_missing"}

    base_tmp = scratch_root if scratch_root is not None else workspace / "eval_logs" / "check-scratch"
    test_overrides = _make_tool_overrides(include_python=True)
    res = _run_bounded(
        [*prefix, "test", *test_overrides],
        cwd=workspace,
        env=_minimal_env(base_tmp / "own-home", for_uvx=False),
        timeout=timeout,
    )
    if res["timed_out"] or res["spawn_error"]:
        return {
            "status": "FAIL" if res["timed_out"] else "unavailable",
            "test_count": None,
            "skipped_count": None,
            "exit_code": res["exit_code"],
            "reason": "timeout" if res["timed_out"] else str(res["spawn_error"]),
        }

    text = res["stdout"] + "\n" + res["stderr"]
    ran_m = _UNITTEST_RAN_RE.search(text)
    if ran_m:
        test_count = int(ran_m.group(1))
        skip_m = _UNITTEST_SKIP_RE.search(text)
        skipped_count = int(skip_m.group(1)) if skip_m else 0
    else:
        pc = _parse_pytest_counts(text)
        total = pc["passed"] + pc["failed"] + pc["errors"] + pc["skipped"]
        test_count = total if total > 0 else None
        skipped_count = pc["skipped"] if total > 0 else None

    status = "PASS" if res["exit_code"] == 0 and (test_count or 0) > 0 else "FAIL"
    return {
        "status": status,
        "test_count": test_count,
        "skipped_count": skipped_count,
        "exit_code": res["exit_code"],
        "reason": None if status == "PASS" else f"exit_{res['exit_code']}",
    }


def run_do_nothing_stub_check(
    workspace: Path,
    *,
    entrypoint: str | None,
    scratch_root: Path,
    timeout: float = DEFAULT_TOOL_TIMEOUT,
) -> dict[str, Any]:
    """Copy workspace `tests/` safely alongside a no-op stub; pass iff tests fail real assertions."""
    if not entrypoint or ".." in Path(entrypoint).parts or entrypoint.startswith("-") or Path(entrypoint).is_absolute():
        return {"status": "unavailable", "reason": "invalid_entrypoint"}
    src_tests = workspace / "tests"
    try:
        st = os.lstat(src_tests)
    except OSError:
        return {"status": "FAIL", "reason": "no_workspace_tests"}
    if stat.S_ISLNK(st.st_mode) or is_junction(src_tests) or not stat.S_ISDIR(st.st_mode):
        return {"status": "FAIL", "reason": "unsafe_workspace_tests"}

    stub_dir = scratch_root / "stub-check"
    dest_tests = stub_dir / "tests"
    copied, skipped, _ = _copy_regular_tree(
        src_tests,
        dest_tests,
        py_only=False,
        exclude_dirs=frozenset({"__pycache__", ".venv"}),
        exclude_dotfiles=True,
        exclude_files=frozenset(),
    )
    if not copied:
        return {"status": "FAIL", "reason": "empty_workspace_tests", "skipped_files": skipped}

    stub_path = stub_dir / entrypoint
    stub_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    write_text_safely(
        stub_path,
        "def main(argv=None):\n    return 0\n\nif __name__ == '__main__':\n    raise SystemExit(main())\n",
        mode=0o600 if _IS_POSIX else None,
    )

    inline = (
        f"import sys, unittest; sys.path.insert(0, {str(stub_dir)!r}); "
        "suite = unittest.defaultTestLoader.discover('tests'); "
        "res = unittest.TextTestRunner(verbosity=2).run(suite); "
        "raise SystemExit(0 if res.wasSuccessful() else 1)"
    )
    res = _run_bounded(
        [sys.executable, "-I", "-c", inline],
        cwd=stub_dir,
        env=_minimal_env(stub_dir / "home", for_uvx=False),
        timeout=timeout,
    )

    text = res["stdout"] + "\n" + res["stderr"]
    ran_m = _UNITTEST_RAN_RE.search(text)
    ran = int(ran_m.group(1)) if ran_m else 0
    fail_m = _UNITTEST_FAIL_RE.search(text)
    failures = int(fail_m.group(1)) if fail_m else 0
    err_m = _UNITTEST_ERR_RE.search(text)
    errors = int(err_m.group(1)) if err_m else 0

    if res["timed_out"]:
        return {"status": "FAIL", "reason": "stub_check_timeout", "tests_ran": ran, "skipped_files": skipped}
    if ran <= 0:
        return {"status": "FAIL", "reason": "no_tests_executed", "tests_ran": 0, "skipped_files": skipped}
    if res["exit_code"] != 0 and failures > 0 and errors == 0:
        return {"status": "PASS", "reason": "stub_rejected_by_assertions", "tests_ran": ran, "failures": failures, "skipped_files": skipped}
    if res["exit_code"] == 0:
        return {"status": "FAIL", "reason": "stub_passed_workspace_tests", "tests_ran": ran, "skipped_files": skipped}
    return {"status": "FAIL", "reason": "stub_failed_with_setup_or_import_error", "tests_ran": ran, "failures": failures, "errors": errors, "skipped_files": skipped}


def _compute_delta(act1: dict[str, Any], act2: dict[str, Any]) -> dict[str, Any]:
    linters_delta: dict[str, int | None] = {}
    t1 = (act1.get("linters") or {}).get("tools") or {}
    t2 = (act2.get("linters") or {}).get("tools") or {}
    for key in LINTER_KEYS:
        c1 = (t1.get(key) or {}).get("findings_count")
        c2 = (t2.get(key) or {}).get("findings_count")
        if isinstance(c1, int) and not isinstance(c1, bool) and isinstance(c2, int) and not isinstance(c2, bool):
            linters_delta[key] = c2 - c1
        else:
            linters_delta[key] = None

    p1 = (act1.get("acceptance") or {}).get("passed")
    p2 = (act2.get("acceptance") or {}).get("passed")
    acc_delta = (
        p2 - p1
        if isinstance(p1, int) and not isinstance(p1, bool) and isinstance(p2, int) and not isinstance(p2, bool)
        else None
    )
    return {"linters": linters_delta, "acceptance_passed": acc_delta}


def _is_real_dir(path: Path) -> bool:
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return not stat.S_ISLNK(st.st_mode) and not is_junction(path) and stat.S_ISDIR(st.st_mode)


def score_workspace_what(
    workspace: Path,
    *,
    scenario: str = "ledger",
    run_mode: str = "bob",
    entrypoint: str | None = "ledger.py",
    repo_root: Path | None = None,
    suite_dir: Path | None = None,
    skip_linters: bool = False,
    linter_pins: dict[str, str] | None = None,
    offline: bool = False,
    bobp_bin: Path | None = None,
    make_bin: str | None = None,
    skip_own_tests: bool = False,
    skip_security_scan: bool = False,
    skip_stub_check: bool = False,
    timeout: float = DEFAULT_TOOL_TIMEOUT,
) -> dict[str, Any]:
    """Score `eval_logs/snapshots/act1/` (and `act2/` + `delta`) with full scratch cleanup."""
    checks.validate_path_chain(workspace, must_exist=True, purpose="score eval workspace")
    pins = _validate_linter_pins(linter_pins)
    cfg_sha = checks.sha256_text(checks.canonical_json(pins))
    scratch_root = workspace / "eval_logs" / "check-scratch"
    hints: list[str] = []
    merged_versions: dict[str, str | None] = {}

    try:
        snap1 = workspace / "eval_logs" / "snapshots" / "act1"
        if _is_real_dir(snap1):
            linters1 = run_linters(
                snap1,
                scratch_root / "act1",
                skip_linters=skip_linters,
                linter_pins=pins,
                offline=offline,
                timeout=timeout,
            )
            merged_versions.update(linters1.get("linter_versions") or {})
            acc1 = run_hidden_acceptance(
                snap1,
                scratch_root,
                scenario=scenario,
                act=1,
                entrypoint=entrypoint,
                repo_root=repo_root,
                suite_dir=suite_dir,
                timeout=timeout,
            )
        else:
            linters1 = _all_unavailable_linters("missing_act1_snapshot", cfg_sha=cfg_sha, skip_linters=skip_linters, offline=offline)
            acc1 = {"status": "unavailable", "passed": None, "failed": None, "errors": None, "skipped": None, "total": None, "exit_code": None, "reason": "missing_act1_snapshot"}

        if acc1.get("reason") == "hidden_suite_unavailable":
            hints.append(f"Hidden suite absent for scenario {printable(scenario)!r}; pass --suite-dir <path>.")

        own_tests = (
            {"status": "unavailable", "test_count": None, "skipped_count": None, "exit_code": None, "reason": "skipped"}
            if skip_own_tests
            else run_workspace_own_tests(workspace, run_mode=run_mode, bobp_bin=bobp_bin, make_bin=make_bin, scratch_root=scratch_root, timeout=timeout)
        )
        sec_scan = (
            {"status": "unavailable", "secrets": {"status": "unavailable", "reason": "skipped"}, "static": {"status": "unavailable", "reason": "skipped"}}
            if skip_security_scan
            else run_workspace_security_scan(
                workspace,
                run_mode=run_mode,
                bobp_bin=bobp_bin,
                make_bin=make_bin,
                scratch_root=scratch_root,
                offline=offline,
                timeout=timeout,
            )
        )
        stub_check = (
            {"status": "unavailable", "reason": "skipped"}
            if skip_stub_check
            else run_do_nothing_stub_check(workspace, entrypoint=entrypoint, scratch_root=scratch_root, timeout=timeout)
        )

        act1_dict: dict[str, Any] = {
            "acceptance": acc1,
            "linters": linters1,
            "own_tests": own_tests,
            "security_scan": sec_scan,
            "stub_check": stub_check,
        }

        snap2 = workspace / "eval_logs" / "snapshots" / "act2"
        act2_dict: dict[str, Any] | None = None
        delta_dict: dict[str, Any] | None = None
        if _is_real_dir(snap2):
            linters2 = run_linters(
                snap2,
                scratch_root / "act2",
                skip_linters=skip_linters,
                linter_pins=pins,
                offline=offline,
                timeout=timeout,
            )
            for k, v in (linters2.get("linter_versions") or {}).items():
                merged_versions.setdefault(k, v)
            acc2 = run_hidden_acceptance(
                snap2,
                scratch_root,
                scenario=scenario,
                act=2,
                entrypoint=entrypoint,
                repo_root=repo_root,
                suite_dir=suite_dir,
                timeout=timeout,
            )
            act2_dict = {
                "acceptance": acc2,
                "linters": linters2,
                "own_tests": own_tests,
                "security_scan": sec_scan,
                "stub_check": stub_check,
            }
            delta_dict = _compute_delta(act1_dict, act2_dict)
    finally:
        if scratch_root.exists():
            shutil.rmtree(scratch_root, ignore_errors=True)

    return {
        "what": {
            "act1": act1_dict,
            "act2": act2_dict,
            "delta": delta_dict,
        },
        "skip_linters": bool(skip_linters),
        "linter_config_sha256": cfg_sha,
        "linter_versions": merged_versions,
        "offline": bool(offline),
        "hints": hints,
    }
