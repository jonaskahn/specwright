"""Judge the finished drawing: what a reader would trip over, found from recorded geometry.

`faults` are defects (cut text, a label on a line, a hidden arrowhead, unreadable contrast);
`crossings` are lines that cross. The layouts are tried until one has neither, and what is
left is reported by the caller, never drawn in silence.
"""

from __future__ import annotations

import re
from functools import cache

import draw_look
from draw_common import ASSETS
from draw_layout import overlaps

HEAD = 12  # length of an arrowhead
MIN_CONTRAST = 4.5
_SEE_THROUGH = {"hatch", "stripe", "area", "set", "band", "ghost", "frame", "hollow", "outline"}
# Outlines that a style lays over its pieces.
_SEE_THROUGH |= {"cell-line", "bold-line", "dim", "fence"}


def luminance(colour):
    values = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in values]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(one, other):
    high, low = sorted((luminance(one), luminance(other)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@cache
def skin(style=draw_look.DEFAULT, ink=None):
    """(light tokens, dark tokens, class -> fill token) of one style, read from its CSS."""
    token = re.compile(r"--([a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]{6})")
    light, dark, fills = {}, {}, {}
    for css in (
        (ASSETS / "theme.css").read_text(encoding="utf-8"),
        draw_look.get(style, ink).css(),
    ):
        first, _, rest = css.partition("@media")
        light.update(token.findall(first))
        dark = {**light, **dark, **dict(token.findall(rest.partition("body")[0]))}
        for name, body in re.findall(r"\.([a-z][\w-]*)\s*\{([^{}]*)\}", css):
            found = re.search(r"(?:^|[;\s])fill\s*:\s*var\(--([\w-]+)\)", body)
            if found:
                fills[name] = found.group(1)
    return light, dark, fills


def segments(points):
    return list(zip(points, points[1:], strict=False))


def _box(seg):
    (ax, ay), (bx, by) = seg
    return (min(ax, bx), min(ay, by), abs(ax - bx), abs(ay - by))


def _inner(rect, by):
    return (rect[0] + by, rect[1] + by, max(0, rect[2] - 2 * by), max(0, rect[3] - 2 * by))


def _holds(rect, x, y):
    return rect[0] <= x <= rect[0] + rect[2] and rect[1] <= y <= rect[1] + rect[3]


def _crossing(a, b):
    """The point where an upright and a level segment cross inside both, else None."""
    level = [s for s in (a, b) if abs(s[0][1] - s[1][1]) < 0.01]
    upright = [s for s in (a, b) if abs(s[0][0] - s[1][0]) < 0.01]
    if len(level) != 1 or len(upright) != 1:
        return None
    x, y = upright[0][0][0], level[0][0][1]
    lx, ly = sorted(p[0] for p in level[0]), sorted(p[1] for p in upright[0])
    return (x, y) if lx[0] + 1 < x < lx[1] - 1 and ly[0] + 1 < y < ly[1] - 1 else None


def crossings(cv):
    """Pairs of connectors that cross, once per point."""
    found = set()
    for i, one in enumerate(cv.routes):
        for other in cv.routes[i + 1 :]:
            for a in segments(one):
                for b in segments(other):
                    point = _crossing(a, b)
                    if point:
                        found.add((round(point[0]), round(point[1])))
    return sorted(found)


def _ground(cv, rect):
    """Class of the topmost opaque shape under a text."""
    x, y = rect[0] + rect[2] / 2, rect[1] + rect[3] / 2
    best = None
    for rank, order, shape, cls in cv.fills:
        names = cls.split()
        if set(names) & _SEE_THROUGH or not _holds(shape, x, y):
            continue
        if best is None or (rank, order) >= best[0]:
            best = ((rank, order), names)
    return best[1] if best else ["paper"]


def _contrast_faults(cv):
    light, dark, fills = skin(cv.look.name, cv.look.own_ink)
    out = []
    for rect, value, cls, _role in cv.texts:
        ink = next((fills[c] for c in cls.split() if c in fills), "sw-ink")
        under = next((fills[c] for c in reversed(_ground(cv, rect)) if c in fills), "sw-bg")
        if any(contrast(t[ink], t[under]) < MIN_CONTRAST for t in (light, dark)):
            out.append(f"'{value}' is hard to read on its background")
    return out


def faults(cv):
    """Every defect of a finished canvas, in plain words."""
    out = _contrast_faults(cv)
    texts, pieces = cv.texts, cv.node_rects
    lines = [(i, s) for i, points in enumerate(cv.routes) for s in segments(points)]
    for rect, value, _cls, _role in texts:
        x, y = rect[0] + rect[2] / 2, rect[1] + rect[3] / 2
        for piece in pieces:
            inside = _holds(piece, x, y)
            if inside and _role == "piece" and not _within(rect, _inner(piece, 5)):
                out.append(f"'{value}' does not fit its box")
            elif not inside and overlaps(rect, piece):
                out.append(f"'{value}' runs over a box")
    for i, (rect, value, _cls, _role) in enumerate(texts):
        for other, second, _c, _r in texts[i + 1 :]:
            if overlaps(rect, other):
                out.append(f"'{value}' and '{second}' overlap")
        if not any(_holds(p, rect[0] + rect[2] / 2, rect[1] + rect[3] / 2) for p in pieces) and any(
            overlaps(rect, _box(s), 1) for _, s in lines
        ):
            out.append(f"a line runs through '{value}'")
        if any(overlaps(rect, shape) for *_, shape, cls in cv.fills if cls == "act"):
            out.append(f"'{value}' runs over a box")
    for i, piece in enumerate(pieces):
        if cv.look.grounded and cv.areas and not _backed(cv, piece):
            out.append("a box does not show against the page")
        if any(overlaps(piece, other) for other in pieces[i + 1 :]):
            out.append("two boxes overlap")
        if any(overlaps(_inner(piece, 2), _box(s)) for _, s in lines):
            out.append("a line runs through a box")
    for points in cv.ends:
        out += _hidden_head(cv, points)
    return list(dict.fromkeys(out))


def _within(rect, outer):
    return (
        rect[0] >= outer[0]
        and rect[1] >= outer[1]
        and rect[0] + rect[2] <= outer[0] + outer[2]
        and rect[1] + rect[3] <= outer[1] + outer[3]
    )


def _backed(cv, piece):
    """True when a white piece has a coloured area or its own rim behind it."""
    middle = (piece[0] + piece[2] / 2, piece[1] + piece[3] / 2)
    if any(_holds(area, *middle) for area in cv.areas):
        return True
    return any(
        _holds(shape, *middle) and shape[2] > piece[2] and "box" not in cls.split()
        for *_, shape, cls in cv.fills
    )


def _hidden_head(cv, points):
    """An arrowhead needs a straight run to sit on and nothing on top of it."""
    (ax, ay), (bx, by) = points[-2:]
    length = abs(ax - bx) + abs(ay - by)
    if length < HEAD:
        return ["an arrowhead has no room"]
    ux, uy = (bx - ax) / length, (by - ay) / length
    head = _box(((bx - ux * HEAD, by - uy * HEAD), (bx - ux, by - uy)))
    if any(overlaps(head, piece) for piece in cv.node_rects):
        return ["an arrowhead is hidden behind a box"]
    side = 1.5 * cv.look.spare
    wide = (head[0] - side, head[1] - side, head[2] + 2 * side, head[3] + 2 * side)
    if any(overlaps(wide, rect) for rect, *_ in cv.texts):
        return ["an arrowhead is hidden behind text"]
    return []
