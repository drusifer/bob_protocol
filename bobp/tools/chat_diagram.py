#!/usr/bin/env python3
"""
Render agents/CHAT.md as a Mermaid sequence diagram.

TLDR:
    Parses the `[<small>TS</small>] [**Persona**]->[**To**] *cmd*:` entries written
    by chat.py and renders them as a Mermaid sequenceDiagram (one arrow per
    persona -> recipient message). The diagram is split at date changes as well
    as phase, sprint, and epic boundaries: each boundary closes the diagram,
    adds a markdown date or close-out/next-phase section, and starts a new
    diagram so no single diagram spans multiple days. Writes
    agents/CHAT.diagram.md by default; `--print` writes to stdout instead.
    Build-status entries (persona "make") are skipped unless --include-builds
    is passed, since they're noise for following the persona-to-persona
    conversation.
    Called automatically by chat.py after every post; also runnable standalone
    (`bobp chat-diagram`) to regenerate on demand without posting a message.
"""

import argparse
import html
import os
import re
import sys
import textwrap
from collections import namedtuple

try:
    from ._common import find_project_root, write_text_safely
except ImportError:
    from _common import find_project_root, write_text_safely
from pathlib import Path

Entry = namedtuple("Entry", "ts persona to cmd body")

ENTRY_RE = re.compile(
    r"\[<small>(?P<ts>.+?)</small>\]\s*"
    r"\[\*\*(?P<persona>.+?)\*\*\]->\[\*\*(?P<to>.+?)\*\*\]\s*"
    r"\*(?P<cmd>.+?)\*:\s*\n"
    r"(?P<body>.*?)(?=\n---\n\[<small>|\Z)",
    re.DOTALL,
)

SUMMARY_MAX_LEN = 600  # a `phase done` summary is read as prose, not a label
MAX_MSG_LEN = 140  # hard safety cap on message length, applied before wrapping
WRAP_WIDTH = 24  # characters per line once wrapped. Message text now renders
# in a Note box (see build_diagram) rather than crammed against the arrow
# line, so it has more room than an inline label would — narrow enough to
# stay a compact vertical column, wide enough not to be needlessly tall.


def parse_entries(text):
    """Parse every `[persona]->[to] *cmd*: body` block out of a CHAT.md-formatted string."""
    entries = []
    for m in ENTRY_RE.finditer(text):
        entries.append(
            Entry(
                ts=m.group("ts").strip(),
                persona=m.group("persona").strip(),
                to=m.group("to").strip(),
                cmd=m.group("cmd").strip(),
                body=m.group("body").strip(),
            )
        )
    return entries


CANONICAL_PARTICIPANTS = {
    "all": "All",
    "make": "make",
    "user": "User",
    "bob": "Bob",
    "cypher": "Cypher",
    "morpheus": "Morpheus",
    "mouse": "Mouse",
    "neo": "Neo",
    "oracle": "Oracle",
    "smith": "Smith",
    "switch": "Switch",
    "tank": "Tank",
    "trin": "Trin",
}


def _is_build_status(entry):
    return entry.persona.lower() == "make"


def _sanitize_id(name):
    safe = re.sub(r"\W", "_", name)
    if not safe or safe[0].isdigit():
        safe = f"P_{safe}"
    return safe


def _display_name(name):
    cleaned = name.strip()
    return CANONICAL_PARTICIPANTS.get(cleaned.casefold(), cleaned)


def _casing_rank(name):
    has_upper = any(c.isupper() for c in name)
    has_lower = any(c.islower() for c in name)
    if has_upper and has_lower:
        return 2
    if has_upper:
        return 1
    return 0


def _resolve_canonical_names(entries):
    """Map casefolded participant names to one canonical display name across `entries`."""
    chosen = {}
    for e in entries:
        for raw in [e.persona] + [r.strip() for r in e.to.split(",")]:
            name = raw.strip()
            if not name:
                continue
            key = name.casefold()
            if key in CANONICAL_PARTICIPANTS:
                chosen[key] = CANONICAL_PARTICIPANTS[key]
            elif key not in chosen or _casing_rank(name) > _casing_rank(chosen[key]):
                chosen[key] = name
    return chosen


def _entry_date(entry):
    ts = entry.ts.strip()
    m = re.search(r"(\d{4}-\d{2}-\d{2})", ts)
    if m:
        return m.group(1)
    parts = ts.split()
    return parts[0] if parts else ""


def _date_heading(date, level=2):
    return f"{'#' * level} \U0001F4C5 {date}"


def _first_line(body):
    for line in body.splitlines():
        line = line.strip()
        if line:
            return line
    return ""


def _clean_message(text, max_len=None):
    text = re.sub(r"\s+", " ", text).strip()
    # Mermaid's sequence-diagram lexer treats a bare `;` as a statement
    # terminator even inside a quoted message (verified against mermaid
    # 11.16.0 directly: quoting does NOT protect a semicolon — the lexer's
    # quoted-string mode exits early at `;`, and everything after it,
    # including a later `<br/>`, gets mis-tokenized against the *unquoted*
    # grammar). Chat messages routinely contain semicolons mid-sentence
    # (e.g. "...consistency); new US-14..."), so replace them outright
    # rather than relying on quoting to protect them.
    text = text.replace(";", ",")
    limit = max_len or MAX_MSG_LEN
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text


def _wrap_label(text):
    """Word-wrap text to WRAP_WIDTH-char lines, joined with <br/> for a Mermaid label."""
    if not text:
        return text
    return "<br/>".join(textwrap.wrap(text, width=WRAP_WIDTH))


def _note_text_for(entry):
    """The message body (no cmd prefix) for the Note under an entry's arrow."""
    return _wrap_label(_clean_message(_first_line(entry.body)))


def _md_escape(text):
    """Make chat-derived text safe to embed in a Markdown section.

    Chat text is untrusted (agents paste content from many sources), so HTML
    is entity-escaped and Markdown link/image/code syntax is backslash-escaped.
    The result renders as literal text and cannot add tags, links, or images.
    """
    text = html.escape(text, quote=False)
    return re.sub(r"([\\`*_\[\]!])", r"\\\1", text)


def _recap_details(entries, canonical_names=None):
    """Deterministic recap lines (`**Persona**: message`) for a loop boundary.

    Chat is intentionally not sent to an external summarizer. Prefer explicit
    outcome messages (passed, complete, approved, failed); if none exist, use
    the latest messages so the recap still records what closed the loop.
    """
    outcomes = [
        e for e in entries
        if re.search(r"\b(pass(?:ed)?|fail(?:ed)?|complete|completed|approved|reject(?:ed)?)\b",
                     _first_line(e.body), re.IGNORECASE)
    ]
    selected = (outcomes or entries)[-3:]

    def _canon(name):
        key = name.strip().casefold()
        if canonical_names and key in canonical_names:
            return canonical_names[key]
        return _display_name(name)

    return [
        f"- **{_md_escape(_canon(e.persona))}**: {_md_escape(_clean_message(_first_line(e.body)))}"
        for e in selected
        if _first_line(e.body)
    ]


def _recap_section(title, entries, canonical_names=None, tasks=None):
    """A markdown section recapping `entries`, or None when there is nothing to say."""
    ids = []
    for e in entries or []:
        # one task per handoff: the first ID named is the one just finished
        ids += [i for i in _task_ids(e, tasks)[:1] if _is_handoff(e) and i not in ids]
    if ids:
        return "\n".join([f"## {title}", ""] + _task_lines(ids, tasks))
    details = _recap_details(entries, canonical_names=canonical_names) if entries else []
    if not details:
        return None
    return "\n".join([f"## {title}", ""] + details)


def _is_phase_marker(entry):
    return re.match(r"^phase\s+\S", entry.cmd, re.IGNORECASE) is not None


def _loop_close_kind(entry):
    cmd = entry.cmd.strip().lower()
    if cmd == "pm launch":
        return "Sprint"
    if re.fullmatch(r"(?:epic\s+)?(?:close|complete|completed|approve|approved)", cmd):
        return "Epic"
    return None


TASK_TITLE_LEN = 120


def _task_ids(entry, tasks):
    """Board task IDs named in an entry's message, in order, without repeats."""
    if not tasks:
        return []
    ids = []
    for token in re.findall(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?", entry.body):
        if token in tasks and token not in ids:
            ids.append(token)
    return ids


def _task_lines(ids, tasks):
    """Markdown bullets for tasks: check mark, ID and the first line of the task."""
    lines = []
    for task_id in ids:
        done, title, *rest = tasks[task_id]
        mark = "\u2705" if done else "\u2610"
        title = re.sub(r"[`*]", "", title)  # task text is Markdown-heavy; show it plain
        title = _md_escape(_clean_message(title, max_len=TASK_TITLE_LEN))
        label = f"**{_md_escape(task_id)}**"
        if rest and rest[0]:
            label = f"[{label}]({rest[0]})"  # link to the task file
        lines.append(f"- {mark} {label}" + (f": {title}" if title else ""))
    return lines


def _is_handoff(entry):
    """A `handoff` / `<persona> handoff` entry: it ends a unit of work and summarizes it."""
    cmd = entry.cmd.strip().lower()
    return cmd == "handoff" or cmd.endswith(" handoff")


def _quote_label(label):
    """Wrap a Mermaid sequence-diagram message label in double quotes.

    Defense-in-depth for arbitrary punctuation in free-form chat text beyond
    the one character confirmed to actually need active handling (`;` —
    replaced with `,` in `_clean_message`, since quoting alone does not
    protect it; see that function's comment). Any literal double quote in the
    label is escaped with Mermaid's `#quot;` HTML-entity syntax so it can't
    end the quote early.
    """
    escaped = label.replace('"', "#quot;")
    return f'"{escaped}"'


# themeVariables.fontSize alone does not reliably control sequence-diagram
# message/note text (verified visually — bumping it did nothing on GitHub's
# render). Mermaid's sequence diagrams have their own dedicated font-size
# keys under the `sequence` config block; those are the ones that actually
# apply to arrow labels, actor names, and Note text respectively.
INIT_DIRECTIVE = (
    '%%{init: {"sequence": {'
    '"messageFontSize": 14, "noteFontSize": 18, "actorFontSize": 14'
    "}}}%%"
)

FILE_HEADER = (
    "# CHAT.md — Conversation Flow\n\n"
    "Auto-generated from `agents/CHAT.md` by `bobp chat-diagram`. "
    "Do not edit by hand — regenerate with `bobp chat-diagram` "
    "(or it regenerates automatically on every `bobp chat`)."
)


def _segment_diagram(entries, canonical_names=None):
    """One Mermaid sequenceDiagram covering `entries`, declaring only its own participants."""
    canonical = canonical_names if canonical_names is not None else _resolve_canonical_names(entries)
    participant_ids = {}
    used_pids = set()
    order = []
    for e in entries:
        for raw in [e.persona] + [r.strip() for r in e.to.split(",")]:
            name = raw.strip()
            if not name:
                continue
            key = name.casefold()
            if key not in participant_ids:
                display = canonical.get(key, _display_name(name))
                base_pid = _sanitize_id(display)
                pid = base_pid
                suffix = 2
                while pid in used_pids:
                    pid = f"{base_pid}_{suffix}"
                    suffix += 1
                used_pids.add(pid)
                participant_ids[key] = (pid, display)
                order.append(key)

    lines = [INIT_DIRECTIVE, "sequenceDiagram", "    autonumber"]
    if not order:
        lines.append("    Note over Team: No conversation entries yet.")
        return "\n".join(lines)

    for key in order:
        pid, display = participant_ids[key]
        if pid == display:
            lines.append(f"    participant {pid}")
        else:
            lines.append(f'    participant {pid} as "{display}"')

    # The date is a Markdown heading above the diagram (see build_blocks), not a Note inside it.
    for e in entries:
        from_id = participant_ids[e.persona.strip().casefold()][0]
        cmd_label = _quote_label(e.cmd)
        note_text = _note_text_for(e)
        for recipient in (r.strip() for r in e.to.split(",")):
            if not recipient:
                continue
            to_id = participant_ids[recipient.casefold()][0]
            # Keep the arrow label short (just the command) — it's rendered
            # right against the thin arrow line with little room. The full
            # message snippet goes in a Note underneath instead, which gets
            # its own box with far more room and its own (bigger) font size.
            #
            # `Note right of {from_id}` (not `Note over {from_id},{to_id}`) —
            # verified against mermaid's own renderer source that `Note over`
            # sizes its box as the literal x-distance between the two named
            # participants, so it spans every lane in between them. With 10+
            # participants and frequent broadcasts (`Cypher->>All`), that
            # produced near-full-diagram-width notes for any non-adjacent
            # pair — exactly the sprawl this redesign was meant to fix.
            # `Note right of` is anchored to the sender alone and sized from
            # the wrapped text, independent of how far the recipient is.
            lines.append(f"    {from_id}->>{to_id}: {cmd_label}")
            if note_text and not _is_handoff(e):
                # A handoff's message is printed as a summary under the diagram.
                lines.append(f"    Note right of {from_id}: {_quote_label(note_text)}")
    return "\n".join(lines)


def build_blocks(entries, include_builds=False, date_heading_level=None, tasks=None):
    """Split the log into ordered ("diagram", mermaid) and ("text", markdown) blocks.

    The diagram closes at each date change, phase boundary, sprint close, and
    epic close. A markdown section recaps the close-out and announces the next
    phase or date, and the following entries start a fresh sequenceDiagram.
    """
    filtered = [e for e in entries if include_builds or not _is_build_status(e)]

    if not filtered:
        return [("diagram", f"{INIT_DIRECTIVE}\nsequenceDiagram\n    Note over Team: No conversation entries yet.")]

    canonical_names = _resolve_canonical_names(filtered)
    blocks = []
    segment = []
    heading_date = None  # the date of the last date heading: one heading per date

    def flush():
        if segment and all(_is_handoff(x) for x in segment):
            # Only handoffs: the summary line says it all, a one-arrow diagram adds nothing.
            segment.clear()
        elif segment:
            blocks.append(("diagram", _segment_diagram(segment, canonical_names=canonical_names)))
            segment.clear()

    def text(markdown):
        if markdown:
            blocks.append(("text", markdown))

    def reset_run():
        pass  # kept as a hook: a run boundary no longer carries date state

    phase_entries = []
    phase_label = None
    epic_entries = None
    for e in filtered:
        if epic_entries is not None and re.match(r"^plan\s+story\b", e.cmd.strip(), re.IGNORECASE):
            flush()
            text(_recap_section("Epic close-out", epic_entries, canonical_names=canonical_names, tasks=tasks))
            epic_entries = None
            reset_run()

        if _is_phase_marker(e):
            flush()
            if phase_entries and phase_label:
                text(_recap_section(f"Phase {_md_escape(phase_label)} close-out", phase_entries, canonical_names=canonical_names, tasks=tasks))
            phase_label = re.sub(r"^phase\s+", "", e.cmd, flags=re.IGNORECASE).strip()
            phase_entries = []
            start = [f"## Phase {_md_escape(phase_label)} starts"]
            goal = _md_escape(_clean_message(_first_line(e.body)))
            if goal:
                start += ["", goal]
            text("\n".join(start))
            reset_run()

        entry_date = _entry_date(e)
        if entry_date and entry_date != heading_date:
            level = date_heading_level if date_heading_level is not None else (3 if phase_label is not None else 2)
            flush()
            text(_date_heading(entry_date, level))
            heading_date = entry_date

        segment.append(e)
        if _is_handoff(e):
            # Break the diagram at every handoff; its message is the summary.
            flush()
            names = canonical_names
            sender = _md_escape(names.get(e.persona.strip().casefold(), _display_name(e.persona)))
            to = ", ".join(
                _md_escape(names.get(r.strip().casefold(), _display_name(r)))
                for r in e.to.split(",") if r.strip()
            )
            ids = _task_ids(e, tasks)[:1]
            if ids:
                text("\n".join([f"**{sender} → {to}**", ""] + _task_lines(ids, tasks)))
            else:
                msg = _md_escape(_clean_message(_first_line(e.body), max_len=SUMMARY_MAX_LEN))
                text(f"**{sender} → {to}**: {msg}" if msg else f"**{sender} → {to}**")
        if not _is_phase_marker(e):
            phase_entries.append(e)
        close_kind = _loop_close_kind(e)
        if re.fullmatch(r"plan\s+epic", e.cmd.strip(), re.IGNORECASE):
            epic_entries = [e]
        elif epic_entries is not None:
            epic_entries.append(e)
        if close_kind:
            flush()
            if close_kind == "Sprint" and phase_entries and phase_label:
                text(_recap_section(f"Phase {_md_escape(phase_label)} close-out", phase_entries[:-1], canonical_names=canonical_names, tasks=tasks))
                phase_entries = []
                phase_label = None
            summary_entries = (epic_entries or [e]) if close_kind == "Epic" else [e]
            text(_recap_section(f"{close_kind} close-out", summary_entries, canonical_names=canonical_names, tasks=tasks))
            if close_kind == "Epic":
                epic_entries = None
            reset_run()

    flush()
    if phase_entries and phase_label:
        text(_recap_section(f"Phase {_md_escape(phase_label)} so far", phase_entries, canonical_names=canonical_names, tasks=tasks))
    return blocks


def load_tasks(path, out_dir=None):
    """Task board summaries {ID: (done, title, link)} for the project holding `path`, or {}.

    `link` is the task file's path relative to `out_dir` (default: the directory
    of `path`), so it works from the diagram file that will be written there.
    """
    try:
        from ._task_board import task_summaries
    except ImportError:
        from _task_board import task_summaries
    for parent in Path(path).resolve().parents:
        if (parent / "agents").is_dir() and (parent / "task.md").is_file():
            found = task_summaries(parent)
            base = Path(out_dir).resolve() if out_dir is not None else Path(path).resolve().parent
            return {
                task_id: (done, title, Path(os.path.relpath(parent / rel, base)).as_posix())
                for task_id, (done, title, rel) in found.items()
            }
    return {}


def render(chat_text, include_builds=False, tasks=None):
    """Render a full CHAT.diagram.md file (header, fenced mermaid blocks, phase recap sections) from CHAT.md text."""
    parts = [FILE_HEADER]
    for kind, body in build_blocks(parse_entries(chat_text), include_builds=include_builds, tasks=tasks):
        parts.append(f"```mermaid\n{body}\n```" if kind == "diagram" else body)
    return "\n\n".join(parts) + "\n"


def regenerate(chat_file, diagram_file, include_builds=False):
    """Read chat_file and (re)write diagram_file. Used as a post-write hook by chat.py.

    The diagram is written to a temp file and renamed over diagram_file, never
    truncated in place: on Windows, truncating a file that Defender, the search
    indexer or a previewer has mapped fails with [Errno 22], whereas the rename
    is retried until that holder lets go.
    """
    chat_file, diagram_file = Path(chat_file), Path(diagram_file)
    text = chat_file.read_text(encoding="utf-8")
    write_text_safely(diagram_file, render(text, include_builds=include_builds, tasks=load_tasks(chat_file, diagram_file.parent)))


def main():
    from ._common import EXIT_CODES_EPILOG

    parser = argparse.ArgumentParser(
        prog="bobp chat-diagram",
        description="Render agents/CHAT.md as a Mermaid sequence diagram",
        epilog=EXIT_CODES_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--chat-file", default=None, help="Path to CHAT.md (default: agents/CHAT.md)")
    parser.add_argument("--out", default=None, help="Output path (default: agents/CHAT.diagram.md)")
    parser.add_argument("--include-builds", action="store_true", help="Include 'make' build-status entries")
    parser.add_argument("--print", dest="print_only", action="store_true", help="Print to stdout instead of writing a file")
    args = parser.parse_args()

    if args.chat_file is None or args.out is None:
        agents_dir = find_project_root() / "agents"
        args.chat_file = args.chat_file or str(agents_dir / "CHAT.md")
        args.out = args.out or str(agents_dir / "CHAT.diagram.md")

    chat_path = Path(args.chat_file)
    if not chat_path.is_file():
        print(f"Error: Could not find {chat_path}")
        sys.exit(1)

    output = render(chat_path.read_text(encoding="utf-8"), include_builds=args.include_builds, tasks=load_tasks(chat_path, Path(args.out).parent))

    if args.print_only:
        print(output)
        return

    out_path = Path(args.out)
    out_path.write_text(output, encoding="utf-8", newline="\n")
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    main()
