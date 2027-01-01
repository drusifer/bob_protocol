"""Folder task boards: resolution, `handoff`, `tasks`, templates and hostile trees."""
import io
import json
import re
import time
from contextlib import redirect_stdout
from pathlib import Path

import pytest

import bobp
from bobp import cli
from bobp.tools import _bob_manage, _task_board, handoff
from bobp.tools._common import replace_with_retry

SPRINT = 'agents/tasks/sprint-9'
CORE = f'{SPRINT}/phase-1-core'
BACKLOG = 'agents/tasks/backlog'
BOARD_TEMPLATES = (
    '_template_task.md', '_template_sprint.md', '_template_phase.md', '_template_task_item.md',
)
SOURCES = (
    'AGENTS.md', '.agents/skills/bob-init/SKILL.md', '.agents/skills/bob-protocol/SKILL.md',
    'agents/PROJECT.md', 'agents/CHAT.md', 'agents/neo/state.md', '.claude/agents/neo.md',
    '.agents/skills/swe/SKILL.md', '.agents/skills/impl/SKILL.md',
)


def write(root: Path, rel: str, text: str) -> Path:
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding='utf-8', newline='\n')
    return target


def index(sprint='sprint-9') -> str:
    return '# Board\n\n```bobp-board\n' + json.dumps(dict(version=2, sprint=sprint)) + '\n```\n'


def task(task_id, *, owner='Neo', mark=' ', fence=True, loop=None, note='') -> str:
    text = (
        f'- [{mark}] **{task_id}:** Build {task_id} {note}\n'
        f'  (*Owner: {owner} | Level: L2 | Trace: STORY | Verification: run {task_id}*)\n'
    )
    if fence:
        item = dict(version=2, loop=loop, step='1 - impl' if loop else 'standalone', output='code', next=None)
        if loop:
            item['kind'] = 'impl'
        text += '\n```bobp-handoff\n' + json.dumps(item) + '\n```\n'
    return text


@pytest.fixture
def project(tmp_path, monkeypatch):
    for rel in SOURCES:
        write(tmp_path, rel, f'SOURCE {rel}\n')
    write(tmp_path, 'task.md', index())
    write(tmp_path, f'{SPRINT}/sprint.md', 'SPRINT GOAL\n')
    write(tmp_path, f'{CORE}/phase.md', 'CORE PHASE\n')
    write(tmp_path, f'{CORE}/S9-1.1.md', task('S9-1.1', loop='phase-1', note='MINE') + '\n## Result\nfull file\n')
    write(tmp_path, f'{CORE}/S9-1.2.md', task('S9-1.2', note='SECOND'))
    write(tmp_path, f'{SPRINT}/phase-2-next/phase.md', 'NEXT PHASE\n')
    write(tmp_path, f'{SPRINT}/phase-2-next/S9-2.1.md', task('S9-2.1', owner='Trin', note='NOTMINE'))
    write(tmp_path, f'{BACKLOG}/LATER-1.md', task('LATER-1', fence=False, note='SOMEDAY'))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('BOBP_NO_VERSION_CHECK', '1')
    return tmp_path


def brief(root, *ids):
    return handoff.build_brief(root, 'neo', list(ids))


def run_cli(args, capsys, code=0):
    if code:
        with pytest.raises(SystemExit) as error:
            cli.main(args)
        assert error.value.code == code
    else:
        assert cli.main(args) == 0
    return capsys.readouterr()


def fails(root, capsys, task_id, message):
    captured = run_cli(['handoff', 'neo', task_id], capsys, 1)
    assert captured.out == ''
    assert re.search(message, captured.err), captured.err
    assert 'Traceback' not in captured.err


def test_brief_holds_only_assigned_files_and_their_context(project):
    output = brief(project, 'S9-1.1')
    for expected in ('SPRINT GOAL', 'CORE PHASE', 'MINE', '## Result\nfull file', 'SOURCE .agents/skills/impl/SKILL.md',
                     '## Sprint context', '## Phase context', '## Assigned tasks',
                     f'Task file: {CORE}/S9-1.1.md', 'do not open the task.md index or other task files',
                     'Active loop: phase-1 (impl)'):
        assert expected in output
    for absent in ('SECOND', 'NOTMINE', 'NEXT PHASE', 'SOMEDAY', 'S9-1.2', 'LATER-1', 'bobp-board',
                   'Selected task definitions'):
        assert absent not in output


def test_task_summaries_give_done_flag_and_first_line(project):
    write(project, f'{CORE}/S9-1.1.md', task('S9-1.1', mark='x', note='MINE') + '\n## Result\nfull file\n')
    found = _task_board.task_summaries(project)
    assert found['S9-1.1'] == (True, 'Build S9-1.1 MINE', f'{CORE}/S9-1.1.md')
    assert found['S9-1.2'] == (False, 'Build S9-1.2 SECOND', f'{CORE}/S9-1.2.md')
    assert 'LATER-1' in found and 'S9-2.1' in found


def test_task_summaries_of_a_legacy_board_is_empty(tmp_path):
    write(tmp_path, 'task.md', '- [ ] **T-1:** legacy\n')
    assert _task_board.task_summaries(tmp_path) == {}
    assert _task_board.task_summaries(tmp_path / 'missing') == {}


def test_shared_context_appears_once(project):
    output = brief(project, 'S9-1.1', 'S9-1.2', 'S9-1.1')
    assert output.count('CORE PHASE') == 1
    assert output.count('SPRINT GOAL') == 1
    assert output.count('### S9-1.1') == 1
    assert 'SECOND' in output


def test_backlog_and_adhoc_tasks_between_sprints(project):
    write(project, 'task.md', index(None))
    write(project, 'agents/tasks/adhoc/FIX-1.md', task('FIX-1', note='ADHOC'))
    output = brief(project, 'FIX-1')
    assert 'ADHOC' in output and '## Sprint context' not in output and '## Phase context' not in output
    write(project, f'{BACKLOG}/phase.md', 'BACKLOG RULES\n')
    assert 'BACKLOG RULES' not in brief(project, 'FIX-1')
    write(project, f'{BACKLOG}/LATER-2.md', task('LATER-2'))
    assert 'BACKLOG RULES' in brief(project, 'LATER-2')
    with pytest.raises(ValueError, match='Unknown or ambiguous'):
        brief(project, 'S9-1.1')  # inactive sprint folders are never searched


@pytest.mark.parametrize('task_id,message', [
    ('MISSING-1', 'Unknown or ambiguous'),
    ('s9-1.1', 'Unknown or ambiguous'),
    ('phase', 'Unknown or ambiguous'),
    ('../../../AGENTS', 'Invalid task ID'),
    ('..\\sprint', 'Invalid task ID'),
    ('phase-1-core/S9-1.1', 'Invalid task ID'),
    ('S9 1.1', 'Invalid task ID'),
    ('x', 'Invalid task ID'),
    ('LATER-1', 'exactly one bobp-handoff fence'),
    ('S9-2.1', 'Owner must match'),
])
def test_bad_assignments_leave_stdout_empty(project, capsys, task_id, message):
    fails(project, capsys, task_id, message)


@pytest.mark.parametrize('other', ['S9-1.1', 's9-1.1'])
def test_duplicate_and_case_colliding_ids(project, capsys, other):
    write(project, f'{BACKLOG}/{other}.md', task(other))
    fails(project, capsys, 'S9-1.1', 'Unknown or ambiguous')
    captured = run_cli(['tasks'], capsys, 1)
    assert 'duplicate task ID' in captured.err


@pytest.mark.parametrize('content,message', [
    (task('OTHER-1'), 'named after the file'),
    (task('S9-1.1') + '\n' + task('S9-1.2', fence=False), 'named after the file'),
    ('no definition\n', 'named after the file'),
    (task('S9-1.1') + '\n```bobp-handoff\n{}\n```\n', 'exactly one bobp-handoff'),
    (task('S9-1.1', fence=False) + '\n```bobp-handoff\n{}\n', 'unterminated'),
    (task('S9-1.1', fence=False) + '\n```bobp-handoff\nnot json\n```\n', 'not valid JSON'),
    (task('S9-1.1', fence=False) + '\n```bobp-handoff\n{"version":1}\n```\n', 'expected 2'),
    (task('S9-1.1', fence=False)
     + '\n```bobp-handoff\n{"version":2,"loop":"l","kind":"../x","step":"1","output":"o","next":null}\n```\n',
     'Invalid loop skill'),
    (task('S9-1.1', fence=False)
     + '\n```bobp-handoff\n{"version":2,"loop":null,"kind":"impl","step":"standalone","output":"o","next":null}\n```\n',
     'cannot have a loop skill'),
])
def test_malformed_task_files(project, capsys, content, message):
    write(project, f'{CORE}/S9-1.1.md', content)
    fails(project, capsys, 'S9-1.1', message)


@pytest.mark.parametrize('board,message', [
    (index() + index(), 'more than one'),
    ('```bobp-board\n{"version": 2, "sprint": null}\n', 'malformed'),
    ('```bobp-board extra\n{}\n```\n', 'malformed'),
    ('```bobp-board\nnope\n```\n', 'not valid JSON'),
    ('```bobp-board\n{"version": 1, "sprint": null}\n```\n', 'expected 2'),
    ('```bobp-board\n{"version": 2}\n```\n', 'needs a "sprint"'),
    ('```bobp-board\n{"version": 2, "sprint": null, "sprint": null}\n```\n', 'Duplicate metadata key'),
    (index('../sprint-9'), 'Invalid sprint folder'),
    (index('..'), 'Invalid sprint folder'),
    (index('backlog'), 'Invalid sprint folder'),
    (index(7), 'Invalid sprint folder'),
    (index('sprint-8'), 'does not exist'),
    (index() + 'x' * _task_board.MAX_BOARD_BYTES, 'byte board limit'),
])
def test_bad_board_index(project, capsys, board, message):
    write(project, 'task.md', board)
    fails(project, capsys, 'S9-1.1', message)
    assert run_cli(['tasks'], capsys, 1).out == ''


def test_quoted_board_fence_leaves_a_legacy_board_legacy():
    assert _task_board.board_index('````md\n' + index() + '````\n') is None


@pytest.mark.parametrize('rel,message', [
    (f'{SPRINT}/sprint.md', 'sprint.md'), (f'{CORE}/phase.md', 'phase.md'),
])
def test_missing_context_file(project, capsys, rel, message):
    (project / rel).unlink()
    fails(project, capsys, 'S9-1.1', 'Missing required board file.*' + message)
    assert 'missing' in run_cli(['tasks'], capsys, 1).err


def test_board_limits_and_folder_names(project, capsys, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(_task_board, 'MAX_ENTRIES', 1)
        fails(project, capsys, 'S9-1.1', 'more than 1 entries')
    write(project, f'{CORE}/S9-1.1.md', task('S9-1.1') + 'x' * _task_board.MAX_BOARD_BYTES)
    fails(project, capsys, 'S9-1.1', 'byte safety limit')
    (project / SPRINT / 'Phase-3').mkdir()
    fails(project, capsys, 'S9-1.2', 'Invalid board folder name')
    assert 'invalid folder name' in run_cli(['tasks'], capsys, 1).err


def _symlink(target: Path, link: Path) -> None:
    try:
        link.symlink_to(target, target_is_directory=target.is_dir())
    except (OSError, NotImplementedError):
        pytest.skip('symlinks are not available')


@pytest.mark.parametrize('link,source', [
    (f'{CORE}/LINK-1.md', f'{CORE}/S9-1.2.md'),
    (f'{CORE}/phase-context-link', 'agents'),
    (f'{SPRINT}/phase-3-link', CORE),
    ('agents/tasks/adhoc', BACKLOG),
    (f'{SPRINT}/sprint.md', 'AGENTS.md'),
])
def test_symlinked_entries_fail_closed(project, capsys, link, source):
    target = project / link
    target.unlink(missing_ok=True)
    _symlink(project / source, target)
    fails(project, capsys, 'S9-1.1', 'symlink')
    assert run_cli(['tasks'], capsys, 1).out == ''


@pytest.mark.parametrize('rel', ['agents/tasks', SPRINT, CORE, f'{SPRINT}/phase-3-link'])
def test_junctioned_folders_fail_closed(project, capsys, rel):
    winapi = pytest.importorskip('_winapi')
    link = project / rel
    real = project / 'elsewhere'
    if link.exists():
        replace_with_retry(link, real)
    else:
        real.mkdir()
    winapi.CreateJunction(str(real), str(link))
    fails(project, capsys, 'S9-1.1', 'junction')


def _definition(description='act', level='L1'):
    return dict(id='A', text=f'- [ ] **A:** {description} (*Owner: Neo | Level: {level} | Trace: x | Verification: y*)')


def _bounded(call):
    """Run `call`; input near the 256 KiB file cap must be handled in linear time."""
    started = time.perf_counter()
    try:
        call()
    finally:
        assert time.perf_counter() - started < 2


def test_unclosed_placeholders_are_checked_in_linear_time():
    _bounded(lambda: _task_board.validate_task(_definition('TODO[' * 50_000), 'neo'))


def test_unclosed_metadata_blocks_are_checked_in_linear_time():
    task_text = dict(id='A', text='- [ ] **A:** act ' + '(*Owner: ' * 28_000)
    with pytest.raises(ValueError, match='exactly one Owner'):
        _bounded(lambda: _task_board.validate_task(task_text, 'neo'))


def test_long_level_is_rejected_in_linear_time():
    level = 'L1 -' + ' ' * 100_000 + 'a\nb'
    with pytest.raises(ValueError, match='Level must be'):
        _bounded(lambda: _task_board.validate_task(_definition(level=level), 'neo'))


@pytest.mark.parametrize('level', ['L1', 'L2 - focused', 'L3 \u2014  two words', 'L4\t-\tx'])
def test_accepted_levels(level):
    _task_board.validate_task(_definition(level=level), 'neo')


@pytest.mark.parametrize('description', ['TODO[scope]', 'TODO[a [nested] one]', 'TODO[[', 'x TODO[\n]'])
def test_placeholders_stay_detected(description):
    text = description if ']' in description else description + ']'
    with pytest.raises(ValueError, match='placeholder description'):
        _task_board.validate_task(_definition(text), 'neo')


@pytest.mark.parametrize('rel', ['task.md', f'{SPRINT}/sprint.md', f'{CORE}/phase.md', f'{CORE}/S9-1.1.md'])
def test_utf8_bom_board_files_are_accepted(project, capsys, rel):
    path = project / rel
    text = path.read_text(encoding='utf-8')
    if rel == 'task.md':
        text = text.removeprefix('# Board\n\n')  # put the fence on the BOM line
    path.write_bytes(b'\xef\xbb\xbf' + text.encode('utf-8'))
    assert '\ufeff' not in brief(project, 'S9-1.1')
    assert run_cli(['tasks'], capsys).err == ''


@pytest.mark.parametrize('rel', [f'{SPRINT}/sprint.md', f'{CORE}/phase.md'])
def test_task_definitions_in_context_files_never_reach_a_brief(project, capsys, rel):
    write(project, rel, 'CONTEXT\n\n' + task('HIDDEN-1', owner='Trin', fence=False, note='LEAK'))
    fails(project, capsys, 'S9-1.1', f'{rel}.*HIDDEN-1')
    captured = run_cli(['tasks'], capsys, 1)
    assert rel in captured.err and 'HIDDEN-1' in captured.err
    assert 'S9-1.1' in captured.out


@pytest.mark.parametrize('rel', ['task.md', f'{BACKLOG}/phase.md'])
def test_tasks_reports_definitions_outside_task_files(project, capsys, rel):
    existing = index() if rel == 'task.md' else 'BACKLOG RULES\n'
    write(project, rel, existing + '\n- [ ] **HIDDEN-2:** misplaced\n')
    captured = run_cli(['tasks'], capsys, 1)
    assert rel in captured.err and 'HIDDEN-2' in captured.err


@pytest.mark.parametrize('persona', ['neo', 'mouse'])
def test_only_mouse_may_edit_board_files(project, persona):
    if persona == 'mouse':
        for rel in ('agents/mouse/state.md', '.claude/agents/mouse.md', '.agents/skills/sm/SKILL.md'):
            write(project, rel, f'SOURCE {rel}\n')
        write(project, f'{CORE}/M-1.md', task('M-1', owner='Mouse'))
    output = handoff.build_brief(project, persona, ['M-1' if persona == 'mouse' else 'S9-1.1'])
    assert 'update only their checkbox' not in output
    worker = 'Do not edit board files; Mouse records completion and any `## Result`.'
    mouse = 'record completion and any `## Result` only after verification'
    assert (worker in output) == (persona == 'neo')
    assert (mouse in output) == (persona == 'mouse')


def test_folder_handoff_requires_the_loop_skill(project, capsys):
    (project / '.agents/skills/impl/SKILL.md').unlink()
    fails(project, capsys, 'S9-1.1', 'impl')


def test_tasks_prints_board_from_files(project, capsys):
    write(project, f'{CORE}/S9-1.2.md', task('S9-1.2', mark='x', note='SECOND'))
    before = {path: path.read_bytes() for path in project.rglob('*') if path.is_file()}
    captured = run_cli(['tasks'], capsys)
    assert captured.err == ''
    assert captured.out.splitlines() == [
        'Sprint: sprint-9',
        'sprint-9/phase-1-core',
        '  [ ] S9-1.1  Neo  Build S9-1.1 MINE',
        '  [x] S9-1.2  Neo  Build S9-1.2 SECOND',
        'sprint-9/phase-2-next',
        '  [ ] S9-2.1  Trin  Build S9-2.1 NOTMINE',
        'backlog',
        '  [ ] LATER-1  Neo  Build LATER-1 SOMEDAY',
    ]
    assert before == {path: path.read_bytes() for path in project.rglob('*') if path.is_file()}


def test_tasks_orders_phases_by_number(project, capsys):
    write(project, f'{SPRINT}/phase-10-last/phase.md', 'LAST\n')
    write(project, f'{SPRINT}/phase-10-last/S9-C.1.md', task('S9-C.1'))
    out = run_cli(['tasks'], capsys).out
    assert out.index('phase-2-next') < out.index('phase-10-last')


def test_tasks_reports_malformed_files_and_still_prints(project, capsys):
    write(project, f'{CORE}/S9-1.1.md', task('WRONG-1'))
    write(project, f'{CORE}/S9-1.2.md', task('S9-1.2', fence=False, owner='Nobody'))
    write(project, f'{CORE}/bad name.md', 'x\n')
    write(project, f'{SPRINT}/S9-9.md', task('S9-9'))
    captured = run_cli(['tasks'], capsys, 1)
    assert 'S9-2.1' in captured.out and '[?] S9-1.1' in captured.out
    for message in ('named after the file', 'Owner must match', 'exactly one bobp-handoff', 'bad name.md', 'S9-9.md'):
        assert message in captured.err


def test_tasks_output_drops_control_characters(project, capsys):
    write(project, f'{CORE}/S9-1.2.md', task('S9-1.2', note='\x1b[31mred\x07'))
    out = run_cli(['tasks'], capsys).out
    assert '\x1b' not in out and '\x07' not in out and 'red' in out


def test_tasks_declines_a_single_file_board(project, capsys):
    write(project, 'task.md', '- [ ] **A:** act\n')
    captured = run_cli(['tasks'], capsys, 1)
    assert captured.out == '' and 'single-file board' in captured.err


def _packaged(name: str) -> Path:
    return Path(bobp.__file__).parent / 'templates/agents/templates' / name


def test_board_templates_are_packaged_and_installed(tmp_path):
    with redirect_stdout(io.StringIO()):
        _bob_manage.install(tmp_path)
    for name in BOARD_TEMPLATES:
        installed = tmp_path / 'agents/templates' / name
        assert installed.read_bytes().replace(b'\r\n', b'\n') == _packaged(name).read_bytes().replace(b'\r\n', b'\n')
    assert not (tmp_path / 'task.md').exists()
    assert not (tmp_path / 'agents/tasks').exists()


def test_filled_board_templates_produce_a_brief(project):
    def filled(name, values):
        text = _packaged(name).read_text(encoding='utf-8').split('<!-- RUBRIC-START -->')[0]
        text = re.sub(r'\A<!--.*?-->\n', '', text, flags=re.DOTALL)
        for marker, value in values.items():
            text = text.replace(f'TODO[{marker}]', value)
        return re.sub(r'TODO\[[^\]]*\]', 'filled', text)

    write(project, 'task.md', filled('_template_task.md', {'sprint-n': 'sprint-9'}))
    write(project, f'{SPRINT}/sprint.md', filled('_template_sprint.md', {}))
    write(project, f'{CORE}/phase.md', filled('_template_phase.md', {}))
    write(project, f'{CORE}/S9-1.1.md', filled('_template_task_item.md', {
        'ID': 'S9-1.1', 'Persona': 'Neo', 'L1-L4': 'L2', 'phase-n': 'phase-1', 'impl': 'impl',
    }))
    assert '**S9-1.1:**' in brief(project, 'S9-1.1')


def test_install_and_update_leave_boards_alone(tmp_path):
    with redirect_stdout(io.StringIO()):
        _bob_manage.install(tmp_path)
    boards = {
        'task.md': '# mine\r\n- [ ] **A:** keep\r\n',
        'agents/tasks/sprint-9/phase-1-a/A-1.md': 'mine\r\n',
    }
    for rel, text in boards.items():
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode('utf-8'))
    with redirect_stdout(io.StringIO()):
        _bob_manage.update(tmp_path)
    for rel, text in boards.items():
        assert (tmp_path / rel).read_bytes() == text.encode('utf-8')
    assert sorted(p.name for p in (tmp_path / 'agents/tasks').rglob('*')) == ['A-1.md', 'phase-1-a', 'sprint-9']
