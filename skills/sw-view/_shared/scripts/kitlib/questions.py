"""What a question's file offers a reader: its lettered options and the suggested answer.

sw-craft writes both when it asks (`record.py q new --option … --default B --default-why …`);
the console's answer form shows them. The suggestion is only a pick: it is never applied.
"""

from __future__ import annotations

import re
from typing import Any

_OPTION_LINE = re.compile(r"^-?\s*([A-Z])\)\s+(.+)$")
_SUGGESTED = re.compile(r"^Suggested answer \(not applied\):\s*(.+?)\s*$")
_WHY = re.compile(r"\s+Why:\s*(.+?)\.?$")


def suggestion_line(default: str, why: str, options: list[str]) -> str:
    """`Suggested answer (not applied): B) Only above €100. Why: …` — a pick, never applied.

    A default that names an option (its letter, or its exact text) is written with the letter, so
    a reader can mark that option as the suggested one.
    """
    text = " ".join(default.split()).rstrip(".")
    if not text:
        return ""
    letters = [chr(ord("A") + i) for i in range(len(options))]
    for letter, option in zip(letters, options, strict=True):
        if text in (letter, f"{letter})") or text.casefold() == option.strip().casefold():
            text = f"{letter}) {option.strip()}"
            break
    line = f"Suggested answer (not applied): {text}."
    reason = " ".join(why.split()).rstrip(".")
    return f"{line} Why: {reason}." if reason else line


def question_choices(body: str) -> dict[str, Any]:
    """What a question's file offers: its options (`A) …`), the suggested letter, and why.

    ``suggested`` is the letter of the suggested option, or the suggestion's own words when it
    names no option; ``why`` is the reason given with it. Both are None when there is none.
    """
    listed: list[str] = []  # under `## Options`
    loose: list[str] = []  # anywhere: older files list options without the heading
    has_section = False
    suggested = why = None
    in_options = False
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            in_options = stripped == "## Options"
            has_section = has_section or in_options
            continue
        found = _OPTION_LINE.match(stripped)
        if found:
            option = f"{found.group(1)}) {found.group(2).strip()}"
            (listed if in_options else loose).append(option)
            continue
        hit = _SUGGESTED.match(stripped)
        if hit:
            text = hit.group(1)
            reason = _WHY.search(text)
            if reason:
                why = reason.group(1).strip() or None
                text = text[: reason.start()]
            text = text.strip().rstrip(".")
            letter = re.match(r"^([A-Z])\)", text)
            suggested = letter.group(1) if letter else (text or None)
    return {"options": listed if has_section else loose, "suggested": suggested, "why": why}
