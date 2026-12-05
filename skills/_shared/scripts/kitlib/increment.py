"""A built feature does not change in place: a change to it is an increment.

Once a feature is built (its story is `done` after `forge.py verify`, or `shipped`), its story,
tasks and plan are the record of what was made. A change to it opens an increment: a change
request that reserves a new feature in the same group (`record.py increment --of FEAT-NNN`).
The new feature carries only the change, `increment_of` and `depends_on` the built one, and
goes through the usual line: story, accept, tasks, plan, build. The scripts that could change a
built feature in place (a backward lifecycle move, a task status, a tasks confirm, an accept)
refuse with `refusal()`, and lint L-085 flags a built story edited by hand.
"""

from __future__ import annotations

from pathlib import Path

from kitlib import frontmatter, paths

BUILT = ("done", "shipped")


def status(base: Path, feat: str) -> str:
    story = paths.story(base, feat)
    if not story.is_file():
        return ""
    fm = frontmatter.parse(story.read_text(encoding="utf-8")).fm or {}
    return str(fm.get("status") or "")


def built(base: Path, feat: str) -> bool:
    return status(base, feat) in BUILT


def refusal(feat: str, what: str = "change") -> str:
    return (
        f"{feat} is built: it does not {what} in place. Open an increment for the change: "
        f"record.py increment --of {feat} --title '<the change>' (a new feature that carries it)"
    )


def guard(base: Path, feat: str, what: str = "change") -> None:
    """Raise ValueError when the feature is built."""
    if built(base, feat):
        raise ValueError(refusal(feat, what))
