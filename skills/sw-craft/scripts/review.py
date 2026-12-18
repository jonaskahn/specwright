#!/usr/bin/env python3
"""Accept a draft in plain words, or verify and promote it on formal sign-off evidence.

`accept` is the default path: it records the owner's acceptance bound to the draft hash and needs
no approver or URL, so it works only when the project's sign-off is optional. `verify` and
`promote` check a configured approver's evidence and apply whatever the sign-off setting.

Exit codes: 0 valid, 2 invalid evidence or usage. `promote` and `accept` write the draft.
"""

from __future__ import annotations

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
    frontmatter,
    fsio,
    hashing,
    identity,
    increment,
    live,
    paths,
    recap,
    review,
    taskdoc,
    workspace,
)


def _require_debate(args):
    """Finalize needs a passing independent review of this exact draft (debate.py check).

    Both finalize paths call this: the owner's plain accept and a formal-sign-off promotion.
    Only a recorded owner reason (`--skip-debate "<reason>"`) replaces the passing check.
    No feature skips review: at `depth: light` (and sign-off optional) one critic reviews it,
    and that review must pass like the full one.

    Returns the owner's skip note when it replaces the check, else None. The caller records it
    with `_record_skip` once nothing else can refuse, so a refused finalize writes nothing.
    """
    sys.path.insert(0, str(_here))
    import debate

    feat = args.draft.name.split(".")[0]
    base = paths.base_of(args.draft)
    result = debate.check(base, feat)
    if result["finalizable"]:
        return None
    if args.skip_debate:
        return f"Skipped by the owner before finalize: {args.skip_debate}"
    reasons = "; ".join(result["findings"][:3]) or "open blocker findings"
    started = (paths.review_dir(base, feat) / f"{feat}.debate.md").is_file()
    if not started and _light(base, getattr(args, "scope_id", None)):
        hint = f"light depth: run one critic, debate.py brief and start --feat {feat}"
    else:
        hint = f"debate.py check --feat {feat}"
    raise review.ApprovalError(f"not finalizable: {reasons} ({hint})")


def _record_skip(args, note):
    """Keep the owner's reason in the debate record, which the checkpoint commits."""
    sys.path.insert(0, str(_here))
    import debate

    feat = args.draft.name.split(".")[0]
    base = paths.base_of(args.draft)
    path = paths.review_dir(base, feat) / f"{feat}.debate.md"
    if not path.is_file():
        debate.start(base, feat, "same-session")
    text = path.read_text(encoding="utf-8")
    fsio.atomic_write(path, text.rstrip() + f"\n\n{note}\n")
    print(json.dumps({"warning": note}), file=sys.stderr)


def _base_of(draft):
    """The project folder that holds the draft's records."""
    return paths.base_of(draft)


def _require_no_open_questions(args):
    """Nothing open reaches the tasks: refuse the accept while a blocking question names it."""
    feat = args.draft.name.split(".")[0]
    base = _base_of(args.draft)
    # `--scope-id` is the qualified item (`RS:FEAT-001`); questions are filed under the scope.
    found = blockers.blocking_questions(base, args.scope_id.split(":", 1)[0], feat)
    if found:
        names = ", ".join(qid for qid, _ in found[:5])
        raise review.ApprovalError(
            f"{feat} has open blocking questions ({names}); answer them, then show the hash again"
        )


def _light(base, scope: str | None = None) -> bool:
    """True when the project runs light depth with optional sign-off (one critic reviews)."""
    try:
        root = workspace.find_root(base)
        if root is None:
            return False
        # `--scope-id` is the qualified item (`REF:FEAT-001`): governance is the project's.
        scope = scope.split(":", 1)[0] if scope else None
        gov = workspace.governance(root, scope or workspace.resolve(root, None, None, base, True))
    except (OSError, ValueError, workspace.WorkspaceError, workspace.AskUser):
        return False
    return gov.get("depth") == "light" and gov.get("signoff") == "optional"


def _tasks_with(base, feat, by) -> dict:
    """One accept covers the feature and the tasks written in it: confirm them when fresh."""
    if not taskdoc.exists(base, feat):
        return {"tasks": "none yet"}
    if chain.tasks_freshness(base, feat) != "fresh":
        return {"tasks": "stale: update them, chain.py tasks-stamp, then chain.py confirm"}
    chain.confirm_tasks(base, feat, by)
    recap.stamp_feature(base, feat)
    return {"tasks": "confirmed"}


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["accept", "verify", "promote"])
    parser.add_argument("--draft", type=Path, required=True)
    parser.add_argument(
        "--by",
        choices=["human", "agent", "both"],
        default="human",
        help="who confirmed: the person said yes (human), the agent decided alone (agent), both",
    )
    parser.add_argument("--scope-id", required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--author", help="the approver's account ID (verify, promote)")
    parser.add_argument("--role", help="the approver's role in the manifest (verify, promote)")
    parser.add_argument("--name", help="the approver's name in the manifest (verify, promote)")
    parser.add_argument("--url", help="evidence URL (verify, promote)")
    parser.add_argument(
        "--kind", choices=sorted(review.KINDS), help="evidence kind (verify, promote)"
    )
    parser.add_argument(
        "--hash",
        help="accept only if the draft still has this hash, as shown in the batch table (accept)",
    )
    parser.add_argument("--body", default="")
    parser.add_argument(
        "--skip-debate",
        metavar="REASON",
        help=(
            "finalize without a passing independent review; the reason is recorded "
            "(accept, promote)"
        ),
    )
    parser.add_argument(
        "--session-ref", default="", help="chat or meeting evidence: session or minutes reference"
    )
    args = parser.parse_args(argv)
    try:
        if args.command in ("accept", "promote"):
            increment.guard(paths.base_of(args.draft), args.draft.name.split(".")[0], "re-accept")
        if args.command == "accept":
            if args.hash:
                now = hashing.draft_hash(args.draft.read_text(encoding="utf-8"))
                if not now.removeprefix("sha256:").startswith(args.hash.removeprefix("sha256:")):
                    raise review.ApprovalError(
                        f"the draft changed since it was shown (now {hashing.short(now)}); "
                        "review it again before accepting"
                    )
            skip_note = _require_debate(args)
            _require_no_open_questions(args)
            base = paths.base_of(args.draft)
            feat = args.draft.name.split(".")[0]
            identity.require_confirmed(
                workspace.signoff_mode(base), f"accepting the feature of {feat}", base
            )
            updated = review.accept(args.draft, args.scope_id, args.manifest)
            if skip_note:
                _record_skip(args, skip_note)
            stamp = chain.feature_stamp(base, feat, frontmatter.parse(updated).fm or {})
            signed = identity.stamp(args.by, base)
            updated = frontmatter.update(updated, {"confirmed_by": signed, **stamp})
            updated = frontmatter.update(updated, {recap.KEY: recap.build(args.draft, updated)})
            fsio.atomic_write(args.draft, updated)
            digest = hashing.short(hashing.draft_hash(updated))
            result = {
                "status": "ready-to-publish",
                "accepted": True,
                "sha256": digest,
                "confirmed_by": args.by,
                "accepted_by": identity.words(signed),
            }
            result.update(_tasks_with(base, feat, args.by))
            print(json.dumps(result))
            return 0
        missing = [f for f in ("author", "role", "name", "url", "kind") if not getattr(args, f)]
        if missing:
            parser.error("verify and promote need " + ", ".join("--" + f for f in missing))
        evidence = review.Evidence(
            args.kind,
            args.author,
            args.url,
            args.body,
            role=args.role,
            name=args.name,
            session_ref=args.session_ref,
        )
        result = review.verify_evidence(
            args.draft.read_text(encoding="utf-8"), args.scope_id, args.manifest, evidence
        )
        if args.command == "promote":
            updated = review.promote(args.draft, args.scope_id, args.manifest, evidence)
            # Formal sign-off replaces the URL, not the independent review: promotion obeys the
            # same debate gate as accept, or the owner's recorded skip reason. It runs after the
            # promotion checks pass, so a refused promotion writes nothing.
            skip_note = _require_debate(args)
            if skip_note:
                _record_skip(args, skip_note)
            fsio.atomic_write(args.draft, updated)
        print(json.dumps(result))
        return 0
    except (review.ApprovalError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
