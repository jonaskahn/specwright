#!/usr/bin/env python3
"""The delivery chain story → tasks → plans, stories first: status, confirm, gates.

    chain.py status                                 every group in work order, its round, and
                                                    each feature's story, tasks and plans
    chain.py confirm FEAT-NNN --tasks --by human|agent|both
                                                    confirm a feature's tasks
    chain.py gate stories|tasks|plans [--group G]   exit 1 while that round of the group (the
                                                    current group by default) must still wait
    chain.py gate tasks --feat FEAT-NNN             may this feature's tasks be written: every
                                                    story of its group is accepted
    chain.py gate plans --feat FEAT-NNN             may this feature be planned: its own tasks
                                                    are confirmed (it never waits for a sibling)
    chain.py apply DEC-NNN --to FEAT-NNN --layer story|tasks|plan [--plan FILE]
                                                    record that a layer has taken a decision in

Stories are confirmed by `sw-craft/scripts/review.py accept`. Common: --cwd <project>
[--scope S]. Exit codes: 0 ok, 1 gate held or refused, 2 usage or file error.
"""

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import argparse  # noqa: E402
import json  # noqa: E402

from kitlib import chain, identity, live, recap, workspace  # noqa: E402

MARK = {
    "confirmed": "ok",
    "present": "ok",
    "missing": "--",
    "unconfirmed": "needs confirm",
}


def _word(row: dict) -> str:
    text = MARK.get(row["state"], row["state"])
    if row.get("by") and row["state"] == "confirmed":
        text += f" ({identity.words(row['by'])})"
    if row.get("pending"):
        text += f", decisions to take in: {', '.join(row['pending'])}"
    return text


def _feature_line(feat: str, row: dict, indent: str) -> str:
    plan = row["plan"]
    plans = _word(plan)
    if row.get("plans"):
        plans += f" ({len(row['plans'])} plan(s), {plan['covered']}/{plan['tasks']} tasks covered)"
    return (
        f"{indent}{feat}: story {_word(row['story'])} · tasks {_word(row['tasks'])} · plans {plans}"
    )


def _print(report: dict) -> None:
    if not report["groups"]:
        print("no groups yet")
    for group in report["groups"]:
        mark = "  <- current" if group["group"] == report["current"] else ""
        goal = f" ({group['goal']})" if group.get("goal") else ""
        print(f"{group['group']}{goal}: {group['round']} round{mark}")
        for feat, row in group["features"].items():
            print(_feature_line(feat, row, "  "))


@live.fresh_after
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
    gt.add_argument("--group", help="the group to check (default: the current group)")
    gt.add_argument("--feat", help="plans only: the gate of this one feature")
    ap = sub.add_parser("apply")
    ap.add_argument("dec")
    ap.add_argument("--to", required=True)
    ap.add_argument("--layer", required=True, choices=["story", "tasks", "plan"])
    ap.add_argument("--plan", help="layer plan: one plan file name (default: every plan)")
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
            if not (item.startswith("FEAT-") and args.tasks):
                raise ValueError(
                    "confirm a feature's tasks (FEAT-NNN --tasks); stories are confirmed by "
                    "sw-craft review.py accept"
                )
            digest = chain.confirm_tasks(base, item, args.by)
            recap.stamp_feature(base, item)
            print(
                json.dumps(
                    {"confirmed": item, "tasks": args.tasks, "by": args.by, "hash": digest[:19]}
                )
            )
            return 0
        if args.action == "gate":
            if args.feat:
                feat = args.feat.split(":")[-1]
                if args.layer == "stories":
                    raise ValueError("--feat applies to the tasks and plans gates")
                gate = chain.tasks_gate if args.layer == "tasks" else chain.plan_gate
                problems = gate(base, feat)
            else:
                problems = chain.gate(base, args.layer, args.group)
            print(
                json.dumps(
                    {"layer": args.layer, "ready": not problems, "holding": problems}, indent=1
                )
            )
            return 1 if problems else 0
        chain.apply(base, args.dec, args.to.split(":")[-1], args.layer, args.plan)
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
