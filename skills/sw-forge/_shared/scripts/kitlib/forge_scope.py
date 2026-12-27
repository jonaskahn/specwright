"""Read-only scope detection for sw-forge: current state, planning scope and dependency waves.

Every value comes from saved files (feature, tasks, graph, stack), never from chat. The module
writes nothing; `forge.py scope` prints its JSON answer for the agent to act on.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kitlib import (
    blockers,
    changes,
    claims,
    coderoots,
    deps,
    designflow,
    frontmatter,
    hashing,
    ids,
    labels,
    lifecycle,
    markdown,
    paths,
    plan_doc,
    readiness,
    stack,
    stack_advisor,
    task_validation,
    taskdoc,
    waves,
    workspace,
)
from kitlib import foundation as foundation_lib
from kitlib import (
    graph as graph_lib,
)
from kitlib import (
    skeleton as skeleton_lib,
)

FROZEN = ("in-progress", "done", "blocked")
FINISHED = ["every task in this selection is done or frozen"]


def _session_budget(base: Path) -> int:
    from kitlib import schema

    try:
        size = workspace.governance_of(workspace.load(base / "project.yaml"))["session"]
    except (OSError, ValueError, KeyError, workspace.WorkspaceError):
        size = "medium"
    return schema.SESSION_BUDGET.get(size, schema.SESSION_BUDGET["medium"])


def _free_tasks(base: Path, blocks: dict[str, Any]) -> tuple[list[str], dict[str, list[str]]]:
    """The not-started tasks that may be planned now, and what each of the others waits for.

    A task is free when every task it depends on is done or is itself free: planned together,
    they are built in order inside the one plan. A task that waits for a planned or in-progress
    task (someone's open plan, here or in another feature) is not free yet: its plan is written
    against the code that plan leaves.
    """
    root = workspace.find_root(base)
    try:
        own = str(workspace.load(base / "project.yaml")["scope"])
    except (OSError, KeyError, ValueError, workspace.WorkspaceError):
        own = ""
    pending = {t for t, b in blocks.items() if markdown.task_progress(b) == "not-started"}
    needs: dict[str, list[tuple[str, str]]] = {}
    for tid in pending:
        refs = ids.find_refs(blocks[tid].field_line("Depends on"))
        needs[tid] = [(r.scope or own, r.id) for r in refs if r.id.startswith("TASK-")]
    cache: dict[tuple[str, str], str] = {}

    def state(scope: str, tid: str) -> str:
        if scope == own and tid in blocks:
            return markdown.task_progress(blocks[tid])
        if (scope, tid) not in cache:
            feat = "FEAT-" + tid.split("-")[1]
            folder = base if scope == own or root is None else workspace.scope_dir(root, scope)
            text = taskdoc.text(folder, feat)
            other = markdown.task_blocks(frontmatter.parse(text).body).get(tid) if text else None
            cache[(scope, tid)] = markdown.task_progress(other) if other else "missing"
        return cache[(scope, tid)]

    free = set(pending)
    changed = True
    while changed:
        changed = False
        for tid in sorted(free):
            for scope, dep in needs[tid]:
                local = scope == own and dep in free
                if not local and state(scope, dep) != "done":
                    free.discard(tid)
                    changed = True
                    break
    waiting = {
        tid: [
            (dep if scope == own else f"{scope}:{dep}") + f" ({state(scope, dep)})"
            for scope, dep in needs[tid]
            if not (scope == own and dep in free) and state(scope, dep) != "done"
        ]
        for tid in sorted(pending - free)
    }
    return sorted(free), waiting


def plan_size(base: Path, feat: str, budget: int) -> dict[str, Any]:
    """How to plan this feature now, from the size of its free tasks and the session budget.

    whole:    every free task fits one session together → one plan covering them.
    session:  together they pass the budget → one plan per session, written just in time:
              only `next` (the first session, tasks bundled in wave order) is written now; the
              next one when it is wanted, against the code as it then is.
    split:    one task alone passes the budget → split it in sw-craft before planning.
    wait:     no task is free: each not-started task waits for an open task (`waiting`).

    Free tasks are the not-started ones whose dependencies are done or free too
    (`_free_tasks`). Planned and in-progress tasks belong to an open plan, someone's claim:
    they are not weighed again, so the next session of a feature can be planned while the
    first one is being built, as long as it does not build on it.

    `plans` lists every session as it looks today (a forecast that later plans will correct);
    `next` is the one plan to write. `covers:` in each plan's front matter records the choice.

    Tasks name no files, so a task already planned weighs its plan's Files, and one not planned
    yet weighs one file per Do step (at least one): an estimate the plan then corrects.
    """
    text = taskdoc.text(base, feat)
    if text is None:
        return {"mode": "none", "why": "no tasks yet"}
    blocks = markdown.task_blocks(frontmatter.parse(text).body)
    free, waiting = _free_tasks(base, blocks)
    planned_files = plan_doc.task_files(base, feat)
    files: set[str] = set()
    weights: dict[str, int] = {}
    for tid in free:
        block = blocks[tid]
        known = {p.removeprefix("new:") for p in planned_files.get(tid, [])}
        steps = [s for s in (block.field_line("Do") or "").splitlines() if s.strip()]
        weights[tid] = len(known) if known else max(1, len(steps))
        files |= known or {f"{tid}#{n}" for n in range(weights[tid])}
    if not weights:
        if waiting:
            first = sorted({d for ds in waiting.values() for d in ds})
            return {
                "mode": "wait",
                "waiting": waiting,
                "why": f"every not-started task waits for an open task: {', '.join(first)}",
            }
        return {"mode": "none", "why": "no not-started tasks"}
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
    if total <= budget and len(weights) == len(blocks) and not paths.plans_of(base, feat):
        return {
            "mode": "whole",
            "tasks": len(weights),
            "files": total,
            "budget": budget,
            "plans": [{"file": f"{feat}.plan.md", "covers": "all", "tasks": sorted(weights)}],
            "why": f"{len(weights)} tasks touch {total} files, within one session ({budget})",
        }
    # Too much for one session, or the rest of a feature that already has a plan or open tasks:
    # bundle the free tasks in wave order, each bundle within the budget, one plan per session.
    # Earlier session plans keep their numbers.
    wave = waves.tasks(frontmatter.parse(text).body)
    bundles: list[list[str]] = []
    load = 0
    for tid in sorted(weights, key=lambda t: (wave.get(t, 0), t)):
        if bundles and load + weights[tid] <= budget:
            bundles[-1].append(tid)
            load += weights[tid]
        else:
            bundles.append([tid])
            load = weights[tid]
    start = len(paths.plans_of(base, feat))
    plans = [
        {"file": f"{feat}--session-{start + n}.plan.md", "covers": b, "tasks": b}
        for n, b in enumerate(bundles, 1)
    ]
    return {
        "mode": "session",
        "tasks": len(weights),
        "files": total,
        "budget": budget,
        "plans": plans,
        "next": plans[0],
        **({"waiting": waiting} if waiting else {}),
        "why": (
            f"{len(weights)} tasks touch about {total} files, more than one session ({budget}); "
            f"about {len(plans)} sessions: plan only the next one now ("
            + ", ".join(plans[0]["covers"])
            + ")"
            if total > budget
            else f"{len(weights)} free tasks touch about {total} files; the rest of the feature "
            "is planned already or waits, so plan them as the next session ("
            + ", ".join(plans[0]["covers"])
            + ")"
        ),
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
        # One skeleton per app; a business feature waits for the skeleton of each app its
        # tasks touch (every unbuilt skeleton while it has no tasks yet).
        self.skeletons = skeleton_lib.features(base)
        self.stack_profile = stack.effective(self.root, scope) or {}
        self.locked = bool((self.stack_profile.get("locked") or {}).get("hash"))
        self.code_roots = coderoots.registered(self.root, scope)
        self.tooling = (stack.load(stack.path_for(self.root, scope)) or {}).get("tooling") or {}

    def skeleton_deps(self, feat: str) -> set[str]:
        """The unbuilt skeletons this feature is built on: those of the app layers its tasks
        touch, or every one while it has no tasks."""
        return skeleton_lib.unbuilt_for(self.base, feat, self.skeletons)

    def feature_doc(self, feat: str) -> str:
        path = paths.feature_doc(self.base, feat)
        return path.read_text(encoding="utf-8") if path.is_file() else ""

    def tasks(self, feat: str) -> dict:
        text = taskdoc.text(self.base, feat)
        if text is None:
            return {}
        return markdown.task_blocks(frontmatter.parse(text).body)

    def eligible(self, feat: str) -> tuple[bool, list[str]]:
        """Whether forge may plan this feature now, and the reasons when it may not."""
        why: list[str] = []
        text = self.feature_doc(feat)
        if not text:
            return False, ["no feature file"]
        parsed = frontmatter.parse(text)
        if parsed.error or not parsed.fm:
            return False, ["invalid feature front matter"]
        status = str(parsed.fm.get("status", "draft"))
        if status not in task_validation.APPROVED:
            why.append(f"status is {status}; the review step in sw-craft finalizes it")
        approval = lifecycle.approval_state(self.base, feat, text)
        if approval != "fresh":
            why.append(f"active approval is {approval}")
        if blockers.blocking_questions(self.base, self.scope, feat):
            why.append("an open blocking question names this feature")
        design_wait = designflow.waits(self.base, feat, "plan") or designflow.build_waits(
            self.base, feat, self.tooling
        )
        if design_wait:
            why.append(design_wait)
        tasks_text = taskdoc.text(self.base, feat)
        if tasks_text is None:
            return False, ["no tasks yet"]
        tp = frontmatter.parse(tasks_text)
        if tp.error or not tp.fm:
            return False, ["invalid tasks front matter"]
        if str(tp.fm.get("spec_hash")) != hashing.draft_hash(text):
            why.append("tasks are stale against the feature; regenerate tasks first")
        if not self.tasks(feat):
            why.append("the feature has no active tasks")
        return not why, why

    def in_flight(self, feat: str) -> dict[str, Any]:
        """Task states, feature status and whether a plan already exists."""
        states = {tid: markdown.task_progress(b) for tid, b in self.tasks(feat).items()}
        text = self.feature_doc(feat)
        feature_status = (
            str((frontmatter.parse(text).fm or {}).get("status")) if text else "missing"
        )
        return {
            "tasks": states,
            "feature_status": feature_status,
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
            (frontmatter.parse(self.feature_doc(feat)).fm or {}).get("code", "true")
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
        # Nothing of the foundation group waits for a skeleton: FEAT-000 and the skeletons
        # themselves, drafted or only reserved, come before the business features.
        frame = feat in self.skeletons or paths.group_of(self.base, feat) == skeleton_lib.GROUP
        if not frame and not is_docs and key != self.foundation:
            deps |= self.skeleton_deps(feat) & allowed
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
            # A task of another project keeps its prefix, so it never matches one of ours.
            depends = [
                r.id if r.scope in (None, self.scope) else r.qualified
                for r in ids.find_refs(block.field_line("Depends on"))
            ]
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


def _feature_title(base: Path, feat: str) -> str:
    path = paths.feature_doc(base, feat)
    if not path.is_file():
        return ""
    fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
    return str(fm.get("title") or fm.get("jira_summary") or "")


def _groups(graph: graph_lib.Graph, scope: str) -> dict[str, str]:
    out = {}
    for edge in graph.edges:
        if edge.rel == "member_of" and edge.src.startswith(f"{scope}:FEAT-"):
            out[edge.src.split(":")[-1]] = edge.dst.split(":")[-1].removeprefix("group/")
    return out


def _select_keys(
    graph: graph_lib.Graph,
    scope: str,
    feat: str | None,
    group: str | None,
    task_id: str | None,
    all_items: bool,
) -> list[str]:
    keys: set[str] = set()
    if task_id:
        number = ids.parse_task(task_id.split(":")[-1])
        if number:
            keys.add(f"{scope}:FEAT-{number[0]:03d}")
    elif feat:
        keys.add(f"{scope}:{feat}")
    elif group:
        group_node = graph_lib.group_key(scope, paths.group_slug(group))
        keys.update(e.src for e in graph.edges if e.rel == "member_of" and e.dst == group_node)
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
    if kind == "open-plan":
        # The person's own plan of this feature is still open. Its free not-started tasks may be
        # planned next to it; its planned tasks only re-planned on purpose.
        free = any(i["plan_size"].get("mode") in ("whole", "session") for i in items)
        options = [
            *(
                [
                    {
                        "id": "remaining",
                        "label": "plan the free not-started tasks; keep the open plan as it is",
                        "recommended": True,
                    }
                ]
                if free
                else []
            ),
            {
                "id": "replan-planned",
                "label": "re-plan its planned-only tasks; keep in-progress and done frozen",
            },
            {
                "id": "leave",
                "label": "leave it; plan the rest once the open plan is built",
                **({} if free else {"recommended": True}),
            },
        ]
    elif kind == "dependency":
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


def _menu(items: list[dict], suggestion: list[str], groups_of: dict[str, str]) -> list[dict]:
    eligible = [i["feature"] for i in items]
    tasks = [
        {"id": t["id"], "feature": i["feature"], "status": t["status"]}
        for i in items
        for t in i["tasks"]
        if t["status"] == "not-started"
    ]
    group_names = sorted({groups_of[f] for f in eligible if f in groups_of})
    common_group = (
        suggestion
        and suggestion[0] in groups_of
        and all(groups_of.get(f) == groups_of[suggestion[0]] for f in suggestion)
    )
    if len(suggestion) == len(eligible):
        next_args = ["--all"]
    elif common_group:
        next_args = ["--group", groups_of[suggestion[0]]]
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
            "label": "one feature",
            "args": [],
            "choices": eligible,
        },
        {"id": "one-task", "label": "one task", "args": [], "choices": tasks},
        {
            "id": "whole-group",
            "label": "whole group, wave by wave",
            "args": [],
            "choices": group_names or ["everything plannable"],
        },
    ]


# Asked when the foundation decision was deferred and a feature that writes code is selected.
FOUNDATION_OPTIONS = [
    {
        "choice": "set up now",
        "then": "lock the stack first if it is still open; foundation.py questions, then set; "
        "skeleton.py questions, then set (unless decided); sw-craft reserves FEAT-000, then the "
        "skeletons, and drafts them (skeleton.md, When); forge plans them in the first wave",
    },
    {"choice": "decline", "then": "foundation.py set --decline; plan the features as asked"},
    {
        "choice": "not now",
        "then": "forge.py scope ... --foundation-later; still deferred, asked again next run",
    },
]


def unfinished_plans(gate: ScopeGate, graph: graph_lib.Graph, scope: str) -> dict[str, list]:
    """Features of this project whose plan exists and still has a task being implemented:
    `planned` or `in-progress`, the tasks of an open nested CR included.

    Information only: plans run in parallel. Each open task is held by the person its
    `Status by:` names (kitlib/claims.py); others plan the free tasks and features, and take a
    held one over only after its person says yes (`forge.py takeover`). A blocked task holds
    nothing: nobody can work on it, it carries its reason, and it stays listed
    (`blocked_tasks`). Either way the feature is not done until every task is.
    """
    out = {}
    for node in graph.nodes.values():
        if node.kind != "feat" or not node.key.startswith(f"{scope}:"):
            continue
        feat = node.key.split(":")[-1]
        open_tasks = []
        if gate.plan_state(feat)["exists"]:
            open_tasks = [
                t["id"] for t in gate.task_rows(feat) if t["status"] in ("planned", "in-progress")
            ]
        open_tasks += open_cr_tasks(gate.base, feat)
        if open_tasks:
            out[feat] = open_tasks
    return out


def open_cr_tasks(base: Path, feat: str) -> list[str]:
    """Tasks of the feature's open nested CRs that are `planned` or `in-progress`."""
    from kitlib import changes  # changes reads the chain lazily; import here keeps it acyclic

    out = []
    for cr in changes.open_for(base, feat):
        for tid, block in changes.task_blocks(base, feat, cr).items():
            if markdown.task_progress(block) in ("planned", "in-progress"):
                out.append(tid)
    return out


# Asked when a selected feature writes code and the stack is not locked yet.
STACK_OPTIONS = {
    "proposed": [
        {
            "choice": "lock it",
            "then": "show `stack.py show`; on yes `stack.py lock --confirm <hash>`",
        },
        {"choice": "change it", "then": "`stack.py advise` again, or `stack.py set ... --reason`"},
    ],
    "open": [
        {
            "choice": "choose now",
            "then": "the stack advisor: questions about the app, then 2-3 options with tradeoffs "
            "(_shared/references/stack-advisor.md); lock the chosen one on yes",
        }
    ],
}
STACK_OPTIONS["deferred"] = STACK_OPTIONS["open"]


def detect_scope(
    root: Path,
    scope: str,
    feat: str | None = None,
    group: str | None = None,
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
    named = bool(feat or group or task_id or all_items)
    task_scope = task_id is not None
    selected_task = task_id.split(":")[-1] if task_id else None
    keys = _select_keys(graph, scope, feat, group, task_id, all_items)
    allowed = {k.split(":")[-1] for k in keys}
    groups_of = _groups(graph, scope)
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
            ok, why = False, list(FINISHED)
        row = lifecycle.feature(base, key)
        items.append(
            {
                "feature": feat_id,
                "title": _feature_title(base, feat_id),
                "group": groups_of.get(feat_id),
                "milestone": labels.of(base, feat_id)["milestone"],
                "eligible": ok,
                "why_not": why,
                "approval": row.get("approval", "unknown"),
                "in_flight": flight,
                "plan": plan,
                "wave": gate.wave(feat_id, allowed, foundation_done=foundation_done),
                "needs": [
                    {"kind": d.kind, "feature": d.label(scope)}
                    for d in deps.of_feature(root, scope, feat_id)
                ],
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

    # Depends on means "complete first": a feature whose dependencies are not done is not
    # planned yet. Plans run in parallel otherwise: a feature with free tasks may be planned by
    # anyone, whoever holds its other tasks (kitlib/claims.py).
    open_plans = unfinished_plans(gate, graph, scope)
    user = claims.me(base)
    for item in items:
        if not item["eligible"]:
            continue
        # The feature's own needs come from the files, so another project's feature counts; the
        # graph adds what the feature does not name (the unfinished foundation).
        in_feature = set(deps.local(root, scope, item["feature"], ("depends_on",)))
        extra = [
            d.split(":")[-1]
            for d in gate.delivery.get(f"{scope}:{item['feature']}", {}).get("blocked_by", [])
            if d.startswith(f"{scope}:FEAT-") and d.split(":")[-1] not in in_feature
        ]
        waits = deps.waits(root, scope, item["feature"])
        if extra:
            waits.append(f"waits for {', '.join(extra)} to be done (Depends on)")
        if waits:
            item["eligible"] = False
            item["why_not"] = waits
            continue
        # Built on a settled feature (done except blocked tasks): say which tasks are still
        # blocked there, so the plan checks it does not need them.
        under = [d.feat for d in deps.of_feature(root, scope, item["feature"]) if d.scope == scope]
        if gate.foundation and item["feature"] != gate.foundation.split(":")[-1]:
            under.append(gate.foundation.split(":")[-1])
        notes = [
            f"{d} still has blocked {', '.join(held)}: check this feature does not need it"
            for d in sorted(set(under))
            if (held := deps.blocked_tasks(root, scope, d))
        ]
        if notes:
            item["notes"] = notes
        held_tasks = claims.held(base, item["feature"])
        taken = {t: c for t, c in held_tasks.items() if c.get("user") and c["user"] != user}
        mine = sorted(t for t in held_tasks if t not in taken)
        if taken:
            item["taken"] = {t: claims.words(c) for t, c in sorted(taken.items())}
        if mine:
            # My own open plan: only its planned tasks may be re-planned.
            item["open_plan"] = mine
        hint = (
            f"take over only after that person's yes: forge.py takeover {item['feature']} "
            '--reason "..." --confirm'
        )
        if task_scope:
            if selected_task in taken:
                item["eligible"] = False
                item["why_not"] = [
                    f"{selected_task} is taken by {item['taken'][selected_task]}; {hint}"
                ]
            continue
        size = item["plan_size"]
        if size.get("mode") in ("wait", "none") and not mine:
            item["eligible"] = False
            if taken:
                people = claims.by_person({item["feature"]: taken})
                item["why_not"] = [
                    "every open task is taken ("
                    + "; ".join(f"{', '.join(p['tasks'])} by {claims.words(p)}" for p in people)
                    + f") and nothing else is free; {hint}"
                ]
            else:
                item["why_not"] = [size.get("why") or "nothing free to plan"]

    decision = (
        "feature"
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

    # Milestones order the delivery: the earliest milestone's features come first, then the
    # wave, then the ID. A recommendation only; the person may pick any eligible feature.
    eligible = sorted(
        (i for i in items if i["eligible"]),
        key=lambda i: (
            # The foundation and its skeletons lead whatever their milestone.
            0 if i["group"] == paths.FOUNDATION_GROUP else 1,
            labels.position(base, i["milestone"]),
            # Untouched features before ones someone else already builds, so two people
            # asking at once spread out instead of meeting in one feature.
            1 if i.get("taken") else 0,
            i["wave"] or WAVES_LIMIT + 1,
            i["feature"],
        ),
    )
    frontier = [i for i in eligible if i["wave"] == 1]
    first_milestone = eligible[0]["milestone"] if eligible else None
    frontier = [i for i in frontier if i["milestone"] == first_milestone] or frontier
    # Plans run in parallel: suggest one next feature; `ready` lists every feature anyone may
    # start now, and a person or session picks any of them.
    suggested = (frontier or eligible)[:1]
    suggestion = [i["feature"] for i in suggested]
    later_waves = [i["feature"] for i in eligible if i["feature"] not in suggestion]
    task_count = sum(t["status"] == "not-started" for i in suggested for t in i["tasks"])
    in_flight = [i for i in eligible if i["in_flight"]["in_progress_or_done"]]
    existing = [i for i in eligible if i["plan"]["exists"]]
    stack_decision = (
        "locked"
        if gate.locked
        else stack_advisor.decision(stack.load(stack.path_for(root, scope)) or {})
    )
    ask_stack = bool(waiting) and stack_decision != "locked"

    confirm = None
    frozen_task = task_scope and any(
        i["selection"]["task"] in i["in_flight"]["frozen"] for i in eligible
    )
    open_changes = [
        {**c, "command": f"--feat {c['feature']} --cr {c['id'].split(':')[-1]}"}
        for c in changes.open_rows(base, scope, {i["feature"] for i in items})
    ]
    if not eligible and any(c["stage"] in ("plan", "build") for c in open_changes):
        # Built work with an accepted change: its plan or its tasks are what is ready.
        gate_label = "change"
    elif not eligible or frozen_task:
        gate_label = "stop"
    elif ask_foundation:
        # The owner put the foundation off at sw-start or sw-craft; it is decided here, before
        # the first feature that writes code is planned (_shared/references/foundation.md).
        gate_label = "foundation"
    elif ask_stack:
        # Plans name the stack's commands: it is chosen and locked before the first code plan.
        gate_label = "stack"
    elif any(i.get("open_plan") for i in eligible):
        gate_label = "confirm"
        confirm = _confirm("open-plan", [i for i in eligible if i.get("open_plan")])
    elif in_flight or existing:
        gate_label = "confirm"
        confirm = _confirm("in-flight" if in_flight else "existing-plan", in_flight or existing)
    elif named and len(eligible) == 1:
        gate_label = "proceed"
    else:
        gate_label = "menu"

    return {
        "scope": scope,
        "stack": {
            "locked": gate.locked,
            "decision": stack_decision,
            "options": STACK_OPTIONS.get(stack_decision, []) if ask_stack else [],
        },
        "open_plans": open_plans,
        "ready": [i["feature"] for i in eligible],
        "changes": open_changes,
        "taken": {i["feature"]: i["taken"] for i in items if i.get("taken")},
        "nothing_ready": _nothing_ready(base, items, open_plans) if not eligible else None,
        # Tasks nobody can work on now, with their reason in the tasks file; they hold nothing,
        # and their feature is not done until they are.
        "blocked_tasks": {
            f: held
            for f in sorted(
                n.key.split(":")[-1]
                for n in graph.nodes.values()
                if n.kind == "feat" and n.key.startswith(f"{scope}:")
            )
            if (held := deps.blocked_tasks(root, scope, f))
        },
        "milestone": labels.current(base),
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
        "menu": _menu(eligible, suggestion, groups_of) if gate_label == "menu" else [],
    }


def _nothing_ready(base: Path, items: list[dict], open_plans: dict[str, list]) -> dict:
    """The clear stop when no feature may be planned: who builds what, and what waits."""
    held = claims.everywhere(base, sorted(open_plans))
    building = claims.by_person(held)
    waiting = [
        {"feature": i["feature"], "why": i["why_not"]}
        for i in items
        if not i["eligible"] and i["why_not"]
    ]
    finished = [i["feature"] for i in items if i["why_not"] == FINISHED]
    parts = []
    if building:
        parts.append(
            "being built: "
            + "; ".join(f"{', '.join(p['tasks'])} by {claims.words(p)}" for p in building)
        )
    still = [w["feature"] for w in waiting if w["feature"] not in finished]
    if still:
        parts.append(f"waiting: {', '.join(still)}")
    if finished and not still and not building:
        parts.append("every task is built or frozen")
    return {
        "building": building,
        "waiting": waiting,
        "why": "nothing is ready to plan or code now; " + (" · ".join(parts) or "no features"),
        "next": "stop; plan again when a task is done or blocked (git pull first), or take "
        "over a held task after its person's yes (forge.py takeover)",
    }
