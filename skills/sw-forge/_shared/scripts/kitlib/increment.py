"""Changing an accepted feature: in place while untouched, as an increment once work began.

One rule decides how a change lands (`record.py change --of FEAT-NNN`):

- **untouched**: no task has started (`in-progress`, `done` or `blocked`) and the story is
  not `in-development`, `done` or `shipped`. The change is made in place: a change request
  (CR, subtype `in-place`) records why and the story's base hash, then the story is edited,
  its tasks and plans go stale through the chain and are updated top down, and the story is
  accepted again. A planned but unbuilt feature is simply re-planned.
- **touched**: building has begun (or is finished). The feature stays as it is; the change is
  an increment, a new feature in the same group that carries only the change.

A built feature does not change in place: a change to it is an increment.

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


STARTED = ("in-progress", "done", "blocked")
BUILDING = ("in-development", *BUILT)


def started_tasks(base: Path, feat: str) -> list[str]:
    """Task IDs of the feature whose Status shows that building began."""
    from kitlib import markdown, progress

    out = []
    for tid, block in progress.task_blocks(base, feat).items():
        if markdown.status_word(block.fields.get("Status", "")) in STARTED:
            out.append(tid)
    return sorted(out)


def touched(base: Path, feat: str) -> list[str]:
    """Why the feature counts as touched by building; empty when it is untouched."""
    reasons = []
    state = status(base, feat)
    if state in BUILDING:
        reasons.append(f"story is {state}")
    started = started_tasks(base, feat)
    if started:
        reasons.append("started tasks: " + ", ".join(started))
    return reasons


def refusal(feat: str, what: str = "change") -> str:
    return (
        f"{feat} is built: it does not {what} in place. Open an increment for the change: "
        f"record.py increment --of {feat} --title '<the change>' (a new feature that carries it)"
    )


def guard(base: Path, feat: str, what: str = "change") -> None:
    """Raise ValueError when the feature is built."""
    if built(base, feat):
        raise ValueError(refusal(feat, what))


ACCEPTED = ("ready-to-publish", "published", "ready-for-dev")
DELTA_STUB = (
    "| Target | Action | Source |\n| --- | --- | --- |\n"
    "| AC-<n>-1 | change | <the new wording's source> |\n"
    "| new | add | <the new criterion> |\n"
)


def route(base: Path, feat: str) -> str:
    """How a change to the feature lands: `edit` (not accepted yet: edit the draft, no record),
    `in-place` (accepted and untouched: a CR, then edit story, tasks and plans), `increment`
    (building began or ended: a new feature carries the change) or `change-story` (version 1 of
    a feature that was live before the kit: a `kind: change|fix` story, merged back on ship)."""
    state = status(base, feat)
    if not state:
        raise ValueError(f"{feat} has no story to change")
    if state in ("withdrawn", "superseded"):
        raise ValueError(f"{feat} is {state}; it does not change")
    fm = frontmatter.parse(paths.story(base, feat).read_text(encoding="utf-8")).fm or {}
    if fm.get("origin") == "as-is":
        # Version 1 of a feature that was live before the kit: a change or fix story carries
        # the change and is merged back into it once shipped (merge.py, change-fix.md).
        return "change-story"
    if touched(base, feat):
        return "increment"
    if state in ACCEPTED:
        return "in-place"
    return "edit"


def in_place_body(title: str, why: str, feat_key: str, delta: str | None = None) -> str:
    """The body of an in-place change request: what changes and the order to apply it."""
    return (
        f"# {title}\n\n## Why\n\n{why or 'Not given.'}\n\n"
        f"## Delta\n\n{(delta or DELTA_STUB).strip()}\n\n"
        "## Must not change\n\n"
        "<target criteria that stay as they are — regression tests stay green>\n\n"
        "## Proposed wording\n\n<the new criteria, rules and NFR lines, verbatim>\n\n"
        "## Apply in place\n\n"
        f"Nothing of {feat_key} was built yet, so the change lands in its own files, top down:\n\n"
        "1. Back up and edit the story (`record.py backup`); its approval goes stale.\n"
        "2. Update the tasks; confirm them again (`chain.py confirm --tasks`).\n"
        "3. Re-plan every plan whose tasks changed (sw-forge); the prompts are rebuilt.\n"
        "4. The owner accepts the story again (sw-craft review).\n"
    )
