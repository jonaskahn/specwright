"""Board, matrix and calendar drawings."""

from __future__ import annotations

from datetime import date, timedelta

import draw_ground
import draw_look
from draw_graphs import draw_card, piece_text
from draw_layout import (
    Canvas,
    glyph,
    ids_text,
    measure,
    overlaps,
    tab_width,
    wrap,
)

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def d_cls(i):
    return f"d{min(i + 1, 8)}"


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
        "kanban": kanban,
        "timeline": timeline,
        "gantt": gantt,
        "dp-security-matrix": matrix,
    }[spec["type"]](spec)
