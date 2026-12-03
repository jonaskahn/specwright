#!/usr/bin/env python3
"""The delivery chain epic → story → tasks → plan: status, confirmations, gates, decisions.

In the compact work layout (feature → plan) there is no epic layer: `gate stories` and
`gate tasks` always pass, and `gate plans` answers per feature (`--feat`).

    chain.py status                                 every epic, feature, tasks and plan: state
                                                    and decisions not yet taken in
    chain.py confirm EPIC-NNN --by human|agent|both  confirm an epic (records its hash)
    chain.py confirm FEAT-NNN --tasks --by ...       confirm a feature's tasks
    chain.py gate stories|tasks|plans [--epic E ...] exit 1 while the previous layer of the
                                                    batch is not confirmed, fresh and up to date
    chain.py apply DEC-NNN --to FEAT-NNN|EPIC-NNN --layer epic|story|tasks|plan
                                                    record that a layer has taken a decision in

Stories are confirmed by `sw-craft/scripts/review.py accept`, which also records the epic hash
and decisions. Common: --cwd <project> [--scope S]. Exit codes: 0 ok, 1 gate held or refused,
2 usage or file error.
"""

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import argparse  # noqa: E402
import json  # noqa: E402

from kitlib import chain, workspace  # noqa: E402

MARK = {
    "confirmed": "ok",
    "present": "ok",
    "missing": "--",
    "unconfirmed": "needs confirm",
}


def _word(row: dict) -> str:
    text = MARK.get(row["state"], row["state"])
    if row.get("by") and row["state"] == "confirmed":
        text += f" ({row['by']})"
    if row.get("pending"):
        text += f", decisions to take in: {', '.join(row['pending'])}"
    return text


def _feature_line(feat: str, row: dict, indent: str) -> str:
    return (
        f"{indent}{feat}: story {_word(row['story'])} · tasks {_word(row['tasks'])}"
        f" · plan {_word(row['plan'])}"
    )


def _print(report: dict) -> None:
    compact = report.get("layout") == "compact"
    loose = report.get("features") or {}
    print(f"layout: {report.get('layout', 'layered')}")
    if not report["epics"] and not loose:
        print("no features yet" if compact else "no epics yet")
    for epic in report["epics"]:
        # A compact epic is a group: it is never confirmed and never holds a feature back.
        print(f"{epic['epic']}: " + ("group" if compact else _word(epic)))
        for feat, row in epic["features"].items():
            print(_feature_line(feat, row, "  "))
    if loose and not compact:
        print("no epic (layered needs one; group these in sw-craft):")
    for feat, row in loose.items():
        print(_feature_line(feat, row, "" if compact else "  "))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    st = sub.add_parser("status")
    st.add_argument("--json", action="store_true")
    cf = sub.add_parser("confirm")
    cf.add_argument("item")
    cf.add_argument("--tasks", action="store_true", help="confirm the feature's tasks")
    cf.add_argument("--by", choices=list(chain.CONFIRMERS), default="human")
    gt = sub.add_parser("gate")
    gt.add_argument("layer", choices=list(chain.LAYERS))
    gt.add_argument("--epic", action="append", default=[])
    gt.add_argument("--feat", help="plans only: the gate of this one feature")
    ap = sub.add_parser("apply")
    ap.add_argument("dec")
    ap.add_argument("--to", required=True)
    ap.add_argument("--layer", required=True, choices=["epic", "story", "tasks", "plan"])
    for p in (st, cf, gt, ap):
        p.add_argument("--cwd", default=".")
        p.add_argument("--scope")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace; run the sw-start workspace setup first")
        scope = workspace.resolve(root, args.scope, None, cwd, args.action != "status")
        base = workspace.scope_dir(root, scope)
        if args.action == "status":
            report = chain.status(base)
            print(json.dumps(report, indent=1)) if args.json else _print(report)
            return 0
        if args.action == "confirm":
            item = args.item.split(":")[-1]
            if item.startswith("EPIC-") and not args.tasks:
                digest = chain.confirm_epic(base, item, args.by)
            elif item.startswith("FEAT-") and args.tasks:
                digest = chain.confirm_tasks(base, item, args.by)
            else:
                raise ValueError(
                    "confirm an epic (EPIC-NNN) or a feature's tasks (FEAT-NNN --tasks); "
                    "stories are confirmed by sw-craft review.py accept"
                )
            print(
                json.dumps(
                    {"confirmed": item, "tasks": args.tasks, "by": args.by, "hash": digest[:19]}
                )
            )
            return 0
        if args.action == "gate":
            if args.feat:
                if args.layer != "plans":
                    raise ValueError("--feat applies to the plans gate only")
                problems = chain.plan_gate(base, args.feat.split(":")[-1])
            else:
                problems = chain.gate(base, args.layer, args.epic or None)
            print(
                json.dumps(
                    {"layer": args.layer, "ready": not problems, "holding": problems}, indent=1
                )
            )
            return 1 if problems else 0
        chain.apply(base, args.dec, args.to.split(":")[-1], args.layer)
        print(json.dumps({"applied": args.dec, "to": args.to, "layer": args.layer}))
        return 0
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except (OSError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
