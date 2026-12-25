"""Waves: the order parallel work may run in without losing a dependency.

`depends_on` in a feature and `Depends on:` in a task mean "must be complete first". An item with
no dependency inside its set is in the first wave; every other item is one wave after its latest
dependency. Waves are display and recommendation order only, never a gate: an item starts once
the items it depends on are complete, whatever its wave. A dependency cycle puts its members in
the zeroth wave, which lint reports.
"""

from __future__ import annotations

import re
from pathlib import Path

from kitlib import frontmatter, groups, ids, markdown, paths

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


def feature_deps(base: Path, feat: str, kinds: tuple[str, ...] = ("depends_on",)) -> list[str]:
    """Features of the same project this feature names. `API:FEAT-003` is another project's
    feature, never this project's FEAT-003; kitlib/deps.py answers for those."""
    path = paths.feature_doc(base, feat)
    if not path.is_file():
        return []
    fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
    home = str(fm.get("scope") or "")
    out: list[str] = []
    for kind in kinds:
        value = fm.get(kind)
        for item in value if isinstance(value, list) else [value] if value else []:
            for ref in ids.find_refs(str(item)):
                local = ref.scope is None or (home and ref.scope == home)
                if local and ref.id.startswith("FEAT-") and ref.id != feat and ref.id not in out:
                    out.append(ref.id)
    return out


def feature_docs(base: Path, group: str) -> dict[str, int]:
    """Wave of each feature of one group, from the features' `depends_on`."""
    feats = groups.features(base, group)
    return levels({feat: feature_deps(base, feat) for feat in feats})


def tasks(body: str) -> dict[str, int]:
    """Wave of each active task in a tasks body, from `Depends on:`."""
    blocks = markdown.task_blocks(body)
    deps = {
        tid: [
            r.id
            for r in ids.find_refs(str(block.fields.get("Depends on") or ""))
            if r.scope is None and r.id.startswith("TASK-")
        ]
        for tid, block in blocks.items()
    }
    return levels(deps)


def order_problems(base: Path) -> list[str]:
    """Dependencies that break the work order: a later group, a missing feature, a cycle."""
    found: list[str] = []
    for group in groups.names(base):
        waves = feature_docs(base, group)
        for feat in groups.features(base, group):
            if waves.get(feat) == 0:
                found.append(f"{feat}: depends_on forms a cycle inside group {group}")
            for dep in feature_deps(base, feat):
                other = paths.group_of(base, dep)
                if other is None:
                    found.append(f"{feat}: depends_on {dep}, which has no folder")
                elif groups.position(base, other) > groups.position(base, group):
                    found.append(
                        f"{feat}: depends_on {dep} in group {other}, which is worked after "
                        f"{group}; move one of them or reorder the groups"
                    )
    return found
