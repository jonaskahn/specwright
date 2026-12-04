#!/usr/bin/env python3
"""Per-task status: record what the code elsewhere proved, and let the story follow.

    forge.py status TASK-001-1 planned
    forge.py status TASK-001-1 in-progress
    forge.py status TASK-001-1 done --evidence "make test -> 42 passed, exit 0"
    forge.py status TASK-001-1 blocked --reason "BR-001 undefined for tiers above 3"
    forge.py plan --feat FEAT-NNN       mark every not-started task planned
    forge.py show --feat FEAT-NNN

Writes only the task's `Status:`, `Evidence:` and `Blocked because:` lines in the feature's
tasks file (work/<group>/FEAT-NNN/FEAT-NNN.tasks.md), then the `status:` of each plan and the
story when the tasks move them (kitlib/progress.py, _shared/references/status-map.md): a plan
is ready once every task it covers is planned, the story is `in-development` once a task
starts and `done` only when every task is done AND every acceptance criterion has evidence.
When the project has data files (the console was opened or data exported), they are rebuilt
after every change, so sw-view shows the new state at once (kitlib/live.py).
Exit codes: 0 written, 1 refused (no evidence, unknown task), 2 usage or unreadable data.
"""

import argparse
import json
import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
_source_shared = _here.parent.parent / "_shared" / "scripts"
_local_shared = _here.parent / "_shared" / "scripts"
_shared = _local_shared if _local_shared.is_dir() else _source_shared
if not (_shared / "kitlib").is_dir():
    sys.exit(
        f"error: shared library missing at {_shared}/kitlib; "
        "reinstall this skill from a zip that includes its _shared folder"
    )
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from kitlib import (  # noqa: E402
    blockers,
    chain,
    forge_scope,
    frontmatter,
    fsio,
    ids,
    live,
    markdown,
    paths,
    plan_doc,
    progress,
    task_validation,
    workspace,
)

STATES = ("not-started", "planned", "in-progress", "done", "blocked")


def sync_story(base: Path, feat: str, root: Path | None = None) -> dict:
    """Recompute plan and story status from the tasks (kitlib/progress.py)."""
    scope = str(workspace.load(base / "project.yaml")["scope"])
    root = root or workspace.find_root(base) or base
    data = progress.sync(root, scope, feat)
    data["open_questions"] = [q for q, _ in blockers.open_questions(base, scope, feat)]
    return data


def _ready_plan(base: Path, feat: str) -> None:
    """A draft plan becomes ready once every task it covers is planned and the plans pass."""
    blocks = progress.task_blocks(base, feat)
    if not blocks:
        return
    findings = None
    for plan in paths.plans_of(base, feat):
        if progress.status_of(plan) != "draft":
            continue
        wanted = chain.covers(frontmatter.parse(plan.read_text(encoding="utf-8")).fm)
        mine = blocks if wanted == chain.ALL else {t: blocks[t] for t in wanted if t in blocks}
        if not mine or any(markdown.task_progress(b) == "not-started" for b in mine.values()):
            continue
        if findings is None:
            findings = task_validation.plan_findings(base, feat)
        if not findings:
            progress.set_status(plan, "ready")


def mark_planned(root: Path, args) -> dict:
    """`plan [TASK]`: set planned on one task, or on every task of --feat."""
    item = args.task or args.feat
    if not item:
        raise ValueError("plan needs a TASK id or --feat FEAT-NNN")
    if args.task and args.tasks:
        raise ValueError("use either one TASK id or --tasks, not both")
    scope = workspace.resolve(root, args.scope, item, Path(args.cwd).resolve(), True)
    base = workspace.scope_dir(root, scope)
    if args.task:
        parsed_task = ids.parse_task(args.task.split(":")[-1])
        if parsed_task is None:
            raise ValueError(f"not a task id: {args.task}")
        feat, targets = f"FEAT-{parsed_task[0]:03d}", [args.task.split(":")[-1]]
    else:
        feat = args.feat.split(":")[-1]
        targets = None
    path = paths.tasks_file(base, feat)
    if not path.is_file():
        raise ValueError(f"no tasks file for {feat}")
    text = path.read_text(encoding="utf-8")
    blocks = markdown.task_blocks(frontmatter.parse(text).body)
    if args.tasks:
        targets = [t.split(":")[-1] for t in args.tasks]
    targets = targets or sorted(
        tid for tid, block in blocks.items() if markdown.task_progress(block) == "not-started"
    )
    plan = plan_doc.load(base, feat)
    if plan is None:
        raise ValueError(f"{feat}: write the detailed plan section first")
    for tid in targets:
        if tid not in blocks:
            raise ValueError(f"{feat} has no active task {tid}")
        held = blockers.blocking_task_questions(base, scope, feat, tid)
        if held:
            names = ", ".join(q for q, _ in held)
            raise ValueError(
                f"{tid}: open blocking question(s) {names}; answer them first with "
                "record.py q answer, which writes the decision back into the story and plan"
            )
        state = markdown.task_progress(blocks[tid])
        if state in ("in-progress", "done", "blocked"):
            raise ValueError(f"{tid} is {state}; forge never rewrites frozen task status")
        section = plan.tasks.get(tid)
        if section is None:
            raise ValueError(
                f"{feat}: no plan section for {tid}; write the detailed plan section first"
            )
        problems = task_validation.section_findings(section)
        if problems:
            raise ValueError(f"{tid}: incomplete plan section: {'; '.join(problems[:3])}")
        text = progress.rewrite_block(text, tid, {"Status": "planned"})
    fsio.atomic_write(path, text)
    _ready_plan(base, feat)
    data = {"feature": feat, "planned": targets, **sync_story(base, feat, root)}
    live.refresh_if_shown(root, scope)
    return data


def scope_detect(root: Path, args) -> dict:
    """Report the current state of one scope without writing anything."""
    cwd = Path(args.cwd).resolve()
    root = workspace.find_root(cwd)
    if root is None:
        raise ValueError("no workspace")
    feat = ids.story_alias(args.feat).split(":")[-1] if args.feat else None
    group = args.group or None
    task = ids.story_alias(args.task).split(":")[-1] if args.task else None
    scope = workspace.resolve(root, args.scope, feat or task, cwd, False)
    return forge_scope.detect_scope(
        root,
        scope,
        feat=feat,
        group=group,
        task_id=task,
        all_items=args.all,
        foundation_later=args.foundation_later,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    status = sub.add_parser("status", help="record one task's state")
    status.add_argument("task")
    status.add_argument("state", choices=STATES)
    status.add_argument("--evidence", help="for done: the command and its result")
    status.add_argument("--reason", help="for blocked: what is missing")
    status.add_argument("--cwd", default=".")
    status.add_argument("--scope")
    every = sub.add_parser("plan", help="mark one task or all tasks planned")
    every.add_argument("task", nargs="?", help="one TASK id; omit for every active task")
    every.add_argument("--feat", help="with no task: the feature whose tasks are marked")
    every.add_argument("--tasks", nargs="+", help="several TASK ids to mark planned together")
    every.add_argument("--cwd", default=".")
    every.add_argument("--scope")
    scop = sub.add_parser("scope", help="detect state and recommend what to plan")
    scop.add_argument("--feat", help="one feature: FEAT-NNN or STORY-NNN")
    scop.add_argument("--group", help="every feature of one group")
    scop.add_argument("--task", help="one task: TASK-NNN-n, plans its feature")
    scop.add_argument("--all", action="store_true", help="every feature of the scope")
    scop.add_argument(
        "--foundation-later",
        action="store_true",
        help="the owner put off the deferred foundation decision again, for this run only",
    )
    scop.add_argument("--cwd", default=".")
    scop.add_argument("--scope")
    show = sub.add_parser("show", help="print every task's state and the story condition")
    show.add_argument("--feat", required=True)
    show.add_argument("--cwd", default=".")
    show.add_argument("--scope")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace")
        if args.command == "show":
            feat = args.feat.split(":")[-1]
            scope = workspace.resolve(root, args.scope, args.feat, cwd, False)
            print(
                json.dumps(
                    sync_story(workspace.scope_dir(root, scope), feat, root),
                    indent=2,
                    sort_keys=True,
                )
            )
            return 0
        if args.command == "scope":
            print(json.dumps(scope_detect(root, args), indent=2, sort_keys=True))
            return 0
        if args.command == "plan":
            data = mark_planned(root, args)
            print(json.dumps(data, indent=2, sort_keys=True))
            return 0
        tid = args.task.split(":")[-1]
        parsed_task = ids.parse_task(tid)
        if parsed_task is None:
            raise ValueError(f"not a task id: {args.task}")
        scope = workspace.resolve(root, args.scope, args.task, cwd, True)
        feat = f"FEAT-{parsed_task[0]:03d}"
        base = workspace.scope_dir(root, scope)
        path = paths.tasks_file(base, feat)
        if not path.is_file():
            raise ValueError(f"no tasks file for {feat}")
        text = path.read_text(encoding="utf-8")
        if tid not in markdown.task_blocks(frontmatter.parse(text).body):
            raise ValueError(f"{feat} has no active task {tid}")
        if args.state in ("in-progress", "done"):
            # Depends on means "complete first": a task starts only after its dependencies.
            waits = progress.unmet_dependencies(root, scope, tid)
            if waits:
                raise ValueError(f"{tid} waits for {', '.join(waits)} to be done (Depends on)")
        if args.state == "done" and not (args.evidence or "").strip():
            raise ValueError("done needs --evidence: the command and its result")
        if args.state == "blocked" and not (args.reason or "").strip():
            raise ValueError("blocked needs --reason")
        values = {
            "Status": args.state,
            "Evidence": (args.evidence or "").strip(),
            "Blocked because": (args.reason or "").strip(),
        }
        fsio.atomic_write(path, progress.rewrite_block(text, tid, values))
        data = sync_story(base, feat, root)
        live.refresh_if_shown(root, scope)
        print(json.dumps({"task": tid, **data}, indent=2, sort_keys=True))
        return 0
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
