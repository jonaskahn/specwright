"""Open questions that hold a feature back, read straight from the records (no graph needed).

A question is `stage: spec` (the default: a business question, answered before review) or
`stage: dev` (raised while planning or building in sw-forge; it may wait until then).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from kitlib import frontmatter, graph, schema

STAGES = ("spec", "dev")


def stage_of(fm: dict) -> str:
    """`dev` only when the question says so; every other value is a business question."""
    return "dev" if str(fm.get("stage", "spec")).strip().lower() == "dev" else "spec"


def _open_naming(base: Path, scope: str, feat_id: str) -> Iterator[tuple[str, str, dict]]:
    for path in sorted((base / "records").glob("Q-*.md")):
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        if fm.get("type") != "q" or fm.get("status") not in schema.OPEN_Q:
            continue
        if f"{scope}:{feat_id}" in graph.declared_affects(fm, scope):
            yield str(fm.get("id", path.stem)), str(fm.get("title", "")), fm


def blocking_questions(base: Path, scope: str, feat_id: str) -> list[tuple[str, str]]:
    """`(question ID, title)` for every open, blocking question that names the feature."""
    return [
        (qid, title)
        for qid, title, fm in _open_naming(base, scope, feat_id)
        if graph.is_blocking(fm)
    ]


def blocking_task_questions(
    base: Path, scope: str, feat_id: str, task_id: str
) -> list[tuple[str, str]]:
    """Open, blocking questions that hold one task: those naming the task or its feature."""
    held = {f"{scope}:{feat_id}", f"{scope}:{task_id}"}
    found = []
    for path in sorted((base / "records").glob("Q-*.md")):
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        if fm.get("type") != "q" or fm.get("status") not in schema.OPEN_Q:
            continue
        if graph.is_blocking(fm) and held & graph.declared_affects(fm, scope):
            found.append((str(fm.get("id", path.stem)), str(fm.get("title", ""))))
    return found


def open_questions(
    base: Path, scope: str, feat_id: str, stage: str | None = None
) -> list[tuple[str, str]]:
    """`(question ID, title)` for every open question that names the feature, blocking or not.

    `stage` keeps only `spec` or `dev` questions; None returns both.
    """
    if stage not in (None, *STAGES):
        raise ValueError(f"stage must be one of {STAGES}")
    return [
        (qid, title)
        for qid, title, fm in _open_naming(base, scope, feat_id)
        if stage is None or stage_of(fm) == stage
    ]
