"""Observable handoff output and exact board selection."""
import pytest
import json
from bobp.tools import handoff
from bobp.tools import _initialization
from bobp import cli
from bobp.tools._common import SafeIOError


def metadata(tasks, loops=None):
    return '\n```bobp-handoff\n' + json.dumps(dict(version=1, loops=loops or {}, tasks=tasks)) + '\n```\n'


def test_handoff_loop_context():
    entry = dict(loop='L', step='1 implement', output='code', next='review')
    board = metadata({'A': entry, 'B': dict(loop=None, step='standalone', output='report', next=None)}, {'L': {'kind': 'impl'}})
    contexts = handoff.loop_context(board, ['A', 'B'])
    assert contexts['A']['kind'] == 'impl'
    assert contexts['B']['loop'] is None
    with pytest.raises(ValueError):
        handoff.loop_context(board, ['A', 'missing'])
    with pytest.raises(ValueError):
        handoff.loop_context(board + board, ['A'])
    with pytest.raises(ValueError):
        handoff.loop_context(board.replace('"impl"', '"../impl"'), ['A'])


def test_handoff_exact_tasks():
    board = '- [ ] **Task 1:** one\n  detail\n- [ ] **Task 10:** ten\n'
    assert handoff.select_tasks(board, ['Task 1']) == [{'id': 'Task 1', 'text': '- [ ] **Task 1:** one\n  detail\n'}]
    with pytest.raises(ValueError):
        handoff.select_tasks(board, ['Task'])
    with pytest.raises(ValueError):
        handoff.select_tasks(board + board, ['Task 1'])


def test_handoff_full_installed_sources(tmp_path):
    paths = ['AGENTS.md', '.agents/skills/bob-init/SKILL.md', '.agents/skills/bob-protocol/SKILL.md', 'agents/PROJECT.md', 'agents/CHAT.md', 'agents/neo/state.md', '.claude/agents/neo.md', '.agents/skills/swe/SKILL.md']
    for path in paths:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text('UNIQUE ' + path, encoding='utf-8')
    (tmp_path / 'AGENTS.md').write_text('UNIQUE AGENTS.md\n{{ literal }}\nlast\n', encoding='utf-8')
    (tmp_path / 'task.md').write_text('- [ ] **FIX-1:** exact scope (*Owner: Neo | Level: L1 | Trace: request | Verification: test*)\n' + metadata({'FIX-1': dict(loop=None, step='standalone', output='fix', next=None)}), encoding='utf-8')
    output = handoff.build_brief(tmp_path, 'Neo', ['FIX-1'])
    assert output == handoff.build_brief(tmp_path, 'neo', ['FIX-1'])
    for path in paths:
        assert 'UNIQUE ' + path in output
    assert '**FIX-1:** exact scope' in output
    assert '{{ literal }}\nlast\n' in output.replace('\r\n', '\n')
    (tmp_path / 'docs').mkdir()
    (tmp_path / 'docs/SDLC.md').write_text('FULL SDLC\nlast\n', encoding='utf-8')
    (tmp_path / '.claude/agents/neo.md').unlink()
    (tmp_path / '.codex/agents').mkdir(parents=True)
    (tmp_path / '.codex/agents/neo.toml').write_text('CODEX DEFINITION', encoding='utf-8')
    loop_board = '- [ ] **FIX-1:** exact scope (*Owner: Neo | Level: L1 | Trace: request | Verification: test*)\n' + metadata({'FIX-1': dict(loop='L', step='implement', output='fix', next='qa')}, {'L': {'kind': 'impl'}})
    (tmp_path / 'task.md').write_text(loop_board, encoding='utf-8')
    with pytest.raises(ValueError, match='impl'):
        handoff.build_brief(tmp_path, 'neo', ['FIX-1'])
    (tmp_path / '.agents/skills/impl').mkdir()
    (tmp_path / '.agents/skills/impl/SKILL.md').write_text('FULL LOOP\nlast\n', encoding='utf-8')
    (tmp_path / 'agents/CHAT.md').write_text(''.join(f'[<small>{i}</small>] message {i}\nbody {i}\n' for i in range(25)), encoding='utf-8')
    output = handoff.build_brief(tmp_path, 'neo', ['FIX-1'])
    for expected in ('FULL SDLC\nlast\n', 'CODEX DEFINITION', 'FULL LOOP\nlast\n', 'body 24', 'body 5'):
        assert expected in output.replace('\r\n', '\n')
    assert 'body 4\n' not in output
    (tmp_path / 'AGENTS.md').unlink()
    with pytest.raises(ValueError):
        handoff.build_brief(tmp_path, 'neo', ['FIX-1'])


@pytest.mark.parametrize('args', [['neo', 'MISSING'], ['../neo', 'FIX-1'], []])
def test_handoff_errors_have_no_stdout(tmp_path, monkeypatch, capsys, args):
    (tmp_path / 'agents').mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('BOBP_NO_VERSION_CHECK', '1')
    with pytest.raises(SystemExit) as error:
        cli.main(['handoff', *args])
    assert error.value.code != 0
    captured = capsys.readouterr()
    assert captured.out == ''
    assert captured.err


def test_handoff_unsafe_source(tmp_path):
    (tmp_path / 'AGENTS.md').mkdir()
    with pytest.raises(SafeIOError):
        handoff.read_source(tmp_path, 'AGENTS.md')
    (tmp_path / 'large').write_bytes(b'x' * 100)
    original = _initialization.MAX_SOURCE_BYTES
    try:
        _initialization.MAX_SOURCE_BYTES = 10
        with pytest.raises(SafeIOError):
            handoff.read_source(tmp_path, 'large')
    finally:
        _initialization.MAX_SOURCE_BYTES = original


def test_handoff_ignores_mentions_and_keeps_multiple_tasks():
    board = '# FIX-1 mention\nText **FIX-1:** mention\n- [ ] **FIX-1:** first\n- [ ] **FIX-10:** other\n- [ ] **Task 2.1:** second\n'
    result = handoff.select_tasks(board, ['Task 2.1', 'FIX-1'])
    assert [task['id'] for task in result] == ['Task 2.1', 'FIX-1']
    assert all('FIX-10' not in task['text'] for task in result)


@pytest.mark.parametrize('field,value', [('Owner', 'Trin'), ('Level', 'L5'), ('Level', 'L1–L4'), ('Trace', ''), ('Verification', 'TODO[command]'), ('Trace', 'TODO[user request / defect]')])
def test_handoff_rejects_bad_structure(field, value):
    fields = dict(Owner='Neo', Level='L2 - focused', Trace='request', Verification='test')
    fields[field] = value
    text = '- [ ] **A:** implement CLI (*' + ' | '.join(f'{key}: {value}' for key, value in fields.items()) + '*)'
    with pytest.raises(ValueError, match='A'):
        handoff.validate_task(dict(id='A', text=text), 'neo')


def test_handoff_fenced_task_is_not_assignment():
    board = '```md\n- [ ] **A:** example\n```\n- [ ] **A:** actual\n'
    assert handoff.select_tasks(board, ['A'])[0]['text'] == '- [ ] **A:** actual\n'


def test_handoff_duplicate_fields_and_metadata():
    with pytest.raises(ValueError, match='duplicate Owner'):
        handoff.validate_task(dict(id='A', text='- [ ] **A:** act (*Owner: Neo | Owner: Neo | Level: L1 | Trace: x | Verification: x*)'), 'neo')
    with pytest.raises(ValueError, match='Duplicate metadata'):
        handoff.loop_context('```bobp-handoff\n{"version":1,"version":1}\n```', ['A'])
    with pytest.raises(ValueError, match='placeholder output'):
        handoff.loop_context(metadata({'A': dict(loop=None, step='standalone', output='TODO[result]', next=None)}), ['A'])


@pytest.mark.parametrize('literal', ['Return {"ok": true}', 'Render <button>', 'Format f"hello {name}"', 'Format f"{result} {N}"', 'Render <command>'])
def test_handoff_preserves_code_literals(literal):
    text = f'- [ ] **A:** {literal} (*Owner: Neo | Level: L1 | Trace: request | Verification: {literal}*)'
    handoff.validate_task(dict(id='A', text=text), 'neo')
    assert handoff.loop_context(metadata({'A': dict(loop=None, step='standalone', output=literal, next=None)}), ['A'])['A']['output'] == literal


def test_handoff_deep_json_clean_cli_error(tmp_path, monkeypatch, capsys):
    (tmp_path / 'agents').mkdir()
    (tmp_path / 'task.md').write_text('- [ ] **A:** act (*Owner: Neo | Level: L1 | Trace: request | Verification: test*)\n```bobp-handoff\n' + '[' * 2000 + '0' + ']' * 2000 + '\n```\n', encoding='utf-8')
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('BOBP_NO_VERSION_CHECK', '1')
    with pytest.raises(SystemExit):
        cli.main(['handoff', 'neo', 'A'])
    captured = capsys.readouterr()
    assert captured.out == ''
    assert 'bobp handoff:' in captured.err
    assert 'Traceback' not in captured.err
    def fail_nested(*args, **kwargs):
        raise RecursionError('too deep')
    monkeypatch.setattr(handoff.json, 'loads', fail_nested)
    with pytest.raises(SystemExit):
        cli.main(['handoff', 'neo', 'A'])
    captured = capsys.readouterr()
    assert captured.out == ''
    assert 'nesting is too deep' in captured.err
    assert 'Traceback' not in captured.err


def test_handoff_reserved_scaffold_rejected():
    with pytest.raises(ValueError, match='placeholder task ID'):
        handoff.validate_task(dict(id='TODO[id]', text='irrelevant'), 'neo')
    with pytest.raises(ValueError, match='placeholder loop'):
        handoff.loop_context(metadata({'A': dict(loop='TODO[loop]', step='1', output='result', next=None)}, {'TODO[loop]': {'kind': 'impl'}}), ['A'])
    with pytest.raises(ValueError, match='description'):
        handoff.validate_task(dict(id='A', text='- [ ] **A:** TODO[scope] (*Owner: Neo | Level: L1 | Trace: request | Verification: test*)'), 'neo')
    with pytest.raises(ValueError, match='placeholder output'):
        handoff.loop_context(metadata({'A': dict(loop=None, step='standalone', output='TODO[result]', next=None)}), ['A'])
