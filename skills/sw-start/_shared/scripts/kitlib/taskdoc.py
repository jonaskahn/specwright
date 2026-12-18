"""Where a feature's tasks live, read and written as one tasks document.

A feature keeps its tasks in its own file: a `## Tasks` section after the content sections,
with the tasks' own fields (spec_hash, status, assets, confirmations) in the feature's
`tasks_meta` front matter key. Both sit outside the feature's draft hash (kitlib/hashing.py),
so writing or progressing a task never makes the feature's approval stale.

A workspace from before keeps `FEAT-NNN.tasks.md` beside the feature; while that file exists it
wins. Callers never care which: `read` returns a tasks document (front matter, then a body
holding `## Tasks` and the task blocks) and `write` takes one back.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from kitlib import frontmatter, fsio, markdown, paths

SECTION = "Tasks"
META = "tasks_meta"
_FENCE = re.compile(r"^\s*(```|~~~)")
_H2 = re.compile(r"^## +(.+?)\s*#*\s*$")


def legacy_file(base: Path, feat: str) -> Path:
    return paths.tasks_file(base, feat)


def _span(body: str) -> tuple[int, int] | None:
    """Line range [start, end) of the Tasks section, heading included; None when absent."""
    lines = body.splitlines(keepends=True)
    fenced = False
    start = None
    for index, line in enumerate(lines):
        if _FENCE.match(line):
            fenced = not fenced
            continue
        match = None if fenced else _H2.match(line.rstrip("\r\n"))
        if not match:
            continue
        if start is not None:
            return start, index
        if match.group(1).strip() == SECTION:
            start = index
    return (start, len(lines)) if start is not None else None


def section_text(feature_text: str) -> str | None:
    """The Tasks section's content (heading excluded) of a feature's text, or None."""
    body = frontmatter.parse(feature_text).body
    span = _span(body)
    if span is None:
        return None
    lines = body.splitlines(keepends=True)
    return "".join(lines[span[0] + 1 : span[1]])


def drop(body: str) -> str:
    """A feature body without its Tasks section."""
    return markdown.drop_section(body, SECTION)


def in_feature(feature_text: str) -> bool:
    return section_text(feature_text) is not None


def from_feature(feature_text: str, feat: str) -> str | None:
    """The tasks document a feature's text holds, or None when it holds no Tasks section."""
    content = section_text(feature_text)
    if content is None:
        return None
    fm = frontmatter.parse(feature_text).fm or {}
    meta = fm.get(META) if isinstance(fm.get(META), dict) else {}
    head = {"feat": feat, **{k: v for k, v in meta.items() if k != "feat"}}
    return frontmatter.render(head, f"\n## {SECTION}\n" + content.rstrip("\n") + "\n")


def into_feature(feature_text: str, tasks_text: str) -> str:
    """The feature's text with the tasks document folded in (section and meta replaced)."""
    tfm, tbody = frontmatter.split(tasks_text)
    tspan = _span(tbody)
    if tspan is None:
        content = tbody.strip("\n")
    else:
        lines = tbody.splitlines(keepends=True)
        content = "".join(lines[tspan[0] + 1 : tspan[1]]).strip("\n")
    fm, body = frontmatter.split(feature_text)
    if fm is None:
        raise frontmatter.FrontMatterError("the feature has no front matter")
    kept = drop(body).rstrip("\n")
    section = f"## {SECTION}\n\n{content}\n" if content else f"## {SECTION}\n"
    meta = {k: v for k, v in (tfm or {}).items() if k != "feat"}
    return frontmatter.render({**fm, META: meta}, f"{kept}\n\n{section}")


def source(base: Path, feat: str) -> Path | None:
    """The file that holds the feature's tasks: the legacy tasks file, else the feature."""
    legacy = legacy_file(base, feat)
    if legacy.is_file():
        return legacy
    doc = paths.feature_doc(base, feat)
    if doc.is_file() and in_feature(doc.read_text(encoding="utf-8")):
        return doc
    return None


def exists(base: Path, feat: str) -> bool:
    return source(base, feat) is not None


def read(base: Path, feat: str) -> str:
    """The tasks document; FileNotFoundError when the feature has no tasks yet."""
    legacy = legacy_file(base, feat)
    if legacy.is_file():
        return legacy.read_text(encoding="utf-8")
    doc = paths.feature_doc(base, feat)
    found = from_feature(doc.read_text(encoding="utf-8"), feat) if doc.is_file() else None
    if found is None:
        raise FileNotFoundError(f"{feat}: no tasks yet")
    return found


def text(base: Path, feat: str) -> str | None:
    """The tasks document, or None when the feature has no tasks yet."""
    try:
        return read(base, feat)
    except FileNotFoundError:
        return None


def write(base: Path, feat: str, text: str) -> Path:
    """Store a tasks document; returns the file written."""
    legacy = legacy_file(base, feat)
    if legacy.is_file():
        fsio.atomic_write(legacy, text)
        return legacy
    doc = paths.feature_doc(base, feat)
    if not doc.is_file():
        raise FileNotFoundError(f"{feat}: no feature to hold its tasks")
    fsio.atomic_write(doc, into_feature(doc.read_text(encoding="utf-8"), text))
    return doc


def update_fm(base: Path, feat: str, changes: dict[str, Any]) -> None:
    write(base, feat, frontmatter.update(read(base, feat), changes))


def features(base: Path) -> list[str]:
    """Every feature with tasks, in feature order."""
    found = {p.name.split(".")[0] for p in paths.tasks_files(base)}
    for doc in paths.feature_docs(base):
        if in_feature(doc.read_text(encoding="utf-8")):
            found.add(doc.name.split(".")[0])
    return sorted(found)


def files(base: Path) -> list[Path]:
    """The file holding each feature's tasks, in feature order."""
    return [p for p in (source(base, f) for f in features(base)) if p is not None]
