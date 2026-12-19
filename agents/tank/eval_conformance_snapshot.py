"""Prepare EVAL-11 source inventory; --copy requires the conductor's slot grant.

No clean, install, tests, builds, or deletion is performed by this utility.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
EXCLUDED = {".git", "build", "dist", ".venv", "node_modules", "__pycache__",
            ".pytest_cache", ".history", ".via", ".env", ".mcp.json",
            ".claude.json", "settings.local.json"}


def no_links(path):
    for item in (path, *path.parents):
        if item.is_symlink() or (hasattr(item, "is_junction") and item.is_junction()):
            raise RuntimeError(f"Link refused: {item}")
        if item == ROOT:
            break


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--copy", action="store_true")
    parser.add_argument("--run-name", default="eval-conformance",
                        help="New build-only run directory; existing evidence is refused")
    args = parser.parse_args()
    if not re.fullmatch(r"eval-conformance(?:-[A-Za-z0-9_-]+)?", args.run_name):
        raise RuntimeError("Run name must be a simple eval-conformance[-suffix] directory name")
    DEST = ROOT / "build" / args.run_name / "source"
    EVIDENCE = DEST.parent / "evidence"
    no_links(ROOT)
    no_links(DEST.parent)
    if not DEST.resolve().is_relative_to((ROOT / "build").resolve()):
        raise RuntimeError("Destination is outside project build")
    if DEST.exists() or EVIDENCE.exists():
        raise RuntimeError("Destination/evidence already exists; preserve it and choose a new reviewed run path")
    raw = subprocess.check_output(
        ["C:/Program Files/Git/cmd/git.exe", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT)
    inventory = {}
    for name in sorted(set(raw.decode("utf-8").split("\0")) - {""}):
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts:
            raise RuntimeError(f"Invalid source path: {name}")
        if any(part in EXCLUDED or part.endswith(".egg-info") for part in relative.parts):
            continue
        if relative.name.startswith(".env") or relative.suffix.lower() in {".pem", ".key", ".pfx", ".p12"}:
            continue
        source = ROOT / relative
        no_links(source)
        if not source.exists():  # tracked deletion
            continue
        if not source.is_file() or not source.resolve().is_relative_to(ROOT):
            raise RuntimeError(f"Nonregular/outside source: {name}")
        inventory[name] = sha(source)
    for required in ("Makefile", "pyproject.toml", "uv.lock", "agents/PROJECT.md",
                     "bobp/tools/persona_eval_assets/workflow_provider.py"):
        if required not in inventory:
            raise RuntimeError(f"Required source absent: {required}")
    print(json.dumps({"source": str(DEST), "evidence": str(EVIDENCE),
                      "files": len(inventory), "copy_requested": args.copy}, indent=2))
    if not args.copy:
        return
    EVIDENCE.mkdir(parents=True, exist_ok=False)
    DEST.mkdir(exist_ok=False)
    for name, expected in inventory.items():
        source, target = ROOT / name, DEST / name
        no_links(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        if sha(source) != expected or sha(target) != expected:
            raise RuntimeError(f"Source changed during snapshot: {name}; preserve partial copy")
    (EVIDENCE / "source-sha256.json").write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
    print("Snapshot complete. No project gate executed.")


if __name__ == "__main__":
    main()
