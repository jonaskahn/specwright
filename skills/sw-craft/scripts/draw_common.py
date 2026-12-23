"""Inert text contract shared by the drawing families: escaping, limits and IDs."""

from __future__ import annotations

import html
import math
from pathlib import Path

import draw_look
import draw_things
from check_offline import check_text

from kitlib.ids import parse_ref

CANVAS = ("auto", "on", "off")
DIRECTIONS = ("auto", "right", "down")
ASSETS = Path(__file__).resolve().parent.parent / "assets"


class ParagraphRequired(ValueError):
    """The supplied distinction is better expressed in prose."""


def esc(value):
    return html.escape(str(value), quote=True)


def label(value, maximum=48):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"text must contain 1..{maximum} characters")
    if "<" in value or any(ord(c) < 32 for c in value) or check_text(value):
        raise ValueError("labels must be plain offline text without markup or controls")
    return value


def number(value, key, low=None, high=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{key} must be a finite number")
    if (low is not None and value < low) or (high is not None and value > high):
        raise ValueError(f"{key} is outside its permitted range {low}..{high}")
    return value


def refs(node):
    values = node.get("spec_ids", [])
    if (
        not isinstance(values, list)
        or len(values) > 3
        or any(not isinstance(value, str) or not parse_ref(value) for value in values)
    ):
        raise ValueError("spec_ids must contain up to three valid spec references")
    if len(" · ".join(values)) > 36:
        raise ValueError("split spec IDs across nodes: chip exceeds 36 characters")
    return values


def look(spec):
    """The optional drawing wishes: style, canvas, reading direction, a refusal on a node."""
    if spec.get("style", draw_look.DEFAULT) not in draw_look.STYLES:
        raise ValueError(f"style must be one of {', '.join(draw_look.STYLES)}")
    if "ink" in spec:
        from draw_look_boxes import ink_problem

        problem = ink_problem(spec["ink"])
        if problem:
            raise ValueError(problem)
    if spec.get("canvas", "auto") not in CANVAS:
        raise ValueError("canvas must be auto, on or off")
    if spec.get("direction", "auto") not in DIRECTIONS:
        raise ValueError("direction must be auto, right or down")
    if any(not isinstance(n.get("refused", False), bool) for n in spec["nodes"]):
        raise ValueError("refused must be true or false")
    for node in spec["nodes"]:
        if "object" in node and node["object"] not in draw_things.NAMES:
            raise ValueError(f"object must be one of {', '.join(draw_things.NAMES)}")
        if "fact" in node:
            _fact(node["fact"])


FACTS = ({"share"}, {"count", "of"}, {"from", "to", "of"})


def _fact(fact):
    """A number the source states about one piece, in one of three shapes."""
    if not isinstance(fact, dict) or set(fact) not in FACTS:
        raise ValueError("fact must be {share}, {count, of} or {from, to, of}")
    if "share" in fact:
        number(fact["share"], "share", 0, 100)
        return
    if any(isinstance(v, bool) or not isinstance(v, int) for v in fact.values()):
        raise ValueError("fact counts must be whole numbers")
    number(fact["of"], "of", 1, 31 if "from" in fact else 12)
    first, last = fact.get("from", 0), fact.get("to", fact.get("count"))
    if not 0 <= first <= last <= fact["of"]:
        raise ValueError("fact must lie between 0 and its total")


def quote_mermaid(value):
    return "".join(c if c.isalnum() or c == " " else f"#{ord(c)};" for c in str(value))
