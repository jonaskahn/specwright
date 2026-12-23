"""Who owns what in a drawing: owner colours, the key and the canvas underneath.

Colour names an owner. A name that says what kind of owner it is (a customer, a system, the
staff, stored data, a partner) keeps the same colour in every drawing of a project; any other
name takes the next free one. Where owners do not form areas of their own, each piece carries
its owner as a rim, and one plain canvas goes under the whole drawing.
"""

from __future__ import annotations

import re

import draw_look
from draw_layout import measure

ZONES = 6
GUESSED = ("flowchart", "state", "swimlane", "process", "data-flow")
# Zone number -> words that mark this kind of owner. First match wins, in this order.
KINDS = (
    (4, "data database db storage warehouse archive records ledger table tables queue"),
    (
        1,
        "customer customers user users buyer shopper guest visitor client member reader patient "
        "student subscriber persona requester evidence",
    ),
    (
        3,
        "finance staff admin administrator reviewer clerk manager support approver operator agent "
        "team auditor analyst care office moderator owner cashier accounting backstage",
    ),
    (5, "partner bank provider vendor supplier external third carrier gateway payment payments"),
    (
        2,
        "shop system app application service server api platform portal web site page backend "
        "frontend frontstage engine worker policy rules bot core edge",
    ),
)
_WORDS = tuple((zone, frozenset(words.split())) for zone, words in KINDS)
# A label that says the case ends in a refusal; `refused` on the node overrides the guess.
_REFUSED = re.compile(
    r"\b(refus\w*|reject\w*|den(?:y|ied)|declin\w*|fail\w*|cancel\w*|expired?|invalid|"
    r"blocked|not (?:recorded|allowed|found|possible))\b",
    re.I,
)
# As the end of a path "No refund" is a refusal; as a state it only says nothing happened yet.
_NOTHING = re.compile(r"\bno (?:request|refund|access|entry)\w*\b", re.I)


def kind_of(name):
    """The zone a name asks for by the words in it, or None."""
    words = set(re.findall(r"[a-z]+", str(name).lower()))
    for zone, wanted in _WORDS:
        if words & wanted:
            return zone
    return None


def colours(names, share=False):
    """Owner name -> zone class. With `share`, owners of one kind keep one colour."""
    names = list(dict.fromkeys(names))
    out, taken = {}, set()
    for name in names:
        zone = kind_of(name)
        if zone and (share or zone not in taken):
            out[name] = zone
            taken.add(zone)
    for name in names:
        if name not in out:
            free = [z for z in (2, 1, 3, 4, 5, 6) if z not in taken]
            out[name] = 2 if share else free[0] if free else len(out) % ZONES + 1
            taken.add(out[name])
    return {name: f"zone-{out[name]}" for name in names}


def refused(node, kind):
    """True when the piece shows a refusal: said by the node, else read from its label.

    Only drawings of work and status guess; in a map of parts a "Block list" is just a part.
    """
    said = node.get("refused")
    if isinstance(said, bool):
        return said
    if kind not in GUESSED:
        return False
    label = node["label"]
    return bool(_REFUSED.search(label) or (kind != "state" and _NOTHING.search(label)))


def owners(spec):
    """Owners the nodes name themselves, in reading order; fewer than two name nothing."""
    named = [n["actor"] for n in spec["nodes"] if n.get("actor")]
    found = list(dict.fromkeys(named))
    return found if len(found) > 1 else []


def sole_owner(spec):
    """The one real owner of everything drawn, when the source names one."""
    actors = spec.get("actors") or ["Reader"]
    return actors[0] if len(actors) == 1 and actors[0] != "Reader" else ""


def claim(spec, zones, name_of):
    """Tell the look who owns each piece: `name_of(node)` is a key of `zones`, or None."""
    named = ((n["id"], name_of(n)) for n in spec["nodes"])
    draw_look.claim({i: (zones[name], name) for i, name in named if name in zones})


def key(cv, entries):
    """Name the owner colours above the drawing: entries are (class, name)."""
    if not cv.look.key:
        return
    x, y = cv.bounds[0], cv.bounds[1] - 26
    for cls, name in entries:
        cv.look.swatch(cv, x, y - 11, cls)
        cv.text(x + 30, y, name, "small", size=13, layer="under", role="title")
        x += 30 + measure(name, 13) + 24


def lay_canvas(cv, spec, default=True):
    """Apply the canvas rule once the drawing is complete.

    auto: one canvas when no owner area forms the ground (and the type wants one), in the
    owner's colour when everything has the same owner. on: always, also under areas.
    off: never; the pieces then get an outline so that they still show on white. A look whose
    pieces show on any ground gets one only when it is asked for.
    """
    mode = spec.get("canvas", "auto")
    default = default and cv.look.grounded
    if mode == "off" or (mode == "auto" and (cv.areas or not default)):
        return cv
    owner = "" if cv.areas else sole_owner(spec)
    cv.ground(colours([owner])[owner] if owner else "canvas", owner)
    return cv
