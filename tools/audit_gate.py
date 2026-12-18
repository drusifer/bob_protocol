#!/usr/bin/env python3
"""
Gate dependency audits (npm audit, pip-audit) on advisories the user has not accepted.

TLDR:
    Runs `npm audit --json` (npm) or `pip-audit -f json` (python), then fails
    (exit 1) only when an advisory at or above --level is NOT covered by a valid
    entry in the accepted-risks file. pip-audit reports no severity, so every
    Python advisory counts as blocking until accepted. Accepted advisories are
    printed with reason, expiry, and re-check trigger so they stay visible.
    Every acceptance needs an `expires` date at most 90 days after its `date`;
    expired, undated, or over-long acceptances do not count, and the gate warns
    14 days ahead. Secrets scanning (gitleaks) is NOT handled here: it is a hard
    block with no acceptance path. Only the user accepts risk; Switch records it
    in agents/switch/accepted-risks.json.
"""

import argparse
import datetime
import json
import os
import subprocess
import sys
from pathlib import Path

LEVELS = ["info", "low", "moderate", "high", "critical"]
WARN_DAYS = 14
MAX_DAYS = 90  # longest allowed acceptance, counted from the `date` it was granted
DEFAULT_WINDOWS_PATHEXT = ".COM;.EXE;.BAT;.CMD"


def resolve_tool(
    name: str,
    explicit: "str | None" = None,
    *,
    path_env: "str | None" = None,
    pathext_env: "str | None" = None,
    cwd: "Path | None" = None,
    is_windows: "bool | None" = None,
) -> str:
    """Resolve `name` to an absolute executable path without searching the current directory.

    Walks `PATH` (and `PATHEXT` on Windows so `.cmd`/`.exe` shims such as `npm.cmd`
    run via `CreateProcess` without `shell=True`), skipping empty, `.`, relative, and
    cwd entries to prevent cwd binary hijacking (CWE-427 / SEC-019).
    """
    win = (sys.platform == "win32") if is_windows is None else is_windows
    if explicit is not None:
        exp_path = Path(explicit)
        if not exp_path.is_absolute():
            raise FileNotFoundError(f"{name} path must be absolute: {explicit}")
        if exp_path.is_file() and (win or os.access(exp_path, os.X_OK)):
            return str(exp_path)
        raise FileNotFoundError(f"{name} executable not found at {explicit}")

    raw_path = os.environ.get("PATH", "") if path_env is None else path_env
    resolved_cwd = (Path.cwd() if cwd is None else cwd).resolve()

    if win:
        raw_ext = os.environ.get("PATHEXT", DEFAULT_WINDOWS_PATHEXT) if pathext_env is None else pathext_env
        exts = [
            ext if ext.startswith(".") else f".{ext}"
            for raw in raw_ext.split(";")
            if (ext := raw.strip())
        ] or list(DEFAULT_WINDOWS_PATHEXT.split(";"))
        ext_lower = {e.lower() for e in exts}
        if Path(name).suffix.lower() in ext_lower:
            candidates = [name]
        else:
            candidates = []
            seen: set[str] = set()
            for ext in exts:
                for variant in (f"{name}{ext.lower()}", f"{name}{ext}"):
                    if variant not in seen:
                        seen.add(variant)
                        candidates.append(variant)
    else:
        candidates = [name]

    for raw_entry in raw_path.split(os.pathsep):
        entry = raw_entry.strip().strip('"') if win else raw_entry
        if not entry or entry == ".":
            continue
        entry_path = Path(entry)
        if not entry_path.is_absolute():
            continue
        try:
            resolved_dir = entry_path.resolve()
        except OSError:
            continue
        if resolved_dir == resolved_cwd:
            continue
        for cand in candidates:
            candidate = entry_path / cand
            if not (candidate.is_file() and (win or os.access(candidate, os.X_OK))):
                continue
            try:
                if candidate.resolve().parent == resolved_cwd:
                    continue
            except OSError:
                continue
            return os.path.normpath(str(candidate))

    raise FileNotFoundError(
        f"{name} executable not found on PATH (ignoring current working directory)"
    )


def advisories(audit):
    """Map GHSA id -> (severity, package) for every advisory in an `npm audit --json` report."""
    found = {}
    for vuln in audit.get("vulnerabilities", {}).values():
        for via in vuln.get("via", []):
            if isinstance(via, dict) and via.get("url"):
                found[via["url"].rsplit("/", 1)[-1]] = (via.get("severity", "info"), via.get("name", "?"))
    return found


def pip_advisories(report):
    """Map advisory id (and each alias) -> (severity, package) from `pip-audit -f json` output.

    pip-audit gives no severity, so every advisory is treated as 'high'.
    """
    found = {}
    for dep in report.get("dependencies", []):
        for vuln in dep.get("vulns", []):
            for ident in [vuln["id"], *vuln.get("aliases", [])]:
                found[ident] = ("high", dep["name"])
    return found


def acceptance_status(entry, today):
    """Return ('active'|'expiring'|'expired'|'undated', expiry date or None) for an accepted entry."""
    try:
        expires = datetime.date.fromisoformat(entry["expires"])
        granted = datetime.date.fromisoformat(entry["date"])
    except (KeyError, ValueError, TypeError):
        return "undated", None
    if (expires - granted).days > MAX_DAYS:
        return "undated", None
    if expires < today:
        return "expired", expires
    if (expires - today).days <= WARN_DAYS:
        return "expiring", expires
    return "active", expires


def evaluate(audit, accepted, level, today=None, found=None):
    """Classify advisories.

    Returns (blocking, accepted_hits, problems): unaccepted advisories >= level
    (including ones whose acceptance expired or is invalid), accepted ones that
    are still valid, and notices about expired, invalid, or soon-to-expire acceptances.
    """
    today = today or datetime.date.today()
    threshold = LEVELS.index(level)
    blocking, accepted_hits, problems = [], [], []
    for ghsa, (severity, package) in sorted((found if found is not None else advisories(audit)).items()):
        entry = accepted.get(ghsa)
        status, expires = acceptance_status(entry, today) if entry else (None, None)
        if status in ("active", "expiring"):
            accepted_hits.append((ghsa, severity, package, entry))
            if status == "expiring":
                problems.append(f"EXPIRING {ghsa} ({package}) on {expires}: re-review and renew or fix")
            continue
        if status == "expired":
            problems.append(f"EXPIRED {ghsa} ({package}) on {expires}: acceptance no longer counts")
        elif status == "undated":
            problems.append(f"INVALID {ghsa} ({package}): acceptance needs a valid `date` and an `expires` date (YYYY-MM-DD) at most {MAX_DAYS} days after it, and does not count")
        if LEVELS.index(severity) >= threshold:
            blocking.append((ghsa, severity, package))
    return blocking, accepted_hits, problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ecosystem", choices=["npm", "python"], default="npm")
    parser.add_argument("--prefix", help="npm project directory to audit (npm)")
    parser.add_argument("--requirements", help="pinned requirements file to audit (python)")
    parser.add_argument("--accepted", required=True, help="JSON file of accepted advisories")
    parser.add_argument("--level", default="high", choices=LEVELS)
    parser.add_argument("--npm", help="explicit absolute path to npm executable (npm)")
    parser.add_argument("--uvx", help="explicit absolute path to uvx executable (python)")
    args = parser.parse_args()

    accepted_file = Path(args.accepted)
    accepted = {}
    if accepted_file.is_file():
        accepted = {e["id"]: e for e in json.loads(accepted_file.read_text(encoding="utf-8"))["accepted"]}

    try:
        if args.ecosystem == "npm":
            npm = resolve_tool("npm", args.npm)
            command = [npm, "audit", "--prefix", args.prefix, "--json"]
        else:
            uvx = resolve_tool("uvx", args.uvx)
            command = [uvx, "pip-audit", "-r", args.requirements, "--disable-pip", "--no-deps", "-f", "json"]
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    try:
        result = subprocess.run(
            command, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False
        )
    except OSError as exc:
        print(f"failed to run {command[0]}: {exc}", file=sys.stderr)
        return 2
    try:
        audit = json.loads(result.stdout)
    except json.JSONDecodeError:
        print(f"{command[0]} produced no JSON (exit {result.returncode}): {result.stderr.strip()[:300]}", file=sys.stderr)
        return 2
    found = pip_advisories(audit) if args.ecosystem == "python" else None

    blocking, accepted_hits, problems = evaluate(audit, accepted, args.level, found=found)
    for ghsa, severity, package, entry in accepted_hits:
        print(f"ACCEPTED {ghsa} ({severity}, {package}) by {entry['accepted_by']} on {entry['date']}: "
              f"{entry['reason']} Expires: {entry['expires']}. Re-check: {entry['recheck']}")
    for problem in problems:
        print(problem)
    for ghsa, severity, package in blocking:
        print(f"BLOCKING {ghsa} ({severity}, {package}): not accepted; fix the dependency or ask the user to accept the risk with an expiry")
    if blocking:
        return 1
    print(f"audit gate passed at level '{args.level}' ({len(accepted_hits)} accepted advisories noted).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
