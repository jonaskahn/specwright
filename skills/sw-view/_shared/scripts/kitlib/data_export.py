"""One exporter per data kind: map what the owner skill already reads into the schema.

Every exporter is ``export_<kind>(root, scopes) -> payload`` and only reads. It returns the lists
(and top-level fields) that ``dataformat.KINDS`` names for the kind; ``dataformat.write_kind``
orders, validates and writes them.
"""

from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

from kitlib import (
    activity,
    chain,
    changes,
    coderoots,
    dataformat,
    deps,
    frontmatter,
    graph,
    graph_query,
    history,
    identity,
    ids,
    labels,
    markdown,
    paths,
    plan_doc,
    progress,
    purpose,
    rtm,
    schema,
    tables,
    waves,
    workspace,
)
from kitlib import tracker as tracker_lib
from kitlib.dataformat import DataError, norm, norm_date, posix
from kitlib.writelog import REMOTE_SKILLS
from kitlib.writelog import read as read_write_log

RECORD_KINDS = ("q", "dec", "cr", "amendment")
SOURCE_KINDS = ("src", "snapshot")
_GATE = re.compile(r"Gate:\s*([a-z-]+)")
_SPLIT = re.compile(r"[|,;]")
_COVERS = re.compile(r"covers\s+(.+)$")
_TASK_KEY = re.compile(r"TASK-\d+-\d+")
# Plan statuses from least to most advanced: the feature shows the furthest one.
PLAN_ORDER = ("draft", "ready", "in-progress", "done")
ACTIVITY_MAX = 40


def _base(root: Path, scope: str) -> Path:
    return workspace.scope_dir(root, scope)


def _rel(path: Path, base: Path) -> str | None:
    try:
        return posix(path.resolve().relative_to(base.resolve()))
    except ValueError:
        return None


def _scope_of(key: str) -> str | None:
    head, sep, _ = key.partition(":")
    return head if sep and ids.is_scope(head) else None


def _in(key: str, scopes: list[str]) -> bool:
    return _scope_of(key) in scopes


def _list(value: Any) -> list[str]:
    if value is None:
        return []
    items = value if isinstance(value, (list, tuple, set)) else [value]
    return sorted({text for item in items if (text := norm(item))})


def _gate(base: Path) -> str | None:
    path = base / paths.LINT_REPORT
    if not path.is_file():
        return None
    found = _GATE.search(path.read_text(encoding="utf-8"))
    return found.group(1) if found else None


def _entities(root: Path) -> dict[str, rtm.Entity]:
    try:
        return rtm.scan(root)[0]
    except ValueError as exc:
        raise DataError(f"cannot read the spec files: {exc}") from exc


def _table(base: Path, rel: str, header: list[str]) -> list[list[str]]:
    try:
        doc = rtm.read_table(base / rel, header)
    except ValueError as exc:
        raise DataError(str(exc)) from exc
    return doc.table.rows if doc.table else []


# ---------------------------------------------------------------------------- graph


def export_graph(root: Path, scopes: list[str]) -> dict[str, Any]:
    store = graph_query.Store(root, scopes[0] if len(scopes) == 1 else None)
    fresh = store.freshness()
    if fresh != "fresh":
        raise DataError(
            f"the knowledge graph is {fresh}; "
            f"run: python3 <skill>/_shared/scripts/graph.py build --cwd {root}"
        )
    nodes = []
    for node in store.nodes():
        loc, _, line = node["loc"].rpartition(":")
        if not line.isdigit():
            loc, line = node["loc"], "0"
        row: dict[str, Any] = {
            "key": node["key"],
            "kind": node["kind"],
            "status": norm(node["status"]),
            "title": dataformat.clean_text(node["title"]) or node["key"],
            "scope": _scope_of(node["key"]),
            "path": posix(loc),
            "line": int(line),
            "tracker": None,
            "aliases": sorted({a for a in node.get("aliases", "").split("|") if a}),
            "station": None,
            "condition": None,
        }
        if node["kind"] == "feat":
            shard = store.shard(node)
            lifecycle = shard.get("lifecycle") or {}
            row["tracker"] = norm(shard.get("tracker"))
            row["station"] = norm(lifecycle.get("station"))
            row["condition"] = norm(lifecycle.get("condition"))
        nodes.append(row)
    edges = [
        {
            "from": e.src,
            "rel": e.rel,
            "to": e.dst,
            "class": e.cls,
            "file": posix(e.file),
            "line": e.line,
            "resolution": norm(e.res),
        }
        for e in store.edges("out")
    ]
    nodes.sort(key=lambda r: r["key"])
    edges.sort(
        key=lambda r: (
            r["from"],
            r["rel"],
            r["to"],
            r["class"],
            r["file"] or "",
            r["line"],
            r["resolution"] or "",
        )
    )
    return {"nodes": nodes, "edges": edges}


# ---------------------------------------------------------------------------- features


def _status_module():
    scripts = Path(__file__).resolve().parent.parent
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    try:
        import status  # noqa: PLC0415
    except ImportError as exc:  # a skill that does not ship the status capability
        raise DataError("features.json needs the status capability (sw-start ships it)") from exc
    return status


def _snapshot_date(base: Path, cell: str | None) -> str | None:
    if not cell or cell in dataformat.PLACEHOLDERS:
        return None
    candidate = (base / cell).resolve()
    if not candidate.is_relative_to(base.resolve()) or not candidate.is_file():
        return None
    fm = frontmatter.parse(candidate.read_text(encoding="utf-8")).fm or {}
    return norm_date(fm.get("fetched_at", fm.get("updated")))


def export_features(root: Path, scopes: list[str]) -> dict[str, Any]:
    status = _status_module()
    report = status.build_report(root, scopes, today=date(2000, 1, 1))
    entities = _entities(root)
    children: dict[str, int] = {}
    for entity in entities.values():
        if entity.kind in ("ac", "task") and not entity.withdrawn and entity.parent:
            key = f"{entity.parent}|{entity.kind}"
            children[key] = children.get(key, 0) + 1
    rows = []
    lanes_of: dict[str, list[dict]] = {}
    for item in report["features"]:
        key = item["id"]
        scope = key.split(":")[0]
        base = _base(root, scope)
        entity = entities.get(key)
        fm = entity.fm if entity else {}
        registry = _table(base, paths.ID_REGISTRY, list(schema.REGISTRY_COLUMNS))
        cell = next(
            (
                row[schema.REGISTRY_COLUMNS.index("Last snapshot")]
                for row in registry
                if row[0] in (key, key.split(":", 1)[1])
            ),
            None,
        )
        feat = key.split(":", 1)[1]
        group = paths.group_of(base, feat)
        chain_row = chain.feature_state(base, feat)
        lanes = lanes_of.setdefault(scope, chain.status(base)["groups"])
        lane = next((g for g in lanes if g["group"] == group), None)
        states = [markdown.task_progress(b) for b in progress.task_blocks(base, feat).values()]
        plan_status, has_contract = _plan_summary(base, feat)
        rows.append(
            {
                "group": group,
                "groupOrder": lanes.index(lane) + 1 if lane else 0,
                "groupGoal": norm(dataformat.clean_text(lane.get("goal") or "")) if lane else None,
                "groupRound": lane["round"] if lane else None,
                "wave": waves.feature_docs(base, group).get(feat, 0) if group else 0,
                "milestone": norm(str(fm.get("milestone") or "").strip() or None),
                "tags": _list(fm.get("tags")),
                "dependsOn": [
                    d if ":" in d else f"{scope}:{d}" for d in _list(fm.get("depends_on"))
                ],
                "needsContract": [
                    d if ":" in d else f"{scope}:{d}" for d in _list(fm.get("needs_contract"))
                ],
                # What still holds it back, here or in another project (kitlib/deps.py):
                # `done:API:FEAT-003` waits for it to be built, `contract:...` for its contract.
                # Sorted: the console's data contract requires every list to be ordered.
                "waitsFor": sorted(
                    f"{'done' if d.kind == 'depends_on' else 'contract'}:{d.key}"
                    for d in deps.of_feature(root, scope, feat)
                    if deps.unmet(root, d)
                ),
                "featureState": chain_row["feature"]["state"],
                "tasksState": chain_row["tasks"]["state"],
                "planCount": len(chain_row["plans"]),
                "plannedTasks": chain_row["plan"]["covered"],
                "doneTasks": sum(1 for s in states if s == "done"),
                "planStatus": plan_status,
                "hasContract": has_contract,
                "changeIds": sorted(f"{scope}:{cr}" for _, cr in changes.touching(base, feat)),
                "id": key,
                "scope": scope,
                "title": dataformat.clean_text(fm.get("title") or key),
                "state": str(item["state"]),
                "station": norm(item["station"]),
                "condition": norm(item["condition"]),
                "blockers": _list(item["blockers"]),
                "lint": norm(item["lint"]),
                "illustration": norm(item.get("illustration")),
                "tracker": norm(item["tracker"]),
                "drift": norm(item["drift"]),
                "openQuestions": _list(item["open_questions"]),
                "openChanges": _list(item["open_changes"]),
                "signoff": norm(item["signoff"]),
                "confirmedBy": norm(identity.mode_of(fm.get("confirmed_by")) or None),
                "acceptedBy": norm(identity.words(fm.get("confirmed_by")) or None),
                "tasksConfirmedBy": norm(identity.words(chain_row["tasks"].get("by")) or None),
                "updated": norm_date(fm.get("updated")),
                "snapshotDate": _snapshot_date(base, cell),
                "next": norm(item["next"]),
                "turn": norm(item["turn"]),
                "bo": _list(fm.get("bo")),
                "acCount": children.get(f"{key}|ac", 0),
                "taskCount": children.get(f"{key}|task", 0),
                "path": _rel(entity.path, base) if entity else None,
                "line": 1,
            }
        )
    rows.sort(key=lambda r: r["id"])
    return {
        "rows": rows,
        "ideas": _ideas(root, scopes, entities),
        "changes": _changes(root, scopes),
    }


def _changes(root: Path, scopes: list[str]) -> list[dict]:
    """Every nested change request with its own stage, accept, tasks and plan state."""
    out = []
    for scope in scopes:
        base = _base(root, scope)
        for feat, found in changes.all_states(base).items():
            for item in found:
                out.append(
                    {
                        "id": f"{scope}:{item['id']}",
                        "feature": f"{scope}:{feat}",
                        "features": [f"{scope}:{f}" for f in item["stories"]],
                        "scope": scope,
                        "title": dataformat.clean_text(item["title"]),
                        "status": norm(item["status"]),
                        "stage": item["stage"],
                        "acceptState": item["accept"]["state"],
                        "acceptedBy": norm(identity.words(item["accept"]["by"]) or None),
                        "tasksState": item["tasks"]["state"],
                        "tasksConfirmedBy": norm(identity.words(item["tasks"]["by"]) or None),
                        "planState": item["plan"]["state"],
                        "taskCount": item["tasks"]["tasks"],
                        "plannedTasks": item["plan"]["covered"],
                        "doneTasks": item["done_tasks"],
                        "criteria": sorted(item["criteria"]),
                        "changes": [f"{scope}:{c}" for c in item["changes"]],
                        "mustNotChange": sorted(item["must_not_change"]),
                        "tasks": sorted(
                            f"{scope}:{t}" for t in changes.task_blocks(base, feat, item["id"])
                        ),
                        "blockers": sorted(dataformat.clean_text(b) for b in item["blockers"]),
                        "next": norm(dataformat.clean_text(item["next"])),
                        "created": norm_date(item["created"]),
                        "path": item["path"],
                        "line": 1,
                    }
                )
    out.sort(key=lambda r: r["id"])
    return out


def _ideas(root: Path, scopes: list[str], entities: dict[str, rtm.Entity]) -> list[dict]:
    """Each idea brief: its agreement, whether it can be agreed, its slices and features."""
    out = []
    for scope in scopes:
        base = _base(root, scope)
        depth = workspace.governance(root, scope)["depth"]
        folder = base / paths.IDEAS
        for path in sorted(folder.glob("IDEA-*.md")) if folder.is_dir() else []:
            idea = path.stem
            try:
                fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
                agreement = purpose.status(base, idea)
                errors, _ = purpose.check(base, idea, depth)
            except ValueError:
                continue
            shaped = sorted(
                e.key
                for e in entities.values()
                if e.kind == "feature"
                and e.key.startswith(scope + ":")
                and idea in _list(e.fm.get("idea"))
                and not e.withdrawn
            )
            out.append(
                {
                    "id": f"{scope}:{idea}",
                    "scope": scope,
                    "title": dataformat.clean_text(fm.get("title") or idea),
                    "status": norm(fm.get("status")),
                    "agreement": agreement if agreement in ("none", "fresh", "stale") else "none",
                    "ready": not errors,
                    "slices": _slices(path),
                    "features": shaped,
                    "updated": norm_date(fm.get("updated")),
                    "path": _rel(path, base),
                }
            )
    return sorted(out, key=lambda r: r["id"])


def _slices(path: Path) -> int:
    """Rows of the brief's Proposed slices table, placeholders left out."""
    body = frontmatter.parse(path.read_text(encoding="utf-8")).body
    section = markdown.sections(body).get("Proposed slices")
    if section is None:
        return 0
    doc = tables.parse("\n".join(line for _, line in section.lines))
    rows = doc.table.rows if doc.table else []
    return sum(1 for row in rows if row and row[0].strip() and not row[0].strip().startswith("<"))


def _plan_summary(base: Path, feat: str) -> tuple[str | None, bool]:
    """The furthest status among the feature's plans, and whether a ready one has a Contract."""
    best: str | None = None
    contract = False
    for plan in plan_doc.load_all(base, feat):
        status = str(plan.fm.get("status") or "draft").strip().lower()
        if status in PLAN_ORDER and (
            best is None or PLAN_ORDER.index(status) > PLAN_ORDER.index(best)
        ):
            best = status
        if status in deps.CONTRACT_READY and deps.CONTRACT_SECTION in plan.sections:
            text = plan.section_text(deps.CONTRACT_SECTION).strip().lower()
            contract = contract or text not in ("", "none", "none.", "unknown", "tbd")
    return best, contract


# ---------------------------------------------------------------------------- scopes


def export_scopes(root: Path, scopes: list[str]) -> dict[str, Any]:
    entities = _entities(root)
    rows = []
    groups: list[dict[str, Any]] = []
    milestones: list[dict[str, Any]] = []
    for scope in scopes:
        base = _base(root, scope)
        manifest_file = base / workspace.FLAT_MANIFEST
        manifest = workspace.load(manifest_file) if manifest_file.is_file() else {}
        mine = [e for e in entities.values() if e.key.startswith(scope + ":") and not e.withdrawn]

        def count(*kinds: str, _mine=mine) -> int:
            return sum(1 for e in _mine if e.kind in kinds and not e.fm.get("card"))

        found = tracker_lib.of(manifest)
        work = chain.status(base)
        for order, lane in enumerate(work["groups"], 1):
            groups.append(
                {
                    "scope": scope,
                    "name": lane["group"],
                    "order": order,
                    "goal": norm(dataformat.clean_text(lane.get("goal") or "")),
                    "round": lane["round"],
                    "current": lane["group"] == work["current"],
                    "features": len(lane["features"]),
                }
            )
        current_milestone = None
        for order, item in enumerate([m for m in labels.summary(base) if m.get("name")], 1):
            current_milestone = item["name"] if item["current"] else current_milestone
            milestones.append(
                {
                    "scope": scope,
                    "name": item["name"],
                    "order": order,
                    "goal": norm(dataformat.clean_text(item.get("goal") or "")),
                    "due": item.get("due") or None,
                    "current": item["current"],
                    "features": len(item["features"]),
                    "done": item["done"],
                }
            )
        rows.append(
            {
                "codeRoots": _list([r.get("path") for r in coderoots.registered(root, scope)]),
                "currentGroup": work["current"],
                "currentMilestone": current_milestone,
                "scope": scope,
                "name": dataformat.clean_text(manifest.get("name") or scope),
                "trackerKind": found.kind,
                "trackerPlace": norm(found.place if found.configured else None),
                "features": count("feature"),
                "acs": count("ac"),
                "tasks": count("task"),
                "records": count(*RECORD_KINDS),
                "sources": count(*SOURCE_KINDS),
                "gate": _gate(base),
            }
        )
    rows.sort(key=lambda r: r["scope"])
    groups.sort(key=lambda r: (r["scope"], r["order"]))
    milestones.sort(key=lambda r: (r["scope"], r["order"]))
    return {"rows": rows, "groups": groups, "milestones": milestones}


# ---------------------------------------------------------------------------- spec records


def _task_places(base: Path, feat: str) -> dict[str, dict[str, str | None]]:
    """Per task of one feature: the plan file that covers it, its session, why it is blocked."""
    out: dict[str, dict[str, str | None]] = {}
    blocks = progress.task_blocks(base, feat)
    sessions: dict[str, str] = {}
    folder = paths.prompts_dir(base, feat)
    for path in sorted(folder.glob("SESSION-*.md")) if folder.is_dir() else []:
        for line in path.read_text(encoding="utf-8").splitlines()[:6]:
            found = _COVERS.search(line)
            if found:
                for tid in _TASK_KEY.findall(found.group(1)):
                    sessions.setdefault(tid, path.stem)
                break
    for tid, block in blocks.items():
        plan = chain.plan_of_task(base, feat, tid)
        planned = plan_doc.parse(plan) if plan else None
        out[tid] = {
            "plan": plan.name if planned and tid in planned.tasks else None,
            "session": sessions.get(tid),
            "blockedBecause": norm(block.field_line("Blocked because")),
            "statusBy": norm(block.field_line("Status by")),
        }
    return out


def export_tasks(root: Path, scopes: list[str]) -> dict[str, Any]:
    rows = []
    places: dict[str, dict[str, dict[str, str | None]]] = {}
    for entity in _entities(root).values():
        if entity.kind != "task" or not _in(entity.key, scopes):
            continue
        scope = entity.key.split(":")[0]
        base = _base(root, scope)
        tid = entity.key.split(":", 1)[1]
        feat = (entity.parent or "").split(":")[-1]
        where = f"{scope}:{feat}"
        if feat and where not in places:
            places[where] = _task_places(base, feat)
        place = places.get(where, {}).get(tid, {})
        rows.append(
            {
                "id": entity.key,
                "feature": entity.parent or "",
                "scope": scope,
                "title": dataformat.clean_text(entity.fm.get("title") or entity.key),
                "status": "withdrawn" if entity.withdrawn else "active",
                "progress": norm(entity.fm.get("progress")) or "not-started",
                "evidence": norm(entity.fm.get("evidence")),
                "traces": sorted(entity.refs - {entity.parent or ""}),
                "layer": norm(entity.fm.get("layer")),
                "touches": norm(entity.fm.get("touches")),
                "visuals": norm(entity.fm.get("visuals")),
                "path": _rel(entity.path, base),
                "line": int(entity.fm.get("line") or 0),
                "blockedBecause": place.get("blockedBecause"),
                "statusBy": place.get("statusBy"),
                "plan": place.get("plan"),
                "session": place.get("session"),
                "change": None,
            }
        )
    for scope in scopes:
        rows += _change_task_rows(root, scope)
    rows.sort(key=lambda r: r["id"])
    return {"rows": rows}


def _change_task_rows(root: Path, scope: str) -> list[dict]:
    """The tasks of nested change requests, as rows of the feature they belong to."""
    base = _base(root, scope)
    out = []
    for path in paths.nested_cr_files(base):
        feat, cr = path.parents[2].name, path.parent.name
        text = paths.cr_tasks_file(base, feat, cr)
        if not text.is_file():
            continue
        parsed = frontmatter.parse(text.read_text(encoding="utf-8"))
        plans = changes.plans(base, feat, cr)
        for tid, block in changes.task_blocks(base, feat, cr).items():
            plan = next((p for p in plans if p["covers"] == chain.ALL or tid in p["covers"]), None)
            out.append(
                {
                    "id": f"{scope}:{tid}",
                    "feature": f"{scope}:{feat}",
                    "scope": scope,
                    "title": dataformat.clean_text(block.title or tid),
                    "status": "active",
                    "progress": markdown.task_progress(block),
                    "evidence": norm(block.field_line("Evidence")),
                    "traces": sorted(
                        f"{scope}:{r}" for r in changes.refs(block.field_line("Traces to"), cr)
                    ),
                    "layer": norm(markdown.task_layer(block.title)),
                    "touches": None,
                    "visuals": norm(block.field_line("Visuals")),
                    "path": _rel(text, base),
                    "line": block.line + parsed.body_line - 1,
                    "blockedBecause": norm(block.field_line("Blocked because")),
                    "statusBy": norm(block.field_line("Status by")),
                    "plan": plan["file"] if plan else None,
                    "session": None,
                    "change": f"{scope}:{cr}",
                }
            )
    return out


def _pending_decisions(root: Path, scopes: list[str]) -> dict[str, set[str]]:
    """Accepted decision → the features (qualified) that have not taken it in yet."""
    out: dict[str, set[str]] = {}
    for scope in scopes:
        base = _base(root, scope)
        for lane in chain.status(base)["groups"]:
            for feat, state in lane["features"].items():
                for layer in ("feature", "tasks", "plan"):
                    for dec in state[layer].get("pending") or []:
                        out.setdefault(f"{scope}:{dec}", set()).add(f"{scope}:{feat}")
    return out


def export_records(root: Path, scopes: list[str]) -> dict[str, Any]:
    rows = []
    pending = _pending_decisions(root, scopes)
    for entity in _entities(root).values():
        if entity.kind not in RECORD_KINDS or not _in(entity.key, scopes):
            continue
        scope = entity.key.split(":")[0]
        question = entity.kind == "q"
        rows.append(
            {
                "id": entity.key,
                "kind": entity.kind,
                "scope": scope,
                "title": dataformat.clean_text(entity.fm.get("title") or entity.key),
                "status": norm(entity.fm.get("status")),
                "affects": sorted(graph.declared_affects(entity.fm, scope)),
                "updated": norm_date(entity.fm.get("updated")),
                "path": _rel(entity.path, _base(root, scope)),
                "line": 1,
                "created": norm_date(entity.fm.get("created")),
                "blocking": question and graph.is_blocking(entity.fm),
                "stage": norm(entity.fm.get("stage", "spec")) if question else None,
                "pendingIn": sorted(pending.get(entity.key, ())),
            }
        )
    rows.sort(key=lambda r: r["id"])
    return {"rows": rows}


def export_sources(root: Path, scopes: list[str]) -> dict[str, Any]:
    rows = []
    for entity in _entities(root).values():
        if entity.kind not in SOURCE_KINDS or not _in(entity.key, scopes):
            continue
        scope = entity.key.split(":")[0]
        rows.append(
            {
                "id": entity.key,
                "kind": entity.kind,
                "scope": scope,
                "title": dataformat.clean_text(entity.fm.get("title") or entity.key),
                "status": norm(entity.fm.get("status")),
                "fetchedAt": norm_date(entity.fm.get("fetched_at", entity.fm.get("updated"))),
                "path": _rel(entity.path, _base(root, scope)),
            }
        )
    rows.sort(key=lambda r: r["id"])
    return {"rows": rows}


# ---------------------------------------------------------------------------- tables


def export_registry(root: Path, scopes: list[str]) -> dict[str, Any]:
    columns = list(schema.REGISTRY_COLUMNS)

    def cell(row: list[str], name: str) -> str | None:
        return norm(row[columns.index(name)])

    rows = []
    for scope in scopes:
        for row in _table(_base(root, scope), paths.ID_REGISTRY, columns):
            try:
                key = rtm.qualify(row[0], scope)
            except ValueError:
                key = f"{scope}:{row[0]}"
            rows.append(
                {
                    "id": key,
                    "scope": scope,
                    "kind": cell(row, "Kind"),
                    "trackerKey": cell(row, "Tracker key"),
                    "confluenceId": cell(row, "Confluence id"),
                    "label": cell(row, "Label"),
                    "state": cell(row, "State"),
                    "title": cell(row, "Title"),
                    "aliases": _list(_SPLIT.split(row[columns.index("Aliases")])),
                    "sourceRef": cell(row, "Source ref"),
                    "lastSnapshot": cell(row, "Last snapshot"),
                }
            )
    rows.sort(key=lambda r: r["id"])
    return {"rows": rows}


def export_rtm(root: Path, scopes: list[str]) -> dict[str, Any]:
    names = (
        "bo",
        "brNfr",
        "featureDraft",
        "tracker",
        "trackerStatus",
        "signoff",
        "drift",
        "testRef",
    )
    rows = []
    for scope in scopes:
        for row in _table(_base(root, scope), paths.RTM, rtm.rtm_header()):
            try:
                key = rtm.qualify(row[0], scope)
            except ValueError:
                key = f"{scope}:{row[0]}"
            rows.append(
                {"id": key, "scope": scope}
                | {name: norm(row[i + 1]) for i, name in enumerate(names)}
            )
    rows.sort(key=lambda r: r["id"])
    return {"rows": rows}


def export_quality(root: Path, scopes: list[str]) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    findings: list[dict[str, Any]] = []
    gates: list[str] = []
    for scope in scopes:
        base = _base(root, scope)
        path = base / paths.LINT_REPORT
        gate = _gate(base)
        if gate:
            gates.append(f"{scope}:{gate}")
        if not path.is_file():
            continue
        doc = tables.parse(path.read_text(encoding="utf-8"))
        table = doc.table
        if table is None:
            continue
        header = table.header

        def col(name: str, _header=header) -> int:
            return _header.index(name) if name in _header else -1

        for row in table.rows:
            if "Severity" in header:
                waiver = col("Waiver")
                findings.append(
                    {
                        "scope": scope,
                        "rule": dataformat.clean_text(row[0]),
                        "severity": norm(row[col("Severity")]),
                        "subject": norm(row[col("Subject")]) if col("Subject") >= 0 else None,
                        "location": norm(row[col("Location")]) if col("Location") >= 0 else None,
                        "waived": bool(waiver >= 0 and norm(row[waiver])),
                    }
                )
            elif len(row) > 1:
                try:
                    key = rtm.qualify(row[0], scope)
                except ValueError:
                    key = f"{scope}:{row[0]}"
                results.append({"scope": scope, "id": key, "result": norm(row[1])})
    results.sort(key=lambda r: (r["scope"], r["id"]))
    findings.sort(key=lambda r: (r["scope"], r["rule"], r["subject"] or "", r["location"] or ""))
    return {"results": results, "findings": findings, "gates": sorted(gates)}


# ---------------------------------------------------------------------------- activity

# A write-log action, as words a person reads ("q-answer" → "answered").
VERBS = {
    "q-new": "asked",
    "q-answer": "answered",
    "q-stage": "moved",
    "q-withdraw": "withdrew",
    "dec-new": "decided",
    "cr-new": "opened",
    "amendment-new": "amended",
    "change-nested": "opened a change request on",
    "change-in-place": "opened a change request on",
    "accept-change": "accepted the change request",
    "change": "requested a change to",
    "cr-accept": "accepted the change request",
    "cr-tasks-confirm": "confirmed the tasks of",
    "status": "set the status of",
    "feature-accept": "accepted",
    "tasks-confirm": "confirmed the tasks of",
    "plan-ready": "marked the plan ready for",
    "task-status": "set the status of",
    "dec-apply": "applied",
    "create": "published",
    "update": "updated in the tracker",
    "link": "linked in the tracker",
}


def _verb(action: str) -> str:
    return VERBS.get(action, action.replace("-", " "))


def _item(scope: str, value: object) -> str | None:
    key = norm(value)
    return key if key and _scope_of(key) else None


def _text(value: object, limit: int) -> str | None:
    text = dataformat.clean_text(value or "", limit) if value else ""
    return text or None


def export_activity(root: Path, scopes: list[str]) -> dict[str, Any]:
    """Who did what, which agent works on what, and who worked on each item.

    The notes come from the activity log (kitlib/activity.py): changes every writing script
    leaves, the person's console actions ("you") and the agents' own "working" and "done"
    notes. A tracker write that failed or never finished comes from the write log, where
    sw-ship records each one with its outcome; a write that went through already left a note.
    """
    rows: list[dict[str, Any]] = []
    agents: list[dict[str, Any]] = []
    credits: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for scope in scopes:
        base = _base(root, scope)
        notes = activity.read(base, 2 * activity.KEEP)
        mine: list[dict[str, Any]] = []
        for note in notes:
            mark = note.get("mark") if note.get("mark") in activity.MARKS else "change"
            step = note.get("step") if note.get("step") in activity.STEPS else None
            row = {
                "at": dataformat.clean_text(note.get("at") or "", 40),
                "scope": scope,
                "who": dataformat.clean_text(note.get("who") or "agent", 40),
                "user": _text(note.get("user"), 40),
                "name": _text(note.get("name"), 60),
                "skill": _text(note.get("skill"), 40),
                "verb": dataformat.clean_text(note.get("verb") or "updated", 60),
                "item": _item(scope, note.get("item")),
                "step": step,
                "mark": mark,
                "doing": _text(note.get("doing"), 80),
                "outcome": "ok",
            }
            mine.append(row)
            if step and row["item"]:
                key = (row["item"], step, row["who"], row["verb"])
                if key not in credits:  # newest first: the first one seen is the latest
                    credits[key] = {
                        "scope": scope,
                        "item": row["item"],
                        "step": step,
                        "who": row["who"],
                        "verb": row["verb"],
                        "at": row["at"],
                    }
        for agent in activity.agents(notes):
            agents.append(
                {
                    "who": dataformat.clean_text(agent["who"], 40),
                    "scope": scope,
                    "item": _item(scope, agent.get("item")),
                    "skill": _text(agent.get("skill"), 40),
                    "doing": _text(agent.get("doing"), 80),
                    "since": agent["since"],
                    "last": agent["last"],
                    "lastVerb": dataformat.clean_text(agent["lastVerb"], 60),
                    "lastItem": _item(scope, agent.get("lastItem")),
                }
            )
        entries = read_write_log(base / paths.WRITE_LOG)
        ended = {(e.run, e.op): e for e in entries if e.kind == "RESULT"}
        for entry in entries:
            if entry.kind != "INTENT" or len(entry.fields) < 3:
                continue
            skill, action, target = entry.fields[:3]
            if skill not in REMOTE_SKILLS:
                continue
            done = ended.get((entry.run, entry.op))
            outcome = (
                "pending" if done is None else "error" if done.fields[:1] == ["error"] else "ok"
            )
            if outcome == "ok":
                continue
            item = target if ":" in target else f"{scope}:{target}"
            mine.append(
                {
                    "at": entry.stamp,
                    "scope": scope,
                    "who": "agent",
                    "user": None,
                    "name": None,
                    "skill": dataformat.clean_text(skill, 40),
                    "verb": _verb(action),
                    "item": item if ids.find_refs(item) else None,
                    "step": "publish",
                    "mark": "change",
                    "doing": None,
                    "outcome": outcome,
                }
            )
        mine.sort(key=lambda r: r["at"], reverse=True)
        rows += mine[:ACTIVITY_MAX]
    rows.sort(key=lambda r: (r["at"], r["scope"]), reverse=True)
    agents.sort(key=lambda r: (r["last"], r["who"]), reverse=True)
    ordered = sorted(credits.values(), key=lambda r: (r["item"], r["step"], r["at"], r["who"]))
    return {
        "rows": rows[: ACTIVITY_MAX * max(1, len(scopes))],
        "agents": agents,
        "credits": ordered,
        "history": _history(root, scopes),
    }


def _history(root: Path, scopes: list[str]) -> list[dict[str, Any]]:
    """Every line of every spec file's history (kitlib/history.py), newest first."""
    out: list[dict[str, Any]] = []
    for scope in scopes:
        for row in history.rows(_base(root, scope), scope):
            e = row["entry"]
            action = e.get("action")
            if action not in dataformat.HISTORY_ACTIONS:
                continue
            out.append(
                {
                    "scope": scope,
                    "item": row["item"],
                    "feature": row["feature"],
                    "kind": row["kind"],
                    "file": row["file"],
                    "at": dataformat.clean_text(e.get("at") or "", 40),
                    "action": action,
                    "user": _text(e.get("user"), 40),
                    "name": _text(e.get("name"), 60),
                    "via": _text(e.get("via"), 40),
                    "verb": _text(e.get("verb"), 60),
                    "script": _text(e.get("script"), 40),
                    "target": _item(scope, e.get("target")),
                    "before": _text(e.get("before"), 40),
                    "after": _text(e.get("after"), 40),
                    "from": _text(e.get("from"), 200),
                    "commit": _text(e.get("commit"), 40),
                    "detected": bool(e.get("detected")),
                    "backfilled": bool(e.get("backfilled")),
                    "unconfirmed": bool(e.get("unconfirmed")),
                }
            )
    out.sort(key=lambda r: (r["at"], r["scope"], r["file"]), reverse=True)
    return out


# ---------------------------------------------------------------------------- proofs


def export_proofs(root: Path, scopes: list[str]) -> dict[str, Any]:
    """Manual test cases and their coverage (kitlib/proof.py); empty when none were written."""
    from kitlib import proof

    rows: list[dict[str, Any]] = []
    coverage: list[dict[str, Any]] = []
    for scope in scopes:
        cases, cover = proof.rows_for_data(root, scope)
        rows += cases
        coverage += cover
    rows.sort(key=lambda r: r["id"])
    coverage.sort(key=lambda r: r["feature"])
    return {"rows": rows, "coverage": coverage}
