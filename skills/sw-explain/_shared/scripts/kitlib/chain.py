"""The delivery chain: feature → tasks → plans, worked one group at a time.

A project's features lie in groups (`work/<group>/FEAT-NNN/`, order in project.yaml). A
feature's tasks are written with it and confirmed by its accept; tasks changed after an accept
are confirmed on their own. A group's round (empty, features, tasks, done) is a summary, never a
gate. The next group's features may be written once this group's features are accepted.

A feature's plans may be written as soon as its own feature is accepted and its own tasks are
confirmed; no other feature holds them. A feature may have several plans, each covering the
whole feature, one task or a set of tasks (`covers:` in the plan's front matter).

Each item keeps the hash of what it was built on, so an edit marks everything below it stale:

- feature: accepted by review (approval hash) plus `decisions`.
- tasks: `spec_hash` (the feature) plus `confirmed_by`, `confirmed_hash` (the tasks without their
  progress lines), `decisions`.
- plan:  `covers`, `tasks_hash` (the tasks it covers, without their progress lines) and
  `decisions`.

A decision (an accepted DEC record) applies to the features it `affects`. Each layer lists the
decisions it has taken in (`decisions:`); one that is missing is *pending* there until that
layer is updated and confirmed again. Front matter is outside every hash, so stamping never
makes an item stale by itself.

The BA line never waits for a decision or a developer question. A pending decision, or a
blocking `stage: dev` question, holds only the plan of the feature it names (`plan_gate`); the
feature and tasks rounds, `tasks_gate` and `confirm_tasks` look at accepted features and written
tasks alone.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from kitlib import (
    blockers,
    deps,
    frontmatter,
    fsio,
    groups,
    hashing,
    identity,
    increment,
    markdown,
    paths,
    taskdoc,
    waves,
    workspace,
)

# Groups that carry no business features: the foundation, the per-app skeletons and the technical
# concerns (kitlib/concerns.py TECHNICAL_GROUP). They are worked beside the BA line, never ahead
# of it: an open feature there holds no business group back, and the BA line is offered first.
NON_BUSINESS = (paths.FOUNDATION_GROUP, "technical")
CONFIRMERS = ("human", "agent", "both")
LAYERS = ("features", "tasks", "plans")
ROUNDS = ("empty", "features", "tasks", "done")
ALL = "all"
# Every line `forge.py status` writes, and only those: a build record, not the task's content.
_PROGRESS = re.compile(r"^\s*(?:[-*]\s+)?(Status by|Status|Evidence|Checks|Blocked because)\s*:")
_TASK_ID = re.compile(r"TASK-\d{3,}-\d+")


def _read(path: Path) -> tuple[dict[str, Any], str]:
    return _parsed(path.read_text(encoding="utf-8"), path.name)


def _parsed(text: str, name: str) -> tuple[dict[str, Any], str]:
    parsed = frontmatter.parse(text)
    if parsed.error:
        raise ValueError(f"{name}: {parsed.error}")
    return dict(parsed.fm or {}), text


def _read_tasks(base: Path, feat: str) -> tuple[dict[str, Any], str]:
    return _parsed(taskdoc.read(base, feat), f"{feat} tasks")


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


def decisions(base: Path) -> list[dict[str, Any]]:
    """Accepted DEC records with the bare IDs they affect."""
    folder = base / paths.DECISIONS
    out = []
    for path in sorted(folder.glob("DEC-*.md")) if folder.is_dir() else []:
        fm, _ = _read(path)
        if fm.get("type") != "dec" or fm.get("status") != "accepted":
            continue
        # A lifecycle move (submit, publish, defer) records where an item went, not a rule to
        # take in: it never makes a feature, its tasks or a plan wait.
        if fm.get("subtype") == "lifecycle":
            continue
        out.append({"id": str(fm.get("id") or path.stem), "affects": _ids(fm.get("affects"))})
    return out


def applicable(base: Path, item: str, ancestors: list[str] | None = None, decs=None) -> list[str]:
    """Decisions that reach this item: they affect it (or one of `ancestors`)."""
    reach = {item, *(ancestors or [])}
    found = decs if decs is not None else decisions(base)
    return [d["id"] for d in found if reach & set(d["affects"])]


def _pending(fm: dict[str, Any], wanted: list[str]) -> list[str]:
    have = set(_ids(fm.get("decisions")))
    return [d for d in wanted if d not in have]


# ---- plans and what they cover -------------------------------------------------------------


def covers(fm: dict[str, Any]) -> list[str] | str:
    """`all`, or the task IDs a plan covers. A plan without the key covers the whole feature."""
    value = fm.get("covers")
    if value is None or str(value).strip().lower() == ALL:
        return ALL
    return sorted(set(_TASK_ID.findall(str(value))))


def covered_hash(tasks_text: str, wanted: list[str] | str = ALL) -> str:
    """Hash of the tasks a plan covers. Progress lines (Status, Evidence) are not part of it."""
    body = frontmatter.parse(tasks_text).body
    lines = body.splitlines()
    chunks: list[str] = []
    for tid, block in sorted(markdown.task_blocks(body).items()):
        if wanted != ALL and tid not in wanted:
            continue
        kept = [ln.rstrip() for ln in lines[block.line - 1 : block.end] if not _PROGRESS.match(ln)]
        chunks.append("\n".join(kept).strip())
    return hashing.text_hash("\n\n".join(chunks) + "\n")


def confirmed_tasks_hash(tasks_text: str) -> str:
    """The hash a tasks file confirms to: its body as written, without the progress lines.

    `forge.py status` writes `Status:`, `Evidence:` and `Checks:` into the tasks file as work is
    done, so a built feature always carries them. Hashing them in would make every built feature
    read `tasks stale`, and `confirm` refuses a built feature: its confirmation could never hold.
    """
    body = frontmatter.parse(tasks_text).body
    kept = [ln for ln in body.splitlines() if not _PROGRESS.match(ln)]
    return hashing.body_hash("\n".join(kept) + "\n")


def _confirms(tasks_text: str, stored: str) -> bool:
    """Whether `stored` is what this tasks file confirms to."""
    return stored == confirmed_tasks_hash(tasks_text)


def _covers(tasks_text: str, wanted, stored: str) -> bool:
    """Whether a plan's `tasks_hash` matches its tasks."""
    return stored == covered_hash(tasks_text, wanted)


def plans(base: Path, feat: str) -> list[dict[str, Any]]:
    """Each plan of a feature: file, what it covers, front matter."""
    out = []
    for path in paths.plans_of(base, feat):
        fm, _ = _read(path)
        out.append({"path": path, "file": path.name, "covers": covers(fm), "fm": fm})
    return out


def plan_of_task(base: Path, feat: str, task: str) -> Path | None:
    """The plan that covers one task: the one naming it, else the whole-feature plan."""
    whole = None
    for plan in plans(base, feat):
        if plan["covers"] == ALL:
            whole = plan["path"]
        elif task in plan["covers"]:
            return plan["path"]
    return whole


def coverage_problems(base: Path, feat: str) -> list[str]:
    """A task named by two plans, or a plan naming a task the feature does not have."""
    known = set(markdown.task_blocks(frontmatter.parse(taskdoc.read(base, feat)).body))
    seen: dict[str, str] = {}
    found = []
    for plan in plans(base, feat):
        if plan["covers"] == ALL:
            continue
        for task in plan["covers"]:
            if task not in known:
                found.append(f"{plan['file']}: covers {task}, which is not an active task")
            elif task in seen:
                found.append(f"{task}: covered by {seen[task]} and {plan['file']}; keep one")
            seen.setdefault(task, plan["file"])
    return found


# ---- confirmations -------------------------------------------------------------------------


def _check_by(by: str) -> None:
    if by not in CONFIRMERS:
        raise ValueError("by must be human, agent or both")


def feature_stamp(base: Path, feat: str, fm: dict[str, Any] | None = None) -> dict[str, Any]:
    """Front matter to add when a feature is accepted: the decisions it has taken in."""
    return {"decisions": applicable(base, feat)}


def confirm_tasks(base: Path, feat: str, by: str = "human") -> str:
    _check_by(by)
    increment.guard(base, feat, "confirm changed tasks")
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        raise ValueError(f"{feat}: no feature")
    if not taskdoc.exists(base, feat):
        raise ValueError(f"{feat}: no tasks; write the tasks first")
    fm, text = _read_tasks(base, feat)
    _, stext = _read(feature_doc)
    if fm.get("spec_hash") != hashing.draft_hash(stext):
        raise ValueError(f"{feat}: tasks are stale against the feature; update them first")
    digest = confirmed_tasks_hash(text)
    taskdoc.update_fm(
        base,
        feat,
        {
            "confirmed_by": identity.stamp(by, base),
            "confirmed_hash": digest,
            "decisions": applicable(base, feat),
        },
    )
    return digest


def stamp_tasks(base: Path, feat: str) -> dict[str, Any]:
    """Link the feature's tasks to the feature as it is now; start the Tasks section if none.

    Run after writing or updating the tasks against the feature: it records the feature hash
    the tasks were written from (`spec_hash`), so an edit of the feature shows them stale.
    """
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        raise ValueError(f"{feat}: no feature")
    _, stext = _read(feature_doc)
    digest = hashing.draft_hash(stext)
    if taskdoc.exists(base, feat):
        taskdoc.update_fm(base, feat, {"spec_hash": digest})
    else:
        fm = {"feat": feat, "spec_hash": digest, "status": "draft", "assets": []}
        taskdoc.write(base, feat, frontmatter.render(fm, "\n## Tasks\n"))
    _, text = _read_tasks(base, feat)
    count = len(markdown.task_blocks(frontmatter.parse(text).body))
    return {"feat": feat, "spec_hash": digest, "tasks": count}


def tasks_freshness(base: Path, feat: str) -> str:
    """`missing`, `fresh` or `stale`: the tasks file against the feature as it is now."""
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file() or not taskdoc.exists(base, feat):
        return "missing"
    fm, _ = _read_tasks(base, feat)
    _, stext = _read(feature_doc)
    return "fresh" if fm.get("spec_hash") == hashing.draft_hash(stext) else "stale"


def stamp_plan(base: Path, feat: str, plan: Path | None = None) -> None:
    """Link each plan of a feature (or the one given) to the tasks it was written from."""
    if not taskdoc.exists(base, feat):
        return
    text = taskdoc.read(base, feat)
    for path in [plan] if plan else paths.plans_of(base, feat):
        if path.is_file():
            fm, _ = _read(path)
            _write_fm(path, {"tasks_hash": covered_hash(text, covers(fm))})


def apply(base: Path, dec: str, feat: str, layer: str, plan: str | None = None) -> None:
    """Record that one layer has taken a decision in (for a plan, which has no confirm)."""
    if layer == "feature":
        targets = [paths.feature_doc(base, feat)]
    elif layer == "tasks":
        targets = [taskdoc.source(base, feat)] if taskdoc.exists(base, feat) else []
    elif layer == "plan":
        found = paths.plans_of(base, feat)
        targets = [p for p in found if not plan or p.name == plan]
    else:
        raise ValueError("layer must be feature, tasks or plan")
    targets = [p for p in targets if p.is_file()]
    if not targets:
        raise ValueError(f"{feat}: no {layer} file")
    if dec not in {d["id"] for d in decisions(base)}:
        raise ValueError(f"{dec} is not an accepted decision")
    if layer == "tasks":
        fm, _ = _read_tasks(base, feat)
        have = _ids(fm.get("decisions"))
        if dec not in have:
            taskdoc.update_fm(base, feat, {"decisions": [*have, dec]})
        return
    for path in targets:
        fm, _ = _read(path)
        have = _ids(fm.get("decisions"))
        if dec not in have:
            _write_fm(path, {"decisions": [*have, dec]})


# ---- status --------------------------------------------------------------------------------


def feature_state(base: Path, feat: str, decs=None) -> dict[str, Any]:
    """Feature, tasks and plans of one feature, each with its state and pending decisions."""
    from kitlib.lifecycle import approval_state

    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        gone = {"state": "missing", "pending": []}
        plan = {**gone, "covered": 0, "tasks": 0}
        return {"feature": dict(gone), "tasks": dict(gone), "plan": plan, "plans": []}
    out: dict[str, Any] = {}
    sfm, stext = _read(feature_doc)
    wanted = applicable(base, feat, None, decs)
    approval = approval_state(base, feat, stext)
    if approval != "fresh":
        state = "unconfirmed" if approval in ("none", "unknown", None) else "stale"
    else:
        state = "confirmed"
    out["feature"] = {
        "state": state,
        "by": sfm.get("confirmed_by"),
        "pending": _pending(sfm, wanted) if approval == "fresh" else [],
    }
    ttext = None
    task_ids: list[str] = []
    if not taskdoc.exists(base, feat):
        out["tasks"] = {"state": "missing", "pending": []}
    else:
        tfm, ttext = _read_tasks(base, feat)
        task_ids = sorted(markdown.task_blocks(frontmatter.parse(ttext).body))
        if tfm.get("spec_hash") != hashing.draft_hash(stext):
            tstate = "stale-feature"
        elif not tfm.get("confirmed_by"):
            tstate = "unconfirmed"
        elif not _confirms(ttext, str(tfm.get("confirmed_hash") or "")):
            tstate = "stale"
        else:
            tstate = "confirmed"
        out["tasks"] = {
            "state": tstate,
            "by": tfm.get("confirmed_by"),
            "pending": _pending(tfm, wanted) if tfm.get("confirmed_by") else [],
        }
    rows = []
    planned: set[str] = set()
    for plan in plans(base, feat):
        linked = plan["fm"].get("tasks_hash")
        stale = bool(ttext and linked and not _covers(ttext, plan["covers"], linked))
        planned |= set(task_ids) if plan["covers"] == ALL else set(plan["covers"])
        rows.append(
            {
                "file": plan["file"],
                "covers": plan["covers"],
                "state": "stale-tasks" if stale else "present",
                "pending": _pending(plan["fm"], wanted),
            }
        )
    out["plans"] = rows
    out["plan"] = {
        "state": (
            "missing"
            if not rows
            else "stale-tasks"
            if any(r["state"] == "stale-tasks" for r in rows)
            else "present"
        ),
        "pending": sorted({d for r in rows for d in r["pending"]}),
        "covered": len(planned & set(task_ids)),
        "tasks": len(task_ids),
    }
    return out


def _changing(base: Path, feat: str, row: dict[str, Any]) -> bool:
    """An accepted feature with an open in-place change: it still counts as accepted for its
    group's round, so the change never sets the round back or holds a later group."""
    return row["feature"]["state"] != "confirmed" and increment.status(base, feat) in (
        *increment.ACCEPTED,
        *increment.BUILDING,
    )


def group_state(base: Path, group: str, decs=None) -> dict[str, Any]:
    """The features of one group and the round the group is in."""
    feats = {f: feature_state(base, f, decs) for f in groups.features(base, group)}
    changing = {f for f, r in feats.items() if _changing(base, f, r)}
    if not feats:
        round_ = "empty"
    elif any(r["feature"]["state"] != "confirmed" and f not in changing for f, r in feats.items()):
        round_ = "features"
    elif any(
        r["tasks"]["state"] != "confirmed" and not (f in changing and r["tasks"].get("by"))
        for f, r in feats.items()
    ):
        round_ = "tasks"
    else:
        round_ = "done"
    return {"group": group, "round": round_, "features": feats}


def status(base: Path) -> dict[str, Any]:
    decs = decisions(base)
    rows = []
    for item in groups.listed(base):
        rows.append({**group_state(base, item["name"], decs), "goal": item["goal"]})
    # Features come first: the group whose features are still open is the one to work on. With
    # every feature accepted, it is the first group that still has a feature without its tasks.
    # Business groups are offered before the foundation and technical groups, even
    # when a foundation feature was added late and leads the work order.
    business = [r for r in rows if r["group"] not in NON_BUSINESS]
    other = [r for r in rows if r["group"] in NON_BUSINESS]
    current = None
    for tier in (business, other):
        current = next((r["group"] for r in tier if r["round"] == "features"), None) or next(
            (r["group"] for r in tier if r["round"] == "tasks"), None
        )
        if current:
            break
    return {"groups": rows, "current": current}


def current_group(base: Path) -> str | None:
    """The first business group whose features are still open; else the first with tasks to write;
    then the same among the foundation and technical groups."""
    return status(base)["current"]


# ---- gates ---------------------------------------------------------------------------------


def feature_problems(base: Path, feat: str, decs=None) -> list[str]:
    """What holds one feature's plans back: its own feature and tasks, nothing else."""
    row = feature_state(base, feat, decs)
    feature_doc, tasks = row["feature"], row["tasks"]
    problems = []
    if feature_doc["state"] != "confirmed":
        problems.append(f"{feat}: feature is {feature_doc['state']}")
    problems += [
        f"{feat}: feature has not taken in decision {dec}" for dec in feature_doc["pending"]
    ]
    if tasks["state"] != "confirmed":
        problems.append(f"{feat}: tasks are {tasks['state']}")
    problems += [f"{feat}: tasks have not taken in decision {dec}" for dec in tasks["pending"]]
    return problems


def _open_features(base: Path, group: str | None, decs, skip: str | None = None) -> list[str]:
    """Features of a group that are not accepted yet: every feature is written before any feature
    of the group goes deeper."""
    if not group or group not in groups.names(base):
        return []
    out = []
    for feat, row in group_state(base, group, decs)["features"].items():
        if feat == skip:
            continue
        if row["feature"]["state"] != "confirmed":
            out.append(
                f"{feat} (group {group}): feature is not accepted yet; every feature of the "
                "group is written first"
            )
    return out


def tasks_gate(base: Path, feat: str) -> list[str]:
    """What holds the tasks of ONE feature back.

    The tasks live in the feature and are written with it, before the review, so one accept
    covers both. Only a feature it depends on holds them: that feature needs its tasks first
    (a task may wait for a task of that feature). A pending decision or an open developer
    question holds the plan (`plan_gate`), never the tasks.
    """
    problems = []
    if not paths.feature_doc(base, feat).is_file():
        problems.append(f"{feat}: no feature")
    for needed in waves.feature_deps(base, feat):
        if not taskdoc.exists(base, needed) and paths.feature_doc(base, needed).is_file():
            problems.append(f"{feat}: waits for {needed}, whose tasks are not written yet")
    # Another project's feature holds no tasks back: tasks are written from this feature alone.
    # It holds the plan back (plan_gate), where code is planned against it.
    return problems


def plan_gate(base: Path, feat: str) -> list[str]:
    """What holds the plans of ONE feature back: its own accepted feature and confirmed tasks,
    and what its feature needs in this or another project (kitlib/deps.py): a `depends_on`
    feature done or settled, a `needs_contract` feature's contract ready; the foundation and
    the skeletons of its layers built; its design confirmed. It never waits for the BA line: a
    sibling's feature still open (a new change request, say) or a sibling's tasks hold no plan."""
    from kitlib import designflow

    decs = decisions(base)
    problems = feature_problems(base, feat, decs)
    root = workspace.find_root(base)
    if root is not None:
        scope = str(workspace.load(base / workspace.FLAT_MANIFEST).get("scope") or "")
        problems += [f"{feat}: {line}" for line in deps.waits(root, scope, feat)]
        problems += frame_problems(root, scope, base, feat)
    design = designflow.waits(base, feat, "plan")
    if design:
        problems.append(f"{feat}: {design}")
    return problems + concern_problems(base, feat) + dev_question_problems(base, feat)


def _front(path: Path) -> dict[str, Any]:
    return frontmatter.parse(path.read_text(encoding="utf-8")).fm or {} if path.is_file() else {}


def frame_problems(root: Path, scope: str, base: Path, feat: str) -> list[str]:
    """The foundation, then the skeletons of the feature's app layers, are built before its plan
    (skeleton.md, Built first). The foundation counts as built once settled, as in
    kitlib/readiness.py; a feature with `code: false` waits for neither, and nothing of the
    foundation group waits for a skeleton."""
    from kitlib import skeleton

    fm = _front(paths.feature_doc(base, feat))
    if str(fm.get("code", "true")).lower() in ("false", "no", "0"):
        return []
    out = []
    gate = next(
        (p.parent.name for p in paths.feature_docs(base) if _front(p).get("kind") == "foundation"),
        None,
    )
    if (
        gate
        and gate != feat
        and not (deps.tasks_done(root, scope, gate) or deps.tasks_settled(root, scope, gate))
    ):
        out.append(f"{feat}: waits for the foundation {gate} to be built")
    if fm.get("kind") != "skeleton" and paths.group_of(base, feat) != paths.FOUNDATION_GROUP:
        out += [
            f"{feat}: waits for the skeleton {sk} to be built"
            for sk in sorted(skeleton.unbuilt_for(base, feat))
        ]
    return out


def dev_question_problems(base: Path, feat: str) -> list[str]:
    """An open blocking `stage: dev` question that names the feature holds that feature's plan.
    It never holds a feature or tasks: a business question is answered before review instead."""
    manifest = base / workspace.FLAT_MANIFEST
    scope = str(workspace.load(manifest).get("scope") or "") if manifest.is_file() else ""
    if not scope:
        return []
    blocking = {q for q, _ in blockers.blocking_questions(base, scope, feat)}
    return [
        f"{feat}: developer question {qid} is open ({title}); answer it before planning"
        for qid, title in blockers.open_questions(base, scope, feat, stage="dev")
        if qid in blocking
    ]


def concern_problems(base: Path, feat: str) -> list[str]:
    """A technical concern postponed (or left open) in sw-craft comes back before the plan."""
    return [
        f"{feat}: technical concern {tc} is open ({title}); a person decides it before "
        "planning (record.py concern decide, concern.md)"
        for tc, title in blockers.plan_concerns(base, feat)
    ]


def _earlier(base: Path, group: str, decs) -> list[str]:
    """Business groups worked before `group` whose features are not all accepted yet. Their tasks
    and plans do not hold a later group's features back."""
    out = []
    for name in groups.names(base):
        if name == group:
            break
        # Foundation, skeletons and technical concerns are drafted beside the business features
        # (the skeletons after the first split, from its screens; a foundation feature may come
        # late). Business features wait on them when they are built (forge), not here.
        if name in NON_BUSINESS:
            continue
        if group_state(base, name, decs)["round"] == "features":
            out.append(f"group {name} still has features to accept; finish them first")
    return out


def gate(base: Path, layer: str, group: str | None = None) -> list[str]:
    """What still holds a round back, for one group (the current group by default).

    features: every feature of every earlier business group is accepted.
    tasks:   the same, and every feature of the group is accepted (a pending decision or a
             blocking developer question holds no tasks; one feature alone: `tasks_gate`).
    plans:   `plan_gate` for every feature of the group (a feature never waits for a sibling).
    """
    if layer not in LAYERS:
        raise ValueError("layer must be features, tasks or plans")
    decs = decisions(base)
    names = groups.names(base)
    if group is None:
        group = current_group(base) or (names[-1] if names else None)
    if group is None:
        return []
    if group not in names:
        raise ValueError(f"unknown group {group}; known: {names}")
    if layer == "plans":
        problems: list[str] = []
        for feat in groups.features(base, group):
            problems += plan_gate(base, feat)
        return problems
    problems = _earlier(base, group, decs)
    if layer == "features":
        return problems
    for feat, row in group_state(base, group, decs)["features"].items():
        feature_doc = row["feature"]
        if feature_doc["state"] != "confirmed":
            problems.append(f"{feat}: feature is {feature_doc['state']}")
    return problems
