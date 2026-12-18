"""Who holds which task: the claim a person's plan puts on it, read from `Status by:`.

Plans run in parallel. Nothing locks: a task that is `planned` or `in-progress` is held by the
person its `Status by:` line names ("tuyen via codex, 2026-12-10T03:40:00Z"), and sw-forge
shares that line with the team at once (commit and push). Another person or session plans the
free tasks, and takes over a held one only after its person says yes (`forge.py takeover`), which
the activity log keeps.

One person may run many sessions or sub-agents: a claim is the person's, not the session's.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kitlib import frontmatter, identity, markdown, paths, plan_doc, taskdoc

OPEN = ("planned", "in-progress")


def parse(value: str | None) -> dict[str, str]:
    """`Status by:` as {"user", "via", "at"}; an older or hand-written line keeps what it has."""
    text = " ".join(str(value or "").split())
    if not text:
        return {}
    who, _, at = text.rpartition(", ")
    if not who or "T" not in at:
        who, at = text, ""
    user, _, via = who.partition(" via ")
    out = {"user": user.strip(), "via": via.strip(), "at": at.strip()}
    return {k: v for k, v in out.items() if v}


def words(claim: dict[str, str]) -> str:
    """A claim as a person reads it: "tuyen via codex since 2026-12-10T03:40:00Z"."""
    bits = [claim.get("user") or "someone"]
    if claim.get("via"):
        bits.append(f"via {claim['via']}")
    if claim.get("at"):
        bits.append(f"since {claim['at']}")
    return " ".join(bits)


def me(base: Path) -> str:
    return identity.current(base).username


def of_block(block: Any) -> dict[str, str] | None:
    """The claim on one task block, or None when nobody holds it."""
    if markdown.task_progress(block) not in OPEN:
        return None
    return parse(block.field_line("Status by")) or {"user": ""}


def held(base: Path, feat: str) -> dict[str, dict[str, str]]:
    """Every open task of one feature with its claim."""
    text = taskdoc.text(base, feat)
    if text is None:
        return {}
    out = {}
    for tid, block in markdown.task_blocks(frontmatter.parse(text).body).items():
        claim = of_block(block)
        if claim is not None:
            out[tid] = {**claim, "status": markdown.task_progress(block)}
    return out


def others(base: Path, feat: str, user: str | None = None) -> dict[str, dict[str, str]]:
    """Open tasks of the feature held by someone other than `user` (default: me).

    A task with no name on it is nobody's: anyone may go on with it."""
    mine = user if user is not None else me(base)
    return {t: c for t, c in held(base, feat).items() if c.get("user") and c["user"] != mine}


def everywhere(base: Path, features: list[str]) -> dict[str, dict[str, dict[str, str]]]:
    """Open tasks per feature, for the features given; features with none are left out."""
    out = {}
    for feat in features:
        found = held(base, feat)
        if found:
            out[feat] = found
    return out


def by_person(found: dict[str, dict[str, dict[str, str]]]) -> list[dict[str, Any]]:
    """Who holds what, one row per person and agent: the line a stop shows."""
    rows: dict[tuple[str, str], dict[str, Any]] = {}
    for _feat, tasks in sorted(found.items()):
        for tid, claim in sorted(tasks.items()):
            key = (claim.get("user") or "someone", claim.get("via") or "")
            row = rows.setdefault(key, {"user": key[0], "via": key[1], "tasks": [], "since": ""})
            row["tasks"].append(tid)
            if claim.get("at") and (not row["since"] or claim["at"] < row["since"]):
                row["since"] = claim["at"]
    return list(rows.values())


def files_in_flight(base: Path, features: list[str], skip: set[str]) -> dict[str, list[str]]:
    """Planned files of every open task, by file, leaving out the tasks in `skip`.

    Used only to warn: two tasks that change the same file may still run at once."""
    out: dict[str, list[str]] = {}
    for feat in features:
        open_tasks = held(base, feat)
        if not open_tasks:
            continue
        for tid, files in plan_doc.task_files(base, feat).items():
            if tid not in open_tasks or tid in skip:
                continue
            for name in files:
                out.setdefault(name.removeprefix("new:"), []).append(tid)
    return out


def overlap(base: Path, feat: str, targets: list[str]) -> list[str]:
    """Warnings: files the targets plan to change that another open task changes too."""
    from kitlib import groups

    features = [f for g in groups.names(base) for f in groups.features(base, g)]
    busy = files_in_flight(base, features, set(targets))
    planned = plan_doc.task_files(base, feat)
    found: dict[str, set[str]] = {}
    for tid in targets:
        for name in planned.get(tid, []):
            for other in busy.get(name.removeprefix("new:"), []):
                found.setdefault(name.removeprefix("new:"), set()).add(other)
    return [
        f"{name} is also changed by {', '.join(sorted(tids))} (open now): expect a merge, "
        "pull often"
        for name, tids in sorted(found.items())
    ]


def feature_file(base: Path, feat: str) -> Path | None:
    """The file that holds the feature's tasks, the one a claim is written to."""
    return taskdoc.source(base, feat) or (
        paths.feature_doc(base, feat) if paths.feature_doc(base, feat).is_file() else None
    )
