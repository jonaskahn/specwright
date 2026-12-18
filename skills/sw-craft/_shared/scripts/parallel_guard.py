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

An external builder (an agent or a person implementing from a session prompt, outside the kit's
scripts) records progress by hand. `verify --builder-progress` lets such a change through even
when no worker owns the file, but only when the snapshot kept a baseline of it (`snapshot` stores
the text of every feature, tasks and plan file) and the change is exactly progress:

- tasks file: only the `Status`, `Status by`, `Evidence`, `Checks` and `Blocked because` lines
  inside a task block (the lines `chain.py` leaves out of its hashes) are added, removed or
  rewritten; front matter and every other line stay as they were;
- feature or plan file: only the front matter `status` value moves, to what the work reached
  (feature: in-development, done; plan: in-progress, done), from a started or accepted state.

Anything else is a stray write: other content, other front matter, a created or deleted file, a
file with no baseline. A change that is not provably progress is never let through.

Exit codes: 0 clean, 1 violations, 2 usage or file error.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import sys
from collections.abc import Callable
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

from kitlib import chain, frontmatter, markdown, paths, progress  # noqa: E402

SKIP_PARTS = {".git", "__pycache__", "node_modules", ".DS_Store"}
SNAPSHOT_VERSION = 2
# What an external builder may move a feature's or a plan's `status` to, and from where: the later
# states follow the tasks (kitlib/progress.py); the early ones are people's and are never touched.
BUILDER_STATUS = {
    "feature": (progress.FEATURE_FOLLOWS, ("in-development", "done")),
    "plan": (progress.PLAN_FOLLOWS, ("in-progress", "done")),
}
_STATUS_LINE = re.compile(r"^status\s*:\s*(.*?)\s*$")
_FENCE = re.compile(r"^\s*(```|~~~)")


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


# ---- builder progress: a baseline of the files an external builder may move -----------------


def kind_of(rel: str) -> str | None:
    """`tasks`, `feature` or `plan` for a feature's own file under `work/<group>/FEAT-NNN/`."""
    parts = rel.split("/")
    name = parts[-1]
    if len(parts) == 4 and parts[0] == paths.WORK and name.startswith("FEAT-"):
        if name.endswith(".tasks.md"):
            return "tasks"
        if name.endswith(".feature.md"):
            return "feature"
    if (
        len(parts) == 5
        and parts[0] == paths.WORK
        and parts[3] == paths.PLANS
        and name.endswith(".plan.md")
    ):
        return "plan"
    return None


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def baseline(root: Path, digests: dict[str, str] | None = None) -> dict[str, str]:
    """The text of every feature, tasks and plan file: what a builder's progress is judged against.

    A file that is not UTF-8 text has no baseline, so a change to it can never pass as progress.
    """
    found: dict[str, str] = {}
    for rel in digests if digests is not None else tree(root):
        if kind_of(rel) is None:
            continue
        try:
            found[rel] = (root / rel).read_bytes().decode("utf-8")
        except (OSError, UnicodeError):
            continue
    return found


def snapshot(root: Path) -> dict:
    """The tree's hashes and the baseline text, taken at the same moment."""
    digests = tree(root)
    return {"version": SNAPSHOT_VERSION, "files": digests, "baseline": baseline(root, digests)}


def load_snapshot(data: object) -> tuple[dict[str, str], dict[str, str]]:
    """(hashes, baseline) from a snapshot; an older snapshot holds hashes only."""
    if not isinstance(data, dict):
        raise ValueError("--before is not a snapshot file")
    if data.get("version") == SNAPSHOT_VERSION:
        files, texts = data.get("files"), data.get("baseline")
        if not isinstance(files, dict) or not isinstance(texts, dict):
            raise ValueError("--before is not a snapshot file")
        return files, texts
    return data, {}


def _body_start(text: str, body: str) -> str:
    """The text before the body: BOM, fence and front matter, as written."""
    return text[: len(text) - len(body)] if text.endswith(body) else text


def _lines(text: str) -> list[str]:
    return text.replace("\r\n", "\n").split("\n")


def _tasks_split(body: str) -> tuple[list[str], list[str]]:
    """(every line that is not builder progress, the progress lines) of a tasks body.

    A progress line counts only inside a task block and outside a code fence; the same line
    anywhere else is content and must not change. Blank lines are not content: the status
    writer moves them around its own lines.
    """
    blocks = markdown.task_blocks(body)
    inside = {n for block in blocks.values() for n in range(block.line + 1, block.end + 1)}
    content: list[str] = []
    marks: list[str] = []
    fenced = False
    for number, line in enumerate(body.splitlines(), 1):
        if _FENCE.match(line):
            fenced = not fenced
        elif not fenced and number in inside and chain._PROGRESS.match(line):
            marks.append(line.rstrip())
            continue
        if line.strip():
            content.append(line.rstrip())
    return content, marks


def _tasks_violation(before: str, after: str) -> str | None:
    old, new = frontmatter.parse(before), frontmatter.parse(after)
    if old.error or new.error:
        return "front matter is not readable"
    if _body_start(before, old.body) != _body_start(after, new.body):
        return "front matter changed"
    if _tasks_split(old.body)[0] != _tasks_split(new.body)[0]:
        return "content other than the builder's progress lines changed"
    return None


def _status_split(head: str) -> tuple[list[str], list[str]]:
    """(front matter lines other than `status:`, the `status:` values found)."""
    other: list[str] = []
    found: list[str] = []
    for line in _lines(head):
        match = _STATUS_LINE.match(line)
        if match:
            found.append(match.group(1).strip().strip("'\""))
        else:
            other.append(line)
    return other, found


def _status_violation(kind: str, before: str, after: str) -> str | None:
    old, new = frontmatter.parse(before), frontmatter.parse(after)
    if old.error or new.error or old.fm is None or new.fm is None:
        return "front matter is not readable"
    if kind == "feature":
        # A feature holds its tasks: the builder's progress lines there may change too.
        if _tasks_split(old.body)[0] != _tasks_split(new.body)[0]:
            return "the body changed"
        if _body_start(before, old.body) == _body_start(after, new.body):
            return None
    elif _lines(old.body) != _lines(new.body):
        return "the body changed"
    other_old, status_old = _status_split(_body_start(before, old.body))
    other_new, status_new = _status_split(_body_start(after, new.body))
    if other_old != other_new:
        return "front matter other than status changed"
    if len(status_old) != 1 or len(status_new) != 1:
        return "status is not a single front matter line"
    start, finish = BUILDER_STATUS[kind]
    if status_old[0] not in start:
        return f"status {status_old[0]} is not the builder's to move"
    if status_new[0] not in finish:
        return f"status {status_new[0]} is not one a builder may set"
    return None


def progress_violation(rel: str, before: str, after: str) -> str | None:
    """Why this change is more than an external builder's progress; None when it is exactly that."""
    kind = kind_of(rel)
    if kind is None:
        return "not a feature, tasks or plan file"
    return (
        _tasks_violation(before, after)
        if kind == "tasks"
        else _status_violation(kind, before, after)
    )


class Builder:
    """Judges changed files against the snapshot's baseline, so progress can be told from edits."""

    def __init__(
        self,
        before: dict[str, str],
        texts: dict[str, str],
        read: Callable[[str], str | None],
    ) -> None:
        self.before, self.texts, self.read = before, texts, read

    def violation(self, rel: str, kind: str, after_hash: str | None) -> str | None:
        if kind != "changed":
            return f"a {kind} file is never progress"
        old = self.texts.get(rel)
        if old is None or _digest(old) != self.before.get(rel):
            return "no baseline to compare with"
        new = self.read(rel)
        if new is None or _digest(new) != after_hash:
            return "the file changed while it was checked"
        return progress_violation(rel, old, new)


def reader(root: Path) -> Callable[[str], str | None]:
    def read(rel: str) -> str | None:
        try:
            return (root / rel).read_bytes().decode("utf-8")
        except (OSError, UnicodeError):
            return None

    return read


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
    builder: Builder | None = None,
) -> dict:
    """Classify each changed file: owned by one worker, builder progress, stray, or contested.

    With ``only``, the report keeps that worker's files and every stray write or collision
    (a collision counts only when it involves that worker); a sibling's files are left out.
    With ``builder``, a changed file no worker owns passes as progress when it is exactly that
    (see the module text); one that is not stays stray, with the reason in ``reasons``.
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
    moved: list[str] = []
    reasons: dict[str, str] = {}
    for path in sorted(changes):
        owners = owners_of(path)
        if not owners:
            if builder and kind_of(path):
                why = builder.violation(path, changes[path], after.get(path))
                if why is None:
                    moved.append(path)
                    continue
                reasons[path] = why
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
        "reasons": reasons,
        "progress": moved,
        "collisions": collisions,
        "ok": not stray and not collisions,
    }


def _report(result: dict) -> str:
    lines = []
    for name, files in result["owned"].items():
        lines.append(f"{name}: {len(files)} file(s)")
        lines.extend(f"  {result['changes'][p]} {p}" for p in files)
    lines.extend(f"progress by another agent: {p}" for p in result["progress"])
    lines.extend(
        f"STRAY {result['changes'][p]} {p}: "
        + (
            f"not builder progress ({result['reasons'][p]})"
            if p in result["reasons"]
            else "no worker owns it"
        )
        for p in result["stray"]
    )
    lines.extend(
        f"COLLISION {c['path']}: owned by {', '.join(c['workers'])}" for c in result["collisions"]
    )
    lines.append("clean" if result["ok"] else "violations found; reject the workers involved")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    snap = sub.add_parser("snapshot", help="record the tree and its baseline before the workers")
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
    ver.add_argument(
        "--builder-progress",
        action="store_true",
        help="let an external builder's progress fields through (needs the snapshot's baseline)",
    )
    ver.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args(argv)
    try:
        if args.command == "snapshot":
            args.out.write_text(
                json.dumps(snapshot(args.scope_root), indent=1, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            print(f"snapshot {args.out}")
            return 0
        allow = parse_allow(args.allow)
        before, texts = load_snapshot(json.loads(args.before.read_text(encoding="utf-8")))
        judge = Builder(before, texts, reader(args.scope_root)) if args.builder_progress else None
        result = compare(
            before, tree(args.scope_root), allow, args.only, args.ignore, builder=judge
        )
        sys.stdout.write(json.dumps(result, indent=1) + "\n" if args.json else _report(result))
        return 0 if result["ok"] else 1
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
