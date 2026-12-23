"""Three looks with a layout of their own: Rail, Objects and Bento.

Rail and Objects have no boxes in drawings with connectors: a stop or a picture stands in the
line and its words stand beside it. Bento fills one board with tiles, and a tile can show a
small picture of a number its feature states. On boards, tables and calendars all three keep
the same marks inside their pieces.
"""

from __future__ import annotations

import math

import draw_look
import draw_things
from draw_layout import num
from draw_look import tone
from draw_look_boxes import BOLD_LINE, Filled, Toned
from draw_skin import TONES, sheet, tokens


def disc(x, y, r, cls):
    return f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" class="{cls}"/>'


def cross(x, y, s, cls):
    d = f"M {num(x - s)} {num(y - s)} l {2 * s} {2 * s} m 0 {-2 * s} l {-2 * s} {2 * s}"
    return f'<path d="{d}" class="{cls}"/>'


# ---- Rail ----------------------------------------------------------------------------------


class Rail(Toned):
    """Lines carry the colour of whoever sends them; stops stand in the line, words beside."""

    name = "rail"
    open = True
    hub = 13
    round = True
    bend = 22
    stroke = 8
    spare = 3
    tip = 11
    corner = 8

    def line_class(self, src, dst):
        return f"ln-{self._tone(src, dst)} track"

    def marker(self, name, src, dst):
        return f"rail-{self._tone(src, dst)}"

    def _tone(self, src, dst):
        """A line into a refusal is red; any other has the colour of whoever it leaves."""
        scene = draw_look.scene()
        zone = scene.owner.get(src, scene.owner.get(dst, ("",)))[0]
        return "r" if dst in scene.refused else zone[-1:] or draw_look.PLAIN

    def markers(self):
        return "".join(
            f'<marker id="rail-{t}" viewBox="0 0 14 18" refX="3" refY="9" markerWidth="14" '
            'markerHeight="18" markerUnits="userSpaceOnUse" orient="auto-start-reverse">'
            f'<path d="M 0 0 L 14 9 L 0 18 Z" class="own-{t}"/></marker>'
            for t in TONES
        )

    def hub_mark(self, cv, node, shape, x, y):
        t = tone(node)
        out = disc(x, y, 18, "outline") if node.get("focal") is True else ""
        if t == "r":
            return out + disc(x, y, 13, "own-r") + cross(x, y, 5, "stop-cut")
        if shape == "decision":
            return out + disc(x, y, 11, "stop change")
        if shape == "pill":
            return out + disc(x, y, 11, f"own-{t}")
        if shape == "store":
            return out + cv.trect(x - 10, y - 10, 20, 20, f"stop ln-{t}", 3)
        return out + disc(x, y, 10, f"stop ln-{t}")

    def sides(self, shape, node=None):
        return 40, 12

    def centred(self, shape):
        return True

    def piece(self, cv, shape, x, y, w, h, focal=False, rim=None, node=None, lines=()):
        t = tone(node, rim)
        out = cv.trect(x, y, w, h, "box" + (" focal" if focal else ""), 8)
        level = lines[0][1] - 5 if shape == "table" and lines else y + h / 2
        if t == "r":
            return out + disc(x + 20, level, 11, "own-r") + cross(x + 20, level, 4, "stop-cut")
        return out + disc(x + 20, level, 8, f"stop ln-{t}")

    def bar(self, cv, x, y, w, h, zone, extra=""):
        t, m = zone[-1], y + h - 7
        out = cv.trect(x, y, w, h, f"{zone} {extra}".strip(), 8)
        out += cv.trect(x, m - 4, w, 8, f"own-{t}", 4)
        return out

    def on_bar(self, zone):
        return ""

    def lifeline(self, zone):
        return f"lifeline ln-{zone[-1]} life-track"

    def area(self, cv, x, y, w, h, zone, title="", anchor="start", radius=18):
        super().area(cv, x, y, w, h, zone, title, anchor, min(radius, 10))

    def css(self):
        light = tokens(
            "#ffffff",
            "#1a1f26",
            "#4b5561",
            ("#ef7d00", "#1f5fd6", "#2e9246", "#7a4bb5", "#00868a", "#c2417f", "#d2264f"),
            tint=0.11,
        )
        dark = tokens(
            "#12161c",
            "#f1f4f8",
            "#aeb8c4",
            ("#ff9b2e", "#6fa3ff", "#5fcf7c", "#bd93f5", "#4fd0d0", "#f38bbd", "#ff6f8e"),
            tint=0.14,
        )
        return (
            sheet(
                light,
                dark,
                BOLD_LINE
                + "\n.edge.track { stroke-width: 8; }"
                + "\n.edge.track.dashed { stroke-dasharray: 1 13; }"
                + "\n.stop { fill: var(--sw-bg); stroke-width: 5; }"
                + "\n.stop.change { stroke: var(--sw-line); }"
                + "\n.stop-cut { fill: none; stroke: var(--sw-bg); stroke-width: 3; }"
                + "\n.lifeline.life-track { stroke-width: 5; stroke-opacity: 1; "
                + "stroke-dasharray: none; }"
                + "\n.no-ground .box { stroke: var(--sw-hair); stroke-width: 1.25; }"
                + "\n.no-ground .box.focal { stroke: var(--sw-line); stroke-width: 2.5; }",
            )
            + tone_strokes()
        )


def tone_strokes():
    """Owner strokes again, after the rules of plain lines, so that they win."""
    return "".join(
        f"\n.edge.ln-{t}, .lifeline.ln-{t}, .stop.ln-{t} {{ stroke: var(--own-{t}); }}"
        for t in TONES
    )


# ---- Objects -------------------------------------------------------------------------------


class Objects(Toned):
    """A picture of the thing itself, then its name; no boxes in drawings with connectors."""

    name = "objects"
    open = True
    hub = 31
    bend = 8
    corner = 10

    def thing(self, node, shape, t):
        return draw_things.pick(node, shape, t == "r", draw_look.scene().kind)

    def hub_mark(self, cv, node, shape, x, y):
        t = tone(node)
        out = disc(x, y, 38, "outline") if node.get("focal") is True else ""
        return out + draw_things.draw(self.thing(node, shape, t), x, y, t)

    def sides(self, shape, node=None):
        return 50, 12

    def centred(self, shape):
        return True

    def piece(self, cv, shape, x, y, w, h, focal=False, rim=None, node=None, lines=()):
        t = tone(node, rim)
        out = cv.trect(x, y, w, h, "box" + (" focal" if focal else ""), 10)
        thing = self.thing(node, shape, t) if node else "sheet"
        if shape == "table" and lines:
            return out + draw_things.draw(thing, x + 27, lines[0][1] - 1, t, 0.5)
        return out + draw_things.draw(thing, x + 27, y + h / 2, t, 0.56)

    def area(self, cv, x, y, w, h, zone, title="", anchor="start", radius=18):
        super().area(cv, x, y, w, h, zone, title, anchor, min(radius, 14))

    def css(self):
        light = tokens(
            "#ffffff",
            "#1a2230",
            "#4c5767",
            ("#e8791a", "#1f69e0", "#1c7f4d", "#7a55dc", "#0d8a8f", "#c94488", "#dc3b40"),
            tint=0.12,
        )
        dark = tokens(
            "#10151d",
            "#f0f4fa",
            "#aeb9c8",
            ("#ffab5c", "#6aa8ff", "#52c987", "#aa8ff5", "#54cfd2", "#f190be", "#ff7a7e"),
            tint=0.14,
        )
        soft = "".join(f"\n.soft-{t} {{ fill: var(--own-{t}); fill-opacity: .24; }}" for t in TONES)
        return sheet(
            light,
            dark,
            BOLD_LINE
            + soft
            + "\n.thing-edge { stroke-width: 3.5; stroke-linejoin: round; }"
            + "\n.thing-line { fill: none; stroke-width: 4; stroke-linecap: round; "
            + "stroke-linejoin: round; }"
            + "\n.thing-cut { fill: none; stroke: var(--sw-bg); stroke-width: 4; }"
            + "\n.thing-cut.wide { stroke-width: 15; }"
            + "\n.thing-strike { fill: none; stroke-width: 7; stroke-linecap: round; }"
            + "\n.no-ground .box { stroke: var(--sw-hair); stroke-width: 1.25; }"
            + "\n.no-ground .box.focal { stroke: var(--sw-line); stroke-width: 2.5; }",
        )


# ---- Bento ---------------------------------------------------------------------------------

FACT = 50  # height of the small picture of a stated number


def ring(x, y, r, part, t):
    """How much of a whole: a full circle in the background, the share on top."""
    out = disc(x, y, r, f"ring faint ln-{t}")
    if part >= 1:
        return out + disc(x, y, r, f"ring ln-{t}")
    a = 2 * math.pi * part - math.pi / 2
    to = f"{num(x + r * math.cos(a))} {num(y + r * math.sin(a))}"
    arc = f"M {num(x)} {num(y - r)} A {r} {r} 0 {int(part > 0.5)} 1 {to}"
    return out + (f'<path d="{arc}" class="ring ln-{t}"/>' if part > 0 else "")


def picture(cv, fact, x, y, w, t):
    """The stated number as a picture: a share, some of a few, or a stretch of a range."""
    if "share" in fact:
        return ring(x + 18, y + 24, 15, fact["share"] / 100, t)
    total, first, last = fact["of"], fact.get("from", 1), fact.get("to", fact.get("count"))
    slots = total + (1 if "from" in fact else 0)
    step = min(22 if slots > 6 else 30, w / slots)
    out = ""
    for k in range(slots):
        on = first <= (k if "from" in fact else k + 1) <= last
        cls = f"own-{t}-deep" if on else f"slot ln-{t}"
        out += cv.trect(x + k * step + 1, y + 8, step - 4, 22, cls, min(4, (step - 4) / 3))
    if "from" in fact:
        for k in {0, first, last, total}:
            out += cv.ttext(
                x + k * step + step / 2 - 1, y + 45, str(k), f"on-{t} ids", "middle", 11
            )
    return out


class Bento(Filled):
    """One board of packed tiles in quiet colours, with pictures of the numbers it states."""

    name = "bento"
    packs = True
    corner = 14
    swatch_corner = 5
    bend = 12

    def sides(self, shape, node=None):
        refused = node and node["id"] in draw_look.scene().refused
        return 18, 40 if refused or shape in ("store", "decision") else 22

    def centred(self, shape):
        return False

    def crown(self, node):
        return 17 * len(draw_look.scene().lead.get(node["id"], ()))

    def foot(self, node, width):
        return FACT if node.get("fact") else 0

    def need(self, node):
        fact = node.get("fact") or {}
        return 34 + 12 * (fact["of"] + 1) if "from" in fact else 0

    def piece(self, cv, shape, x, y, w, h, focal=False, rim=None, node=None, lines=()):
        t = tone(node, rim)
        out = cv.trect(x, y, w, h, f"own-{t}", 16)
        if focal:
            out += cv.trect(x, y, w, h, "outline", 16)
        if shape == "store":
            dots = "".join(f"M {num(x + w - 34)} {num(y + 14 + 6 * k)} h 18 " for k in range(3))
            out += f'<path d="{dots}" class="ln-{t}-deep tile-line"/>'
        if shape == "decision":
            out += cv.ttext(x + w - 18, y + 30, "?", f"on-{t} value", "middle", bold=True)
        if t == "r":
            out += cross(x + w - 26, y + 26, 8, "ln-r-deep tile-cross")
        for k, line in enumerate(draw_look.scene().lead.get(node["id"], ()) if node else ()):
            out += cv.ttext(x + 18, y + 26 + 17 * k, line, f"on-{t} small", size=13)
        if node and node.get("fact"):
            out += picture(cv, node["fact"], x + 18, y + h - FACT - 8, w - 34, t)
        return out

    def area(self, cv, x, y, w, h, zone, title="", anchor="start", radius=18):
        super().area(cv, x, y, w, h, zone, title, anchor, 24 if title else min(radius, 14))

    def swatch(self, cv, x, y, zone):
        t = "r" if zone == "refused" else zone[-1]
        cv.rect(x, y, 22, 14, f"own-{t}", 5, "under")

    def css(self):
        light = tokens(
            "#ffffff",
            "#16202a",
            "#495664",
            ("#ffd999", "#c3ddff", "#c0e9c6", "#dcd0ff", "#b5e8e3", "#ffcfe4", "#ffc9cb"),
            tint=0.3,
            canvas="#eef1f4",
        )
        dark = tokens(
            "#0f1317",
            "#f2f5f8",
            "#b5c0cb",
            ("#5a3f12", "#1a4570", "#1b5232", "#453678", "#144f4d", "#6b2f4f", "#692a31"),
            tint=0.3,
            canvas="#1c2228",
        )
        deep = ("#c46a00", "#1c6fd6", "#1b8a48", "#6d4bd0", "#0b7f7a", "#b93b7c", "#cf3040")
        pale = ("#ffb454", "#6db1ff", "#5fd489", "#b49bff", "#5fd3cb", "#f59ac6", "#ff8088")
        light.update({f"deep-{t}": c for t, c in zip(TONES, deep, strict=True)})
        dark.update({f"deep-{t}": c for t, c in zip(TONES, pale, strict=True)})
        marks = "".join(
            f"\n.own-{t}-deep {{ fill: var(--deep-{t}); }}"
            f"\n.ln-{t}-deep, .ring.ln-{t}, .slot.ln-{t} {{ stroke: var(--deep-{t}); }}"
            for t in TONES
        )
        return sheet(
            light,
            dark,
            BOLD_LINE
            + marks
            + "\n.ring { fill: none; stroke-width: 8; }\n.ring.faint { stroke-opacity: .25; }"
            + "\n.slot { fill: none; stroke-width: 1.5; stroke-opacity: .6; }"
            + "\n.tile-line { fill: none; stroke-width: 3; stroke-linecap: round; }"
            + "\n.tile-cross { fill: none; stroke-width: 5; stroke-linecap: round; }"
            + "\n.hop { fill: var(--sw-line); stroke: var(--sw-bg); stroke-width: 4; }"
            + "\n.hop-arrow { fill: none; stroke: var(--sw-bg); stroke-width: 2.5; "
            + "stroke-linecap: round; stroke-linejoin: round; }"
            + "\n.no-ground .box { stroke: var(--sw-hair); stroke-width: 1.25; }",
        )


LOOKS = {look.name: look for look in (Rail, Bento, Objects)}
