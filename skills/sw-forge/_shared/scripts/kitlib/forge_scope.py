"""Read-only scope detection for sw-forge: current state, planning scope and dependency waves.

Every value comes from saved files (story, tasks, graph, stack), never from chat. The module
writes nothing; `forge.py scope` prints its JSON answer for the agent to act on.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kitlib import (
    blockers,
    coderoots,
    frontmatter,
    hashing,
    ids,
    lifecycle,
    markdown,
    paths,
    plan_doc,
    readiness,
    stack,
    task_validation,
    workspace,
)
from kitlib import foundation as foundation_lib
from kitlib import (
    graph as graph_lib,
)

FROZEN = ("in-progress", "done", "blocked")
MAX_WORKERS = 5  # parallel plan writers at a time


def _session_budget(base: Path) -> int:
    from kitlib import schema

    try:
        size = workspace.governance_of(workspace.load(base / "project.yaml"))["session"]
    except (OSError, ValueError, KeyError, workspace.WorkspaceError):
        size = "medium"
    return schema.SESSION_BUDGET.get(size, schema.SESSION_BUDGET["medium"])


def plan_size(base: Path, feat: str, budget: int) -> dict[str, Any]:
    """How to plan this feature, from the size of its open tasks and the session budget.

    whole:    every open task fits one session together → one plan covering all of them.
    by-task:  together they pass the budget → plan task by task (or a few at a time).
    split:    one task alone passes the budget → split it in sw-craft before planning.

    Tasks name no files, so a task already planned weighs its plan's Files, and one not planned
    yet weighs one file per Do step (at least one): an estimate the plan then corrects.
    """
    path = paths.tasks_file(base, feat)
    if not path.is_file():
        return {"mode": "none", "why": "no tasks yet"}
    blocks = markdown.task_blocks(frontmatter.parse(path.read_text(encoding="utf-8")).body)
    planned_files = plan_doc.task_files(base, feat)
    files: set[str] = set()
    weights: dict[str, int] = {}
    for tid, block in blocks.items():
        if (block.field_line("Status") or "not-started").strip() not in ("not-started", "planned"):
            continue
        known = {p.removeprefix("new:") for p in planned_files.get(tid, [])}
        steps = [s for s in (block.field_line("Do") or "").splitlines() if s.strip()]
        weights[tid] = len(known) if known else max(1, len(steps))
        files |= known or {f"{tid}#{n}" for n in range(weights[tid])}
    if not weights:
        return {"mode": "none", "why": "no open tasks"}
    total = max(len(files), len(weights))
    big = sorted(t for t, w in weights.items() if w > budget)
    if big:
        return {
            "mode": "split",
            "tasks": len(weights),
            "files": total,
            "budget": budget,
            "too_big": big,
            "why": f"{', '.join(big)} alone touch more than {budget} files; split in sw-craft",
        }
    if total <= budget:
        return {
            "mode": "whole",
            "tasks": len(weights),
            "files": total,
            "budget": budget,
            "why": f"{len(weights)} tasks touch {total} files, within one session ({budget})",
        }
    return {
        "mode": "by-task",
        "tasks": len(weights),
        "files": total,
        "budget": budget,
        "why": f"{len(weights)} tasks touch {total} files, more than one session ({budget}); "
        "plan task by task",
    }


WAVES_LIMIT = 12


class ScopeGate:
    """Current-state facts for one feature, plus its wave inside a selected set."""

    def __init__(self, base: Path, scope: str, graph: graph_lib.Graph) -> None:
        self.base = base
        self.scope = scope
        self.graph = graph
        self.root = workspace.find_root(base)
        if self.root is None:
            raise workspace.WorkspaceError("no workspace")
        self.delivery = readiness.compute(graph)
        self.foundation = readiness._foundation(graph, scope)
        self.stack_profile = stack.effective(self.root, scope) or {}
        self.locked = bool((self.stack_profile.get("locked") or {}).get("hash"))
        self.code_roots = coderoots.registered(self.root, scope)

    def story(self, feat: str) -> str:
        path = paths.story(self.base, feat)
        return path.read_text(encoding="utf-8") if path.is_file() else ""

    def tasks(self, feat: str) -> dict:
        path = paths.tasks_file(self.base, feat)
        if not path.is_file():
            return {}
        parsed = frontmatter.parse(path.read_text(encoding="utf-8"))
        return markdown.task_blocks(parsed.body)

    def eligible(self, feat: str) -> tuple[bool, list[str]]:
        """Whether forge may plan this feature now, and the reasons when it may not."""
        why: list[str] = []
        text = self.story(feat)
        if not text:
            return False, ["no story file"]
        parsed = frontmatter.parse(text)
        if parsed.error or not parsed.fm:
            return False, ["invalid story front matter"]
        status = str(parsed.fm.get("status", "draft"))
        if status not in task_validation.APPROVED:
            why.append(f"status is {status}; the review step in sw-craft finalizes it")
        approval = lifecycle.approval_state(self.base, feat, text)
        if approval != "fresh":
            why.append(f"active approval is {approval}")
        if blockers.blocking_questions(self.base, self.scope, feat):
            why.append("an open blocking question names this feature")
        tasks_path = paths.tasks_file(self.base, feat)
        if not tasks_path.is_file():
            return False, ["no tasks file"]
        tp = frontmatter.parse(tasks_path.read_text(encoding="utf-8"))
        if tp.error or not tp.fm:
            return False, ["invalid tasks front matter"]
        if str(tp.fm.get("spec_hash")) != hashing.draft_hash(text):
            why.append("tasks are stale against the story; regenerate tasks first")
        if not self.tasks(feat):
            why.append("tasks file has no active tasks")
        return not why, why

    def in_flight(self, feat: str) -> dict[str, Any]:
        """Task states, story status and whether a plan already exists."""
        states = {tid: markdown.task_progress(b) for tid, b in self.tasks(feat).items()}
        text = self.story(feat)
        story_status = str((frontmatter.parse(text).fm or {}).get("status")) if text else "missing"
        return {
            "tasks": states,
            "story_status": story_status,
            "plan_exists": _plan_exists(self.base, feat),
            "in_progress_or_done": [t for t, s in states.items() if s in FROZEN[:2]],
            "planned_only": [t for t, s in states.items() if s == "planned"],
            "frozen": [t for t, s in states.items() if s in FROZEN],
        }

    def plan_state(self, feat: str) -> dict[str, Any]:
        """Plan format and task coverage, including in-flight tasks with no section."""
        path = paths.plan_file(self.base, feat)
        text = path.read_text(encoding="utf-8") if path.is_file() else ""
        parsed = frontmatter.parse(text)
        sections = task_validation.task_sections(parsed.body)
        blocks = self.tasks(feat)
        planned = [
            tid
            for tid, block in blocks.items()
            if tid in sections and markdown.task_progress(block) != "not-started"
        ]
        pending = [
            tid for tid, block in blocks.items() if markdown.task_progress(block) == "not-started"
        ]
        sectionless = [
            tid
            for tid, block in blocks.items()
            if tid not in sections and markdown.task_progress(block) != "not-started"
        ]
        return {
            "exists": bool(path.is_file() and text.strip()),
            "planned": planned,
            "pending": pending,
            "sectionless_in_flight": sectionless,
            "partial": bool(planned and pending),
            "findings": task_validation.plan_findings(self.base, feat) if text else [],
        }

    def wave(
        self,
        feat: str,
        allowed: set[str],
        seen: frozenset[str] = frozenset(),
        foundation_done: bool = True,
    ) -> int | None:
        """Dependency wave inside the selection; None for an outside dependency or a cycle."""
        if feat not in allowed or feat in seen:
            return None
        key = f"{self.scope}:{feat}"
        deps = {
            d.split(":")[-1]
            for d in self.delivery.get(key, {}).get("blocked_by", [])
            if d.startswith(f"{self.scope}:FEAT-")
        }
        is_docs = str(
            (frontmatter.parse(self.story(feat)).fm or {}).get("code", "true")
        ).lower() in (
            "false",
            "no",
            "0",
        )
        if (
            self.foundation
            and self.foundation != key
            and self.foundation.split(":")[-1] in allowed
            and not foundation_done
            and not is_docs
        ):
            deps.add(self.foundation.split(":")[-1])
        if deps - allowed:
            return None
        sub_waves = [self.wave(d, allowed, seen | {feat}, foundation_done) for d in sorted(deps)]
        if any(w is None for w in sub_waves):
            return None
        return max(sub_waves, default=0) + 1

    def task_rows(self, feat: str) -> list[dict[str, Any]]:
        """Per-task dependencies and code-path facts, without opening source files."""
        blocks = self.tasks(feat)
        planned_files = plan_doc.task_files(self.base, feat)
        rows = []
        for tid, block in blocks.items():
            depends = [r.id for r in ids.find_refs(block.field_line("Depends on"))]
            internal = [d for d in depends if d in blocks]
            state = markdown.task_progress(block)
            rows.append(
                {
                    "id": tid,
                    "layer": markdown.task_layer(block.title),
                    "status": state,
                    "depends_on": depends,
                    "internal_unmet": [
                        d for d in internal if markdown.task_progress(blocks[d]) != "done"
                    ],
                    "external_unmet": [d for d in depends if d not in blocks],
                    "touches": _touch_state(
                        self.root, self.scope, ", ".join(planned_files.get(tid, []))
                    ),
                    "frozen": state in FROZEN,
                }
            )
        return rows


def _plan_exists(base: Path, feat: str) -> bool:
    path = paths.plan_file(base, feat)
    return path.is_file() and bool(path.read_text(encoding="utf-8").strip())


def _story_title(base: Path, feat: str) -> str:
    path = paths.story(base, feat)
    if not path.is_file():
        return ""
    fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
    return str(fm.get("title") or fm.get("jira_summary") or "")


def _epics(graph: graph_lib.Graph, scope: str) -> dict[str, str]:
    out = {}
    for edge in graph.edges:
        if edge.rel == "member_of" and edge.src.startswith(f"{scope}:FEAT-"):
            out[edge.src.split(":")[-1]] = edge.dst.split(":")[-1]
    return out


def _select_keys(
    graph: graph_lib.Graph,
    scope: str,
    feat: str | None,
    epic: str | None,
    task_id: str | None,
    all_items: bool,
) -> list[str]:
    keys: set[str] = set()
    if task_id:
        number = ids.parse_task(task_id.split(":")[-1])
        if number:
            keys.add(f"{scope}:FEAT-{number[0]:03d}")
    elif feat:
        keys.add(f"{scope}:{ids.story_alias(feat)}")
    elif epic:
        epic_key = f"{scope}:{ids.story_alias(epic)}"
        keys.update(e.src for e in graph.edges if e.rel == "member_of" and e.dst == epic_key)
    else:
        keys.update(
            n.key
            for n in graph.nodes.values()
            if n.kind == "feat" and n.key.startswith(f"{scope}:")
        )
    return sorted(keys)


def _touch_state(root: Path, scope: str, value: str) -> list[dict[str, str]]:
    """Resolve Touches paths against registered roots; never read the target file."""
    roots = coderoots.registered(root, scope)
    rows = []
    for item in (p.strip() for p in value.split(",")):
        if not item or item.lower() in ("none", "unknown"):
            continue
        new = item.startswith("new:")
        rel = Path(item[4:] if new else item)
        if rel.is_absolute() or ".." in rel.parts:
            rows.append({"path": item, "state": "unknown"})
            continue
        target = None
        base = workspace.scope_dir(root, scope)
        for record in roots:
            folder = Path(record["abs"])
            if record.get("path"):
                parts = rel.parts[1:] if rel.parts and rel.parts[0] == record["path"] else rel.parts
                candidate = folder / Path(*parts)
            else:
                # A flat workspace's legacy root is the repository folder. Touches paths
                # are relative to the spec root when it is that same folder.
                candidate = folder / rel
                if not candidate.parent.exists() and not new and (base / rel).is_file():
                    candidate = base / rel
                if not candidate.parent.exists() and new and (base / rel).parent.is_dir():
                    candidate = base / rel
            try:
                candidate.resolve().relative_to(folder.resolve())
            except (OSError, ValueError):
                continue
            if record.get("exists") and (candidate.parent.is_dir() if new else candidate.is_file()):
                target = candidate
                break
        state = "unknown"
        if target is not None:
            state = "new-ok" if new else "exists"
        rows.append({"path": item, "state": state})
    return rows


def _confirm(kind: str, items: list[dict]) -> dict:
    if kind == "dependency":
        options = [
            {"id": "add", "label": "add the prerequisite to the scope"},
            {"id": "unknown", "label": "plan anyway; keep unknowns explicit"},
            {"id": "leave", "label": "leave it; do not plan"},
        ]
    else:
        options = [
            {
                "id": "remaining",
                "label": "plan only not-started tasks; keep planned and in-flight work",
                "recommended": True,
            },
            {
                "id": "replan-planned",
                "label": "also re-plan planned-only tasks; keep in-progress and done frozen",
            },
            {"id": "leave", "label": "leave it; do not plan"},
        ]
    return {
        "kind": kind,
        "items": [i["feature"] for i in items],
        "options": options,
    }


def _menu(items: list[dict], suggestion: list[str], epics: dict[str, str]) -> list[dict]:
    eligible = [i["feature"] for i in items]
    tasks = [
        {"id": t["id"], "feature": i["feature"], "status": t["status"]}
        for i in items
        for t in i["tasks"]
        if t["status"] == "not-started"
    ]
    epic_ids = sorted({epics[f] for f in eligible if f in epics})
    common_epic = (
        suggestion
        and suggestion[0] in epics
        and all(epics.get(f) == epics[suggestion[0]] for f in suggestion)
    )
    if len(suggestion) == len(eligible):
        next_args = ["--all"]
    elif common_epic:
        next_args = ["--epic", epics[suggestion[0]]]
    else:
        next_args = ["--feat", suggestion[0]]
    return [
        {
            "id": "next-wave",
            "label": f"next wave: {', '.join(suggestion)}",
            "args": next_args,
            "recommended": True,
            "why": "no unmet outside dependency",
        },
        {
            "id": "one-feature",
            "label": "one feature (story)",
            "args": [],
            "choices": eligible,
        },
        {"id": "one-task", "label": "one task", "args": [], "choices": tasks},
        {
            "id": "whole-epic",
            "label": "whole epic, wave by wave",
            "args": [],
            "choices": epic_ids or ["everything plannable"],
        },
    ]


# Asked when the foundation decision was deferred and a feature that writes code is selected.
FOUNDATION_OPTIONS = [
    {
        "choice": "set up now",
        "then": "foundation.py questions, then set; sw-craft reserves, drafts and reviews "
        "FEAT-000; forge plans it in the first wave",
    },
    {"choice": "decline", "then": "foundation.py set --decline; plan the features as asked"},
    {
        "choice": "not now",
        "then": "forge.py scope ... --foundation-later; still deferred, asked again next run",
    },
]


def detect_scope(
    root: Path,
    scope: str,
    feat: str | None = None,
    epic: str | None = None,
    task_id: str | None = None,
    all_items: bool = False,
    foundation_later: bool = False,
) -> dict[str, Any]:
    """Detect the current state of one scope and recommend what to plan. Read-only.

    `foundation_later`: the owner deferred the foundation decision once more for this run, so
    coding features may be planned without asking.
    """
    base = workspace.scope_dir(root, scope)
    graph = graph_lib.build_graph(root, [scope])
    gate = ScopeGate(base, scope, graph)
    named = bool(feat or epic or task_id or all_items)
    task_scope = task_id is not None
    selected_task = task_id.split(":")[-1] if task_id else None
    keys = _select_keys(graph, scope, feat, epic, task_id, all_items)
    allowed = {k.split(":")[-1] for k in keys}
    epics = _epics(graph, scope)
    foundation = gate.foundation
    foundation_done = bool(
        foundation
        and foundation.split(":")[-1] in allowed
        and gate.delivery.get(foundation, {}).get("status") == readiness.DONE
    )

    items = []
    budget = _session_budget(base)
    for key in keys:
        feat_id = key.split(":")[-1]
        ok, why = gate.eligible(feat_id)
        flight = gate.in_flight(feat_id)
        plan = gate.plan_state(feat_id)
        tasks = gate.task_rows(feat_id)
        selection = None
        if task_scope:
            selected = [t for t in tasks if t["id"] == selected_task]
            if not selected:
                ok, why = False, [f"{selected_task} is not an active task of {feat_id}"]
            if selected and selected[0]["status"] in FROZEN:
                ok, why = False, [f"{selected_task} is {selected[0]['status']}; it is frozen"]
            tasks = selected
            selection = {
                "kind": "task",
                "task": selected_task,
                "prerequisites": [
                    {"id": t["id"], "status": t["status"], "planned": t["id"] in plan["planned"]}
                    for t in gate.task_rows(feat_id)
                    if t["id"] in selected[0]["internal_unmet"]
                ]
                if selected
                else [],
            }
        states = [t["status"] for t in tasks]
        if ok and not any(s in ("not-started", "planned") for s in states):
            ok, why = False, ["every task in this selection is done or frozen"]
        row = lifecycle.feature(base, key)
        items.append(
            {
                "feature": feat_id,
                "title": _story_title(base, feat_id),
                "epic": epics.get(feat_id),
                "eligible": ok,
                "why_not": why,
                "approval": row.get("approval", "unknown"),
                "in_flight": flight,
                "plan": plan,
                "wave": gate.wave(feat_id, allowed, foundation_done=foundation_done),
                "blocked_by": [
                    d.split(":")[-1]
                    for d in gate.delivery.get(key, {}).get("blocked_by", [])
                    if d.startswith(f"{scope}:FEAT-")
                ],
                "tasks": tasks,
                "selection": selection,
                "plan_size": plan_size(base, feat_id, budget),
            }
        )

    decision = (
        "story"
        if foundation
        else foundation_lib.decision((stack.load(stack.path_for(root, scope)) or {}).get("tooling"))
    )
    # Features that write code wait on the foundation decision; `code: false` ones do not.
    waiting = [
        i["feature"]
        for i in items
        if i["eligible"]
        and graph.nodes.get(f"{scope}:{i['feature']}") is not None
        and graph.nodes[f"{scope}:{i['feature']}"].extra.get("code") is not False
    ]
    ask_foundation = decision == "deferred" and bool(waiting) and not foundation_later

    eligible = sorted(
        (i for i in items if i["eligible"]),
        key=lambda i: (i["wave"] or WAVES_LIMIT + 1, i["feature"]),
    )
    frontier = [i for i in eligible if i["wave"] == 1]
    suggested = frontier or eligible
    suggestion = [i["feature"] for i in suggested]
    later_waves = [i["feature"] for i in eligible if i["feature"] not in suggestion]
    task_count = sum(t["status"] == "not-started" for i in suggested for t in i["tasks"])
    in_flight = [i for i in eligible if i["in_flight"]["in_progress_or_done"]]
    existing = [i for i in eligible if i["plan"]["exists"]]
    dependencies = [i for i in eligible if i["wave"] is None and i["blocked_by"]]

    confirm = None
    frozen_task = task_scope and any(
        i["selection"]["task"] in i["in_flight"]["frozen"] for i in eligible
    )
    if not eligible or frozen_task:
        gate_label = "stop"
    elif ask_foundation:
        # The owner put the foundation off at sw-start or sw-craft; it is decided here, before
        # the first feature that writes code is planned (_shared/references/foundation.md).
        gate_label = "foundation"
    elif in_flight or existing:
        gate_label = "confirm"
        confirm = _confirm("in-flight" if in_flight else "existing-plan", in_flight or existing)
    elif dependencies:
        gate_label = "confirm"
        confirm = _confirm("dependency", dependencies)
    elif named:
        gate_label = "proceed"
    else:
        gate_label = "menu"

    return {
        "scope": scope,
        "stack": {"locked": gate.locked},
        "code_roots": gate.code_roots,
        "items": items,
        "in_flight_any": bool(in_flight),
        "plan_any": bool(existing),
        "suggestion": suggestion,
        "suggestion_detail": {
            "label": f"next wave: {', '.join(suggestion)}" if suggestion else "nothing eligible",
            "scope": suggestion,
            "task_count": task_count,
            "why": "no unmet outside dependency" if frontier else "the only eligible selection",
            "later_waves": later_waves,
        },
        "gate": gate_label,
        "confirm": confirm,
        "foundation": {
            "decision": decision,
            "waiting": waiting if decision == "deferred" else [],
            "options": FOUNDATION_OPTIONS if ask_foundation else [],
        },
        "menu": _menu(eligible, suggestion, epics) if gate_label == "menu" else [],
        "workers": min(MAX_WORKERS, len(suggestion)) if len(suggestion) > 1 else 1,
    }
