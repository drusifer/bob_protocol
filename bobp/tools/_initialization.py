"""Shared safe installed-source loading for initialization and handoffs."""
import re
from pathlib import Path

from ._common import read_regular_strict

ROLES = {
    'bob': 'prompt', 'cypher': 'pm', 'morpheus': 'lead', 'mouse': 'sm',
    'neo': 'swe', 'oracle': 'doc', 'smith': 'user', 'tank': 'devops',
    'switch': 'sec', 'trin': 'qa',
}
MAX_SOURCE_BYTES = 8 * 1024 * 1024

def read_source(root: Path, path: str, *, optional: bool = False) -> str | None:
    """Fail closed rather than silently truncating initialization rules."""
    text = read_regular_strict(root, path, MAX_SOURCE_BYTES)
    if text is None and not optional:
        raise ValueError(f'Missing required source: {path}')
    return text



def load_initialization(root: Path, persona: str) -> list[dict[str, str]]:
    """Load the same complete installed startup package for init and handoff."""
    persona = persona.lower()
    if persona not in ROLES:
        raise ValueError(f'Unknown persona: {persona}')
    paths = [
        'AGENTS.md', '.agents/skills/bob-init/SKILL.md',
        '.agents/skills/bob-protocol/SKILL.md', 'agents/PROJECT.md', 'agents/CHAT.md',
    ]
    sources = [dict(path=path, text=read_source(root, path)) for path in paths]
    chat = sources[-1]['text']
    starts = [match.start() for match in re.finditer(r'^\[<small>', chat, re.MULTILINE)]
    if len(starts) > 20:
        sources[-1]['text'] = chat[starts[-20]:]
    sdlc = read_source(root, 'docs/SDLC.md', optional=True)
    if sdlc is not None:
        sources.append(dict(path='docs/SDLC.md', text=sdlc))
    for directory, suffix in [
        ('.claude/agents', '.md'), ('.codex/agents', '.toml'),
        ('.gemini/agents', '.md'),
    ]:
        path = f'{directory}/{persona}{suffix}'
        definition = read_source(root, path, optional=True)
        if definition is not None:
            sources.append(dict(path=path, text=definition))
            break
    else:
        raise ValueError(f'Missing installed persona definition: {persona}')
    for path in [f'.agents/skills/{ROLES[persona]}/SKILL.md', f'agents/{persona}/state.md']:
        sources.append(dict(path=path, text=read_source(root, path)))
    return sources
