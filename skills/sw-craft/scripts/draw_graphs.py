"""Pieces and connector drawings: flow graphs, trees, tables and before/after pairs."""

from __future__ import annotations

import re

import draw_ground
import draw_look
from draw_flow import FEdge, FNode, best, draw, family_area, layout
from draw_layout import (
    PAD_X,
    Canvas,
    ceil4,
    ids_text,
    measure,
    num,
    tab_width,
    wrap,
)
from draw_schema import tree_parents

FLOW_KINDS = (
    "architecture",
    "data-flow",
    "it-current-state",
    "deployment",
    "dp-integration",
    "process",
    "dependency",
)
LANE_KEY = {
    "architecture": "zone",
    "data-flow": "lane",
    "it-current-state": "department",
    "deployment": "zone",
    "dp-integration": "zone",
}
WIDEST = 224  # a piece wraps its text before it grows past this
_STORE = re.compile(r"\b(database|db|store|storage|bucket|table|queue|cache|warehouse)\b", re.I)


def ids_lines(node, width):
    """Source IDs as one or more short lines, split only between IDs."""
    lines = []
    for ref in filter(None, ids_text(node).split(" · ")):
        trial = f"{lines[-1]} · {ref}" if lines else ref
        if lines and measure(trial, 11) <= width:
            lines[-1] = trial
        else:
            lines.append(ref)
    return lines


def piece_text(node, rows=(), label=None, shape="step", min_w=132, max_w=WIDEST):
    """(width, height, text lines): each line is (class, size, bold, baseline, text)."""
    label = node["label"] if label is None else label
    look = draw_look.current()
    inset = sum(look.sides(shape, node))
    max_w += inset - 2 * PAD_X if max_w == WIDEST else 0
    natural = max(
        [measure(label, 15, bold=True)]
        + [measure(r, 13) for r in rows]
        + [min(measure(ids_text(node), 11), 130)]
    )
    width = ceil4(min(max(min_w, natural + inset + 4, look.need(node)), max_w))
    room = width - inset
    out, y = [], 27 + (8 if shape == "store" else 0) + look.crown(node)
    for k, line in enumerate(wrap(label, room, 15, True)):
        y += 19 if k else 0
        out.append(("node-name", 15, True, y, line))
    for row in rows:
        for k, line in enumerate(wrap(row, room, 13)):
            y += 16 if k else 19
            out.append(("small", 13, False, y, line))
    for k, line in enumerate(ids_lines(node, room) if look.ids_in_body else ()):
        y += 14 if k else 17
        out.append(("ids", 11, False, y, line))
    tall = y + 15 + (3 if shape == "store" else 0) + look.foot(node, width)
    return width, ceil4(tall), out


def draw_card(
    cv,
    node,
    x,
    y,
    w,
    h,
    rows=(),
    label=None,
    prefix="node",
    extra="",
    shape="step",
    rim=None,
    middle=False,
):
    """One piece at its final size: rim, shape, then its lines centred in the height."""
    look = cv.look
    left, ink = look.sides(shape, node)[0], look.ink(node, rim)
    _, tall, lines = piece_text(node, rows, label, shape, w, w)
    lift = (h - tall) / 2 if middle or look.centred(shape) else 0
    placed = [(x + left, y + base + lift, size, text) for _, size, _, base, text in lines]
    out = [cv.piece(shape, x, y, w, h, node.get("focal") is True, rim, node, placed)]
    for (cls, size, bold, _, text), (tx, ty, *_) in zip(lines, placed, strict=True):
        out.append(cv.ttext(tx, ty, text, ink + cls, size=size, bold=bold))
    out.append(extra)
    cv.node(node, "".join(out), (x, y, w, h), prefix)


def _rows(spec, node, kind):
    if kind == "process":
        return [f"In: {node['input']}", f"Out: {node['output']}"]
    if kind == "data-flow":
        return [node["payload"]]
    if kind == "architecture":
        return [node["kind"]]
    if kind == "it-current-state":
        return [node["condition"]]
    if kind == "deployment":
        n = node.get("replicas", 1)
        return [node["host"], f"{n} replica{'' if n == 1 else 's'}"]
    if kind == "dp-integration":
        return [node["protocol"]]
    incoming = sum(e["to"] == node["id"] for e in spec.get("edges", []))
    return [node.get("version", "Version unspecified"), f"{incoming} incoming"]


def lane_names(spec, kind):
    if kind not in LANE_KEY:
        return []
    found = dict.fromkeys(n[LANE_KEY[kind]] for n in spec["nodes"])
    return [z for z in spec["zones"] if z in found] if kind == "architecture" else list(found)


def flow_nodes(spec, rows_of, lane_of=None, rim_of=None, shape_of=None, aside=False):
    """Nodes for the layout, all as wide as the widest so that rows and columns line up."""
    shape_of = shape_of or (lambda n: "step")
    rim_of = rim_of or (lambda n: None)
    if draw_look.current().open:
        from draw_open import hub_nodes

        return hub_nodes(spec, rows_of, lane_of, shape_of, aside)
    sizes = {n["id"]: piece_text(n, rows_of(n), shape=shape_of(n)) for n in spec["nodes"]}
    width = max(s[0] for s in sizes.values())
    tall = {
        n["id"]: piece_text(n, rows_of(n), None, shape_of(n), width, width)[1]
        for n in spec["nodes"]
    }
    if max(tall.values()) - min(tall.values()) <= 24:
        tall = dict.fromkeys(tall, max(tall.values()))  # one height reads as one row
    out = []
    for n in spec["nodes"]:
        shape, rim, height = shape_of(n), rim_of(n), tall[n["id"]]

        def render(cv, x, y, w, h, n=n, shape=shape, rim=rim):
            draw_card(cv, n, x, y, w, h, rows_of(n), shape=shape, rim=rim)

        out.append(
            FNode(
                n["id"],
                width,
                height,
                render,
                lane_of(n) if lane_of else 0,
                exits="tip" if shape == "decision" else "ports",
                rim=bool(rim) and draw_look.current().rims,
                aside=aside and draw_ground.refused(n, spec["type"]),
            )
        )
    return out


def flow_edges(spec, **extra):
    return [FEdge(e["from"], e["to"], e["label"], **extra) for e in spec.get("edges", [])]


def compose(spec, make_nodes, edges, lanes=(), lane_of=None, side=False, board=None):
    """Try the drawings this source allows and keep the best one.

    Owner areas when the source groups its pieces (`lanes`) or its nodes name two or more
    owners; else rims with a key; else plain pieces. Each comes in both reading directions.
    `make_nodes(lane_of, rim_of, aside)` returns the layout nodes. `board` is (rows_of, shape_of)
    for drawings that a look may pack into one board of touching tiles.
    """
    direction = spec.get("direction", "auto")
    ways = ("right", "down") if direction == "auto" else (direction,)
    named = draw_ground.owners(spec)
    grouped = bool(lanes)
    if not lanes and named:
        lanes, lane_of = named, lambda n: named.index(n.get("actor", named[0]))
    lanes = list(lanes)
    zones = draw_ground.colours(lanes)
    plain = {} if grouped or not named else zones
    free = direction == "auto" and spec.get("canvas", "auto") == "auto"
    owner = draw_ground.sole_owner(spec)
    if lanes:
        draw_ground.claim(spec, zones, lambda n: lanes[lane_of(n)])
    elif owner:
        draw_ground.claim(spec, draw_ground.colours([owner]), lambda n: owner)
    if board and free and draw_look.current().packs:
        from draw_board import pack

        packed = pack(spec, *board, [(zones[k], k) for k in lanes])
        if packed:
            return packed

    def attempt(way, bands, rims, aside):
        def rim_of(n):
            if draw_ground.refused(n, spec["type"]):
                return "refused"
            return rims.get(n.get("actor", lanes[0])) if rims else None

        def make():
            draw_look.scene().way = way
            nodes = make_nodes(lane_of if bands else None, rim_of, aside)
            plan = layout(nodes, edges, way, bands, lanes if bands else None, aside=aside)
            cv = Canvas()
            draw(cv, plan, nodes, edges, [zones[k] for k in lanes], lanes)
            cv.handicap = 60 * sum(r.back for r in plan.routes)
            if rims:
                cv.handicap += 90
                used = [k for k in lanes if any(n.get("actor") == k for n in spec["nodes"])]
                draw_ground.key(cv, [(rims[k], k) for k in used])
            return cv

        return make

    tries = []
    for way in ways:
        if lanes:
            for bands in ("along", "across"):
                tries.append(attempt(way, bands, None, False))
                if side and bands == "along":
                    tries.append(attempt(way, bands, None, True))
        if not grouped:
            for aside in (False, True) if side else (False,):
                tries.append(attempt(way, None, plain, aside))
    return best(tries)


def flow_graph(spec):
    kind = spec["type"]
    lanes = lane_names(spec, kind)
    lane_of = (lambda n: lanes.index(n[LANE_KEY[kind]])) if lanes else None

    def shape_of(n):
        words = " ".join(str(n.get(k, "")) for k in ("kind", "host"))
        return (
            "store" if kind in ("architecture", "deployment") and _STORE.search(words) else "step"
        )

    def make_nodes(lane_of, rim_of, aside):
        return flow_nodes(spec, lambda n: _rows(spec, n, kind), lane_of, rim_of, shape_of, aside)

    side = kind in ("process", "dependency")
    board = (lambda n: _rows(spec, n, kind), shape_of)
    return compose(spec, make_nodes, flow_edges(spec), lanes, lane_of, side, board)


# What happened to a part: its rim, and the word under its name.
STATUS_RIM = {"added": "zone-3", "changed": "zone-2", "removed": "refused", "unchanged": None}


def delta(spec):
    """Before and after on two canvases with one layout, then the list of changes."""
    parts = spec["nodes"]
    edges = flow_edges(spec)
    direction = spec.get("direction", "auto")
    draw_look.refuse(n["id"] for n in parts if n["status"] == "removed")

    def label_of(n, after):
        if n["status"] != "changed":
            return n["label"]
        return n["after_label" if after else "before_label"]

    def rows(n):
        return [n["status"].capitalize()]

    sizes = [piece_text(n, rows(n), label_of(n, side)) for n in parts for side in (False, True)]
    width = max(s[0] for s in sizes)
    height = max(
        piece_text(n, rows(n), label_of(n, side), max_w=width, min_w=width)[1]
        for n in parts
        for side in (False, True)
    )

    def attempt(way, beside):
        def make():
            cv = Canvas()
            rims = draw_look.current().rims
            union = [
                FNode(n["id"], width, height, rim=rims and n["status"] != "unchanged")
                for n in parts
            ]
            plan = layout(union, edges, way)
            left = min(
                [p[0] for p in plan.place.values()]
                + [x for r in plan.routes for x, _ in r.points]
                + [r.label_at[0][0] for r in plan.routes if r.label_at]
            )
            right = max(
                [p[0] + p[2] for p in plan.place.values()]
                + [x for r in plan.routes for x, _ in r.points]
                + [r.label_at[0][0] + r.label_at[0][2] for r in plan.routes if r.label_at]
            )
            top = min(p[1] for p in plan.place.values())
            low = max(p[1] + p[3] for p in plan.place.values())
            panel = (right - left + 60, low - top + 82)
            for after in (False, True):
                ox = after * (panel[0] + 12) if beside else 0
                oy = 0 if beside else after * (panel[1] + 12)
                cv.area(ox, oy, *panel, "canvas", "After" if after else "Before")
                dx, dy = ox + 30 - left, oy + 50 - top
                gone = "removed" if after else "added"
                shown = {n["id"] for n in parts if n["status"] != gone}

                def there(i, e, shown=shown, after=after):
                    when = spec["edges"][i].get("snapshot", "both")
                    return {e.src, e.dst} <= shown and when in (
                        "both",
                        "after" if after else "before",
                    )

                pieces = []
                for n in parts:
                    x, y, w, h = plan.place[n["id"]]
                    if n["id"] not in shown:
                        word = "Not there yet" if gone == "added" else "Gone"
                        cv.rect(x + dx, y + dy, w, h, "ghost", 12, "under")
                        cv.text(x + dx + PAD_X, y + dy + 27, word, "small", size=13, layer="under")
                        continue
                    prefix = "after-node" if after and n["status"] != "added" else "node"

                    def render(cv, x, y, w, h, n=n, after=after, prefix=prefix):
                        rim = STATUS_RIM[n["status"]]
                        draw_card(cv, n, x, y, w, h, rows(n), label_of(n, after), prefix, rim=rim)

                    pieces.append(FNode(n["id"], width, height, render))
                draw(cv, plan, pieces, edges, only=there, dx=dx, dy=dy)
            base = cv.bounds[3] + 34
            cv.text(0, base, "Changes", "node-name", bold=True, layer="over")
            for i, row in enumerate(spec["changes"]):
                cv.text(0, base + 24 + i * 20, f"{i + 1}. {row}", "small", size=13, layer="over")
            return cv

        return make

    ways = ("right", "down") if direction == "auto" else (direction,)
    return best([attempt(way, beside) for way in ways for beside in (True, False)])


def tree_graph(spec):
    """A tree whose main branches each stand on their own coloured area."""
    kind = spec["type"]
    rows_of = (lambda n: [n["role"]]) if kind == "org-chart" else (lambda n: [])
    parent = tree_parents(spec)
    children = {
        n["id"]: [m["id"] for m in spec["nodes"] if parent.get(m["id"]) == n["id"]]
        for n in spec["nodes"]
    }
    root = next(n["id"] for n in spec["nodes"] if n["id"] not in parent)
    names = {n["id"]: n["label"] for n in spec["nodes"]}
    branches = children[root] if 2 <= len(children[root]) <= draw_ground.ZONES else []
    zones = draw_ground.colours([names[b] for b in branches])
    direction = spec.get("direction", "auto")

    def family(i):
        return [i] + [k for c in children[i] for k in family(c)]

    branch_of = {k: names[b] for b in branches for k in family(b)}
    draw_ground.claim(spec, zones, lambda n: branch_of.get(n["id"]))

    def attempt(way):
        def make():
            draw_look.scene().way = way
            nodes = flow_nodes(
                spec, rows_of, rim_of=lambda n: "canvas" if branches and n["id"] == root else None
            )
            for n in nodes:
                n.exits = "tip"
            size = max(n.h if way == "right" else n.w for n in nodes)
            across, cursor = {}, [0.0]

            def spread(i):
                for c in children[i]:
                    spread(c)
                    if c in branches:
                        cursor[0] += 34
                if children[i]:
                    across[i] = (across[children[i][0]] + across[children[i][-1]]) / 2
                else:
                    across[i] = cursor[0] + size / 2
                    cursor[0] += size + 24

            spread(root)
            groups = [family(b) for b in branches]
            plan = layout(nodes, flow_edges(spec), way, fixed_v=across, families=groups)
            cv = Canvas()
            for branch, group in zip(branches, groups, strict=True):
                cv.area(*family_area(plan, group), zones[names[branch]])
            return draw(cv, plan, nodes, flow_edges(spec))

        return make

    return best([attempt(w) for w in (("down", "right") if direction == "auto" else (direction,))])


def cardinality(cv, point, away, kind):
    """How many can stand at this end; `away` points from the table along the line."""
    x, y = point
    ux, uy = away

    def at(along, side):
        return (x + ux * along + uy * side, y + uy * along + ux * side)

    def stroke(a, b):
        return f"M {num(a[0])} {num(a[1])} L {num(b[0])} {num(b[1])}"

    parts = []
    if kind in ("N", "1..*"):
        parts += [stroke(at(13, 0), at(0, -7)), stroke(at(13, 0), at(0, 7))]
    if kind == "1..*":
        parts.append(stroke(at(18, -7), at(18, 7)))
    if kind in ("1", "0..1"):
        parts.append(stroke(at(9, -7), at(9, 7)))
    if kind == "1":
        parts.append(stroke(at(14, -7), at(14, 7)))
    cv.path(" ".join(parts), "edge", "edges")
    if kind == "0..1":
        cv.circle(*at(17, 0), 4.5, "hollow", layer="edges")


def card_glyphs(from_card, to_card):
    def deco(cv, points, back):
        marks = (to_card, from_card) if back else (from_card, to_card)
        for (here, there), kind in zip(
            ((points[0], points[1]), (points[-1], points[-2])), marks, strict=True
        ):
            length = abs(there[0] - here[0]) + abs(there[1] - here[1]) or 1
            away = ((there[0] - here[0]) / length, (there[1] - here[1]) / length)
            cardinality(cv, here, away, kind)

    return deco


def _field(row):
    """(name, mark): a key or reference marker moves to the right edge of its row."""
    word, _, rest = row.partition(" ")
    return (rest, {"PK": "key", "FK": "reference"}[word]) if word in ("PK", "FK") else (row, "")


def table_size(node, groups):
    """Width and height of a table piece: a name, its IDs, then grouped rows."""
    rows = [_field(row) for group in groups for row in group]
    widest = max([measure(a, 13) + (measure(b, 13) + 28 if b else 0) for a, b in rows], default=0)
    look = draw_look.current()
    width = max(150, measure(node["label"], 15, bold=True), widest, tab_width(node))
    width = ceil4(max(width + sum(look.sides("table", node)) + 4, look.need(node)))
    height = 40 + (15 if ids_text(node) and look.ids_in_body else 0)
    height += sum(max(1, len(g)) * 24 + 8 for g in groups)
    return width, ceil4(height + look.crown(node) + look.foot(node, width))


def draw_table(cv, node, x, y, w, h, groups, rim=None):
    left, right = cv.look.sides("table", node)
    ink, name_at = cv.look.ink(node, rim), y + 26 + cv.look.crown(node)
    named = [(x + left, name_at, 15, node["label"])]
    out = [cv.piece("table", x, y, w, h, node.get("focal") is True, rim, node, named)]
    out.append(cv.ttext(x + left, name_at, node["label"], ink + "node-name", bold=True))
    cy = name_at + 10
    if ids_text(node) and cv.look.ids_in_body:
        out.append(cv.ttext(x + left, name_at + 16, ids_text(node), ink + "ids", size=11))
        cy += 15
    for group in groups:
        out.append(cv.tline(x + left, cy, x + w - right, cy, "rule"))
        cy += 4
        for row in group or [""]:
            cy += 24
            if not row:
                continue
            name, mark = _field(row)
            out.append(cv.ttext(x + left, cy - 7, name, ink + "link", size=13))
            if mark:
                out.append(cv.ttext(x + w - right, cy - 7, mark, ink + "small", "end", 13))
        cy += 4
    cv.node(node, "".join(out), (x, y, w, h))


UML_MARKS = {
    "association": dict(end="arrow"),
    "inheritance": dict(end="triangle"),
    "realization": dict(end="triangle", dashed=True),
    "composition": dict(start="diamond", end=None),
    "aggregation": dict(start="hollow-diamond", end=None),
    "dependency": dict(end="arrow", dashed=True),
}


def class_graph(spec):
    kind = spec["type"]

    def groups(n):
        if kind == "uml-class":
            return [n["attributes"], n["operations"]]
        return [n.get("fields", [])] if kind == "er" else [n["columns"]]

    width = max(table_size(n, groups(n))[0] for n in spec["nodes"])

    def make_nodes(lane_of, rim_of, aside):
        out = []
        for n in spec["nodes"]:
            rim = rim_of(n)

            def render(cv, x, y, w, h, n=n, rim=rim):
                draw_table(cv, n, x, y, w, h, groups(n), rim)

            height = table_size(n, groups(n))[1]
            lane = lane_of(n) if lane_of else 0
            rim = bool(rim) and draw_look.current().rims
            out.append(FNode(n["id"], width, height, render, lane, rim=rim))
        return out

    edges = []
    for e in spec.get("edges", []):
        if kind == "uml-class":
            looks = UML_MARKS[e["kind"]]
        else:
            looks = dict(end=None, deco=card_glyphs(e["from_card"], e["to_card"]))
        edges.append(FEdge(e["from"], e["to"], e["label"], **looks))
    return compose(spec, make_nodes, edges)
