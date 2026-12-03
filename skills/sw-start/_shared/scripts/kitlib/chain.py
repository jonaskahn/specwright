"""The delivery chain: epic → story → tasks → plan, always connected.

In the `layered` work layout each layer is confirmed as a whole before the next starts. In the
`compact` layout (feature → plan) a feature is its story and its tasks, accepted together, and
it is gated alone: an epic is an optional group that nothing waits for. Either way each item
keeps the hash of the parent it was built on, so an edit anywhere marks everything below it
stale:

- epic:  `confirmed_by`, `confirmed_hash` (its own body) and `decisions` in its front matter.
- story: accepted by review (approval hash) plus `epic_hash` {EPIC: hash} and `decisions`.
- tasks: `spec_hash` (the story, existing) plus `confirmed_by`, `confirmed_hash`, `decisions`.
- plan:  `tasks_hash` (the tasks body) and `decisions`.

A decision (an accepted DEC record) applies to the items it `affects` and everything below
them. Each layer lists the decisions it has taken in (`decisions:`); one that is missing is
*pending* there until that layer is updated and confirmed again (confirming records every
decision known at that moment). Front matter is outside every hash, so stamping never makes
an item stale by itself.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kitlib import frontmatter, fsio, hashing, paths

CONFIRMERS = ("human", "agent", "both")
LAYERS = ("stories", "tasks", "plans")
EPIC_OK = "confirmed"


def _read(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    if parsed.error:
        raise ValueError(f"{path.name}: {parsed.error}")
    return dict(parsed.fm or {}), text


def _write_fm(path: Path, updates: dict[str, Any]) -> None:
    text = path.read_text(encoding="utf-8")
    fsio.atomic_write(path, frontmatter.update(text, updates))


def _bare(value: object) -> str:
    return str(value).split(":")[-1].strip()


def _ids(value: object) -> list[str]:
    if value is None:
        return []
    items = value if isinstance(value, list) else [value]
    return [_bare(v) for v in items if str(v).strip()]


def epic_path(base: Path, epic: str) -> Path | None:
    found = sorted(paths.epic_dir(base, epic).glob(f"{epic}*.md"))
    return found[0] if found else None


def epics(base: Path) -> list[str]:
    return sorted({p.parent.name for p in paths.epic_files(base)})


def compact(base: Path) -> bool:
    """True when the project runs the compact work layout (feature → plan)."""
    return paths.work_layout(base) == paths.COMPACT


def story_epics(base: Path, feat: str) -> list[str]:
    path = paths.story(base, feat)
    if not path.is_file():
        return []
    fm, _ = _read(path)
    return _ids(fm.get("epic"))


def features_of(base: Path, epic: str) -> list[str]:
    """Features under an epic: stories naming it, plus the epic's Features table."""
    found = {p.parent.name for p in paths.stories(base) if epic in story_epics(base, p.parent.name)}
    path = epic_path(base, epic)
    if path:
        import re

        found |= set(re.findall(r"\[(FEAT-\d{3,})\]", path.read_text(encoding="utf-8")))
    return sorted(found)


def decisions(base: Path) -> list[dict[str, Any]]:
    """Accepted DEC records with the bare IDs they affect."""
    folder = base / "records"
    out = []
    for path in sorted(folder.glob("DEC-*.md")) if folder.is_dir() else []:
        fm, _ = _read(path)
        if fm.get("type") != "dec" or fm.get("status") != "accepted":
            continue
        out.append({"id": str(fm.get("id") or path.stem), "affects": _ids(fm.get("affects"))})
    return out


def applicable(base: Path, item: str, ancestors: list[str], decs=None) -> list[str]:
    """Decisions that reach this item: they affect it or one of its ancestors."""
    reach = {item, *ancestors}
    found = decs if decs is not None else decisions(base)
    return [d["id"] for d in found if reach & set(d["affects"])]


def _pending(fm: dict[str, Any], wanted: list[str]) -> list[str]:
    have = set(_ids(fm.get("decisions")))
    return [d for d in wanted if d not in have]


# ---- confirmations -------------------------------------------------------------------------


def _check_by(by: str) -> None:
    if by not in CONFIRMERS:
        raise ValueError("by must be human, agent or both")


def confirm_epic(base: Path, epic: str, by: str = "human") -> str:
    _check_by(by)
    path = epic_path(base, epic)
    if path is None:
        raise ValueError(f"{epic}: no epic file")
    fm, text = _read(path)
    digest = hashing.draft_hash(text)
    updates = {
        "confirmed_by": by,
        "confirmed_hash": digest,
        "decisions": applicable(base, epic, []),
    }
    # Confirming the epic is its approval. Later states (in-progress, done) follow its
    # stories (kitlib/progress.py); a superseded or withdrawn epic keeps its status.
    if str(fm.get("status", "draft")) == "draft":
        updates["status"] = "approved"
    _write_fm(path, updates)
    return digest


def story_stamp(base: Path, feat: str, fm: dict[str, Any]) -> dict[str, Any]:
    """Front matter to add when a story is accepted: the epics it was built on, decisions."""
    links = {}
    for epic in _ids(fm.get("epic")):
        path = epic_path(base, epic)
        if path:
            links[epic] = hashing.draft_hash(path.read_text(encoding="utf-8"))
    return {
        "epic_hash": links,
        "decisions": applicable(base, feat, _ids(fm.get("epic"))),
    }


def confirm_tasks(base: Path, feat: str, by: str = "human") -> str:
    _check_by(by)
    path = paths.tasks_file(base, feat)
    story = paths.story(base, feat)
    if not path.is_file():
        raise ValueError(f"{feat}: no tasks file; write the tasks first")
    if not story.is_file():
        raise ValueError(f"{feat}: no story")
    fm, text = _read(path)
    sfm, stext = _read(story)
    if fm.get("spec_hash") != hashing.draft_hash(stext):
        raise ValueError(f"{feat}: tasks are stale against the story; update them first")
    digest = hashing.draft_hash(text)
    _write_fm(
        path,
        {
            "confirmed_by": by,
            "confirmed_hash": digest,
            "decisions": applicable(base, feat, _ids(sfm.get("epic"))),
        },
    )
    return digest


def tasks_freshness(base: Path, feat: str) -> str:
    """`missing`, `fresh` or `stale`: the tasks file against the story as it is now."""
    path = paths.tasks_file(base, feat)
    story = paths.story(base, feat)
    if not path.is_file() or not story.is_file():
        return "missing"
    fm, _ = _read(path)
    _, stext = _read(story)
    return "fresh" if fm.get("spec_hash") == hashing.draft_hash(stext) else "stale"


def stamp_plan(base: Path, feat: str) -> None:
    """Link the plan to the tasks it was written from."""
    plan = paths.plan_file(base, feat)
    tasks = paths.tasks_file(base, feat)
    if not (plan.is_file() and tasks.is_file()):
        return
    _write_fm(plan, {"tasks_hash": hashing.draft_hash(tasks.read_text(encoding="utf-8"))})


def apply(base: Path, dec: str, feat_or_epic: str, layer: str) -> None:
    """Record that one layer has taken a decision in (for the plan, which has no confirm)."""
    target = {
        "epic": lambda: epic_path(base, feat_or_epic),
        "story": lambda: paths.story(base, feat_or_epic),
        "tasks": lambda: paths.tasks_file(base, feat_or_epic),
        "plan": lambda: paths.plan_file(base, feat_or_epic),
    }.get(layer)
    if target is None:
        raise ValueError("layer must be epic, story, tasks or plan")
    path = target()
    if path is None or not path.is_file():
        raise ValueError(f"{feat_or_epic}: no {layer} file")
    if dec not in {d["id"] for d in decisions(base)}:
        raise ValueError(f"{dec} is not an accepted decision")
    fm, _ = _read(path)
    have = _ids(fm.get("decisions"))
    if dec not in have:
        _write_fm(path, {"decisions": [*have, dec]})


# ---- status --------------------------------------------------------------------------------


def epic_state(base: Path, epic: str, decs=None) -> dict[str, Any]:
    path = epic_path(base, epic)
    if path is None:
        return {"state": "missing", "pending": []}
    fm, text = _read(path)
    pending = _pending(fm, applicable(base, epic, [], decs))
    if not fm.get("confirmed_by"):
        state = "unconfirmed"
    elif fm.get("confirmed_hash") != hashing.draft_hash(text):
        state = "stale"
    else:
        state = EPIC_OK
    return {"state": state, "by": fm.get("confirmed_by"), "pending": pending}


def feature_state(base: Path, feat: str, decs=None) -> dict[str, Any]:
    """Story, tasks and plan of one feature, each with its state and pending decisions."""
    from kitlib.lifecycle import approval_state

    out: dict[str, Any] = {}
    story = paths.story(base, feat)
    if not story.is_file():
        return {
            "story": {"state": "missing", "pending": []},
            "tasks": {"state": "missing", "pending": []},
            "plan": {"state": "missing", "pending": []},
        }
    sfm, stext = _read(story)
    parents = _ids(sfm.get("epic"))
    wanted = applicable(base, feat, parents, decs)
    approval = approval_state(base, feat, stext)
    if approval != "fresh":
        state = "unconfirmed" if approval in ("none", "unknown", None) else "stale"
    else:
        state = "confirmed"
        links = sfm.get("epic_hash") or {}
        # A compact feature stands alone: an edited group epic does not make it stale.
        for epic in [] if compact(base) else parents:
            path = epic_path(base, epic)
            if (
                path
                and links.get(epic)
                and links[epic] != hashing.draft_hash(path.read_text(encoding="utf-8"))
            ):
                state = "stale-epic"
    out["story"] = {
        "state": state,
        "by": sfm.get("confirmed_by"),
        "pending": _pending(sfm, wanted) if approval == "fresh" else [],
    }
    tasks = paths.tasks_file(base, feat)
    if not tasks.is_file():
        out["tasks"] = {"state": "missing", "pending": []}
    else:
        tfm, ttext = _read(tasks)
        if tfm.get("spec_hash") != hashing.draft_hash(stext):
            tstate = "stale-story"
        elif not tfm.get("confirmed_by"):
            tstate = "unconfirmed"
        elif tfm.get("confirmed_hash") != hashing.draft_hash(ttext):
            tstate = "stale"
        else:
            tstate = "confirmed"
        out["tasks"] = {
            "state": tstate,
            "by": tfm.get("confirmed_by"),
            "pending": _pending(tfm, wanted) if tfm.get("confirmed_by") else [],
        }
    plan = paths.plan_file(base, feat)
    if not plan.is_file():
        out["plan"] = {"state": "missing", "pending": []}
    else:
        pfm, _ = _read(plan)
        linked = pfm.get("tasks_hash")
        if (
            tasks.is_file()
            and linked
            and linked != hashing.draft_hash(tasks.read_text(encoding="utf-8"))
        ):
            pstate = "stale-tasks"
        else:
            pstate = "present"
        out["plan"] = {"state": pstate, "pending": _pending(pfm, wanted)}
    return out


def ungrouped(base: Path) -> list[str]:
    """Features with a story that no epic names: the normal case in compact, a gap in layered."""
    grouped = {feat for epic in epics(base) for feat in features_of(base, epic)}
    return [feat for feat in paths.story_ids(base) if feat not in grouped]


def status(base: Path) -> dict[str, Any]:
    decs = decisions(base)
    rows = []
    for epic in epics(base):
        rows.append(
            {
                "epic": epic,
                **epic_state(base, epic, decs),
                "features": {f: feature_state(base, f, decs) for f in features_of(base, epic)},
            }
        )
    return {
        "layout": paths.work_layout(base),
        "epics": rows,
        "features": {f: feature_state(base, f, decs) for f in ungrouped(base)},
    }


def _batch(base: Path, only: list[str] | None) -> list[str]:
    return [e for e in epics(base) if not only or e in only]


def feature_problems(base: Path, feat: str, decs=None) -> list[str]:
    """What holds one feature's plan back: its own story and tasks, nothing else."""
    row = feature_state(base, feat, decs)
    story, tasks = row["story"], row["tasks"]
    problems = []
    if story["state"] != "confirmed":
        problems.append(f"{feat}: story is {story['state']}")
    problems += [f"{feat}: story has not taken in decision {dec}" for dec in story["pending"]]
    if tasks["state"] != "confirmed":
        problems.append(f"{feat}: tasks are {tasks['state']}")
    problems += [f"{feat}: tasks have not taken in decision {dec}" for dec in tasks["pending"]]
    return problems


def plan_gate(base: Path, feat: str) -> list[str]:
    """What holds the implementation plan of one feature back.

    layered: the whole tasks layer of the feature's epics (a feature under no epic answers for
    its own tasks only). compact: the feature alone, whatever group it sits in.
    """
    parents = story_epics(base, feat)
    if parents and not compact(base):
        return gate(base, "plans", parents)
    if compact(base):
        return feature_problems(base, feat)
    row = feature_state(base, feat)["tasks"]
    return [] if row["state"] == "confirmed" else [f"{feat}: tasks are {row['state']}"]


def _features_of_batch(base: Path, only: list[str] | None) -> list[str]:
    if not only:
        return paths.story_ids(base)
    return sorted({feat for epic in _batch(base, only) for feat in features_of(base, epic)})


def gate(base: Path, layer: str, only: list[str] | None = None) -> list[str]:
    """What still holds the next layer back, for the epics in the batch (all by default).

    layered:
      stories: every epic confirmed and fresh, no pending decision.
      tasks:   every story of those epics accepted, fresh against its epic, no pending decision.
      plans:   every tasks file confirmed, fresh against its story, no pending decision.
    compact: there is no epic layer and a feature's tasks are written with its story, so
      `stories` and `tasks` never hold. `plans` lists each feature whose own story or tasks
      are not confirmed; one feature never holds another (`plan_gate`).
    """
    if layer not in LAYERS:
        raise ValueError("layer must be stories, tasks or plans")
    decs = decisions(base)
    problems: list[str] = []
    if compact(base):
        if layer != "plans":
            return problems
        for feat in _features_of_batch(base, only):
            problems += feature_problems(base, feat, decs)
        return problems
    for epic in _batch(base, only):
        state = epic_state(base, epic, decs)
        if state["state"] != EPIC_OK:
            problems.append(f"{epic}: epic is {state['state']} (chain.py confirm {epic} --by ...)")
        for dec in state["pending"]:
            problems.append(f"{epic}: decision {dec} not taken in yet")
        if layer == "stories":
            continue
        for feat in features_of(base, epic):
            row = feature_state(base, feat, decs)
            story = row["story"]
            if story["state"] != "confirmed":
                problems.append(f"{feat}: story is {story['state']}")
            for dec in story["pending"]:
                problems.append(f"{feat}: story has not taken in decision {dec}")
            if layer == "tasks":
                continue
            tasks = row["tasks"]
            if tasks["state"] != "confirmed":
                problems.append(f"{feat}: tasks are {tasks['state']}")
            for dec in tasks["pending"]:
                problems.append(f"{feat}: tasks have not taken in decision {dec}")
    return problems
