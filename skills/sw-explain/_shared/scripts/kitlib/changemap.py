"""What a change to a shared part reaches: the table in `docs/architecture.md`.

The skeleton of an app builds the parts that many features use. A row says what else to check
when one of them changes. It names code only: how something looks stands in `DESIGN.md`.
"""

from __future__ import annotations

import re
from pathlib import Path

from kitlib import repopaths, tables

HEADING = "What a change reaches"
COLUMNS = ("If you change", "Also check", "Not touched")
FILE = "docs/architecture.md"
EMPTY = "No shared part has a row yet."
INTRO = (
    "Look here before you change a part that two or more features use. Add, correct or remove "
    "its row in the same change."
)


def place() -> list[str]:
    """The section before there is anything to list."""
    return [f"## {HEADING}", "", INTRO, "", EMPTY, ""]


def section(text: str) -> str | None:
    """The body of the section; None when the file has none."""
    found = re.search(rf"^## {re.escape(HEADING)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return found.group(1) if found else None


def rows(text: str) -> list[list[str]]:
    """The rows of the map: part, what to check, what is not touched."""
    table = tables.parse(section(text) or "").table
    if table is None:
        return []
    return [(list(row) + ["", "", ""])[:3] for row in table.rows]


def read(folder: Path) -> str:
    path = folder / FILE
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def paths(cell: str) -> list[str]:
    """The paths one cell names."""
    return [item.text for item in repopaths.named(cell)]
