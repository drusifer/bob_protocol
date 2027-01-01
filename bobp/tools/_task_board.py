"""Task definitions and the folder board layout shared by `handoff` and `tasks`.

A board is a single-file `task.md` unless it carries a `bobp-board` fence, which
makes `task.md` an index and puts one task per file under agents/tasks/:

    agents/tasks/<sprint>/sprint.md
    agents/tasks/<sprint>/phase-<n>-<slug>/{phase.md,<ID>.md}
    agents/tasks/{adhoc,backlog}/{phase.md,<ID>.md}

The project may be a cloned repository, so every name read from it is checked
against a pattern, every directory is checked before listing, and nothing typed
on the command line is ever joined into a path.
"""
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from ._common import SafeIOError, check_dir_chain, is_junction, printable, read_regular_strict
from ._initialization import ROLES

TASK = re.compile(r'^[-*] \[[ xX]\] \*\*([^*\r\n]+):\*\*')

TASK_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,62}[A-Za-z0-9]')
FOLDER = re.compile(r'[a-z0-9][a-z0-9-]{0,63}')
PHASE = re.compile(r'phase-([0-9]+)-[a-z0-9-]+')
KIND = re.compile(r'[a-z][a-z0-9-]{0,63}')

TASKS_DIR = ('agents', 'tasks')
LOOSE_FOLDERS = ('adhoc', 'backlog')
MAX_BOARD_BYTES = 256 * 1024
MAX_ENTRIES = 500


# --- definitions and metadata -------------------------------------------------

def scan(text: str) -> "tuple[dict[str, list[str]], list[tuple[str, str | None]]]":
    """Split Markdown into task definitions and top-level fences.

    Definitions map each label to every body found for it, never matching inline
    mentions, ID prefixes or anything inside a fence. Fences are (info, body)
    pairs; the body is None when the fence is never closed.
    """
    definitions: "dict[str, list[str]]" = {}
    fences: "list[tuple[str, str | None]]" = []
    current: "str | None" = None
    body: "list[str]" = []
    fence = None
    info = ''
    fenced: "list[str]" = []

    def finish() -> None:
        if current is not None:
            definitions.setdefault(current, []).append(''.join(body))

    for line in text.splitlines(keepends=True):
        fence_match = re.match(r'^ {0,3}(`{3,}|~{3,})', line)
        if fence_match:
            token = fence_match.group(1)
            if fence is None:
                finish()
                current, body = None, []
                fence, info, fenced = token, line[fence_match.end():].strip(), []
            elif token[0] == fence[0] and len(token) >= len(fence):
                fences.append((info, ''.join(fenced)))
                fence = None
            else:
                fenced.append(line)
            continue
        if fence is not None:
            fenced.append(line)
            continue
        match = TASK.match(line)
        if match or (line.strip() and not line[0].isspace()):
            finish()
            current = match.group(1) if match else None
            body = []
        if current is not None:
            body.append(line)
    finish()
    if fence is not None:
        fences.append((info, None))
    return definitions, fences


def has_placeholder(text: str) -> bool:
    """True if `text` holds an unfinished `TODO[...]` marker, found in linear time."""
    start = text.find('TODO[')
    return start >= 0 and text.find(']', start + len('TODO[')) >= 0


def _metadata_blocks(text: str) -> "list[tuple[int, int]]":
    """Spans of the non-overlapping `(*Owner: ... *)` blocks, found in linear time."""
    spans, position = [], 0
    while (start := text.find('(*Owner:', position)) >= 0:
        close = text.find('*)', start + len('(*Owner:'))
        if close < 0:
            break
        position = close + len('*)')
        spans.append((start, position))
    return spans


def task_fields(task: dict) -> "dict[str, str]":
    """Check the description and metadata block, returning the four fields."""
    text, task_id = task['text'], task['id']
    if has_placeholder(task_id):
        raise ValueError(f'{task_id}: placeholder task ID')
    blocks = _metadata_blocks(text)
    if len(blocks) != 1:
        raise ValueError(f'{task_id}: expected exactly one Owner/Level/Trace/Verification block')
    start, end_of_block = blocks[0]
    description = TASK.sub('', text[:start], count=1).strip()
    if not description or has_placeholder(description):
        raise ValueError(f'{task_id}: missing or placeholder description')
    fields_text = text[start + 2:end_of_block - 2]
    markers = list(re.finditer(r'(?:^|\|[ \t]*)(Owner|Level|Trace|Verification):[ \t]*', fields_text))
    fields = {}
    for index, marker in enumerate(markers):
        key = marker.group(1)
        if key in fields:
            raise ValueError(f'{task_id}: duplicate {key}')
        end = markers[index + 1].start() if index + 1 < len(markers) else len(fields_text)
        fields[key] = fields_text[marker.end():end].strip()
    for key in ('Owner', 'Level', 'Trace', 'Verification'):
        if not fields.get(key) or has_placeholder(fields[key]):
            raise ValueError(f'{task_id}: missing or placeholder {key}')
    return fields


def validate_task(task: dict, persona: str) -> None:
    """Validate mechanical template fields, leaving subjective review to personas."""
    task_id = task['id']
    fields = task_fields(task)
    if fields['Owner'].lower() not in ROLES or fields['Owner'].lower() != persona:
        raise ValueError(f'{task_id}: Owner must match recipient {persona}')
    # The label must start with a non-blank, or a long run of blanks backtracks quadratically.
    if re.fullmatch(r'L[1-4](?:[ \t]+[—–-][ \t]+[^ \t\n].*)?', fields['Level']) is None:
        raise ValueError(f'{task_id}: Level must be L1-L4')


def unique_keys(pairs):
    """`object_pairs_hook` that refuses duplicate JSON keys."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate metadata key: {key}')
        result[key] = value
    return result


def load_object(text: str, label: str, version: int) -> dict:
    """Parse a fence body as a JSON object of the expected schema version."""
    try:
        data = json.loads(text, object_pairs_hook=unique_keys)
    except RecursionError as exc:
        raise ValueError(f'{label} JSON nesting is too deep') from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f'{label} is not valid JSON: {exc}') from exc
    if not isinstance(data, dict) or type(data.get('version')) is not int or data['version'] != version:
        raise ValueError(f'Invalid {label} version; expected {version}')
    return data


def check_position(task_id: str, item: dict) -> None:
    """Validate the step, output and next-gate values of one task's metadata."""
    if any(not isinstance(item[key], str) or not item[key].strip() for key in ('step', 'output')):
        raise ValueError(f'Invalid step/output for task: {task_id}')
    if item['next'] is not None and (not isinstance(item['next'], str) or not item['next'].strip()):
        raise ValueError(f'Invalid next gate for task: {task_id}')
    for key in ('step', 'output', 'next'):
        if item[key] is not None and has_placeholder(item[key]):
            raise ValueError(f'{task_id}: placeholder {key}')


def task_context(task_id: str, body: "str | None") -> dict:
    """Validate the per-task `bobp-handoff` fence of a folder board."""
    if body is None:
        raise ValueError(f'{task_id}: unterminated bobp-handoff fence')
    item = load_object(body, f'{task_id}: handoff metadata', 2)
    if not {'loop', 'step', 'output', 'next'} <= item.keys():
        raise ValueError(f'Missing metadata for task: {task_id}')
    check_position(task_id, item)
    loop, kind = item['loop'], item.get('kind')
    if loop is None:
        if item['step'] != 'standalone':
            raise ValueError(f'Standalone task needs standalone step: {task_id}')
        if kind is not None:
            raise ValueError(f'Standalone task cannot have a loop skill: {task_id}')
    else:
        if not isinstance(loop, str) or not loop.strip() or has_placeholder(loop):
            raise ValueError(f'Invalid loop for task: {task_id}')
        if not isinstance(kind, str) or KIND.fullmatch(kind) is None:
            raise ValueError(f'Invalid loop skill for task: {task_id}')
        if item['step'] == 'standalone':
            raise ValueError(f'Loop task cannot have standalone step: {task_id}')
    return {**item, 'kind': kind}


# --- folder board -------------------------------------------------------------

def board_index(board: str) -> "dict | None":
    """Return the `bobp-board` fence of an index, or None for a single-file board."""
    board = board.removeprefix('\ufeff')
    found = [(info, body) for info, body in scan(board)[1] if info.split()[:1] == ['bobp-board']]
    if not found:
        return None
    if len(found) != 1:
        raise ValueError('task.md has more than one bobp-board fence')
    info, body = found[0]
    if info != 'bobp-board' or body is None:
        raise ValueError('task.md has a malformed bobp-board fence')
    if len(board.encode('utf-8')) > MAX_BOARD_BYTES:
        raise ValueError(f'task.md exceeds the {MAX_BOARD_BYTES} byte board limit')
    data = load_object(body, 'bobp-board', 2)
    if 'sprint' not in data:
        raise ValueError('bobp-board needs a "sprint" value (a folder name or null)')
    sprint = data['sprint']
    if sprint is not None and (
        not isinstance(sprint, str) or FOLDER.fullmatch(sprint) is None or sprint in LOOSE_FOLDERS
    ):
        raise ValueError(f'Invalid sprint folder name: {printable(str(sprint))}')
    return data


@dataclass
class Folder:
    """One folder of task files; `rel` is its project-relative path."""

    rel: str
    name: str
    phase: bool
    sprint: bool
    tasks: "list[str]" = field(default_factory=list)
    has_context: bool = False


@dataclass
class Board:
    sprint: "str | None"
    sprint_file: "str | None"
    folders: "list[Folder]"
    bad_folders: "list[str]"
    stray: "list[str]"


def _entries(root: Path, parts: "tuple[str, ...]") -> "list[tuple[str, bool]]":
    """List (name, is_dir) pairs of one board directory; a link anywhere fails closed."""
    check_dir_chain(root, parts, purpose='list')
    directory = root.joinpath(*parts)
    found = []
    try:
        with os.scandir(directory) as entries:
            for entry in entries:
                if len(found) >= MAX_ENTRIES:
                    raise SafeIOError(f'{"/".join(parts)} has more than {MAX_ENTRIES} entries.')
                if entry.is_symlink() or is_junction(entry.path):
                    raise SafeIOError(
                        f'{"/".join(parts)}/{printable(entry.name)} is a symlink or junction; refusing to use it.'
                    )
                found.append((entry.name, entry.is_dir(follow_symlinks=False)))
    except FileNotFoundError:
        return []
    return sorted(found)


def _folder(root: Path, parts: "tuple[str, ...]", board: Board, *, phase: bool, sprint: bool) -> None:
    folder = Folder('/'.join(parts), parts[-1], phase, sprint)
    for name, is_dir in _entries(root, parts):
        if name.startswith('.'):
            continue
        if name == 'phase.md' and not is_dir:
            folder.has_context = True
        elif not is_dir and name.endswith('.md') and TASK_ID.fullmatch(name[:-3]):
            folder.tasks.append(name[:-3])
        else:
            board.stray.append(f'{folder.rel}/{name}')
    board.folders.append(folder)


def list_board(root: Path, sprint: "str | None") -> Board:
    """List the active sprint's phases, then adhoc/ and backlog/. Depth is fixed."""
    board = Board(sprint, None, [], [], [])
    if sprint is not None:
        parts = (*TASKS_DIR, sprint)
        check_dir_chain(root, parts, must_exist=True, purpose='list')
        phases = []
        for name, is_dir in _entries(root, parts):
            if name.startswith('.'):
                continue
            match = PHASE.fullmatch(name)
            if is_dir and match and FOLDER.fullmatch(name):
                phases.append((int(match.group(1)), name))
            elif is_dir and name == 'adhoc':
                continue  # finished ad hoc tasks staged for the sprint archive
            elif is_dir:
                board.bad_folders.append(f'{"/".join(parts)}/{name}')
            elif name == 'sprint.md':
                board.sprint_file = '/'.join((*parts, name))
            else:
                board.stray.append(f'{"/".join(parts)}/{name}')
        for _, name in sorted(phases):
            _folder(root, (*parts, name), board, phase=True, sprint=True)
    for name in LOOSE_FOLDERS:
        _folder(root, (*TASKS_DIR, name), board, phase=False, sprint=False)
    return board


def read_board_file(root: Path, rel: str) -> str:
    text = read_regular_strict(root, rel, MAX_BOARD_BYTES)
    if text is None:
        raise ValueError(f'Missing required board file: {printable(rel)}')
    return text.removeprefix('\ufeff')  # Windows editors may save a UTF-8 BOM


def stray_definitions(rel: str, text: str) -> "list[str]":
    """Problems for task definitions written outside a task file.

    Context files are copied into briefs whole, so a definition there would hand
    its recipient another task.
    """
    return [
        f'{rel}: task definition {printable(label)} belongs in its own task file'
        for label in scan(text.removeprefix('\ufeff'))[0]
    ]


def read_context_file(root: Path, rel: str) -> "dict[str, str]":
    """Read `sprint.md` or `phase.md`, refusing one that defines a task."""
    text = read_board_file(root, rel)
    problems = stray_definitions(rel, text)
    if problems:
        raise ValueError(problems[0])
    return dict(path=rel, text=text)


def parse_task(text: str, task_id: str) -> "tuple[str, list[str | None]]":
    """Return a task file's single definition and its `bobp-handoff` fence bodies."""
    definitions, fences = scan(text)
    if [label for label, bodies in definitions.items() for _ in bodies] != [task_id]:
        raise ValueError(f'{task_id}: task file must define exactly one task, named after the file')
    return definitions[task_id][0], [body for info, body in fences if info == 'bobp-handoff']


def task_title(definition: str) -> str:
    """The first line of a task's description."""
    description = TASK.sub('', definition.split('(*Owner:')[0], count=1).strip()
    return description.splitlines()[0].strip() if description else ''


def task_summaries(root: Path) -> "dict[str, tuple[bool, str, str]]":
    """Map every task ID on the board to (done, title, project-relative path); {} for a legacy or unreadable board.

    Read-only and best effort: a task file that cannot be read is left out.
    """
    try:
        index = board_index(read_board_file(root, 'task.md'))
        if index is None:
            return {}
        board = list_board(root, index['sprint'])
    except (ValueError, SafeIOError, OSError):
        return {}
    found: "dict[str, tuple[bool, str, str]]" = {}
    for folder in board.folders:
        for task_id in folder.tasks:
            try:
                definition, _ = parse_task(read_board_file(root, f'{folder.rel}/{task_id}.md'), task_id)
            except (ValueError, SafeIOError, OSError):
                continue
            found[task_id] = (definition[3] in 'xX', task_title(definition), f'{folder.rel}/{task_id}.md')
    return found


def find_task(board: Board, task_id: str) -> Folder:
    """Match a command-line ID against listed names; it is never joined into a path."""
    if TASK_ID.fullmatch(task_id) is None:
        raise ValueError(f'Invalid task ID: {task_id}')
    matches = [
        (folder, name) for folder in board.folders for name in folder.tasks
        if name.casefold() == task_id.casefold()
    ]
    if len(matches) != 1 or matches[0][1] != task_id:
        raise ValueError(f'Unknown or ambiguous task ID: {task_id}')
    return matches[0][0]


def folder_brief(root: Path, sprint: "str | None", persona: str, ids: "list[str]") -> dict:
    """Resolve, validate and collect the board files one assignment needs."""
    board = list_board(root, sprint)
    if board.bad_folders:
        raise ValueError(f'Invalid board folder name: {printable(board.bad_folders[0])}')
    tasks, sprint_context = [], None
    phases: "dict[str, dict]" = {}
    for task_id in dict.fromkeys(ids):
        folder = find_task(board, task_id)
        path = f'{folder.rel}/{task_id}.md'
        text = read_board_file(root, path)
        definition, fences = parse_task(text, task_id)
        validate_task(dict(id=task_id, text=definition), persona)
        if len(fences) != 1:
            raise ValueError(f'{task_id}: task file requires exactly one bobp-handoff fence')
        tasks.append(dict(id=task_id, path=path, text=text, context=task_context(task_id, fences[0])))
        if folder.sprint and sprint_context is None:
            if board.sprint_file is None:
                raise ValueError(f'Missing required board file: agents/tasks/{sprint}/sprint.md')
            sprint_context = read_context_file(root, board.sprint_file)
        if folder.rel not in phases and (folder.phase or folder.has_context):
            phases[folder.rel] = read_context_file(root, f'{folder.rel}/phase.md')
    return dict(tasks=tasks, sprint_context=sprint_context, phase_contexts=list(phases.values()))
