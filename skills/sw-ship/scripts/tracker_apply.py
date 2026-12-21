#!/usr/bin/env python3
"""Carry out a confirmed per-level publish plan on GitHub or GitLab, and record any tracker.

    tracker_apply.py ops    --feat FEAT-001 --level feature --confirm "..."
    tracker_apply.py apply  --feat FEAT-001 --level feature --confirm "..."   (gh or glab)
    tracker_apply.py record --feat FEAT-001 --level feature --confirm "..." --run <run>
                            --key REF:FEAT-001=acme/shop#45

`ops` prints the exact operations (title, Markdown body, labels, parent, priority) for a session
MCP tool to run, and writes an INTENT line for each one in the write log under a new `run`.
`record --run` writes the RESULT line of each operation whose key it gets; an operation left
without a key keeps its open INTENT: it may or may not have landed. `apply` runs the operations
through `gh` or `glab`, one at a time, with an INTENT before and a RESULT after each call;
before a create it searches for the item's hidden marker and stops if it already exists; an
unknown result stops the run and is never retried. `record` writes the registry and RTM rows
once every remote write is done; `apply` records by itself. `record` without `--run` only
records keys that exist already (no remote call was made). Each command first recomputes the
plan from the files and refuses a token that no longer matches it.

Exit codes: 0 done, 1 token does not match the plan, 2 blocked or usage, 3 remote failure.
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

from kitlib import live, miniyaml, paths, publish, tracker, tracker_cli, writelog  # noqa: E402


class Refused(ValueError):
    pass


def _plan(args):
    ctx = publish.context(Path(args.root).resolve(), args.feat, args.scope)
    errors = publish.preconditions(ctx)
    if errors:
        raise publish.PublishError("; ".join(errors))
    levels = publish.confirmed_levels(ctx, args.level)
    if not publish.confirmed(args.confirm or "", levels):
        raise Refused(
            f"the token does not match the current plan (now {levels['short_hash']}); "
            "show the dry-run again and ask for a fresh yes"
        )
    manifest = miniyaml.loads((ctx.base / "project.yaml").read_text(encoding="utf-8"))
    return ctx, levels, tracker.of(manifest)


def operations(ctx, levels) -> list[dict]:
    ops = []
    for row in levels["rows"]:
        title, body = publish.content(ctx.base, row)
        ops.append(
            {
                "id": row["id"],
                "level": row["level"],
                "action": row["action"],
                "key": row.get("key"),
                "type": row["type"],
                # Only a create names a parent: an update never moves a published item.
                "parent": row.get("parent") if row["action"] == "create" else None,
                "keeps": row.get("keeps"),
                "labels": row.get("labels", []),
                "priority": row.get("priority"),
                "blocked_by": row.get("blocked_by", []),
                "title": title,
                "body": body,
            }
        )
    return ops


def apply(ctx, levels, found, runner=None) -> dict[str, str]:
    """Run the operations in order; return item → key for every one that succeeded."""
    remote = tracker_cli.adapter(found, runner)
    if runner is None and not remote.run.available():
        raise Refused(f"{remote.run.cli} is not installed; use a session MCP tool with `ops`")
    log = ctx.base / paths.WRITE_LOG
    run = writelog.new_run_id()
    keys: dict[str, str] = {}
    for serial, op in enumerate(operations(ctx, levels), 1):
        parent = op["parent"]
        if op["action"] == "create":
            existing = remote.find(op["id"])
            if existing:
                raise Refused(
                    f"{op['id']} already exists as {', '.join(existing)}; record that key "
                    "(`record --key`) instead of creating it again"
                )
        target = op["key"] or op["id"]
        writelog.intent(
            log, run, serial, "sw-ship", op["action"], target, f"plan={levels['short_hash']}"
        )
        try:
            if op["action"] == "create":
                keys[op["id"]] = remote.create(op, op["title"], op["body"], parent)
            else:
                remote.update(op, op["key"], op["title"], op["body"])
                keys[op["id"]] = op["key"]
        except tracker_cli.CliError as exc:
            if exc.sent:
                # Unknown outcome: never retried; the next run searches for the marker first.
                writelog.result(
                    log, run, serial, "error", "ambiguous" if "timed out" in str(exc) else "failed"
                )
            raise
        writelog.result(log, run, serial, "ok", keys[op["id"]])
        if op["blocked_by"]:
            serial += 1000  # a separate, logged write for the blocking links
            writelog.intent(
                log, run, serial, "sw-ship", "block", keys[op["id"]], ",".join(op["blocked_by"])
            )
            added = remote.block(keys[op["id"]], op["blocked_by"])
            writelog.result(log, run, serial, "ok", ",".join(added) or "none new")
    return keys


def log_intents(ctx, levels, ops) -> str:
    """One INTENT per operation a session tool will run; returns the run id `record` closes."""
    log = ctx.base / paths.WRITE_LOG
    run = writelog.new_run_id()
    for serial, op in enumerate(ops, 1):
        writelog.intent(
            log, run, serial, "sw-ship", op["action"], op["id"], f"plan={levels['short_hash']}"
        )
    return run


def log_results(ctx, run: str, keys: dict[str, str]) -> None:
    """The RESULT of each open INTENT of `run` whose item now has a key."""
    log = ctx.base / paths.WRITE_LOG
    open_ops = {
        e.fields[2]: e.op
        for e in writelog.unfinished(log)
        if e.run == run and e.fields[:1] == ["sw-ship"] and len(e.fields) > 2
    }
    if not open_ops:
        raise Refused(f"run {run} has no open operation in the write log")
    for item, key in keys.items():
        if item in open_ops:
            writelog.result(log, run, open_ops[item], "ok", key)


@live.fresh_after
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["ops", "apply", "record"])
    parser.add_argument("--root", default=".")
    parser.add_argument("--feat", required=True)
    parser.add_argument("--scope")
    parser.add_argument("--level", required=True, choices=publish.LEVELS)
    parser.add_argument("--confirm", required=True, help="the PUBLISH line the user said yes to")
    parser.add_argument("--key", action="append", default=[], help="record: ITEM=KEY")
    parser.add_argument("--run", help="record: the run id `ops` printed")
    args = parser.parse_args(argv)
    try:
        ctx, levels, found = _plan(args)
        if args.command == "ops":
            ops = operations(ctx, levels)
            print(
                json.dumps(
                    {
                        "tracker": found.kind,
                        "place": found.place,
                        "run": log_intents(ctx, levels, ops),
                        "operations": ops,
                    },
                    indent=2,
                )
            )
            return 0
        if args.command == "apply":
            if found.kind == "jira":
                raise Refused("Jira is written through the session jira tool; then `record`")
            keys = apply(ctx, levels, found)
        else:
            keys = {}
            for pair in args.key:
                item, _, key = pair.partition("=")
                if not tracker.key_pattern(found.kind).match(key.strip()):
                    raise Refused(f"{key} is not a {found.kind} key")
                keys[item.strip()] = key.strip()
            unknown = set(keys) - {row["id"] for row in levels["rows"]}
            if unknown:
                raise Refused(f"not in this plan: {', '.join(sorted(unknown))}")
            if args.run:
                log_results(ctx, args.run, keys)
        written = publish.record_levels(ctx.base, levels, keys, levels["draft_hash"])
        print(json.dumps({"tracker": found.kind, "recorded": written}, indent=2))
        return 0
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1 if "token" in str(exc) else 2
    except tracker_cli.CliError as exc:
        print(f"remote: {exc}", file=sys.stderr)
        return 3
    except (publish.PublishError, tracker.TrackerError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
