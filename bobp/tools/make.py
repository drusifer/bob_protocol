#!/usr/bin/env python3
"""
bobp make — captured, chat-reporting wrapper around a project's own `make <target>`.

TLDR:
    Wraps `make <target>` invocations in the host project's own Makefile
    (bobp does not install or manage that Makefile), capturing all
    stdout/stderr to build/build.out (cleanup requests use only a memory tail)
    while selectively echoing output to
    the terminal based on a verbosity level (-v/-vv/-vvv). On completion it
    prints the last 10 lines of the build log and posts a pass/fail status
    message to agents/CHAT.md via chat.py.
    Key functions: main() orchestrates the run; should_echo() controls terminal
    output filtering; build_chat_message() composes the status summary; post_chat()
    delegates to chat.py; parse_args() handles -v/-vv/-vvv verbosity flags;
    drain() flushes remaining stream output after process exit; tail() reads the
    last N lines of a file efficiently.
    Role in the system: invoked by developers and agents instead of bare `make`;
    depends on chat.py for status reporting and writes to build/build.out for
    later inspection.
    Usage: bobp make [-v|-vv|-vvv] <target> [make-args...]

"""

import re
import sys
import datetime
import queue
import shutil
import subprocess
import threading
from collections import deque
from contextlib import nullcontext
from pathlib import Path

# ── Constants ────────────────────────────────────────────────────────────────

FAILURE_PATTERNS = re.compile(r'×|FAIL|Error:|AssertionError|failed \(|npm ERR')
ANSI_ESCAPE = re.compile(r'\x1b\[[0-9;]*m')
TAIL_LINES = 10
CHAT_MAX = 256

try:
    from ._common import EXIT_CODES_EPILOG, find_project_root
    from ._tools import find_tool, missing_message
except ImportError:
    from _common import EXIT_CODES_EPILOG, find_project_root
    from _tools import find_tool, missing_message

# ── Helpers ──────────────────────────────────────────────────────────────────

def strip_ansi(text):
    return ANSI_ESCAPE.sub('', text)


def should_echo(line, is_stderr, verbosity):
    if verbosity == 0:
        return False
    if is_stderr:
        return verbosity >= 1
    # stdout
    if verbosity >= 3:
        return True
    if verbosity == 2:
        return bool(FAILURE_PATTERNS.search(strip_ansi(line)))
    return False


def drain(stream, out_file, verbosity, is_stderr):
    """Read any remaining bytes after process exits."""
    while True:
        line = stream.readline()
        if not line:
            break
        decoded = line.decode(errors='replace')
        out_file.write(decoded)
        if should_echo(decoded, is_stderr, verbosity):
            dest = sys.stderr if is_stderr else sys.stdout
            dest.write(decoded)
            dest.flush()


def tail(path, n):
    try:
        with open(path, 'rb') as f:
            # Efficient tail: seek from end
            f.seek(0, 2)
            size = f.tell()
            block = min(size, 8192)
            f.seek(-block, 2)
            lines = f.read().decode(errors='replace').splitlines()
    except OSError:
        lines = []
    return lines[-n:]


def build_chat_message(target, exit_code, build_path, tail_lines):
    status = 'PASSED' if exit_code == 0 else f'FAILED exit={exit_code}'
    header = f'Build {status} | make {target} | {build_path}'
    # Append as many tail lines as fit within CHAT_MAX
    tail_text = ''
    for line in reversed([strip_ansi(l) for l in tail_lines]):
        candidate = f'\n{line.strip()}{tail_text}'
        if len(header) + len(candidate) <= CHAT_MAX:
            tail_text = candidate
        else:
            break
    return (header + tail_text)[:CHAT_MAX]


def post_chat(message, project_root):
    subprocess.run(
        [sys.executable, '-m', 'bobp.tools.chat', message, '--persona', 'make', '--cmd', 'build'],
        cwd=project_root,
    )


MAKE_INSTALL_HINT = (
    "  Install GNU make:\n"
    "    Windows: winget install ezwinports.make   (or: scoop install make / choco install make)\n"
    "             Recipes also need a POSIX shell: Git for Windows' sh.exe.\n"
    "    macOS:   xcode-select --install   (or: brew install make)\n"
    "    Linux:   sudo apt install make    (or: dnf/pacman/apk equivalent)\n"
)


def find_make():
    """Return the path of a usable GNU make (env, config, then PATH), or None."""
    return find_tool("make")


def _pump(stream, is_stderr, sink):
    """Read lines from a pipe on a worker thread (select() cannot poll pipes on Windows)."""
    try:
        for line in iter(stream.readline, b''):
            sink.put((line, is_stderr))
    finally:
        sink.put((None, is_stderr))


# ── Argument parsing ─────────────────────────────────────────────────────────

def _print_help() -> None:
    print("usage: bobp make [-h] [-v | -vv | -vvv] <target> [make-args...]")
    print()
    print("Run this project's own `make <target>`, capturing full output to build/build.out")
    print("and posting a pass/fail status summary to agents/CHAT.md.")
    print("clean/distclean requests keep only the last 10 lines in memory, without a build log.")
    print("To run the project Makefile's own `help` target, run: bobp make help")
    print()
    print("options:")
    print("  -h, --help   Show this wrapper help message and exit")
    print("  -v           Echo stderr live")
    print("  -vv          Echo stderr and failure lines live")
    print("  -vvv         Echo all stdout and stderr live")
    print()
    print(EXIT_CODES_EPILOG, end="")


def parse_args(argv):
    args = list(argv)
    if args and args[0] in ("-h", "--help"):
        _print_help()
        sys.exit(0)

    verbosity = 0

    # Accept -v, -vv, -vvv as the first argument
    if args and re.fullmatch(r'-v{1,3}', args[0]):
        verbosity = len(args.pop(0)) - 1  # strip leading '-'

    if args and args[0] in ("-h", "--help"):
        _print_help()
        sys.exit(0)

    if not args:
        _print_help()
        print('Error: no make target specified.', file=sys.stderr)
        sys.exit(2)

    return verbosity, args[0], args[1:]


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    verbosity, target, extra_args = parse_args(sys.argv[1:])

    project_root = find_project_root()
    build_dir = project_root / 'build'
    build_path = build_dir / 'build.out'
    # Inspect every argument: cleanup may follow another goal or a make option.
    # Conservatively include option operands named clean/distclean rather than
    # duplicating GNU make's parser. Assignments and similar names do not match.
    cleanup = any(arg in {'clean', 'distclean'} for arg in [target, *extra_args])
    capture_label = 'memory only (clean/distclean; no build log)' if cleanup else build_path

    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    header = f'=== make {target} @ {timestamp} ===\n'

    make_exe = find_make()
    if make_exe is None:
        print(missing_message('make'), file=sys.stderr)
        print(MAKE_INSTALL_HINT, file=sys.stderr, end='')
        sys.exit(127)

    cmd = [make_exe, target] + extra_args

    tail_buf = deque(maxlen=TAIL_LINES)
    tail_buf.append(header.rstrip('\r\n'))

    # Never create or hold a log inside a tree being cleaned, including on
    # failure. Recreating build/ after exit would violate clean postconditions.
    if not cleanup:
        build_dir.mkdir(exist_ok=True)
    capture = nullcontext() if cleanup else open(
        build_path, 'w', encoding='utf-8', errors='replace', newline='\n'
    )
    with capture as out_file:
        if out_file is not None:
            out_file.write(header)
            out_file.flush()

        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=project_root,
        )

        sink = queue.Queue()
        threads = [
            threading.Thread(target=_pump, args=(proc.stdout, False, sink), daemon=True),
            threading.Thread(target=_pump, args=(proc.stderr, True, sink), daemon=True),
        ]
        for t in threads:
            t.start()

        open_streams = len(threads)
        while open_streams:
            line, is_stderr = sink.get()
            if line is None:
                open_streams -= 1
                continue
            decoded = line.decode(errors='replace')
            tail_buf.extend(decoded.splitlines())
            if out_file is not None:
                try:
                    out_file.write(decoded)
                    out_file.flush()
                except OSError:
                    pass
            if should_echo(decoded, is_stderr, verbosity):
                dest = sys.stderr if is_stderr else sys.stdout
                dest.write(decoded)
                dest.flush()

        proc.wait()
        exit_code = proc.returncode

    # ── Post-run ─────────────────────────────────────────────────────────────

    tail_lines = list(tail_buf)

    print(f'\n=== last {TAIL_LINES} lines: {capture_label} ===')
    print('\n'.join(tail_lines))
    print(f'=== exit {exit_code} ===\n')

    msg = build_chat_message(target, exit_code, capture_label, tail_lines)
    post_chat(msg, project_root)

    sys.exit(exit_code)


if __name__ == '__main__':
    main()
