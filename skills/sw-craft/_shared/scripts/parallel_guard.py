#!/usr/bin/env python3
"""Check that parallel workers wrote only the files they own.

snapshot  hash every file under a scope root into a JSON file (run before the workers)
verify    compare the tree with that snapshot and check every created, changed or deleted
          file against the workers' allow-lists (run after the workers, before any shared write)

An allow-list is NAME=PATTERN[,PATTERN...] with `/`-separated patterns relative to the scope
root. `*` and `?` match within one path segment only, so `features/FEAT-001/FEAT-001.*` cannot reach
into a subfolder; a whole `**` segment matches any number of folders. A changed file that no
worker owns is a stray write; one that two workers own is a collision. Both fail the check.

`--only NAME` checks one worker that has finished while its siblings still run: it reports
that worker's files, and fails on a stray write or a collision (a stray cannot be traced to one
worker, so it fails every check until the lead resolves it). Files a sibling owns are left for
that sibling's own check. `--ignore PATTERN` leaves out files nobody hand-writes and the lead
rebuilds while workers run (`.metadata/generated/**`, the run's heartbeats).

Exit codes: 0 clean, 1 violations, 2 usage or file error.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import sys
from pathlib import Path

SKIP_PARTS = {".git", "__pycache__", "node_modules", ".DS_Store"}


def tree(root: Path) -> dict[str, str]:
    """Relative POSIX path -> SHA-256 for every regular file under root."""
    if not root.is_dir():
        raise ValueError(f"{root} is not a directory")
    digests: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if SKIP_PARTS & set(rel.parts) or path.is_symlink() or not path.is_file():
            continue
        if path.name == "INDEX.md":  # a generated board, rewritten by every graph build
            continue
        digests[rel.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return digests


def _match_parts(parts: list[str], wanted: list[str]) -> bool:
    if not wanted:
        return not parts
    if wanted[0] == "**":
        return any(_match_parts(parts[i:], wanted[1:]) for i in range(len(parts) + 1))
    return (
        bool(parts)
        and fnmatch.fnmatchcase(parts[0], wanted[0])
        and _match_parts(parts[1:], wanted[1:])
    )


def _matches(rel: str, pattern: str) -> bool:
    return _match_parts(rel.split("/"), pattern.strip("/").split("/"))


def _check_pattern(pattern: str) -> None:
    if pattern.startswith("/") or ".." in pattern.split("/"):
        raise ValueError(f"pattern {pattern!r} must be relative to the scope root")


def parse_allow(items: list[str]) -> dict[str, list[str]]:
    allow: dict[str, list[str]] = {}
    for item in items:
        name, sep, patterns = item.partition("=")
        listed = [p for p in patterns.split(",") if p.strip()]
        if not sep or not name.strip() or not listed:
            raise ValueError(f"--allow expects NAME=PATTERN[,PATTERN...], got {item!r}")
        if name in allow:
            raise ValueError(f"worker {name} is listed twice")
        for pattern in listed:
            _check_pattern(pattern)
        allow[name] = listed
    if not allow:
        raise ValueError("give at least one --allow")
    return allow


def compare(
    before: dict[str, str],
    after: dict[str, str],
    allow: dict[str, list[str]],
    only: str | None = None,
    ignore: list[str] | None = None,
) -> dict:
    """Classify each changed file: owned by one worker, stray, or contested.

    With ``only``, the report keeps that worker's files and every stray write or collision
    (a collision counts only when it involves that worker); a sibling's files are left out.
    """
    if only is not None and only not in allow:
        raise ValueError(f"--only {only}: that worker has no --allow list")
    for pattern in ignore or []:
        _check_pattern(pattern)

    def kept(path: str) -> bool:
        return not any(_matches(path, p) for p in ignore or [])

    before = {p: h for p, h in before.items() if kept(p)}
    after = {p: h for p, h in after.items() if kept(p)}
    changes = {p: "created" for p in after.keys() - before.keys()}
    changes.update({p: "deleted" for p in before.keys() - after.keys()})
    changes.update({p: "changed" for p in before.keys() & after.keys() if before[p] != after[p]})

    def owners_of(path: str) -> list[str]:
        return [n for n, pats in allow.items() if any(_matches(path, p) for p in pats)]

    if only is not None:
        # A sibling's own files wait for its check; strays and this worker's files stay.
        changes = {
            p: kind for p, kind in changes.items() if only in owners_of(p) or not owners_of(p)
        }
    owned: dict[str, list[str]] = {name: [] for name in allow}
    stray: list[str] = []
    collisions: list[dict] = []
    for path in sorted(changes):
        owners = owners_of(path)
        if not owners:
            stray.append(path)
        elif len(owners) > 1:
            collisions.append({"path": path, "workers": sorted(owners)})
        else:
            owned[owners[0]].append(path)
    if only is not None:
        owned = {only: owned[only]}
    return {
        "only": only,
        "changes": {p: changes[p] for p in sorted(changes)},
        "owned": owned,
        "stray": stray,
        "collisions": collisions,
        "ok": not stray and not collisions,
    }


def _report(result: dict) -> str:
    lines = []
    for name, paths in result["owned"].items():
        lines.append(f"{name}: {len(paths)} file(s)")
        lines.extend(f"  {result['changes'][p]} {p}" for p in paths)
    lines.extend(f"STRAY {result['changes'][p]} {p}: no worker owns it" for p in result["stray"])
    lines.extend(
        f"COLLISION {c['path']}: owned by {', '.join(c['workers'])}" for c in result["collisions"]
    )
    lines.append("clean" if result["ok"] else "violations found; reject the workers involved")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    snap = sub.add_parser("snapshot", help="record the tree before the workers start")
    snap.add_argument("--scope-root", required=True, type=Path)
    snap.add_argument("--out", required=True, type=Path)
    ver = sub.add_parser("verify", help="check the tree against the snapshot and allow-lists")
    ver.add_argument("--scope-root", required=True, type=Path)
    ver.add_argument("--before", required=True, type=Path)
    ver.add_argument("--allow", action="append", default=[], metavar="NAME=PATTERNS")
    ver.add_argument("--only", metavar="NAME", help="check one finished worker; siblings still run")
    ver.add_argument(
        "--ignore",
        action="append",
        default=[],
        metavar="PATTERN",
        help="leave out files the lead rebuilds while workers run (repeatable)",
    )
    ver.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args(argv)
    try:
        if args.command == "snapshot":
            args.out.write_text(
                json.dumps(tree(args.scope_root), indent=1, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            print(f"snapshot {args.out}")
            return 0
        allow = parse_allow(args.allow)
        before = json.loads(args.before.read_text(encoding="utf-8"))
        if not isinstance(before, dict):
            raise ValueError("--before is not a snapshot file")
        result = compare(before, tree(args.scope_root), allow, args.only, args.ignore)
        sys.stdout.write(json.dumps(result, indent=1) + "\n" if args.json else _report(result))
        return 0 if result["ok"] else 1
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
