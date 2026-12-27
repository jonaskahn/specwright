#!/usr/bin/env python3
"""The change history of spec files: who changed what, through which agent, and when.

    history.py show FEAT-001 [--kind feature|tasks|plan] [--cwd DIR] [--json]
    history.py show DEC-004 | TASK-001-2 | IDEA-refunds

Every kit script logs its own changes (kitlib/history.py, through `live.fresh_after`); edits
made between scripts are noticed at the start of the next one. `show` prints one item's lines:
a feature with its tasks and plans together (narrow with `--kind`), a task's lines
from its tasks file, or a record's own log. Where git alone keeps the history (`agents`), `show`
prints the git command for the item's files.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

_here = Path(__file__).resolve()
sys.path.insert(0, str(_here.parent))

from kitlib import history, ids, workspace  # noqa: E402


def _lines_for(root: Path, item: str, kind: str | None) -> list[dict]:
    want = item.split(":")[-1]
    out = []
    for scope in workspace.list_scopes(root):
        if ":" in item and item.split(":")[0] != scope:
            continue
        for row in history.rows(workspace.scope_dir(root, scope), scope):
            bare = row["item"].split(":", 1)[1]
            feature = (row["feature"] or "").split(":")[-1]
            target = str(row["entry"].get("target") or "").split(":")[-1]
            if kind and row["kind"] != kind:
                continue
            if want.startswith("TASK-"):
                hit = row["kind"] == "tasks" and target == want
            elif want.startswith("FEAT-"):
                hit = feature == want or bare == want
            else:
                hit = bare == want or bare.split("/")[-1] == want
            if hit:
                out.append(row)
    return out


def _in_git(root: Path, item: str) -> list[str]:
    """The git command per file of the item, in the projects that keep no log of their own."""
    want, out = item.split(":")[-1], []
    if want.startswith("TASK-"):
        want = f"FEAT-{want.split('-')[1]}"
    for scope in workspace.list_scopes(root):
        base = workspace.scope_dir(root, scope)
        if (":" in item and item.split(":")[0] != scope) or history.kept(root, base):
            continue
        for path in history.tracked(base):
            _kind, name, feature = history.describe(path, base)
            if want in (name, feature):
                out.append(f"git log --follow -p -- {os.path.relpath(path)}")
    return out


def _line(row: dict) -> str:
    e = row["entry"]
    who = e.get("name") or e.get("user") or "unknown"
    bits = [e["at"], f"{e.get('action', '?'):8}", f"{who} via {e.get('via') or '?'}"]
    what = e.get("verb") or ("noticed outside the kit" if e.get("detected") else "")
    if e.get("target"):
        what = f"{what} {e['target'].split(':')[-1]}".strip()
    if e.get("from"):
        what = f"{what} (from {e['from']})".strip()
    bits.append(what)
    bits.append(row["file"])
    return "  ".join(b for b in bits if b)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    show = sub.add_parser("show", help="one item's history, newest first")
    show.add_argument("item")
    show.add_argument("--kind", choices=history.KINDS)
    show.add_argument("--cwd", default=".")
    show.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    root = workspace.find_root(Path(args.cwd).resolve())
    if root is None:
        print("error: no Specwright workspace here", file=sys.stderr)
        return 2
    if not ids.find_refs(args.item) and not args.item.split(":")[-1].startswith("IDEA-"):
        print(f"error: not an item ID: {args.item}", file=sys.stderr)
        return 2
    rows = _lines_for(root, args.item, args.kind)
    if args.json:
        print(json.dumps(rows, indent=1, ensure_ascii=False))
    elif not rows and (commands := _in_git(root, args.item)):
        print("git keeps this history; no log is written beside the files:")
        print("\n".join(commands))
    elif not rows:
        print(f"no history for {args.item} yet")
    else:
        print("\n".join(_line(r) for r in rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
