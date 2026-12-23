"""Six looks that keep one box per piece: Ticket, Manifest, Draft, Ink, Sketch, Overprint.

Each shows the owner on the piece itself, has one mark for a refusal, and uses that mark for
nothing else. Shapes keep their meaning in every look: what asks, what starts, what stores.
"""

from __future__ import annotations

import math
import random
import re
import zlib

import draw_look
from draw_layout import hexagon, ids_text, measure, num
from draw_look import ROUND, Look, owner_name, tone
from draw_skin import mix, sheet, tokens

HAZARD = 18  # width of one stripe of a hazard band


def poly(points):
    return "M " + " L ".join(f"{num(x)} {num(y)}" for x, y in points) + " Z"


class Toned(Look):
    """A look whose pieces carry their owner's colour, so no rim and no canvas is needed."""

    rims = False
    grounded = False
    corner = 6
    swatch_corner = 3

    def swatch(self, cv, x, y, zone):
        t = "r" if zone == "refused" else zone[-1]
        cv.rect(x, y, 22, 14, f"own-{t}", self.swatch_corner, "under")

    def bar(self, cv, x, y, w, h, zone, extra=""):
        return cv.trect(x, y, w, h, f"own-{zone[-1]} {extra}".strip(), self.corner)

    def on_bar(self, zone):
        return f"on-{zone[-1]} "

    def cell(self, cv, x, y, w, h, rim=None):
        out = cv.trect(x, y, w, h, "box", self.corner)
        if rim == "refused":
            out += cv.trect(x + 1, y + 1, w - 2, h - 2, "ln-r bold-line", max(0, self.corner - 1))
        return out

    def line_class(self, src, dst):
        return "to-refused" if self.warns(dst) else ""

    def marker(self, name, src, dst):
        return f"{name}-refused" if name == "arrow" and self.warns(dst) else name

    def warns(self, dst):
        """True when the line into a refusal takes the refusal's colour."""
        return False


REFUSED_ARROW = (
    '<marker id="arrow-refused" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="6" '
    'markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 11 6 L 0 12 Z" class="own-r"/>'
    "</marker>"
)
BOLD_LINE = "\n.bold-line { fill: none; stroke-width: 2.5; }"


class Ruled(Toned):
    """A look whose areas are only outlined, so words that cross an outline are cleared."""

    label = "link clear"
    corner = 0
    swatch_corner = 0
    bend = 0

    def column(self, cv, x, y, w, h, zone):
        cv.areas.append((x, y, w, h))
        cv.rect(x, y, w, h, "paper", 0, "under")


CLEAR = (
    "\n.clear { paint-order: stroke; stroke: var(--sw-bg); stroke-width: 6px; "
    "stroke-linejoin: round; }"
)


class Filled(Toned):
    """A look whose pieces are filled with the owner's colour, words and all."""

    def ink(self, node, rim=None):
        return f"on-{tone(node, rim)} "

    def mark(self, shape, x, y, cls, node):
        disc = f'<circle cx="{num(x)}" cy="{num(y)}" r="10" class="paper"/>'
        return disc + super().mark(shape, x, y, cls, node)


# ---- Ticket --------------------------------------------------------------------------------


def symbol(t, shape, x, y, cls):
    """The sign on a ticket's stub: what the piece does, else who owns it."""

    def fill(d):
        return f'<path d="{d}" class="{cls}"/>'

    def box(dx, dy, w, h):
        return f"M {num(x + dx)} {num(y + dy)} h {w} v {h} h {-w} Z "

    if t == "r":
        s = 2.2
        arms = [(-7, -7 + s), (-7 + s, -7), (0, -s), (7 - s, -7), (7, -7 + s), (s, 0)]
        arms += [(7, 7 - s), (7 - s, 7), (0, s), (-7 + s, 7), (-7, 7 - s), (-s, 0)]
        return fill(poly([(x + a, y + b) for a, b in arms]))
    if shape == "decision":
        return fill(poly([(x, y - 11), (x + 10, y), (x, y + 11), (x - 10, y)]))
    if shape == "pill":
        return f'<circle cx="{num(x)}" cy="{num(y)}" r="7" class="{cls}"/>'
    if shape in ("store", "table") or t == "4":
        return fill(box(-9, -10, 18, 5) + box(-9, -2.5, 18, 5) + box(-9, 5, 18, 5))
    if t in "13":
        head = f'<circle cx="{num(x)}" cy="{num(y - 5)}" r="5" class="{cls}"/>'
        return head + fill(f"M {num(x - 9)} {num(y + 11)} a 9 9 0 0 1 18 0 Z")
    if t == "5":
        return fill(box(-9, -9, 11, 11) + box(4, 4, 5, 5))
    if t == "6":
        return fill(box(-9, -9, 7, 7) + box(2, -9, 7, 7) + box(-9, 2, 7, 7) + box(2, 2, 7, 7))
    return fill(box(-8, -8, 16, 16))


class Ticket(Toned):
    """White cards with a coloured stub; the stub's sign says what kind of step it is."""

    name = "ticket"
    stub = 34
    bend = 10

    def sides(self, shape, node=None):
        return self.stub + 13, 12

    def centred(self, shape):
        return True

    def warns(self, dst):
        return dst in draw_look.scene().refused

    def markers(self):
        return REFUSED_ARROW

    def piece(self, cv, shape, x, y, w, h, focal=False, rim=None, node=None, lines=()):
        t, r, s, n = tone(node, rim), 6, self.stub, 5
        cv.grow(x, y, x + w, y + h)
        cv._filled("nodes", (x, y, w, h), "box")
        cv._filled("nodes", (x, y, s, h), f"own-{t}")

        def at(px, py):
            return f"{num(px)} {num(py)}"

        left = f"a {n} {n} 0 0 1 {-n} {n}"  # half of the notch that tears the stub off
        stub = (
            f"M {at(x + r, y)} H {num(x + s - n)} a {n} {n} 0 0 0 {n} {n} V {num(y + h - n)} "
            f"{left.replace('0 0 1', '0 0 0')} H {num(x + r)} q {-r} 0 {-r} {-r} "
            f"V {num(y + r)} q 0 {-r} {r} {-r} Z"
        )
        card = (
            f"M {at(x + s, y + n)} a {n} {n} 0 0 0 {n} {-n} H {num(x + w - r)} q {r} 0 {r} {r} "
            f"V {num(y + h - r)} q 0 {r} {-r} {r} H {num(x + s + n)} a {n} {n} 0 0 0 {-n} {-n} Z"
        )
        box = "box focal" if focal else "box"
        return f'<path d="{card}" class="{box}"/><path d="{stub}" class="own-{t}"/>' + symbol(
            t, shape, x + s / 2, y + h / 2, f"on-{t}"
        )

    def area(self, cv, x, y, w, h, zone, title="", anchor="start", radius=18):
        super().area(cv, x, y, w, h, zone, title, anchor, min(radius, 8))

    def css(self):
        light = tokens(
            "#e9edf0",
            "#1b242c",
            "#465360",
            ("#ffb000", "#0f6fb0", "#3a7d2c", "#5b4a9c", "#0b7a75", "#a3416f", "#c42c45"),
        )
        dark = tokens(
            "#0f151a",
            "#eef3f6",
            "#aab7c1",
            ("#ffc13d", "#69b8ef", "#93d47f", "#b9a8f5", "#5fd0c5", "#f09cc3", "#ff8597"),
        )
        return sheet(
            light,
            dark,
            BOLD_LINE + "\n.no-ground .box { stroke: none; }\n.no-ground .box.focal { stroke: "
            "var(--sw-line); stroke-width: 2.5; }\n.edge.to-refused { stroke: var(--own-r); }",
        )


# ---- Manifest ------------------------------------------------------------------------------


class Manifest(Ruled):
    """Ruled cells like a working label: every box prints its IDs and its owner in words."""

    name = "manifest"
    mono = True
    key = False
    ids_in_body = False

    def sides(self, shape, node=None):
        return 12, 34 if shape == "decision" else 12

    def centred(self, shape):
        return False

    def _word(self, node):
        """What the coloured cell says: the owner, or Refused where a path ends."""
        refused = node and node["id"] in draw_look.scene().refused
        if refused and draw_look.scene().kind not in ("kanban", "architecture-delta"):
            return "Refused"
        return owner_name(node)

    def _cells(self, node, width):
        """(IDs as lines, owner word, owner cell width, stacked) of the bottom row."""
        from draw_graphs import ids_lines

        word = self._word(node)
        own = measure(word, 11) + 20 if word else 0
        ids = ids_text(node) if node else ""
        if own and ids and measure(ids, 11) + own + 20 > width:
            lines = ids_lines(node, width - own - 20)
            if max(measure(line, 11) for line in lines) + own + 20 > width:
                return ids_lines(node, width - 20), word, own, True
            return lines, word, own, False
        return (ids_lines(node, width - 20) if ids else []), word, own, False

    def need(self, node):
        word, ids = self._word(node), ids_text(node).split(" · ")
        return max(measure(word, 11) + 24, max(measure(i, 11) for i in ids) + 24)

    def foot(self, node, width):
        ids, word, _own, stacked = self._cells(node, width)
        if not ids and not word:
            return 0
        return 11 + 14 * max(1, len(ids)) + (25 if stacked else 0)

    def piece(self, cv, shape, x, y, w, h, focal=False, rim=None, node=None, lines=()):
        t = tone(node, rim)
        out = cv.trect(x, y, w, h, "box")
        ids, word, own, stacked = self._cells(node, w) if node else ([], "", 0, False)
        foot = self.foot(node, w) if node else 0
        rules = ""
        if foot:
            top = y + h - foot
            rules += f"M {num(x)} {num(top)} H {num(x + w)} "
            for k, line in enumerate(ids):
                out += cv.ttext(x + 10, top + 17 + 14 * k, line, "ids", size=11)
            if word:
                left = x if stacked else x + w - own
                cy, tall = (y + h - 25, 25) if stacked else (top, foot)
                out += cv.trect(left, cy, x + w - left, tall, f"own-{t}")
                out += cv.ttext(left + 10, cy + tall / 2 + 4, word, f"on-{t} ids", size=11)
                rules += f"M {num(left)} {num(cy)} V {num(y + h)} "
                rules += f"M {num(x)} {num(cy)} H {num(x + w)} " if stacked else ""
        if t == "r":
            ends = range(int((min(w, 120) - 8) // HAZARD))
            band = "".join(
                f"M {num(x + w - 20 - k * HAZARD)} {num(y + 9)} l 9 -9 h 9 l -9 9 Z " for k in ends
            )
            out += f'<path d="{band}" class="own-r"/>'
        if shape == "decision":
            rules += f"M {num(x + w - 26)} {num(y)} V {num(y + 26)} H {num(x + w)} "
            out += cv.ttext(x + w - 13, y + 18, "?", "value", "middle", bold=True)
        if shape == "pill":
            rules += f"M {num(x + 5)} {num(y)} V {num(y + h)} "
        out += f'<path d="{rules}" class="cell-line"/>' if rules else ""
        if shape == "store":
            out += f'<path d="M {num(x)} {num(y + 5)} H {num(x + w)}" class="cell-line thick"/>'
        return out + cv.trect(x, y, w, h, "cell-line" + (" thick" if focal else ""))

    def cell(self, cv, x, y, w, h, rim=None):
        out = cv.trect(x, y, w, h, "box")
        if rim == "refused":
            out += f'<path d="M {num(x + w)} {num(y)} v 14 l -14 -14 Z" class="own-r"/>'
        return out + cv.trect(x, y, w, h, "cell-line")

    def area(self, cv, x, y, w, h, zone, title="", anchor="start", radius=18):
        cv.rect(x, y, w, h, "paper", 0, "under")
        cv.rect(x, y, w, h, "cell-line fine", 0, "under")
        if title:
            tx = x + 14 if anchor == "start" else x + w - 14
            cv.text(tx, y + 22, title, "micro", anchor, 13, layer="under", role="title")

    def bar(self, cv, x, y, w, h, zone, extra=""):
        out = cv.trect(x, y, w, h, f"own-{zone[-1]} {extra}".strip())
        return out + cv.trect(x, y, w, h, "cell-line")

    def css(self):
        light = tokens(
            "#ffffff",
            "#111111",
            "#4a4a4a",
            ("#ffb92e", "#5cb8ff", "#6bd276", "#cdb0ff", "#4fd1c5", "#ffa3d1", "#ff7a6e"),
            surface="#ffffff",
        )
        dark = tokens(
            "#101010",
            "#f5f5f5",
            "#bdbdbd",
            ("#ffb92e", "#5cb8ff", "#6bd276", "#cdb0ff", "#4fd1c5", "#ffa3d1", "#ff7a6e"),
            surface="#1a1a1a",
        )
        font = (
            '\n:root { --sw-font: ui-monospace, "Cascadia Mono", Menlo, Consolas, '
            '"DejaVu Sans Mono", "Liberation Mono", monospace; }'
        )
        return sheet(
            light,
            dark,
            font
            + CLEAR
            + BOLD_LINE
            + "\n.cell-line { fill: none; stroke: var(--sw-line); stroke-width: 2; }"
            + "\n.cell-line.fine { stroke-width: 1; }\n.cell-line.thick { stroke-width: 4; }"
            + "\n.no-ground .box { stroke: none; }",
        )


# ---- Draft ---------------------------------------------------------------------------------


class Draft(Ruled):
    """Thin technical lines; the owner is written like a dimension inside the top of a piece."""

    name = "draft"

    def sides(self, shape, node=None):
        left, right = super().sides(shape, node)
        refused = node and node["id"] in draw_look.scene().refused
        return left, right + (30 if refused else 0)

    def crown(self, node):
        return 16 if owner_name(node) else 0

    def need(self, node):
        name = owner_name(node)
        return measure(name, 11) + 84 if name else 0

    def warns(self, dst):
        return dst in draw_look.scene().refused

    def markers(self):
        thin = REFUSED_ARROW.replace('markerWidth="6"', 'markerWidth="9"')
        return thin.replace('markerHeight="6"', 'markerHeight="7"')

    def piece(self, cv, shape, x, y, w, h, focal=False, rim=None, node=None, lines=()):
        t = tone(node, rim)
        cls = "box thin" + (" focal" if focal else "")
        if shape == "store":
            out = cv.trect(x, y, w, h, cls)
            low, high = num(y + 5), num(y + h - 5)
            ends = f"M {num(x)} {low} H {num(x + w)} M {num(x)} {high} H {num(x + w)}"
            out += f'<path d="{ends}" class="fine-line"/>'
        elif shape == "decision":
            out = cv.tpoly(hexagon(x, y, w, h), cls)
        else:
            out = cv.trect(x, y, w, h, cls, h / 2 if shape == "pill" else 0)
        name = owner_name(node)
        if name:
            inset = min(24, h / 3) if shape in ROUND else 12
            a, b, m = x + inset, x + w - inset, y + (18 if shape == "store" else 13)
            half = measure(name, 11) / 2 + 6
            mid = (a + b) / 2
            dim = f"M {num(a)} {num(m - 4)} V {num(m + 4)} M {num(b)} {num(m - 4)} V {num(m + 4)} "
            dim += (
                f"M {num(a)} {num(m)} H {num(mid - half)} M {num(mid + half)} {num(m)} H {num(b)}"
            )
            out += f'<path d="{dim}" class="ln-{t} dim"/>'
            out += cv.ttext(mid, m + 4, name, f"own-{t} ids", "middle", 11)
        if t == "r":
            v = x + w - 32
            end = f"M {num(v)} {num(y)} V {num(y + h)} M {num(v)} {num(y)} L {num(x + w)} "
            end += f"{num(y + h)} M {num(x + w)} {num(y)} L {num(v)} {num(y + h)}"
            out += f'<path d="{end}" class="ln-r dim"/>' + cv.trect(x, y, w, h, "ln-r dim")
        return out

    def cell(self, cv, x, y, w, h, rim=None):
        out = cv.trect(x, y, w, h, "box thin")
        return out + (cv.trect(x, y, w, h, "ln-r dim") if rim == "refused" else "")

    def area(self, cv, x, y, w, h, zone, title="", anchor="start", radius=18):
        cv.rect(x, y, w, h, "paper", 0, "under")
        cv.rect(x, y, w, h, "fence", 0, "under")
        if title:
            tx = x + 14 if anchor == "start" else x + w - 14
            cv.text(tx, y + 23, title, "micro", anchor, 13, layer="under", role="title")

    def bar(self, cv, x, y, w, h, zone, extra=""):
        t = zone[-1]
        ends = f"M {num(x)} {num(y)} V {num(y + h)} M {num(x + w)} {num(y)} V {num(y + h)}"
        out = cv.trect(x, y, w, h, f"zone-{t} {extra}".strip())
        out += cv.trect(x, y, w, h, f"ln-{t} dim")
        return out + f'<path d="{ends}" class="ln-{t} bold-line"/>'

    def on_bar(self, zone):
        return ""

    def css(self):
        light = tokens(
            "#ffffff",
            "#1b2a33",
            "#4c5c67",
            ("#b93c0a", "#0b6e99", "#3a721b", "#6b5b95", "#00706a", "#9c3570", "#b4232f"),
            surface="#ffffff",
        )
        dark = tokens(
            "#10202b",
            "#eaf3f8",
            "#a9bdc9",
            ("#ffa066", "#6cc9f0", "#a5d67a", "#c5b8ea", "#6fd3c8", "#f3a3cf", "#ff8f96"),
            surface="#10202b",
        )
        return sheet(
            light,
            dark,
            CLEAR
            + BOLD_LINE
            + "\n.box.thin { stroke: var(--sw-line); stroke-width: 1; }"
            + "\n.box.thin.focal { stroke-width: 2.5; }"
            + "\n.dim { fill: none; stroke-width: 1.25; }"
            + "\n.fine-line { fill: none; stroke: var(--sw-line); stroke-width: 1; }"
            + "\n.fence { fill: none; stroke: var(--sw-muted); stroke-width: 1; "
            + "stroke-dasharray: 14 4 2 4; }"
            + "\n.edge { stroke-width: 1.25; stroke-linecap: butt; }"
            + "\n.edge.to-refused { stroke: var(--own-r); }",
        )


# ---- Ink -----------------------------------------------------------------------------------

INK = "#1f45e0"
PAPER, NIGHT = "#ffffff", "#080b14"
# How much ink each owner carries; stored data also has a double top line.
FILLS = (0.0, 0.14, 1.0, 0.14, 0.32, 0.48)


def lifted(ink, ground, least=6.5):
    """The same ink, made paler until it stands out on a dark ground."""
    from draw_check import contrast

    pale = ink
    for step in range(1, 20):
        if contrast(pale, ground) >= least:
            break
        pale = mix("#ffffff", ink, step / 20)
    return pale


def ink_problem(ink):
    """Why a colour cannot be the one ink of a drawing, else None."""
    from draw_check import MIN_CONTRAST, contrast

    if not isinstance(ink, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", ink):
        return "ink must be a colour such as #1f45e0"
    found = contrast(ink, mix(ink, PAPER, 0.035))
    if found < MIN_CONTRAST:
        return (
            f"ink {ink} is too pale for words and lines on white "
            f"(contrast {found:.1f}, needs {MIN_CONTRAST})"
        )
    return None


class Ink(Filled):
    """One ink: owners differ by how much of it they carry, a refusal is only dotted."""

    name = "ink"
    bend = 6
    corner = 4

    def piece(self, cv, shape, x, y, w, h, focal=False, rim=None, node=None, lines=()):
        t = tone(node, rim)
        cls = f"own-{t} " + ("dotted" if t == "r" else "inked") + (" heavy" if focal else "")
        if shape == "decision":
            return cv.tpoly(hexagon(x, y, w, h), cls)
        out = cv.trect(x, y, w, h, cls, h / 2 if shape == "pill" else 4)
        if shape in ("store", "table") or t == "4":
            top = f"M {num(x)} {num(y + 5)} H {num(x + w)} M {num(x)} {num(y + 9)} H {num(x + w)}"
            out += f'<path d="{top}" class="inked thin"/>'
        return out

    def cell(self, cv, x, y, w, h, rim=None):
        return cv.trect(x, y, w, h, "own-r dotted" if rim == "refused" else "box inked thin", 4)

    def swatch(self, cv, x, y, zone):
        t = "r" if zone == "refused" else zone[-1]
        cv.rect(x, y, 22, 14, f"own-{t} " + ("dotted" if t == "r" else "inked thin"), 3, "under")
        if t == "4":
            cv.line(x, y + 4, x + 22, y + 4, "inked thin")

    def bar(self, cv, x, y, w, h, zone, extra=""):
        return cv.trect(x, y, w, h, f"own-{zone[-1]} inked {extra}".strip(), 4)

    def area(self, cv, x, y, w, h, zone, title="", anchor="start", radius=18):
        super().area(cv, x, y, w, h, "wash", title, anchor, min(radius, 6))

    def css(self):
        def theme(ink, paper, words, soft):
            own = [mix(ink, paper, part) for part in FILLS] + [paper]
            wash = mix(ink, paper, 0.06)
            shade = {f"series_{k + 1}": mix(ink, words, p) for k, p in enumerate((1, 0.55, 0.1))}
            return tokens(
                paper,
                words,
                soft,
                own,
                tint=0.5,
                canvas=wash,
                line=ink,
                wash=wash,
                one_ink=ink,
                sw_focal=ink,
                sw_link=ink,
                sw_focus=ink,
                sw_fail=words,
                sw_ok=ink,
                sw_warn=words,
                **shade,
            )

        ink = self.own_ink or INK
        paper, night = mix(ink, PAPER, 0.035), mix(ink, NIGHT, 0.16)
        light = theme(ink, paper, mix(ink, "#0a0f1e", 0.4), mix(ink, "#333a4a", 0.35))
        pale = lifted(ink, night)
        dark = theme(pale, night, mix(pale, "#ffffff", 0.18), mix(pale, "#e6e9f2", 0.45))
        return sheet(
            light,
            dark,
            "\n.wash { fill: var(--wash); }"
            "\n.inked { stroke: var(--one-ink); stroke-width: 2; }"
            "\n.inked.thin { stroke-width: 1.5; }"
            "\n.dotted { stroke: var(--one-ink); stroke-width: 2; stroke-dasharray: 0.1 5; "
            "stroke-linecap: round; }\n.heavy { stroke-width: 4; }",
        )


# ---- Sketch --------------------------------------------------------------------------------


class Sketch(Ruled):
    """Pen lines that miss their corners a little, and a marker stroke behind each name."""

    name = "sketch"

    def __init__(self):
        self._pen = random.Random(3)

    def _seed(self, *numbers):
        """The hand is steady: the same place gets the same strokes in every run."""
        self._pen.seed(zlib.crc32(",".join(num(n) for n in numbers).encode()))

    def _stroke(self, points, slack=1.5, close=False):
        def off():
            return self._pen.uniform(-slack, slack)

        at = [(x + off(), y + off()) for x, y in points]
        out = f"M {num(at[0][0])} {num(at[0][1])}"
        for (ax, ay), (bx, by) in zip(at, at[1:] + (at[:1] if close else []), strict=False):
            mx, my = (ax + bx) / 2 + off(), (ay + by) / 2 + off()
            out += f" Q {num(mx)} {num(my)} {num(bx)} {num(by)}"
        return out

    def sides(self, shape, node=None):
        left, right = super().sides(shape, node)
        refused = node and node["id"] in draw_look.scene().refused
        return left + 3, right + (30 if refused else 3)

    def piece(self, cv, shape, x, y, w, h, focal=False, rim=None, node=None, lines=()):
        t = tone(node, rim)
        self._seed(x, y, w, h)
        cv.grow(x - 3, y - 3, x + w + 3, y + h + 3)
        cv._filled("nodes", (x, y, w, h), "box")
        corners = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        if shape == "decision":
            corners = hexagon(x, y, w, h)
        if shape == "pill":
            r = h / 2
            cap = [(math.cos(a / 8 * math.pi) * r, math.sin(a / 8 * math.pi) * r) for a in range(9)]
            corners = [(x + w - r + s, y + r - c) for c, s in cap]
            corners += [(x + r - s, y + r + c) for c, s in cap]
        slack = 0.5 if shape == "pill" else 1.6
        out = f'<path d="{poly(corners)}" class="box bare"/>'
        for tx, ty, size, text in lines:
            if size != 15:
                continue
            wide, level = measure(text, 15, bold=True), ty - 5
            ends = [(tx - 5, level + 1), (tx + wide + 5, level - 1)]
            out += f'<path d="{self._stroke(ends, 1)}" class="ln-{t} marker-pen"/>'
            cv._filled("nodes", (tx - 5, level - 9, wide + 10, 18), f"own-{t}")
        pen = "pen heavy" if focal else "pen"
        for _ in range(2):
            out += f'<path d="{self._stroke(corners, slack, True)}" class="{pen}"/>'
        if shape == "store":
            low = [y + h - 5, y + h - 9]
            twice = " ".join(self._stroke([(x + 2, k), (x + w - 2, k)], 1) for k in low)
            out += f'<path d="{twice}" class="pen"/>'
        if t == "r":
            a, b = x + w - 32, y + 10
            strokes = [[(a, b), (a + 18, b + 19)], [(a + 19, b), (a, b + 19)]]
            strokes += [[(a + 2, b - 1), (a + 20, b + 17)]]
            cross = " ".join(self._stroke(s, 1.2) for s in strokes)
            out += f'<path d="{cross}" class="pen heavy"/>'
        return out

    def cell(self, cv, x, y, w, h, rim=None):
        self._seed(x, y, w, h)
        cv._filled("nodes", (x, y, w, h), "box")
        cv.grow(x, y, x + w, y + h)
        around = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        out = f'<path d="{poly(around)}" class="box bare"/>'
        out += f'<path d="{self._stroke(around, 1.4, True)}" class="pen"/>'
        if rim == "refused":
            strike = self._stroke([(x + w - 26, y + h - 7), (x + w - 9, y + 7)], 1)
            out += f'<path d="{strike}" class="pen heavy"/>'
        return out

    def area(self, cv, x, y, w, h, zone, title="", anchor="start", radius=18):
        self._seed(x, y, w, h)
        cv.rect(x, y, w, h, "paper", 0, "under")
        around = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        cv.path(self._stroke(around, 2.2, True), "pencil", "under", box=(x, y, w, h))
        if title:
            tx = x + 16 if anchor == "start" else x + w - 16
            cv.text(tx, y + 25, title, "micro", anchor, 13, layer="under", role="title")

    def bar(self, cv, x, y, w, h, zone, extra=""):
        self._seed(x, y, w, h)
        around = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        out = cv.trect(x, y, w, h, f"own-{zone[-1]} {extra}".strip())
        return out + f'<path d="{self._stroke(around, 1.4, True)}" class="pen"/>'

    def line(self, points, rounded):
        self._seed(*points[0], *points[-1])
        parts = [f"M {num(points[0][0])} {num(points[0][1])}"]
        for (ax, ay), (bx, by) in zip(points, points[1:], strict=False):
            bow = self._pen.uniform(-1.6, 1.6)
            level = abs(ay - by) < 0.01
            mx, my = (ax + bx) / 2 + (0 if level else bow), (ay + by) / 2 + (bow if level else 0)
            parts.append(f"Q {num(mx)} {num(my)} {num(bx)} {num(by)}")
        return " ".join(parts)

    def marker(self, name, src, dst):
        return "open" if name == "arrow" else name

    def css(self):
        light = tokens(
            "#ffffff",
            "#22252b",
            "#454b55",
            ("#ffd36b", "#a9d6ff", "#b6e8a8", "#dccbff", "#a5e6dc", "#ffc4e1", "#ffb9b9"),
            surface="#ffffff",
        )
        dark = tokens(
            "#1f2a26",
            "#f6f4ea",
            "#d3d6c8",
            ("#80520c", "#1f5d86", "#3a6b2c", "#5b4785", "#14655c", "#7a3a60", "#8a3038"),
            surface="#1f2a26",
        )
        return sheet(
            light,
            dark,
            CLEAR + "\n.pen { fill: none; stroke: var(--sw-line); stroke-width: 1.5; "
            "stroke-linecap: round; stroke-linejoin: round; }\n.pen.heavy { stroke-width: 2.75; }"
            "\n.pencil { fill: none; stroke: var(--sw-muted); stroke-width: 1.25; "
            "stroke-dasharray: 9 7; }\n.marker-pen { fill: none; stroke-width: 18; }"
            "\n.edge { stroke-width: 1.75; }\n.no-ground .box.bare { stroke: none; }",
        )


# ---- Overprint -----------------------------------------------------------------------------

INKS = {"y": "#ffdc4a", "p": "#ff8296", "b": "#66b8ff"}
# Which inks print each owner. Two inks slip apart, so both show at the edge of the piece.
PRINTS = {"1": "yp", "2": "b", "3": "yb", "4": "pb", "5": "y", "6": "ypb", "r": "p"}


def overlay(inks):
    """The colour of inks printed over each other."""
    out = [255.0, 255.0, 255.0]
    for ink in inks:
        out = [v * int(INKS[ink][i : i + 2], 16) / 255 for v, i in zip(out, (1, 3, 5), strict=True)]
    return "#" + "".join(f"{round(v):02x}" for v in out)


class Overprint(Filled):
    """Three inks, printed slightly out of line: two of them make each further owner colour."""

    name = "overprint"
    stroke = 2.5
    spare = 3
    corner = 0
    swatch_corner = 0
    bend = 0

    def sides(self, shape, node=None):
        left, right = super().sides(shape, node)
        refused = node and node["id"] in draw_look.scene().refused
        return left + 2, right + (28 if refused else 2)

    def piece(self, cv, shape, x, y, w, h, focal=False, rim=None, node=None, lines=()):
        t = tone(node, rim)

        def print_(dx, dy, dw, dh, cls):
            a, b, c, d = x + dx, y + dy, w + dw, h + dh
            if shape == "decision":
                return cv.tpoly(hexagon(a, b, c, d), cls)
            return cv.trect(a, b, c, d, cls, d / 2 if shape == "pill" else 0)

        inks = PRINTS[t]
        out = ""
        if len(inks) > 1:
            out += print_(-3, -3, 0, 0, f"ink-{inks[0]}") + print_(3, 3, 0, 0, f"ink-{inks[-1]}")
            out += print_(0, 0, 0, 0, f"own-{t}")
        else:
            out += print_(0, 0, 0, 0, f"own-{t}")
        if shape == "store":
            out += f'<path d="M {num(x - 4)} {num(y + 8)} H {num(x + w + 4)}" class="cut"/>'
        if t == "r":
            a, b = x + w - 31, y + 12
            cross = f"M {num(a)} {num(b)} l 18 18 m 0 -18 l -18 18"
            out += f'<path d="{cross}" class="cut wide"/>'
        if focal:
            out += print_(-7, -7, 14, 14, "outline")
        return out

    def cell(self, cv, x, y, w, h, rim=None):
        out = cv.trect(x, y, w, h, "box")
        if rim == "refused":
            out += f'<path d="M {num(x + w)} {num(y)} v 16 l -16 -16 Z" class="own-r"/>'
        return out

    def area(self, cv, x, y, w, h, zone, title="", anchor="start", radius=18):
        super().area(cv, x, y, w, h, zone, title, anchor, 0)

    def css(self):
        own = [overlay(PRINTS[t]) for t in "123456r"]
        inks = {f"ink_{k}": v for k, v in INKS.items()}
        light = tokens("#fbfaf6", "#1b2350", "#3f4670", own, tint=0.2, **inks)
        dark = tokens("#171a2b", "#f6f3ff", "#c1c3de", own, tint=0.2, **inks)
        return sheet(
            light,
            dark,
            "".join(f"\n.ink-{k} {{ fill: var(--ink-{k}); }}" for k in INKS)
            + BOLD_LINE
            + "\n.cut { fill: none; stroke: var(--sw-bg); stroke-width: 3.5; }"
            + "\n.cut.wide { stroke-width: 6; }\n.edge { stroke-width: 2.5; stroke-linecap: butt; "
            + "stroke-linejoin: miter; }\n.no-ground .box { stroke: none; }",
        )


LOOKS = {look.name: look for look in (Ticket, Manifest, Draft, Ink, Sketch, Overprint)}
