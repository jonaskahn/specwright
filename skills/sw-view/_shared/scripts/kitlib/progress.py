"""Status that follows the work: a task's recorded state moves its plan, story and epic.

Every epic, story, task and plan has one closed set of states (`schema.STATUSES`). People and
agents set the early states (draft, approved or accepted, ready). The later ones
(in-progress, in-development, done) follow the tasks: `sync` recomputes them from the tasks
file, so they are never typed by hand and never disagree with it.

    task      Status: line in the tasks file, set by `forge.py status` and `forge.py plan`
    plan      draft → ready (every active task planned and the plan passes)
              → in-progress (a task started) → done (every task done)
    story     accepted → in-development (a task started) → done (every task done with
              evidence and every criterion covered)
    epic      approved → in-progress (a member story started) → done (every member done)
"""

from __future__ import annotations

import re
from pathlib import Path

from kitlib import frontmatter, fsio, ids, markdown, paths, workspace

ACCEPTED = ("ready-to-publish", "published", "ready-for-dev")
STORY_FOLLOWS = (*ACCEPTED, "in-development", "done")
PLAN_FOLLOWS = ("ready", "in-progress", "done")
EPIC_FOLLOWS = ("approved", "in-progress", "done")
STARTED = ("in-progress", "done", "blocked")
INACTIVE = ("withdrawn", "superseded")
TASK_LINES = ("Status", "Evidence", "Blocked because")


def rewrite_block(text: str, tid: str, values: dict) -> str:
    """Set or drop the status lines inside one task block; everything else stays as written."""
    lines = text.splitlines()
    heading = re.compile(r"^###\s+" + re.escape(tid) + r"\b")
    start = end = None
    for number, line in enumerate(lines):
        if heading.match(line):
            start = number
        elif start is not None and re.match(r"^#{1,3}\s", line):
            end = number
            break
    if start is None:
        raise ValueError(f"no task block {tid}")
    end = len(lines) if end is None else end
    field = re.compile(r"^\s*-?\s*(" + "|".join(TASK_LINES) + r")\s*:")
    kept = [line for line in lines[start + 1 : end] if not field.match(line)]
    while kept and not kept[-1].strip():
        kept.pop()
    for name in TASK_LINES:
        if values.get(name):
            kept.append(f"{name}: {values[name]}")
    tail = lines[end:]
    return "\n".join([*lines[: start + 1], *kept, "", *tail]).rstrip("\n") + "\n"


def status_of(path: Path) -> str:
    if not path.is_file():
        return ""
    return str((frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}).get("status", ""))


def set_status(path: Path, new: str) -> bool:
    """Rewrite only the front matter `status:` line; True when the file changed."""
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return False
    head, sep, body = text[3:].partition("\n---")
    if re.search(r"^status:.*$", head, re.M):
        updated = re.sub(r"^status:.*$", f"status: {new}", head, count=1, flags=re.M)
    else:
        updated = head.rstrip("\n") + f"\nstatus: {new}\n"
    if updated == head:
        return False
    fsio.atomic_write(path, "---" + updated + sep + body)
    return True


def task_blocks(base: Path, feat: str) -> dict:
    path = paths.tasks_file(base, feat)
    if not path.is_file():
        return {}
    return markdown.task_blocks(frontmatter.parse(path.read_text(encoding="utf-8")).body)


def criterion_evidence(story_body: str, blocks: dict) -> list[str]:
    """What still keeps the story from done: criteria without a done, proven task."""
    section = markdown.sections(story_body).get("Acceptance criteria")
    covering: dict[str, list[str]] = {ac: [] for ac in markdown.ac_blocks(section)}
    for tid, block in blocks.items():
        for ref in ids.find_refs(block.field_line("Traces to")):
            if ref.id in covering:
                covering[ref.id].append(tid)
    missing = []
    for ac in sorted(covering):
        if not covering[ac]:
            missing.append(f"{ac}: no task covers it")
        for tid in covering[ac]:
            state = markdown.task_progress(blocks[tid])
            if state != "done":
                missing.append(f"{ac}: {tid} is {state}")
            elif not blocks[tid].field_line("Evidence"):
                missing.append(f"{ac}: {tid} is done without Evidence")
    return missing


def story_condition(status: str, states: dict, missing: list[str]) -> str:
    if status not in STORY_FOLLOWS:
        return status
    if states and all(s == "done" for s in states.values()) and not missing:
        return "done"
    if any(s in STARTED for s in states.values()) or status == "done":
        # Work has started, or a reopened task put it back under way.
        return "in-development"
    return status


def plan_condition(status: str, states: dict) -> str:
    if status not in PLAN_FOLLOWS:
        return status
    if states and all(s == "done" for s in states.values()):
        return "done"
    if any(s in STARTED for s in states.values()):
        return "in-progress"
    return "ready"


def epic_condition(status: str, members: list[str]) -> str:
    if status not in EPIC_FOLLOWS:
        return status
    active = [m for m in members if m not in INACTIVE]
    if active and all(m == "done" for m in active):
        return "done"
    if any(m in ("in-development", "done") for m in active):
        return "in-progress"
    return "approved"


def _epic_refs(fm: dict, own_scope: str) -> set[tuple[str, str]]:
    raw = fm.get("epic")
    out = set()
    for item in raw if isinstance(raw, list) else [raw]:
        if not item:
            continue
        scope, _, ident = str(item).rpartition(":")
        out.add((scope or own_scope, ident))
    return out


def _scopes(root: Path, scope: str) -> list[str]:
    return workspace.list_scopes(root) or [scope]


def _story_fms(root: Path, scopes: list[str]):
    for sc in scopes:
        for path in paths.story_files(workspace.scope_dir(root, sc)):
            fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
            if fm.get("type", "feature") == "feature" and not fm.get("card"):
                yield sc, fm


def epic_file(root: Path, scope: str, epic: str) -> Path | None:
    for path in paths.epic_files(workspace.scope_dir(root, scope)):
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        if str(fm.get("id", "")).split(":")[-1] == epic:
            return path
    return None


def epic_members(root: Path, scope: str, epic: str) -> list[str]:
    """Statuses of every story, in any project of the workspace, that names this epic."""
    return [
        str(fm.get("status", "draft"))
        for sc, fm in _story_fms(root, _scopes(root, scope))
        if (scope, epic) in _epic_refs(fm, sc)
    ]


def sync(root: Path, scope: str, feat: str) -> dict:
    """Recompute plan, story and epic status from the tasks; write only what changed."""
    base = workspace.scope_dir(root, scope)
    blocks = task_blocks(base, feat)
    states = {tid: markdown.task_progress(b) for tid, b in blocks.items()}
    out: dict = {"tasks": states, "open_tasks": sorted(t for t, s in states.items() if s != "done")}
    plan = paths.plan_file(base, feat)
    if plan.is_file():
        before = status_of(plan)
        after = plan_condition(before, states)
        out["plan"] = {"status": after, "previous": before, "changed": after != before}
        if after != before:
            set_status(plan, after)
    story = paths.story(base, feat)
    if not story.is_file():
        out["story"] = "missing"
        out["changed"] = False
        return out
    parsed = frontmatter.parse(story.read_text(encoding="utf-8"))
    before = str((parsed.fm or {}).get("status", "draft"))
    missing = criterion_evidence(parsed.body, blocks)
    after = story_condition(before, states, missing)
    if after != before:
        set_status(story, after)
    out.update(story=after, previous=before, changed=after != before)
    out["criteria_missing_evidence"] = missing
    epics = []
    for epic_scope, epic in sorted(_epic_refs(parsed.fm or {}, scope)):
        if epic_scope not in _scopes(root, scope):
            continue
        path = epic_file(root, epic_scope, epic)
        if path is None:
            continue
        was = status_of(path)
        now = epic_condition(was, epic_members(root, epic_scope, epic))
        if now != was:
            set_status(path, now)
        epics.append({"epic": f"{epic_scope}:{epic}", "status": now, "previous": was})
    out["epics"] = epics
    return out


def counts(states) -> str:
    """`2/5 done` for a list of task or story states, ignoring inactive ones."""
    active = [s for s in states if s not in INACTIVE]
    if not active:
        return ""
    return f"{sum(1 for s in active if s == 'done')}/{len(active)} done"


def delivery_state(
    status: str, *, planned: bool = False, shipped: bool = False, as_is: bool = False
) -> str:
    """The delivery state a story shows in its tracker, from its status and a few file facts.

    spec and review are never synced; withdrawn and superseded both read withdrawn.
    """
    if status in INACTIVE:
        return "withdrawn"
    if shipped or (as_is and status in (*ACCEPTED, "in-development")):
        return "shipped"  # a merged change, or version 1 of a live feature
    if status in ("in-development", "done"):
        return status
    if status in ACCEPTED:
        return "planned" if planned else "accepted"
    return "review" if status == "in-review" else "spec"


def story_delivery_state(base: Path, feat: str) -> str:
    story = paths.story(base, feat)
    if not story.is_file():
        return "unknown"
    fm = frontmatter.parse(story.read_text(encoding="utf-8")).fm or {}
    tasks = paths.tasks_file(base, feat)
    ready = tasks.is_file() and (
        (frontmatter.parse(tasks.read_text(encoding="utf-8")).fm or {}).get("status") == "ready"
    )
    return delivery_state(
        str(fm.get("status", "draft")),
        planned=ready,
        shipped=bool(fm.get("shipped") or fm.get("merged_into")),
        as_is=fm.get("origin") == "as-is",
    )


def unmet_dependencies(root: Path, scope: str, tid: str) -> list[str]:
    """Tasks this task depends on that are not done yet. `Depends on` means "complete first":
    a task starts (in-progress or done) only when this is empty."""
    feat = "FEAT-" + tid.split("-")[1]
    block = task_blocks(workspace.scope_dir(root, scope), feat).get(tid)
    if block is None:
        return []
    unmet = []
    for ref in ids.find_refs(block.field_line("Depends on")):
        if not ref.id.startswith("TASK-"):
            continue
        other_scope = ref.scope or scope
        other_feat = "FEAT-" + ref.id.split("-")[1]
        other = task_blocks(workspace.scope_dir(root, other_scope), other_feat).get(ref.id)
        state = markdown.task_progress(other) if other else "missing"
        if state != "done":
            label = ref.id if other_scope == scope else f"{other_scope}:{ref.id}"
            unmet.append(f"{label} ({state})")
    return unmet
