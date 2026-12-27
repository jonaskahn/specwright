#!/usr/bin/env python3
"""Say which agent works on what, so the person and every other agent can see it.

    agents.py working <ITEM>... --cwd <project> [--skill sw-forge] [--doing "planning the tasks"]
    agents.py done    <ITEM>... --cwd <project> [--skill sw-forge] [--doing "plan complete"]
    agents.py now     --cwd <project> [--json]
    agents.py rules   --skill sw-craft --cwd <project>

`working` notes that this agent started on the items; `done` notes that it finished them
(finish.py already writes `done` for a station's items, so call it only for work that ends
without finish.py). `now` lists the other agents seen lately: what each works on and its last
step. Nothing locks: the notes only report, and the person decides who carries on.

`rules` prints what the skill reads first (kernel.md, station.md ...) in one answer; in the
`agents` audience without the parts that do not apply (kitlib/reading.py).

The agent's name comes from SPECWRIGHT_AGENT (set it to any short name: claude-code, codex,
gemini-cli...); without it a few known hosts are recognised, else the name is "agent".

Exit codes: 0 done, 2 usage or unreadable workspace.
"""

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import argparse  # noqa: E402
import json  # noqa: E402

from kitlib import activity, audience, live, reading, workspace  # noqa: E402


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, text in (
        ("working", "note that this agent started on the items"),
        ("done", "note that this agent finished the items"),
    ):
        cmd = sub.add_parser(name, help=text)
        cmd.add_argument("items", nargs="*", metavar="ITEM")
        cmd.add_argument("--skill", default="", help="the skill doing the work")
        cmd.add_argument("--doing", default="", help="a few words: what, not how")
    now = sub.add_parser("now", help="who else works on what")
    now.add_argument("--json", action="store_true")
    read = sub.add_parser("rules", help="what a skill reads first, for this audience")
    read.add_argument("--skill", required=True, choices=sorted(reading.FILES))
    for cmd in sub.choices.values():
        cmd.add_argument("--cwd", default=".")
        cmd.add_argument("--scope", help="the project; needed at a program root")
    return parser


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace; run sw-start")
        first = (getattr(args, "items", None) or [None])[0]
        scope = workspace.resolve(root, args.scope, first, cwd, False)
        base = workspace.scope_dir(root, scope)
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (ValueError, OSError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.command == "rules":
        print(reading.rules(args.skill, audience.of(base)), end="")
        return 0
    me = activity.who()
    if args.command == "now":
        rows = activity.agents(activity.read(base, 2 * activity.KEEP))
        if args.json:
            print(json.dumps({"me": me, "agents": rows}, indent=1, sort_keys=True))
        else:
            others = activity.describe(rows, me)
            print(f"You are {me}.")
            print("\n".join(others) if others else "No other agent is working here.")
        return 0
    notes = activity.mark(base, scope, args.command, args.items, args.skill, args.doing)
    for entry in notes:
        print(f"{entry['who']} {entry['verb']} {entry.get('item') or scope}")
    live.after_script(argv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
