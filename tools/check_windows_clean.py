"""Bounded Windows RM_RF regression; retain every fixture/log under build/.

Run via bobp make test-windows-clean. Never cleans the primary checkout or
removes test residue. Each nested bobp make has its own agents/; wrapper output
is retained in sibling evidence, outside every fixture's cleanup targets.
"""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import uuid


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"


def check_path(path):
    """Reject escapes and reparse points before any fixture deletion."""
    absolute = path.absolute()
    if absolute == BUILD or not absolute.is_relative_to(BUILD):
        raise RuntimeError(f"Outside disposable build subtree: {absolute}")
    for part in (absolute, *absolute.parents):
        if part.exists() or part.is_symlink():
            info = part.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                raise RuntimeError(f"Link/reparse point refused: {part}")
        if part == ROOT:
            break
    if absolute.resolve() != absolute:
        raise RuntimeError(f"Path resolution changed: {absolute}")
    if absolute.is_dir():
        for child in absolute.iterdir():
            check_path(child)
    return absolute


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    if os.name != "nt":
        raise SystemExit("test-windows-clean requires native Windows; no simulated pass")
    run = BUILD / ("windows-clean-" + uuid.uuid4().hex)
    check_path(run)
    run.mkdir()
    evidence = run / "evidence"
    evidence.mkdir()
    preserved = [ROOT / ".venv/Scripts/python.exe"]
    protected_dirs = [BUILD / name for name in (
        "eval-conformance", "eval-briefs", "eval-linux", "eval-c-entry",
    )]
    protected_dirs.extend(p for p in BUILD.glob("windows-clean-*") if p != run)
    protected_dirs.extend(BUILD.glob("make-capture-*"))
    for directory in protected_dirs:
        if directory.exists():
            preserved.extend(p for p in directory.rglob("*") if p.is_file())
    before = {str(p): digest(p) for p in preserved}
    (evidence / "preservation-before.json").write_text(json.dumps(before, indent=2), encoding="utf-8")
    source = (ROOT / "Makefile").read_text(encoding="utf-8")
    (evidence / "Makefile.input").write_text(source, encoding="utf-8")
    cases = []

    def fixture(name, targets):
        work = run / name
        work.mkdir()
        (work / "agents").mkdir()
        (work / "Makefile").write_text(
            source + "\n.PHONY: probe\nprobe:\n\t$(call RM_RF," + targets + ")\n",
            encoding="utf-8",
        )
        return work

    def invoke(work, target="probe", extra=(), succeeds=True):
        # Validate the complete disposable tree immediately before Make executes.
        check_path(work)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT)
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["BOBP_NO_VERSION_CHECK"] = "1"
        result = subprocess.run(
            [sys.executable, "-m", "bobp.cli", "make", "-vvv", target, *extra],
            cwd=work, env=env, timeout=30, check=False,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        label = f"{len(cases):02d}-{work.name}-{target}"
        # Cleanup intentionally has no build.out. Capture full verbose wrapper
        # streams outside its targets, including errors, before asserting status.
        (evidence / (label + ".out")).write_text(result.stdout, encoding="utf-8")
        (evidence / (label + ".err")).write_text(result.stderr, encoding="utf-8")
        cases.append({"case": label, "cwd": str(work), "returncode": result.returncode,
                      "expected_success": succeeds})
        if (result.returncode == 0) != succeeds:
            raise AssertionError(f"Unexpected return code for {label}: {result.returncode}")
        return result.stdout + result.stderr

    def seed(work, name, directory=False):
        path = work / name
        check_path(path)
        if directory:
            path.mkdir()
            path = path / "sentinel.txt"
        path.write_text("disposable regression sentinel\n", encoding="utf-8")

    try:
        mixed = fixture("mixed", "missing-first dir-a file-a *.egg-info dir-b missing-last")
        for name in ("dir-a", "dir-b", "one.egg-info", "two.egg-info"):
            seed(mixed, name, True)
        seed(mixed, "file-a")
        shape = invoke(mixed, extra=("-n",))
        assert '(if exist "dir-a\\"' in shape and 'exit 1' in shape
        assert all((mixed / p).exists() for p in ("dir-a", "dir-b", "file-a", "one.egg-info", "two.egg-info"))
        posix = invoke(mixed, extra=("-n", "OS=Linux", "HOME=/nonexistent"))
        assert "rm -rf missing-first dir-a file-a *.egg-info dir-b missing-last" in posix
        invoke(mixed)
        assert all(not (mixed / p).exists() for p in ("dir-a", "dir-b", "file-a", "one.egg-info", "two.egg-info"))
        invoke(mixed)  # empty wildcard expansion / all missing: harmless no-op

        files = fixture("files-first", "file-first dir-after")
        seed(files, "file-first")
        seed(files, "dir-after", True)
        invoke(files)
        assert not (files / "file-first").exists() and not (files / "dir-after").exists()

        for name, directory in (("locked-file", False), ("locked-dir", True)):
            work = fixture(name, "locked after")
            seed(work, "locked", directory)
            seed(work, "after", True)
            locked = work / "locked" / "sentinel.txt" if directory else work / "locked"
            with locked.open("r"):
                invoke(work, succeeds=False)
            assert locked.exists() and (work / "after/sentinel.txt").exists()

        for target in ("clean", "distclean"):
            work = fixture("actual-" + target, "unused")
            for name in ("dist", "build", "sample.egg-info", ".venv"):
                seed(work, name, True)
            invoke(work, target)
            assert all(not (work / name).exists() for name in (
                "dist", "build", "sample.egg-info", ".venv",
            ))
        print(f"PASS: {len(cases)} command/fixture checks; full clean/distclean removal and lock failures confirmed")
    finally:
        after = {str(p): digest(p) for p in preserved}
        (evidence / "preservation-after.json").write_text(json.dumps(after, indent=2), encoding="utf-8")
        (evidence / "results.json").write_text(json.dumps(cases, indent=2), encoding="utf-8")
        print(f"Retained evidence: {evidence}")
        if before != after:
            raise AssertionError("Pre-existing evidence or root interpreter changed")


if __name__ == "__main__":
    main()
