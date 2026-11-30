"""The Purpose card of an idea brief: what Discover must settle, and the owner's agreement to it.

An agreement is bound to the brief's body hash (front matter excluded), like a story accept:
editing the brief afterwards makes it stale, and the split waits for a fresh one.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from kitlib import frontmatter, fsio, hashing, markdown, schema

FIELD = "purpose_agreed"
UNKNOWN = re.compile(
    r"\bunknown\b|<[^>]+>|\btbd\b|\bto be decided\b|\bnot (?:sure|decided)\b", re.I
)
# Vague words that may not close a question: an answer must say what was decided.
VAGUE = re.compile(
    r"^\s*(?:unknown|tbd|n/?a|not (?:sure|decided)(?: yet)?|later|whatever|"
    r"to be decided|dunno|no idea)[.!]?\s*$",
    re.I,
)
NONE_REASON = re.compile(r"^none\s*[—-]\s*\S", re.I)
# Sections the agreement does not cover: sw-shape fills the slices after the purpose is agreed.
UNHASHED = ("Proposed slices", "Proposed FEAT split")


def purpose_hash(text: str) -> str:
    """Hash of the brief body without the slicing sections, so shaping keeps the agreement."""
    parsed = frontmatter.parse(text)
    kept, skip = [], False
    for line in parsed.body.splitlines():
        if line.startswith("## "):
            skip = line[3:].strip() in UNHASHED
        if not skip:
            kept.append(line)
    return hashing.draft_hash("---\n---\n" + "\n".join(kept) + "\n")


RECOMMENDED = re.compile(r"analyst[- ]recommended|recommended by the analyst", re.I)


def brief_path(base: Path, idea: str) -> Path:
    return base / "01-analysis/ideas" / f"{idea}.md"


def _read(base: Path, idea: str) -> tuple[dict, str, str]:
    path = brief_path(base, idea)
    if not path.is_file():
        raise ValueError(f"{idea} has no brief in 01-analysis/ideas/")
    text = path.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    if parsed.error:
        raise ValueError(f"{idea}: {parsed.error}")
    return parsed.fm or {}, parsed.body, text


def _content(section) -> list[str]:
    if section is None:
        return []
    out = []
    for _, line in section.lines:
        text = line.strip()
        if text and not text.startswith(("<!--", "|---", "| ---")):
            out.append(text)
    return out


def _field(lines: list[str], name: str) -> str:
    for line in lines:
        match = re.match(rf"^[-*]\s*{name}\s*:\s*(.*)$", line, re.I)
        if match:
            return match.group(1).strip()
    return ""


def check(base: Path, idea: str, depth: str = "full") -> tuple[list[str], list[str]]:
    """Errors that hold the split, and warnings to discuss with the owner."""
    fm, body, _ = _read(base, idea)
    secs = markdown.sections(body)
    errors: list[str] = []
    warnings: list[str] = []
    card = _content(secs.get("Purpose card"))
    sentence = next((line for line in card if not line.startswith(("-", "*"))), "")
    if not sentence or UNKNOWN.search(sentence):
        errors.append("Purpose card: the first sentence is missing or still says Unknown")
    for name in ("Direction", "Appetite"):
        value = _field(card, name)
        if not value or UNKNOWN.search(value):
            errors.append(f"Purpose card: {name} is missing or Unknown")
    value = _field(card, "Value")
    if not value or UNKNOWN.search(value):
        errors.append(
            "Purpose card: Value (how it makes or saves money) is missing or Unknown; ask the user"
        )
    # Everything must be clear before the owner agrees: no Unknown or placeholder anywhere
    # in the brief (the slices and the list of open questions are filled later or by script).
    for name, section in secs.items():
        if name in (*UNHASHED, "Open questions", "Purpose card", "Mockup map"):
            continue
        for line in _content(section):
            if UNKNOWN.search(line) and not RECOMMENDED.search(line):
                errors.append(f"{name}: '{line[:60]}' is still unknown; ask the user")
                break
    pending = unanswered(base, idea)
    if pending:
        errors.append(
            "questions on the idea are unanswered: " + ", ".join(pending[:6]) + "; ask the user"
        )
    mockups = _content(secs.get("Mockup map"))
    has_assets = bool(fm.get("assets"))
    if has_assets or (mockups and not NONE_REASON.match(mockups[0])):
        rows = [line for line in mockups if line.startswith(("-", "*", "|"))]
        if not rows:
            errors.append("Mockup map: the idea has mockups but no screen is mapped")
        for row in rows:
            if row.startswith("|") and set(row.replace("|", "").strip()) <= set("-: "):
                continue
            if not re.search(r"→|->|not needed", row, re.I):
                errors.append(f"Mockup map: '{row[:60]}' names no pain → slice or 'not needed'")
    for section_name in ("Purpose card", "Riskiest assumptions", "Success"):
        for line in _content(secs.get(section_name)):
            if RECOMMENDED.search(line) and not re.search(r"<[^>]+>", line):
                warnings.append(
                    f"{section_name}: '{line[:70]}' is the analyst's recommendation, not the "
                    "owner's own answer; discuss it until the owner states it or chooses "
                    "'test first' to learn it"
                )
    return errors, warnings


def unanswered(base: Path, idea: str) -> list[str]:
    """Question IDs on the idea the user has not answered (open, proposed or assumed)."""
    found = []
    folder = base / "records"
    for path in sorted(folder.glob("Q-*.md")) if folder.is_dir() else []:
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        if fm.get("type") != "q" or fm.get("status") not in schema.ANSWERABLE_Q:
            continue
        if idea in [str(a).split(":")[-1] for a in fm.get("affects") or []]:
            found.append(str(fm.get("id", path.stem)))
    return found


def purpose_sentence(base: Path, idea: str) -> str:
    """The Purpose card's one-sentence purpose, or empty when the brief has none yet."""
    try:
        _, body, _ = _read(base, idea)
    except ValueError:
        return ""
    card = _content(markdown.sections(body).get("Purpose card"))
    return next((line for line in card if not line.startswith(("-", "*"))), "")


def split_origin(base: Path, feat: str) -> tuple[list[str], list[str]]:
    """`(epics, ideas)` recorded by the accepted split that reserved this feature."""
    folder = base / "records"
    for path in sorted(folder.glob("DEC-*.md")) if folder.is_dir() else []:
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        if fm.get("subtype") != "accepted-split" or fm.get("status") != "accepted":
            continue
        features = [str(f).split(":")[-1] for f in fm.get("features") or []]
        if feat in features:
            return [str(e) for e in fm.get("epics") or []], [str(i) for i in fm.get("ideas") or []]
    return [], []


def status(base: Path, idea: str) -> str:
    """`fresh`, `stale` or `none`: whether the owner agreed to the current brief."""
    fm, _, text = _read(base, idea)
    recorded = str(fm.get(FIELD) or "")
    if not recorded:
        return "none"
    return "fresh" if recorded.split("|")[0].strip() == purpose_hash(text) else "stale"


def confirmed_by(base: Path, idea: str) -> str:
    """`human`, `agent` or `both` from the recorded agreement; empty when none."""
    fm, _, _ = _read(base, idea)
    parts = [p.strip() for p in str(fm.get(FIELD) or "").split("|")]
    return parts[2] if len(parts) > 2 else ("human" if parts[0] else "")


def agree(base: Path, idea: str, shown: str, depth: str = "full", by: str = "human") -> str:
    """Record the agreement to the hash shown, and who confirmed it; refuses a failing card."""
    if by not in ("human", "agent", "both"):
        raise ValueError("by must be human, agent or both")
    errors, _ = check(base, idea, depth)
    if errors:
        raise ValueError("cannot agree yet: " + "; ".join(errors[:4]))
    _, _, text = _read(base, idea)
    current = purpose_hash(text)
    if hashing.short(shown) != hashing.short(current):
        raise ValueError(
            f"the brief changed: shown {hashing.short(shown)}, now {hashing.short(current)}; "
            "show the current Purpose card again"
        )
    value = f"{current} | {date.today().isoformat()} | {by}"
    fsio.atomic_write(brief_path(base, idea), frontmatter.update(text, {FIELD: value}))
    return current
