"""The implementation plan (`plans/FEAT-NNN/FEAT-NNN.plan.md`): one parser for every reader.

A plan is written for a builder agent that starts with no context. It states each fact once
and points to the rest by ID, so nothing is read twice:

    ## Context            read once: approach, files to read first, commands, shared shapes,
                          and the BR/NFR IDs that constrain the work
    ## Feature DoD        when the whole feature is done
    ## Design docs        UI work only: the docs/design/ files the tasks add or update
    ## Open Dev questions None, or Q records that must be answered first
    ### TASK-NNN-k — …    one section per planned task: Files, Change, Tests

What a task must achieve (Do, Done when, Stop and ask if) lives in the tasks file and the
acceptance criteria in the feature. The plan never copies them; the prompt joins them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from kitlib import frontmatter, markdown, paths

SECTIONS = ("Context", "Feature DoD", "Open Dev questions")
DESIGN_SECTION = "Design docs"
CONTEXT_FIELDS = ("Approach", "Read first", "Commands")
CONTEXT_OPTIONAL = ("Shared shapes", "Rules")
TASK_FIELDS = ("Files", "Change", "Tests")

_FILE_ITEM = re.compile(
    r"^`?(?P<path>[^`()\s][^`()]*?)`?\s*(?:\((?P<mark>new|changed|deleted)\))?$"
)
_SEPARATORS = re.compile(r"\s+·\s+|\s*;\s*|,\s+")


@dataclass
class TaskPlan:
    id: str
    line: int  # file line of the heading
    fields: dict[str, str] = field(default_factory=dict)
    text: str = ""
    files: list[tuple[str, str]] = field(default_factory=list)  # (path, new|changed|deleted)
    files_line: int = 0

    def touches(self) -> list[str]:
        """Paths in the old `Touches` notation: `new:<path>` for a file the task creates."""
        return [f"new:{p}" if mark == "new" else p for p, mark in self.files]


@dataclass
class Plan:
    path: Path
    fm: dict
    body: str
    sections: dict[str, markdown.Section]
    tasks: dict[str, TaskPlan]
    error: str | None = None

    def section_text(self, name: str) -> str:
        sec = self.sections.get(name)
        return "\n".join(line for _, line in sec.lines).strip() if sec else ""

    def context_field(self, name: str) -> str:
        sec = self.sections.get("Context")
        for _, line in sec.lines if sec else []:
            if line.strip().startswith(f"{name}:"):
                return line.split(":", 1)[1].strip()
        return ""


def parse_files(value: str) -> list[tuple[str, str]]:
    """`a.py (new) · b.py (changed)` → [("a.py", "new"), ("b.py", "changed")]."""
    out = []
    for item in _SEPARATORS.split(value.strip()):
        item = item.strip()
        if not item or item.lower().startswith(("none", "unknown")):
            continue
        match = _FILE_ITEM.match(item)
        if match:
            out.append((match.group("path").strip(), match.group("mark") or "changed"))
    return out


def _fields(section: markdown.Section, names: tuple[str, ...]) -> dict[str, str]:
    """`Name: value` lines, with indented or numbered continuation lines joined to the value."""
    out: dict[str, str] = {}
    current = None
    for _, line in section.lines:
        stripped = line.strip()
        head = stripped.split(":", 1)[0] if ":" in stripped else ""
        if head in names:
            current = head
            out.setdefault(head, stripped.split(":", 1)[1].strip())
        elif current and stripped and (line[:1] in " \t" or re.match(r"^\d+[.)]\s", stripped)):
            out[current] = (out[current] + "\n" + stripped).strip()
        elif stripped:
            current = None
    return out


def parse(path: Path) -> Plan | None:
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    first = parsed.body_line or 1
    sections = markdown.sections(parsed.body, first_line=first)
    tasks: dict[str, TaskPlan] = {}
    for sec in markdown.iter_sections(parsed.body, level=3, first_line=first):
        key = sec.name.split()[0] if sec.name else ""
        if not key.startswith("TASK-") or key in tasks:
            continue
        fields = _fields(sec, TASK_FIELDS)
        plan = TaskPlan(
            key,
            sec.line,
            fields,
            "\n".join(line for _, line in sec.lines).strip(),
            parse_files(fields.get("Files", "")),
        )
        for number, line in sec.lines:
            if line.strip().startswith("Files:"):
                plan.files_line = number
                break
        tasks[key] = plan
    return Plan(path, parsed.fm or {}, parsed.body, sections, tasks, parsed.error)


def load_all(base: Path, feat: str) -> list[Plan]:
    """Every plan of a feature (whole feature, one task, a set of tasks), whole-feature first."""
    whole = paths.plan_file(base, feat)
    found = [p for p in paths.plans_of(base, feat) if p != whole]
    plans = [parse(p) for p in ([whole] if whole.is_file() else []) + found]
    return [p for p in plans if p is not None]


def load(base: Path, feat: str) -> Plan | None:
    """The feature's plans read as one: every task section, wherever its plan file lies.

    Shared sections (Context, Feature DoD) come from the first plan that has them. `path`, `fm`
    and `body` are the first plan's. A task planned in two files keeps its first section.
    """
    plans = load_all(base, feat)
    if not plans:
        return None
    first = plans[0]
    sections = dict(first.sections)
    tasks = dict(first.tasks)
    error = first.error
    for other in plans[1:]:
        for name, section in other.sections.items():
            sections.setdefault(name, section)
        for tid, task in other.tasks.items():
            tasks.setdefault(tid, task)
        error = error or other.error
    return Plan(first.path, first.fm, first.body, sections, tasks, error)


def task_files(base: Path, feat: str) -> dict[str, list[str]]:
    """Task ID → the files its plan section names (`new:` marks a created file)."""
    plan = load(base, feat)
    return {tid: tp.touches() for tid, tp in (plan.tasks if plan else {}).items()}
