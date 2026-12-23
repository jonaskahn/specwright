"""Constants shared by more than one skill: statuses, feature sections, RTM and registry columns."""

from __future__ import annotations

import re

SKILL_PREFIX = "sw-"
KIT_NAME = "specwright"
# Mirrors pyproject.toml (tools/validate.py checks it) so a running skill can name its version.
KIT_VERSION = "2.2.1"

# Choices the agent made for the owner, one bullet each: the first thing the owner reads.
CHECK_SECTION = "Check before you accept"
FEATURE_SECTIONS = [
    "Goal",
    CHECK_SECTION,
    "Context",
    "Acceptance criteria",
    "Business rules",
    "Edge cases and error behavior",
    "Non-functional",
    "UI/UX",
    "Out of scope",
    "Dependencies and relations",
    "Open questions",
    "Decisions",
]
# Every feature states these two. The other sections are written only when they have
# something to say: an absent section reads as `None` (no rule, no NFR, no UI, …).
# Decisions holds what the owner answered in the conversation, one table row each (no Q/DEC file).
FEATURE_REQUIRED = ["Goal", "Acceptance criteria"]
# After the content sections: a DoR checklist when one was kept, Identity once published
# (sw-ship), and the Tasks section (kitlib/taskdoc.py) last once the tasks are written.
FEATURE_OPTIONAL_TAIL = ["DoR checklist", "Identity", "Tasks"]
# The one spelling of an unknown in a feature or a business rule (lint L-014 counts it).
UNKNOWN_MARKER = re.compile(r"\[NEEDS CLARIFICATION: Q-\d{3}\]")
# Other spellings that do not belong in a feature: L-014 names them.
FOREIGN_UNKNOWN = re.compile(r"\bunanswered \(Q-\d{3}\)|\b(?:UNKNOWN|Unknown) —")


def unknown(qid: str) -> str:
    """The marker for a fact a feature cannot state until question `qid` is answered."""
    return f"[NEEDS CLARIFICATION: {qid}]"


def feature_section_names(names: list[str]) -> bool:
    """True when headings are content sections in canonical order, the required ones among
    them, plus an optional DoR, Identity, Tasks tail."""
    split = next((i for i, name in enumerate(names) if name in FEATURE_OPTIONAL_TAIL), len(names))
    head, tail = names[:split], names[split:]
    if not all(name in FEATURE_OPTIONAL_TAIL for name in tail):
        return False
    if any(name not in FEATURE_SECTIONS for name in head) or len(set(head)) != len(head):
        return False
    order = [FEATURE_SECTIONS.index(name) for name in head]
    return order == sorted(order) and all(name in head for name in FEATURE_REQUIRED)


# Stored copies of fields publish derives, or a second name for a value that already has a home.
DROPPED_FEATURE_KEYS = (
    "jira_summary",
    "jira_issuetype",
    "jira_parent",
    "jira_labels",
    "jira_priority",
    "original_priority",
    "source_fid",
)

_CARD_STATUSES = ["draft", "in-review", "approved", "superseded", "withdrawn"]

STATUSES = {
    "feature": [
        "draft",
        "in-review",
        "ready-to-publish",
        "published",
        "ready-for-dev",
        "in-development",
        "done",
        "superseded",
        "withdrawn",
    ],
    "snapshot": ["raw"],
    "asset": ["captured", "superseded", "withdrawn"],
    "src": ["raw"],
    "q": ["proposed", "candidate", "open", "assumed", "answered", "withdrawn"],
    "cr": ["proposed", "in-review", "approved", "applied", "withdrawn"],
    "amendment": ["proposed", "applied", "rejected", "withdrawn"],
    "candidates": ["raw", "verified", "withdrawn"],
    "dec": ["accepted", "superseded"],
    # A technical concern (kitlib/concerns.py): raised, then decided by a person, closed when
    # the work it led to is done.
    "concern": ["open", "decided", "closed"],
    "idea": ["draft", "accepted", "withdrawn"],
    # The four delivery kinds. Early states are set by people; in-progress, in-development
    # and done follow the tasks (kitlib/progress.py).
    # One task: its `Status:` line (markdown.TASK_PROGRESS).
    "task": ["not-started", "planned", "in-progress", "done", "blocked", "withdrawn"],
    "plan": ["draft", "ready", "in-progress", "done", "superseded"],
    "bo": _CARD_STATUSES,
    "br": _CARD_STATUSES,
    "fr": _CARD_STATUSES,
    "nfr": _CARD_STATUSES,
    "stk": _CARD_STATUSES,
    "risk": [*_CARD_STATUSES, "open", "mitigated"],
}

# Evidence kinds a decision may cite. Chat is opt-in per project because it is the weakest.
DEFAULT_EVIDENCE_KINDS = ("url", "ticket", "document", "meeting")
# `session` is the owner deciding in this session; it needs no URL and is allowed only when
# sign-off is optional.
SESSION_EVIDENCE = "session"
EVIDENCE_KINDS = (*DEFAULT_EVIDENCE_KINDS, "chat", SESSION_EVIDENCE)

# Question states that still wait for an answer; every board and report counts the same set.
# An `assumed` question is not waiting: its default was applied, and it can still be answered.
OPEN_Q = frozenset({"proposed", "candidate", "open"})
ANSWERABLE_Q = OPEN_Q | {"assumed"}

# What a feature shows in its tracker, derived from the files by `progress.delivery_state`. Each
# tracker kind maps these to its own words (kitlib/tracker.py); spec and review are never synced.
DELIVERY_STATES = ("accepted", "planned", "in-development", "done", "shipped", "withdrawn")

# RTM columns as (name, owning skill). The trace skill owns rows; every other skill
# writes only the one column assigned to it.
RTM_ID_COLUMN = "Spec ID"
RTM_COLUMNS = [
    ("BO", "sw-craft"),
    ("BR/NFR", "sw-craft"),
    ("Feature draft", "sw-craft"),
    ("Tracker", "sw-ship"),
    ("Tracker status", "sw-ship"),
    ("Sign-off", "sw-craft"),
    ("Drift", "sw-ship"),
    ("Test ref", "sw-forge"),
]

# Delivery layers a task may carry as a title prefix: `### TASK-001-1 — [backend] Title`.
# One layer per task; work that spans layers is split into one task per layer.
TASK_LAYERS = ("backend", "frontend", "mobile", "devops", "data", "qa", "design", "docs")
# Layers that build what a user sees; they cite the visual reference they implement.
UI_TASK_LAYERS = ("frontend", "mobile", "design")
# Asset kinds (asset-kind.md) that show a design: a feature or task links them, never fetches them.
VISUAL_ASSET_KINDS = ("figma", "mockup", "image", "diagram")

ASSET_REGISTRY_COLUMNS = [
    "Asset ID",
    "File",
    "Kind",
    "sha256",
    "Captured",
    "Source",
    "Refs",
    "State",
]

REGISTRY_COLUMNS = [
    "Spec ID",
    "Kind",
    "Tracker key",
    "Confluence id",
    "Label",
    "Entity property",
    "Last published draft hash",
    "Last snapshot",
    "State",
    "Title",
    "Aliases",
    "Source ref",
]

SCOPE_DIRS = [
    "inputs/sources/raw",
    "inputs/sources/imports",
    "inputs/assets",
    "inputs/snapshots/jira",
    "inputs/snapshots/confluence",
    "analysis/ideas",
    "analysis/candidates",
    "analysis/baseline",
    "work",
    "records/questions",
    "records/decisions",
    "records/changes",
    ".metadata",
]

OUTPUT_CHOICES = ("ask", "markdown", "tracker", "both")
DEFAULT_OUTPUT = "markdown"

# Governance: how much ceremony a workspace wants. Sign-off is always optional: the owner accepts
# a feature in plain words, and a formal sign-off from an approver is allowed but never needed.
# `auto` flow hands off from station to station on its own and stops only for a human decision,
# a missing input or a blocker; `guided` asks one plain "continue?" per station; `step` stops at
# each station and waits for the user to name the next one.
FLOW_MODES = ("auto", "guided", "step")
# depth: light skips the independent debate and the foundation feature; full keeps every gate.
DEPTH_MODES = ("full", "light")
# session: how much work one implementing-agent prompt may carry (sw-forge packs or splits).
SESSION_SIZES = ("medium", "small", "large")
SESSION_BUDGET = {"small": 4, "medium": 8, "large": 15}
# Who confirmed an agreement or an accept: the person, the agent on its own, or both together.
CONFIRMERS = ("human", "agent", "both")
# parallel: auto fans out when the host can run sub-agents, on requires it, off stays serial.
# Nothing caps how many run at once; either way one item is settled at a time (batch.py), so
# status reaches the console per item.
PARALLEL_MODES = ("auto", "on", "off")
# audience: who the spec is presented for. fusion (default) serves the owner, the team and the
# coding agent; agents keeps every human gate but presents less for people (kitlib/audience.py).
AUDIENCES = ("fusion", "agents")
DEFAULT_GOVERNANCE = {
    "flow": "auto",
    "depth": "full",
    "session": "medium",
    "parallel": "auto",
    "audience": "fusion",
}
GOVERNANCE_CHOICES = {
    "flow": FLOW_MODES,
    "depth": DEPTH_MODES,
    "session": SESSION_SIZES,
    "parallel": PARALLEL_MODES,
    "audience": AUDIENCES,
}

# The stored status keeps its name so no data migrates; readers see the plain word.
STATE_LABELS = {"ready-to-publish": "accepted"}
GRAPH_DIR = ".metadata/generated/graph"
# Derived, git-ignored views of the spec for the console and any other reader (dataformat.py).
DATA_DIR = ".metadata/generated/data"
GRAPH_SCHEMA_VERSION = 4

# The closed set of graph relations; a link outside this set is never recorded.
RELATIONS = (
    "member_of",
    "realizes",
    "governed_by",
    "sourced_from",
    "shaped_from",
    "source_parent",
    "has_ac",
    "has_task",
    "implements",
    "touches",
    "affects",
    "supersedes",
    "illustrates",
    "exercises",
    "derives_from",
    "published_as",
    "last_snapshot",
    "external_parent",
    "blocks",
    "depends_on",
    "needs_contract",
    "mentions",
    "supports",
    "uses_asset",
)
