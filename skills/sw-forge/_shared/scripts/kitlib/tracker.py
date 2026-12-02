"""Where a project tracks its work: Jira, GitHub or GitLab, chosen per project.

The files stay the source of truth. A tracker only receives what a confirmed plan pushes,
and its own changes are reported as drift, never pulled back (sw-ship's tracker reference).

project.yaml carries one `tracker:` block; without it the older `jira:` block means Jira:

    tracker:                         tracker:                      tracker:
      kind: jira                       kind: github                  kind: gitlab
      site: https://x.atlassian.net    repo: acme/shop               site: https://gitlab.com
      project_key: SHOP                project: 7     # optional     project: acme/shop
                                       project_owner: acme           group: acme    # epics
                                                                     epics: work-item | label
                                                                     status: native | labels
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

KINDS = ("jira", "github", "gitlab")
LEVELS = ("epic", "story", "task")
KEY_COLUMN = "Tracker key"
RTM_COLUMN = "Tracker"
BASE_LABEL = "specwright"
MARKER = "<!-- specwright:{id} -->"
MARKER_RE = re.compile(r"<!--\s*specwright:([A-Z]{2,5}:[A-Z]+-[\w-]+)\s*-->")

# Delivery state (progress.delivery_state) → what each tracker shows. A manifest `status_map`
# overrides single entries; `None` means the state has no column of its own.
DEFAULT_STATUS = {
    "jira": {
        "accepted": "To Do",
        "planned": "Ready for Dev",
        "in-development": "In Progress",
        "done": "Done",
        "shipped": "Done",
        "withdrawn": "Won't Do",
    },
    # Option names of the linked GitHub Project's Status field (its default template).
    "github": {
        "accepted": "Todo",
        "planned": "Todo",
        "in-development": "In Progress",
        "done": "Done",
        "shipped": "Done",
        "withdrawn": None,
    },
    # GitLab's default statuses (Premium and up) or, on Free, scoped `workflow::` labels.
    "gitlab": {
        "accepted": "To do",
        "planned": "To do",
        "in-development": "In progress",
        "done": "Done",
        "shipped": "Done",
        "withdrawn": "Won't do",
    },
}
GITLAB_LABELS = {
    "accepted": "workflow::todo",
    "planned": "workflow::ready",
    "in-development": "workflow::in-progress",
    "done": "workflow::done",
    "shipped": "workflow::done",
    "withdrawn": "workflow::wont-do",
}
CLOSED = {"done": "completed", "shipped": "completed", "withdrawn": "not_planned"}


class TrackerError(ValueError):
    pass


@dataclass
class Tracker:
    kind: str
    settings: dict[str, Any] = field(default_factory=dict)

    def get(self, name: str, default: Any = None) -> Any:
        value = self.settings.get(name, default)
        return default if value in (None, "", "TBD", "None") else value

    @property
    def configured(self) -> bool:
        need = {"jira": ("site", "project_key"), "github": ("repo",), "gitlab": ("project",)}
        return all(self.get(n) for n in need[self.kind])

    @property
    def place(self) -> str:
        """Where items land, for the dry-run: `SHOP`, `acme/shop`, `acme/shop`."""
        return str(
            self.get("project_key")
            if self.kind == "jira"
            else self.get("repo" if self.kind == "github" else "project", "UNKNOWN")
        )

    def epics_as_labels(self) -> bool:
        """GitLab Free has no epics: the epic becomes an issue labelled `type::epic`."""
        return self.kind == "gitlab" and self.get("epics", "label") != "work-item"

    def status_mode(self) -> str:
        """How status shows: `jira`, `project` or `open-closed` (GitHub), `native` or
        `labels` (GitLab)."""
        if self.kind == "jira":
            return "jira"
        if self.kind == "github":
            return "project" if self.get("project") else "open-closed"
        return "native" if self.get("status") == "native" else "labels"


def of(manifest: dict) -> Tracker:
    """The project's tracker from its manifest; Jira when only the older block exists."""
    block = manifest.get("tracker")
    if isinstance(block, dict) and block.get("kind"):
        kind = str(block["kind"]).lower()
        if kind not in KINDS:
            raise TrackerError(f"tracker kind {kind} is not one of {', '.join(KINDS)}")
        return Tracker(kind, {k: v for k, v in block.items() if k != "kind"})
    return Tracker("jira", dict(manifest.get("jira") or {}))


def validate(kind: str, settings: dict) -> list[str]:
    problems = []
    if kind not in KINDS:
        return [f"kind must be one of {', '.join(KINDS)}"]
    if kind == "jira" and not all(
        settings.get(n) and settings.get(n) != "TBD" for n in ("site", "project_key")
    ):
        problems.append("jira needs a real --site and --project-key")
    if kind == "github":
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", str(settings.get("repo") or "")):
            problems.append("github needs --repo owner/name")
        if settings.get("project") and not str(settings["project"]).isdigit():
            problems.append("--project is the GitHub Project number")
    if kind == "gitlab":
        if not re.fullmatch(r"[\w.-]+(/[\w.-]+)+", str(settings.get("project") or "")):
            problems.append("gitlab needs --project group/name")
        if settings.get("epics") == "work-item" and not settings.get("group"):
            problems.append("epics as work items need --group (epics live in a group)")
        if settings.get("epics") not in (None, "label", "work-item"):
            problems.append("--epics is label or work-item")
        if settings.get("status") not in (None, "labels", "native"):
            problems.append("--status is labels or native")
    return problems


def key_pattern(kind: str) -> re.Pattern:
    return {
        "jira": re.compile(r"^[A-Z][A-Z0-9]+-\d+$"),
        "github": re.compile(r"^[\w.-]+/[\w.-]+#\d+$"),
        # An issue or task is project#iid; a group epic is group&iid.
        "gitlab": re.compile(r"^[\w.-]+(/[\w.-]+)*[#&]\d+$"),
    }[kind]


def number(key: str) -> int:
    """The issue number of `owner/repo#45` or `group/proj#12` (or `group&5`)."""
    match = re.search(r"[#&](\d+)$", key)
    if not match:
        raise TrackerError(f"not a GitHub or GitLab key: {key}")
    return int(match.group(1))


def marker(item_id: str) -> str:
    """Hidden line in the body that names the item, so it is found again without the
    registry (GitHub and GitLab have no entity property)."""
    return MARKER.format(id=item_id)


def labels(tracker: Tracker, item_id: str, level: str) -> list[str]:
    scope, _, ident = item_id.partition(":")
    feat = ident if ident.startswith(("FEAT-", "EPIC-")) else "FEAT-" + ident.split("-")[1]
    out = [BASE_LABEL, f"proj:{scope}"]
    if level != "epic":
        out.append(f"feat:{feat}")
    if level == "epic" and tracker.kind == "gitlab" and tracker.epics_as_labels():
        out.append("type::epic")
    if level == "epic" and tracker.kind == "github" and not tracker.get("issue_types", True):
        out.append("type:epic")
    return out


def item_type(tracker: Tracker, level: str, overrides: dict | None = None) -> str:
    """The tracker's own word for each level."""
    defaults = {
        "jira": {"epic": "Epic", "story": "Story", "task": "Sub-task"},
        # GitHub issue types exist for organizations; a personal repo keeps plain issues.
        "github": {"epic": "Epic", "story": "Feature", "task": "Task"},
        "gitlab": {
            "epic": "Issue" if tracker.epics_as_labels() else "Epic",
            "story": "Issue",
            "task": "Task",
        },
    }[tracker.kind]
    return {**defaults, **(overrides or {})}[level]


def status_map(tracker: Tracker, manifest: dict) -> dict[str, str | None]:
    base = dict(DEFAULT_STATUS[tracker.kind])
    if tracker.kind == "gitlab" and tracker.status_mode() == "labels":
        base = dict(GITLAB_LABELS)
    return {**base, **(manifest.get("status_map") or {})}


def target(tracker: Tracker, state: str, manifest: dict) -> dict[str, Any] | None:
    """What a delivery state looks like on this tracker; None when it is never synced."""
    if state in ("spec", "review", "unknown"):
        return None
    name = status_map(tracker, manifest).get(state)
    mode = tracker.status_mode()
    if mode == "jira":
        return {"status": name}
    closed = CLOSED.get(state)
    if closed and tracker.kind == "gitlab":
        closed = "closed"  # GitLab keeps no reason for closing
    out: dict[str, Any] = {"closed": closed}
    if mode == "project":
        out["project_status"] = name
    elif mode == "native":
        out["status"] = name
    elif mode == "labels":
        out["label"] = name
    return out


def describe(tgt: dict[str, Any] | None) -> str:
    """One short cell for a dry-run table."""
    if not tgt:
        return "not synced"
    parts = []
    for name in ("status", "project_status", "label"):
        if tgt.get(name):
            parts.append(str(tgt[name]))
    if tgt.get("closed") == "closed":
        parts.append("closed")
    elif tgt.get("closed"):
        parts.append(f"closed ({tgt['closed'].replace('_', ' ')})")
    elif "closed" in tgt:
        parts.append("open")
    return " · ".join(parts)
