"""The rules a session reads first, without what does not apply to it.

`agents.py rules --skill sw-craft` prints the shared rule files of one skill in one answer. In the
`agents` audience it leaves out what only `fusion` or another skill uses: a passage is named by
how it starts, and workshop/tests/test_reading.py fails when one no longer matches. The files
stay the one home of every rule; nothing is reworded here.
"""

from __future__ import annotations

from pathlib import Path

REFERENCES = Path(__file__).resolve().parents[2] / "references"
FILES = {
    "sw-start": ("kernel.md", "station.md"),
    "sw-craft": ("kernel.md", "station.md", "analysis.md", "agent-style.md"),
    "sw-forge": ("kernel.md", "station.md", "agent-style.md"),
}
# A heading takes its whole section along; a bullet its lines; a table row itself.
FUSION_ONLY = {
    "kernel.md": (
        "- To find anything else, start at the root `INDEX.md`",
        "- Every spec file keeps its history beside it",
        "| Publish (sw-ship) |",
    ),
    "station.md": (
        "- Remote writes: only sw-ship",
        "- The files are the source of truth; the tracker",
        "- Markdown is the default delivery",
    ),
    # style_check.py holds every file to these lists and names each hit.
    "agent-style.md": ("## Word lists",),
}
OTHER_SKILLS = {
    "sw-start": ("| Feature (sw-craft) |", "| Tasks (sw-craft) |", "| Plan (sw-forge) |"),
    "sw-craft": ("| Plan (sw-forge) |", "| Build session |"),
    "sw-forge": ("| Feature (sw-craft) |", "| Tasks (sw-craft) |"),
}


def without(text: str, starts: tuple[str, ...]) -> str:
    """The text without the passages that start so."""
    kept: list[str] = []
    inside = ""
    for line in text.splitlines():
        ends = {"#": line.startswith("## "), "-": line[:1] != " ", "|": True}
        if inside and ends[inside]:
            inside = ""
        if not inside and line.startswith(starts):
            inside = line[0]
        if not inside:
            kept.append(line)
    return "\n".join(kept).strip() + "\n"


def rules(skill: str, audience: str) -> str:
    """What the skill reads first in this audience."""
    names = FILES[skill]
    if audience != "agents":
        return "read " + ", ".join(f"_shared/references/{name}" for name in names) + "\n"
    parts = [f"Rules of {skill} for agents. What only fusion or another skill uses is left out."]
    for name in names:
        text = (REFERENCES / name).read_text(encoding="utf-8")
        cut = FUSION_ONLY.get(name, ()) + (OTHER_SKILLS[skill] if name == "kernel.md" else ())
        parts.append(without(text, cut) if cut else text)
    return "\n".join(parts)
