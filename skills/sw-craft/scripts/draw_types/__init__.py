"""Closed type roster; names are never imported from untrusted input.

The roster names every supported type. A build ships only some of them: CORE types ship in
every build, EXTENDED types ship too but a core package prunes them, and the rest are parked
under ``extras/`` where they ship nowhere. ``available()`` reports what this build carries.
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
TEMPLATES = ("exploded-axonometric", "axonometric-plan", "medallion", "high-level")
GRAPHS = (
    "architecture",
    "architecture-delta",
    "it-current-state",
    "process",
    "data-flow",
    "dp-integration",
    "deployment",
    "dependency",
)
HIERARCHIES = ("tree", "org-chart", "nested", "layer-stack", "loop", "fishbone")
CHARTS = (
    "quadrant",
    "radar",
    "polar",
    "pyramid",
    "treemap",
    "heatmap",
    "bar",
    "waterfall",
    "line",
    "scatter",
    "wardley",
)
OTHER = (
    "timeline",
    "gantt",
    "venn",
    "dp-security-matrix",
    "sankey",
    "kanban",
    "uml-class",
    "db-schema",
)
TYPES = LEGACY + GRAPHS + HIERARCHIES + CHARTS + OTHER + TEMPLATES
MERMAID = frozenset(
    ("flowchart", "sequence", "state", "er", "journey", "timeline", "gantt", "quadrant", "tree")
)
STRUCTURED = tuple(t for t in TYPES if t not in TEMPLATES)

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
# Parked types ship nowhere: they live only under ``extras/sw-craft`` so a full install can add
# them later. Keeping them out of the roster's shipped tiers is what makes them unshipped.
PARKED = tuple(t for t in TYPES if t not in CORE and t not in EXTENDED)
_REFERENCES = Path(__file__).resolve().parent.parent.parent / "references"


def available():
    """Roster types whose reference ships in this build, in roster order."""
    return tuple(t for t in TYPES if (_REFERENCES / f"type-{t}.md").is_file())
