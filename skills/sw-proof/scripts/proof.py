#!/usr/bin/env python3
"""Manual test cases for testers, from accepted features. Runs only when the person asks.

    proof.py format [set csv|json]            the locked hand-off format (project.yaml)
    proof.py scope  --feat FEAT-NNN | --group G
                                              what to cover: criteria, rules, NFRs, edge cases,
                                              UI states; existing cases and whether they are stale
    proof.py check  --feat FEAT-NNN           hold the cases to the feature; coverage per item
    proof.py stamp  --feat FEAT-NNN           bind the cases to the feature text they come from
    proof.py render --feat FEAT-NNN | --group G | --all
                                              write the hand-off files in the locked format
    proof.py status                           every feature with cases: count, coverage, stale

The cases are written by the agent in `work/<group>/FEAT-NNN/tests/FEAT-NNN.proof.json`
(kitlib/proof.py has the shape). This script never runs a test and never edits a feature.
Exit codes: 0 ok, 1 findings or refused, 2 usage or unreadable workspace.
"""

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

import argparse  # noqa: E402
import json  # noqa: E402

from kitlib import audience, chain, groups, live, paths, proof, workspace  # noqa: E402


class Refused(ValueError):
    """Understood, but not allowed now (exit 1)."""


def _features(base: Path, args) -> list[str]:
    if getattr(args, "all", False):
        return sorted(
            f
            for g in groups.names(base)
            for f in groups.features(base, g)
            if chain.feature_state(base, f)["feature"]["state"] == "confirmed"
        )
    if getattr(args, "group", None):
        if args.group not in groups.names(base):
            raise ValueError(f"no group {args.group!r}; groups: {', '.join(groups.names(base))}")
        return groups.features(base, args.group)
    if getattr(args, "feat", None):
        return [ids_bare(args.feat)]
    raise Refused("name what to cover: --feat FEAT-NNN or --group <name>")


def ids_bare(value: str) -> str:

    return value.split(":")[-1]


def _accepted(base: Path, feat: str) -> bool:
    return chain.feature_state(base, feat)["feature"]["state"] == "confirmed"


def cmd_format(root, scope, base, args) -> dict:
    if args.action == "set":
        if not args.value:
            raise ValueError("format set needs csv or json")
        proof.set_format(base, args.value)
    return {"scope": scope, "format": proof.format_of(base)}


def cmd_scope(root, scope, base, args) -> dict:
    items = []
    for feat in _features(base, args):
        if not paths.feature_doc(base, feat).is_file():
            items.append({"feature": feat, "ready": False, "why": "no feature yet"})
            continue
        if not _accepted(base, feat) and not args.draft:
            items.append({"feature": feat, "ready": False, "why": "the feature is not accepted"})
            continue
        need = proof.basis(base, feat)
        existing = proof.load(base, feat)
        items.append(
            {
                "feature": feat,
                "ready": True,
                "file": proof.source_path(base, feat).relative_to(base).as_posix(),
                "existing_cases": len((existing or {}).get("cases") or []),
                "stale": proof.stale(base, feat, existing) if existing else False,
                "cover": need,
            }
        )
    return {"scope": scope, "format": proof.format_of(base), "items": items}


def cmd_check(root, scope, base, args) -> dict:
    reports = [proof.findings(base, feat) for feat in _features(base, args)]
    return {"scope": scope, "reports": reports, "ok": not any(r["findings"] for r in reports)}


def cmd_stamp(root, scope, base, args) -> dict:
    feat = ids_bare(args.feat)
    proof.stamp(base, feat)
    return {"feature": feat, "stamped": True}


def cmd_render(root, scope, base, args) -> dict:
    feats = _features(base, args)
    failing = [r for r in (proof.findings(base, f) for f in feats) if r["findings"]]
    failing = [r for r in failing if r["cases"]]  # a feature with no cases is skipped, not failed
    if failing and not args.force:
        names = ", ".join(r["feature"] for r in failing)
        raise Refused(f"cases with findings: {names}; run proof.py check and fix them first")
    fmt = proof.format_of(base)
    combined = None
    if fmt and args.group:
        combined = paths.group_dir(base, args.group) / f"{args.group}{proof.SUFFIX}.{fmt}"
    elif fmt and args.all:
        combined = base / paths.WORK / f"all{proof.SUFFIX}.{fmt}"
    written = proof.render(base, feats, combined)
    live.refresh_if_shown(root, scope)
    return {
        "scope": scope,
        "format": fmt,
        "written": [p.relative_to(base).as_posix() for p in written],
    }


def cmd_status(root, scope, base, args) -> dict:
    rows = []
    for feat in proof.features_with_cases(base):
        report = proof.findings(base, feat)
        rows.append(
            {
                "feature": feat,
                "cases": report["cases"],
                "criteria": report.get("criteria"),
                "stale": report.get("stale", False),
                "findings": len(report["findings"]),
            }
        )
    return {"scope": scope, "format": proof.format_of(base), "features": rows}


COMMANDS = {
    "format": cmd_format,
    "scope": cmd_scope,
    "check": cmd_check,
    "stamp": cmd_stamp,
    "render": cmd_render,
    "status": cmd_status,
}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name, text, pick=True):
        cmd = sub.add_parser(name, help=text)
        cmd.add_argument("--cwd", default=".")
        cmd.add_argument("--scope")
        if pick:
            cmd.add_argument("--feat", help="one feature: FEAT-NNN")
            cmd.add_argument("--group", help="every feature of one group")
        return cmd

    fmt = add("format", "show or lock the hand-off format", pick=False)
    fmt.add_argument("action", nargs="?", choices=["show", "set"], default="show")
    fmt.add_argument("value", nargs="?", choices=list(proof.FORMATS))
    scope = add("scope", "what the cases must cover")
    scope.add_argument("--draft", action="store_true", help="also a feature not accepted yet")
    add("check", "hold the cases to the feature")
    stamp = add("stamp", "bind the cases to the current feature text", pick=False)
    stamp.add_argument("--feat", required=True)
    render = add("render", "write the hand-off files")
    render.add_argument("--all", action="store_true", help="every accepted feature")
    render.add_argument("--force", action="store_true", help="also with findings (say so)")
    add("status", "every feature with cases", pick=False)
    return parser


@live.fresh_after
def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace; run sw-start first")
        item = getattr(args, "feat", None)
        scope = workspace.resolve(root, args.scope, item, cwd, args.command not in ("status",))
        base = workspace.scope_dir(root, scope)
        refused = audience.refusal(base, "proof")
        if refused:
            raise Refused(refused)
        result = COMMANDS[args.command](root, scope, base, args)
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=1, ensure_ascii=False))
    if args.command == "check" and not result["ok"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
