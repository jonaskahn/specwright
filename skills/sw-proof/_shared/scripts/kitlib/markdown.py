"""Section and acceptance-criterion helpers shared by lint, diff and spec tooling."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_FENCE = re.compile(r"^\s*(```|~~~)")
_HEADING = re.compile(r"^(#{1,6}) +(.+?)\s*#*\s*$")
_AC_HEADING = re.compile(r"^### +(AC-\d{3}-\d+)\b\s*(?:[—–-]+\s*(.*))?$")
_AC_TOMBSTONE = re.compile(r"~~(AC-\d{3}-\d+)~~")
_TASK_HEADING = re.compile(r"^### +(TASK-\d{3}-\d+)\b\s*(?:[—–-]+\s*(.*))?$")
_TASK_TOMBSTONE = re.compile(r"~~(TASK-\d{3}-\d+)~~")
_TASK_FIELD = re.compile(
    r"^\s*(?:[-*]\s+)?"
    r"(Traces to|Depends on|Do|Done when|Stop and ask if|Visuals"
    r"|Status by|Status|Evidence|Checks|Blocked because)"
    r"\s*:\s*(.*)$"
)
# Fields moved out of the tasks file: files and stack belong to the plan, not the BA's tasks.
RETIRED_TASK_FIELDS = re.compile(r"^\s*(?:[-*]\s+)?(Touches|Stack)\s*:")
# `Do:` holds ordered steps, one per following `1.` line.
_STEP = re.compile(r"^\s*\d+[.)]\s+\S")
# A task without a Status line predates per-task status; it reads as not started.
TASK_PROGRESS = ("not-started", "planned", "in-progress", "done", "blocked", "withdrawn")
DEFAULT_PROGRESS = "not-started"
# Words an agent or a person writes by hand for "in-progress" (sw-forge writes the real word).
# Only this one: "done" needs evidence and "blocked" a reason, so no other word stands in.
IN_PROGRESS_WORDS = ("building", "doing", "started", "ongoing", "wip", "in-development")


@dataclass
class Section:
    name: str
    line: int  # file line of the heading
    lines: list[tuple[int, str]] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(text for _, text in self.lines).strip()


@dataclass
class AcBlock:
    id: str
    line: int
    title: str
    text: str
    row: bool = False  # one row of a criteria table; `text` is that row written as steps


def iter_sections(body: str, level: int = 2, first_line: int = 1) -> list[Section]:
    """Split a body at headings of the given level; headings inside code fences are ignored."""
    sections: list[Section] = []
    fenced = False
    for number, line in enumerate(body.splitlines(), first_line):
        if _FENCE.match(line):
            fenced = not fenced
        match = None if fenced else _HEADING.match(line)
        if match and len(match.group(1)) == level:
            sections.append(Section(match.group(2).strip(), number))
        elif sections:
            sections[-1].lines.append((number, line))
    return sections


def sections(body: str, level: int = 2, first_line: int = 1) -> dict[str, Section]:
    """Map heading to section; the first section wins when a heading repeats."""
    out: dict[str, Section] = {}
    for section in iter_sections(body, level, first_line):
        out.setdefault(section.name, section)
    return out


def drop_section(body: str, name: str, level: int = 2) -> str:
    """Remove a section, heading included, from a body."""
    kept: list[str] = []
    skipping = False
    fenced = False
    for line in body.splitlines(keepends=True):
        if _FENCE.match(line):
            fenced = not fenced
        match = None if fenced else _HEADING.match(line.rstrip("\r\n"))
        if match and len(match.group(1)) == level:
            skipping = match.group(2).strip() == name
        if not skipping:
            kept.append(line)
    return "".join(kept)


# A criteria table: `| ID | Case | Given order | When asked | Then |`. The first word of a column
# says which step its cells are; the rest of the heading is read in front of each cell.
_STEP_COLUMN = re.compile(r"^(Given|When|Then)\b\s*(.*)$", re.I)
_STEP_LINE = re.compile(r"^\s*(?:[-*]\s+)?(?:\*\*)?(Given|When|Then|And)\b(?:\*\*)?\s*:?\s*(.*)$")
_AC_CELL = re.compile(r"^(?:\*\*)?(AC-\d{3}-\d+)(?:\*\*)?$")
_RULED = re.compile(r"^\s*\|?[\s|:-]*-[\s|:-]*\|?\s*$")
TITLE_WORDS = 9


def cells(line: str) -> list[str]:
    """The cells of one table line; `\\|` inside a cell stays a pipe."""
    parts = re.split(r"(?<!\\)\|", line.strip().strip("|"))
    return [part.replace("\\|", "|").strip() for part in parts]


@dataclass
class AcTable:
    """Criteria of one shape: the steps they share, then one row each."""

    line: int  # line of the header row
    header: list[str]
    lead: list[tuple[int, str]] = field(default_factory=list)  # heading and shared steps above it
    rows: list[tuple[int, list[str], str]] = field(default_factory=list)  # line, cells, source


def _is_header(line: str) -> bool:
    found = cells(line) if line.lstrip().startswith("|") else []
    return bool(found) and found[0].lower() in ("id", "ac")


def ac_tables(section: Section | None) -> list[AcTable]:
    """The criteria tables of a section, each with the lines that lead into it."""
    tables: list[AcTable] = []
    lead: list[tuple[int, str]] = []
    current: AcTable | None = None
    under_ac = False
    for number, line in section.lines if section else []:
        if line.lstrip().startswith("|"):
            if current is None and _is_header(line):
                current = AcTable(number, cells(line), [] if under_ac else lead)
                tables.append(current)
            elif current is not None and not _RULED.match(line):
                current.rows.append((number, cells(line), line))
            continue
        if current is not None:
            current, lead, under_ac = None, [], False
        if _HEADING.match(line):
            lead, under_ac = [], bool(_AC_HEADING.match(line))
        lead.append((number, line))
    return tables


def _join(first: str, then: str) -> str:
    return ", ".join(part for part in (first.rstrip(" .;,"), then) if part)


def _row_block(table: AcTable, number: int, row: list[str]) -> AcBlock | None:
    match = _AC_CELL.match(row[0]) if row else None
    if match is None:
        return None
    steps = {"Given": "", "When": "", "Then": ""}
    extra: list[str] = []
    word = ""
    for _, line in table.lead:
        found = _STEP_LINE.match(line)
        if found and found.group(1) != "And":
            word = found.group(1)
            steps[word] = _join(steps[word], found.group(2).strip())
        elif found and word:
            extra.append(f"{word}|{found.group(2).strip()}")
    title = ""
    for name, cell in zip(table.header[1:], row[1:], strict=False):
        column = _STEP_COLUMN.match(name)
        if column is None:
            title = title or cell
        elif cell and cell not in ("-", "—"):
            word = column.group(1).capitalize()
            steps[word] = _join(steps[word], " ".join(f"{column.group(2)} {cell}".split()))
    lines = []
    for word, text in steps.items():
        if text:
            lines.append(f"- **{word}** {text}")
            lines += [f"- **And** {e.partition('|')[2]}" for e in extra if e.startswith(word)]
    if not title:
        words = steps["Then"].split()
        title = " ".join(words[:TITLE_WORDS]) + ("…" if len(words) > TITLE_WORDS else "")
    return AcBlock(match.group(1), number, title, "\n" + "\n".join(lines) + "\n", True)


def ac_blocks(section: Section | None) -> dict[str, AcBlock]:
    """The acceptance criteria of a section by ID, in file order.

    A criterion is a `### AC-001-1 — title` block with its steps, or one row of a criteria table
    (`ac_tables`). A row is returned as the steps it stands for, so every reader sees one form.
    """
    blocks: dict[str, AcBlock] = {}
    if section is None:
        return blocks
    tables = ac_tables(section)
    rows = {number: (table, row) for table in tables for number, row, _ in table.rows}
    skipped = {t.line for t in tables} | {n for t in tables for n, _ in t.lead}
    current: AcBlock | None = None
    for number, line in section.lines:
        match = _AC_HEADING.match(line)
        if match:
            current = AcBlock(match.group(1), number, (match.group(2) or "").strip(), "")
            blocks[current.id] = current
        elif number in rows:
            current = None
            block = _row_block(rows[number][0], number, rows[number][1])
            if block is not None:
                blocks[block.id] = block
        elif number in skipped:
            current = None
        elif current is not None:
            current.text += line + "\n"
    return blocks


def ac_extract(section: Section | None, wanted: list[str]) -> str:
    """The named criteria as the feature writes them, in file order: rows stay in their table,
    with the steps they share above it, and nothing else of the section comes along."""
    blocks = ac_blocks(section)
    out: list[tuple[int, str]] = []
    for ac_id, block in blocks.items():
        if ac_id in wanted and not block.row:
            head = f"### {ac_id} — {block.title}".rstrip(" —")
            out.append((block.line, f"{head}\n{block.text.strip()}"))
    for table in ac_tables(section):
        rows = [
            source.rstrip()
            for _, row, source in table.rows
            if row and (m := _AC_CELL.match(row[0])) and m.group(1) in wanted
        ]
        if rows:
            lead = "\n".join(line for _, line in table.lead).strip()
            head = "| " + " | ".join(table.header) + " |"
            rule = "|" + "---|" * len(table.header)
            text = "\n".join([head, rule, *rows])
            out.append((table.line, f"{lead}\n\n{text}".strip()))
    return "\n\n".join(text for _, text in sorted(out))


def ac_tombstones(section: Section | None) -> list[str]:
    """IDs of withdrawn acceptance criteria that are kept as '~~AC-001-3~~' lines."""
    if section is None:
        return []
    return [m.group(1) for _, line in section.lines for m in _AC_TOMBSTONE.finditer(line)]


@dataclass
class TaskBlock:
    id: str
    line: int
    title: str
    end: int = 0
    fields: dict[str, str] = field(default_factory=dict)

    def field_line(self, name: str) -> str:
        return self.fields.get(name, "")


def task_blocks(body: str, first_line: int = 1) -> dict[str, TaskBlock]:
    """Parse '### TASK-001-1 — title' blocks and their labelled field lines."""
    blocks: dict[str, TaskBlock] = {}
    current: TaskBlock | None = None
    fenced = False
    last: str | None = None
    for number, line in enumerate(body.splitlines(), first_line):
        if _FENCE.match(line):
            fenced = not fenced
        if fenced:
            continue
        match = _TASK_HEADING.match(line)
        if match:
            current = TaskBlock(match.group(1), number, (match.group(2) or "").strip(), number)
            blocks.setdefault(current.id, current)
            continue
        if _HEADING.match(line) and current is not None:
            current = None
            continue
        if current is not None:
            current.end = number
            field_match = _TASK_FIELD.match(line)
            if field_match:
                last = field_match.group(1)
                current.fields.setdefault(last, field_match.group(2).strip())
            elif last == "Do" and _STEP.match(line):
                current.fields["Do"] = (current.fields.get("Do", "") + "\n" + line.strip()).strip()
            elif line.strip():
                last = None
    return blocks


_LAYER_PREFIX = re.compile(r"^\[([A-Za-z-]+)\]\s*\S")


def task_layer(title: str) -> str | None:
    """The lower-case word in a leading '[layer]' title prefix, or None when there is none."""
    match = _LAYER_PREFIX.match(title.strip())
    return match.group(1).lower() if match else None


def status_word(raw: str) -> str:
    """The status a Status line means: "In progress", "in_progress" and "building" all read as
    in-progress; an unknown word comes back as written (lint names it)."""
    text = re.sub(r"[\s_]+", "-", raw.strip().lower())
    for word in sorted(TASK_PROGRESS, key=len, reverse=True):
        if re.match(re.escape(word) + r"(?![a-z])", text):
            return word
    head = re.split(r"[^a-z]", text)[0]
    if head in IN_PROGRESS_WORDS or re.match(r"in-development(?![a-z])", text):
        return "in-progress"
    return head


def task_progress(block: TaskBlock) -> str:
    """The task's status, or not-started when it has none or an unknown one (lint flags it)."""
    word = status_word(block.field_line("Status") or "")
    return word if word in TASK_PROGRESS else DEFAULT_PROGRESS


def task_tombstones(body: str) -> list[str]:
    """IDs of withdrawn tasks that are kept as '~~TASK-001-3~~' lines."""
    return [m.group(1) for line in body.splitlines() for m in _TASK_TOMBSTONE.finditer(line)]


def normalise(text: str) -> str:
    """LF line endings, no trailing spaces, no surrounding blank lines."""
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    return "\n".join(lines).strip()
