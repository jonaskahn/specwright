#!/usr/bin/env python3
"""Who you are to Specwright: the person named on every change, sign-off and history line.

    identity.py show [--cwd DIR] [--json]     who the kit names now, and from where
    identity.py suggest [--cwd DIR]           what git says (a username and a name), saved nowhere
    identity.py set --username U [--name N]   save ~/.specwright/identity.json on this machine
    identity.py set --from-git                save what `suggest` shows

The file lives on each person's machine, never in the spec, and holds no email. Order of
lookup, first hit wins: SPECWRIGHT_USER, the repository's own git identity when it differs
from the global one, ~/.specwright/identity.json, global git (unconfirmed), the OS user
(unconfirmed). See kitlib/identity.py.

Exit codes: 0 done, 2 invalid request.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_here = Path(__file__).resolve()
sys.path.insert(0, str(_here.parent))

from kitlib import identity  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    show = sub.add_parser("show", help="who the kit names now")
    show.add_argument("--cwd", default=".")
    show.add_argument("--json", action="store_true")
    hint = sub.add_parser("suggest", help="what git says, saved nowhere")
    hint.add_argument("--cwd", default=".")
    put = sub.add_parser("set", help="save the identity on this machine")
    put.add_argument("--username")
    put.add_argument("--name", default="")
    put.add_argument("--from-git", action="store_true", help="save what suggest shows")
    put.add_argument("--cwd", default=".")
    args = parser.parse_args(argv)

    cwd = Path(args.cwd).resolve()
    if args.cmd == "show":
        person = identity.current(cwd)
        data = {**person.as_dict(), "file": str(identity.path()), "via": identity.via()}
        if args.json:
            print(json.dumps(data, indent=1, sort_keys=True))
        else:
            state = "confirmed" if person.confirmed else "unconfirmed: run identity.py set"
            print(f"{person.name} ({person.username}) · from {person.source} · {state}")
            if person.note:
                print(f"note: {person.note}")
        return 0
    if args.cmd == "suggest":
        print(json.dumps(identity.suggest(cwd), indent=1, sort_keys=True))
        return 0
    if args.from_git:
        guess = identity.suggest(cwd)
        username, name, source = guess["username"], guess["name"], guess["source"]
        if guess["source"] != "git":
            print("error: git has no user.name or user.email; give --username", file=sys.stderr)
            return 2
    else:
        username, name, source = args.username or "", args.name, "file"
    try:
        saved = identity.save(username, name, source)
    except identity.IdentityError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps({"saved": str(identity.path()), **saved}, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
