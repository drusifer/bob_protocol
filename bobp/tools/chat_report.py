#!/usr/bin/env python3
"""
bobp chat-report — archive agents/CHAT.md + CHAT.diagram.md under a sprint
moniker, and combine every archived sprint back into CHAT_FULL.md/.diagram.md.

TLDR:
    Two modes, both pure-Python I/O (the caller supplies only a moniker and a
    summary string; no file paths, no manual copying):
      archive  (default): reads CHAT.md/CHAT.diagram.md, writes
        agents/chat_archive/CHAT_<MONIKER>.md and .diagram.md headed by the
        supplied summary, then resets the live CHAT.md to a short pointer at
        the new archive (and regenerates the now-empty diagram). Pass --svg
        to also render the diagram to a standalone .svg (via mermaid_render/,
        a real Chrome + mermaid-cli) and embed that as a plain markdown image
        instead of a live ```mermaid fence — GitHub's embedded renderer has
        been observed to not handle some diagrams correctly (small/dense
        text, notes not wrapping) even when the source is valid Mermaid; a
        pre-rendered image sidesteps that entirely. Requires Node + a
        discoverable Chrome/Chromium; falls back to the mermaid fence with a
        warning (never a hard failure) if either is missing.
      combine  (--combine): concatenates every CHAT_<MONIKER>.md/.diagram.md
        already in agents/chat_archive/ into CHAT_FULL.md/.diagram.md, using
        each archive's own summary heading as a section header. Idempotent —
        safe to re-run after adding a new archive. Needs no --svg flag of its
        own: it concatenates each archive's .diagram.md verbatim, so any
        image-embedded archives (from `archive --svg`) carry their image
        reference straight through.
    Per-phase report: if the chat log contains phase markers — ordinary chat
    messages whose command is `phase <label>` (e.g. posted by the scrum
    master with `bobp chat "<phase description>" --persona Mouse --cmd
    "phase 1"`) — the archived .diagram.md becomes a phase-by-phase document:
    the sprint summary at the top, then for each phase a heading, the
    marker's text as the phase description, and a diagram of just that
    phase's messages. Messages before the first marker form a "Planning"
    section. A log with no markers archives exactly as before (one diagram),
    so projects that don't use markers are unaffected.
    Reuses parse_blocks()/BLOCK_SEP from merge.py rather than
    reimplementing CHAT.md's header/blocks split.
"""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

try:
    from . import chat_diagram
    from ._common import find_project_root
    from ._tools import find_tool, missing_message
    from .merge import BLOCK_SEP, parse_blocks
except ImportError:
    import chat_diagram
    from _common import find_project_root
    from _tools import find_tool, missing_message
    from merge import BLOCK_SEP, parse_blocks

MERMAID_RENDER_DIR = Path(__file__).resolve().parent / "mermaid_render"

ARCHIVE_DIRNAME = "chat_archive"
FENCE_MARKER = "```mermaid"
_NATURAL_KEY_RE = re.compile(r"(\d+)")
PHASE_CMD_RE = re.compile(r"^phase\s+(?P<label>\S.*)$", re.IGNORECASE)
PLANNING_TITLE = "Planning"


def _natural_key(path: Path):
    """Sort key that treats embedded digit runs numerically (SPRINT_2 < SPRINT_10)."""
    return [int(p) if p.isdigit() else p for p in _NATURAL_KEY_RE.split(path.stem)]


def _summary_heading(moniker: str, summary: str) -> str:
    return f"# CHAT_{moniker} — Sprint Archive\n\n## Summary\n\n{summary.strip()}\n"


_FENCE_RE = re.compile(r"```mermaid\n(.*?)```", re.DOTALL)


def _extract_mermaid_source(diagram_body: str) -> str | None:
    """Pull the raw text between the ```mermaid fence markers out of a
    rendered diagram_body (as produced by chat_diagram.render()/archive())."""
    start = diagram_body.find(FENCE_MARKER)
    if start == -1:
        return None
    start += len(FENCE_MARKER)
    end = diagram_body.find("```", start)
    if end == -1:
        return None
    return diagram_body[start:end].strip("\n")


def _strip_diagram_header(diagram_text: str) -> str:
    """Strip chat_diagram.FILE_HEADER while keeping any leading date/section headings."""
    prefix = chat_diagram.FILE_HEADER + "\n\n"
    if diagram_text.startswith(prefix):
        return diagram_text[len(prefix):]
    fence_at = diagram_text.find(FENCE_MARKER)
    return diagram_text[fence_at:] if fence_at != -1 else diagram_text


_DATE_HEADING_RE = re.compile(r"^#+ \U0001F4C5 (\d{4}-\d{2}-\d{2})\s*$", re.MULTILINE)


def _diagram_date_label(mermaid_source: str, index: int, heading_date: str | None = None) -> str:
    """Date label for a diagram: the heading above it, else a legacy in-diagram date Note."""
    if heading_date:
        return heading_date
    m = re.search(r"Note over [^:]+:\s*(?:\U0001F4C5\s*)?(\d{4}-\d{2}-\d{2})", mermaid_source)
    return m.group(1) if m else f"part-{index}"


def _replace_fences_with_svg(diagram_body: str, archive_dir: Path,
                             stem_prefix: str, alt_prefix: str) -> str:
    """Render each ```mermaid fence in diagram_body to its own SVG file."""
    matches = list(_FENCE_RE.finditer(diagram_body))
    if not matches:
        return diagram_body
    total = len(matches)
    seen_stems: dict[str, int] = {}
    out: list[str] = []
    pos = 0
    heading_date = None
    for idx, m in enumerate(matches, start=1):
        out.append(diagram_body[pos:m.start()])
        dates = _DATE_HEADING_RE.findall(diagram_body[pos:m.start()])
        heading_date = dates[-1] if dates else heading_date
        pos = m.end()
        mermaid_source = m.group(1).strip("\n")
        if total == 1:
            stem = stem_prefix
            alt = f"{alt_prefix} diagram"
        else:
            label = _diagram_date_label(mermaid_source, idx, heading_date)
            base_stem = f"{stem_prefix}.{label}"
            count = seen_stems.get(base_stem, 0) + 1
            seen_stems[base_stem] = count
            stem = base_stem if count == 1 else f"{base_stem}-{count}"
            alt = f"{alt_prefix} ({label}) diagram"
        svg_path = archive_dir / f"{stem}.svg"
        if render_svg(mermaid_source, svg_path):
            out.append(f"![{alt}]({svg_path.name})")
        else:
            out.append(m.group(0))
    out.append(diagram_body[pos:])
    return "".join(out)


def _phase_title(label: str) -> str:
    """`1` -> `Phase 1`, `2: CI` -> `Phase 2: CI`, `close` -> `Close`."""
    label = label.strip()
    if label[:1].isdigit():
        return f"Phase {label}"
    return label[:1].upper() + label[1:]


def split_phases(blocks: list[str]) -> list[tuple[str, str, list[str]]] | None:
    """Group chat blocks into [(title, description, blocks)] by phase markers.

    A marker is a message whose command is `phase <label>`; its body is the
    phase description and the marker itself is not part of the phase's
    diagram. Blocks before the first marker go into a "Planning" section.
    Returns None when the log contains no markers at all.
    """
    sections: list[tuple[str, str, list[str]]] = []
    current: list[str] = []
    title, description = PLANNING_TITLE, ""
    seen_marker = False
    for block in blocks:
        entries = chat_diagram.parse_entries(block)
        marker = PHASE_CMD_RE.match(entries[0].cmd) if entries else None
        if marker is None:
            current.append(block)
            continue
        if seen_marker or current:
            sections.append((title, description, current))
        seen_marker = True
        title, description, current = _phase_title(marker.group("label")), entries[0].body, []
    if not seen_marker:
        return None
    sections.append((title, description, current))
    return sections


def _slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "section"


def _diagram_fence(blocks: list[str], tasks=None) -> str:
    """Render just these blocks to mermaid-fenced diagram markdown (no file header)."""
    entries = chat_diagram.parse_entries(BLOCK_SEP.join(blocks))
    rendered_blocks = chat_diagram.build_blocks(entries, date_heading_level=3, tasks=tasks)
    parts = [
        f"```mermaid\n{body}\n```" if kind == "diagram" else body
        for kind, body in rendered_blocks
    ]
    return "\n\n".join(parts) + "\n"


def render_phase_report(heading: str, sections: list[tuple[str, str, list[str]]],
                        archive_dir: Path, moniker: str, svg: bool, tasks=None) -> str:
    """Build the per-phase .diagram.md body: summary heading, then one section per phase."""
    parts = [heading]
    for title, description, blocks in sections:
        parts.append(f"\n---\n\n## {title}\n")
        if description.strip():
            parts.append(f"\n{description.strip()}\n")
        if not blocks:
            parts.append("\n_No messages in this phase._\n")
            continue
        body = _diagram_fence(blocks, tasks)
        if svg:
            body = _replace_fences_with_svg(
                body, archive_dir,
                stem_prefix=f"CHAT_{moniker}.{_slug(title)}",
                alt_prefix=f"CHAT_{moniker} {title}",
            )
        parts.append("\n" + body)
    return "".join(parts)


def render_svg(mermaid_source: str, out_svg: Path) -> bool:
    """Render mermaid_source to out_svg via mermaid_render/ (real Chrome,
    not a syntax-only jsdom shim). Returns True on success. Never raises —
    every failure mode (no Node, deps not installed, no Chrome found,
    mermaid-cli itself failing) is a soft "can't do this right now," logged
    to stderr, so the caller can fall back to the live mermaid fence rather
    than aborting the whole archive operation over an optional feature."""
    node = find_tool("node")
    if node is None:
        print("chat-report --svg: falling back to the live mermaid fence.\n"
              + missing_message("node"), file=sys.stderr)
        return False

    node_modules = MERMAID_RENDER_DIR / "node_modules"
    if not node_modules.is_dir():
        print(f"chat-report --svg: installing mermaid_render dependencies "
              f"(first use) in {MERMAID_RENDER_DIR}...", file=sys.stderr)
        npm = find_tool("npm")
        if npm is None:
            print("chat-report --svg: falling back to the live mermaid fence.\n"
                  + missing_message("npm"), file=sys.stderr)
            return False
        install = subprocess.run([npm, "install"], cwd=MERMAID_RENDER_DIR,
                                  capture_output=True, text=True, encoding="utf-8", errors="replace")
        if install.returncode != 0:
            print(f"chat-report --svg: 'npm install' failed, falling back to "
                  f"the live mermaid fence:\n{install.stderr}", file=sys.stderr)
            return False

    with tempfile.NamedTemporaryFile("w", suffix=".mmd", delete=False, encoding="utf-8") as f:
        f.write(mermaid_source)
        input_path = f.name
    try:
        result = subprocess.run(
            [node, str(MERMAID_RENDER_DIR / "render.mjs"), input_path, str(out_svg)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
    finally:
        Path(input_path).unlink(missing_ok=True)

    if result.returncode != 0:
        print(f"chat-report --svg: render failed, falling back to the live "
              f"mermaid fence:\n{result.stderr}", file=sys.stderr)
        return False
    return True


def archive(chat_file: Path, diagram_file: Path, archive_dir: Path,
            moniker: str, summary: str, force: bool = False, svg: bool = False) -> tuple[Path, Path]:
    """Archive chat_file/diagram_file under moniker, then reset chat_file in place."""
    text = chat_file.read_text(encoding="utf-8")
    header, blocks = parse_blocks(text)
    if not blocks:
        print("Error: CHAT.md has no message blocks to archive.", file=sys.stderr)
        sys.exit(1)

    archive_md = archive_dir / f"CHAT_{moniker}.md"
    archive_diagram = archive_dir / f"CHAT_{moniker}.diagram.md"
    if not force:
        existing = [p for p in (archive_md, archive_diagram) if p.exists()]
        if existing:
            paths = ", ".join(str(p) for p in existing)
            print(f"Error: archive already exists for moniker '{moniker}': {paths}. "
                  f"Pass --force to overwrite.", file=sys.stderr)
            sys.exit(1)

    archive_dir.mkdir(parents=True, exist_ok=True)

    heading = _summary_heading(moniker, summary)
    archive_md.write_text(heading + "\n---\n" + BLOCK_SEP.join(blocks) + "\n", encoding="utf-8", newline="\n")

    sections = split_phases(blocks)
    if sections is not None:
        archive_diagram.write_text(render_phase_report(heading, sections, archive_dir, moniker, svg, tasks=chat_diagram.load_tasks(chat_file, archive_dir)), encoding="utf-8", newline="\n")
    else:
        diagram_text = chat_diagram.render(text, tasks=chat_diagram.load_tasks(chat_file, archive_dir))
        diagram_body = _strip_diagram_header(diagram_text)

        if svg:
            diagram_body = _replace_fences_with_svg(
                diagram_body, archive_dir,
                stem_prefix=f"CHAT_{moniker}",
                alt_prefix=f"CHAT_{moniker}",
            )

        archive_diagram.write_text(heading + "\n" + diagram_body, encoding="utf-8", newline="\n")

    summary_first_line = summary.strip().splitlines()[0] if summary.strip() else ""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    pointer = (
        f"\n> **Previous sprint archived:** `agents/{ARCHIVE_DIRNAME}/CHAT_{moniker}.md` "
        f"({timestamp}) — {summary_first_line}\n"
    )
    chat_file.write_text(header.rstrip("\n") + "\n" + pointer + "\n---\n", encoding="utf-8", newline="\n")
    chat_diagram.regenerate(chat_file, diagram_file)

    return archive_md, archive_diagram


def combine(archive_dir: Path, out_md: Path, out_diagram: Path) -> tuple[Path, Path]:
    """Concatenate every archived sprint in archive_dir into CHAT_FULL.md/.diagram.md."""
    md_archives = sorted(
        (p for p in archive_dir.glob("CHAT_*.md")
         if not p.name.endswith(".diagram.md") and p != out_md),
        key=_natural_key,
    )
    diagram_archives = sorted(
        (p for p in archive_dir.glob("CHAT_*.diagram.md") if p != out_diagram),
        key=_natural_key,
    )

    if not md_archives:
        print(f"Error: no archives found in {archive_dir}.", file=sys.stderr)
        sys.exit(1)

    md_body = "\n\n---\n\n".join(p.read_text(encoding="utf-8").strip() for p in md_archives)
    out_md.write_text(
        "# CHAT_FULL — Combined Sprint History\n\n"
        "Auto-generated by `bobp chat-report --combine`. Do not edit by hand — "
        "regenerate after archiving a new sprint.\n\n---\n\n" + md_body + "\n"
    , encoding="utf-8", newline="\n")

    diagram_body = "\n\n---\n\n".join(p.read_text(encoding="utf-8").strip() for p in diagram_archives)
    out_diagram.write_text(
        "# CHAT_FULL — Combined Sprint Diagrams\n\n"
        "Auto-generated by `bobp chat-report --combine`. Do not edit by hand — "
        "regenerate after archiving a new sprint.\n\n---\n\n" + diagram_body + "\n"
    , encoding="utf-8", newline="\n")

    return out_md, out_diagram


def main() -> None:
    from ._common import EXIT_CODES_EPILOG

    parser = argparse.ArgumentParser(
        prog="bobp chat-report",
        description="Archive CHAT.md under a sprint moniker, or combine all archives.",
        epilog=EXIT_CODES_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--moniker", help="Sprint moniker, e.g. SPRINT_1 (archive mode)")
    parser.add_argument("--summary", help="Summary text for the archive heading (archive mode)")
    parser.add_argument("--summary-file", help="Read the summary from a file instead of --summary")
    parser.add_argument("--force", action="store_true", help="Overwrite an existing archive for this moniker")
    parser.add_argument("--svg", action="store_true",
                         help="Also render the diagram to a standalone .svg (real Chrome + mermaid-cli) and "
                              "embed it as an image instead of a live ```mermaid fence. Falls back to the "
                              "fence with a warning if Node/Chrome aren't available.")
    parser.add_argument("--combine", action="store_true", help="Combine all archives into CHAT_FULL.md/.diagram.md")
    parser.add_argument("--chat-file", default=None, help="Path to CHAT.md (default: agents/CHAT.md)")
    parser.add_argument("--diagram-file", default=None, help="Path to CHAT.diagram.md (default: agents/CHAT.diagram.md)")
    parser.add_argument("--archive-dir", default=None, help="Archive directory (default: agents/chat_archive)")
    args = parser.parse_args()

    agents_dir = find_project_root() / "agents"
    chat_file = Path(args.chat_file or agents_dir / "CHAT.md")
    diagram_file = Path(args.diagram_file or agents_dir / "CHAT.diagram.md")
    archive_dir = Path(args.archive_dir or agents_dir / ARCHIVE_DIRNAME)

    if args.combine:
        if args.moniker or args.summary or args.summary_file:
            print("Error: --combine cannot be used with --moniker/--summary/--summary-file.", file=sys.stderr)
            sys.exit(1)
        out_md, out_diagram = combine(archive_dir, archive_dir / "CHAT_FULL.md", archive_dir / "CHAT_FULL.diagram.md")
        print(f"Wrote {out_md}")
        print(f"Wrote {out_diagram}")
        return

    if not args.moniker:
        print("Error: --moniker is required in archive mode.", file=sys.stderr)
        sys.exit(1)
    if args.summary and args.summary_file:
        print("Error: pass either --summary or --summary-file, not both.", file=sys.stderr)
        sys.exit(1)
    summary = args.summary or (Path(args.summary_file).read_text(encoding="utf-8") if args.summary_file else None)
    if not summary or not summary.strip():
        print("Error: --summary or --summary-file is required in archive mode.", file=sys.stderr)
        sys.exit(1)

    if not chat_file.is_file():
        print(f"Error: Could not find {chat_file}", file=sys.stderr)
        sys.exit(1)

    archive_md, archive_diagram = archive(chat_file, diagram_file, archive_dir, args.moniker, summary,
                                           force=args.force, svg=args.svg)
    print(f"Wrote {archive_md}")
    print(f"Wrote {archive_diagram}")
    print(f"Reset {chat_file}")


if __name__ == "__main__":
    main()
