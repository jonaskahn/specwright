"""Simple pictures of things, drawn for specwright: one solid shape, one pale one, few lines.

Each picture is about 56 pixels wide around its middle. `pick` finds the picture a name asks
for; a name that asks for none gets the plain sheet, so nothing is ever drawn that the source
does not say.
"""

from __future__ import annotations

import re


def _s(d):
    return ("solid", d)


def _p(d):
    return ("pale", d)


def _c(d):
    return ("cut", d)


def _l(d):
    return ("line", d)


def _box(x, y, w, h):
    return f"M {x} {y} h {w} v {h} h {-w} Z "


def _dot(x, y, r):
    return f"M {x - r} {y} a {r} {r} 0 1 0 {2 * r} 0 a {r} {r} 0 1 0 {-2 * r} 0 Z "


SHEET = _p(_box(-20, -26, 40, 52))
THINGS = {
    "sheet": [SHEET, _l("M -10 -12 h 20 M -10 0 h 20 M -10 12 h 12")],
    "person": [_s(_dot(0, -14, 12) + "M -23 26 a 23 24 0 0 1 46 0 Z")],
    "people": [
        _p(_dot(13, -14, 8) + "M -1 24 a 15 18 0 0 1 30 0 Z"),
        _s(_dot(-9, -12, 11) + "M -28 26 a 19 21 0 0 1 38 0 Z"),
    ],
    "screen": [
        _p(_box(-28, -23, 56, 38)),
        _s(_box(-28, -23, 56, 9) + _box(-10, 15, 20, 6) + _box(-16, 21, 32, 4)),
        _l("M -18 -5 h 22 M -18 5 h 14"),
    ],
    "phone": [_s("M -14 -27 h 28 v 54 h -28 Z"), _c("M -8 -18 h 16 M -8 -9 h 16 M -3 20 h 6")],
    "form": [
        SHEET,
        _l("M -10 -14 h 20 M -10 -3 h 20"),
        _s(_box(-10, 8, 20, 9)),
    ],
    "list": [
        _s(_box(-27, -24, 10, 10) + _box(-27, -5, 10, 10) + _box(-27, 14, 10, 10)),
        _p(_box(-11, -24, 38, 10) + _box(-11, -5, 38, 10) + _box(-11, 14, 38, 10)),
    ],
    "calendar": [
        _p(_box(-26, -21, 52, 46)),
        _s(_box(-26, -21, 52, 12) + _box(-16, -27, 5, 9) + _box(11, -27, 5, 9)),
        _s(_box(-17, -2, 9, 8) + _box(-4, -2, 9, 8) + _box(9, -2, 9, 8) + _box(-17, 11, 9, 8)),
    ],
    "clock": [_p(_dot(0, 0, 26)), _l("M 0 -15 V 0 L 11 8")],
    "coin": [_s(_dot(0, 0, 26)), _c(_dot(0, 0, 18) + "M 0 -8 V 8")],
    "card": [_p(_box(-28, -19, 56, 38)), _s(_box(-28, -10, 56, 9)), _l("M -20 10 h 14")],
    "parcel": [
        _s(_box(-25, -9, 50, 34)),
        _p("M -17 -25 h 34 l 8 16 h -50 Z"),
        _c("M -8 1 h 16"),
    ],
    "truck": [
        _s(_box(-28, -17, 34, 30)),
        _p("M 6 -7 h 12 l 10 11 v 9 h -22 Z"),
        _s(_dot(-15, 17, 7) + _dot(15, 17, 7)),
    ],
    "cart": [
        _s("M -18 -13 h 44 l -6 24 h -32 Z" + _dot(-7, 20, 5) + _dot(15, 20, 5)),
        _l("M -28 -21 h 8 l 9 32"),
    ],
    "tray": [_p(_box(-17, -27, 34, 32)), _s("M -28 0 h 16 l 5 9 h 14 l 5 -9 h 16 v 26 h -56 Z")],
    "store": [
        _s(_box(-25, -25, 50, 14) + _box(-25, -7, 50, 14) + _box(-25, 11, 50, 14)),
        _c("M -17 -18 h 8 M -17 0 h 8 M -17 18 h 8"),
    ],
    "rules": [
        _s("M -26 -27 h 44 a 8 8 0 0 1 8 8 v 46 h -44 a 8 8 0 0 1 -8 -8 Z"),
        _c("M -26 19 a 8 8 0 0 1 8 -7 h 44 M -14 -15 h 26 M -14 -5 h 16"),
    ],
    "gear": [
        _s(
            "M -6 -27 h 12 v 8 l 9 4 l 6 -6 l 8 9 l -6 6 l 3 8 v 0 h 1 v 8 h -8 l -5 9 l 5 7 "
            "l -10 5 l -5 -6 h -8 l -5 6 l -10 -5 l 5 -7 l -5 -9 h -8 v -8 h 1 l 3 -8 l -6 -6 "
            "l 8 -9 l 6 6 l 9 -4 Z"
        ),
        ("hole", _dot(0, 1, 9)),
    ],
    "lock": [
        _l("M -12 -4 v -9 a 12 12 0 0 1 24 0 v 9"),
        _s(_box(-21, -4, 42, 30)),
        _c("M 0 7 v 8"),
    ],
    "mail": [_p(_box(-28, -19, 56, 38)), _l("M -28 -19 L 0 5 L 28 -19")],
    "bell": [_s("M -21 15 q 6 -6 6 -18 a 15 16 0 0 1 30 0 q 0 12 6 18 Z" + _dot(0, 21, 5))],
    "chat": [
        _s("M -27 -23 h 54 v 36 h -32 l -12 12 v -12 h -10 Z"),
        _c("M -16 -11 h 32 M -16 0 h 20"),
    ],
    "chart": [
        _p(_box(-25, 0, 13, 25)),
        _s(_box(-6, -13, 13, 38)),
        _p(_box(13, -25, 13, 50)),
    ],
    "search": [_p(_dot(-5, -5, 18)), _l("M 9 9 L 25 25")],
    "question": [
        _s("M 0 -28 L 28 0 L 0 28 L -28 0 Z"),
        _c("M -7 -6 a 7 7 0 1 1 10 6 q -3 2 -3 5 M 0 13 v 1"),
    ],
    "bank": [
        _s("M -28 -9 L 0 -27 L 28 -9 Z" + _box(-26, 18, 52, 7)),
        _s(_box(-20, -5, 7, 20) + _box(-3, -5, 7, 20) + _box(14, -5, 7, 20)),
    ],
    "pin": [
        _s("M 0 27 q -21 -25 -21 -34 a 21 20 0 0 1 42 0 q 0 9 -21 34 Z"),
        ("hole", _dot(0, -7, 8)),
    ],
    "stamp": [
        _s("M -7 -26 h 14 l -2 22 h 18 v 12 h -46 v -12 h 18 Z" + _box(-26, 17, 52, 7)),
    ],
    "stop": [SHEET, _l("M -10 -12 h 20 M -10 0 h 20"), ("strike", "M -27 21 L 27 -21")],
}
NAMES = tuple(name for name in THINGS if name != "stop")
# First match wins, so the more telling words come first.
_ASKED = tuple(
    (thing, re.compile(rf"\b(?:{words})\b", re.I))
    for thing, words in (
        ("store", r"databases?|db|tables?|storage|bucket|warehouse|cache|ledger"),
        ("rules", r"rules?|polic(?:y|ies)|terms|contract"),
        ("mail", r"e?mails?|letters?|newsletter"),
        ("bell", r"alerts?|notif\w+|reminders?"),
        ("chat", r"chats?|messages?|comments?|repl(?:y|ies)|support"),
        ("truck", r"deliver\w*|ship\w*|courier|carrier"),
        ("cart", r"carts?|baskets?|checkout|buy\w*"),
        ("parcel", r"parcels?|packages?|items?|products?|goods"),
        ("bank", r"banks?|gateway|payment partner"),
        ("card", r"cards?|pay\w*|charge\w*"),
        ("coin", r"money|paid|amounts?|prices?|fees?|cash|\d+%.*"),
        ("calendar", r"days?|dates?|weeks?|months?|calendar|booking|appointments?|schedul\w+"),
        ("clock", r"wait\w*|pending|time|clock|hours?|expir\w*|queue\w*"),
        ("stamp", r"decid\w*|decisions?|approv\w*|sign(?:s|ed)?"),
        ("list", r"lists?|backlog|inbox|orders|requests"),
        ("tray", r"archives?|records?|stored?"),
        ("lock", r"log ?in|sign ?in|password|access|permissions?|account"),
        ("search", r"search\w*|find|look\w*|check\w*|review\w*"),
        ("chart", r"reports?|statistics|dashboards?|metrics|analytics"),
        ("phone", r"phones?|mobile|sms|app"),
        ("screen", r"pages?|sites?|web|portal|screens?|browser"),
        ("gear", r"services?|servers?|api|engine|workers?|jobs?|modules?|systems?"),
        ("pin", r"address\w*|places?|locations?|stores?"),
        ("people", r"teams?|staff|clerks?|group|everyone"),
        ("person", r"customers?|users?|clients?|guests?|person|visitors?|members?|patients?"),
        ("form", r"forms?|asks?|appl\w+|submit\w*|requests?|sends?|orders?"),
        ("coin", r"refund\w*"),
    )
)


def pick(node, shape, refused=False, kind=""):
    """The picture for a piece: the one it names, else the one its words ask for."""
    if refused:
        return "stop"
    if node.get("object"):
        return node["object"]
    if shape == "decision":
        return "question"
    if shape == "store":
        return "store"
    if kind == "org-chart":
        return "people" if re.search(r"(?:s|team|staff|group)$", node["label"], re.I) else "person"
    for words in (node["label"], str(node.get("kind", ""))):
        for thing, asked in _ASKED:
            if asked.search(words):
                return thing
    return "sheet"


def draw(thing, x, y, tone, scale=1.0):
    """The picture as SVG, its middle at x, y, in one owner's colour."""
    looks = {
        "solid": f"own-{tone}",
        "pale": f"soft-{tone} ln-{tone} thing-edge",
        "line": f"ln-{tone} thing-line",
        "cut": "thing-cut",
        "hole": "paper",
        "strike": f"ln-{tone} thing-strike",
    }
    out = []
    for kind, d in THINGS[thing]:
        if kind == "strike":
            out.append(f'<path d="{d}" class="thing-cut wide"/>')
        out.append(f'<path d="{d.strip()}" class="{looks[kind]}"/>')
    size = "" if scale == 1.0 else f" scale({scale:g})"
    return f'<g transform="translate({x:g} {y:g}){size}">{"".join(out)}</g>'
