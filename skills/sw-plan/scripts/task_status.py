#!/usr/bin/env python3
"""Record a task's state; its plan, story and epic follow.

    task_status.py set TASK-001-1 in-progress
    task_status.py set TASK-001-1 done --evidence "make test -> 42 passed, exit 0"
    task_status.py set TASK-001-1 blocked --reason "BR-001 undefined for tiers above 3"
    task_status.py set TASK-001-1 not-started
    task_status.py show --feat FEAT-001

Writes only the task's `Status:`, `Evidence:` and `Blocked because:` lines in
03-plan/FEAT-NNN.tasks.md, then the front matter `status:` of the plan, the story and its
epics when the tasks move them (kitlib/progress.py). Exit codes: 0 written or shown,
2 usage, refused (no evidence, unknown task) or unreadable data.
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

from kitlib import frontmatter, fsio, ids, markdown, paths, progress, workspace  # noqa: E402

STATES = ("not-started", "in-progress", "done", "blocked")


def set_state(root: Path, cwd: Path, args) -> dict:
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
    parsed = frontmatter.parse(text)
    if tid not in markdown.task_blocks(parsed.body):
        raise ValueError(f"{feat} has no active task {tid}")
    if str((parsed.fm or {}).get("status")) != "ready" and args.state != "not-started":
        raise ValueError(f"{feat}: tasks are not ready; pass check_tasks.py --mark-ready first")
    if args.state == "done" and not (args.evidence or "").strip():
        raise ValueError("done needs --evidence: the command and its result")
    if args.state == "blocked" and not (args.reason or "").strip():
        raise ValueError("blocked needs --reason")
    values = {
        # not-started is the default; the line is dropped rather than written.
        "Status": "" if args.state == "not-started" else args.state,
        "Evidence": (args.evidence or "").strip() if args.state == "done" else "",
        "Blocked because": (args.reason or "").strip() if args.state == "blocked" else "",
    }
    fsio.atomic_write(path, progress.rewrite_block(text, tid, values))
    return {"task": tid, "state": args.state, **progress.sync(root, scope, feat)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("set", help="record one task's state")
    one.add_argument("task")
    one.add_argument("state", choices=STATES)
    one.add_argument("--evidence", help="for done: the command and its result")
    one.add_argument("--reason", help="for blocked: what is missing")
    show = sub.add_parser("show", help="every task's state and the plan, story and epic status")
    show.add_argument("--feat", required=True)
    for p in (one, show):
        p.add_argument("--cwd", default=".")
        p.add_argument("--scope")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace; run the sw-start workspace setup first")
        if args.command == "show":
            feat = ids.story_alias(args.feat).split(":")[-1]
            scope = workspace.resolve(root, args.scope, args.feat, cwd, False)
            data = progress.sync(root, scope, feat)
        else:
            data = set_state(root, cwd, args)
        print(json.dumps(data, indent=2, sort_keys=True))
        return 0
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
