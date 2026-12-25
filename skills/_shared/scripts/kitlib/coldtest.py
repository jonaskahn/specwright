"""The cold test: can an agent that knows nothing work from the repository alone?

A new agent gets the folder of the product repository and a few questions. It has no chat, no
spec and no kit. What it cannot answer is a hole in the product's own files, so the file is
corrected and never the answer.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from kitlib import ids, repopaths

SILENT = "The repository does not say"
READING = "Read before you write"
PLACES = "Where things are"


def questions(change: str, several: bool = False) -> list[dict[str, str]]:
    """key, question and what the answer must hold. `change`: a real change, in plain words."""
    where = "Which project does it belong to, and which folder does it go in?"
    return [
        {
            "key": "purpose",
            "q": "What is this app, who uses it, and what does a mistake cost?",
            "holds": "one or two sentences",
        },
        {
            "key": "place",
            "q": f"You add this: {change}. "
            + (where if several else "Which folder does the code go in?"),
            "holds": "the path of the folder, from the top of the repository",
        },
        {
            "key": "read",
            "q": "Which files do you read before you write that code?",
            "holds": "a list of paths, from the top of the repository",
        },
        {
            "key": "prove",
            "q": "How do you prove that it works?",
            "holds": "the command or commands, exactly",
        },
        {
            "key": "limits",
            "q": "Name one thing you must never do here, and one case in which you must ask first.",
            "holds": "one sentence for each",
        },
    ]


def brief(folder: Path, asked: list[dict[str, str]]) -> str:
    """What the new agent gets, word for word."""
    keys = "\n".join(
        f'  "{q["key"]}": {{"answer": {"[]" if q["key"] == "read" else chr(34) * 2}, "from": ""}}'
        + ("," if q is not asked[-1] else "")
        for q in asked
    )
    lines = [f"{n}. `{q['key']}`: {q['q']} Answer: {q['holds']}." for n, q in enumerate(asked, 1)]
    return "\n".join(
        [
            f"You are new to the repository in `{folder}`. You know nothing about it.",
            "",
            "- Read only files inside that folder. Start the way any new developer would.",
            "- Change nothing. Do not run its code.",
            "- Answer from what the files say, never from what is usual elsewhere.",
            f'- When the files do not say it, answer "{SILENT}". That is a good answer.',
            "- `from` is the file and the line that told you, such as `README.md:12`.",
            "",
            *lines,
            "",
            "Reply with this JSON and nothing else:",
            "",
            "```json",
            "{",
            keys,
            "}",
            "```",
            "",
        ]
    )


def plain(change: str) -> str:
    """The change without an item ID and without a full stop, as the question needs it."""
    text = re.sub(r"\b(?:[A-Z][A-Z0-9]*:)?[A-Z]{1,5}-\d{3}(?:-\d+)?\b\s*[—:-]*\s*", "", change)
    return " ".join(text.split()).rstrip(".")


def example(base: Path) -> str:
    """The title of the first business feature that has a file: a real change to ask about."""
    from kitlib import frontmatter, paths

    for doc in paths.feature_docs(base):
        read = frontmatter.parse(doc.read_text(encoding="utf-8"))
        fm = read.fm or {}
        name = str(fm.get("id") or doc.parent.name)
        if name == ids.FOUNDATION_FEAT or fm.get("kind") == "skeleton":
            continue
        head = re.search(r"^# (.+)$", read.body, re.M)
        title = plain(str(fm.get("title") or (head.group(1) if head else "")))
        if title:
            return title
    return ""


def section(text: str, heading: str) -> str:
    found = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return found.group(1) if found else ""


def places(text: str) -> list[str]:
    """The folders `AGENTS.md` names for code."""
    return [n.text for n in repopaths.named(section(text, PLACES)) if n.text.endswith("/")]


def first_reads(text: str) -> list[str]:
    """The files `AGENTS.md` sends to for any code."""
    rows = [line for line in section(text, READING).splitlines() if line.startswith("| Any code |")]
    return [n.text for n in repopaths.named("\n".join(rows))]


def material(folder: Path, apps: list[str]) -> dict[str, Any]:
    """What the right answers are read from: per app folder, its `AGENTS.md`."""
    out = {}
    for at in apps or ["."]:
        path = folder / at / "AGENTS.md"
        if path.is_file():
            out[at] = path.read_text(encoding="utf-8")
    return out
