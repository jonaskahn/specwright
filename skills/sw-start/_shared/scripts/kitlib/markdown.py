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


def ac_blocks(section: Section | None) -> dict[str, AcBlock]:
    """Parse '### AC-001-1 — title' blocks from an acceptance criteria section."""
    blocks: dict[str, AcBlock] = {}
    current: AcBlock | None = None
    if section is None:
        return blocks
    for number, line in section.lines:
        match = _AC_HEADING.match(line)
        if match:
            current = AcBlock(match.group(1), number, (match.group(2) or "").strip(), "")
            blocks[current.id] = current
        elif current is not None:
            current.text += line + "\n"
    return blocks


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
