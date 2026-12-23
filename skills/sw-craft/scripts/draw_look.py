"""The look of a drawing: how pieces, areas and lines are drawn, never what they say.

One `Look` per style. The layout asks the current look for the room it needs and lets it draw
each piece, so a drawing can change its style without a change to its facts, order or words.
`Look` itself is Field, the first style; the others live in draw_look_boxes.py and
draw_look_open.py and override parts.

`using(spec)` sets the look for one drawing. While it draws, `claim` and `refuse` say who owns
each piece and which pieces refuse, because some looks show that on the piece itself.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field

DEFAULT = "field"
# The order is the order people see.
STYLES = (
    "field",
    "ticket",
    "manifest",
    "draft",
    "ink",
    "sketch",
    "overprint",
    "rail",
    "bento",
    "objects",
)
PAD = 14  # text inset of a piece; pills and hexagons need PAD_ROUND
PAD_ROUND = 20
ROUND = ("pill", "decision")
PLAIN = "2"  # the tone of a piece nobody owns


class Look:
    """Field: white pieces on big flat areas, an owner rim where there is no area."""

    name = "field"
    mono = False  # text is set in the system's fixed-width type
    rims = True  # an owner or a refusal shows as a rim around the piece
    key = True  # rims (or tones) need a key when no area names the owner
    grounded = True  # white pieces need a coloured area or a canvas behind them
    ids_in_body = True  # source IDs are the last lines of the piece
    round = False  # the mark in the middle of an open piece is a circle
    open = False  # pieces of a connector drawing have no box: a mark with words around it
    packs = False  # small drawings without crossings may be packed into one board
    bend = 14  # corner radius of a connector
    stroke = 2  # width of a connector
    spare = 0  # more room beside a line than a thin one with a small head needs
    tip = 0  # how far an arrowhead reaches past the end of its line
    label = "link"  # text class of a word beside a line
    own_ink = None  # the project's colour, for a look that is drawn in one ink

    # ---- room ------------------------------------------------------------------------------

    def sides(self, shape, node=None):
        """Text inset (left, right) of a piece."""
        return (PAD_ROUND, PAD_ROUND) if shape in ROUND else (PAD, PAD)

    def crown(self, node):
        """Extra height above the text."""
        return 0

    def foot(self, node, width):
        """Extra height under the text."""
        return 0

    def need(self, node):
        """Least width of a piece, whatever its text."""
        return 0

    def centred(self, shape):
        return shape in ROUND

    # ---- drawing ---------------------------------------------------------------------------

    def ink(self, node, rim=None):
        """Extra text class for the words on a piece."""
        return ""

    def piece(self, cv, shape, x, y, w, h, focal=False, rim=None, node=None, lines=()):
        """One white piece with its optional rim; the text goes on top of it."""
        out = cv.rim(shape, x, y, w, h, rim) if rim else ""
        out += cv.shape(shape, x, y, w, h, "box focal" if focal else "box")
        return out + (cv.lid(x, y, w) if shape == "store" else "")

    def cell(self, cv, x, y, w, h, rim=None):
        """A small piece of a table: a word, no owner."""
        return self.piece(cv, "step", x, y, w, h, rim=rim)

    def area(self, cv, x, y, w, h, zone, title="", anchor="start", radius=18):
        cv.rect(x, y, w, h, zone, radius, "under")
        if title:
            tx = x + 18 if anchor == "start" else x + w - 18
            cv.text(tx, y + 25, title, "micro", anchor, 13, layer="under", role="title")

    def column(self, cv, x, y, w, h, zone):
        """The ground of one owner's column, when the piece on top already names the owner."""
        cv.area(x, y, w, h, zone)

    def mark(self, shape, x, y, cls, node):
        """A status sign on a piece."""
        from draw_layout import glyph

        return glyph(shape, x, y, cls, 5)

    def bar(self, cv, x, y, w, h, zone, extra=""):
        """A stretch of time that belongs to someone."""
        return cv.trect(x, y, w, h, f"{zone} {extra}".strip(), 12)

    def on_bar(self, zone):
        """Extra text class for words on a bar."""
        return ""

    def swatch(self, cv, x, y, zone):
        """One colour of the key."""
        for cls in [zone, "hatch"] if zone == "refused" else [zone]:
            cv.rect(x, y, 22, 14, cls, 5, "under")

    def line(self, points, rounded):
        """Path of a connector through its points."""
        return rounded(points, self.bend)[0]

    def line_class(self, src, dst):
        """Extra class of the connector between two pieces, named by their ids."""
        return ""

    def marker(self, name, src, dst):
        """Id of an end mark; a look that colours its lines has coloured marks."""
        return name

    def markers(self):
        """More end marks and patterns, as SVG definitions."""
        return ""

    def lifeline(self, zone):
        return "lifeline"

    def css(self):
        """Tokens and rules laid over assets/theme.css."""
        return ""


@dataclass
class Scene:
    look: Look
    owner: dict = field(default_factory=dict)  # node id -> (zone class, owner's name)
    refused: set = field(default_factory=set)
    lead: dict = field(default_factory=dict)  # node id -> lines that stand above its name
    kind: str = ""
    way: str = "right"


_SCENES = [Scene(Look())]


def scene():
    return _SCENES[-1]


def current():
    return _SCENES[-1].look


def get(name, ink=None):
    if name not in STYLES:
        raise ValueError(f"style must be one of {', '.join(STYLES)}")
    if name == DEFAULT:
        return Look()
    import draw_look_boxes
    import draw_look_open

    look = {**draw_look_boxes.LOOKS, **draw_look_open.LOOKS}[name]()
    look.own_ink = ink
    return look


@contextmanager
def using(spec):
    """Draw one drawing in its look; the scene is empty at the start and gone at the end."""
    _SCENES.append(Scene(get(spec.get("style", DEFAULT), spec.get("ink")), kind=spec["type"]))
    try:
        yield _SCENES[-1].look
    finally:
        _SCENES.pop()


def claim(owned):
    """Say who owns which piece: node id -> (zone class, name)."""
    scene().owner.update(owned)


def refuse(ids):
    scene().refused.update(ids)


def tone(node, rim=None):
    """The owner colour of a piece as a class suffix: 1 to 6, or r for a refusal."""
    if rim == "refused" or (node and node["id"] in scene().refused):
        return "r"
    if rim and rim.startswith("zone-"):
        return rim[-1]
    zone = scene().owner.get(node["id"], ("",))[0] if node else ""
    return zone[-1] if zone.startswith("zone-") else PLAIN


def owner_name(node):
    return scene().owner.get(node["id"], ("", ""))[1] if node else ""
