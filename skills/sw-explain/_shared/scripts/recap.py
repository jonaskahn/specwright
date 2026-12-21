#!/usr/bin/env python3
"""Quick recaps, so a skill reads one short answer instead of whole files.

    recap.py feature FEAT-NNN      the feature's brief and counts, each task with its status,
                                   each plan with what it covers, open questions and their state
    recap.py task TASK-NNN-N       one task: its block in the tasks file and its plan section
    recap.py group <name>          one line per feature of a group
    recap.py file <path>           the recap of one feature, tasks file, plan, source snapshot
                                   or record (decision, change request, test case)
    recap.py brief <path> --text "…"
                                   write the file's brief: one or two sentences, at most 240
                                   characters, on what it is for and what it delivers
    recap.py brief <path> --confirm
                                   the stored brief still holds after an edit: keep it
    recap.py briefs                every feature and plan whose brief is missing or stale
                                   (finish.py lists them too)
    recap.py stamp [--feat F | --all]
                                   write each file's `recap` block into its front matter

Add --format json for the structured answer (default: compact text). Read a full file only
when the recap says you need it (to edit it, or to quote it). Recaps are rebuilt on read when
the file changed since it was stamped, so an answer is never stale (kitlib/recap.py).
Exit codes: 0 ok, 2 usage or unreadable workspace.
"""

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import argparse  # noqa: E402
import json  # noqa: E402

from kitlib import audience, groups, live, recap, workspace  # noqa: E402


def _bare(value: str) -> str:
    return value.split(":")[-1]


def _run(root: Path, args) -> object:
    item = getattr(args, "id", None)
    if args.command == "task":
        item = "FEAT-" + _bare(args.id).split("-")[1]
    scope = workspace.resolve(root, args.scope, item, Path(args.cwd).resolve(), False)
    base = workspace.scope_dir(root, scope)
    if args.command == "feature":
        feat = args.id.split(":")[-1]
        return {"scope": scope, **recap.feature(base, feat)}
    if args.command == "task":
        refused = audience.refusal(base, "task_recap")
        if refused:
            raise ValueError(f"refused: {refused}")
        return {"scope": scope, **recap.task(base, _bare(args.id))}
    if args.command == "group":
        if args.name not in groups.names(base):
            raise ValueError(f"no group {args.name!r}; groups: {', '.join(groups.names(base))}")
        return recap.group(base, args.name)
    if args.command in ("file", "brief"):
        path = Path(args.path)
        path = (path if path.is_absolute() else (Path(args.cwd) / path)).resolve()
        if args.command == "brief":
            if bool(args.text) == bool(args.confirm):
                raise ValueError('brief needs --text "…" or --confirm')
            if recap.kind_of(path, None) == "plan":
                refused = audience.refusal(audience.near(path), "plan_brief")
                if refused:
                    raise ValueError(f"refused: {refused}")
            return recap.write_brief(path, args.text if args.text else None)
        found = recap.read(path)
        if found is None:
            raise ValueError(
                f"{args.path}: not a feature, tasks file, plan, source snapshot or record"
            )
        return {k: v for k, v in found.items() if k not in ("body", "brief_for")}
    if args.command == "briefs":
        return {"scope": scope, "due": recap.briefs_due(base), "guide": recap.BRIEF_GUIDE}
    if args.feat:
        changed = recap.stamp_feature(base, _bare(args.feat))
    elif args.all:
        changed = recap.stamp_all(base)
    else:
        raise ValueError("stamp needs --feat FEAT-NNN or --all")
    return {"scope": scope, "stamped": [p.relative_to(base).as_posix() for p in changed]}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name, text):
        cmd = sub.add_parser(name, help=text)
        cmd.add_argument("--cwd", default=".")
        cmd.add_argument("--scope")
        cmd.add_argument("--format", choices=["text", "json"], default="text")
        return cmd

    add("feature", "one feature at a glance").add_argument("id")
    add("task", "one task: its block and its plan section").add_argument("id")
    add("group", "one line per feature of a group").add_argument("name")
    add("file", "the recap of one file").add_argument("path")
    brief = add("brief", "write or confirm one file's brief")
    brief.add_argument("path")
    brief.add_argument("--text", help="one or two sentences: what it is for, what it delivers")
    brief.add_argument("--confirm", action="store_true", help="keep the brief for this body")
    add("briefs", "files whose brief is missing or stale")
    stamp = add("stamp", "write recaps into front matter")
    stamp.add_argument("--feat")
    stamp.add_argument("--all", action="store_true")
    return parser


@live.fresh_after
def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    try:
        root = workspace.find_root(Path(args.cwd).resolve())
        if root is None:
            raise ValueError("no workspace; run sw-start first")
        result = _run(root, args)
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(result, indent=1, ensure_ascii=False))
    else:
        print(recap.text(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
