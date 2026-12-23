#!/usr/bin/env python3
"""The delivery chain feature → tasks → plans, features first: status, confirm, gates.

    chain.py status                                 every group in work order, its round, and
                                                    each feature with its tasks and plans
    chain.py tasks-stamp FEAT-NNN                   after writing or updating a feature's
                                                    tasks: link them to the feature as it is
                                                    (starts the Tasks section when it has none)
    chain.py confirm FEAT-NNN --tasks --by human|agent|both
                                                    confirm a feature's tasks (review.py accept
                                                    does it with the feature when they are fresh)
    chain.py gate features|tasks|plans [--group G]   exit 1 while that round of the group (the
                                                    current group by default) must still wait
    chain.py gate tasks --feat FEAT-NNN             may this feature's tasks be written: each
                                                    feature it depends on has its tasks
    chain.py gate plans --feat FEAT-NNN             may this feature be planned: its own tasks
                                                    are confirmed (it never waits for a sibling)
    chain.py apply DEC-NNN --to FEAT-NNN --layer feature|tasks|plan [--plan FILE]
                                                    record that a layer has taken a decision in

A nested change request (work/<group>/FEAT-NNN/changes/CR-NNN/, opened by `record.py change`
once the feature's building began) runs its own short chain under the same feature, with
`--cr CR-NNN` (kitlib/changes.py); the feature's own feature, tasks and plans never move:

    chain.py changes [FEAT-NNN] [--cr CR-NNN]       state of the nested CRs (stage, accept,
                                                    tasks, plan, next step); --json
    chain.py check FEAT-NNN --cr CR-NNN             what keeps the CR from being accepted
    chain.py draft FEAT-NNN --cr CR-NNN [--layer tasks|plan]
                                                    write the CR's tasks (one per delta
                                                    criterion) or its plan (needs confirmed tasks)
    chain.py confirm FEAT-NNN --tasks --cr CR-NNN --by human|agent|both
    chain.py gate tasks|plans --feat FEAT-NNN --cr CR-NNN
    chain.py stamp FEAT-NNN --cr CR-NNN [--plan FILE]
                                                    link the CR's plan to its tasks (marks it ready)

A CR's tasks move with sw-forge: `forge.py plan --feat FEAT-NNN --cr CR-NNN` and
`forge.py status TASK-NNN-N <state> --cr CR-NNN`; the CR and its plan follow.

The owner accepts a nested CR with `record.py accept-change --of FEAT-NNN --cr CR-NNN --by …`.

Features are confirmed by `sw-craft/scripts/review.py accept`. Common: --cwd <project>
[--scope S]. Exit codes: 0 ok, 1 gate held or refused, 2 usage or file error.
"""

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import argparse  # noqa: E402
import json  # noqa: E402

from kitlib import (  # noqa: E402
    chain,
    changes,
    design,
    designflow,
    identity,
    live,
    paths,
    recap,
    stack,
    workspace,
)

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
        f"{indent}{feat}: feature {_word(row['feature'])} · "
        f"tasks {_word(row['tasks'])} · plans {plans}"
    )


def _change_line(item: dict, indent: str) -> str:
    return (
        f"{indent}{item['id']} ({item['stage']}): {item['title']} · accept "
        f"{item['accept']['state']} · tasks {item['tasks']['state']} "
        f"({item['done_tasks']}/{item['tasks']['tasks']} done) · plan {item['plan']['state']} "
        f"· next: {item['next']}"
    )


def _print(report: dict) -> None:
    if not report["groups"]:
        print("no groups yet")
    nested = report.get("changes") or {}
    for group in report["groups"]:
        mark = "  <- current" if group["group"] == report["current"] else ""
        goal = f" ({group['goal']})" if group.get("goal") else ""
        print(f"{group['group']}{goal}: {group['round']} round{mark}")
        for feat, row in group["features"].items():
            print(_feature_line(feat, row, "  "))
            for item in nested.get(feat, []):
                print(_change_line(item, "    change "))


def _with_changes(report: dict, base) -> dict:
    """The chain report plus each feature's nested change requests, by feature ID."""
    return {**report, "changes": changes.all_states(base)}


READ_ONLY = ("status", "changes", "check")
NESTED = ("changes", "check", "draft", "rebase", "stamp")


def _nested(args, base, tooling: dict | None = None) -> int:
    """The nested change request commands: every path starts from the feature."""
    if args.action == "changes":
        if args.cr:
            feat = args.feat or None
            feat, _ = changes.locate(base, args.cr, feat)
            found = [changes.state_of(base, feat, args.cr)]
        elif args.feat:
            found = changes.states(base, args.feat.split(":")[-1])
        else:
            found = [s for rows in changes.all_states(base).values() for s in rows]
        if args.json:
            print(json.dumps(found, indent=1))
        elif not found:
            print("no nested change requests")
        for item in [] if args.json else found:
            print(_change_line(item, f"{item['feature']} "))
        return 0
    feat = args.feat.split(":")[-1]
    if args.action == "check":
        result = changes.check(base, feat, args.cr)
        print(json.dumps(result, indent=1))
        return 0 if result["pass"] else 1
    if args.action == "rebase":
        hashes = changes.rebase(base, feat, args.cr)
        print(json.dumps({"cr": args.cr, "bound_to": sorted(hashes)}))
        return 0
    if args.action == "draft":
        made = changes.draft_tasks if args.layer == "tasks" else changes.draft_plan
        path = made(base, feat, args.cr)
        out = {"cr": args.cr, "layer": args.layer, "wrote": path.relative_to(base).as_posix()}
        if args.layer == "tasks":
            step = designflow.change_step(base, feat, args.cr, design.skill_of(tooling))
            if step:
                out["design"] = step
        print(json.dumps(out))
        return 0
    if args.action == "stamp":
        plan = None
        if args.plan:
            plan = paths.cr_plan_dir(base, feat, args.cr) / args.plan
            if not plan.is_file():
                raise ValueError(f"{args.cr} has no plan {args.plan}")
        stamped = changes.stamp_plan(base, feat, args.cr, plan)
        state = changes.state_of(base, feat, args.cr)
        print(
            json.dumps(
                {
                    "cr": args.cr,
                    "stamped": stamped,
                    "plan": state["plan"]["state"],
                    "next": state["next"],
                }
            )
        )
        return 0
    raise ValueError(f"unknown nested action: {args.action}")


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    st = sub.add_parser("status")
    st.add_argument("--json", action="store_true")
    cf = sub.add_parser("confirm")
    cf.add_argument("item")
    cf.add_argument("--tasks", action="store_true", help="confirm the feature's tasks")
    cf.add_argument(
        "--by", choices=list(chain.CONFIRMERS), required=True, help="who confirmed the tasks"
    )
    cf.add_argument("--cr", help="confirm the tasks of this nested change request instead")
    gt = sub.add_parser("gate")
    gt.add_argument("layer", choices=list(chain.LAYERS))
    gt.add_argument("--group", help="the group to check (default: the current group)")
    gt.add_argument("--feat", help="the gate of this one feature")
    gt.add_argument("--cr", help="with --feat: the gate of this nested change request")
    ap = sub.add_parser("apply")
    ap.add_argument("dec")
    ap.add_argument("--to", required=True)
    ap.add_argument("--layer", required=True, choices=["feature", "tasks", "plan"])
    ap.add_argument("--plan", help="layer plan: one plan file name (default: every plan)")
    ch = sub.add_parser("changes")
    ch.add_argument("feat", nargs="?")
    ch.add_argument("--cr")
    ch.add_argument("--json", action="store_true")
    ck = sub.add_parser("check")
    ck.add_argument("feat")
    ck.add_argument("--cr", required=True)
    rb = sub.add_parser("rebase", help="bind an open change request to its features as they stand")
    rb.add_argument("feat")
    rb.add_argument("--cr", required=True)
    dr = sub.add_parser("draft")
    dr.add_argument("feat")
    dr.add_argument("--cr", required=True)
    dr.add_argument("--layer", choices=["tasks", "plan"], default="tasks")
    ts = sub.add_parser("tasks-stamp")
    ts.add_argument("feat")
    sp = sub.add_parser("stamp")
    sp.add_argument("feat")
    sp.add_argument("--cr", required=True)
    sp.add_argument("--plan", help="one plan file name (default: every plan of the CR)")
    for p in (st, cf, gt, ap, ch, ck, rb, dr, sp, ts):
        p.add_argument("--cwd", default=".")
        p.add_argument("--scope")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace; run the sw-start workspace setup first")
        scope = workspace.resolve(root, args.scope, None, cwd, args.action not in READ_ONLY)
        base = workspace.scope_dir(root, scope)
        if args.action == "status":
            report = _with_changes(chain.status(base), base)
            print(json.dumps(report, indent=1)) if args.json else _print(report)
            return 0
        if args.action in NESTED:
            tooling = (stack.load(stack.path_for(root, scope)) or {}).get("tooling") or {}
            return _nested(args, base, tooling)
        if args.action == "tasks-stamp":
            feat = args.feat.split(":")[-1]
            print(json.dumps(chain.stamp_tasks(base, feat)))
            return 0
        if args.action == "confirm" and args.cr:
            item = args.item.split(":")[-1]
            if not (item.startswith("FEAT-") and args.tasks):
                raise ValueError(
                    "confirm the tasks of a change request: FEAT-NNN --tasks --cr CR-NNN"
                )
            digest = changes.confirm_tasks(base, item, args.cr, args.by)
            print(
                json.dumps({"confirmed": item, "cr": args.cr, "by": args.by, "hash": digest[:19]})
            )
            return 0
        if args.action == "confirm":
            item = args.item.split(":")[-1]
            if not (item.startswith("FEAT-") and args.tasks):
                raise ValueError(
                    "confirm a feature's tasks (FEAT-NNN --tasks); features are confirmed by "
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
            if args.cr and not args.feat:
                raise ValueError("--cr needs --feat FEAT-NNN")
            if args.feat and args.cr:
                gate = changes.tasks_gate if args.layer == "tasks" else changes.plan_gate
                if args.layer == "features":
                    raise ValueError("--cr applies to the tasks and plans gates")
                problems = gate(base, args.feat.split(":")[-1], args.cr)
            elif args.feat:
                feat = args.feat.split(":")[-1]
                if args.layer == "features":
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
