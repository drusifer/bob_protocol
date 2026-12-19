"""Render complete conductor or persona initialization without changing the project."""
import argparse
import sys
from pathlib import Path

from jinja2 import Environment, StrictUndefined, TemplateError

from ._common import SafeIOError, find_project_root, printable
from ._initialization import load_initialization


def build_brief(root: Path, persona: str | None = None) -> str:
    """Select conductor mode only when no persona argument was supplied."""
    selected = (persona or 'bob').lower()
    sources = load_initialization(root, selected)
    template = (Path(__file__).parents[1] / 'templates/init.md.j2').read_text(encoding='utf-8')
    environment = Environment(
        undefined=StrictUndefined, autoescape=False, keep_trailing_newline=True,
    )
    return environment.from_string(template).render(
        persona=selected.title(), conductor=persona is None,
        project_root=str(root), sources=sources,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        prog='bobp init', description=__doc__,
        epilog='Exit codes: 0 Success; 1 Missing/invalid project source; 2 Invalid usage.',
    )
    parser.add_argument('persona', nargs='?', help='Persona name; omit for Bob conductor initialization')
    args = parser.parse_args()
    try:
        brief = build_brief(find_project_root(), args.persona)
    except (ValueError, OSError, SafeIOError, TemplateError) as exc:
        print(f'bobp init: {printable(str(exc))}', file=sys.stderr)
        raise SystemExit(1) from exc
    print(brief, end='' if brief.endswith('\n') else '\n')


if __name__ == '__main__':
    main()
