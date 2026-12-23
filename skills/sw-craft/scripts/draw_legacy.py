"""The eight business-analysis notations: contract, drawing and Mermaid source."""

from __future__ import annotations

import re

import draw_ground
import draw_look
from draw_common import ParagraphRequired, label, look
from draw_flow import FEdge, FNode
from draw_graphs import (
    class_graph,
    compose,
    draw_card,
    flow_edges,
    flow_nodes,
    ids_lines,
    piece_text,
)
from draw_layout import Canvas, ceil4, glyph, measure, num, rounded, wrap

from kitlib.ids import parse_ref

TYPES = (
    "swimlane",
    "flowchart",
    "journey",
    "service-blueprint",
    "feature-map",
    "state",
    "sequence",
    "er",
)
MERMAID = {"flowchart", "journey", "state", "sequence", "er"}


def validate(spec):
    if not isinstance(spec, dict) or spec.get("type") not in TYPES:
        raise ValueError("choose one of the eight BA diagram types")
    kind = spec["type"]
    label(spec.get("title"), 96)
    nodes = spec.get("nodes")
    limit = 12 if kind == "feature-map" else 6 if kind == "journey" else 9
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= limit:
        raise ValueError(f"split the diagram: expected 1..{limit} nodes")
    actors = spec.get("actors", ["Reader"])
    if not isinstance(actors, list) or not 1 <= len(actors) <= 6 or len(set(actors)) != len(actors):
        raise ValueError("actors must be 1..6 unique names")
    for actor in actors:
        label(actor, 24)
    if len(nodes) < 5 and len(actors) == 1:
        raise ParagraphRequired("write a paragraph: fewer than 5 steps with one actor")
    names = set()
    for node in nodes:
        if not isinstance(node, dict) or not re.fullmatch(
            r"[A-Za-z][A-Za-z0-9_]{0,23}", str(node.get("id", ""))
        ):
            raise ValueError("node ids must be short letters, digits or underscores")
        if node["id"] in names:
            raise ValueError("duplicate node id")
        names.add(node["id"])
        label(node.get("label"), 32)
        refs = node.get("spec_ids", [])
        if (
            not isinstance(refs, list)
            or len(refs) > 3
            or any(not isinstance(r, str) or not parse_ref(r) for r in refs)
        ):
            raise ValueError("spec_ids must contain up to three valid spec references")
        if len(" · ".join(refs)) > 36:
            raise ValueError("split spec IDs across nodes: chip exceeds 36 characters")
        if node.get("actor", actors[0]) not in actors:
            raise ValueError("node actor is not declared")
        if "focal" in node and not isinstance(node["focal"], bool):
            raise ValueError("focal must be true or false")
        if kind == "flowchart" and node.get("kind", "step") not in {
            "start",
            "end",
            "step",
            "decision",
            "merge",
        }:
            raise ValueError("unknown flowchart shape")
        if kind == "journey":
            if node.get("feeling") not in {"high", "neutral", "low"}:
                raise ValueError("journey stages need high, neutral or low feeling")
            for key in ("touchpoint", "owner"):
                label(node.get(key), 28)
        if kind == "service-blueprint":
            cells = node.get("cells", {})
            if not isinstance(cells, dict) or set(cells) - {
                "evidence",
                "customer",
                "frontstage",
                "backstage",
                "support",
            }:
                raise ValueError("unknown blueprint layer")
            for value in cells.values():
                label(value, 28)
        if kind == "feature-map" and (
            node.get("activity") not in spec.get("activities", [])
            or node.get("slice") not in spec.get("slices", [])
        ):
            raise ValueError("cards need a declared activity and outcome slice")
        if kind == "er":
            fields = node.get("fields", [])
            if not isinstance(fields, list) or len(fields) > 4:
                raise ValueError("entities allow at most four fields")
            for field in fields:
                label(field, 30)
                if not re.fullmatch(r"(?:PK |FK )?[A-Za-z][A-Za-z0-9_]*", field):
                    raise ValueError("fields use identifiers with optional PK or FK marker")
    look(spec)
    if sum(n.get("focal") is True for n in nodes) > 2:
        raise ValueError("at most two focal nodes; emphasis loses meaning beyond that")
    if kind == "journey" and sum(n.get("pain", False) is True for n in nodes) > 2:
        raise ValueError("journey allows at most two pain markers")
    if kind == "journey" and any(n.get("pain") and n["feeling"] != "low" for n in nodes):
        raise ValueError("pain markers belong at low feeling")
    if kind == "feature-map":
        for key, cap in (("activities", 5), ("slices", 3)):
            values = spec.get(key)
            if (
                not isinstance(values, list)
                or not 1 <= len(values) <= cap
                or len(set(values)) != len(values)
            ):
                raise ValueError(f"{key} must contain unique names within the budget")
            for value in values:
                label(value, 24)
    edges = spec.get("edges", [])
    if not isinstance(edges, list) or len(edges) > 2 * len(nodes):
        raise ValueError("split the diagram: too many transitions")
    if kind in {"journey", "service-blueprint", "feature-map"} and edges:
        raise ValueError("this type uses ordered columns, not arrows")
    for edge in edges:
        if (
            not isinstance(edge, dict)
            or edge.get("from") not in names
            or edge.get("to") not in names
        ):
            raise ValueError("edge endpoint is missing")
        label(edge.get("label"), 48)
        if kind == "sequence" and edge.get("kind", "call") not in {"call", "return", "async"}:
            raise ValueError("unknown sequence message kind")
        if kind == "er" and any(
            edge.get(k) not in {"1", "N", "0..1", "1..*"} for k in ("from_card", "to_card")
        ):
            raise ValueError("ER relationships need cardinality at both ends")
    if kind == "flowchart":
        for node in nodes:
            if node.get("kind") == "decision" and sum(e["from"] == node["id"] for e in edges) > 3:
                raise ValueError("decisions allow at most three exits")
    frames = spec.get("frames", [])
    if kind != "sequence" and frames:
        raise ValueError("frames are only for sequence diagrams")
    if not isinstance(frames, list) or len(frames) > 2:
        raise ValueError("split the sequence: at most two frames")
    for frame in frames:
        if frame.get("kind") not in {"alt", "opt", "loop"}:
            raise ValueError("sequence frames use alt, opt or loop")
        label(frame.get("label"), 32)
        if (
            not isinstance(frame.get("start"), int)
            or not isinstance(frame.get("end"), int)
            or not 0 <= frame["start"] <= frame["end"] < len(edges)
        ):
            raise ValueError("frame bounds must be message indexes")
    if kind == "journey" and len(actors) != 1:
        raise ValueError("journey requires one persona")
    for i, frame in enumerate(frames):
        for other in frames[i + 1 :]:
            if not (frame["end"] < other["start"] or other["end"] < frame["start"]):
                raise ValueError("sequence frames must not overlap; split alternatives")
    return spec


def _plain(n):
    return []


def swimlane(spec):
    lanes = spec.get("actors", ["Reader"])
    used = {n.get("actor", lanes[0]) for n in spec["nodes"]}
    lanes = [a for a in lanes if a in used]

    def make_nodes(lane_of, rim_of, aside):
        return flow_nodes(spec, _plain, lane_of, rim_of)

    return compose(
        spec, make_nodes, flow_edges(spec), lanes, lambda n: lanes.index(n.get("actor", lanes[0]))
    )


FLOW_SHAPES = {"start": "pill", "end": "pill", "decision": "decision", "merge": "merge"}


def flowchart(spec):
    def shape_of(n):
        shape = FLOW_SHAPES.get(n.get("kind", "step"), "step")
        return "step" if shape == "pill" and draw_ground.refused(n, "flowchart") else shape

    def make_nodes(lane_of, rim_of, aside):
        nodes = flow_nodes(spec, _plain, lane_of, rim_of, shape_of, aside)
        for i, n in enumerate(spec["nodes"]):
            if shape_of(n) == "merge":
                nodes[i] = _merge(n, nodes[i].lane)
        return nodes

    return compose(spec, make_nodes, flow_edges(spec), side=True, board=(_plain, shape_of))


def _merge(n, lane):
    """Paths that join: a dot with its name beside it."""

    def render(cv, x, y, w, h):
        dot = cv.tcircle(x + w / 2, y + 9, 9, "solid")
        name = cv.ttext(x + w / 2, y + 34, n["label"], "link", "middle", 13)
        cv.node(n, dot + name, (x, y, w, h))

    return FNode(n["id"], ceil4(max(20, measure(n["label"], 13) + 12)), 40, render, lane)


def state(spec):
    first, last = spec["nodes"][0]["id"], spec["nodes"][-1]["id"]

    def start(cv, x, y, w, h):
        cv.circle(x + w / 2, y + h / 2, 8, "solid")

    def stop(cv, x, y, w, h):
        cv.circle(x + w / 2, y + h / 2, 10, "hollow")
        cv.circle(x + w / 2, y + h / 2, 5, "solid")

    def make_nodes(lane_of, rim_of, aside):
        nodes = flow_nodes(spec, _plain, lane_of, rim_of)
        lane = {n.id: n.lane for n in nodes}
        nodes.insert(0, FNode("~start", 18, 18, start, lane[first]))
        return [*nodes, FNode("~end", 22, 22, stop, lane[last])]

    edges = [FEdge("~start", first), *flow_edges(spec), FEdge(last, "~end")]
    return compose(spec, make_nodes, edges)


def sequence(spec):
    """Participants on their own coloured columns; time runs down."""
    cv = Canvas()
    nodes, edges = spec["nodes"], spec.get("edges", [])
    names = [n.get("actor") if draw_ground.owners(spec) else n["label"] for n in nodes]
    zones = draw_ground.colours([a or n["label"] for a, n in zip(names, nodes, strict=True)], True)
    who = {n["id"]: a or n["label"] for a, n in zip(names, nodes, strict=True)}
    draw_ground.claim(spec, zones, lambda n: who[n["id"]])
    sizes = [piece_text(n, min_w=120, max_w=180) for n in nodes]
    width = max(s[0] for s in sizes)
    height = max(piece_text(n, min_w=width, max_w=width)[1] for n in nodes)
    index = {n["id"]: i for i, n in enumerate(nodes)}
    lines = [wrap(e["label"], 190, 13) for e in edges]
    pitch = width + 36
    for e, text in zip(edges, lines, strict=True):
        a, b = index[e["from"]], index[e["to"]]
        wide = max(measure(t, 13) for t in text)
        pitch = max(pitch, wide + 74 if a == b else (wide + 36) / abs(a - b))
    pitch = ceil4(pitch)
    cx = {n["id"]: i * pitch for i, n in enumerate(nodes)}
    frames = spec.get("frames", [])
    rows, y = [], height + 24
    for k, text in enumerate(lines):
        y += 34 + 16 * len(text) + (26 if any(f["start"] == k for f in frames) else 0)
        rows.append(y)
        y += 22 if edges[k]["from"] == edges[k]["to"] else 0
        y += 14 if any(f["end"] == k for f in frames) else 0
    bottom = y + 40
    for i, n in enumerate(nodes):
        zone = zones[names[i] or n["label"]]
        cv.look.column(cv, cx[n["id"]] - pitch / 2 + 1, -20, pitch - 2, bottom + 20, zone)
        draw_card(cv, n, cx[n["id"]] - width / 2, 0, width, height, middle=True)
        cv.line(cx[n["id"]], height, cx[n["id"]], bottom - 14, cv.look.lifeline(zone), "under")
    busy = {}
    for k, e in enumerate(edges):
        if e.get("kind", "call") != "return":
            busy.setdefault(e["to"], []).append(k)
    for i, ks in busy.items():
        for k in ks:
            later = [j for j, e in enumerate(edges) if j > k and e["from"] == i]
            answer = next((j for j in later if edges[j].get("kind") == "return"), None)
            end = rows[answer] + 6 if answer is not None else rows[k] + 28
            cv.rect(cx[i] - 6, rows[k] - 8, 12, end - rows[k] + 8, "act", 6, "edges")
    for f in frames:
        top = rows[f["start"]] - 16 * len(lines[f["start"]]) - 36
        inside = [
            cx[edges[k][end]] for k in range(f["start"], f["end"] + 1) for end in ("from", "to")
        ]
        left, right = min(inside) - 40, max(inside) + 40
        tag = f"{f['kind']}: {f['label']}"
        write = min(inside) + 14  # past the bar that shows the first one at work
        right = max(right, write + measure(tag, 13, bold=True) + 18)
        cv.rect(left, top, right - left, rows[f["end"]] + 24 - top, "frame", 12, "edges")
        cv.text(write, top + 20, tag, "micro", layer="tickets", size=13, role="label")
    for k, (e, text) in enumerate(zip(edges, lines, strict=True)):
        a, b, y = cx[e["from"]], cx[e["to"]], rows[k]
        kind = e.get("kind", "call")
        looks = f"edge step d{min(k + 1, 8)}" + ("" if kind == "call" else " dashed")
        mark = f'marker-end="url(#{"open" if kind == "async" else "arrow"})"'
        if a == b:
            points = [(a + 6, y), (a + 44, y), (a + 44, y + 22), (a + 8, y + 22)]
            at, anchor, base = a + 52, "start", y + 15 - 8 * (len(text) - 1)
        else:
            way = 1 if b > a else -1
            points = [(a + 7 * way, y), (b - 8 * way, y)]
            at, anchor, base = (a + b) / 2, "middle", y - 9 - 16 * (len(text) - 1)
        d, _ = rounded(points, 10)
        cv.path(d, looks, "edges", mark, (min(a, b), y, abs(b - a), 1))
        cv.routes.append(points)
        cv.ends.append(points)
        for j, line in enumerate(text):
            cv.text(
                at, base + 16 * j, line, cv.look.label, anchor, 13, layer="tickets", role="label"
            )
    return cv


def er(spec):
    return class_graph(spec)


FEELING = {
    "high": ("circle", "mk-ok"),
    "neutral": ("square", "mk-stop"),
    "low": ("triangle", "mk-fail"),
}


def journey(spec):
    """One column per stage, coloured by who owns it; the feeling curve runs underneath."""
    cv = Canvas()
    nodes = spec["nodes"]
    zones = draw_ground.colours([n["owner"] for n in nodes])
    draw_ground.claim(spec, zones, lambda n: n["owner"])
    width = max(
        [piece_text(n, min_w=120)[0] for n in nodes]
        + [ceil4(measure(n[k], 13) + 8) for n in nodes for k in ("touchpoint", "owner")]
    )
    height = max(piece_text(n, min_w=width, max_w=width)[1] for n in nodes)
    left, step = 86, width + 34
    touch, owner = height + 32, height + 58
    levels = {"high": height + 104, "neutral": height + 144, "low": height + 184}
    low = height + 218
    for name, y in (("Touchpoint", touch), ("Owner", owner)):
        cv.text(0, y, name, "small", size=13, layer="under")
    for name, y in levels.items():
        cv.text(0, y + 4, name.capitalize(), "small", size=13, layer="under")
    points = []
    for i, n in enumerate(nodes):
        x = left + i * step
        cv.look.column(cv, x, -16, step - 4, low + 16, zones[n["owner"]])
        mid = x + (step - 4) / 2
        draw_card(cv, n, mid - width / 2, 0, width, height)
        cv.text(mid - width / 2, touch, n["touchpoint"], "link", size=13)
        cv.text(mid - width / 2, owner, n["owner"], "link", size=13)
        points.append((mid, levels[n["feeling"]], n))
    for y in levels.values():
        cv.line(left, y, left + len(nodes) * step - 4, y, "level", "under")
    d = f"M {num(points[0][0])} {num(points[0][1])}"
    for (ax, ay, _), (bx, by, _n) in zip(points, points[1:], strict=False):
        half = (ax + bx) / 2
        d += f" C {num(half)} {num(ay)} {num(half)} {num(by)} {num(bx)} {num(by)}"
        cv.flows.append(
            (f"M {ax:g} {ay:g} L {bx:g} {by:g}", ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5, _n["id"])
        )
    cv.path(d, "curve", "edges", box=(left, levels["high"], step * len(nodes), 80))
    for x, y, n in points:
        cv.circle(x, y, 13, "box")
        cv.add("nodes", glyph(FEELING[n["feeling"]][0], x, y, FEELING[n["feeling"]][1], 6))
        if n.get("pain"):
            cv.text(x + 20, y + 22, "Pain", "value", bold=True)
    return cv


BLUEPRINT = ("evidence", "customer", "frontstage", "backstage", "support")
LAYER_ZONE = dict(zip(BLUEPRINT, ("zone-4", "zone-1", "zone-2", "zone-3", "zone-5"), strict=True))


def service_blueprint(spec):
    """Stages across, layers down; every filled cell is a piece on its layer's colour."""
    cv = Canvas()
    nodes = spec["nodes"]
    values = [v for n in nodes for v in n.get("cells", {}).values()]
    most = 176 if len(nodes) <= 5 else 132
    cell = ceil4(min(most, max([measure(v, 13) for v in values] + [100]) + 28))
    tall = 24 + 16 * max((len(wrap(v, cell - 26, 13)) for v in values), default=1)
    left = max(104, max(measure(name, 13, bold=True) for name in BLUEPRINT) + 32)
    step, row = cell + 18, tall + 26
    heads = [wrap(n["label"], cell - 6, 15, True) for n in nodes]
    ids = [ids_lines(n, cell) for n in nodes]
    head = max(19 * len(h) + 14 * len(i) for h, i in zip(heads, ids, strict=True)) + 14
    wide = left + len(nodes) * step + 4
    for r, name in enumerate(BLUEPRINT):
        gap = 16 if r > BLUEPRINT.index("frontstage") else 0
        y = head + r * (row + 4) + gap
        cv.area(0, y, wide, row, LAYER_ZONE[name])
        cv.text(16, y + row / 2 + 4, name.capitalize(), "micro", layer="under", role="title")
        for i, n in enumerate(nodes):
            x = left + i * step
            value = n.get("cells", {}).get(name)
            if value is None:
                cv.text(x + cell / 2, y + row / 2 + 4, "n/a", "small", "middle", 13)
                continue
            lines = wrap(value, cell - 26, 13)
            cv.put("nodes", cv.look.cell(cv, x, y + 13, cell, tall))
            cv.node_rects.append((x, y + 13, cell, tall))
            base = y + 13 + tall / 2 + 5 - 8 * (len(lines) - 1)
            for k, line in enumerate(lines):
                cv.text(x + 13, base + 16 * k, line, "link", size=13, role="piece")
        if name == "frontstage":
            line = y + row + 10
            cv.line(0, line, wide - 142, line, "visibility", "over")
            cv.text(wide, line + 4, "Line of visibility", "link", "end", 13, layer="over")
    for i, n in enumerate(nodes):
        x, y = left + i * step + 2, 15
        out = []
        for line in heads[i]:
            out.append(cv.ttext(x, y, line, "node-name", bold=True))
            y += 19
        for line in ids[i]:
            out.append(cv.ttext(x, y - 2, line, "ids", size=11))
            y += 14
        cv.node(n, "".join(out))
    return cv


def feature_map(spec):
    """Activities across; each release slice is a coloured area with its cards."""
    cv = Canvas()
    nodes, acts, slices = spec["nodes"], spec["activities"], spec["slices"]
    zones = {name: f"zone-{k + 1}" for k, name in enumerate(slices)}
    draw_look.claim({n["id"]: (zones[n["slice"]], "") for n in nodes})
    width = max([piece_text(n, max_w=184)[0] for n in nodes] + [measure(a, 15, True) for a in acts])
    width = ceil4(width)
    tall = {n["id"]: piece_text(n, min_w=width, max_w=width)[1] for n in nodes}
    step = width + 28
    for i, name in enumerate(acts):
        cv.text(24 + i * step, 0, name, "node-name", bold=True, layer="under")
    y = 18
    for k, name in enumerate(slices):
        stacks = [[n for n in nodes if (n["activity"], n["slice"]) == (a, name)] for a in acts]
        deep = max([sum(tall[n["id"]] + 14 for n in s) - 14 for s in stacks if s] or [40])
        wide = max(24 * 2 + step * len(acts) - 28, measure(name, 13, bold=True) + 40)
        cv.area(0, y, wide, deep + 66, f"zone-{k + 1}", name)
        for i, stack in enumerate(stacks):
            cy = y + 42
            for n in stack:
                draw_card(cv, n, 24 + i * step, cy, width, tall[n["id"]])
                cy += tall[n["id"]] + 14
        y += deep + 66 + 8
    return cv


BUILDERS = {
    "swimlane": swimlane,
    "flowchart": flowchart,
    "journey": journey,
    "service-blueprint": service_blueprint,
    "feature-map": feature_map,
    "state": state,
    "sequence": sequence,
    "er": er,
}


def build(spec):
    return BUILDERS[spec["type"]](spec)


def mermaid(spec):
    kind = spec["type"]
    if kind not in MERMAID:
        return None
    nodes = spec["nodes"]
    aliases = {n["id"]: f"n{i}" for i, n in enumerate(nodes)}

    def quoted(value):
        return "".join(c if c.isalnum() or c == " " else f"#{ord(c)};" for c in value)

    labels = {
        n["id"]: quoted(
            n["label"] + (" (" + ", ".join(n["spec_ids"]) + ")" if n.get("spec_ids") else "")
        )
        for n in nodes
    }
    lines = [
        {
            "state": "stateDiagram-v2",
            "flowchart": "flowchart TD",
            "sequence": "sequenceDiagram",
            "er": "erDiagram",
            "journey": "journey",
        }[kind]
    ]
    for node in nodes:
        key, name = aliases[node["id"]], labels[node["id"]]
        if kind == "state":
            lines.append(f'    state "{name}" as {key}')
        elif kind == "sequence":
            lines.append(f"    participant {key} as {name}")
        elif kind == "er":
            lines.append(f'    {key}["{name}"] {{')
            for field in node.get("fields", []):
                parts = field.split()
                lines.append(
                    f"        string {parts[-1]}" + (f" {parts[0]}" if len(parts) > 1 else "")
                )
            lines.append("    }")
        elif kind == "flowchart":
            shape = node.get("kind", "step")
            left, right = {
                "decision": ('{"', '"}'),
                "start": ('(["', '"])'),
                "end": ('(["', '"])'),
                "merge": ('(("', '"))'),
            }.get(shape, ('["', '"]'))
            lines.append(f"    {key}{left}{name}{right}")
        else:
            lines.extend(
                [
                    f"    section {name}",
                    f"    {name}: { {'high': 5, 'neutral': 3, 'low': 1}[node['feeling']] }: Reader",
                ]
            )
    if kind == "state":
        lines.append(f"    [*] --> {aliases[nodes[0]['id']]}")
    cards = {"1": "||", "N": "o{", "0..1": "o|", "1..*": "|{"}
    for i, edge in enumerate(spec.get("edges", [])):
        a, b, name = aliases[edge["from"]], aliases[edge["to"]], quoted(edge["label"])
        if kind == "sequence":
            for frame in spec.get("frames", []):
                if frame["start"] == i:
                    lines.append(f"    {frame['kind']} {quoted(frame['label'])}")
            arrow = {"call": "->>", "return": "-->>", "async": "--)"}[edge.get("kind", "call")]
            lines.append(f"    {a}{arrow}{b}: {name}")
            for frame in reversed(spec.get("frames", [])):
                if frame["end"] == i:
                    lines.append("    end")
        elif kind == "er":
            left = {"1": "||", "N": "}o", "0..1": "|o", "1..*": "}|"}[edge["from_card"]]
            lines.append(f'    {a} {left}--{cards[edge["to_card"]]} {b} : "{name}"')
        elif kind == "state":
            lines.append(f"    {a} --> {b}: {name}")
        else:
            lines.append(f'    {a} -->|"{name}"| {b}')
    if kind == "state":
        lines.append(f"    {aliases[nodes[-1]['id']]} --> [*]")
    return "\n".join(lines) + "\n"
