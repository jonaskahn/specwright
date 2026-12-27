"""Closed, evidence-preserving contracts for structured diagrams."""

from __future__ import annotations

import re
from datetime import date

from draw_common import ParagraphRequired, label, look, number, refs
from draw_types import GRAPHS, HIERARCHIES, OTHER

LIMITS = dict.fromkeys(GRAPHS + HIERARCHIES + OTHER, 9)
LIMITS["kanban"] = 12
COMMON_NODE = {"id", "label", "spec_ids", "actor", "focal", "refused", "fact", "object"}
COMMON_TOP = {"type", "title", "actors", "nodes", "edges", "motion", "canvas", "style", "ink"}
DIRECTED = set(GRAPHS + HIERARCHIES)
EXTRA_NODE = {
    "architecture": {"zone", "kind"},
    "architecture-delta": {"status", "before_label", "after_label"},
    "process": {"input", "output"},
    "data-flow": {"lane", "payload"},
    "deployment": {"host", "zone", "replicas"},
    "dependency": {"version"},
    "tree": set(),
    "org-chart": {"role"},
    "timeline": {"date"},
    "gantt": {"start", "end"},
    "dp-security-matrix": {"permissions"},
    "kanban": {"column", "state", "owner"},
}
# The text every node of a type must carry.
REQUIRED = {
    "architecture": ("zone", "kind"),
    "architecture-delta": ("status",),
    "process": ("input", "output"),
    "data-flow": ("lane", "payload"),
    "deployment": ("host", "zone"),
    "org-chart": ("role",),
    "kanban": ("column", "state", "owner"),
}
NOT_TEXT = {"replicas", "permissions", "date", "start", "end"}  # each has its own check
EXTRA_TOP = {
    "architecture": {"zones"},
    "architecture-delta": {"changes"},
    "dp-security-matrix": {"columns"},
    "kanban": {"columns", "limits"},
}


def fields(obj, allowed, context):
    extra = set(obj) - allowed
    if extra:
        raise ValueError(f"{context}: unsupported fields {sorted(extra)}")


def names(value, key, minimum=1, maximum=9):
    if not isinstance(value, list) or not minimum <= len(value) <= maximum:
        raise ValueError(f"{key} needs {minimum}..{maximum} labels")
    for item in value:
        label(item, 24)
    if len(set(value)) != len(value):
        raise ValueError(f"{key} labels must be unique")
    return value


def strings(value, key, maximum=5, width=32):
    if not isinstance(value, list) or len(value) > maximum:
        raise ValueError(f"{key} needs at most {maximum} text rows")
    for row in value:
        label(row, width)


def iso(value, key):
    label(value, 10)
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{key} must be an ISO date YYYY-MM-DD") from exc


def tree_parents(spec):
    nodes = spec["nodes"]
    parent = {}
    for edge in spec.get("edges", []):
        if edge["to"] in parent:
            raise ValueError("tree nodes must have only one parent; use dependency for fan-in")
        parent[edge["to"]] = edge["from"]
    if len(parent) != len(nodes) - 1:
        raise ValueError(
            "tree needs one root and a connected parent-child edge for every other node"
        )
    for node in nodes:
        seen = set()
        current = node["id"]
        while current in parent:
            if current in seen:
                raise ValueError("parent cycle is not a tree")
            seen.add(current)
            current = parent[current]
    return parent


def validate(spec, kind):
    if not isinstance(spec, dict) or spec.get("type") != kind:
        raise ValueError(f"expected type {kind}")
    fields(
        spec,
        COMMON_TOP | ({"direction"} if kind in DIRECTED else set()) | EXTRA_TOP.get(kind, set()),
        kind,
    )
    label(spec.get("title"), 96)
    if spec.get("motion", "auto") not in {"auto", "none", "reveal", "loop"}:
        raise ValueError("motion must be auto, none, reveal or loop")
    actors = names(spec.get("actors", ["Reader"]), "actors", maximum=6)
    nodes = spec.get("nodes")
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= LIMITS[kind]:
        raise ValueError(f"{kind}: split the diagram; expected 1..{LIMITS[kind]} nodes")
    ids = set()
    for node in nodes:
        if not isinstance(node, dict):
            raise ValueError("nodes must be objects")
        fields(node, COMMON_NODE | EXTRA_NODE[kind], f"{kind} node")
        if not isinstance(node.get("id"), str) or not re.fullmatch(
            r"[A-Za-z][A-Za-z0-9_]{0,23}", node["id"]
        ):
            raise ValueError("node id must be short letters, digits or underscores")
        if node["id"] in ids:
            raise ValueError("duplicate node id")
        ids.add(node["id"])
        label(node.get("label"), 32)
        refs(node)
        if node.get("actor", actors[0]) not in actors:
            raise ValueError("node actor is not declared")
        if "focal" in node and not isinstance(node["focal"], bool):
            raise ValueError("focal must be true or false")
    look(spec)
    if sum(n.get("focal") is True for n in nodes) > 2:
        raise ValueError("at most two focal nodes; emphasis loses meaning beyond that")
    if len(nodes) < 5 and len(actors) == 1:
        raise ParagraphRequired("write a paragraph: fewer than 5 items with one actor")
    edges = spec.get("edges", [])
    if not isinstance(edges, list) or len(edges) > 14:
        raise ValueError("split the diagram: at most fourteen connections")
    if kind in OTHER and edges:
        raise ValueError(f"{kind} has no connectors")
    for edge in edges:
        if not isinstance(edge, dict):
            raise ValueError("edges must be objects")
        extra = {"snapshot"} if kind == "architecture-delta" else set()
        fields(edge, {"from", "to", "label"} | extra, "edge")
        if edge.get("from") not in ids or edge.get("to") not in ids:
            raise ValueError("edge endpoint is missing")
        label(edge.get("label"), 48)
        if extra and edge.get("snapshot", "both") not in {"before", "after", "both"}:
            raise ValueError("delta edge snapshot must be before, after or both")
    if kind in HIERARCHIES:
        tree_parents(spec)
    if kind in {"dp-security-matrix", "kanban"}:
        names(spec.get("columns"), "columns", 1, 5)
    if kind == "architecture":
        names(spec.get("zones"), "zones", 1, 5)
    if kind == "architecture-delta":
        strings(spec.get("changes"), "changes", 6, 80)
        if not spec["changes"]:
            raise ValueError("architecture delta needs an explicit change ledger")
    for node in nodes:
        if kind in {"timeline", "gantt"}:
            start = iso(node.get("date" if kind == "timeline" else "start"), "date")
            if kind == "gantt" and iso(node.get("end"), "end") < start:
                raise ValueError("end must not precede start")
        for key in EXTRA_NODE[kind] - NOT_TEXT:
            if key in node:
                label(node[key], 32)
        for key in REQUIRED.get(kind, ()):
            label(node.get(key), 32)
        if kind == "architecture" and node["zone"] not in spec["zones"]:
            raise ValueError("node zone is not declared")
        if kind == "architecture-delta":
            if node["status"] not in {"unchanged", "added", "removed", "changed"}:
                raise ValueError("delta status must be unchanged, added, removed or changed")
            if node["status"] == "changed":
                label(node.get("before_label"), 32)
                label(node.get("after_label"), 32)
        if kind == "dp-security-matrix":
            vals = node.get("permissions")
            if (
                not isinstance(vals, list)
                or len(vals) != len(spec["columns"])
                or any(v not in {"allow", "deny", "unknown"} for v in vals)
            ):
                raise ValueError("matrix needs allow/deny/unknown per column")
        if kind == "kanban" and (
            node["column"] not in spec["columns"]
            or node["state"] not in {"queued", "doing", "blocked", "waiting", "done"}
        ):
            raise ValueError("card needs a declared column and known state")
        if kind == "deployment":
            number(node.get("replicas"), "replicas", 1, 99)
    if kind == "kanban":
        limits = spec.get("limits", {})
        if not isinstance(limits, dict) or set(limits) - set(spec["columns"]):
            raise ValueError("limits must name declared columns")
        for v in limits.values():
            number(v, "WIP limit", 1, 12)
    return spec
