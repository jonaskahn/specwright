"""Groups: the free-text labels features are worked under, one group at a time.

A feature's group is the folder it lies in (`work/<group>/FEAT-NNN/`). `groups:` in
project.yaml keeps the work order and one goal line per group; it grows as features come.
A group found on disk but not in the manifest is worked last, in name order.

Work goes group by group: every feature of a group is written and accepted, then the tasks of
all its features are written and confirmed, then the next group starts (kitlib/chain.py).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kitlib import fsio, miniyaml, paths, workspace


class GroupError(workspace.WorkspaceError):
    """A group name or order that cannot be used."""


def _manifest(base: Path) -> Path:
    return base / workspace.FLAT_MANIFEST


def _stored(base: Path) -> list[dict[str, str]]:
    try:
        raw = workspace.load(_manifest(base)).get("groups") or []
    except (OSError, workspace.WorkspaceError):
        raw = []
    out: list[dict[str, str]] = []
    for item in raw if isinstance(raw, list) else []:
        name = item.get("name") if isinstance(item, dict) else item
        if not name:
            continue
        slug = paths.group_slug(str(name))
        if slug not in [g["name"] for g in out]:
            goal = str(item.get("goal") or "") if isinstance(item, dict) else ""
            out.append({"name": slug, "goal": goal})
    return out


def listed(base: Path) -> list[dict[str, str]]:
    """Every group in work order: the manifest's order, then unlisted folders by name."""
    out = _stored(base)
    known = {g["name"] for g in out}
    out += [{"name": name, "goal": ""} for name in paths.groups_on_disk(base) if name not in known]
    return out


def names(base: Path) -> list[str]:
    return [g["name"] for g in listed(base)]


def _save(base: Path, groups: list[dict[str, str]]) -> None:
    fsio.atomic_write(_manifest(base), _text(base, groups))


def _text(base: Path, groups: list[dict[str, str]]) -> str:
    data: dict[str, Any] = workspace.load(_manifest(base))
    data["groups"] = [
        {"name": g["name"], "goal": g["goal"]} if g.get("goal") else {"name": g["name"]}
        for g in groups
    ]
    return miniyaml.dumps(data)


def with_group(base: Path, name: str, goal: str = "") -> tuple[str, str | None]:
    """`(folder name, new manifest text or None)` for a group that must be in the work order.

    A new group goes to the end; the foundation group always leads and the skeleton group
    (one skeleton per app) always comes second, because everything else is built on them.
    None means the manifest already says it.
    """
    if not str(name).strip():
        raise GroupError("a group needs a name")
    slug = paths.group_slug(name)
    stored = _stored(base)
    for group in stored:
        if group["name"] == slug:
            if goal and goal != group["goal"]:
                group["goal"] = goal
                return slug, _text(base, stored)
            return slug, None
    lead = (paths.FOUNDATION_GROUP, paths.SKELETON_GROUP)
    new = {"name": slug, "goal": goal}
    ordered = sorted(
        [*stored, new],
        key=lambda g: lead.index(g["name"]) if g["name"] in lead else len(lead),
    )
    return slug, _text(base, ordered)


def ensure(base: Path, name: str, goal: str = "") -> str:
    """The folder name of a group; a new group is added to the work order."""
    if not _manifest(base).is_file():
        return paths.group_slug(name)
    slug, text = with_group(base, name, goal)
    if text is not None:
        fsio.atomic_write(_manifest(base), text)
    return slug


def order(base: Path, wanted: list[str]) -> None:
    """Set the work order. Every known group is named exactly once."""
    slugs = [paths.group_slug(n) for n in wanted]
    current = {g["name"]: g for g in listed(base)}
    if sorted(slugs) != sorted(current) or len(set(slugs)) != len(slugs):
        raise GroupError(f"name every group once: {sorted(current)}")
    _save(base, [current[s] for s in slugs])


def position(base: Path, group: str) -> int:
    """0-based place of a group in the work order; unknown groups come last."""
    found = names(base)
    return found.index(group) if group in found else len(found)


def features(base: Path, group: str) -> list[str]:
    """The features of one group that have a folder, in ID order."""
    root = paths.group_dir(base, group)
    if not root.is_dir():
        return []
    # A feature folder holds a feature, or the `.gitkeep` a split leaves for a reserved feature.
    return sorted(
        p.name
        for p in root.iterdir()
        if p.is_dir()
        and p.name.startswith("FEAT-")
        and ((p / f"{p.name}.feature.md").is_file() or (p / ".gitkeep").is_file())
    )


def of(base: Path, feat: str) -> str | None:
    return paths.group_of(base, feat)
