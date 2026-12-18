"""Where bobp finds the external programs it runs (node, npm, make, git, promptfoo).

TLDR:
    bobp launches a few programs it does not ship. find_tool(name) answers where
    each one is, in this order, at RUN time:
      1. environment variable  BOBP_<NAME>   (BOBP_NODE, BOBP_NPM, ...)
      2. config file           ~/.config/bobp/config.yaml   (`node: /path/to/node`)
      3. PATH
    If none of those has it, missing_message(name) tells the user what to do.
    `bobp doctor` searches the usual install locations and `bobp doctor --save`
    writes what it found into the config, so later runs need no PATH at all.
    This module is run-time only; the Makefile (build time) never reads it and
    never consults PATH.

    The config is a flat YAML file: `key: value` lines, `#` comments, plain or
    quoted values. That is all bobp reads or writes, so no YAML library is needed.
"""

import os
import re
import shlex
import stat
import sys
from pathlib import Path

try:
    from ._common import open_nofollow, printable, write_text_safely
except ImportError:
    from _common import open_nofollow, printable, write_text_safely

CONFIG_ENV = "BOBP_CONFIG"
MAX_CONFIG_BYTES = 64 * 1024
DEFAULT_WINDOWS_PATHEXT = ".COM;.EXE;.BAT;.CMD"
_IS_POSIX = os.name != "nt"
CONFIG_HEADER = (
    "# bobp: where this machine keeps the programs bobp runs.\n"
    "# One `name: /full/path` per line. Environment BOBP_<NAME> overrides a line here.\n"
    "# `bobp doctor --save` fills this in.\n"
)

# name -> executable names that count as that tool on PATH
KNOWN_TOOLS = {
    "node": ("node",),
    "npm": ("npm",),
    "make": ("make", "gmake", "mingw32-make"),
    "git": ("git",),
    "promptfoo": ("promptfoo",),
    "uv": ("uv",),
}


def config_path() -> Path:
    override = os.environ.get(CONFIG_ENV, "").strip()
    if override:
        return Path(override)
    base = os.environ.get("XDG_CONFIG_HOME", "").strip()
    root = Path(base) if base else Path.home() / ".config"
    return root / "bobp" / "config.yaml"


def _parse_value(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == "'" and raw[-1] == "'":
        return raw[1:-1].replace("''", "'")
    if len(raw) >= 2 and raw[0] == '"' and raw[-1] == '"':
        return raw[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    hash_at = raw.find(" #")
    return (raw[:hash_at] if hash_at != -1 else raw).strip()


def load_config() -> "dict[str, str]":
    """Read the flat config safely (O_NOFOLLOW | O_NONBLOCK, S_ISREG, <= 64 KiB, owner/mode on POSIX).

    Missing, unreadable, oversized, non-regular, or untrusted-permission files give {}.
    """
    path = config_path()
    flags = (
        os.O_RDONLY
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
    )
    try:
        fd = open_nofollow(path, flags)
    except OSError:
        return {}
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            return {}
        if _IS_POSIX and hasattr(os, "geteuid"):
            if info.st_uid != os.geteuid() or (info.st_mode & 0o022):
                safe_path = printable(str(path))
                print(
                    f"Warning: ignoring {safe_path} "
                    "(untrusted owner or group/world-writable permissions). "
                    f"Fix with: chmod 600 {shlex.quote(safe_path)}",
                    file=sys.stderr,
                )
                return {}
        chunks: list[bytes] = []
        total = 0
        limit = MAX_CONFIG_BYTES + 1
        while total < limit:
            chunk = os.read(fd, min(65536, limit - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        if total > MAX_CONFIG_BYTES:
            return {}
        text = b"".join(chunks).decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return {}
    finally:
        os.close(fd)

    values: "dict[str, str]" = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip().lower()
        if key.isidentifier() and value.strip():
            values[key] = _parse_value(value)
    return values


def _validate_config_entry(key: str, value: str) -> "tuple[str, str]":
    norm_key = key.lower()
    if not norm_key.isidentifier():
        raise ValueError(f"Invalid config key: {printable(key)!r}")
    if not isinstance(value, str) or not value:
        raise ValueError(f"Config value for {norm_key!r} must be a non-empty string.")
    if "\n" in value or "\r" in value or printable(value, limit=len(value) + 1) != value:
        raise ValueError(f"Config value for {norm_key!r} contains newlines or control characters.")
    if not os.path.isabs(value):
        raise ValueError(f"Config value for {norm_key!r} must be an absolute path: {printable(value)!r}")
    return norm_key, value


def save_config(updates: "dict[str, str]") -> Path:
    """Merge `updates` into the config and write it (0700 dir, 0600 file on POSIX)."""
    validated_updates = dict(_validate_config_entry(k, v) for k, v in updates.items())
    merged = load_config()
    merged.update(validated_updates)
    for k, v in list(merged.items()):
        _validate_config_entry(k, v)
    path = config_path()
    parent_existed = path.parent.exists()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if _IS_POSIX and not parent_existed:
        os.chmod(path.parent, 0o700)
    body = "".join(f"{key}: '{value.replace(chr(39), chr(39) * 2)}'\n" for key, value in sorted(merged.items()))
    write_text_safely(path, CONFIG_HEADER + body, mode=0o600 if _IS_POSIX else None)
    if _IS_POSIX:
        os.chmod(path, 0o600)
    return path


def _usable(path: str) -> bool:
    return bool(path) and os.path.isabs(path) and os.path.isfile(path) and os.access(path, os.X_OK)


def safe_which(
    name: str,
    *,
    path_env: "str | None" = None,
    pathext_env: "str | None" = None,
    cwd: "Path | None" = None,
    is_windows: "bool | None" = None,
) -> "str | None":
    """Locate `name` on PATH without searching the current working directory (SEC-019).

    Walks `PATH` (and `PATHEXT` on Windows) directly, skipping empty, `.`, relative,
    and resolved-cwd entries, and returns an absolute path or None.
    """
    win = (sys.platform == "win32") if is_windows is None else is_windows
    raw_path = os.environ.get("PATH", "") if path_env is None else path_env
    resolved_cwd = (Path.cwd() if cwd is None else cwd).resolve()

    if win:
        raw_ext = (
            os.environ.get("PATHEXT", DEFAULT_WINDOWS_PATHEXT)
            if pathext_env is None
            else pathext_env
        )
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
    return None


def _is_safe_resolved_path(found: str) -> bool:
    if not found or not os.path.isabs(found):
        return False
    try:
        return Path(found).parent.resolve() != Path.cwd().resolve()
    except OSError:
        return False


def resolve(name: str, which=None) -> "tuple[str | None, str]":
    """Return (path, source) where source is 'env', 'config', 'PATH' or 'missing'/'broken-...'.

    A configured path that does not exist or is relative is reported, never silently
    replaced by PATH: the user asked for that exact program.
    """
    which = which or safe_which  # looked up per call so tests and wrappers can replace it
    env_value = os.environ.get(f"BOBP_{name.upper()}", "").strip()
    if env_value:
        return (env_value, "env") if _usable(env_value) else (None, f"broken-env:{env_value}")
    configured = load_config().get(name)
    if configured:
        return (configured, "config") if _usable(configured) else (None, f"broken-config:{configured}")
    for candidate in KNOWN_TOOLS.get(name, (name,)):
        found = which(candidate)
        if found and _is_safe_resolved_path(found):
            return found, "PATH"
    return None, "missing"


def find_tool(name: str, which=None) -> "str | None":
    return resolve(name, which)[0]


def missing_message(name: str) -> str:
    """Tell the user how to make bobp able to run `name`."""
    _, source = resolve(name)
    upper = f"BOBP_{name.upper()}"
    if source.startswith("broken-"):
        where, _, value = source[len("broken-"):].partition(":")
        origin = f"environment variable {upper}" if where == "env" else f"{config_path()}"
        problem = f"{origin} points at {value!r}, which is not an executable file."
    else:
        problem = f"bobp could not find `{name}` (not in {upper}, {config_path()}, or on PATH)."
    return (
        f"{problem}\n"
        f"  Fix it: run `bobp doctor --save` to find it and record it, or set {upper}=<full path>,\n"
        f"  or add `{name}: <full path>` to {config_path()}."
    )


_NVM_VERSION_RE = re.compile(r"^v?(\d+)(?:\.(\d+))?(?:\.(\d+))?")


def _nvm_sort_key(bin_dir: Path) -> "tuple[int, tuple[int, int, int], str]":
    """Sort NVM version dirs numerically by semver (v22 > v9), with safe fallback for non-numeric names."""
    name = bin_dir.parent.name
    match = _NVM_VERSION_RE.match(name)
    if match:
        nums = tuple(int(part) if part is not None else 0 for part in match.groups())
        return (1, nums, name)
    return (0, (0, 0, 0), name)


def _candidate_dirs() -> "list[Path]":
    """Usual install locations searched by `bobp doctor` (never by normal commands)."""
    home = Path.home()
    dirs: "list[Path]" = []
    if sys.platform == "win32":
        for var in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA", "APPDATA"):
            base = os.environ.get(var)
            if base:
                dirs += [Path(base) / "nodejs", Path(base) / "Programs" / "nodejs",
                         Path(base) / "Git" / "cmd", Path(base) / "Git" / "usr" / "bin",
                         Path(base) / "npm"]
        dirs += [home / "AppData" / "Local" / "Volta" / "bin", home / "scoop" / "shims",
                 home / ".local" / "bin"]
    else:
        dirs += [
            Path("/usr/local/bin"),
            Path("/usr/bin"),
            Path("/opt/homebrew/bin"),
            Path("/home/linuxbrew/.linuxbrew/bin"),
            home / ".local" / "bin",
            home / ".local" / "share" / "mise" / "shims",
            home / ".asdf" / "shims",
            home / ".volta" / "bin",
            home / ".cargo" / "bin",
        ]
        nvm = home / ".nvm" / "versions" / "node"
        if nvm.is_dir():
            dirs += sorted(nvm.glob("*/bin"), key=_nvm_sort_key, reverse=True)
    return [d for d in dirs if d.is_dir()]


def discover(name: str, which=None) -> "str | None":
    """Like find_tool, but also searches the usual install locations. For `bobp doctor` only."""
    found = find_tool(name, which)
    if found:
        return found
    suffixes = ("", ".exe", ".cmd", ".bat") if sys.platform == "win32" else ("",)
    for directory in _candidate_dirs():
        for exe in KNOWN_TOOLS.get(name, (name,)):
            for suffix in suffixes:
                candidate = directory / (exe + suffix)
                if _usable(str(candidate)):
                    return str(candidate)
    return None
