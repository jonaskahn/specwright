#!/usr/bin/env python3
"""Open and check an in-place change request for an accepted feature nobody started building.

    cr.py open --affects FEAT-004 --title "Extend the refund window" [--delta file.md] [--cwd P]
    cr.py base --cr CR-001          re-record the target's current hash after a rebase
    cr.py check --cr CR-001         base_hash current, Delta rows valid, Must not change named
    cr.py list --affects FEAT-004   every CR on the target with its status and base state

`record.py change --of FEAT-NNN` is the usual entry: it picks this in-place path while no task
has started, and a nested CR inside the feature once building began (kitlib/changes.py). `open`
here writes the same in-place record
with a Delta table you supply. The record carries `base_hash` (the target feature's draft hash
when it was opened), an `affects` list and a Delta table: one row per target criterion with an
action (add, change, remove, keep) and a Source. sw-craft then edits the feature, tasks and plans
top down (sw-craft/references/change-fix.md); this script writes and checks the record, never
the target.
Exit codes: 0 ok, 1 check findings, 2 usage or file error.
"""

import argparse
import json
import re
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
    frontmatter,
    hashing,
    ids,
    increment,
    lifecycle,
    live,
    markdown,
    paths,
    workspace,
)

ACTIONS = ("add", "change", "remove", "keep")
AC_ID = re.compile(r"AC-\d{3}-\d+")


def _cr_path(base: Path, cr: str) -> Path:
    matches = sorted((base / paths.CHANGES).glob(f"{cr}--*.md"))
    if not matches:
        raise ValueError(f"no CR record {cr}")
    if len(matches) > 1:
        raise ValueError(f"several records for {cr}")
    return matches[0]


def _target(base: Path, fm: dict) -> str:
    affects = [str(a).split(":")[-1] for a in fm.get("affects") or []]
    found = [a for a in affects if a.startswith("FEAT-")]
    if len(found) != 1:
        raise ValueError("a CR affects exactly one feature")
    return found[0]


def _delta(body: str) -> list[dict]:
    section = markdown.sections(body, level=3).get("Delta")
    rows, header = [], None
    for _, line in section.lines if section else []:
        text = line.strip()
        if not text.startswith("|"):
            continue
        cells = [c.strip() for c in text.strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if set(text.replace("|", "").strip()) <= {"-", ":", " "}:
            continue
        rows.append(dict(zip(header, cells, strict=False)))
    return rows


def check(base: Path, cr: str) -> dict:
    path = _cr_path(base, cr)
    parsed = frontmatter.parse(path.read_text(encoding="utf-8"))
    if parsed.error or not parsed.fm:
        return {"cr": cr, "findings": [f"{path.name}: front matter unreadable"], "pass": False}
    fm = parsed.fm
    findings = []
    if str(fm.get("status")) not in ("proposed", "in-review", "approved"):
        findings.append(f"status is {fm.get('status')}; only an open CR is applied")
    target = _target(base, fm)
    feature_doc = paths.feature_doc(base, target)
    if not feature_doc.is_file():
        return {"cr": cr, "target": target, "findings": [f"{target} has no feature"], "pass": False}
    text = feature_doc.read_text(encoding="utf-8")
    current = hashing.draft_hash(text)
    if fm.get("base_hash") != current:
        findings.append(f"{target} changed since {cr} was opened; cr.py base --cr {cr} rebases it")
    acs = markdown.ac_blocks(
        markdown.sections(frontmatter.parse(text).body).get("Acceptance criteria")
    )
    rows = _delta(parsed.body)
    if not rows:
        findings.append("Delta table is empty")
    for row in rows:
        tid, action, source = (
            row.get("target", ""),
            row.get("action", "").lower(),
            row.get("source", ""),
        )
        if action not in ACTIONS:
            findings.append(f"{tid or 'new'}: action must be one of {', '.join(ACTIONS)}")
            continue
        if action in ("change", "remove", "keep") and tid not in acs:
            findings.append(f"{tid}: not an active criterion of {target}")
        if action == "add" and tid not in ("new", "-", ""):
            findings.append(f"{tid}: an added criterion has target 'new'")
        if action in ("add", "change") and not (AC_ID.findall(source) or source.strip()):
            findings.append(f"{tid or 'new'}: {action} needs a source (the wording it comes from)")
        if action == "remove" and not source.strip():
            findings.append(f"{tid}: remove needs a reason in Source")
    keep = markdown.sections(parsed.body, level=3).get("Must not change")
    keep_ids = AC_ID.findall(keep.text) if keep else []
    if not keep_ids:
        findings.append("Must not change lists no target criterion (regression guard)")
    findings += [
        f"Must not change: {k} is not an active criterion of {target}"
        for k in keep_ids
        if k not in acs
    ]
    return {
        "cr": cr,
        "target": target,
        "status": fm.get("status"),
        "rows": rows,
        "keep": keep_ids,
        "findings": findings,
        "pass": not findings,
    }


def open_cr(base: Path, args) -> dict:
    scope = str(workspace.load(base / "project.yaml")["scope"])
    target = args.affects.split(":")[-1]
    feature_doc = paths.feature_doc(base, target)
    if not feature_doc.is_file():
        raise ValueError(f"{target} has no feature to change")
    text = feature_doc.read_text(encoding="utf-8")
    status = str((frontmatter.parse(text).fm or {}).get("status"))
    route = increment.route(base, target)
    if route == "nested":
        raise ValueError(
            f"{target} is being built or is built ({'; '.join(increment.touched(base, target))}): "
            f"it does not change in place; record.py change --of {target} --title '<the change>' "
            "opens a nested change request inside it"
        )
    if route == "edit":
        raise ValueError(f"{target} is {status}, not accepted yet: edit it in place; no CR needed")
    delta = Path(args.delta).read_text(encoding="utf-8").strip() if args.delta else None
    number = ids.next_id("CR", ids.taken_ids(base))
    fm = {
        "id": number,
        "type": "cr",
        "title": args.title,
        "aliases": [],
        "scope": scope,
        "subtype": "in-place",
        "status": "proposed",
        "affects": [f"{scope}:{target}"],
        "base": f"{scope}:{target}",
        "base_hash": hashing.draft_hash(text),
    }
    if lifecycle.publication(base, f"{scope}:{target}")["published"]:
        fm["publish"] = "pending"
    body = increment.in_place_body(args.title, "", f"{scope}:{target}", delta)
    path = paths.record_dir(base, number) / ids.record_filename(number, args.title)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        handle.write(frontmatter.render(fm, body))
    return {"cr": number, "target": target, "base_hash": fm["base_hash"], "path": path.name}


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    opened = sub.add_parser(
        "open", help="create an in-place CR record for an accepted, untouched feature"
    )
    opened.add_argument("--affects", required=True)
    opened.add_argument("--title", required=True)
    opened.add_argument("--delta", help="a Markdown file holding the Delta table")
    for name, help_text in (
        ("base", "re-record base_hash"),
        ("check", "check the record"),
        ("list", "list CRs"),
    ):
        cmd = sub.add_parser(name, help=help_text)
        if name == "list":
            cmd.add_argument("--affects")
        else:
            cmd.add_argument("--cr", required=True)
    for cmd in (opened, *[a for a in sub.choices.values() if a is not opened]):
        cmd.add_argument("--cwd", default=".")
        cmd.add_argument("--scope")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace")
        # Each sub-command defines only its own options: `open` and `list` take --affects,
        # `base` and `check` take --cr.
        ref = getattr(args, "affects", None) or getattr(args, "cr", None)
        scope = workspace.resolve(root, args.scope, ref, cwd, args.command in ("open", "base"))
        base = workspace.scope_dir(root, scope)
        if args.command == "open":
            print(json.dumps(open_cr(base, args), indent=2, sort_keys=True))
            return 0
        if args.command == "base":
            path = _cr_path(base, args.cr)
            text = path.read_text(encoding="utf-8")
            fm = frontmatter.parse(text).fm or {}
            target = _target(base, fm)
            feature_doc = (paths.feature_doc(base, target)).read_text(encoding="utf-8")
            digest = hashing.draft_hash(feature_doc)
            head, sep, body = text.partition("\n---\n")
            head = re.sub(r"^base_hash:.*$", f"base_hash: {digest}", head, count=1, flags=re.M)
            path.write_text(head + sep + body, encoding="utf-8")
            print(json.dumps({"cr": args.cr, "target": target, "base_hash": digest}))
            return 0
        if args.command == "list":
            rows = []
            for path in paths.record_files(base, "CR"):
                fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
                if args.affects and f"{scope}:{args.affects.split(':')[-1]}" not in (
                    fm.get("affects") or []
                ):
                    continue
                rows.append(
                    {
                        "cr": fm.get("id"),
                        "status": fm.get("status"),
                        "publish": fm.get("publish"),
                        "affects": fm.get("affects"),
                    }
                )
            print(json.dumps(rows, indent=2))
            return 0
        result = check(base, args.cr)
        print(json.dumps(result, indent=2))
        return 0 if result["pass"] else 1
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
