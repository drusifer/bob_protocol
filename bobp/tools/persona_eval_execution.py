"""Benchmark integration helpers for the existing persona-eval executor.

The only dispatch is persona_eval._execute_promptfoo. No standalone runner.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import time
from typing import Any

from . import persona_eval_benchmark as b
from . import persona_eval_workflow as workflow
from . import persona_eval_correctness as correctness
from . import persona_eval_sast as sast
from ._tools import find_tool

ASSETS = Path(__file__).parent / "persona_eval_assets"


def assertion_reference(directory: Path) -> str:
    """Promptfoo splits ':' for a function name, so never emit a drive URI."""
    target = b.safe_path(ASSETS / "benchmark_assertion.py")
    relative = os.path.relpath(target, b.safe_path(directory)).replace("\\", "/")
    if ":" in relative:
        raise ValueError("assertion must be on the same filesystem as the experiment")
    return "file://" + relative


def code_assets() -> tuple[Path, ...]:
    return (Path(__file__), Path(workflow.__file__), Path(__file__).with_name("persona_eval.py"),
            ASSETS / "workflow_provider.py", ASSETS / "benchmark_assertion.py")


def build_path(root: Path, path: Path) -> Path:
    path = b.safe_path(path)
    base = b.safe_path(root / "build")
    if path == base or not path.is_relative_to(base):
        raise ValueError("benchmark output must stay under project build directory")
    return path


def promptfoo_package(executable: Path) -> Path:
    # POSIX npm bins resolve to promptfoo/dist/src/main.js; Windows uses a .cmd
    # in node_modules/.bin. Only trusted runtime executable discovery follows links.
    candidates = [executable.parent.parent / "promptfoo",
                  executable.parent / "node_modules" / "promptfoo", *list(executable.resolve().parents)[:4]]
    for candidate in candidates:
        candidate = candidate.resolve()
        manifest = candidate / "package.json"
        if manifest.is_file() and b.read_json(manifest).get("name") == "promptfoo":
            return candidate
    raise ValueError("Promptfoo npm package not found beside executable")


def runtime() -> tuple[list[str], dict[str, Any]]:
    """Resolve an npm installation, bypassing .cmd and shell interpretation."""
    executable, node = find_tool("promptfoo"), find_tool("node")
    if not executable or not node:
        raise ValueError("Node and pinned Promptfoo required; set BOBP_PROMPTFOO to local installation")
    package = promptfoo_package(Path(executable))
    manifest = b.read_json(package / "package.json")
    pin = b.read_json(ASSETS / "package.json")["devDependencies"]["promptfoo"]
    if manifest.get("version") != pin:
        raise ValueError("Promptfoo package version differs from packaged pin")
    cli = b.safe_path(package / manifest["bin"]["promptfoo"])
    if not cli.is_relative_to(package.absolute()):
        raise ValueError("invalid Promptfoo CLI path")
    # Verify installed lock identity as well as declared package version.
    lock = package.parent.parent / "package-lock.json"
    if b.safe_read(lock, b.MAX_JSON_BYTES) != b.safe_read(ASSETS / "package-lock.json", b.MAX_JSON_BYTES):
        raise ValueError("installed runtime lock differs from packaged lock")
    node_path = Path(node).resolve()
    node_version = subprocess.run([str(node_path), "--version"], capture_output=True, timeout=10, check=False)
    match = re.fullmatch(rb"v(\d+)\.(\d+)\.(\d+)\s*", node_version.stdout)
    if node_version.returncode or not match or tuple(int(x) for x in match.groups()) < (22, 22, 0):
        raise ValueError("Node >=22.22.0 required")
    identity = {"promptfoo": pin, "node_version": node_version.stdout.decode().strip(),
                "python_version": sys.version,
                "python_sha256": b.digest(b.safe_read(Path(sys.executable).resolve(), 256 * 1024 * 1024)),
                "node_sha256": b.digest(b.safe_read(node_path, 256 * 1024 * 1024)),
                "cli_sha256": b.digest(b.safe_read(cli, 16 * 1024 * 1024)),
                "package_sha256": b.digest(b.safe_read(package / "package.json")),
                "lock_sha256": b.digest(b.safe_read(lock, b.MAX_JSON_BYTES))}
    # Fingerprint the actual bundled provider/assertion bridge, not just its launcher.
    for name in ("dist/src/python/wrapper.py", "dist/src/python/persistent_wrapper.py"):
        identity[name] = b.digest(b.safe_read(package / name, 32 * 1024 * 1024))
    bundled = {p.name: b.digest(b.safe_read(p, 32 * 1024 * 1024))
               for p in sorted((package / "dist" / "src").glob("*.js"))}
    identity["bundled_javascript_sha256"] = b.digest(b.canonical(bundled))
    identity["correctness"] = correctness.runtime_identity()
    return [str(node_path), str(cli)], identity


def controlled_environment(directory: Path, *, paid: bool) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k.upper() in {"SYSTEMROOT", "WINDIR"}}
    temporary = b.safe_path(directory / "tmp", create=True)
    config = b.safe_path(directory / "promptfoo-home", create=True)
    env.update(TMP=str(temporary), TEMP=str(temporary), TMPDIR=str(temporary), HOME=str(config),
        USERPROFILE=str(config), XDG_CONFIG_HOME=str(config), PROMPTFOO_CONFIG_DIR=str(config),
        PROMPTFOO_PYTHON=sys.executable, PROMPTFOO_DISABLE_TELEMETRY="1", PROMPTFOO_DISABLE_UPDATE="1",
        PROMPTFOO_CACHE_ENABLED="false", PROMPTFOO_DISABLE_REMOTE_GENERATION="1",
        PROMPTFOO_DISABLE_REDTEAM_REMOTE_GENERATION="1", PROMPTFOO_MAX_RETRIES="0",
        PYTHONUTF8="1", PYTHONPATH=str(Path(__file__).resolve().parents[2]))
    if paid:
        env["ANTHROPIC_API_KEY"] = os.environ["ANTHROPIC_API_KEY"]
    return env


def _stop(process: subprocess.Popen) -> None:
    if os.name == "nt":
        taskkill = Path(os.environ.get("SYSTEMROOT", "C:/Windows")) / "System32" / "taskkill.exe"
        subprocess.run([str(taskkill), "/PID", str(process.pid), "/T", "/F"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10, check=False)
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.wait(timeout=10)


def windows_job(process: subprocess.Popen):
    """Own trusted Node/Python descendants even after their parent exits.

    Candidates never execute on Windows. Failure to attach the trusted runtime
    kills it immediately; the caller never silently falls back to a bare process.
    """
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    class Basic(ctypes.Structure):
        _fields_ = [("process_time", ctypes.c_int64), ("job_time", ctypes.c_int64),
            ("flags", wintypes.DWORD), ("minimum", ctypes.c_size_t), ("maximum", ctypes.c_size_t),
            ("active", wintypes.DWORD), ("affinity", ctypes.c_size_t),
            ("priority", wintypes.DWORD), ("scheduling", wintypes.DWORD)]

    class Extended(ctypes.Structure):
        _fields_ = [("basic", Basic), ("io", ctypes.c_uint64 * 6),
            ("process_memory", ctypes.c_size_t), ("job_memory", ctypes.c_size_t),
            ("peak_process", ctypes.c_size_t), ("peak_job", ctypes.c_size_t)]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    kernel.SetInformationJobObject.restype = wintypes.BOOL
    kernel.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    handle = kernel.CreateJobObjectW(None, None)
    limits = Extended()
    limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not handle:
        _stop(process)
        raise OSError("cannot create runtime process job")
    if not (kernel.SetInformationJobObject(handle, 9, ctypes.byref(limits), ctypes.sizeof(limits))
            and kernel.AssignProcessToJobObject(handle, wintypes.HANDLE(int(process._handle)))):
        kernel.CloseHandle(handle)
        _stop(process)
        raise OSError("cannot contain runtime process tree")
    return lambda: kernel.CloseHandle(handle)


def output_within_budget(directory: Path, limit: int = 16 * b.MAX_JSON_BYTES) -> bool:
    """Bound the entire attempt, without descending through links/reparse points."""
    pending, total, count = [directory], 0, 0
    while pending:
        current = pending.pop()
        try:
            for child in b.safe_path(current).iterdir():
                count += 1
                if count > 4096:
                    return False
                try:
                    child = b.safe_path(child)
                    info = child.lstat()
                except FileNotFoundError:
                    continue
                if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                    raise ValueError("linked/reparse runtime output refused")
                if stat.S_ISDIR(info.st_mode):
                    pending.append(child)
                elif stat.S_ISREG(info.st_mode):
                    total += info.st_size
                else:
                    return False
                if total > limit:
                    return False
        except FileNotFoundError:
            if current == directory:
                raise
            continue
    return True


def failure_details(exc: Exception, stage: str) -> dict[str, Any]:
    """Retain only fixed labels and numeric OS codes, never exception text."""
    classes = (FileNotFoundError, PermissionError, NotADirectoryError, OSError,
               ValueError, subprocess.TimeoutExpired, subprocess.CalledProcessError,
               subprocess.SubprocessError)
    category = ("filesystem" if isinstance(exc, OSError) else
                "subprocess" if isinstance(exc, subprocess.SubprocessError) else "validation")
    result = {"category": category, "stage": stage,
              "exception_class": next((cls.__name__ for cls in classes if type(exc) is cls), "OtherError")}
    for name in ("errno", "winerror"):
        value = getattr(exc, name, None)
        if type(value) is int and -(2 ** 31) <= value < 2 ** 32:
            result[name] = value
    return result


def execute(root: Path, directory: Path, config: dict[str, Any], output: Path,
            settings: dict[str, Any]) -> int:
    """Bounded benchmark branch of the shared executor; legacy branch unchanged."""
    outcome = settings.setdefault("outcome", {})
    outcome.update(executor_status="failed", child_returncode=None, stage="preflight")
    try:
        return _execute(root, directory, config, output, settings, outcome)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        outcome["executor_status"] = "failed"
        outcome["failure"] = failure_details(exc, outcome["stage"])
        raise


def _execute(root: Path, directory: Path, config: dict[str, Any], output: Path,
             settings: dict[str, Any], outcome: dict[str, Any]) -> int:
    directory = build_path(root, directory)
    if b.safe_path(output).parent != directory or output.exists():
        raise ValueError("report must be a new file in the attempt directory")
    outcome["stage"] = "runtime"
    command, identity = runtime()
    if identity != settings["runtime"]:
        raise ValueError("runtime fingerprint changed before dispatch")
    if settings["paid"]:
        correctness.verify_live_runtime(identity.get("correctness"), directory)
    outcome["stage"] = "configuration"
    b.safe_write(directory / "promptfooconfig.json", b.canonical(config))
    env = controlled_environment(directory, paid=settings["paid"])
    outcome["stage"] = "version_probe"
    probe = subprocess.run(command + ["--version"], cwd=directory, env=env,
                           capture_output=True, timeout=20, check=False)
    if probe.returncode or identity["promptfoo"] not in probe.stdout.decode(errors="replace"):
        raise ValueError("actual Promptfoo version probe failed")
    # Capture no inherited/remote diagnostics: the provider preserves redacted errors.
    outcome["stage"] = "launch"
    process = subprocess.Popen(command + ["eval", "--config", str(directory / "promptfooconfig.json"),
        "--no-cache", "--max-concurrency", "1", "--no-progress-bar", "--output", str(output)],
        cwd=directory, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, start_new_session=os.name != "nt", close_fds=True)
    close_job = None
    try:
        outcome["stage"] = "containment"
        close_job = windows_job(process)
        deadline = time.monotonic() + settings["timeout"]
        outcome["stage"] = "monitor"
        while process.poll() is None:
            timed_out = time.monotonic() >= deadline
            if timed_out or not output_within_budget(directory):
                outcome["failure"] = {"category": "time_limit" if timed_out else "output_limit",
                                      "stage": "monitor", "exception_class": None}
                _stop(process)
                b.safe_write(directory / "executor-error.json", b.canonical({"reason": "runtime time/output limit"}))
                return 1
            time.sleep(0.05)
        outcome["stage"] = "final_monitor"
        if not output_within_budget(directory):
            outcome["failure"] = {"category": "output_limit", "stage": "final_monitor", "exception_class": None}
            b.safe_write(directory / "executor-error.json", b.canonical({"reason": "runtime output limit"}))
            return 1
        outcome["executor_status"] = "completed"
        return process.returncode
    finally:
        try:
            if close_job is not None:
                close_job()
            if process.poll() is None:
                _stop(process)
            elif os.name != "nt":
                # The leader may exit while a worker remains; always tear down its group.
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        except (ValueError, OSError, subprocess.SubprocessError):
            outcome.update(stage="cleanup", executor_status="failed")
            raise
        finally:
            outcome["child_returncode"] = process.returncode


def _trusted(config: dict[str, Any]) -> tuple[Path, dict[str, Any], dict[str, Any], Path]:
    b._keys(config, {"experiment", "run_id", "attempt", "adapter", "scenario"})
    experiment = b.safe_path(Path(config["experiment"]))
    b._name(config["run_id"])
    b._name(config["attempt"])
    if config["adapter"] not in {"offline", "anthropic"} or config["scenario"] not in workflow.SCENARIOS:
        raise ValueError("unsupported adapter/scenario")
    if config["adapter"] != "offline" and config["scenario"] != "good":
        raise ValueError("synthetic scenarios require offline adapter")
    record = b.verify_experiment(experiment, extra_assets=code_assets())
    run = next((r for r in record["runs"] if r["run_id"] == config["run_id"]), None)
    if run is None:
        raise ValueError("unknown run identity")
    directory = b.safe_path(experiment / "runs" / run["run_id"] / config["attempt"])
    if b.read_json(directory / "assignment.json") != config:
        raise ValueError("trusted assignment mismatch")
    return experiment, record, run, directory


def provider_call(config: dict[str, Any]) -> dict[str, Any]:
    experiment, record, run, directory = _trusted(config)
    checker = b.read_json(experiment / "runtime.json")["correctness"]
    synthetic = config["adapter"] == "offline"
    if synthetic:
        correctness.verify_runtime(checker)
    else:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise ValueError("live provider prerequisites unavailable")
        correctness.verify_live_runtime(checker, directory)
    snapshot = b.read_json(experiment / "snapshots" / (run["snapshot"] + ".json"))
    model = next(m for m in record["manifest"]["models"] if m["id"] == run["model"])
    result = workflow.collect(directory, run["run_id"], snapshot, model, record["manifest"]["limits"],
        transport=workflow.MockTransport(config["scenario"]) if synthetic else workflow.anthropic_transport,
        synthetic=synthetic, cohort=record["cohort"], scenario=config["scenario"], checker_runtime=checker)
    metrics = workflow.validate_record(result)
    response: dict[str, Any] = {"output": b.canonical({"run_id": run["run_id"],
        "evidence_sha256": b.digest(b.safe_read(directory / "evidence.json", b.MAX_JSON_BYTES))}).decode()}
    if metrics["tokens"] is not None:
        response["tokenUsage"] = {"total": metrics["tokens"], "prompt": sum(
            metrics["token_categories"][k] for k in workflow.CATEGORIES[:-1]),
            "completion": metrics["token_categories"]["output_tokens"]}
    return response


def inspect_evidence(config: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    experiment, experiment_record, run, directory = _trusted(config)
    record = b.read_json(directory / "evidence.json")
    if record.get("run_id") != run["run_id"] or record.get("synthetic") is not (config["adapter"] == "offline"):
        raise ValueError("evidence run/adapter mismatch")
    metrics = workflow.validate_record(record)
    if record.get("cohort") != experiment_record["cohort"]:
        metrics["reasons"].append("fixed fingerprint mismatch; incomparable cohort")
    model = next(m for m in experiment_record["manifest"]["models"] if m["id"] == run["model"])
    for i in record["invocations"]:
        b._name(i["id"])
        if i["record"] != "calls/" + i["id"] + ".json":
            raise ValueError("invalid call reference")
        raw = b.read_json(directory / i["record"])
        configured = model.get("overrides", {}).get(i.get("persona"), model)
        settings = {"max_tokens": 4096, "temperature": 0,
                    **model.get("settings", {}), **configured.get("settings", {})}
        if (raw.get("invocation") != i or raw.get("events") != [
                e for e in record["events"] if e.get("invocation_id") == i["id"]]
                or i.get("requested_model") != configured["model"] or i.get("settings") != settings
                or raw.get("effective_model") != i.get("effective_model")):
            raise ValueError("invocation metadata/events differ from source record or frozen configuration")
        if (raw["id"] != i["id"] or raw["status"] != i["status"] or
                raw.get("requested_model") != i["requested_model"] or
                raw.get("source_sha256") != i.get("source_sha256") and i["status"] == "complete"):
            raise ValueError("invocation source record mismatch")
        for usage in record["usage"]:
            if usage.get("invocation_id") == i["id"] and usage.get("coverage") == "leaf":
                if usage.get("record") != i["record"] or {k: usage[k] for k in workflow.CATEGORIES if k in usage} != (raw["usage"] or {}):
                    metrics["tokens"] = None
                    metrics["token_categories"] = None
                    metrics["reasons"].append("usage differs from source record")
    if record.get("candidate"):
        if not re.fullmatch(r"revision-[1-3]/solution\.py", record["candidate"]):
            raise ValueError("invalid candidate slot")
        candidate = directory / record["candidate"]
        if b.digest(b.safe_read(candidate)) != record["source_sha256"]:
            raise ValueError("candidate fingerprint mismatch")
        actual_scan = sast.scan_file(candidate)
        checks = b.read_json(candidate.parent / "checks.json")
        if record.get("sast") != actual_scan:
            metrics["quality"] = None
            metrics["reasons"].append("SAST absent or differs from current source scan")
        if record.get("correctness") != checks.get("correctness"):
            metrics["reasons"].append("correctness differs from independent checks record")
        checked = record.get("correctness") or {}
        if checked.get("status") != "unsupported":
            frozen = b.read_json(experiment / "runtime.json").get("correctness")
            if not frozen or frozen.get("status") != "available" or checked.get("runtime") != frozen:
                metrics["reasons"].append("correctness runtime identity missing/mismatched")
    metrics["eligible"] = not metrics["reasons"]
    return record, metrics


def assert_result(output: str, config: dict[str, Any]) -> dict[str, Any]:
    try:
        _, _, run, directory = _trusted(config)
        expected = {"run_id": run["run_id"], "evidence_sha256": b.digest(b.safe_read(directory / "evidence.json", b.MAX_JSON_BYTES))}
        if workflow._json(output) != expected:
            raise ValueError("provider output identity/digest mismatch")
        record, metrics = inspect_evidence(config)
        verdict = {"pass": metrics["eligible"], "score": 1 if metrics["eligible"] else 0,
                   "reason": "; ".join(metrics["reasons"]) or "independent benchmark checks passed"}
    except (ValueError, KeyError, TypeError, AttributeError, OSError):
        verdict = {"pass": False, "score": 0, "reason": "invalid or missing benchmark evidence"}
    # A unique marker proves the packaged assertion actually ran, even on failure.
    try:
        b.safe_write(directory / "assertion.json", b.canonical(verdict))
    except (UnboundLocalError, ValueError):
        pass
    return verdict


def run_experiment(root: Path, experiment: Path, *, adapter: str, allow_paid: bool,
                   scenario: str = "good") -> dict[str, Any]:
    from . import persona_eval
    from . import persona_eval_workspace as workspace
    experiment = build_path(root, experiment)
    record = b.verify_experiment(experiment, extra_assets=code_assets())
    if scenario not in workflow.SCENARIOS or (adapter != "offline" and scenario != "good"):
        raise ValueError("scenario requires a supported offline fixture")
    _, identity = runtime()
    if adapter == "anthropic":
        if not allow_paid or not os.environ.get("ANTHROPIC_API_KEY"):
            raise ValueError("live run requires --allow-paid and ANTHROPIC_API_KEY")
        correctness.verify_live_runtime(identity.get("correctness"), experiment / "preflight")
    elif adapter != "offline":
        raise ValueError("unsupported adapter")
    runtime_path = experiment / "runtime.json"
    if runtime_path.exists():
        if b.read_json(runtime_path) != identity:
            raise ValueError("runtime fingerprint mismatch; prepare a new experiment")
    else:
        b.safe_write(runtime_path, b.canonical(identity))
    for run in record["runs"]:
        parent = b.safe_path(experiment / "runs" / run["run_id"], create=True)
        for child in parent.iterdir():
            b.safe_path(child)
        attempt = workspace.make_iteration(parent)
        config = {"experiment": str(experiment), "run_id": run["run_id"], "attempt": attempt.name,
                  "adapter": adapter, "scenario": scenario}
        b.safe_write(attempt / "assignment.json", b.canonical(config))
        promptfoo = {"prompts": ["fixed benchmark workflow"], "providers": [{
            "id": "file://" + (ASSETS / "workflow_provider.py").as_posix(),
            "config": {"benchmark": config, "workers": 1,
                       "timeout": (record["manifest"]["limits"]["timeout_seconds"] + 30) * 1000}}],
            "tests": [{"vars": {"benchmark": config}, "assert": [{"type": "python",
                "value": assertion_reference(attempt)}]}],
            "evaluateOptions": {"maxConcurrency": 1}, "sharing": False}
        outcome = {"executor_status": "failed", "child_returncode": None, "stage": "dispatch"}
        dispatch = {"exit_code": 1, "runtime": identity}
        try:
            dispatch["exit_code"] = persona_eval._execute_promptfoo(root, attempt, promptfoo, attempt / "promptfoo.json",
                benchmark={"runtime": identity, "paid": adapter == "anthropic",
                           "timeout": record["manifest"]["limits"]["timeout_seconds"] + 60,
                           "outcome": outcome})
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            dispatch["reason"] = "executor failed; retained attempt has incomplete evidence"
            outcome.setdefault("failure", failure_details(exc, outcome["stage"]))
        dispatch.update({k: v for k, v in outcome.items() if k != "stage"})
        b.safe_write(attempt / "dispatch.json", b.canonical(dispatch))
    return workspace.write_benchmark_matrix(experiment)


def benchmark_action(root: Path, args: Any) -> int:
    from . import persona_eval_workspace as workspace
    action = args.benchmark
    if action in {"prepare", "demo"}:
        if args.experiment or args.adapter or args.allow_paid or args.scenario:
            raise ValueError("prepare/demo do not accept execution flags")
        if action == "prepare":
            if not args.manifest:
                raise ValueError("prepare requires --manifest PATH")
            manifest = b.read_json(args.manifest)
        else:
            if args.manifest:
                raise ValueError("demo generates its own manifest")
            demo_parent = b.safe_path(root / "build" / "persona-eval" / "demo", create=True)
            demo = workspace.make_iteration(demo_parent)
            package = Path(__file__).resolve().parents[1]
            for name in b.SNAPSHOT_FILES:
                b.safe_write(demo / name, b.safe_read(package / name.removeprefix("bobp/")))
            identity = b.directory_snapshot(demo)["sha256"]
            manifest = {"schema_version": 1, "snapshots": [{"id": "packaged", "directory": str(demo), "sha256": identity}],
                "models": [{"id": "mock", "provider": "anthropic", "model": "offline-explicit-model"}]}
            b.safe_write(demo / "manifest.json", b.canonical(manifest))
        git = find_tool("git")
        experiment = b.prepare(root, manifest, git=Path(git) if git else None, extra_assets=code_assets())
        print(str(experiment))
        return 0
    if not args.experiment or args.manifest:
        raise ValueError("run/report require --experiment PATH and no --manifest")
    args.experiment = build_path(root, args.experiment)
    if action == "report":
        if args.adapter or args.allow_paid or args.scenario:
            raise ValueError("report does not accept execution flags")
        report = workspace.write_benchmark_matrix(args.experiment)
    else:
        if not args.adapter:
            raise ValueError("run requires explicit --adapter offline|anthropic")
        report = run_experiment(root, args.experiment, adapter=args.adapter,
                                allow_paid=args.allow_paid, scenario=args.scenario or "good")
    print(json.dumps(report, indent=2))
    return 0 if report["rows"] and all(r["metrics"]["eligible"] for r in report["rows"]) else 1
