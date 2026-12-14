"""Boards: one generated `INDEX.md` per spec folder, all with the same shape.

    # work/refunds                         where am I
    Up: ../INDEX.md                        one link up
    Holds: the features of group refunds   what this folder is for
    Owner: sw-craft (features, tasks)       who writes here
    State: tasks round · 1/2 confirmed     one line of status
    Next: update tasks of FEAT-002         the single next action here

    | ... one row per child, columns fitted to the folder ... |

An agent goes down from the root board one link at a time and reads `Next:` at each level; it
opens an item's files only to work on that item. Boards are written by `graph.py build` (and
so by every `finish.py`), are git-ignored and are never an input.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kitlib import (
    blockers,
    chain,
    frontmatter,
    hashing,
    increment,
    labels,
    markdown,
    paths,
    progress,
    recap,
    waves,
)

HEADER_LINES = 6
_DONE = "done"


def _cell(value: object) -> str:
    return str(value if value not in (None, "") else "").replace("|", "\\|").replace("\n", " ")


def _board(
    rel: str,
    holds: str,
    owner: str,
    state: str,
    next_: str,
    columns: list[str],
    rows: list[list[object]],
    digest: str,
) -> str:
    lines = [
        f"# {rel or '.specwright'}",
        "Up: ../INDEX.md" if rel else "Up: none (this is the root board)",
        f"Holds: {holds}",
        f"Owner: {owner}",
        f"State: {state}",
        f"Next: {next_}",
        "",
    ]
    if rows:
        lines.append("| " + " | ".join(columns) + " |")
        lines.append("|" + "|".join("---" for _ in columns) + "|")
        lines += ["| " + " | ".join(_cell(c) for c in row) + " |" for row in rows]
    else:
        lines.append("Nothing here yet.")
    lines += ["", f"Generated from spec digest `{digest[:19]}` by `graph.py build`; never edit."]
    return "\n".join(lines) + "\n"


def _fm(path: Path) -> dict[str, Any]:
    try:
        return frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
    except (OSError, UnicodeError):
        return {}


def _short_hash(path: Path) -> str:
    try:
        return hashing.bytes_hash(path.read_bytes())[7:19]
    except OSError:
        return ""


def _files(folder: Path, pattern: str = "*") -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted(
        p
        for p in folder.glob(pattern)
        if p.is_file() and p.name not in (paths.VIEW_NAME, ".gitkeep") and not p.is_symlink()
    )


def _link(name: str, target: str) -> str:
    return f"[{name}]({target})"


def _ids(value: object) -> str:
    items = value if isinstance(value, list) else [value] if value else []
    return ", ".join(str(v).split(":")[-1] for v in items if str(v).strip())


# ---- work: feature, group, all groups ------------------------------------------------------


def _task_rows(base: Path, feat: str) -> tuple[list[list[object]], dict[str, str]]:
    path = paths.tasks_file(base, feat)
    if not path.is_file():
        return [], {}
    body = frontmatter.parse(path.read_text(encoding="utf-8")).body
    blocks = markdown.task_blocks(body)
    wave = waves.tasks(body)
    states = {tid: markdown.task_progress(block) for tid, block in blocks.items()}
    rows: list[list[object]] = []
    for tid in sorted(blocks, key=lambda t: (wave.get(t, 0), t)):
        block = blocks[tid]
        plan = chain.plan_of_task(base, feat, tid)
        rows.append(
            [
                wave.get(tid, 0),
                tid,
                markdown.task_layer(block.title) or "",
                states[tid],
                _ids(block.fields.get("Depends on")),
                _link(plan.name, f"{paths.PLANS}/{plan.name}") if plan else "(no plan yet)",
                block.fields.get("Evidence", ""),
            ]
        )
    return rows, states


def _ready_task(base: Path, scope: str, waiting: list[str]) -> str:
    """The first waiting task in wave order that every task it depends on has finished.

    A task split from another (`TASK-001-8` split out of `TASK-001-1`, and `TASK-001-2`
    made to wait for it) must not be named before the task it waits for; the lowest id is
    the fallback for a feature whose every open task is waiting.
    """
    for tid in waiting:
        if not progress.unmet_dependencies(base, scope, tid):
            return tid
    return waiting[0]


def _feature_next(
    base: Path, scope: str, feat: str, row: dict[str, Any], states: dict[str, str], round_: str
) -> str:
    feature_doc, tasks, plan = row["feature"], row["tasks"], row["plan"]
    if feature_doc["state"] == "missing":
        return f"write the feature of {feat}"
    if feature_doc["state"] != "confirmed":
        word = "accept" if feature_doc["state"] == "unconfirmed" else "show and accept again"
        return f"{word} the feature of {feat}"
    if feature_doc["pending"]:
        if row.get("built"):
            dec = feature_doc["pending"][0]
            return (
                f"{dec} reaches built {feat}: record that it already holds (chain.py apply), "
                f"or open a change request (record.py change --of {feat} --title '<the change>')"
            )
        return f"take decision {feature_doc['pending'][0]} into the feature of {feat}"
    if round_ == "features":
        return "wait: the group's other features are not accepted yet"
    if tasks["state"] == "missing":
        return f"write the tasks of {feat}"
    if tasks["state"] == "stale-feature":
        return f"update the tasks of {feat} (the feature changed)"
    if tasks["state"] != "confirmed":
        return f"confirm the tasks of {feat}"
    if tasks["pending"]:
        return f"take decision {tasks['pending'][0]} into the tasks of {feat}"
    stale = [p["file"] for p in row["plans"] if p["state"] == "stale-tasks"]
    if stale:
        return f"update {stale[0]} (its tasks changed)"
    if plan["tasks"] and plan["covered"] < plan["tasks"]:
        return f"plan {feat}: {plan['tasks'] - plan['covered']} task(s) have no plan"
    waiting = sorted(t for t, s in states.items() if s != _DONE)
    if waiting:
        return f"build {_ready_task(base, scope, waiting)}"
    return "done"


def _built(states: dict[str, str]) -> str:
    return f"{sum(1 for s in states.values() if s == _DONE)}/{len(states)}" if states else ""


def _reserved_title(base: Path, scope: str, feat: str) -> str:
    """The title a feature was reserved with, for a row whose feature is not written yet."""
    path = base / paths.ID_REGISTRY
    if not path.is_file():
        return ""
    column = None
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if column is None:
            column = cells.index("Title") if "Title" in cells else None
        elif cells and cells[0] == f"{scope}:{feat}" and column < len(cells):
            return cells[column]
    return ""


def _feature_summary(base: Path, scope: str, feat: str, row: dict[str, Any], round_: str) -> dict:
    task_rows, states = _task_rows(base, feat)
    asked = blockers.open_questions(base, scope, feat, stage="spec")
    blocking = [q for q, _ in blockers.blocking_questions(base, scope, feat)]
    waits = [
        dep
        for dep in waves.feature_deps(base, feat)
        if chain.feature_state(base, dep)["feature"]["state"] != "confirmed"
    ]
    fm = _fm(paths.feature_doc(base, feat))
    plan = row["plan"]
    return {
        "feat": feat,
        "title": fm.get("title") or fm.get("jira_summary") or _reserved_title(base, scope, feat),
        "brief": recap.brief_of(paths.feature_doc(base, feat)),
        "tags": _ids(fm.get("tags")),
        "milestone": str(fm.get("milestone") or ""),
        "feature": row["feature"]["state"],
        "tasks": row["tasks"]["state"],
        "plans": f"{plan['covered']}/{plan['tasks']}" if plan["tasks"] else "",
        "built": _built(states),
        "states": states,
        "task_rows": task_rows,
        "next": _feature_next(
            base,
            scope,
            feat,
            {**row, "built": str(fm.get("status")) in increment.BUILT},
            states,
            round_,
        ),
        "blocked": ", ".join([*blocking, *waits]),
        "open": len(asked),
        "depends": ", ".join(waves.feature_deps(base, feat)),
        "status": str(fm.get("status", "reserved")),
    }


def _work(base: Path, scope: str, digest: str) -> tuple[dict[str, str], str, str]:
    """Boards under `work/`, plus the State and Next lines the root board repeats."""
    out: dict[str, str] = {}
    status = chain.status(base)
    group_rows: list[list[object]] = []
    root_next = "shape the first group of features (sw-craft)"
    root_state = "no group yet"
    for order, group in enumerate(status["groups"], 1):
        name, round_ = group["group"], group["round"]
        wave = waves.feature_docs(base, name)
        feats = [
            _feature_summary(base, scope, feat, row, round_)
            for feat, row in group["features"].items()
        ]
        feats.sort(key=lambda f: (wave.get(f["feat"], 0), f["feat"]))
        for item in feats:
            feat = item["feat"]
            rel = f"{paths.WORK}/{name}/{feat}"
            out[rel] = _board(
                rel,
                f"feature {feat}: "
                + (item["brief"] or "its feature, tasks, plans, review and diagrams"),
                "sw-craft (feature, tasks) · sw-forge (plans, task status)",
                f"feature {item['feature']} · tasks {item['tasks']} · "
                f"plans {item['plans'] or '0/0'}"
                f" tasks covered · built {item['built'] or '0/0'}",
                item["next"],
                ["Wave", "Task", "Layer", "Status", "Depends on", "Plan", "Evidence"],
                item["task_rows"],
                digest,
            )
            out.update(_feature_folders(base, feat, rel, item["states"], digest))
        accepted = sum(1 for f in feats if f["feature"] == "confirmed")
        confirmed = sum(1 for f in feats if f["tasks"] == "confirmed")
        done = sum(1 for f in feats if f["next"] == "done")
        waiting = [f for f in feats if f["next"] != "done" and not f["next"].startswith("wait")]
        group_next = waiting[0]["next"] if waiting else ("done" if feats else "reserve features")
        state = (
            f"{round_} round · features {accepted}/{len(feats)} accepted · "
            f"tasks {confirmed}/{len(feats)} confirmed · {done}/{len(feats)} built"
        )
        rel = f"{paths.WORK}/{name}"
        out[rel] = _board(
            rel,
            f"the features of group {name}" + (f": {group['goal']}" if group.get("goal") else ""),
            "sw-craft (features, tasks) · sw-forge (plans)",
            state,
            group_next,
            [
                "Wave",
                "Feature",
                "Title",
                "Brief",
                "Milestone",
                "Tags",
                "Feature",
                "Tasks",
                "Plans",
                "Built",
                "Next",
                "Blocked by",
                "Open",
            ],
            [
                [
                    wave.get(f["feat"], 0),
                    _link(f["feat"], f"{f['feat']}/{paths.VIEW_NAME}"),
                    f["title"],
                    f["brief"],
                    f["milestone"],
                    f["tags"],
                    f["feature"],
                    f["tasks"],
                    f["plans"],
                    f["built"],
                    f["next"],
                    f["blocked"],
                    f["open"] or "",
                ]
                for f in feats
            ],
            digest,
        )
        group_rows.append(
            [
                order,
                _link(name, f"{name}/{paths.VIEW_NAME}"),
                group.get("goal", ""),
                round_,
                f"{accepted}/{len(feats)}",
                f"{confirmed}/{len(feats)}",
                f"{done}/{len(feats)}",
                group_next,
            ]
        )
        if name == status["current"]:
            root_next, root_state = group_next, f"group {name}: {state}"
    if status["groups"] and status["current"] is None:
        unfinished = [r for r in group_rows if r[7] not in ("done", "reserve features")]
        root_next = unfinished[0][7] if unfinished else "every group is built; shape the next one"
        root_state = "every feature is accepted and every feature has confirmed tasks"
    current_milestone = next((m for m in labels.summary(base) if m.get("current")), None)
    if current_milestone:
        root_state += (
            f" · milestone {current_milestone['name']}: {current_milestone['done']}/"
            f"{len(current_milestone['features'])} built"
        )
    out[paths.WORK] = _board(
        paths.WORK,
        "what is built: one folder per group, in work order",
        "sw-craft (features, tasks) · sw-forge (plans)",
        root_state,
        root_next,
        ["Order", "Group", "Goal", "Round", "Features", "Tasks", "Built", "Next"],
        group_rows,
        digest,
    )
    return out, root_state, root_next


def _feature_folders(
    base: Path, feat: str, rel: str, states: dict[str, str], digest: str
) -> dict[str, str]:
    out: dict[str, str] = {}
    row = chain.feature_state(base, feat)
    prompts = set(paths.session_tasks(base, feat))
    tasks = sorted(states)
    plan_rows = []
    for plan in row["plans"]:
        covered = tasks if plan["covers"] == chain.ALL else plan["covers"]
        written = sum(1 for t in covered if t in prompts)
        plan_rows.append(
            [
                plan["file"],
                "all tasks" if plan["covers"] == chain.ALL else ", ".join(plan["covers"]),
                "stale" if plan["state"] == "stale-tasks" else "fresh",
                f"{written}/{len(covered)}",
                ", ".join(plan["pending"]),
            ]
        )
    if paths.plan_dir(base, feat).is_dir() or plan_rows:
        unplanned = row["plan"]["tasks"] - row["plan"]["covered"]
        stale = [r[0] for r in plan_rows if r[2] == "stale"]
        out[f"{rel}/{paths.PLANS}"] = _board(
            f"{rel}/{paths.PLANS}",
            f"the implementation plans of {feat}; prompts/ holds the derived session prompts",
            "sw-forge",
            f"{len(plan_rows)} plan(s) · {row['plan']['covered']}/{row['plan']['tasks']} tasks "
            "covered",
            f"update {stale[0]}"
            if stale
            else f"plan the {unplanned} task(s) without a plan"
            if unplanned
            else "nothing; every task has a fresh plan",
            ["Plan", "Covers", "Against tasks", "Prompts written", "Decisions to take in"],
            plan_rows,
            digest,
        )
    review = _files(paths.review_dir(base, feat))
    if review:
        out[f"{rel}/{paths.REVIEW}"] = _board(
            f"{rel}/{paths.REVIEW}",
            f"the review of {feat}: pack and brief (derived), debate record, checklist",
            "sw-craft",
            f"{len(review)} file(s)",
            "nothing here; review runs from sw-craft",
            ["File", "Result", "Hash reviewed"],
            [
                [p.name, _fm(p).get("result", _fm(p).get("status", "")), _short_feature(p)]
                for p in review
            ],
            digest,
        )
    pictures = _files(paths.diagrams_dir(base, feat))
    if pictures:
        out[f"{rel}/{paths.DIAGRAMS}"] = _board(
            f"{rel}/{paths.DIAGRAMS}",
            f"the pictures of {feat}: each .svg is drawn from the .json beside it",
            "sw-craft",
            f"{sum(1 for p in pictures if p.suffix == '.svg')} picture(s)",
            "nothing here; pictures are drawn from sw-craft",
            ["File", "Kind", "Hash"],
            [[p.name, p.suffix.lstrip("."), _short_hash(p)] for p in pictures],
            digest,
        )
    return out


def _short_feature(path: Path) -> str:
    fm = _fm(path)
    value = str(fm.get("draft_hash") or fm.get("feature_hash") or fm.get("sha256") or "")
    return value.removeprefix("sha256:")[:12]


# ---- inputs, analysis, records -------------------------------------------------------------


def _used_by(graph, scope: str) -> dict[str, list[str]]:
    """Item ID → the features that cite, use or were shaped from it."""
    found: dict[str, list[str]] = {}
    if graph is None:
        return found
    for edge in graph.edges:
        if edge.rel in ("sourced_from", "uses_asset", "shaped_from") and ":FEAT-" in edge.src:
            found.setdefault(edge.dst.split(":")[-1], []).append(edge.src.split(":")[-1])
    return {k: sorted(set(v)) for k, v in found.items()}


def _simple(rel: str, holds: str, owner: str, noun: str, columns, rows, digest, next_="") -> str:
    return _board(
        rel,
        holds,
        owner,
        f"{len(rows)} {noun}",
        next_ or "nothing here; this folder is read, not worked",
        columns,
        rows,
        digest,
    )


def _inputs(base: Path, used: dict[str, list[str]], digest: str) -> dict[str, str]:
    out: dict[str, str] = {}
    sources = []
    for path in _files(base / paths.SOURCES, "SRC-*.md"):
        fm = _fm(path)
        ident = str(fm.get("id") or path.name.split("--")[0])
        sources.append(
            [
                ident,
                fm.get("title", ""),
                fm.get("kind", fm.get("type", "")),
                _short_hash(path),
                ", ".join(used.get(ident, [])),
                path.name,
            ]
        )
    out[paths.SOURCES] = _simple(
        paths.SOURCES,
        "source snapshots (SRC-NNNN), never edited; raw/ keeps the original bytes",
        "sw-craft",
        "snapshot(s)",
        ["Source", "Title", "Kind", "Hash", "Used by", "File"],
        sources,
        digest,
    )
    assets = [
        [p.name, p.suffix.lstrip(".") or "file", _short_hash(p), ", ".join(used.get(p.stem, []))]
        for p in _files(base / paths.ASSETS)
    ]
    out[paths.ASSETS] = _simple(
        paths.ASSETS,
        "mockups, images and files the user gave; IDs in .metadata/asset-registry.md",
        "sw-craft (assets capability)",
        "file(s)",
        ["File", "Kind", "Hash", "Used by"],
        assets,
        digest,
    )
    snaps = [
        [p.relative_to(base / paths.SNAPSHOTS).as_posix(), _fm(p).get("title", ""), _short_hash(p)]
        for p in _files(base / paths.SNAPSHOTS, "**/*.md")
    ]
    out[paths.SNAPSHOTS] = _simple(
        paths.SNAPSHOTS,
        "copies of tracker issues and wiki pages, as last read",
        "sw-craft · sw-ship",
        "copy(ies)",
        ["File", "Title", "Hash"],
        snaps,
        digest,
    )
    out[paths.INPUTS] = _board(
        paths.INPUTS,
        "stage 1, what was given; cite it, never edit it",
        "sw-craft",
        f"{len(sources)} source(s) · {len(assets)} asset(s) · {len(snaps)} snapshot(s)",
        "nothing here; import more with sw-craft when the user gives more",
        ["Folder", "Holds", "Items"],
        [
            [_link("sources", f"sources/{paths.VIEW_NAME}"), "source snapshots", len(sources)],
            [_link("assets", f"assets/{paths.VIEW_NAME}"), "mockups, images, files", len(assets)],
            [
                _link("snapshots", f"snapshots/{paths.VIEW_NAME}"),
                "tracker and wiki copies",
                len(snaps),
            ],
        ],
        digest,
    )
    return out


def _analysis(base: Path, used: dict[str, list[str]], digest: str) -> dict[str, str]:
    out: dict[str, str] = {}
    ideas = []
    for path in _files(base / paths.IDEAS, "*.md"):
        fm = _fm(path)
        ident = str(fm.get("id") or path.stem)
        ideas.append(
            [ident, fm.get("title", ""), fm.get("status", ""), ", ".join(used.get(ident, []))]
        )
    out[paths.IDEAS] = _simple(
        paths.IDEAS,
        "idea briefs: purpose, people, value, the proposed slices",
        "sw-craft",
        "idea(s)",
        ["Idea", "Title", "Status", "Became"],
        ideas,
        digest,
    )
    for rel, holds in (
        (paths.BASELINE, "the as-is register of a legacy backlog and its split proposal"),
        (paths.CANDIDATES, "candidate facts and conflicts found in sources, one file per worker"),
    ):
        rows = [[p.name, p.suffix.lstrip("."), _short_hash(p)] for p in _files(base / rel)]
        out[rel] = _simple(
            rel, holds, "sw-craft", "file(s)", ["File", "Kind", "Hash"], rows, digest
        )
    other = [
        p.relative_to(base / paths.ANALYSIS).as_posix()
        for p in _files(base / paths.ANALYSIS, "**/*")
        if p.relative_to(base / paths.ANALYSIS).parts[0] not in ("ideas", "baseline", "candidates")
    ]
    open_ideas = [r[0] for r in ideas if r[2] not in ("accepted", "shaped", "done", "withdrawn")]
    out[paths.ANALYSIS] = _board(
        paths.ANALYSIS,
        "stage 2, what was understood: ideas, the as-is baseline, candidate facts",
        "sw-craft",
        f"{len(ideas)} idea(s) · {len(other)} other file(s)",
        f"shape idea {open_ideas[0]} (sw-craft)" if open_ideas else "nothing here",
        ["Folder or file", "Holds", "Items"],
        [
            [_link("ideas", f"ideas/{paths.VIEW_NAME}"), "idea briefs", len(ideas)],
            [
                _link("baseline", f"baseline/{paths.VIEW_NAME}"),
                "as-is register",
                len(_files(base / paths.BASELINE)),
            ],
            [
                _link("candidates", f"candidates/{paths.VIEW_NAME}"),
                "facts and conflicts",
                len(_files(base / paths.CANDIDATES)),
            ],
            *[[name, "analysis file", ""] for name in other],
        ],
        digest,
    )
    return out


def _records(base: Path, digest: str) -> tuple[dict[str, str], int]:
    out: dict[str, str] = {}
    totals = []
    blocking_open = 0
    for rel, name, prefixes, holds in (
        (paths.QUESTIONS, "questions", ("Q",), "questions (Q-NNN) and their answers"),
        (paths.DECISIONS, "decisions", ("DEC",), "decisions (DEC-NNN), accepted splits included"),
        (paths.CHANGES, "changes", ("CR", "AMD"), "change requests (CR-NNN) and amendments"),
        (paths.CONCERNS, "concerns", ("TC",), "technical concerns (TC-NNN) and their outcome"),
    ):
        rows = []
        open_ = 0
        for prefix in prefixes:
            for path in paths.record_files(base, prefix):
                fm = _fm(path)
                status = str(fm.get("status", ""))
                blocks = ""
                if prefix == "Q" and status in ("open", "asked", "draft", "deferred"):
                    open_ += 1
                    if str(fm.get("blocking", "")).lower() in ("true", "yes"):
                        blocks = _ids(fm.get("affects"))
                        blocking_open += 1
                if prefix == "TC" and status == "open":
                    open_ += 1
                rows.append(
                    [
                        str(fm.get("id") or path.name.split("--")[0]),
                        fm.get("title", ""),
                        status,
                        _ids(fm.get("affects") or fm.get("target") or fm.get("touches")),
                        blocks,
                    ]
                )
        out[rel] = _board(
            rel,
            holds,
            "record.py (sw-craft)",
            f"{len(rows)} record(s)" + (f" · {open_} open" if open_ else ""),
            (
                "discuss the open concerns with the owner (concern.md)"
                if name == "concerns"
                else "answer the open questions with the owner (record.py q answer)"
            )
            if open_
            else "nothing here",
            ["Record", "Title", "Status", "Affects", "Blocks"],
            rows,
            digest,
        )
        totals.append([_link(name, f"{name}/{paths.VIEW_NAME}"), holds, len(rows), open_ or ""])
    out[paths.RECORDS] = _board(
        paths.RECORDS,
        "stage 4, what was decided and why",
        "record.py (sw-craft)",
        f"{sum(t[2] for t in totals)} record(s) · {blocking_open} blocking question(s) open",
        "answer the blocking questions first" if blocking_open else "nothing here",
        ["Folder", "Holds", "Records", "Open"],
        totals,
        digest,
    )
    return out, blocking_open


def render(base: Path, scope: str, digest: str, graph=None) -> dict[str, str]:
    """Every board of one project, keyed by folder path relative to the project (`""` = root)."""
    used = _used_by(graph, scope)
    out: dict[str, str] = {}
    out.update(_inputs(base, used, digest))
    out.update(_analysis(base, used, digest))
    work, state, next_ = _work(base, scope, digest)
    out.update(work)
    records, blocking = _records(base, digest)
    out.update(records)
    if blocking:
        next_ = f"answer {blocking} blocking question(s) in records/questions, then: {next_}"
    stage_rows = [
        [_link("inputs", f"inputs/{paths.VIEW_NAME}"), "1 what was given", ""],
        [_link("analysis", f"analysis/{paths.VIEW_NAME}"), "2 what was understood", ""],
        [_link("work", f"work/{paths.VIEW_NAME}"), "3 what is built", state],
        [_link("records", f"records/{paths.VIEW_NAME}"), "4 what was decided", ""],
    ]
    for group in chain.status(base)["groups"]:
        name = group["group"]
        stage_rows.append(
            [
                _link(f"work/{name}", f"work/{name}/{paths.VIEW_NAME}"),
                group.get("goal") or f"group {name}",
                f"{group['round']} round · {len(group['features'])} feature(s)",
            ]
        )
    out[""] = _board(
        "",
        f"the specification of project {scope}: inputs, analysis, work by group, records",
        "sw-start routes; each stage names its owner",
        state,
        next_,
        ["Stage or group", "Holds", "State"],
        stage_rows,
        digest,
    )
    return {rel: text for rel, text in out.items() if rel == "" or (base / rel).is_dir()}
