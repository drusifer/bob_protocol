#!/usr/bin/env python3
"""
Print TLDR: block contents from all *.py and *.md files.

TLDR:
    Scans the project for files containing a TLDR: marker and prints each
    file's one-liner summary and block so agents can orient without opening
    files. The files are those git knows about (tracked, plus untracked files
    that are not ignored); outside a git repository the directory is walked,
    skipping hidden tool and build folders. Symlinks are never followed.
    The project is located from the current directory (find_project_root).
    Used by `bobp tldr`.
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

try:
    from ._common import EXIT_CODES_EPILOG, find_project_root
    from ._tools import find_tool
except ImportError:
    from _common import EXIT_CODES_EPILOG, find_project_root
    from _tools import find_tool

TARGET_EXTENSIONS = {'.py', '.md'}


def find_tldr(path: str) -> tuple[str, list[str]] | None:
    """Return (one_liner, block_lines) for the TLDR block, or None if absent."""
    result = find_tldr_with_coords(path)
    if result is None:
        return None
    return (result['one_liner'], result['block_lines'])


def find_tldr_with_coords(path: str) -> dict | None:
    """Return TLDR block with coordinates, or None if absent.

    Returns dict with: one_liner, block_lines, block_text,
    start_line (1-based), end_line (1-based, inclusive),
    start_byte, end_byte.
    """
    try:
        raw = Path(path).read_bytes()
        lines = raw.decode('utf-8', errors='ignore').splitlines(keepends=True)
    except OSError:
        return None

    for i, line in enumerate(lines):
        if line.strip() != 'TLDR:':
            continue

        one_liner = ''
        if i >= 2 and lines[i - 1].strip() == '':
            one_liner = lines[i - 2].strip()

        block = []
        j = i + 1
        while j < len(lines):
            l = lines[j]
            if not l.strip():
                break
            if l[0] not in (' ', '\t'):
                break
            block.append(l.rstrip())
            j += 1

        if not block:
            return None

        # start_line = one-liner line (or TLDR: line if no one-liner)
        start_idx = (i - 2) if one_liner else i
        end_idx = j - 1  # last line of block (0-based)

        byte_offsets = [0]
        for l in lines:
            byte_offsets.append(byte_offsets[-1] + len(l.encode('utf-8')))

        return {
            'one_liner':   one_liner,
            'block_lines': block,
            'block_text':  '\n'.join(block),
            'start_line':  start_idx + 1,
            'end_line':    end_idx + 1,
            'start_byte':  byte_offsets[start_idx],
            'end_byte':    byte_offsets[end_idx + 1],
        }

    return None


SKIP_DIRS = frozenset({".git", ".venv", "venv", "node_modules", "build", "dist", "__pycache__"})


def _git_files(project_root: Path) -> "list[Path] | None":
    """Files git tracks or would track under `project_root`, or None if git cannot say."""
    git = find_tool("git")
    if git is None:
        return None
    result = subprocess.run(
        [git, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=project_root, capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
    )
    if result.returncode != 0:
        return None
    return [project_root / name for name in result.stdout.split("\0") if name]


def _walk_files(project_root: Path) -> "list[Path]":
    found = []
    for dirpath, dirnames, filenames in os.walk(project_root, followlinks=False):
        dirnames[:] = [name for name in dirnames if name not in SKIP_DIRS]
        found += [Path(dirpath) / name for name in filenames]
    return found


def discover_files(project_root: Path) -> list[str]:
    """Absolute paths of the project's regular .py/.md files."""
    candidates = _git_files(project_root)
    if candidates is None:
        candidates = _walk_files(project_root)
    return sorted(
        {
            str(path)
            for path in candidates
            if path.suffix in TARGET_EXTENSIONS and path.is_file() and not path.is_symlink()
        }
    )


def main(argv: "list[str] | None" = None):
    argparse.ArgumentParser(
        prog="bobp tldr",
        description="Print TLDR: block contents from the .py and .md files in this project.",
        epilog=EXIT_CODES_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    ).parse_args(argv)
    project_root = find_project_root()
    files = discover_files(project_root)
    if not files:
        print(f"bobp tldr: no .py or .md files found in {project_root}.", file=sys.stderr)
        sys.exit(1)

    results: list[tuple[str, tuple[str, list[str]]]] = []
    for path in files:
        result = find_tldr(path)
        if result:
            results.append((os.path.relpath(path, project_root), result))

    for rel, (one_liner, block) in sorted(results):
        print(f'{rel}:')
        if one_liner:
            print(one_liner)
        print('TLDR:')
        for line in block:
            print(line)
        print()


if __name__ == '__main__':
    main()
