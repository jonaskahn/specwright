#!/usr/bin/env python3
"""Create and change questions, decisions, reservations, splits and registry rows.

Every command validates first. With --dry-run it prints the plan and writes nothing; otherwise it
logs the write, rebuilds the trace and graph, and undoes itself on failure. Registry cells are
checked against the owner given by --as.

`change --of FEAT-NNN --title T` is the one entry for changing an accepted feature. Untouched
(no task started), the change lands in place: a change request, then the feature, tasks and
plans are edited top down. Once building began, it opens a nested change request inside the
same feature, `work/<group>/FEAT-NNN/changes/CR-NNN/`, with its own delta criteria, tasks and
plan under the same feature ID (kitlib/changes.py); the built feature, tasks and plans stay as
they are, and no new feature is reserved.
`accept-change --of FEAT-NNN --cr CR-NNN --by …` records the owner's accept of a nested change
request once it passes its check; its tasks are then written and confirmed (`chain.py ... --cr`).

`label FEAT-NNN [--milestone M | --no-milestone] [--add TAG]... [--remove TAG]...` sets the
milestone and free tags in the feature's front matter (kitlib/labels.py); it never makes
anything stale.

`concern new|decide|postpone|close|list` records a technical concern and the person's outcome for it
(kitlib/concerns.py, _shared/references/concern.md).

`backup <path>` archives the exact bytes of one authored artifact under .metadata/run/history/
just before an accepted requirement edit.

Exit codes: 0 done, 2 invalid request or unreadable data, 3 a human must supply something first
(for example the approvers), 4 the skill does not own a registry column.
"""

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import argparse
import json

from kitlib import (  # noqa: E402
    concerns,
    dataformat,
    foundation,
    ids,
    ingest_impact,
    live,
    recordops,
    rtm,
    schema,
    workspace,
)

COMMON = {
    "--cwd": {"default": "."},
    "--scope": {"help": "project scope; needed in a program"},
    "--as": {"dest": "skill", "default": "sw-craft", "help": "skill that owns this write"},
    "--format": {"choices": ["text", "json"], "default": "text"},
}


def _add(sub, name, help_text):
    cmd = sub.add_parser(name, help=help_text)
    for flag, kwargs in COMMON.items():
        cmd.add_argument(flag, **kwargs)
    cmd.add_argument("--dry-run", action="store_true", help="show the plan; write nothing")
    return cmd


def _decider(cmd):
    cmd.add_argument("--decided-by-role", default="")
    cmd.add_argument("--decided-by-name", default="")
    cmd.add_argument("--decided-by-account", default="")
    cmd.add_argument(
        "--evidence-kind", default="", help="omit all decider flags to record the owner (self)"
    )
    cmd.add_argument("--evidence-ref", default="")


def _parser():
    parser = argparse.ArgumentParser(description=__doc__)
    top = parser.add_subparsers(dest="noun", required=True)

    q = top.add_parser("q", help="questions").add_subparsers(dest="verb", required=True)
    new = _add(q, "new", "record a question")
    new.add_argument("--title", required=True)
    new.add_argument("--affects", action="append", default=[], help="item it blocks; repeatable")
    new.add_argument("--owner", default="owner", help="who answers; defaults to the product owner")
    new.add_argument("--due", default="")
    new.add_argument("--raised-from", action="append", default=[], help="SRC-0001:L12-L14")
    new.add_argument("--quote", default="", help="must appear inside the cited lines")
    new.add_argument("--why", default="")
    new.add_argument("--option", action="append", default=[])
    new.add_argument("--default", default="")
    new.add_argument(
        "--default-why", default="", help="why the suggested answer is the one to pick"
    )
    new.add_argument(
        "--non-blocking",
        action="store_true",
        help="question does not block any dependent work; no suggested answer is applied",
    )
    new.add_argument("--status", choices=["proposed", "open"], default="proposed")
    new.add_argument(
        "--stage",
        choices=["spec", "dev"],
        default="spec",
        help="spec: a business question, answered before review; dev: only a developer can "
        "settle it, so it waits for sw-forge (needs --why)",
    )
    answer = _add(q, "answer", "answer a question and record the decision")
    answer.add_argument("id")
    answer.add_argument("--answer", required=True)
    answer.add_argument(
        "--amend", action="append", default=[], help="'FEAT-001||current wording||proposed wording'"
    )
    answer.add_argument(
        "--no-change",
        action="append",
        default=[],
        help="FEAT-001: the answer needs no wording change in that feature (repeatable)",
    )
    _decider(answer)
    stage = _add(q, "stage", "move an open question between the spec and dev stages")
    stage.add_argument("id")
    stage.add_argument("--to", choices=["spec", "dev"], required=True)
    stage.add_argument("--reason", required=True)
    withdraw = _add(q, "withdraw", "withdraw a question; its ID stays")
    withdraw.add_argument("id")
    withdraw.add_argument("--reason", required=True)

    amd = top.add_parser("amend", help="pending wording amendments").add_subparsers(
        dest="verb", required=True
    )
    anew = _add(amd, "new", "track a wording change an answer implies")
    anew.add_argument("--feat", required=True)
    anew.add_argument("--quote", required=True, help="current wording, exactly as saved")
    anew.add_argument("--proposed", required=True)
    anew.add_argument("--decision", default="")
    anew.add_argument("--source", default="", help="SRC-0001:L12-L14")
    aapply = _add(amd, "apply", "mark applied once the draft carries the proposed wording")
    aapply.add_argument("id")
    areject = _add(amd, "reject", "reject an amendment")
    areject.add_argument("id")
    areject.add_argument("--reason", required=True)

    dec = top.add_parser("dec", help="decisions").add_subparsers(dest="verb", required=True)
    dnew = _add(dec, "new", "record a decision with its evidence")
    dnew.add_argument("--title", required=True)
    dnew.add_argument("--affects", action="append", default=[])
    dnew.add_argument("--decision", default="")
    dnew.add_argument("--context", default="")
    dnew.add_argument("--supersedes", action="append", default=[])
    _decider(dnew)

    res = top.add_parser("reserve", help="reserve IDs").add_subparsers(dest="verb", required=True)
    feat = _add(res, "feat", "reserve features")
    feat.add_argument("--item", action="append", default=[], help="'Title|alias1,alias2'")

    regroup = _add(top, "regroup", "move one feature's folder to another group")
    regroup.add_argument("feat")
    regroup.add_argument("--group", required=True)

    split = _add(
        top,
        "accept-split",
        "reserve the features of one group and record the owner's accept of the split",
    )
    split.add_argument(
        "--by",
        choices=["human", "agent", "both"],
        required=True,
        help=(
            "who confirmed the split: the person (human), the agent when the owner handed it "
            "this decision (agent), or both"
        ),
    )
    split.add_argument("--item", action="append", default=[], help="'Title|alias1,alias2'")
    split.add_argument("--existing", action="append", default=[], help="an already reserved FEAT")
    split.add_argument("--from-register", metavar="GROUP", help="every legacy item of this group")
    split.add_argument("--proposal", type=Path, help="split JSON from compile_feature.py split")
    split.add_argument("--group", default="", help="the group these features are worked under")
    split.add_argument("--goal", default="", help="one line on what the group is for")
    split.add_argument("--bo", action="append", default=[], help="business objectives served")
    split.add_argument(
        "--idea",
        action="append",
        default=[],
        help="the IDEA-<slug> brief this split comes from; its blocking questions must be closed",
    )
    split.add_argument(
        "--foundation",
        action="store_true",
        help="also reserve the project foundation feature as FEAT-000",
    )
    _decider(split)

    chg = _add(
        top,
        "change",
        "change an accepted feature: in place while untouched, else a nested CR inside it",
    )
    chg.add_argument(
        "--of",
        action="append",
        default=[],
        metavar="FEAT-NNN",
        help="a feature it changes; repeat it for several, which share one change request",
    )
    chg.add_argument("--was", help="a change of words: the words now; without --of, every feature")
    chg.add_argument("--now", help="with --was: the new words")
    chg.add_argument("--title", required=True, help="the change in one line")
    chg.add_argument("--why", default="", help="why the feature needs this change")
    _decider(chg)

    lab = _add(top, "label", "set a feature's milestone and tags (front matter only)")
    lab.add_argument("feat", help="FEAT-NNN")
    lab.add_argument(
        "--milestone", help="the milestone it is delivered in; a new one is added last"
    )
    lab.add_argument("--no-milestone", action="store_true", help="remove its milestone")
    lab.add_argument("--add", action="append", default=[], metavar="TAG", help="word or key:value")
    lab.add_argument("--remove", action="append", default=[], metavar="TAG")

    acc = _add(top, "accept-change", "accept a nested change request of a feature")
    acc.add_argument("--of", required=True, help="the feature: FEAT-NNN")
    acc.add_argument("--cr", required=True, help="its nested change request: CR-NNN")
    acc.add_argument("--by", choices=["human", "agent", "both"], required=True)

    bak = _add(top, "backup", "archive an authored artifact just before an accepted edit")
    bak.add_argument(
        "path", help="project-relative path, e.g. features/FEAT-001/FEAT-001.feature.md"
    )

    reg = _add(top, "register", "set registry cells (ownership checked)")
    reg.add_argument("key")
    reg.add_argument("--set", action="append", default=[], metavar="COLUMN=VALUE", dest="cells")

    tc = top.add_parser("concern", help="technical concerns (concern.md)").add_subparsers(
        dest="verb", required=True
    )
    tnew = _add(tc, "new", "raise a technical concern")
    tnew.add_argument("--title", required=True)
    tnew.add_argument("--kind", required=True, choices=concerns.KINDS)
    tnew.add_argument("--evidence", default="", help="what shows it: a measurement, a log")
    tnew.add_argument("--touches", action="append", default=[], help="feature it touches")
    tnew.add_argument("--raised-by", required=True, help="sw-start, sw-craft, review or a TASK id")
    tdec = _add(tc, "decide", "record the person's outcome for a concern")
    tdec.add_argument("id")
    tdec.add_argument("--outcome", required=True, choices=concerns.OUTCOMES)
    tdec.add_argument("--dec", default="", help="DEC-NNN; needed for task, feature and reject")
    tdec.add_argument("--why", default="", help="needed for defer")
    tpost = _add(tc, "postpone", "keep an open concern for the plan of the features it touches")
    tpost.add_argument("id")
    tpost.add_argument("--touches", action="append", default=[], help="feature it waits for")
    tpost.add_argument("--why", required=True, help="what the analysis cannot judge yet")
    tclose = _add(tc, "close", "close a decided concern once its work is done")
    tclose.add_argument("id")
    tclose.add_argument("--reason", default="")
    tlist = tc.add_parser("list", help="every concern by what it needs; writes nothing")
    for flag, kwargs in COMMON.items():
        tlist.add_argument(flag, **kwargs)
    return parser


def _who(ctx, args):
    return recordops.decision_fields(
        ctx,
        args.decided_by_role,
        args.decided_by_name,
        args.decided_by_account,
        args.evidence_kind,
        args.evidence_ref,
    )


def _build(ctx, args):
    """(plan, action, target) for the parsed command."""
    if args.noun == "q" and args.verb == "new":
        plan = recordops.question_new(
            ctx,
            args.title,
            args.affects,
            args.owner,
            args.due,
            args.raised_from,
            args.quote,
            args.why,
            args.option,
            args.default,
            not args.non_blocking,
            args.status,
            stage=args.stage,
            default_why=args.default_why,
        )
        return plan, "q-new", ctx.scope + ":" + plan.made[0]
    if args.noun == "q" and args.verb == "answer":
        plan = recordops.question_answer(
            ctx, args.id, args.answer, _who(ctx, args), args.amend, args.no_change
        )
        return plan, "q-answer", f"{ctx.scope}:{args.id}"
    if args.noun == "q" and args.verb == "stage":
        plan = recordops.question_stage(ctx, args.id, args.to, args.reason)
        return plan, "q-stage", f"{ctx.scope}:{args.id}"
    if args.noun == "q":
        plan = recordops.question_withdraw(ctx, args.id, args.reason)
        return plan, "q-withdraw", f"{ctx.scope}:{args.id}"
    if args.noun == "amend" and args.verb == "new":
        plan, identity = recordops.amendment_new(
            ctx, args.feat, args.quote, args.proposed, args.decision, args.source
        )
        return plan, "amend-new", f"{ctx.scope}:{identity}"
    if args.noun == "amend":
        outcome = "applied" if args.verb == "apply" else "rejected"
        plan = recordops.amendment_close(ctx, args.id, outcome, getattr(args, "reason", ""))
        return plan, f"amend-{args.verb}", f"{ctx.scope}:{args.id}"
    if args.noun == "dec":
        plan, identity = recordops.decision_new(
            ctx,
            args.title,
            args.affects,
            _who(ctx, args),
            args.decision,
            args.context,
            args.supersedes,
        )
        return plan, "dec-new", f"{ctx.scope}:{identity}"
    if args.noun == "concern" and args.verb == "new":
        plan = concerns.concern_new(
            ctx, args.title, args.kind, args.evidence, args.touches, args.raised_by
        )
        return plan, "concern-new", f"{ctx.scope}:{plan.made[0]}"
    if args.noun == "concern" and args.verb == "decide":
        plan = concerns.concern_decide(ctx, args.id, args.outcome, args.dec, args.why)
        return plan, "concern-decide", f"{ctx.scope}:{args.id}"
    if args.noun == "concern" and args.verb == "postpone":
        plan = concerns.concern_postpone(ctx, args.id, args.touches, args.why)
        return plan, "concern-postpone", f"{ctx.scope}:{args.id}"
    if args.noun == "concern" and args.verb == "close":
        plan = concerns.concern_close(ctx, args.id, args.reason)
        return plan, "concern-close", f"{ctx.scope}:{args.id}"
    if args.noun == "change":
        words = (args.was or "", args.now or "") if args.was or args.now else None
        plan, kind = recordops.change_of(
            ctx, args.of, args.title, args.why, _who(ctx, args), words=words
        )
        return plan, f"change-{kind}", ", ".join(plan.made)
    if args.noun == "accept-change":
        plan = recordops.accept_change(ctx, args.of, args.cr, args.by)
        return plan, "accept-change", args.cr
    if args.noun == "reserve" and args.verb == "feat":
        plan = recordops.reserve_features(ctx, args.item)
        return plan, "reserve-feat", ", ".join(plan.made)
    if args.noun == "accept-split":
        items, existing = list(args.item), list(args.existing)
        if args.proposal:
            from kitlib import compile as compiler

            items += compiler.proposal_items(json.loads(args.proposal.read_text(encoding="utf-8")))
        if args.from_register:
            more_items, more_existing = recordops.register_group(ctx, args.from_register)
            items += more_items
            existing += more_existing
        plan = recordops.accept_split(
            ctx,
            items,
            existing,
            args.group,
            {**_who(ctx, args), "confirmed_by": args.by},
            args.bo,
            args.foundation,
            args.idea or None,
            args.goal,
        )
        return plan, "accept-split", ", ".join(plan.made)
    cells = {}
    for pair in args.cells:
        name, _, value = pair.partition("=")
        cells[name.strip()] = value.strip()
    if not cells:
        raise recordops.RecordError("register needs --set COLUMN=VALUE")
    unknown = set(cells) - set(schema.REGISTRY_COLUMNS[1:])
    if unknown:
        raise recordops.RecordError(f"unknown registry columns: {sorted(unknown)}")
    denied = set(cells) - rtm.REGISTRY_OWNERS.get(args.skill, set())
    if denied:
        raise rtm.OwnershipError(f"{args.skill} does not own registry columns: {sorted(denied)}")
    return recordops.register(ctx, args.key, cells), "register", args.key


def _backup(root, scope, args):
    base = workspace.scope_dir(root, scope)
    if args.dry_run:
        print(f"plan:\n  back up {args.path} under .metadata/run/history/")
        return 0
    target = ingest_impact.backup(base, args.path)
    print(f"done:\n  {target.relative_to(base)}")
    return 0


@live.fresh_after
def main(argv=None):
    args = _parser().parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise recordops.RecordError("no workspace; run the sw-start workspace setup first")
        scope = workspace.resolve(root, args.scope, None, cwd, True)
        if args.noun == "backup":
            return _backup(root, scope, args)
        if args.noun == "label":
            from kitlib import labels

            if args.milestone and args.no_milestone:
                raise recordops.RecordError("give --milestone or --no-milestone, not both")
            base = workspace.scope_dir(root, scope)
            feat = args.feat.split(":")[-1]
            result = labels.set_labels(
                base, feat, args.milestone, args.no_milestone, args.add, args.remove, args.dry_run
            )
            if result["changed"] and not args.dry_run:
                for kind in ("features", "scopes"):
                    dataformat.refresh(root, kind, scope)
            print(json.dumps(result, indent=1))
            return 0
        if args.noun == "concern" and args.verb == "list":
            print(json.dumps(concerns.listing(workspace.scope_dir(root, scope)), indent=1))
            return 0
        if args.noun == "regroup":
            moved = recordops.regroup(recordops.Ctx(root, scope, args.skill), args.feat, args.group)
            print(json.dumps(moved))
            return 0
        ctx = recordops.Ctx(root, scope, args.skill)
        plan, action, target = _build(ctx, args)
        warnings = [] if args.dry_run else recordops.execute(ctx, plan, action, target)
        if not args.dry_run and action == "accept-split" and ids.FOUNDATION_FEAT in plan.made:
            # The foundation feature exists as soon as its split is accepted.
            foundation.create_feature(ctx.base, scope, ids.FOUNDATION_FEAT, _here)
            plan.summary.append(f"create the {ids.FOUNDATION_FEAT} feature in group foundation")
        if not args.dry_run:
            for kind in ("records", "registry"):
                dataformat.refresh(root, kind, scope)
        result = {
            "dry_run": args.dry_run,
            "made": plan.made,
            "plan": plan.summary,
            "warnings": warnings,
        }
        if args.format == "json":
            print(json.dumps(result, indent=1))
        else:
            print(("plan:" if args.dry_run else "done:") + "\n  " + "\n  ".join(plan.summary))
            for line in warnings:
                print(f"warning: {line}", file=sys.stderr)
        return 0
    except rtm.OwnershipError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 4
    except (recordops.AskError, workspace.AskUser) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3
    except (recordops.RecordError, ValueError, OSError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
