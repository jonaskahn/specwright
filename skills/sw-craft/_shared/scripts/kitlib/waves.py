"""Waves: the order parallel work may run in without losing a dependency.

`depends_on` in a story and `Depends on:` in a task mean "must be complete first". An item with
no dependency inside its set is wave 1; every other item is one wave after its latest
dependency. Items of one wave may be written or built in parallel; a wave starts when the one
before it is complete. A dependency cycle puts its members in wave 0, which lint reports.
"""

from __future__ import annotations

import re
from pathlib import Path

from kitlib import frontmatter, groups, markdown, paths

_ID = re.compile(r"(?:FEAT-\d{3,}|TASK-\d{3,}-\d+)")


def _ids(value: object) -> list[str]:
    if value is None:
        return []
    items = value if isinstance(value, list) else [value]
    return [m for item in items for m in _ID.findall(str(item))]


def levels(deps: dict[str, list[str]]) -> dict[str, int]:
    """Wave of each key; dependencies outside the set count as already complete."""
    out: dict[str, int] = {}
    active: set[str] = set()

    def visit(key: str) -> int:
        if key in out:
            return out[key]
        if key in active:
            return 0
        active.add(key)
        inner = [visit(d) for d in deps.get(key, []) if d in deps and d != key]
        active.discard(key)
        out[key] = 0 if any(v == 0 for v in inner) else 1 + max(inner, default=0)
        return out[key]

    for key in sorted(deps):
        visit(key)
    return out


def story_deps(base: Path, feat: str) -> list[str]:
    path = paths.story(base, feat)
    if not path.is_file():
        return []
    fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
    return [d for d in _ids(fm.get("depends_on")) if d.startswith("FEAT-") and d != feat]


def stories(base: Path, group: str) -> dict[str, int]:
    """Wave of each feature of one group, from the stories' `depends_on`."""
    feats = groups.features(base, group)
    return levels({feat: story_deps(base, feat) for feat in feats})


def tasks(body: str) -> dict[str, int]:
    """Wave of each active task in a tasks body, from `Depends on:`."""
    blocks = markdown.task_blocks(body)
    deps = {
        tid: [d for d in _ids(block.fields.get("Depends on")) if d.startswith("TASK-")]
        for tid, block in blocks.items()
    }
    return levels(deps)


def order_problems(base: Path) -> list[str]:
    """Dependencies that break the work order: a later group, a missing feature, a cycle."""
    found: list[str] = []
    for group in groups.names(base):
        waves = stories(base, group)
        for feat in groups.features(base, group):
            if waves.get(feat) == 0:
                found.append(f"{feat}: depends_on forms a cycle inside group {group}")
            for dep in story_deps(base, feat):
                other = paths.group_of(base, dep)
                if other is None:
                    found.append(f"{feat}: depends_on {dep}, which has no folder")
                elif groups.position(base, other) > groups.position(base, group):
                    found.append(
                        f"{feat}: depends_on {dep} in group {other}, which is worked after "
                        f"{group}; move one of them or reorder the groups"
                    )
    return found
