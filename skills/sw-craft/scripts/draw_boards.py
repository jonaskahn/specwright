"""Containment, cycle, board, set and calendar drawings."""

from __future__ import annotations

import math
from datetime import date, timedelta

import draw_ground
import draw_look
from draw_common import esc
from draw_graphs import draw_card, piece_text
from draw_layout import (
    Canvas,
    ceil4,
    glyph,
    ids_text,
    measure,
    num,
    overlaps,
    tab_width,
    wrap,
)
from draw_plots import d_cls

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def nested(spec):
    cv = Canvas()
    nodes = spec["nodes"]
    kids = {n["id"]: [] for n in nodes}
    for n in nodes:
        if n.get("parent"):
            kids[n["parent"]].append(n)
    root = next(n for n in nodes if not n.get("parent"))

    def size(n):
        own = measure(n["label"], 15, bold=True) + 32 + max(tab_width(n), 0)
        if not kids[n["id"]]:
            return max(220, ceil4(own)), 56
        parts = [size(c) for c in kids[n["id"]]]
        return max(ceil4(own), max(p[0] for p in parts) + 32), 44 + sum(
            p[1] + 12 for p in parts
        ) + 4

    # Children fill their parent's width so every boundary stays visibly nested.
    def fit(n, x, y, depth, width):
        h = size(n)[1]
        cls = "focal" if n.get("focal") is True else "box" if depth % 2 == 0 else "lane"
        body = [
            cv.trect(x, y, width, h, cls, 8 if kids[n["id"]] else 6),
            cv.ttext(x + 16, y + 26, n["label"], "node-name", bold=True),
            cv.tab(n, x + width - 16, y + 26),
        ]
        cv.node(n, "".join(body), None if kids[n["id"]] else (x, y, width, h))
        cy = y + 44
        for c in kids[n["id"]]:
            fit(c, x + 16, cy, depth + 1, width - 32)
            cy += size(c)[1] + 12

    fit(root, 0, 0, 0, size(root)[0])
    return cv


def layer_stack(spec):
    cv = Canvas()
    nodes = spec["nodes"]
    width = max(
        560,
        max(measure(n["label"], 15, True) + 90 + tab_width(n) for n in nodes),
        max(measure(n["responsibility"], 13) + 90 for n in nodes),
    )
    for i, n in enumerate(nodes):
        y = i * 84
        cls = "box focal" if n.get("focal") is True else "box"
        body = [
            cv.trect(0, y, width, 72, cls, 6),
            cv.tcircle(32, y + 36, 14, "hollow"),
            cv.ttext(32, y + 41, str(i + 1), "value", "middle", bold=True),
            cv.ttext(64, y + 32, n["label"], "node-name", bold=True),
            cv.ttext(64, y + 54, n["responsibility"], "small", size=13),
            cv.tab(n, width - 16, y + 32),
        ]
        cv.node(n, "".join(body), (0, y, width, 72))
    return cv


def loop(spec):
    cv = Canvas()
    nodes, edges = spec["nodes"], spec["edges"]
    n = len(nodes)
    pill = max(measure(e["label"], 13) + 24 for e in edges)
    R = max(150, (pill + 90) * n / (2 * math.pi))
    r = 22
    ang = {nd["id"]: -math.pi / 2 + i * 2 * math.pi / n for i, nd in enumerate(nodes)}
    delta = (r + 10) / R
    for e in edges:
        a, b = ang[e["from"]], ang[e["to"]]
        if b <= a:
            b += 2 * math.pi
        p = (R * math.cos(a + delta), R * math.sin(a + delta))
        q = (R * math.cos(b - delta), R * math.sin(b - delta))
        large = 1 if (b - a - 2 * delta) > math.pi else 0
        d = f"M {p[0]:.2f} {p[1]:.2f} A {R:g} {R:g} 0 {large} 1 {q[0]:.2f} {q[1]:.2f}"
        cv.path(d, "edge", "edges", 'marker-end="url(#arrow)"', (-R, -R, 2 * R, 2 * R))
        mid = (a + b) / 2
        mx_, my_ = R * math.cos(mid), R * math.sin(mid)
        pw = measure(e["label"], 13) + 20
        cv.put(
            "tickets",
            f'<rect x="{num(mx_ - pw / 2)}" y="{num(my_ - 11)}" width="{num(pw)}" height="22" '
            f'rx="11" class="ticket"/><text x="{num(mx_)}" y="{num(my_ + 4)}" class="small" '
            f'text-anchor="middle">{esc(e["label"])}</text>',
            (mx_ - pw / 2, my_ - 11, pw, 22),
        )
        cv.ticket_rects.append((mx_ - pw / 2, my_ - 11, pw, 22))
        cv.flows.append((d, R * (b - a - 2 * delta), e["to"]))
    for i, nd in enumerate(nodes):
        a = ang[nd["id"]]
        x, y = R * math.cos(a), R * math.sin(a)
        cls = "focal" if nd.get("focal") is True else "hollow"
        body = [
            cv.tcircle(x, y, r, cls),
            cv.ttext(x, y + 5, str(i + 1), "value", "middle", bold=True),
        ]
        c = math.cos(a)
        anchor = "middle" if abs(c) < 0.3 else "start" if c > 0 else "end"
        lx, ly = (R + r + 18) * math.cos(a), (R + r + 18) * math.sin(a)
        if abs(c) < 0.3:
            ly += 14 if math.sin(a) > 0 else -4
        text, _w = cv.label(nd, lx, ly, anchor)
        cv.node(nd, "".join(body) + text, (x - r, y - r, 2 * r, 2 * r))
    return cv


def fishbone(spec):
    cv = Canvas()
    nodes = spec["nodes"]
    cats = list(dict.fromkeys(n["category"] for n in nodes))
    twig = (
        max(
            measure(n["label"], 15, True) + (tab_width(n) + 8 if tab_width(n) else 0) for n in nodes
        )
        + 24
    )
    pitch = max(150, twig + 56)
    per_cat = {c: [n for n in nodes if n["category"] == c] for c in cats}
    reach = max(len(v) for v in per_cat.values())
    arm = 60 + 34 * reach
    mid = arm + 40
    x_end = 40 + pitch * (math.ceil(len(cats) / 2)) + twig
    for ci, cat in enumerate(cats):
        side = -1 if ci % 2 == 0 else 1
        x = twig + 40 + (ci // 2) * pitch
        y_end = mid + side * arm
        cv.line(x, mid, x, y_end, "edge", "edges")
        hw = max(110, measure(cat, 15, True) + 28)
        head_y = y_end - 30 if side < 0 else y_end
        cv.rect(x - hw / 2, head_y, hw, 30, "box", 4, "nodes")
        cv.text(x, head_y + 20, cat, "node-name", "middle", bold=True)
        for k, n in enumerate(per_cat[cat]):
            yt = mid + side * (46 + 34 * k)
            tw = measure(n["label"], 15, True) + (tab_width(n) + 8 if tab_width(n) else 0) + 16
            body = [cv.tline(x - tw, yt, x, yt, "edge")]
            text, _w = cv.label(n, x - tw + 4, yt - 12, "start")
            cv.node(n, "".join(body) + text, (x - tw, yt - 24, tw, 28))
    cv.path(
        f"M 0 {mid} H {x_end}", "edge", "edges", 'marker-end="url(#arrow)"', (0, mid - 1, x_end, 2)
    )
    lines = wrap(spec["effect"], 200, 15, True)
    ew = max(measure(line, 15, True) for line in lines) + 32
    eh = 24 + 22 * len(lines)
    cv.rect(x_end, mid - eh / 2, ew, eh, "focal", 6, "nodes")
    for k, line in enumerate(lines):
        cv.text(x_end + 16, mid - eh / 2 + 28 + 22 * k, line, "node-name", bold=True)
    return cv


STATE_MARK = {
    "queued": ("square", "mk-stop"),
    "doing": ("diamond", "mk-run"),
    "blocked": ("triangle", "mk-fail"),
    "waiting": ("square", "mk-stop"),
    "done": ("circle", "mk-ok"),
}


def kanban(spec):
    """Columns of work; a card's rim names who holds it, stripes mark a blocked one."""
    cv = Canvas()
    cols, nodes = spec["columns"], spec["nodes"]
    limits = spec.get("limits", {})
    people = list(dict.fromkeys(n["owner"] for n in nodes))
    zones = draw_ground.colours(people)
    solo = len(people) == 1
    draw_ground.claim(spec, zones, lambda n: n["owner"])
    draw_look.refuse(n["id"] for n in nodes if n["state"] == "blocked")

    def rows(n):
        return [f"{n['state'].capitalize()}, {n['owner']}"]

    def rim(n):
        return "refused" if n["state"] == "blocked" else None if solo else zones[n["owner"]]

    width = max([piece_text(n, rows(n), min_w=176)[0] for n in nodes])
    tall = {n["id"]: piece_text(n, rows(n), min_w=width, max_w=width)[1] for n in nodes}
    wide, head, gap = width + 40, 46, 24
    held = {c: [n for n in nodes if n["column"] == c] for c in cols}
    over = {c for c in cols if limits.get(c) and len(held[c]) > limits[c]}
    if over:
        head += 22
    low = max(head + sum(tall[n["id"]] + gap for n in held[c]) + 4 for c in cols)
    for i, c in enumerate(cols):
        x, limit = i * (wide + 10), limits.get(c)
        title = f"{c}: {len(held[c])}" + (f" of {limit}" if limit else "")
        cv.area(x, 0, wide, max(low, 120), zones[people[0]] if solo else "canvas", title)
        if c in over:
            cv.add("under", glyph("triangle", x + 24, 42, "mk-fail", 5))
            cv.text(x + 36, 47, "Over the limit", "link", size=13, layer="under")
        y = head
        for n in held[c]:
            h = tall[n["id"]]
            shape, mark = STATE_MARK[n["state"]]
            left, right = cv.look.sides("step", n)
            base = y + 41 + cv.look.crown(n)
            base += 19 * (len(wrap(n["label"], width - left - right, 15, True)) - 1)
            draw_card(
                cv,
                n,
                x + 20,
                y,
                width,
                h,
                rows(n),
                rim=rim(n),
                extra=cv.look.mark(shape, x + 20 + width - right - 6, base, mark, n),
            )
            y += h + gap
    entries = [] if solo else [(zones[p], p) for p in people]
    if any(n["state"] == "blocked" for n in nodes):
        entries.append(("refused", "Blocked"))
    draw_ground.key(cv, entries)
    return cv


def venn(spec):
    cv = Canvas()
    nodes = spec["nodes"]
    n = len(nodes)
    R = 140
    centers = (
        [(R, R + 40), (R + 120, R + 40)]
        if n == 2
        else [(R, R + 40), (R + 120, R + 40), (R + 60, R + 40 + 104)]
        if n == 3
        else [(R, R + 40)]
    )
    sets = [set(nd["members"]) for nd in nodes]
    for i, nd in enumerate(nodes):
        cx, cy = centers[i]
        k = i % 5 + 1
        label_y = cy - R - 14 if i < 2 or n < 3 else cy + R + 24
        text, _w = cv.label(nd, cx, label_y, "middle")
        cv.node(nd, cv.tcircle(cx, cy, R, f"set series-{k}") + text)
    members = sorted(set().union(*sets))
    # Region counts sit at the centroid of each exclusive region.
    regions = {}
    for gx in range(0, 500, 6):
        for gy in range(0, 500, 6):
            key = tuple(math.hypot(gx - c[0], gy - c[1]) <= R - 6 for c in centers)
            if any(key):
                regions.setdefault(key, []).append((gx, gy))
    for key, pts in regions.items():
        count = sum(all((m in sets[i]) == key[i] for i in range(n)) for m in members)
        if count:
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            cv.text(cx, cy + 6, str(count), "value halo", "middle", size=20, bold=True)
    top = max(c[1] for c in centers) + R + 56
    cv.text(0, top, "Membership", "micro", size=12)
    colw = [max(measure(nd["label"], 13), 40) + 20 for nd in nodes]
    mw = max(measure(m, 15) for m in members) + 24
    x = mw
    for i, nd in enumerate(nodes):
        cv.text(x + colw[i] / 2, top + 26, nd["label"], "small", "middle", 13)
        x += colw[i]
    for r, m in enumerate(members):
        y = top + 54 + r * 28
        cv.text(0, y + 5, m, "node-name", bold=True)
        x = mw
        for i in range(n):
            if m in sets[i]:
                cv.circle(x + colw[i] / 2, y, 6, f"series-{i % 5 + 1}")
            else:
                cv.text(x + colw[i] / 2, y + 5, "—", "small", "middle", 13)
            x += colw[i]
    return cv


def _periods(lo, hi):
    """Calendar bands that cover the span: (first day, first day after, name)."""
    days = (hi - lo).days + 1
    out = []
    if days > 70:
        cur = date(lo.year, lo.month, 1)
        while cur <= hi:
            nxt = date(cur.year + (cur.month == 12), cur.month % 12 + 1, 1)
            year = f" {cur.year}" if cur.month == 1 or not out else ""
            out.append((cur, nxt, MONTHS[cur.month - 1] + year))
            cur = nxt
        return out
    step = 1 if days <= 10 else 7
    cur = lo if step == 1 else lo - timedelta(days=lo.weekday())
    while cur <= hi:
        nxt = cur + timedelta(days=step)
        out.append((cur, nxt, _day(cur)))
        cur = nxt
    return out


def _day(d):
    return f"{d.day} {MONTHS[d.month - 1]}"


def _span(start, end):
    """A date range without saying the shared month twice."""
    if start == end:
        return _day(start)
    if (start.year, start.month) == (end.year, end.month):
        return f"{start.day} to {_day(end)}"
    return f"{_day(start)} to {_day(end)}"


def _calendar(cv, periods, x0, wide, top, low):
    """Period bands on the canvas colour; returns the day -> x scale."""
    lo, hi = periods[0][0], periods[-1][1]
    days = (hi - lo).days

    def at(d):
        return x0 + (d - lo).days / days * wide

    skip = 1
    while any(
        measure(name, 13, bold=True) + 12 > at(b) - at(a) + (skip - 1) * (at(b) - at(a))
        for a, b, name in periods
    ):
        skip += 1
    for k, (a, b, name) in enumerate(periods):
        cv.area(
            at(a), top, at(b) - at(a) - 4, low - top, "canvas", radius=min(14, (at(b) - at(a)) / 3)
        )
        if k % skip == 0:
            cv.text(at(a) + 10, top + 24, name, "micro", layer="under", size=13, role="title")
    return at


def _stand(xs, widths, tall, wide):
    """Rects for the events: as few levels as possible, no card or stem over another."""

    def spots(x, w, reach):
        for level in range(1, reach + 1):
            for y in (-level * (tall + 26), level * (tall + 26) - tall):
                for back in (22, w / 2, w - 22):
                    left = min(max(x - back, 8), wide - w - 12)
                    yield (left, y, w, tall), (x - 3, min(y, 0), 6, abs(y))

    def fill(k, placed, reach, budget):
        if k == len(xs):
            return placed
        for rect, stem in spots(xs[k], widths[k], reach):
            budget[0] -= 1
            if budget[0] < 0:
                return None
            if any(
                overlaps(rect, r, 20) or overlaps(stem, r, 8) or overlaps(rect, s, 8)
                for r, s in placed
            ):
                continue
            done = fill(k + 1, [*placed, (rect, stem)], reach, budget)
            if done:
                return done
        return None

    for reach in range(1, len(xs) + 1):
        found = fill(0, [], reach, [4000])
        if found:
            return [rect for rect, _ in found]
    return [next(spots(x, w, 1))[0] for x, w in zip(xs, widths, strict=True)]


def timeline(spec):
    """Events on a proportional axis: pieces above and below, joined to their day."""
    cv = Canvas()
    nodes = sorted(spec["nodes"], key=lambda n: n["date"])
    people = draw_ground.owners(spec)
    zones = draw_ground.colours(people)
    if people:
        draw_ground.claim(spec, zones, lambda n: n.get("actor", people[0]))
    days = [date.fromisoformat(n["date"]) for n in nodes]
    periods = _periods(days[0], days[-1])
    sizes = [piece_text(n, [_day(d)], max_w=196) for n, d in zip(nodes, days, strict=True)]
    wide = max(780, 74 * len(periods) if len(periods) <= 12 else 780)
    tall = max(s[1] for s in sizes)
    lo, hi = periods[0][0], periods[-1][1]
    xs = [(d - lo).days / (hi - lo).days * wide + wide / (hi - lo).days / 2 for d in days]
    spots = _stand(xs, [s[0] for s in sizes], tall, wide)
    top = min(r[1] for r in spots) - 46
    low = max(max(r[1] + r[3] for r in spots), 24) + 22
    _calendar(cv, periods, 0, wide, top, low)
    cv.line(4, 0, wide - 8, 0, "line", "edges")
    for i, (n, d, x, rect) in enumerate(zip(nodes, days, xs, spots, strict=True)):
        end = rect[1] + rect[3] if rect[1] < 0 else rect[1]
        cv.line(x, 0, x, end, "line", "edges")
        rim = zones[n.get("actor", people[0])] if people else None
        dot = cv.tcircle(x, 0, 6, f"solid pop {d_cls(i)}")
        draw_card(cv, n, rect[0], rect[1], rect[2], rect[3], [_day(d)], rim=rim, extra=dot)
    if people:
        draw_ground.key(cv, [(zones[p], p) for p in people])
    return cv


def gantt(spec):
    """Bars on calendar bands, coloured by who does the work."""
    cv = Canvas()
    nodes = spec["nodes"]
    people = draw_ground.owners(spec)
    zones = draw_ground.colours(people)
    one = draw_ground.sole_owner(spec)
    plain = draw_ground.colours([one])[one] if one else "zone-2"
    starts = [date.fromisoformat(n["start"]) for n in nodes]
    ends = [date.fromisoformat(n["end"]) for n in nodes]
    periods = _periods(min(starts), max(ends))
    left = max(max(measure(n["label"], 15, True), tab_width(n)) for n in nodes) + 28
    wide, row, top = 640, 58, 44
    low = top + row * len(nodes) + 6
    at = _calendar(cv, periods, left, wide, 0, low)
    for i, (n, s, e) in enumerate(zip(nodes, starts, ends, strict=True)):
        y = top + i * row
        x, x2 = at(s), at(e + timedelta(days=1)) - 4
        ids = ids_text(n)
        text = _span(s, e)
        need = measure(text, 13)
        out = [cv.ttext(0, y + (20 if ids else 28), n["label"], "node-name", bold=True)]
        if ids:
            out.append(cv.ttext(0, y + 37, ids, "ids", size=11))
        zone = zones[n.get("actor", people[0])] if people else plain
        out.append(cv.look.bar(cv, x, y + 4, max(8, x2 - x), 38, zone, f"enter {d_cls(i)}"))
        if n.get("focal") is True:
            out.append(cv.trect(x, y + 4, max(8, x2 - x), 38, "outline", 12))
        if need + 20 <= x2 - x:
            out.append(cv.ttext(x + 12, y + 28, text, cv.look.on_bar(zone) + "link", size=13))
        elif x2 + 8 + need <= left + wide - 6:
            out.append(cv.ttext(x2 + 8, y + 28, text, cv.look.label, size=13))
        else:
            out.append(cv.ttext(x - 8, y + 28, text, cv.look.label, "end", 13))
        cv.node(n, "".join(out))
        cv.boxes[n["id"]] = (0, y, left + wide, row - 6)
    if people:
        draw_ground.key(cv, [(zones[p], p) for p in people])
    return cv


MATRIX = {
    "allow": ("circle", "mk-ok", "Allow"),
    "deny": ("triangle", "mk-fail", "Deny"),
    "unknown": ("diamond", "mk-run", "Unknown"),
}


def matrix(spec):
    """Roles down, resources across; each role's row is its own coloured area."""
    cv = Canvas()
    nodes, cols = spec["nodes"], spec["columns"]
    zones = draw_ground.colours([n["label"] for n in nodes])
    left = max(max(measure(n["label"], 15, True), tab_width(n)) for n in nodes) + 40
    heads = [wrap(c, 124, 13, True) for c in cols]
    cell, row, apart = 134, 62, 24
    top = 16 * max(len(h) for h in heads) + 6
    for j, lines in enumerate(heads):
        for k, line in enumerate(lines):
            y = top - 14 - 16 * (len(lines) - 1 - k)
            cv.text(left + j * cell + 2, y, line, "micro", layer="under", size=13)
    for i, n in enumerate(nodes):
        y = top + i * (row + 6)
        cv.area(0, y, left + cell * len(cols) - 6, row, zones[n["label"]])
        ids = ids_text(n)
        out = [cv.ttext(18, y + (27 if ids else 35), n["label"], "node-name", bold=True)]
        if ids:
            out.append(cv.ttext(18, y + 44, ids, "ids", size=11))
        for j, value in enumerate(n["permissions"]):
            shape, mark, word = MATRIX[value]
            x, w, h = left + j * cell, cell - apart, row - 28
            if value == "unknown":
                out.append(cv.trect(x, y + 14, w, h, "ghost dark", 10))
            else:
                out.append(
                    cv.look.cell(cv, x, y + 14, w, h, "refused" if value == "deny" else None)
                )
                cv.node_rects.append((x, y + 14, w, h))
            out.append(glyph(shape, x + 20, y + 14 + h / 2, mark, 5))
            out.append(cv.ttext(x + 34, y + 14 + h / 2 + 5, word, "link", size=13))
        cv.node(n, "".join(out))
        cv.boxes[n["id"]] = (0, y, left + cell * len(cols) - 6, row)
    return cv


def build(spec):
    return {
        "nested": nested,
        "layer-stack": layer_stack,
        "loop": loop,
        "fishbone": fishbone,
        "kanban": kanban,
        "venn": venn,
        "timeline": timeline,
        "gantt": gantt,
        "dp-security-matrix": matrix,
    }[spec["type"]](spec)
