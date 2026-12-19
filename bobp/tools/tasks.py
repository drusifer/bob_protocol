"""Print a folder task board from its task files (read-only)."""
import argparse
import sys
from pathlib import Path

from ._common import SafeIOError, find_project_root, printable
from ._initialization import read_source
from ._task_board import (
    TASK, board_index, list_board, parse_task, read_board_file, stray_definitions,
    task_context, task_fields, validate_task,
)


def _title(definition: str) -> str:
    """The first line of a task's description."""
    description = TASK.sub('', definition.split('(*Owner:')[0], count=1).strip()
    return description.splitlines()[0].strip() if description else ''


def _row(root: Path, rel: str, task_id: str, backlog: bool) -> "tuple[str, list[str]]":
    """One board line plus the problems found in that task file."""
    try:
        definition, fences = parse_task(read_board_file(root, rel), task_id)
    except (ValueError, SafeIOError) as exc:
        return f'  [?] {task_id}', [f'{rel}: {exc}']
    problems = []
    owner = '?'
    try:
        task = dict(id=task_id, text=definition)
        owner = task_fields(task)['Owner']
        validate_task(task, owner.lower())
    except ValueError as exc:
        problems.append(f'{rel}: {exc}')
    if len(fences) > 1 or (not fences and not backlog):
        problems.append(f'{rel}: {task_id}: task file requires exactly one bobp-handoff fence')
    elif fences:
        try:
            task_context(task_id, fences[0])
        except ValueError as exc:
            problems.append(f'{rel}: {exc}')
    return f'  [{definition[3]}] {task_id}  {owner}  {_title(definition)}', problems


def _context_problems(root: Path, rel: str) -> "list[str]":
    try:
        return stray_definitions(rel, read_board_file(root, rel))
    except (ValueError, SafeIOError) as exc:
        return [f'{rel}: {exc}']


def build_report(root: Path) -> "tuple[list[str], list[str]]":
    """Return the printable board and every problem found in it."""
    text = read_source(root, 'task.md')
    index = board_index(text)
    if index is None:
        raise ValueError('task.md is a single-file board (no bobp-board fence); read it directly')
    board = list_board(root, index['sprint'])
    lines = [f'Sprint: {board.sprint or "none"}']
    problems = stray_definitions('task.md', text)
    problems += [f'{path}: invalid folder name' for path in board.bad_folders]
    problems += [f'{path}: not a task or context file' for path in board.stray]
    if board.sprint_file is not None:
        problems += _context_problems(root, board.sprint_file)
    elif board.sprint is not None:
        problems.append(f'agents/tasks/{board.sprint}/sprint.md: missing')
    seen: "dict[str, str]" = {}
    for folder in board.folders:
        if folder.phase and not folder.has_context:
            problems.append(f'{folder.rel}/phase.md: missing')
        if folder.has_context:
            problems += _context_problems(root, f'{folder.rel}/phase.md')
        if not folder.tasks and not folder.phase:
            continue
        lines.append(folder.rel.removeprefix('agents/tasks/'))
        for task_id in folder.tasks:
            rel = f'{folder.rel}/{task_id}.md'
            first = seen.setdefault(task_id.casefold(), rel)
            if first != rel:
                problems.append(f'{rel}: duplicate task ID (also {first})')
            line, found = _row(root, rel, task_id, folder.name == 'backlog')
            lines.append(line)
            problems += found
    return lines, problems


def main() -> None:
    parser = argparse.ArgumentParser(
        prog='bobp tasks',
        description=__doc__,
        epilog='Exit codes: 0 Success; 1 Malformed, duplicate or unreadable board; 2 Invalid usage.',
    )
    parser.parse_args()
    try:
        lines, problems = build_report(find_project_root())
    except (ValueError, OSError, SafeIOError) as exc:
        print(f'bobp tasks: {printable(str(exc))}', file=sys.stderr)
        raise SystemExit(1) from exc
    for line in lines:
        print(printable(line))
    for problem in problems:
        print(f'bobp tasks: {printable(problem, 400)}', file=sys.stderr)
    if problems:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
