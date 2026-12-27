"""Display names and one-sentence readings for each drawing type."""

NAMES = {
    "er": "ER / data model",
    "dp-security-matrix": "DP security matrix",
}

DESCRIPTIONS = {
    "architecture": (
        "Boxes are components on the coloured area of their zone; each line names its relation."
    ),
    "architecture-delta": (
        "Before and after share one layout. Each card states added, removed, changed or "
        "unchanged, and the change list names every edit."
    ),
    "data-flow": (
        "Each step sits in its lane and names its payload. Connectors explain movement, "
        "not approval."
    ),
    "dependency": (
        "Directed connections keep shared dependencies and cycles; a dashed return closes a cycle."
    ),
    "deployment": "Each box names its host and number of copies, on the area of its network zone.",
    "dp-security-matrix": (
        "Each cell shows allow, deny or unknown as a mark and a word; unknown is never "
        "read as deny."
    ),
    "er": (
        "Entities list their fields; PK marks a key and FK a reference. Crow's-foot ends "
        "show cardinality."
    ),
    "flowchart": (
        "Pills start or end a path, boxes are steps and hexagons are questions. Each way out "
        "carries its condition; a striped rim marks a refusal."
    ),
    "gantt": ("Bars share one calendar, week by week or month by month; both dates are included."),
    "journey": (
        "Columns follow one persona. The curve plots named high, neutral and low "
        "feelings; Pain marks a trough, not a measurement."
    ),
    "kanban": (
        "Cards sit in their column under its count and limit; a column over its limit says so. "
        "The rim names who holds the card."
    ),
    "org-chart": "Reporting lines form a rooted tree; role text implies no approval.",
    "process": "Stages name their input and output; connectors say what each hand-off supplies.",
    "sequence": (
        "Participants run left to right and time runs down. Solid arrows call, dashed "
        "arrows return, open heads are asynchronous; frames bound alternatives and loops."
    ),
    "service-blueprint": (
        "Columns are stages, rows are layers of work. The heavy line is where the customer's "
        "view ends; empty cells say n/a."
    ),
    "state": (
        "Rounded boxes are states; the filled dot starts the path and the ringed dot ends "
        "it. Transitions name event, guard and action."
    ),
    "feature-map": (
        "Columns are activities; each coloured area is one release with the outcome it brings."
    ),
    "swimlane": "Each lane belongs to one actor; an arrow that crosses lanes is a handoff.",
    "timeline": "Event positions are proportional to elapsed days.",
    "tree": "Depth encodes parentage; every node has one parent except the root.",
}


def name(kind):
    return NAMES.get(kind, kind.replace("-", " ").capitalize())
