"""`bobp eval` CLI — real `build/eval/` workspaces and subscription CLI harnesses.

Subcommands: `setup`, `prepare`, `run`, `score`, `report`.
Uses stdlib + `bobp.tools.{_common,_tools}` only (zero optional dependencies).
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from bobp.eval import checks, report, workspace
from bobp.tools._common import (
    EXIT_CODES_EPILOG,
    SafeIOError,
    find_project_root_or_none,
    printable,
    read_regular_strict,
)


def _run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")[:20]


def _default_build_root() -> Path:
    root = find_project_root_or_none() or Path.cwd()
    return root / "build"


def _read_prompt_option(prompt_text: str | None, prompt_file: str | None) -> str | None:
    if prompt_text is not None and prompt_file is not None:
        raise checks.EvalError("Specify at most one of --prompt or --prompt-file.", exit_code=2)
    if prompt_file is None:
        return prompt_text
    path = Path(prompt_file)
    if any(part == ".." for part in path.parts):
        raise checks.EvalError(f"Refusing path containing '..': {printable(prompt_file)}", exit_code=2)
    checks.validate_path_chain(path.parent, must_exist=True, purpose="read prompt file")
    try:
        content = read_regular_strict(
            path.parent,
            path.name,
            workspace.MAX_PROMPT_BYTES,
            error_cls=SafeIOError,
        )
    except SafeIOError as exc:
        raise checks.EvalError(str(exc), exit_code=2) from exc
    if content is None:
        raise checks.EvalError(f"Prompt file does not exist: {printable(prompt_file)}", exit_code=2)
    return content


class _Exit2Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs) -> None:
        kwargs.setdefault("allow_abbrev", False)
        super().__init__(*args, **kwargs)

    def error(self, message: str) -> None:  # type: ignore[override]
        print(f"bobp eval: {message}", file=sys.stderr)
        raise SystemExit(2)


def _build_parser() -> argparse.ArgumentParser:
    parser = _Exit2Parser(
        prog="bobp eval",
        description="Provision isolated build/eval workspaces, run CLI harnesses, and score/report results.",
        epilog=EXIT_CODES_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser(
        "setup",
        help="Check availability of claude, codex, gemini, uv, and git (read-only).",
        epilog=EXIT_CODES_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    p_prep = sub.add_parser(
        "prepare",
        help="Create build/eval/<run>/ with an isolated .venv, install bobp, and run `bobp install .`.",
        epilog=EXIT_CODES_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p_prep.add_argument("--dir", metavar="PATH", help="Target workspace dir (default: build/eval/<run-id>).")
    p_prep.add_argument("--source", metavar="PATH", help="Local bobp checkout dir (default: repo root).")
    p_prep.add_argument("--rev", metavar="REF", help="Git ref to export via git archive (mutually exclusive with --source).")
    p_prep.add_argument("--label", metavar="NAME", help="Optional label stored in eval_meta.json.")
    p_prep.add_argument("--prompt", metavar="TEXT", help="Optional custom prompt text saved to eval_logs/prompt.txt.")
    p_prep.add_argument("--prompt-file", metavar="PATH", help="Optional file containing custom prompt text.")

    p_run = sub.add_parser(
        "run",
        help="Run a headless CLI harness (claude, codex, gemini) or --cmd JSON argv inside a workspace.",
        epilog=EXIT_CODES_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p_run.add_argument("--workspace", required=True, metavar="PATH", help="Prepared workspace path.")
    p_run.add_argument("--harness", choices=workspace.HARNESSES, help="CLI harness binary to run.")
    p_run.add_argument("--cmd", metavar="JSON_ARGV", help="JSON array argv override for offline stubs (shell=False).")
    p_run.add_argument("--prompt", metavar="TEXT", help="Override prompt text (sent via stdin).")
    p_run.add_argument("--prompt-file", metavar="PATH", help="Override prompt file (sent via stdin).")
    p_run.add_argument("--model", metavar="NAME", help="Optional model name passed to the harness.")
    p_run.add_argument(
        "--permission-mode",
        choices=workspace.CLAUDE_PERMISSION_MODES,
        help=f"Claude permission mode (default: {workspace.DEFAULT_CLAUDE_PERMISSION_MODE}).",
    )
    p_run.add_argument(
        "--sandbox",
        choices=workspace.CODEX_SANDBOX_MODES,
        help=f"Codex sandbox mode (default: {workspace.DEFAULT_CODEX_SANDBOX_MODE}).",
    )
    p_run.add_argument(
        "--approval-mode",
        choices=workspace.GEMINI_APPROVAL_MODES,
        help=f"Gemini approval mode (default: {workspace.DEFAULT_GEMINI_APPROVAL_MODE}).",
    )
    p_run.add_argument(
        "--timeout",
        type=float,
        default=workspace.DEFAULT_TIMEOUT_SECONDS,
        help=f"Harness timeout seconds (default: {workspace.DEFAULT_TIMEOUT_SECONDS:g}).",
    )
    p_run.add_argument("--dry-run", action="store_true", help="Print resolved argv and cwd without executing.")

    p_score = sub.add_parser(
        "score",
        help="Score workspace solution.py and on-disk protocol artifacts into eval_logs/score.json.",
        epilog=EXIT_CODES_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p_score.add_argument("--workspace", required=True, metavar="PATH", help="Workspace path to score.")
    p_score.add_argument("--solution", default="solution.py", metavar="PATH", help="Solution path (default: solution.py).")
    p_score.add_argument(
        "--timeout",
        type=float,
        default=checks.DEFAULT_TIMEOUT_SECONDS,
        help=f"Candidate timeout seconds (default: {checks.DEFAULT_TIMEOUT_SECONDS:g}).",
    )

    p_rep = sub.add_parser(
        "report",
        help="Aggregate score.json files under --dir into a table and optional JSON report.",
        epilog=EXIT_CODES_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p_rep.add_argument("--dir", required=True, metavar="DIR", help="Workspace or parent dir containing score.json files.")
    p_rep.add_argument("--json-out", metavar="FILE", help="Optional path to write JSON report.")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    parser = _build_parser()
    try:
        args = parser.parse_args(raw_argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2

    if not args.command:
        parser.print_help()
        return 2

    if args.command == "setup":
        print(workspace.format_setup_report(workspace.probe_tools()))
        return 0

    repo_root = find_project_root_or_none() or Path.cwd()
    build_root = _default_build_root()

    try:
        if args.command == "prepare":
            if args.source and args.rev:
                print("bobp eval prepare: --source and --rev are mutually exclusive.", file=sys.stderr)
                return 2
            prompt_text = _read_prompt_option(args.prompt, args.prompt_file)
            target_dir = Path(args.dir) if args.dir else build_root / "eval" / _run_id()
            meta = workspace.prepare_workspace(
                target_dir=target_dir,
                source=Path(args.source) if args.source else None,
                rev=args.rev,
                repo_root=repo_root,
                label=args.label,
                prompt=prompt_text,
            )
            print(f"Prepared workspace: {printable(str(target_dir), limit=512)}")
            print(f"  run_id:    {meta['run_id']}")
            print(f"  source:    {meta['source_kind']} ({meta['source']})")
            print(f"  installer: {meta['installer']}")
            if meta.get("bobp_version"):
                print(f"  bobp:      {meta['bobp_version']}")
            if meta.get("resolved_sha"):
                print(f"  sha:       {meta['resolved_sha'][:12]}")
            return 0

        if args.command == "run":
            if bool(args.harness) == bool(args.cmd):
                print("bobp eval run: specify exactly one of --harness or --cmd.", file=sys.stderr)
                return 2
            prompt_text = _read_prompt_option(args.prompt, args.prompt_file)
            cmd_argv = workspace.parse_cmd_argv(args.cmd) if args.cmd else None
            result = workspace.run_harness(
                workspace=Path(args.workspace),
                harness=args.harness,
                cmd=cmd_argv,
                prompt=prompt_text,
                model=args.model,
                permission_mode=args.permission_mode,
                sandbox=args.sandbox,
                approval_mode=args.approval_mode,
                timeout=args.timeout,
                dry_run=bool(args.dry_run),
            )
            if args.dry_run:
                print(f"dry-run harness: {result['harness']}")
                print(f"cwd: {printable(result['cwd'], limit=512)}")
                print(f"argv: {result['argv']!r}")
                print(f"prompt: stdin ({result['prompt_bytes']} bytes, sha256={result['prompt_sha256'][:12]})")
                return 0
            print(
                f"Run complete: harness={result['harness']} exit={result['exit_code']} "
                f"timed_out={result['timed_out']} elapsed={result['elapsed_seconds']:.2f}s"
            )
            if result["timed_out"] or result["exit_code"] != 0:
                return 1
            return 0

        if args.command == "score":
            score = report.score_workspace(
                workspace=Path(args.workspace),
                solution=args.solution,
                timeout=args.timeout,
            )
            print(
                f"Scored workspace: run={score['run_id']} correctness={score['correctness']} "
                f"quality={'N/A' if score['quality'] is None else score['quality']} "
                f"chat={'N/A' if score['chat_messages'] is None else score['chat_messages']} "
                f"tasks={'N/A' if score['task_count'] is None else score['task_count']}"
            )
            return 0

        if args.command == "report":
            data = report.read_eval_report(Path(args.dir))
            if args.json_out:
                report.write_json_report(data, Path(args.json_out))
            print(report.format_table(data))
            if args.json_out:
                print(f"Wrote JSON report: {printable(args.json_out, limit=512)}")
            return 0

    except checks.EvalError as exc:
        print(f"bobp eval: {printable(str(exc), limit=2000)}", file=sys.stderr)
        return exc.exit_code
    except ValueError as exc:
        print(f"bobp eval: {printable(str(exc), limit=500)}", file=sys.stderr)
        return 2
    except report.ReportError as exc:
        print(f"bobp eval: {printable(str(exc), limit=500)}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"bobp eval: unexpected error ({type(exc).__name__})", file=sys.stderr)
        return 1

    return 2
