"""What a change request asks of each story, and writing it into the story's text.

A Delta row names one or more targets and an action (kitlib/changes.py):

    reword   replace the words under Was with the words under Now, in the criteria, rules and
             NFR lines the row names, or in the whole story (`all`)
    change   a criterion takes the new text written under Delta criteria and keeps its ID
    add      a new criterion; it takes the story's next free number
    remove   a criterion is withdrawn and leaves a tombstone
    keep     named only to say it stays

`rows` reads the table into one `Row` per story, `rewrite` returns the story's new body. Nothing
here writes a file: changes.py decides when the text lands.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from kitlib import frontmatter, markdown, paths

ACTIONS = ("reword", "add", "change", "remove", "keep")
ALL = "all"
NEW = "new"
# Sections that record how the story came to be; a reworded story keeps its history as it was.
HISTORY = ("Decisions", "Tasks", "DoR checklist", "Sources")

_FEAT = re.compile(r"\bFEAT-\d{3,}\b")
_TARGET = re.compile(r"\bAC-\d{3,}-\d+\b|\bBR-\d+\b|\bNFR-[A-Z0-9]+-\d+\b|\bNFR-\d+\b")
_QUOTED = re.compile(r"^([\"“`'‘])(.*)([\"”`'’])$", re.S)
_RULE = re.compile(r"^\s*[-*]\s+(?:\*\*)?((?:BR|NFR)-[A-Z0-9-]*\d+)\b")
_CR_AC_HEADING = re.compile(r"^### +CR-\d{3}-AC-\d+\b\s*(?:[—–-]+\s*(.*))?$")
_CHANGES = re.compile(r"^\s*Changes\s*:", re.I)


@dataclass
class Row:
    """One Delta row for one story."""

    feat: str
    action: str
    targets: list[str]
    was: str = ""
    now: str = ""
    source: str = ""
    problems: list[str] = field(default_factory=list)


@dataclass
class Rewritten:
    body: str
    added: dict[str, str] = field(default_factory=dict)  # delta criterion -> its new AC ID
    problems: list[str] = field(default_factory=list)


def item_ids(text: str) -> list[str]:
    """The criteria, rules and NFRs a line of text names."""
    return _TARGET.findall(text)


def unquote(cell: str) -> str:
    match = _QUOTED.match(cell.strip())
    return match.group(2) if match else cell.strip()


def story_body(base: Path, feat: str) -> str:
    doc = paths.feature_doc(base, feat)
    return frontmatter.parse(doc.read_text(encoding="utf-8")).body if doc.is_file() else ""


# ---- where a target stands in a story -------------------------------------------------------


def _criteria(body: str):
    return markdown.sections(body).get("Acceptance criteria")


def spans(body: str) -> dict[str, list[int]]:
    """Each criterion, rule and NFR of a story with the numbers of the lines that hold it."""
    found: dict[str, list[int]] = {}
    section = _criteria(body)
    tables = {n: t for t in markdown.ac_tables(section) for n, _, _ in t.rows}
    current: list[int] | None = None
    blocks = {b.line: b for b in markdown.ac_blocks(section).values()}
    for number, line in section.lines if section else []:
        if number in blocks:
            current = found.setdefault(blocks[number].id, [])
            current.append(number)
            if number in tables:
                # The steps a table's rows share are part of each of its criteria.
                table = tables[number]
                current += [n for n, _ in table.lead] + [table.line]
                current = None
        elif line.startswith("#") or line.lstrip().startswith(("|", "~~")):
            current = None
        elif current is not None:
            current.append(number)
    for name in ("Business rules", "Non-functional"):
        current = None
        for number, line in markdown.sections(body).get(name, markdown.Section("", 0)).lines:
            rule = _RULE.match(line)
            if rule:
                current = found.setdefault(rule.group(1), [])
            elif re.match(r"^\s*[-*]\s", line) and not line.startswith("  "):
                current = None
            if current is not None:
                current.append(number)
    return found


def open_lines(body: str) -> list[int]:
    """Every line outside the sections that keep a story's history."""
    return [
        number
        for section in markdown.iter_sections(body)
        if section.name not in HISTORY
        for number, _ in section.lines
    ]


def holding(body: str, words: str) -> list[str]:
    """The criteria, rules and NFRs of a story whose text holds `words`."""
    lines = body.splitlines()
    return [
        item
        for item, numbers in spans(body).items()
        if any(words in lines[number - 1] for number in numbers)
    ]


def mentions(base: Path, words: str) -> list[str]:
    """Every live story of the project whose text holds `words`."""
    found = []
    for doc in paths.feature_docs(base):
        parsed = frontmatter.parse(doc.read_text(encoding="utf-8"))
        if str((parsed.fm or {}).get("status")) in ("withdrawn", "superseded"):
            continue
        lines = parsed.body.splitlines()
        if any(words in lines[number - 1] for number in open_lines(parsed.body)):
            found.append(doc.name.split(".")[0])
    return sorted(found)


# ---- reading the table ----------------------------------------------------------------------


def _story_of(target: str, named: list[str], affects: list[str], bodies: dict[str, str]) -> str:
    if target.startswith("AC-"):
        return f"FEAT-{target.split('-')[1]}"
    pool = named or affects
    if len(pool) == 1:
        return pool[0]
    return next((feat for feat in pool if target in spans(bodies.get(feat, ""))), "")


def rows(raw: list[dict[str, str]], affects: list[str], bodies: dict[str, str]) -> list[Row]:
    """The Delta table by story. `raw` is changes.delta_rows, `affects` the stories in order."""
    out: list[Row] = []
    for cells in raw:
        cell = cells.get("target", cells.get("criteria", "")).strip()
        was, now = unquote(cells.get("was", "")), unquote(cells.get("now", ""))
        action = cells.get("action", "").strip().lower() or ("reword" if was else "")
        source = cells.get("source", "")
        named = _FEAT.findall(cells.get("story", ""))
        common = {"was": was, "now": now, "source": source}
        targets = _TARGET.findall(cell)
        if targets:
            by_story: dict[str, list[str]] = {}
            for target in targets:
                by_story.setdefault(_story_of(target, named, affects, bodies), []).append(target)
            for feat, mine in by_story.items():
                row = Row(feat, action, mine, **common)
                if not feat:
                    row.problems.append(f"{', '.join(mine)}: no story of this change states it")
                elif named and feat not in named:
                    row.problems.append(f"{', '.join(mine)}: not a criterion of {named[0]}")
                out.append(row)
            continue
        kind = ALL if cell.lower() == ALL else NEW if cell.lower() in (NEW, "-", "") else cell
        stories = named or (affects if len(affects) == 1 or kind == ALL else [])
        if not stories:
            row = Row("", action, [kind], **common)
            row.problems.append(f"{kind}: name the story in a Story column (FEAT-NNN)")
            out.append(row)
        out += [Row(feat, action, [kind], **common) for feat in stories]
    return out


def reworded(row: Row, body: str, words: str | None = None) -> list[str]:
    """The items a row reaches in its story; `words` is what an `all` row looks for."""
    return holding(body, words or row.was) if ALL in row.targets and row.was else row.targets


# ---- writing it -----------------------------------------------------------------------------


def _step_text(text: str) -> str:
    return "\n".join(ln for ln in text.splitlines() if not _CHANGES.match(ln)).strip()


def reword(body: str, row: Row) -> tuple[str, list[str]]:
    lines = body.splitlines()
    if ALL in row.targets:
        reach = open_lines(body)
        missing = [] if any(row.was in lines[n - 1] for n in reach) else [ALL]
    else:
        found = spans(body)
        missing = [
            t for t in row.targets if not any(row.was in lines[n - 1] for n in found.get(t, []))
        ]
        reach = [n for t in row.targets for n in found.get(t, [])]
    for number in set(reach):
        lines[number - 1] = lines[number - 1].replace(row.was, row.now)
    problems = [
        f"{row.feat} {t}: does not say {row.was!r}, so there is nothing to reword" for t in missing
    ]
    return "\n".join(lines) + ("\n" if body.endswith("\n") else ""), problems


def _cut(body: str, target: str, instead: list[str]) -> tuple[str, bool]:
    """Take a criterion out of the text and put `instead` in its place; False when it was a table
    row, whose replacement goes to the end of the section."""
    section = _criteria(body)
    block = markdown.ac_blocks(section)[target]
    lines = body.splitlines()
    if not block.row:
        numbers = spans(body)[target]
        first, last = numbers[0], numbers[-1]
        while last > first and not lines[last - 1].strip():
            last -= 1
        lines[first - 1 : last] = instead
        return "\n".join(lines) + "\n", True
    table = next(
        t for t in markdown.ac_tables(section) if any(n == block.line for n, _, _ in t.rows)
    )
    gone = {block.line}
    if len(table.rows) == 1:  # its last row: the table and the steps above it go too
        gone |= {table.line, table.line + 1, *(n for n, _ in table.lead)}
    kept = [line for number, line in enumerate(lines, 1) if number not in gone]
    return "\n".join(kept) + "\n", False


def _append(body: str, text: list[str]) -> str:
    """Add lines at the end of the Acceptance criteria section."""
    section = _criteria(body)
    lines = body.splitlines()
    end = section.lines[-1][0] if section.lines else section.line
    while end > section.line and not lines[end - 1].strip():
        end -= 1
    lines[end:end] = ["", *text]
    if end + len(text) + 1 < len(lines) and lines[end + len(text) + 1].strip():
        lines.insert(end + len(text) + 1, "")
    return "\n".join(lines) + "\n"


def _next_number(body: str, feat: str) -> int:
    section = _criteria(body)
    held = [*markdown.ac_blocks(section), *markdown.ac_tombstones(section)]
    return max((int(ac.rsplit("-", 1)[1]) for ac in held), default=0) + 1


def rewrite(body: str, feat: str, wanted: list[Row], criteria: dict, cr: str) -> Rewritten:
    """The story's body with its rows applied. `criteria` is changes.criteria of the request.

    Rewording comes first, so a criterion that is also changed ends as the change says."""
    out = Rewritten(body)
    mine = [row for row in wanted if row.feat == feat]
    for row in [r for r in mine if r.action == "reword"]:
        out.body, problems = reword(out.body, row)
        out.problems += problems
    if _criteria(out.body) is None and any(r.action != "reword" for r in mine):
        out.problems.append(f"{feat}: no Acceptance criteria section")
        return out
    for row in mine:
        for target in row.targets:
            if row.action not in ("change", "remove"):
                continue
            if target not in markdown.ac_blocks(_criteria(out.body)):
                out.problems.append(f"{target}: not an active criterion of {feat}")
                continue
            if row.action == "remove":
                text = [f"~~{target}~~ withdrawn, {cr}"]
            else:
                item = next((c for c in criteria.values() if c.changes == target), None)
                if item is None:
                    continue
                text = [f"### {target} — {item.title}", *_step_text(item.text).splitlines()]
            out.body, placed = _cut(out.body, target, text)
            if not placed:
                out.body = _append(out.body, text)
    adds = [row for row in mine if row.action == "add"]
    fresh = [c for c in criteria.values() if c.changes == NEW and (c.story or feat) == feat]
    for item in fresh if adds else []:
        ac = f"AC-{feat.split('-')[1]}-{_next_number(out.body, feat)}"
        out.added[item.id] = ac
        out.body = _append(
            out.body, [f"### {ac} — {item.title}", *_step_text(item.text).splitlines()]
        )
    return out
