"""bobp command-line dispatcher.

TLDR:
    Single `bobp <subcommand> [args...]` entry point that front-ends the
    scripts in bobp.tools. Each subcommand maps to a tool module; the
    module is imported lazily (only when its subcommand is invoked) so
    that one subcommand's imports never block another's. Argument parsing itself is delegated entirely to each
    module's own main(), which parses sys.argv directly, so this
    dispatcher just rewrites sys.argv[0] to the subcommand name before
    calling in.

    Bob-protocol project management (install/update/pull/clean/diff) is
    implemented natively in bobp.tools._bob_manage; the templates Makefile's
    install_bob/update_bob/pull_bob/clean_bob/diff_bob targets are now thin
    wrappers that just call these subcommands.
"""

import importlib
import sys

SUBCOMMANDS = {
    "init": "bobp.tools.bob_init",
    "handoff": "bobp.tools.handoff",
    "block-compact": "bobp.tools.block_compact",
    "chat": "bobp.tools.chat",
    "chat-diagram": "bobp.tools.chat_diagram",
    "chat-report": "bobp.tools.chat_report",
    "doctor": "bobp.tools.doctor",
    "make": "bobp.tools.make",
    "merge": "bobp.tools.merge",
    "eval": "bobp.eval",
    "tasks": "bobp.tools.tasks",
    "tldr": "bobp.tools.tldr",
    "trace-annotate": "bobp.tools.trace_annotate",
    "install": "bobp.tools.bob_install",
    "update": "bobp.tools.bob_update",
    "pull": "bobp.tools.bob_pull",
    "clean": "bobp.tools.bob_clean",
    "diff": "bobp.tools.bob_diff",
}


def print_help() -> None:
    print("usage: bobp [-V | --version] <subcommand> [args...]")
    print()
    print("options:")
    print("  -V, --version   print the installed bobp version and exit")
    print()
    print("subcommands:")
    for name in sorted(SUBCOMMANDS):
        print(f"  {name}")
    print()
    print("Run `bobp <subcommand> --help` for subcommand-specific options.")
    print()
    print("Exit codes:")
    print("  0  Success")
    print("  1  Failure")
    print("  2  Invalid usage or confirmation required")


def main(argv: "list[str] | None" = None) -> int:
    from bobp.tools._common import ensure_utf8_streams

    ensure_utf8_streams()
    argv = sys.argv[1:] if argv is None else list(argv)

    if not argv:
        print_help()
        return 1

    if argv[0] in ("-h", "--help"):
        print_help()
        return 0

    if argv[0] in ("-V", "--version"):
        import bobp

        print(f"bobp {bobp.__version__}")
        return 0

    name, rest = argv[0], argv[1:]
    module_path = SUBCOMMANDS.get(name)
    if module_path is None:
        print(f"bobp: unknown subcommand '{name}'", file=sys.stderr)
        print_help()
        return 1

    if not any(arg in ("-h", "--help") for arg in rest):
        from bobp.tools import _version_check

        _version_check.check(name)

    module = importlib.import_module(module_path)
    prev_argv = sys.argv
    sys.argv = [name, *rest]
    try:
        rc = module.main()
    finally:
        sys.argv = prev_argv
    return rc if isinstance(rc, int) and not isinstance(rc, bool) else 0


if __name__ == "__main__":
    sys.exit(main())
