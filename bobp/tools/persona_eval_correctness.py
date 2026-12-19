"""Independent parent-side expectations with Linux bubblewrap-only execution.

No candidate import occurs in this process. Availability requires a successful
namespace preflight; unsupported hosts never fall back to host execution.
"""
from __future__ import annotations

import json
import os
import re
import secrets
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
from typing import Any

from bobp.tools.persona_eval_benchmark import canonical, digest, read_json, safe_path, safe_read, safe_write

ASSETS = Path(__file__).parent / "persona_eval_assets"
VERSION = "bubblewrap-interval-v1"
OUTPUT_LIMIT = 65536


def _mounted_identity(root: Path) -> dict[str, Any]:
    """Bounded content inventory of trusted mounts, including symlink targets.

    No cached identity: ordinary runtime updates must be visible at dispatch.
    This detects changes, not concurrent privileged replacement during execution.
    """
    records = []
    total = 0
    def traversal_error(error: OSError) -> None:
        raise error
    for directory, dirs, files in os.walk(root.resolve(), followlinks=False, onerror=traversal_error):
        for name in sorted(dirs + files):
            path = Path(directory) / name
            relative = str(path.relative_to(root.resolve()))
            if len(records) >= 100000:
                raise ValueError("mounted runtime inventory limit")
            if path.is_symlink():
                records.append([relative, "link", os.readlink(path)])
            elif path.is_file():
                size = path.stat().st_size
                total += size
                if total > 8 * 1024 ** 3 or size > 256 * 1024 ** 2:
                    raise ValueError("mounted runtime byte limit")
                records.append([relative, "file", path.stat().st_mode,
                                digest(safe_read(path, 256 * 1024 ** 2))])
            elif path.is_dir():
                records.append([relative, "directory", path.stat().st_mode])
            else:
                raise ValueError("unsupported mounted runtime entry")
    return {"path": str(root), "resolved": str(root.resolve()),
            "sha256": digest(canonical(sorted(records))), "entries": len(records)}


def runtime_identity() -> dict[str, Any]:
    """Describe checker tools separately from the collector; never run candidates."""
    result: dict[str, Any] = {"status": "unsupported", "adapter": VERSION,
                             "python": None, "bubblewrap": None, "mounts": None, "config": None}
    try:
        command, python = _runtime()
        def executable(path: str) -> dict[str, str]:
            resolved = Path(path).resolve()
            version = subprocess.run([str(resolved), "--version"], capture_output=True,
                                     timeout=5, env={}, check=True)
            return {"path": str(resolved), "sha256": digest(safe_read(resolved, 256 * 1024 ** 2)),
                    "version": (version.stdout + version.stderr).decode().strip()[:1000]}
        mounts = [Path(command[i + 1]) for i, arg in enumerate(command) if arg == "--ro-bind"
                  and Path(command[i + 1]).is_dir()]
        result.update(status="available", python=executable(python), bubblewrap=executable(command[0]),
                      mounts=[_mounted_identity(path) for path in mounts], config=command)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        result["reason"] = str(exc)[:300]
    return result


def verify_runtime(expected: dict[str, Any]) -> None:
    if runtime_identity() != expected:
        raise ValueError("correctness runtime fingerprint mismatch")


def verify_live_runtime(expected: dict[str, Any] | None, scratch: Path) -> None:
    """Equality alone cannot authorize spend when provenance is unavailable."""
    def text(value: Any) -> bool:
        return isinstance(value, str) and bool(value.strip())

    def hashed(value: Any) -> bool:
        return (isinstance(value, dict) and text(value.get("path"))
                and isinstance(value.get("sha256"), str)
                and re.fullmatch(r"[0-9a-f]{64}", value["sha256"]) is not None)

    if (not isinstance(expected, dict) or expected.get("status") != "available"
            or expected.get("adapter") != VERSION
            or any(not hashed(expected.get(key)) or not text(expected[key].get("version"))
                   for key in ("python", "bubblewrap"))
            or not isinstance(expected.get("mounts"), list) or not expected["mounts"]
            or any(not hashed(mount) or not text(mount.get("resolved"))
                   or type(mount.get("entries")) is not int or mount["entries"] < 0
                   for mount in expected["mounts"])
            or not isinstance(expected.get("config"), list) or not expected["config"]
            or not all(text(arg) for arg in expected["config"])):
        raise ValueError("live run requires complete available correctness runtime identity")
    verify_runtime(expected)
    if preflight(scratch).get("status") != "available":
        raise ValueError("live run requires usable Linux bubblewrap isolation")


def expectations() -> list[dict[str, Any]]:
    return read_json(ASSETS / "benchmark_cases.json")


def parse_observation(payload: bytes, nonce: str) -> dict[str, Any]:
    """Require one complete, unambiguous record emitted after driver completion."""
    def unique(items: list[tuple[str, Any]]) -> dict[str, Any]:
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate observation field")
            result[key] = value
        return result
    if len(payload) > OUTPUT_LIMIT:
        raise ValueError("observation exceeds output limit")
    try:
        actual = json.loads(payload, object_pairs_hook=unique,
                            parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite observation")))
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("invalid observation") from exc
    if type(actual) is not dict or set(actual) != {"nonce", "output", "valid_type", "error", "unchanged"}:
        raise ValueError("invalid observation schema")
    if type(actual["nonce"]) is not str or actual["nonce"] != nonce:
        raise ValueError("driver completion nonce missing/mismatched")
    if type(actual["valid_type"]) is not bool or type(actual["unchanged"]) is not bool:
        raise ValueError("invalid observation flags")
    if actual["error"] is not None and type(actual["error"]) is not str:
        raise ValueError("invalid observation error")
    return actual


def _limits() -> None:
    import resource
    for key, limit in ((resource.RLIMIT_CPU, 2), (resource.RLIMIT_AS, 256 * 1024 * 1024),
                       (resource.RLIMIT_FSIZE, OUTPUT_LIMIT), (resource.RLIMIT_NOFILE, 32),
                       (resource.RLIMIT_NPROC, 32), (resource.RLIMIT_CORE, 0)):
        resource.setrlimit(key, (limit, limit))


def _bounded_process(command: list[str], cwd: Path, data: bytes = b"", timeout: int = 5) -> tuple[int, bytes]:
    """File-backed bounded output and process-group teardown on every outcome."""
    with tempfile.TemporaryFile(dir=cwd) as output, tempfile.TemporaryFile(dir=cwd) as errors:
        process = subprocess.Popen(command, cwd=cwd, env={}, stdin=subprocess.PIPE, stdout=output,
                                   stderr=errors, close_fds=True, start_new_session=True, preexec_fn=_limits)
        try:
            process.communicate(data, timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
            return -1, b"timeout"
        finally:
            # A candidate may fork and close inherited streams; terminate survivors.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        output.seek(0)
        payload = output.read(OUTPUT_LIMIT + 1)
        if len(payload) > OUTPUT_LIMIT:
            return -1, b"output limit"
        return process.returncode, payload


def _runtime() -> tuple[list[str], str]:
    if sys.platform != "linux":
        raise ValueError("Linux bubblewrap isolation unsupported on this platform")
    bwrap = Path("/usr/bin/bwrap")
    python = Path("/usr/bin/python3").resolve()
    if not bwrap.is_file() or not python.is_file():
        raise ValueError("trusted /usr/bin/bwrap and /usr/bin/python3 required")
    # Query only the trusted system interpreter, never historical or candidate code.
    probe = subprocess.run([str(python), "-I", "-S", "-c", "import sysconfig; print(sysconfig.get_path('stdlib'))"],
                           capture_output=True, timeout=5, env={}, check=True)
    stdlib = Path(probe.stdout.decode().strip())
    if not stdlib.is_absolute() or not stdlib.is_dir() or not str(stdlib).startswith("/usr/lib/python"):
        raise ValueError("unsupported system Python runtime layout")
    command = [str(bwrap), "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
               "--cap-drop", "ALL", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
               "--ro-bind", str(python), "/python", "--ro-bind", str(stdlib), str(stdlib)]
    for library in ("/lib", "/lib64"):
        if Path(library).is_dir():
            command.extend(["--ro-bind", library, library])
    command.extend(["--setenv", "PYTHONHOME", "/usr", "--setenv", "LANG", "C.UTF-8", "--chdir", "/tmp"])
    return command, str(python)


def preflight(scratch: Path) -> dict[str, Any]:
    """Prove that namespace creation and the read-only interpreter work."""
    safe_path(scratch, create=True)
    try:
        command, python = _runtime()
        code, output = _bounded_process(command + ["/python", "-I", "-S", "-c", "print('isolation-ready')"], scratch)
        if code != 0 or output.strip() != b"isolation-ready":
            raise ValueError("bubblewrap namespace/runtime preflight failed")
        return {"status": "available", "adapter": VERSION, "python": python}
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        return {"status": "unsupported", "adapter": VERSION, "reason": str(exc)[:300]}


def check_candidate(candidate: Path, *, scratch: Path | None = None,
                    expected_runtime: dict[str, Any] | None = None) -> dict[str, Any]:
    try:
        source = safe_read(candidate)
        source.decode("utf-8", errors="strict")
    except (ValueError, UnicodeError):
        return {"status": "error", "adapter": VERSION, "reason": "missing/unsafe candidate"}
    result: dict[str, Any] = {"status": "unsupported", "adapter": VERSION,
                             "source_sha256": digest(source), "cases": [],
                             "expectations_sha256": digest(safe_read(ASSETS / "benchmark_cases.json")),
                             "driver_sha256": digest(safe_read(ASSETS / "benchmark_driver.py"))}
    identity = runtime_identity()
    result["runtime"] = identity
    if expected_runtime is not None and identity != expected_runtime:
        raise ValueError("correctness runtime fingerprint mismatch")
    if identity["status"] != "available":
        result["reason"] = identity.get("reason", "runtime unavailable")
        return result
    if sys.platform != "linux":
        result["reason"] = "Linux bubblewrap isolation unsupported on this platform"
        return result
    if scratch is None:
        result["reason"] = "explicit trusted build scratch directory required"
        return result
    capability = preflight(scratch)
    if capability["status"] != "available":
        result["reason"] = capability["reason"]
        return result
    safe_path(scratch)
    with tempfile.TemporaryDirectory(prefix="correctness-", dir=scratch) as temporary:
        directory = Path(temporary)
        copied = directory / "candidate.py"
        driver = directory / "driver.py"
        safe_write(copied, source)
        safe_write(driver, safe_read(ASSETS / "benchmark_driver.py"))
        command, _ = _runtime()
        command += ["--ro-bind", str(copied), "/candidate.py", "--ro-bind", str(driver), "/driver.py",
                    "/python", "-I", "-S", "/driver.py"]
        for case in expectations():
            # Only this descriptor is sent. Expected output stays exclusively here.
            try:
                verify_runtime(identity)
                nonce = secrets.token_hex(32)
                code, output = _bounded_process(command, directory,
                                                canonical({"nonce": nonce, "input": case["input"]}))
                if code:
                    result["cases"].append({"id": case["id"], "status": "error", "reason": "candidate crash/timeout/output limit"})
                    break
                actual = parse_observation(output, nonce)
                valid = type(actual) is dict and actual.get("unchanged") is True and actual.get("error") == case["error"]
                if case["error"] is None:
                    valid = valid and actual.get("valid_type") is True and canonical(actual.get("output")) == canonical(case["expected"])
                result["cases"].append({"id": case["id"], "status": "pass" if valid else "fail"})
            except (OSError, ValueError, subprocess.SubprocessError):
                result["cases"].append({"id": case["id"], "status": "error", "reason": "invalid candidate response"})
                break
    statuses = {case["status"] for case in result["cases"]}
    result["status"] = "error" if "error" in statuses else "fail" if "fail" in statuses else "pass"
    return result
