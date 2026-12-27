#!/usr/bin/env python3
"""Say what comes after a station: continue to the next skill, confirm, or stop for the user.

Run it as the last step of every station, after maintenance and the checkpoint. When the chain
ends (done or stop), the answer also carries a `menu` and one `ask`: implement now or later
after sw-forge, plan or craft on after sw-craft, and a hand-back to the skill that owns a problem
found in an earlier step (kitlib/handoff.py `suggest`):

    handoff.py next --cwd <project> [--item FEAT-001] [--done sw-craft] [--until review]

The answer is JSON read from saved files (the lifecycle board), so any skill in any state gets
the same answer. It rebuilds a stale graph (bounded maintenance) and otherwise writes nothing:
no approval, no lifecycle transition, no Jira.

Exit codes: 0 answer printed (read "mode"), 2 usage or unreadable data, 3 scope or item unknown
or ambiguous.
"""

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import argparse  # noqa: E402
import json  # noqa: E402

from kitlib import graph, graph_query, handoff, live, paths, workspace  # noqa: E402

SKILLS = (
    "sw-start",
    "sw-craft",
    "sw-craft",
    "sw-craft",
    "sw-craft",
    "sw-craft",
    "sw-forge",
    "sw-ship",
)


def _say(answer: dict) -> str:
    """One plain line for the user; the hand-off itself is not a question under flow: auto."""
    if answer.get("menu") and answer.get("ask") and answer["mode"] in ("done", "stop"):
        # The menu's question says it all; a "Say forge" line beside it would contradict it.
        return answer["ask"]
    return _line(answer)


def _line(answer: dict) -> str:
    mode = answer["mode"]
    if mode == "continue":
        first = " (submitting finished drafts first; not approval)" if answer["transitions"] else ""
        return f"→ {answer['next_skill']} for {', '.join(answer['items']) or 'the scope'}{first}"
    if mode == "confirm":
        return answer["ask"]
    if mode == "done":
        return answer.get("say") or (
            "Done: feature, plan, tasks and agent prompts are delivered as Markdown."
        )
    if mode == "stop" and answer.get("menu"):
        first = answer["menu"][0]
        return f"{answer['reason']} Menu: {first['label']}" + (
            f" ({len(answer['menu']) - 1} more)" if len(answer["menu"]) > 1 else ""
        )
    return "Paused: " + answer["reason"]


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    nxt = sub.add_parser("next", help="decide the step after a station")
    nxt.add_argument("--cwd", default=".")
    nxt.add_argument("--scope")
    nxt.add_argument("--item", help="named feature; omit for the whole scope")
    nxt.add_argument("--done", choices=SKILLS, help="the skill that just finished")
    nxt.add_argument(
        "--until",
        choices=list(handoff.STATION_ORDER),
        help="the user asked to stop after this station",
    )
    nxt.add_argument("--flow", choices=["auto", "guided", "step"], help="override for this run")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            print(json.dumps({"mode": "stop", "reason": "no workspace; run sw-start"}, indent=2))
            return 0
        scope = workspace.resolve(root, args.scope, args.item, cwd, False)
        store = graph_query.Store(root, scope)
        freshness = store.freshness()
        if freshness != "fresh":
            graph.build(root, scope)
            store = graph_query.Store(root, scope)
        rules = workspace.governance(root, scope)
        flow = args.flow or rules["flow"]
        item = args.item
        if item and item.split(":")[-1].startswith("CR-"):
            # A change is worked on under its feature.
            found = paths.find_cr(workspace.scope_dir(root, scope), item.split(":")[-1])
            item = f"{scope}:{found[0]}" if found else item
        rows = graph_query.board(store, item) if item else graph_query.board(store)
        rows = handoff.annotate(root, scope, rows)
        answer = handoff.decide(
            rows,
            flow=flow,
            done=args.done,
            until=args.until,
            named=bool(args.item),
        )
        answer = handoff.suggest(answer, rows, workspace.scope_dir(root, scope))
        answer["scope"] = scope
        answer["say"] = _say(answer)
        print(json.dumps(answer, indent=2, sort_keys=True))
        return 0
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 3
    except graph_query.QueryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return exc.code
    except (OSError, ValueError, KeyError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
