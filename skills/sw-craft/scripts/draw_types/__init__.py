"""Closed type roster; names are never imported from untrusted input.

CORE types ship in every build. EXTENDED types ship too, but a core package prunes them.
``available()`` reports what this build carries.
"""

from pathlib import Path

LEGACY = (
    "swimlane",
    "flowchart",
    "journey",
    "service-blueprint",
    "feature-map",
    "state",
    "sequence",
    "er",
)
GRAPHS = (
    "architecture",
    "architecture-delta",
    "process",
    "data-flow",
    "deployment",
    "dependency",
)
HIERARCHIES = ("tree", "org-chart")
OTHER = ("timeline", "gantt", "dp-security-matrix", "kanban")
TYPES = LEGACY + GRAPHS + HIERARCHIES + OTHER
MERMAID = frozenset(
    ("flowchart", "sequence", "state", "er", "journey", "timeline", "gantt", "tree")
)

# Core types ship in every build: a core-only package carries exactly these and nothing else.
CORE = (
    "swimlane",
    "flowchart",
    "state",
    "sequence",
    "journey",
    "feature-map",
    "er",
    "process",
    "data-flow",
    "architecture-delta",
)
# Extended types ship in the skill folder; a core package prunes them and a full install keeps
# them. Listed explicitly so the tier is a decision rather than "everything not core".
EXTENDED = (
    "service-blueprint",
    "dp-security-matrix",
    "architecture",
    "dependency",
    "deployment",
    "tree",
    "org-chart",
    "timeline",
    "gantt",
    "kanban",
)
_REFERENCES = Path(__file__).resolve().parent.parent.parent / "references"


def available():
    """Roster types whose reference ships in this build, in roster order."""
    return tuple(t for t in TYPES if (_REFERENCES / f"type-{t}.md").is_file())
