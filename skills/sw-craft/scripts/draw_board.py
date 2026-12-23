"""Pack a small drawing into one board: tiles that touch along every connection.

It works where one piece has everything else before or after it, and the ways never cross or
come back: a flow with exits, a chain, parts that meet in one place. The board is cut in
columns, one per step. A tile is as tall as all the tiles it leads to, so each connection is a
shared edge with a small arrow on it, and the words of the connection open the next tile.
Any other drawing gets None and keeps its ordinary layout.
"""

from __future__ import annotations

import draw_check
import draw_ground
import draw_look
from draw_flow import assign_layers
from draw_graphs import draw_card, piece_text
from draw_layout import Canvas, measure, num, wrap

GAP = 10
WIDEST = 1080
LEAST, MOST = 148, 208  # width of one column


def _family(start, near):
    """Everything reached from `start`, or None when something is reached twice."""
    seen, todo = [], list(near[start])
    while todo:
        i = todo.pop(0)
        if i in seen:
            return None
        seen.append(i)
        todo += near[i]
    return seen


def _middle(ids, after, before):
    """A piece with a plain tree of pieces before it and another after it, and nothing else."""
    for i in ids:
        ahead, behind = _family(i, after), _family(i, before)
        if ahead is None or behind is None or len(ahead) + len(behind) + 1 != len(ids):
            continue
        if all(len(before[k]) == 1 for k in ahead) and all(len(after[k]) == 1 for k in behind):
            return i
    return None


def pack(spec, rows_of, shape_of, owners):
    nodes = {n["id"]: n for n in spec["nodes"]}
    edges = spec.get("edges", [])
    pairs = [(e["from"], e["to"]) for e in edges]
    if len(nodes) < 3 or len(set(pairs)) < len(pairs) or any(a == b for a, b in pairs):
        return None
    if any(shape_of(n) == "merge" for n in nodes.values()):
        return None
    after = {i: [b for a, b in pairs if a == i] for i in nodes}
    before = {i: [a for a, b in pairs if b == i] for i in nodes}
    layer, back = assign_layers(list(nodes), pairs)
    middle = None if back else _middle(list(nodes), after, before)
    if middle is None or any(len({layer[k] for k in after[i]}) > 1 for i in nodes):
        return None
    columns = max(layer.values()) + 1
    last = {i: min((layer[k] for k in after[i]), default=columns) - 1 for i in nodes}
    lead = draw_look.scene().lead
    for i in nodes:
        said = [e for e in edges if e["to"] == i]
        texts = [
            e["label"] if len(said) == 1 else f"{nodes[e['from']]['label']}: {e['label']}"
            for e in said
        ]
        lead[i] = [line for text in texts for line in wrap(text, MOST - 40, 13)]
    widths = _widths(nodes, rows_of, shape_of, layer, last, columns)
    cv = _draw(spec, nodes, rows_of, shape_of, owners, (layer, last, widths, middle, after, before))
    if sum(widths) + GAP * (columns - 1) > WIDEST or draw_check.faults(cv):
        lead.clear()
        return None
    return cv


def _widths(nodes, rows_of, shape_of, layer, last, columns):
    """One width per column: what its own tiles need, never less than a wide tile needs in all."""
    widths = [LEAST] * columns
    order = sorted(nodes, key=lambda i: last[i] - layer[i])
    for i in order:
        need = piece_text(nodes[i], rows_of(nodes[i]), shape=shape_of(nodes[i]), max_w=MOST)[0]
        said = draw_look.scene().lead[i]
        inset = sum(draw_look.current().sides(shape_of(nodes[i]), nodes[i]))
        need = max(need, max((measure(line, 13) for line in said), default=0) + inset)
        span = range(layer[i], last[i] + 1)
        short = need - sum(widths[c] for c in span) - GAP * (len(span) - 1)
        if short > 0:
            for c in span:
                widths[c] += short / len(span)
    return widths


def _draw(spec, nodes, rows_of, shape_of, owners, plan):
    layer, last, widths, middle, after, before = plan
    lefts = [sum(widths[:c]) + GAP * c for c in range(len(widths))]

    def span(i):
        x = lefts[layer[i]]
        return x, lefts[last[i]] + widths[last[i]] - x

    def least(i, near):
        """Height of a tile with all it leads to."""
        n, w = nodes[i], span(i)[1]
        own = piece_text(n, rows_of(n), None, shape_of(n), w, w)[1]
        rest = sum(least(k, near) + GAP for k in near[i]) - GAP
        return max(own, 76, rest)

    place = {}

    def fill(i, top, tall, near):
        place[i] = (top, tall)
        if not near[i]:
            return
        each = [least(k, near) for k in near[i]]
        spare = (tall - sum(each) - GAP * (len(each) - 1)) / len(each)
        for k, h in zip(near[i], each, strict=True):
            fill(k, top, h + spare, near)
            top += h + spare + GAP

    whole = max(least(middle, after), least(middle, before))
    fill(middle, 0, whole, after)
    fill(middle, 0, whole, before)
    cv = Canvas()
    for i, n in nodes.items():
        (x, w), (y, h) = span(i), place[i]
        draw_card(cv, n, x, y, w, h, rows_of(n), shape=shape_of(n))
    for i in nodes:
        for k in after[i]:
            top = max(place[i][0], place[k][0])
            low = min(place[i][0] + place[i][1], place[k][0] + place[k][1])
            _hop(cv, lefts[layer[k]] - GAP / 2, (top + low) / 2)
    if len(owners) > 1:
        used = {draw_look.scene().owner.get(i, ("",))[0] for i in nodes if i not in _refused()}
        draw_ground.key(cv, [(zone, name) for zone, name in owners if zone in used])
    return cv


def _refused():
    return draw_look.scene().refused


def _hop(cv, x, y):
    """The arrow on the edge that two tiles share."""
    cv.circle(x, y, 12, "hop", layer="over")
    arrow = f"M {num(x - 5)} {num(y)} h 9 m -4 -4 l 4 4 l -4 4"
    cv.path(arrow, "hop-arrow", "over")
