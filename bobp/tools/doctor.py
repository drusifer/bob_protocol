#!/usr/bin/env python3
"""
bobp doctor — check (and optionally install) the tools Bob Protocol Tasks need.

TLDR:
    `bobp make <target>` runs the project's own Makefile, and the Makefile
    recipes, `bobp chat-report --svg` and `bobp persona-eval` lean on external
    programs: GNU make, a POSIX shell with coreutils, git, uv and Node.js/npm.
    On Linux and macOS most of these are already there; on Windows none of
    them ship with the OS. `bobp doctor` reports what is present, prints the
    exact install command for the detected platform and package manager, and
    with --install runs those commands after asking.
    Key functions: check_tools() probes PATH; install_command() picks the
    package-manager command; main() renders the report and handles --install.
    Exit codes: 0 all required tools present, 1 a required tool is missing,
    2 invalid usage.
    Usage: bobp doctor [--save] [--install] [--yes]
"""

import argparse
import importlib.util
import os
import shlex
import subprocess
import sys
import sysconfig
from dataclasses import dataclass
from pathlib import Path

try:
    from . import _tools
    from ._common import EXIT_CODES_EPILOG
except ImportError:
    import _tools
    from _common import EXIT_CODES_EPILOG

IS_WINDOWS = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"


@dataclass(frozen=True)
class Tool:
    key: str  # package key used by the install tables
    probes: "tuple[str, ...]"  # any one of these on PATH counts as present
    why: str
    required: bool
    windows_only: bool = False


TOOLS = (
    Tool("make", ("make", "gmake", "mingw32-make"), "runs `bobp make <target>` and the Makefile", True),
    Tool(
        "sh",
        ("sh",),
        "Makefile recipes use find/touch/rm/sed (on Windows: Git for Windows' usr\\bin)",
        True,
        windows_only=True,
    ),
    Tool("git", ("git",), "project root discovery, tldr, git merge driver", True),
    Tool("uv", ("uv",), "Makefile install/test targets (`uv sync`, `uv run`)", False),
    Tool("node", ("node",), "mermaid diagram validation and `chat-report --svg`", False),
    Tool("npm", ("npm",), "installs the mermaid/persona-eval npm dependencies", False),
)

# package key -> {manager: package name(s)}
PACKAGES = {
    "make": {"winget": "ezwinports.make", "scoop": "make", "choco": "make", "brew": "make",
             "apt": "make", "dnf": "make", "pacman": "make", "apk": "make", "zypper": "make"},
    "sh": {"winget": "Git.Git", "scoop": "git", "choco": "git"},
    "git": {"winget": "Git.Git", "scoop": "git", "choco": "git", "brew": "git",
            "apt": "git", "dnf": "git", "pacman": "git", "apk": "git", "zypper": "git"},
    "uv": {"winget": "astral-sh.uv", "scoop": "uv", "choco": "uv", "brew": "uv",
           "pacman": "uv", "apk": "uv"},
    "node": {"winget": "OpenJS.NodeJS.LTS", "scoop": "nodejs-lts", "choco": "nodejs-lts",
             "brew": "node", "apt": "nodejs", "dnf": "nodejs", "pacman": "nodejs",
             "apk": "nodejs", "zypper": "nodejs"},
    "npm": {"winget": "OpenJS.NodeJS.LTS", "scoop": "nodejs-lts", "choco": "nodejs-lts",
            "brew": "node", "apt": "npm", "dnf": "npm", "pacman": "npm",
            "apk": "npm", "zypper": "npm"},
}

# Detection order: first manager found on PATH wins.
MANAGERS_WINDOWS = ("winget", "scoop", "choco")
MANAGERS_MAC = ("brew",)
MANAGERS_LINUX = ("apt", "dnf", "pacman", "apk", "zypper", "brew")
MANAGER_BINARY = {"apt": "apt-get"}


def _resolve_abs(binary: str, which=None) -> "str | None":
    finder = which or _tools.safe_which
    found = finder(binary)
    if found and _tools._is_safe_resolved_path(found):
        return found
    return None


def detect_manager(which=None) -> "str | None":
    managers = MANAGERS_WINDOWS if IS_WINDOWS else MANAGERS_MAC if IS_MAC else MANAGERS_LINUX
    for manager in managers:
        if _resolve_abs(MANAGER_BINARY.get(manager, manager), which):
            return manager
    return None


def install_command(tool_key: str, manager: "str | None", which=None) -> "list[str] | None":
    """The argv (with resolved absolute executable paths) that installs `tool_key` with `manager`."""
    if manager is None:
        return None
    if tool_key == "uv" and manager not in PACKAGES["uv"]:
        return _uv_pip_command(which=which)
    package = PACKAGES.get(tool_key, {}).get(manager)
    if package is None:
        return None
    binary = _resolve_abs(MANAGER_BINARY.get(manager, manager), which)
    if binary is None:
        return None
    if manager == "winget":
        return [binary, "install", "--id", package, "-e", "--accept-package-agreements",
                "--accept-source-agreements"]
    if manager == "scoop":
        return [binary, "install", package]
    if manager == "choco":
        return [binary, "install", "-y", package]
    if manager == "brew":
        return [binary, "install", package]
    prefix: "list[str]" = []
    if not _is_root():
        sudo = _resolve_abs("sudo", which)
        if sudo is None:
            return None
        prefix = [sudo]
    if manager == "apt":
        return [*prefix, binary, "install", "-y", package]
    if manager == "dnf":
        return [*prefix, binary, "install", "-y", package]
    if manager == "pacman":
        return [*prefix, binary, "-S", "--noconfirm", package]
    if manager == "apk":
        return [*prefix, binary, "add", package]
    if manager == "zypper":
        return [*prefix, binary, "--non-interactive", "install", package]
    return None


def _is_externally_managed() -> bool:
    """Return True if the active Python is marked PEP 668 EXTERNALLY-MANAGED."""
    for key in ("stdlib", "platstdlib"):
        dir_path = sysconfig.get_path(key)
        if dir_path and (Path(dir_path) / "EXTERNALLY-MANAGED").is_file():
            return True
    return False


def _uv_pip_command(which=None) -> "list[str] | None":
    """uv has no distro package on most Linux managers; install it as a Python tool instead."""
    pipx = _resolve_abs("pipx", which)
    if pipx:
        return [pipx, "install", "uv"]
    if importlib.util.find_spec("pip") is None:
        return None
    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    if not in_venv and _is_externally_managed():
        return None
    # --user is rejected inside a virtualenv; there, install into the active environment.
    return [sys.executable, "-m", "pip", "install", *([] if in_venv else ["--user"]), "uv"]


def _is_root() -> bool:
    geteuid = getattr(os, "geteuid", None)
    return bool(geteuid and geteuid() == 0)


def check_tools(which=None, search=True) -> "list[tuple[Tool, str | None]]":
    """Return (tool, resolved path or None) for every tool that applies to this OS.

    Resolution is the same one the commands use (env var, config, PATH); with
    `search`, the usual install locations are tried as well, which only doctor does.
    """
    finder = _tools.discover if search else _tools.find_tool
    results = []
    for tool in TOOLS:
        if tool.windows_only and not IS_WINDOWS:
            continue
        results.append((tool, finder(tool.key, which)))
    return results


def shadowed_find(which=None) -> "str | None":
    """On Windows, return the path if `find` resolves to the OS's find.exe, not Unix find.

    C:\\Windows\\System32\\find.exe is a text-search tool with different arguments;
    a Makefile's `$(shell find ...)` silently breaks if it comes first on PATH.
    """
    if not IS_WINDOWS:
        return None
    found = _resolve_abs("find", which)
    if found and "\\windows\\system32" in found.replace("/", "\\").lower():
        return found
    return None


def _format_cmd(cmd: "list[str]") -> str:
    return subprocess.list2cmdline(cmd) if IS_WINDOWS else shlex.join(cmd)


def build_report(results, manager) -> "tuple[list[str], list[Tool]]":
    lines = []
    missing: "list[Tool]" = []
    for tool, path in results:
        if path:
            lines.append(f"  ok       {tool.key:<5} {path}")
            continue
        missing.append(tool)
        level = "MISSING " if tool.required else "optional"
        lines.append(f"  {level} {tool.key:<5} {tool.why}")
        cmd = install_command(tool.key, manager)
        lines.append(f"           install: {_format_cmd(cmd)}" if cmd else
                     "           install: see your platform's package manager")
    return lines, missing


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="bobp doctor",
        description="Check the tools Bob Protocol Tasks depend on and show how to install any that are missing.",
        epilog=EXIT_CODES_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--save", action="store_true",
                        help=f"record the paths found in {_tools.config_path()} so bobp needs no PATH lookup")
    parser.add_argument("--install", action="store_true", help="install missing tools with the detected package manager")
    parser.add_argument("--yes", "-y", action="store_true", help="with --save or --install, do not ask for confirmation")
    args = parser.parse_args()

    manager = detect_manager()
    results = check_tools()
    lines, missing = build_report(results, manager)

    print(f"bobp doctor ({sys.platform}, package manager: {manager or 'none found'})")
    print("\n".join(lines))
    shadow = shadowed_find()
    if shadow:
        print(f"\n  warning  `find` resolves to {shadow}, which is not Unix find.")
        print("           Put Git for Windows' usr\\bin ahead of System32 on PATH, or Makefile $(shell find ...) will break.")

    if args.save:
        found = {t.key: path for t, path in results if path and t.key in _tools.KNOWN_TOOLS}
        if not found:
            print("\nNo known tools found to save.")
        else:
            target = _tools.config_path()
            print(f"\nWill save to {target}:")
            for key, path in sorted(found.items()):
                print(f"  {key} -> {path}")
            proceed = args.yes
            if not proceed:
                try:
                    answer = input(f"Save these paths to {target}? [y/N] ").strip().lower()
                except EOFError:
                    answer = ""
                proceed = answer in ("y", "yes")
            if proceed:
                saved = _tools.save_config(found)
                print(f"\nSaved {', '.join(sorted(found))} to {saved}")
            else:
                print("Aborted; config not modified.")

    if missing and args.install:
        if manager is None:
            print("\nNo supported package manager found; install the tools above manually.", file=sys.stderr)
            sys.exit(1)
        done: "set[tuple[str, ...]]" = set()
        for tool in missing:
            cmd = install_command(tool.key, manager)
            if cmd is None or not os.path.isabs(cmd[0]) or tuple(cmd) in done:
                continue  # node and npm share one package
            done.add(tuple(cmd))
            if not args.yes:
                try:
                    answer = input(f"\nRun `{_format_cmd(cmd)}` to install {tool.key}? [y/N] ").strip().lower()
                except EOFError:
                    answer = ""
                if answer not in ("y", "yes"):
                    continue
            print(f"\n$ {_format_cmd(cmd)}")
            subprocess.run(cmd, check=False)
        print("\nOpen a new terminal so PATH changes apply, then run `bobp doctor` again.")
        results = check_tools()
        _, missing = build_report(results, manager)
    elif missing:
        print("\nRun `bobp doctor --install` to install the missing tools (asks before each one).")

    if any(tool.required for tool in missing):
        sys.exit(1)


if __name__ == "__main__":
    main()
