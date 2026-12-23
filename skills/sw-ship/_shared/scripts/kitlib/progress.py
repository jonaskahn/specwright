"""Status that follows the work: a task's recorded state moves its plan and feature.

Every feature, task and plan has one closed set of states (`schema.STATUSES`). People and
agents set the early states (draft, approved or accepted, ready). The later ones
(in-progress, in-development, done) follow the tasks: `sync` recomputes them from the tasks
file, so they are never typed by hand and never disagree with it.

    task      Status: line in the tasks file, set by `forge.py status` and `forge.py plan`
    plan      draft → ready (every active task planned and the plan passes)
              → in-progress (a task started) → done (every task done)
    feature     accepted → in-development (a task started) → done (every task done with
              evidence and every criterion covered)
"""

from __future__ import annotations

import re
from pathlib import Path

from kitlib import frontmatter, fsio, ids, markdown, paths, taskdoc, workspace

ACCEPTED = ("ready-to-publish", "published", "ready-for-dev")
FEATURE_FOLLOWS = (*ACCEPTED, "in-development", "done")
PLAN_FOLLOWS = ("ready", "in-progress", "done")
STARTED = ("in-progress", "done", "blocked")
INACTIVE = ("withdrawn", "superseded")
# `Status by` names who set the status and through which agent (kitlib/identity.py).
TASK_LINES = ("Status", "Status by", "Evidence", "Checks", "Blocked because")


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
    text = taskdoc.text(base, feat)
    if text is None:
        return {}
    return markdown.task_blocks(frontmatter.parse(text).body)


def criterion_evidence(
    feature_body: str, blocks: dict, proven: frozenset | set = frozenset()
) -> list[str]:
    """What still keeps the feature from done: criteria without a done, proven task. `proven` are
    the ones an applied change request added and proved (changes.proven_elsewhere)."""
    section = markdown.sections(feature_body).get("Acceptance criteria")
    covering: dict[str, list[str]] = {ac: [] for ac in markdown.ac_blocks(section)}
    for tid, block in blocks.items():
        for ref in ids.find_refs(block.field_line("Traces to")):
            if ref.id in covering:
                covering[ref.id].append(tid)
    missing = []
    for ac in sorted(covering):
        if not covering[ac] and ac not in proven:
            missing.append(f"{ac}: no task covers it")
        for tid in covering[ac]:
            state = markdown.task_progress(blocks[tid])
            if state != "done":
                missing.append(f"{ac}: {tid} is {state}")
            elif not blocks[tid].field_line("Evidence"):
                missing.append(f"{ac}: {tid} is done without Evidence")
    return missing


def feature_condition(status: str, states: dict, missing: list[str]) -> str:
    if status not in FEATURE_FOLLOWS:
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


def sync(root: Path, scope: str, feat: str) -> dict:
    """Recompute plan and feature status from the tasks; write only what changed."""
    base = workspace.scope_dir(root, scope)
    blocks = task_blocks(base, feat)
    states = {tid: markdown.task_progress(b) for tid, b in blocks.items()}
    out: dict = {"tasks": states, "open_tasks": sorted(t for t, s in states.items() if s != "done")}
    # Each plan follows the tasks it covers.
    from kitlib import chain

    out["plans"] = []
    for found in chain.plans(base, feat):
        covered = found["covers"]
        mine = states if covered == chain.ALL else {t: s for t, s in states.items() if t in covered}
        before = status_of(found["path"])
        after = plan_condition(before, mine)
        if after != before:
            set_status(found["path"], after)
        out["plans"].append(
            {"file": found["file"], "status": after, "previous": before, "changed": after != before}
        )
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        out["feature"] = "missing"
        out["changed"] = False
        return out
    parsed = frontmatter.parse(feature_doc.read_text(encoding="utf-8"))
    before = str((parsed.fm or {}).get("status", "draft"))
    from kitlib import changes

    missing = criterion_evidence(parsed.body, blocks, changes.proven_elsewhere(base, feat))
    after = feature_condition(before, states, missing)
    # A plan with a Verify section makes `done` wait for the whole gate (kitlib/verify.py).
    from kitlib import verify

    out["verified"] = verify.is_verified(base, feat)
    if after == "done" and not out["verified"]:
        after = "in-development"
    if after != before:
        set_status(feature_doc, after)
    out.update(feature=after, previous=before, changed=after != before)
    out["criteria_missing_evidence"] = missing
    return out


def counts(states) -> str:
    """`2/5 done` for a list of task or feature states, ignoring inactive ones."""
    active = [s for s in states if s not in INACTIVE]
    if not active:
        return ""
    return f"{sum(1 for s in active if s == 'done')}/{len(active)} done"


def delivery_state(
    status: str, *, planned: bool = False, shipped: bool = False, as_is: bool = False
) -> str:
    """The delivery state a feature shows in its tracker, from its status and a few file facts.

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


def feature_delivery_state(base: Path, feat: str) -> str:
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        return "unknown"
    fm = frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {}
    tasks = taskdoc.text(base, feat)
    ready = tasks is not None and ((frontmatter.parse(tasks).fm or {}).get("status") == "ready")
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
