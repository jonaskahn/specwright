"""Pieces without a box: a mark that lines run to, with its words around it.

The mark sits in the middle of the room the layout keeps for the piece. Words stand where no
line runs: above and below the mark when the drawing reads right, beside it when it reads down.
A step that sends a refusal sideways keeps that side free.
"""

from __future__ import annotations

import draw_look
from draw_flow import FNode
from draw_graphs import ids_lines
from draw_layout import measure, wrap

GAP = 9  # between the mark and its words
STEP = {15: 19, 13: 16, 11: 14}


def words(node, rows, room):
    """The lines of a piece: (class, size, bold, text)."""
    out = [("node-name", 15, True, t) for t in wrap(node["label"], room, 15, True)]
    out += [("small", 13, False, t) for row in rows for t in wrap(row, room, 13)]
    return out + [("ids", 11, False, t) for t in ids_lines(node, room)]


def _tall(lines):
    return sum(STEP[size] for _, size, _, _ in lines)


def _wide(lines):
    return max((measure(t, size, bold=bold) for _, size, bold, t in lines), default=0)


def hub_nodes(spec, rows_of, lane_of, shape_of, aside):
    look, scene = draw_look.current(), draw_look.scene()
    right, r = scene.way == "right", look.hub
    refuses = {n["id"] for n in spec["nodes"] if n["id"] in scene.refused}
    hosts = {e["from"] for e in spec.get("edges", []) if aside and e["to"] in refuses}
    return [
        _hub(look, n, words(n, rows_of(n), 150 if right else 176), shape_of(n), right, r, side, i)
        for n in spec["nodes"]
        for i in [(lane_of(n) if lane_of else 0, aside and n["id"] in refuses)]
        for side in ["free" if n["id"] in hosts else "end" if i[1] else "both"]
    ]


def _hub(look, node, lines, shape, right, r, side, place):
    lane, aside = place
    if right:
        cut = {"free": len(lines), "end": 0}.get(side, sum(size == 15 for _, size, _, _ in lines))
        over, under = lines[:cut], lines[cut:]
        w = max(2 * r, _wide(lines))
        h = 2 * (r + GAP + max(_tall(over), _tall(under)))
    else:
        w, h = 2 * (r + GAP + 3 + _wide(lines)), max(2 * r, _tall(lines))

    def render(cv, x, y, w, h):
        cx, cy = x + w / 2, y + h / 2
        out = [look.hub_mark(cv, node, shape, cx, cy)]

        def write(some, tx, top, anchor):
            for cls, size, bold, text in some:
                top += STEP[size]
                out.append(cv.ttext(tx, top - 4, text, cls, anchor, size, bold=bold))

        if right:
            write(over, cx, cy - r - GAP + 2 - _tall(over), "middle")
            write(under, cx, cy + r + GAP - 4, "middle")
        elif side == "free":
            write(lines, cx - r - GAP - 3, cy - _tall(lines) / 2, "end")
        else:
            write(lines, cx + r + GAP + 3, cy - _tall(lines) / 2, "start")
        cv.grow(cx - r, cy - r, cx + r, cy + r)
        cv.node(node, "".join(out), (cx - r, cy - r, 2 * r, 2 * r))

    return FNode(node["id"], w, h, render, lane, exits="tip", aside=aside, hub=r)
