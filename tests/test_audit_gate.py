"""The audit gate blocks unaccepted advisories and only notes accepted ones."""

import datetime
import importlib.util
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "audit_gate", Path(__file__).resolve().parent.parent / "tools" / "audit_gate.py"
)
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)


def audit(*advisories):
    """Build a minimal `npm audit --json` report from (ghsa, severity, package) tuples."""
    return {"vulnerabilities": {
        pkg: {"via": [{"url": f"https://github.com/advisories/{ghsa}", "severity": sev, "name": pkg}]}
        for ghsa, sev, pkg in advisories
    }}


TODAY = datetime.date(2026, 11, 1)
ACCEPTED = {"GHSA-aaaa": {"accepted_by": "user", "date": "2026-10-31", "reason": "r", "recheck": "c", "expires": "2027-01-29"}}


def accepted_with(**changes):
    return {"GHSA-aaaa": {**ACCEPTED["GHSA-aaaa"], **changes}}


def test_accepted_advisory_does_not_block() -> None:
    blocking, accepted, problems = gate.evaluate(audit(("GHSA-aaaa", "high", "pkg")), ACCEPTED, "high", TODAY)
    assert problems == []
    assert blocking == []
    assert accepted[0][0] == "GHSA-aaaa"


def test_new_high_advisory_blocks() -> None:
    blocking, _, _ = gate.evaluate(audit(("GHSA-aaaa", "high", "a"), ("GHSA-bbbb", "high", "b")), ACCEPTED, "high", TODAY)
    assert [b[0] for b in blocking] == ["GHSA-bbbb"]


def test_advisory_below_level_does_not_block() -> None:
    blocking, _, _ = gate.evaluate(audit(("GHSA-bbbb", "moderate", "b")), ACCEPTED, "high", TODAY)
    assert blocking == []


def test_nested_dependency_via_strings_are_ignored() -> None:
    report = {"vulnerabilities": {"parent": {"via": ["child"]}}}
    assert gate.advisories(report) == {}


def test_expired_acceptance_blocks_again() -> None:
    blocking, accepted, problems = gate.evaluate(
        audit(("GHSA-aaaa", "high", "pkg")), accepted_with(expires="2026-10-31"), "high", TODAY)
    assert [b[0] for b in blocking] == ["GHSA-aaaa"]
    assert accepted == []
    assert problems[0].startswith("EXPIRED GHSA-aaaa")


def test_acceptance_without_expiry_does_not_count() -> None:
    entry = dict(ACCEPTED["GHSA-aaaa"])
    del entry["expires"]
    blocking, accepted, problems = gate.evaluate(audit(("GHSA-aaaa", "high", "pkg")), {"GHSA-aaaa": entry}, "high", TODAY)
    assert [b[0] for b in blocking] == ["GHSA-aaaa"] and accepted == []
    assert problems[0].startswith("INVALID GHSA-aaaa")


def test_acceptance_expiring_soon_still_passes_with_a_warning() -> None:
    blocking, accepted, problems = gate.evaluate(
        audit(("GHSA-aaaa", "high", "pkg")), accepted_with(expires="2026-11-10"), "high", TODAY)
    assert blocking == [] and len(accepted) == 1
    assert problems[0].startswith("EXPIRING GHSA-aaaa")


def test_acceptance_longer_than_90_days_does_not_count() -> None:
    blocking, accepted, problems = gate.evaluate(
        audit(("GHSA-aaaa", "high", "pkg")), accepted_with(expires="2027-03-01"), "high", TODAY)
    assert [b[0] for b in blocking] == ["GHSA-aaaa"] and accepted == []
    assert problems[0].startswith("INVALID GHSA-aaaa")


PIP_REPORT = {"dependencies": [{"name": "pkg", "version": "1.0", "vulns": [
    {"id": "PYSEC-2026-1", "aliases": ["GHSA-aaaa", "CVE-2026-1"], "fix_versions": ["1.1"]}]}]}


def test_python_advisory_blocks_until_accepted_by_alias() -> None:
    found = gate.pip_advisories(PIP_REPORT)
    assert {"PYSEC-2026-1", "GHSA-aaaa", "CVE-2026-1"} <= set(found)
    blocking, _, _ = gate.evaluate({}, {}, "high", TODAY, found=found)
    assert blocking
    blocking, accepted, _ = gate.evaluate({}, ACCEPTED, "high", TODAY, found=found)
    assert not [b for b in blocking if b[0] == "GHSA-aaaa"]
    assert any(a[0] == "GHSA-aaaa" for a in accepted)


def test_resolve_tool_windows_finds_cmd_and_exe_over_extensionless_shim(tmp_path: Path) -> None:
    work_dir = tmp_path / "work"
    bin_dir = tmp_path / "Program Files" / "nodejs"
    work_dir.mkdir()
    bin_dir.mkdir(parents=True)
    # Mirror Windows Node install: extensionless POSIX `npm` alongside `npm.cmd`.
    (bin_dir / "npm").write_text("#!/bin/sh\n", encoding="utf-8")
    npm_cmd = bin_dir / "npm.cmd"
    npm_cmd.write_text("@echo off\n", encoding="utf-8")
    uvx_exe = bin_dir / "uvx.exe"
    uvx_exe.write_text("exe", encoding="utf-8")

    quoted_path = f'"{bin_dir}"'
    assert (
        gate.resolve_tool(
            "npm",
            path_env=quoted_path,
            pathext_env=".COM;.EXE;.BAT;.CMD",
            cwd=work_dir,
            is_windows=True,
        )
        == str(npm_cmd.resolve())
    )
    assert (
        gate.resolve_tool(
            "uvx",
            path_env=quoted_path,
            pathext_env=".COM;.EXE;.BAT;.CMD",
            cwd=work_dir,
            is_windows=True,
        )
        == str(uvx_exe.resolve())
    )


def test_resolve_tool_never_accepts_cwd_or_relative_path_entries(tmp_path: Path) -> None:
    work_dir = tmp_path / "repo"
    rel_bin = work_dir / "relbin"
    real_bin = tmp_path / "real_bin"
    rel_bin.mkdir(parents=True)
    real_bin.mkdir()

    # Plant decoys in cwd and a relative subdirectory.
    (work_dir / "npm.exe").write_text("decoy", encoding="utf-8")
    (work_dir / "npm.cmd").write_text("decoy", encoding="utf-8")
    (rel_bin / "npm.cmd").write_text("decoy", encoding="utf-8")
    real_npm = real_bin / "npm.cmd"
    real_npm.write_text("@echo off\n", encoding="utf-8")

    poisoned_only = os.pathsep.join(["", ".", "relbin", str(work_dir)])
    with pytest.raises(FileNotFoundError):
        gate.resolve_tool(
            "npm",
            path_env=poisoned_only,
            pathext_env=".COM;.EXE;.BAT;.CMD",
            cwd=work_dir,
            is_windows=True,
        )

    with_real = os.pathsep.join(["", ".", "relbin", str(work_dir), str(real_bin)])
    found = gate.resolve_tool(
        "npm",
        path_env=with_real,
        pathext_env=".COM;.EXE;.BAT;.CMD",
        cwd=work_dir,
        is_windows=True,
    )
    assert found == str(real_npm.resolve())


def test_resolve_tool_posix_skips_cwd_and_non_executable(tmp_path: Path) -> None:
    work_dir = tmp_path / "repo"
    nonexec_bin = tmp_path / "nonexec"
    real_bin = tmp_path / "real_bin"
    work_dir.mkdir()
    nonexec_bin.mkdir()
    real_bin.mkdir()

    cwd_npm = work_dir / "npm"
    cwd_npm.write_text("#!/bin/sh\n", encoding="utf-8")
    nonexec_npm = nonexec_bin / "npm"
    nonexec_npm.write_text("#!/bin/sh\n", encoding="utf-8")
    real_npm = real_bin / "npm"
    real_npm.write_text("#!/bin/sh\n", encoding="utf-8")

    if sys.platform != "win32":
        cwd_npm.chmod(0o755)
        nonexec_npm.chmod(0o644)
        real_npm.chmod(0o755)
        search_dirs = [str(work_dir), str(nonexec_bin), str(real_bin)]
    else:
        # Windows lacks POSIX execute bits; still verify cwd is skipped.
        search_dirs = ["", ".", str(work_dir), str(real_bin)]

    found = gate.resolve_tool(
        "npm",
        path_env=os.pathsep.join(search_dirs),
        cwd=work_dir,
        is_windows=False,
    )
    assert found == str(real_npm.resolve())


def test_resolve_tool_preserves_symlinked_dir_and_blocks_cwd_symlinks(tmp_path: Path) -> None:
    work_dir = tmp_path / "repo"
    real_bin = tmp_path / "versions" / "v22" / "bin"
    symlink_dir = tmp_path / "current_bin"
    cwd_link_dir = tmp_path / "cwd_link_dir"
    leaf_host_dir = tmp_path / "leaf_host_bin"
    for d in (work_dir, real_bin, leaf_host_dir):
        d.mkdir(parents=True)

    real_npm = real_bin / "npm"
    real_npm.write_text("#!/bin/sh\n", encoding="utf-8")
    cwd_npm = work_dir / "npm"
    cwd_npm.write_text("#!/bin/sh\n", encoding="utf-8")
    if sys.platform != "win32":
        real_npm.chmod(0o755)
        cwd_npm.chmod(0o755)

    try:
        os.symlink(real_bin, symlink_dir)
        os.symlink(work_dir, cwd_link_dir)
        os.symlink(cwd_npm, leaf_host_dir / "npm")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not available")

    # Symlinked PATH dir is preserved in output.
    found = gate.resolve_tool("npm", path_env=str(symlink_dir), cwd=work_dir, is_windows=False)
    assert found == str(symlink_dir / "npm")

    # Both symlink-to-cwd dir and leaf symlink pointing into cwd are rejected.
    poisoned = os.pathsep.join([str(cwd_link_dir), str(leaf_host_dir)])
    with pytest.raises(FileNotFoundError):
        gate.resolve_tool("npm", path_env=poisoned, cwd=work_dir, is_windows=False)

    # Legitimate symlinked dir after poisoned entries still resolves cleanly.
    combined = os.pathsep.join([str(cwd_link_dir), str(leaf_host_dir), str(symlink_dir)])
    assert gate.resolve_tool("npm", path_env=combined, cwd=work_dir, is_windows=False) == str(
        symlink_dir / "npm"
    )


def test_resolve_tool_explicit_requires_absolute_existing_file(tmp_path: Path) -> None:
    tool = tmp_path / "npm.cmd"
    tool.write_text("@echo off\n", encoding="utf-8")
    if sys.platform != "win32":
        tool.chmod(stat.S_IRWXU)

    assert gate.resolve_tool("npm", explicit=str(tool.resolve())) == str(tool.resolve())

    with pytest.raises(FileNotFoundError, match="must be absolute"):
        gate.resolve_tool("npm", explicit="npm.cmd")

    with pytest.raises(FileNotFoundError, match="not found"):
        gate.resolve_tool("npm", explicit=str((tmp_path / "missing.cmd").resolve()))


def test_main_resolves_npm_and_uvx_and_handles_missing_tool(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    accepted = tmp_path / "accepted.json"
    accepted.write_text(json.dumps({"accepted": []}), encoding="utf-8")
    fake_npm = tmp_path / "npm.cmd"
    fake_npm.write_text("@echo off\n", encoding="utf-8")
    fake_uvx = tmp_path / "uvx.exe"
    fake_uvx.write_text("exe", encoding="utf-8")
    if sys.platform != "win32":
        fake_npm.chmod(0o755)
        fake_uvx.chmod(0o755)

    seen_commands: list[list[str]] = []

    def fake_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        seen_commands.append(cmd)
        payload = {"vulnerabilities": {}} if cmd[0] == str(fake_npm.resolve()) else {"dependencies": []}
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(payload), stderr="")

    monkeypatch.setattr(gate.subprocess, "run", fake_run)

    # 1. Explicit --npm flag passes resolved executable to subprocess.run.
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "audit_gate.py",
            "--ecosystem",
            "npm",
            "--prefix",
            str(tmp_path),
            "--accepted",
            str(accepted),
            "--npm",
            str(fake_npm.resolve()),
        ],
    )
    assert gate.main() == 0
    assert seen_commands[-1][0] == str(fake_npm.resolve())
    assert seen_commands[-1][1:] == ["audit", "--prefix", str(tmp_path), "--json"]

    # 2. Explicit --uvx flag passes resolved executable for python ecosystem.
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "audit_gate.py",
            "--ecosystem",
            "python",
            "--requirements",
            str(tmp_path / "req.txt"),
            "--accepted",
            str(accepted),
            "--uvx",
            str(fake_uvx.resolve()),
        ],
    )
    assert gate.main() == 0
    assert seen_commands[-1][0] == str(fake_uvx.resolve())
    assert seen_commands[-1][1:3] == ["pip-audit", "-r"]

    # 3. Missing tool returns exit code 2 cleanly on stderr.
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "audit_gate.py",
            "--ecosystem",
            "npm",
            "--prefix",
            str(tmp_path),
            "--accepted",
            str(accepted),
        ],
    )
    assert gate.main() == 2
    assert "npm executable not found" in capsys.readouterr().err
