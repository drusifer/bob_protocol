"""Initialization output is complete, read-only, and independent of task boards."""
import pytest
from bobp import cli
from bobp.tools import bob_init


@pytest.mark.parametrize('persona', [None, 'Neo', 'bob'])
def test_init_complete_without_task_board(tmp_path, persona):
    name = (persona or 'bob').lower()
    role = 'swe' if name == 'neo' else 'prompt'
    paths = ['AGENTS.md', '.agents/skills/bob-init/SKILL.md', '.agents/skills/bob-protocol/SKILL.md', 'agents/PROJECT.md', 'agents/CHAT.md', f'.claude/agents/{name}.md', f'.agents/skills/{role}/SKILL.md', f'agents/{name}/state.md']
    for path in paths:
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f'FULL {path}\n{{{{ literal }}}}\nend\n', encoding='utf-8', newline='\n')
    before = {str(p): p.stat().st_mtime_ns for p in tmp_path.rglob('*')}
    output = bob_init.build_brief(tmp_path, persona)
    assert ('Mode: conductor' if persona is None else 'Mode: persona worker') in output
    assert 'INITIALIZATION SOURCES PROVIDED' in output
    assert 'Do not run `bobp init` again for yourself' in output
    assert output == bob_init.build_brief(tmp_path, persona)
    for path in paths:
        assert (tmp_path / path).read_text(encoding='utf-8') in output
    assert before == {str(p): p.stat().st_mtime_ns for p in tmp_path.rglob('*')}
    assert not (tmp_path / 'task.md').exists()


def test_init_unsafe_source_fails_without_stdout(tmp_path, monkeypatch, capsys):
    (tmp_path / 'agents').mkdir()
    (tmp_path / 'AGENTS.md').mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('BOBP_NO_VERSION_CHECK', '1')
    with pytest.raises(SystemExit) as error:
        cli.main(['init'])
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == ''
    assert 'AGENTS.md' in captured.err


@pytest.mark.parametrize('args', [[], ['../neo'], ['neo'], ['neo', 'extra']])
def test_init_failure_empty_stdout(tmp_path, monkeypatch, capsys, args):
    (tmp_path / 'agents').mkdir()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('BOBP_NO_VERSION_CHECK', '1')
    with pytest.raises(SystemExit) as error:
        cli.main(['init', *args])
    assert error.value.code != 0
    captured = capsys.readouterr()
    assert captured.out == ''
    assert captured.err
