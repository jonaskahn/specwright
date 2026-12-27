"""Dispatch each structured type to its geometry builder; data never supplies SVG."""

from __future__ import annotations

import importlib

import draw_ground
import draw_look
from draw_graphs import FLOW_KINDS, delta, flow_graph, tree_graph
from draw_types import LEGACY

BOARDS = (
    "kanban",
    "timeline",
    "gantt",
    "dp-security-matrix",
)


def _draw(spec):
    kind = spec["type"]
    if kind in LEGACY:
        return importlib.import_module("draw_legacy").build(spec)
    if kind == "architecture-delta":
        return delta(spec)
    if kind in FLOW_KINDS:
        return flow_graph(spec)
    if kind in {"tree", "org-chart"}:
        return tree_graph(spec)
    if kind in BOARDS:
        return importlib.import_module("draw_boards").build(spec)
    raise ValueError("unknown structured type")


def build(spec):
    """Return the finished Canvas for a validated spec, canvas rule applied."""
    with draw_look.using(spec):
        draw_look.refuse(n["id"] for n in spec["nodes"] if draw_ground.refused(n, spec["type"]))
        cv = _draw(spec)
        return draw_ground.lay_canvas(cv, spec)


def layout(spec):
    """Node card boxes recorded while drawing; marks without cards are not boxed."""
    return dict(build(spec).boxes)
