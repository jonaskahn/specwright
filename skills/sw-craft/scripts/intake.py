#!/usr/bin/env python3
"""Import all material in small batches, understand each, keep what was learned.

    intake.py preflight PATH...            the whole corpus, nothing read or written: type,
                                           size, duplicates, route, converter, refusals,
                                           estimated tokens, the profile's predictions
    intake.py plan PATH... [--budget N]    batches under the token budget (default 40000):
                                           maps, then a spread sample, then the rest by
                                           folder; a later plan adds only new or changed files
    intake.py next                         the batch to work on and the step it needs
    intake.py import [--batch N]           import one batch (to_md.py, secrets_scan.py,
                                           store.py); reading it is the agent's step
    intake.py template [--batch N]         the understanding JSON to fill, with predictions
                                           (filing mode leaves out what rules file)
    intake.py record FILE                  store the understanding of one batch, learn rules,
                                           rebuild the map; a proposed category is held for you;
                                           its claims become a candidates file in the same step
    intake.py category list | add NAME --meaning M | confirm NAME [--meaning M]
                     | rename NAME --into NEW | merge NAME --into OTHER | reject NAME
    intake.py map                          rebuild analysis/material/MAP.md
    intake.py status

Common: --cwd <project> [--scope S]. The profile lives in .metadata/material/; the map is
generated (kitlib/material.py). The map is a picture of the material, never requirements;
claims captured in the same read are raw candidates, checked by `candidates.py check`.
Exit codes: 0 done, 1 something waits for a decision, 2 usage or data error.
"""

import argparse
import json
import sys
from datetime import date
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

from kitlib import candidates, live, material, workspace, writelog  # noqa: E402


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name: str, help_text: str) -> argparse.ArgumentParser:
        cmd = sub.add_parser(name, help=help_text)
        cmd.add_argument("--cwd", default=".")
        cmd.add_argument("--scope")
        return cmd

    pre = add("preflight", "look at the whole corpus; nothing is read or written")
    pre.add_argument("paths", nargs="+", type=Path)
    pre.add_argument("--rows", action="store_true", help="list every file, not only totals")
    pln = add("plan", "cut the files not imported yet into batches under the token budget")
    pln.add_argument("paths", nargs="+", type=Path)
    pln.add_argument("--budget", type=int, help="tokens one batch may carry (default 40000)")
    add("next", "the batch to work on and the step it needs")
    imp = add("import", "import one batch")
    imp.add_argument("--batch", type=int)
    tpl = add("template", "the understanding JSON to fill for one batch")
    tpl.add_argument("--batch", type=int)
    rec = add("record", "store the understanding of one batch")
    rec.add_argument("file", type=Path)
    cat = add("category", "the owner's decisions on categories")
    cat.add_argument("action", choices=["list", "add", "confirm", "rename", "merge", "reject"])
    cat.add_argument("name", nargs="?")
    cat.add_argument("--into", help="rename: the new name; merge: the category it joins")
    cat.add_argument("--meaning", help="add, confirm: the category's meaning in one line")
    add("map", "rebuild the rich map")
    add("status", "where the intake stands")
    return parser


def _write_candidates(base: Path, scope: str, rows: list, files: dict) -> list[str]:
    """Write a batch's captured claims as one worker file and record its assignment."""
    target = candidates.folder(base) / candidates.ASSIGNMENT
    existing = target.is_file()
    with writelog.operation(
        base / ".metadata/write-log.md", "sw-craft", "candidates-from-batch", scope
    ) as op:
        for path, text in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8", newline="") as handle:
                handle.write(text)
            op.wrote(path)
        previous = target.read_text(encoding="utf-8") if existing else ""
        candidates.write_text(target, previous + candidates.assignment_text(rows, existing))
        op.wrote(target)
    return [p.relative_to(base).as_posix() for p in files]


@live.fresh_after
def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise material.MaterialError("no workspace; run the sw-start setup first")
        scope = workspace.resolve(root, args.scope, None, cwd, args.command != "status")
        base = workspace.scope_dir(root, scope)
        program = workspace.mode_of(root) == "program"
        code = 0
        if args.command == "preflight":
            out = material.preflight(base, args.paths)
            if not args.rows:
                out.pop("rows")
        elif args.command == "plan":
            out = material.plan(base, args.paths, args.budget)
        elif args.command in ("next", "status"):
            out = material.status(base)
            code = 1 if out["pending"] else 0
        elif args.command == "import":
            batch = material.batch_of(base, args.batch)
            out = material.import_batch(
                base, batch["n"], _here, _shared, scope if program else None
            )
        elif args.command == "template":
            out = material.template(base, args.batch)
        elif args.command == "record":
            data = json.loads(args.file.read_text(encoding="utf-8"))
            claims = data.pop("claims", None) or []
            rows, files = candidates.from_batch(
                base, scope, int(data.get("batch") or 0), claims, date.today().isoformat()
            )
            out = material.record(base, data)
            if files:
                out["candidates"] = _write_candidates(base, scope, rows, files)
            code = 1 if out["decide"] else 0
        elif args.command == "category":
            if args.action == "list":
                profile = material.load(base)
                out = {"categories": profile["categories"], "pending": profile["pending"]}
            else:
                if not args.name:
                    raise material.MaterialError(f"category {args.action} needs a NAME")
                out = material.decide(base, args.action, args.name, args.into, args.meaning)
                code = 1 if out["pending"] else 0
        else:
            out = {"map": str(material.render_map(base).relative_to(base))}
        print(json.dumps(out, indent=1, sort_keys=True))
        return code
    except (material.MaterialError, ValueError, OSError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
