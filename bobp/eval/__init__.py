"""`bobp eval` CLI — real `build/eval/` workspaces and subscription CLI harnesses.

Subcommands: `setup`, `prepare`, `run`, `score`, `report`.
Composition root uniting `scenarios`, `workspace`, `orchestrator`, `audit`,
`scoring`, `checks`, and `report` with zero optional dependencies.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from bobp.eval import checks, orchestrator, report, scenarios, workspace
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


def _discover_repeat_workspaces(parent_dir: Path, limit: int) -> list[Path]:
    checks.validate_path_chain(parent_dir, must_exist=True, purpose="read repeat campaign dir")
    if not parent_dir.is_dir():
        raise checks.EvalError(f"Campaign dir is not a directory: {printable(str(parent_dir))}", exit_code=2)
    workspaces: list[Path] = []
    for entry in sorted(parent_dir.iterdir(), key=lambda p: p.name):
        if os.path.islink(entry) or os.path.isjunction(entry) or not entry.is_dir():
            continue
        meta = entry / workspace.EVAL_LOGS_DIR / workspace.EVAL_META_FILE
        if meta.is_file() and not os.path.islink(meta):
            workspaces.append(entry)
    if not workspaces:
        raise checks.EvalError(
            f"No prepared repeat workspaces found under {printable(str(parent_dir))}.",
            exit_code=1,
        )
    if len(workspaces) < limit:
        raise checks.EvalError(
            f"--repeat {limit} requested, but only {len(workspaces)} prepared workspaces found in "
            f"{printable(str(parent_dir))}.",
            exit_code=2,
        )
    return workspaces[:limit]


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
        help="Check availability of claude, codex, gemini, uv, uvx, git, make, and gitleaks (read-only).",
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
    p_prep.add_argument(
        "--scenario",
        choices=scenarios.SCENARIOS,
        default=scenarios.DEFAULT_SCENARIO,
        help=f"Evaluation scenario (default: {scenarios.DEFAULT_SCENARIO}).",
    )
    p_prep.add_argument("--control", action="store_true", help="Provision zero-bobp A/B control workspace.")
    p_prep.add_argument("--rules", metavar="PATH", help="Optional rule-table JSON file.")
    p_prep.add_argument("--campaign", metavar="NAME", help="Optional campaign name for grouping repeats.")
    p_prep.add_argument("--repeat-index", type=int, default=0, help="Repeat index metadata (default: 0).")
    p_prep.add_argument("--suite-dir", metavar="PATH", help="Explicit hidden-suite directory (OQ-6 Option B).")
    p_prep.add_argument("--prompt", metavar="TEXT", help="Optional custom prompt text saved to eval_logs/prompt.txt.")
    p_prep.add_argument("--prompt-file", metavar="PATH", help="Optional file containing custom prompt text.")

    p_run = sub.add_parser(
        "run",
        help="Run a headless CLI harness (claude, codex, gemini) or --cmd JSON argv inside a workspace.",
        epilog=EXIT_CODES_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p_run.add_argument("--workspace", metavar="PATH", help="Prepared workspace path (mutually exclusive with --dir).")
    p_run.add_argument("--dir", metavar="PATH", help="Campaign parent dir holding prepared repeat workspaces (for --repeat > 1).")
    p_run.add_argument("--harness", choices=workspace.HARNESSES, help="CLI harness binary to run.")
    p_run.add_argument("--cmd", metavar="JSON_ARGV", help="JSON array argv override for offline stubs (shell=False).")
    p_run.add_argument("--prompt", metavar="TEXT", help="Override prompt text (sent via stdin).")
    p_run.add_argument("--prompt-file", metavar="PATH", help="Override prompt file (sent via stdin).")
    p_run.add_argument("--model", metavar="NAME", help="Optional model name passed to the harness.")
    p_run.add_argument("--rules", metavar="PATH", help="Optional declarative rule-table JSON for multi-turn orchestration.")
    p_run.add_argument("--max-turns", type=int, default=None, help="Override rule-table max_turns.")
    p_run.add_argument("--turn-timeout", type=float, default=None, help="Override per-turn timeout seconds.")
    p_run.add_argument("--session-timeout", type=float, default=None, help="Override session timeout seconds.")
    p_run.add_argument("--repeat", type=int, default=1, help="Number of prepared workspaces under --dir to run (default: 1).")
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
        help="Score workspace artifacts and transcripts into eval_logs/score.json (schema_version: 2).",
        epilog=EXIT_CODES_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p_score.add_argument("--workspace", required=True, metavar="PATH", help="Workspace path to score.")
    p_score.add_argument("--solution", default="solution.py", metavar="PATH", help="Solution path (default: solution.py).")
    p_score.add_argument("--transcript-dir", metavar="PATH", help="Explicit directory containing JSONL session transcripts.")
    p_score.add_argument("--tes-file", metavar="PATH", help="Optional manual Smith TES JSON file.")
    p_score.add_argument("--suite-dir", metavar="PATH", help="Explicit hidden-suite directory (OQ-6 Option B).")
    p_score.add_argument("--skip-linters", action="store_true", help="Skip uvx linters (records status=unavailable, skip_linters=true).")
    p_score.add_argument("--offline", action="store_true", help="Pass --offline to uvx linter invocations.")
    p_score.add_argument(
        "--timeout",
        type=float,
        default=checks.DEFAULT_TIMEOUT_SECONDS,
        help=f"Candidate/tool timeout seconds (default: {checks.DEFAULT_TIMEOUT_SECONDS:g}).",
    )

    p_rep = sub.add_parser(
        "report",
        help="Aggregate score.json (schema_version: 2) files under --dir into a table and optional JSON report.",
        epilog=EXIT_CODES_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p_rep.add_argument("--dir", required=True, metavar="DIR", help="Workspace or parent dir containing score.json files.")
    p_rep.add_argument("--json-out", metavar="FILE", help="Optional path to write JSON report.")

    return parser


def _execute_single_run(args: argparse.Namespace, ws: Path, *, prompt_text: str | None, cmd_argv: list[str] | None) -> int:
    if args.rules and not args.dry_run:
        eval_meta = workspace.load_eval_meta(ws, required=True)
        assert eval_meta is not None
        table = orchestrator.load_rule_table(
            Path(args.rules),
            max_turns_override=args.max_turns,
            turn_timeout_override=args.turn_timeout,
            session_timeout_override=args.session_timeout,
        )
        transport = workspace.create_transport(
            workspace=ws,
            harness=args.harness,
            cmd=cmd_argv,
            model=args.model,
            permission_mode=args.permission_mode,
            sandbox=args.sandbox,
            approval_mode=args.approval_mode,
        )
        act1_prompt = prompt_text
        if act1_prompt is None:
            raw_p = read_regular_strict(
                ws,
                f"{workspace.EVAL_LOGS_DIR}/{workspace.PROMPT_FILE}",
                workspace.MAX_PROMPT_BYTES,
                error_cls=SafeIOError,
            )
            act1_prompt = raw_p or ""
        act2_prompt = read_regular_strict(
            ws,
            f"{workspace.EVAL_LOGS_DIR}/prompt_act2.txt",
            workspace.MAX_PROMPT_BYTES,
            error_cls=SafeIOError,
        )
        run_meta = orchestrator.run_session(
            workspace=ws,
            transport=transport,
            rule_table=table,
            act1_prompt=act1_prompt,
            act2_prompt=act2_prompt,
            run_id=str(eval_meta.get("run_id") or ws.name),
        )
        print(
            f"Run complete: harness={run_meta['harness']} status={run_meta['status']} "
            f"stop_reason={run_meta['stop_reason']} elapsed={run_meta['elapsed_seconds']:.2f}s"
        )
        return 0 if run_meta["status"] == "completed" else 1

    result = workspace.run_harness(
        workspace=ws,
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
        safe_argv = [printable(str(a), limit=512) for a in result["argv"]]
        print(f"dry-run harness: {printable(str(result['harness']), limit=64)}")
        print(f"cwd: {printable(result['cwd'], limit=512)}")
        print(f"argv: {safe_argv!r}")
        print(f"prompt: stdin ({result['prompt_bytes']} bytes, sha256={result['prompt_sha256'][:12]})")
        if args.rules:
            table = orchestrator.load_rule_table(
                Path(args.rules),
                max_turns_override=args.max_turns,
                turn_timeout_override=args.turn_timeout,
                session_timeout_override=args.session_timeout,
            )
            print(
                f"rules: {printable(table.name, limit=64)} count={len(table.rules)} "
                f"max_turns={table.max_turns} turn_timeout={table.turn_timeout_seconds:g}s "
                f"session_timeout={table.session_timeout_seconds:g}s "
                f"default={table.default_action} sha256={table.sha256[:12]}"
            )
        return 0
    print(
        f"Run complete: harness={result['harness']} exit={result['exit_code']} "
        f"timed_out={result['timed_out']} elapsed={result['elapsed_seconds']:.2f}s"
    )
    if result["timed_out"] or result["exit_code"] != 0:
        return 1
    return 0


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
                scenario=args.scenario,
                control=bool(args.control),
                rules_path=Path(args.rules) if args.rules else None,
                campaign=args.campaign,
                repeat_index=args.repeat_index,
                suite_dir=Path(args.suite_dir) if args.suite_dir else None,
            )
            print(f"Prepared workspace: {printable(str(target_dir), limit=512)}")
            print(f"  run_id:    {meta['run_id']}")
            print(f"  scenario:  {meta.get('scenario', 'interval-merge')} ({meta.get('run_mode', 'bob')})")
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
            if args.repeat is None or args.repeat <= 0:
                print("bobp eval run: --repeat must be a positive integer.", file=sys.stderr)
                return 2
            if args.workspace and args.dir:
                print("bobp eval run: --workspace and --dir are mutually exclusive.", file=sys.stderr)
                return 2
            if args.repeat > 1 and args.workspace:
                print(
                    "bobp eval run: --repeat > 1 cannot be used with --workspace; "
                    "pass --dir <campaign-dir> containing separate prepared workspaces.",
                    file=sys.stderr,
                )
                return 2
            if not args.workspace and not args.dir:
                print("bobp eval run: specify --workspace PATH (or --dir PATH with --repeat N).", file=sys.stderr)
                return 2

            prompt_text = _read_prompt_option(args.prompt, args.prompt_file)
            cmd_argv = workspace.parse_cmd_argv(args.cmd) if args.cmd else None

            if args.dir:
                targets = _discover_repeat_workspaces(Path(args.dir), args.repeat)
                any_failed = False
                for idx, ws in enumerate(targets, 1):
                    rc = _execute_single_run(args, ws, prompt_text=prompt_text, cmd_argv=cmd_argv)
                    if rc != 0:
                        any_failed = True
                        print(f"bobp eval run: repeat {idx}/{len(targets)} failed in {printable(ws.name)}; retaining logs.", file=sys.stderr)
                return 1 if any_failed else 0

            return _execute_single_run(args, Path(args.workspace), prompt_text=prompt_text, cmd_argv=cmd_argv)

        if args.command == "score":
            score = report.score_workspace(
                workspace=Path(args.workspace),
                solution=args.solution,
                timeout=args.timeout,
                transcript_dir=Path(args.transcript_dir) if args.transcript_dir else None,
                tes_file=Path(args.tes_file) if args.tes_file else None,
                suite_dir=Path(args.suite_dir) if args.suite_dir else None,
                repo_root=repo_root,
                skip_linters=bool(args.skip_linters),
                offline=bool(args.offline),
            )
            elig = score.get("eligibility") or {}
            what_el = "ELIGIBLE" if (elig.get("what") or {}).get("eligible") else "INELIGIBLE"
            how_el = str((elig.get("how") or {}).get("status") or "N/A")
            print(
                f"Scored workspace: run={score['run_id']} schema=v{score['schema_version']} "
                f"correctness={score['correctness']} "
                f"quality={'N/A' if score['quality'] is None else score['quality']} "
                f"what={what_el} how={how_el}"
            )
            for hint in score.get("hints") or []:
                print(f"  hint: {printable(str(hint), limit=240)}")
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
