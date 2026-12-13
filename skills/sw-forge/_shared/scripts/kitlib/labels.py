"""Labels on features: a milestone, plus free tags such as `area:billing` or `priority:high`.

A group says *what* a feature belongs to (its folder, `work/<group>/`). A milestone says *when*
it is delivered: `milestones:` in project.yaml is an ordered list, and each feature names at
most one in its feature front matter (`milestone: m1`). Work inside a milestone follows the
groups and `depends_on` as before; the earliest open milestone is recommended first, so a run
gives a small usable outcome before the next one starts. Milestones are a recommendation
order, never a gate: the person may plan or build a later milestone first.

Tags are free and project-defined: a plain word (`beta`) or `key:value` (`area:billing`).
Nothing is declared first. They sit in the feature's `tags:` list, travel to the tracker as
labels, and never change the order of work. Front matter is outside every hash, so labelling
never makes a feature, its tasks or its plans stale, and never needs a fresh accept, also not
for a built feature.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from kitlib import frontmatter, fsio, miniyaml, paths, workspace

NAME = re.compile(r"^[a-z0-9][a-z0-9._-]{0,39}$")
TAG = re.compile(r"^[a-z0-9][a-z0-9._-]{0,39}(:[A-Za-z0-9][A-Za-z0-9._/-]{0,59})?$")
# Keys a tag may not use: the group is the folder, the milestone has its own field.
RESERVED = {"group", "tag", "milestone"}
DONE = ("done", "shipped")
CLOSED = ("done", "shipped", "withdrawn", "superseded")


class LabelError(workspace.WorkspaceError):
    """A label, tag or milestone that cannot be used."""


def _manifest(base: Path) -> Path:
    return base / workspace.FLAT_MANIFEST


def slug(name: str) -> str:
    value = re.sub(r"\s+", "-", str(name or "").strip().lower())
    if not NAME.match(value):
        raise LabelError(
            f"milestone name {name!r}: use 1-40 lowercase letters, digits, '.', '_' or '-' "
            "(for example m1, beta, 2027-q1)"
        )
    return value


def tag(value: str) -> str:
    text = str(value or "").strip()
    key, sep, rest = text.partition(":")
    text = f"{key.lower()}{sep}{rest}"
    if not TAG.match(text):
        raise LabelError(
            f"tag {value!r}: a word or key:value without spaces (for example beta, "
            "area:billing, priority:high)"
        )
    if key.lower() in RESERVED:
        hint = "use --milestone" if key.lower() == "milestone" else "the group is the folder"
        raise LabelError(f"tag {value!r}: `{key}` is not a tag key ({hint})")
    return text


# Milestones (project.yaml `milestones:`, in delivery order)


def _stored(base: Path) -> list[dict[str, str]]:
    try:
        raw = workspace.load(_manifest(base)).get("milestones") or []
    except (OSError, workspace.WorkspaceError):
        raw = []
    out: list[dict[str, str]] = []
    for item in raw if isinstance(raw, list) else []:
        name = item.get("name") if isinstance(item, dict) else item
        try:
            name = slug(str(name or ""))
        except LabelError:
            continue
        if name in [m["name"] for m in out]:
            continue
        entry = {"name": name}
        if isinstance(item, dict):
            for key in ("goal", "due"):
                if item.get(key):
                    entry[key] = str(item[key])
        out.append(entry)
    return out


def _save(base: Path, milestones: list[dict[str, str]]) -> None:
    data: dict[str, Any] = workspace.load(_manifest(base))
    data["milestones"] = milestones
    fsio.atomic_write(_manifest(base), miniyaml.dumps(data))


def milestones(base: Path) -> list[dict[str, str]]:
    """Every milestone in delivery order; one named only on a feature comes last, by name."""
    out = _stored(base)
    known = {m["name"] for m in out}
    named = {v.get("milestone") for v in feature_labels(base).values()}
    extra = sorted(m for m in named if m and m not in known)
    return out + [{"name": m} for m in extra]


def add_milestone(base: Path, name: str, goal: str = "", due: str = "") -> str:
    """Add a milestone at the end of the order, or update its goal or due date."""
    name = slug(name)
    if due and not re.match(r"^\d{4}-\d{2}-\d{2}$", due):
        raise LabelError("--due takes a date as YYYY-MM-DD")
    stored = _stored(base)
    for item in stored:
        if item["name"] == name:
            if goal:
                item["goal"] = goal
            if due:
                item["due"] = due
            _save(base, stored)
            return name
    entry = {"name": name, **({"goal": goal} if goal else {}), **({"due": due} if due else {})}
    _save(base, [*stored, entry])
    return name


def order_milestones(base: Path, wanted: list[str]) -> None:
    names = [slug(n) for n in wanted]
    current = {m["name"]: m for m in milestones(base)}
    if sorted(names) != sorted(current) or len(set(names)) != len(names):
        raise LabelError(f"name every milestone once: {sorted(current)}")
    _save(base, [current[n] for n in names])


def position(base: Path, milestone: str | None) -> int:
    """0-based place in the delivery order; no milestone or an unknown one comes last."""
    names = [m["name"] for m in milestones(base)]
    return names.index(milestone) if milestone in names else len(names)


# Feature labels (feature front matter)


def _feature_labels(fm: dict[str, Any]) -> dict[str, Any]:
    raw = fm.get("tags") or []
    tags = [str(t) for t in (raw if isinstance(raw, list) else [raw]) if str(t).strip()]
    milestone = str(fm.get("milestone") or "").strip() or None
    return {"milestone": milestone, "tags": tags}


def of(base: Path, feat: str) -> dict[str, Any]:
    """`{"milestone": str | None, "tags": [...]}` for one feature; empty when it has no feature."""
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        return {"milestone": None, "tags": []}
    fm = frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {}
    return _feature_labels(fm)


def feature_labels(base: Path) -> dict[str, dict[str, Any]]:
    """Labels and status of every feature that has a feature, keyed by feature ID."""
    out: dict[str, dict[str, Any]] = {}
    for feature_doc in paths.feature_docs(base):
        fm = frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {}
        feat = str(fm.get("id") or feature_doc.parent.name)
        out[feat] = {**_feature_labels(fm), "status": str(fm.get("status") or "")}
    return out


def set_labels(
    base: Path,
    feat: str,
    milestone: str | None = None,
    clear_milestone: bool = False,
    add: list[str] | None = None,
    remove: list[str] | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Change a feature's milestone and tags in its feature front matter only.

    A milestone not yet in project.yaml is added at the end of the delivery order. Returns
    the labels before and after; nothing is written on a dry run or when nothing changes.
    """
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        raise LabelError(
            f"{feat} has no feature yet: give the labels when it is written "
            f"(new_feature.py --reserved {feat} --milestone <m> --tag <t>), or label it after"
        )
    text = feature_doc.read_text(encoding="utf-8")
    fm = frontmatter.parse(text).fm or {}
    before = _feature_labels(fm)
    tags = list(before["tags"])
    for value in add or []:
        value = tag(value)
        if value not in tags:
            tags.append(value)
    for value in remove or []:
        value = tag(value)
        if value not in tags:
            raise LabelError(f"{feat} has no tag {value!r}; it has {tags or 'none'}")
        tags.remove(value)
    new_milestone = before["milestone"]
    if clear_milestone:
        new_milestone = None
    elif milestone:
        new_milestone = slug(milestone)
    after = {"milestone": new_milestone, "tags": tags}
    changed = after != before
    created = bool(new_milestone) and new_milestone not in [m["name"] for m in _stored(base)]
    if changed and not dry_run:
        changes: dict[str, Any] = {"tags": tags}
        changes["milestone"] = new_milestone
        updated = frontmatter.update(text, changes)
        if new_milestone is None:
            fm2, body = frontmatter.split(updated)
            fm2 = {k: v for k, v in (fm2 or {}).items() if k != "milestone"}
            updated = frontmatter.render(fm2, body)
        fsio.atomic_write(feature_doc, updated)
        if created:
            add_milestone(base, new_milestone)
    return {
        "feature": feat,
        "before": before,
        "after": after,
        "changed": changed,
        "milestone_added": created and changed,
        "dry_run": dry_run,
    }


def summary(base: Path) -> list[dict[str, Any]]:
    """Per milestone in delivery order: its features, how many are built, and whether it is
    the current one (the first with a feature not yet built). Features with no milestone are
    listed last under `None`."""
    labels = feature_labels(base)
    rows: list[dict[str, Any]] = []
    current_set = False
    for item in [*milestones(base), {"name": None}]:
        feats = sorted(
            f
            for f, v in labels.items()
            if v.get("milestone") == item["name"]
            and v.get("status") not in ("withdrawn", "superseded")
        )
        if item["name"] is None and not feats:
            continue
        done = [f for f in feats if labels[f].get("status") in DONE]
        open_ = [f for f in feats if f not in done]
        current = bool(item["name"]) and not current_set and bool(open_)
        current_set = current_set or current
        rows.append(
            {**item, "features": feats, "done": len(done), "open": open_, "current": current}
        )
    return rows


def current(base: Path) -> str | None:
    """The earliest milestone that still has a feature not built, or None."""
    for row in summary(base):
        if row.get("current"):
            return row["name"]
    return None


def tags_in_use(base: Path) -> dict[str, list[str]]:
    """Every tag key in use with its values (a plain word is listed under `""`)."""
    found: dict[str, set[str]] = {}
    for values in feature_labels(base).values():
        for value in values["tags"]:
            key, _, rest = value.partition(":")
            if rest:
                found.setdefault(key, set()).add(rest)
            else:
                found.setdefault("", set()).add(key)
    return {k: sorted(v) for k, v in sorted(found.items())}
