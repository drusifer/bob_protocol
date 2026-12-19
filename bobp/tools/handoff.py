"""Render read-only, self-contained persona handoffs from installed project sources."""
import argparse
import json
import re
import sys
from pathlib import Path

from jinja2 import Environment, StrictUndefined, TemplateError

from ._common import SafeIOError, find_project_root, printable
from ._initialization import ROLES, load_initialization, read_source

TASK = re.compile(r'^[-*] \[[ xX]\] \*\*([^*\r\n]+):\*\*')
PLACEHOLDER = re.compile(r'TODO\[[^\]]*\]')


def validate_task(task: dict, persona: str) -> None:
    """Validate mechanical template fields, leaving subjective review to personas."""
    text, task_id = task['text'], task['id']
    if PLACEHOLDER.search(task_id):
        raise ValueError(f'{task_id}: placeholder task ID')
    blocks = list(re.finditer(r'\(\*Owner:.*?\*\)', text, re.DOTALL))
    if len(blocks) != 1:
        raise ValueError(f'{task_id}: expected exactly one Owner/Level/Trace/Verification block')
    block = blocks[0]
    description = TASK.sub('', text[:block.start()], count=1).strip()
    if not description or PLACEHOLDER.search(description):
        raise ValueError(f'{task_id}: missing or placeholder description')
    fields_text = block.group()[2:-2]
    markers = list(re.finditer(r'(?:^|\|[ \t]*)(Owner|Level|Trace|Verification):[ \t]*', fields_text))
    fields = {}
    for index, marker in enumerate(markers):
        key = marker.group(1)
        if key in fields:
            raise ValueError(f'{task_id}: duplicate {key}')
        end = markers[index + 1].start() if index + 1 < len(markers) else len(fields_text)
        fields[key] = fields_text[marker.end():end].strip()
    for key in ('Owner', 'Level', 'Trace', 'Verification'):
        if not fields.get(key) or PLACEHOLDER.search(fields[key]):
            raise ValueError(f'{task_id}: missing or placeholder {key}')
    if fields['Owner'].lower() not in ROLES or fields['Owner'].lower() != persona:
        raise ValueError(f'{task_id}: Owner must match recipient {persona}')
    if re.fullmatch(r'L[1-4](?:[ \t]+[—–-][ \t]+.+)?', fields['Level']) is None:
        raise ValueError(f'{task_id}: Level must be L1-L4')


def loop_context(board: str, ids: list[str]) -> dict[str, dict]:
    """Validate explicit board metadata without guessing workflow stages."""
    blocks = re.findall(r'^```bobp-handoff\r?\n(.*?)^```[ \t]*\r?$', board, re.MULTILINE | re.DOTALL)
    if len(blocks) != 1:
        raise ValueError('task.md requires exactly one bobp-handoff metadata block')

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'Duplicate metadata key: {key}')
            result[key] = value
        return result

    try:
        data = json.loads(blocks[0], object_pairs_hook=unique)
    except RecursionError as exc:
        raise ValueError('Handoff metadata JSON nesting is too deep') from exc
    if not isinstance(data, dict) or type(data.get('version')) is not int or data['version'] != 1:
        raise ValueError('Invalid handoff metadata version; expected 1')
    loops, tasks = data.get('loops'), data.get('tasks')
    if not isinstance(loops, dict) or not isinstance(tasks, dict):
        raise ValueError('Handoff metadata needs loops and tasks maps')
    contexts = {}
    for task_id in ids:
        item = tasks.get(task_id)
        if not isinstance(item, dict) or not {'loop', 'step', 'output', 'next'} <= item.keys():
            raise ValueError(f'Missing metadata for task: {task_id}')
        if any(not isinstance(item[key], str) or not item[key].strip() for key in ('step', 'output')):
            raise ValueError(f'Invalid step/output for task: {task_id}')
        if item['next'] is not None and (not isinstance(item['next'], str) or not item['next'].strip()):
            raise ValueError(f'Invalid next gate for task: {task_id}')
        for field in ('step', 'output', 'next'):
            if item[field] is not None and PLACEHOLDER.search(item[field]):
                raise ValueError(f'{task_id}: placeholder {field}')
        kind = None
        if item['loop'] is None:
            if item['step'] != 'standalone':
                raise ValueError(f'Standalone task needs standalone step: {task_id}')
        else:
            if isinstance(item['loop'], str) and PLACEHOLDER.search(item['loop']):
                raise ValueError(f'{task_id}: placeholder loop')
            if not isinstance(item['loop'], str) or not isinstance(loops.get(item['loop']), dict):
                raise ValueError(f'Unknown loop for task: {task_id}')
            kind = loops[item['loop']].get('kind')
            if not isinstance(kind, str) or re.fullmatch(r'[a-z][a-z0-9-]{0,63}', kind) is None:
                raise ValueError(f'Invalid loop skill for task: {task_id}')
            if item['step'] == 'standalone':
                raise ValueError(f'Loop task cannot have standalone step: {task_id}')
        contexts[task_id] = {**item, 'kind': kind}
    return contexts




def select_tasks(board: str, ids: list[str]) -> list[dict[str, str]]:
    """Match definition labels, never inline mentions or ID prefixes."""
    lines = board.splitlines(keepends=True)
    definitions: dict[str, list[str]] = {}
    current: str | None = None
    body: list[str] = []
    fence = None

    def finish() -> None:
        if current is not None:
            definitions.setdefault(current, []).append(''.join(body))

    for line in lines:
        fence_match = re.match(r'^ {0,3}(`{3,}|~{3,})', line)
        if fence_match:
            token = fence_match.group(1)
            if fence is None:
                finish()
                current, body = None, []
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
            continue
        if fence is not None:
            continue
        match = TASK.match(line)
        if match or (line.strip() and not line[0].isspace()):
            finish()
            current = match.group(1) if match else None
            body = []
        if current is not None:
            body.append(line)
    finish()
    selected = []
    for task_id in dict.fromkeys(ids):
        matches = definitions.get(task_id, [])
        if len(matches) != 1:
            raise ValueError(f'Unknown or ambiguous task ID: {task_id}')
        selected.append(dict(id=task_id, text=matches[0]))
    return selected


def build_brief(root: Path, persona: str, ids: list[str]) -> str:
    """Assemble all sources before rendering, so failures emit no partial brief."""
    persona = persona.lower()
    if persona not in ROLES:
        raise ValueError(f'Unknown persona: {persona}')
    board = read_source(root, 'task.md')
    tasks = select_tasks(board, ids)
    for task in tasks:
        validate_task(task, persona)
    contexts = loop_context(board, ids)
    for task in tasks:
        task['context'] = contexts[task['id']]
    sources = load_initialization(root, persona)
    for kind in dict.fromkeys(context['kind'] for context in contexts.values() if context['kind']):
        path = f'.agents/skills/{kind}/SKILL.md'
        if not any(source['path'] == path for source in sources):
            sources.append(dict(path=path, text=read_source(root, path)))
    template = (Path(__file__).parents[1] / 'templates/handoff.md.j2').read_text(encoding='utf-8')
    environment = Environment(
        undefined=StrictUndefined, autoescape=False, keep_trailing_newline=True,
    )
    return environment.from_string(template).render(
        persona=persona.title(), project_root=str(root),
        task_ids=[task['id'] for task in tasks], tasks=tasks, sources=sources,
    )




def main() -> None:
    parser = argparse.ArgumentParser(
        prog='bobp handoff',
        description=__doc__,
        epilog='Exit codes: 0 Success; 1 Missing/invalid project source; 2 Invalid usage.',
    )
    parser.add_argument('persona', help='Persona name (case insensitive)')
    parser.add_argument('task_ids', nargs='+', help='Exact task IDs; quote IDs containing spaces')
    args = parser.parse_args()
    try:
        brief = build_brief(find_project_root(), args.persona, args.task_ids)
    except (ValueError, OSError, SafeIOError, TemplateError) as exc:
        print(f'bobp handoff: {printable(str(exc))}', file=sys.stderr)
        raise SystemExit(1) from exc
    print(brief, end='' if brief.endswith('\n') else '\n')


if __name__ == '__main__':
    main()
