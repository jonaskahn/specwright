"""Every change to every spec file, and who made it: one append-only log beside each file.

    work/general/FEAT-001/FEAT-001.feature.md            the feature
    work/general/FEAT-001/FEAT-001.feature.history.jsonl its history, one JSON line per change

Tracked files: idea briefs and objectives (`analysis/`), features, tasks files and plans
(`work/`), questions, decisions, changes and concerns (`records/`). A line says when, what
happened, the person (kitlib/identity.py) and the agent or tool that typed it (`via`), the
script and its verb, the item the script was pointed at (`target`, e.g. the task whose status
was set) and the file's content hash before and after. The diff itself is git's.

    {"at": "2026-12-10T03:40:00Z", "action": "changed", "user": "tuyen",
     "name": "Tuyen Nguyen", "via": "codex", "script": "forge status",
     "verb": "set the status of", "target": "REF:TASK-001-2",
     "before": "3f1c…", "after": "9a0b…"}

Actions: `created`, `changed`, `moved` (a feature regrouped: `from` names the old place) and
`removed` by a kit script (`fresh_after` compares the tracked files before and after the
script); `edited`, `created` or `removed` with `detected: true` when a file changed between two
kit scripts, by hand or by an agent's editor (noticed by the next script that writes, and named
after the person working then; a script that only reads writes no line at all). A file that
already existed before history was kept starts with its next change.

The logs are tracked by git with `merge=union` (a `.gitattributes` beside `project.yaml`), so two
people's lines are both kept and never conflict. The newest line's `after` hash is what the file
is known to be: a teammate's change that arrives with `git pull` arrives with its own line, so
it is never claimed by the person who pulled it.

In the `agents` audience git keeps this history alone: no log is written while the spec is in a
git repository and its checkpoints are on (`kept`). Logs already there stay as they are.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

from kitlib import audience, gitignore, identity, paths, workspace

SUFFIX = ".history.jsonl"
ATTRIBUTES = ".gitattributes"
RULE = f"*{SUFFIX} merge=union"
MARKER = f"{paths.META}/history.json"  # {"since": ...}: when a docs-only workspace began
ACTIONS = ("created", "changed", "moved", "removed", "edited")
KINDS = (
    "idea",
    "objective",
    "feature",
    "tasks",
    "plan",
    "question",
    "decision",
    "change",
    "concern",
)
# `DEC-004--refund-window.md` and `Q-001.md` alike: the ID, then an optional `--slug`.
_RECORD = re.compile(
    r"^(?:(?P<idea>IDEA-[A-Za-z0-9][A-Za-z0-9-]*)"
    r"|(?P<id>(?P<p>BO|Q|DEC|CR|AMD|TC)-\d+)(?:--[^/]*)?)\.md$"
)
_FEATURE = re.compile(r"^(?P<id>FEAT-\d{3,})\.(?P<kind>feature|tasks)\.md$")
_PLAN = re.compile(r"^.+\.plan\.md$")
_FEAT_DIR = re.compile(r"^FEAT-\d{3,}$")
PREFIX_KIND = {
    "IDEA": "idea",
    "BO": "objective",
    "Q": "question",
    "DEC": "decision",
    "CR": "change",
    "AMD": "change",
    "TC": "concern",
}
HASH_LEN = 12


# ----------------------------------------------------------------------------- files


def describe(path: Path, base: Path) -> tuple[str, str, str | None] | None:
    """(kind, item, feature) of a tracked file, or None when the file is not tracked.

    The item is unqualified: `FEAT-001` for its feature and tasks, the plan as
    `FEAT-001/FEAT-001.plan.md` (the console's plan key), the record's own ID otherwise.
    """
    try:
        rel = path.relative_to(base)
    except ValueError:
        return None
    parts = rel.parts
    if not parts or parts[0] not in (paths.ANALYSIS, paths.WORK, paths.RECORDS):
        return None
    name = path.name
    if parts[0] == paths.WORK:
        if paths.PROMPTS in parts:
            return None
        hit = _FEATURE.match(name)
        if hit:
            return hit["kind"], hit["id"], hit["id"]
        if _PLAN.match(name) and len(parts) >= 3 and parts[-2] == paths.PLANS:
            feat = parts[-3]
            if _FEAT_DIR.match(feat):
                return "plan", f"{feat}/{name}", feat
        return None
    hit = _RECORD.match(name)
    if not hit:
        return None
    kind = "idea" if hit["idea"] else PREFIX_KIND[hit["p"]]
    if parts[0] == paths.ANALYSIS and kind not in ("idea", "objective"):
        return None
    return kind, hit["idea"] or hit["id"], None


def sidecar(path: Path) -> Path:
    """`FEAT-001.feature.md` → `FEAT-001.feature.history.jsonl`."""
    return path.with_name(path.name.rsplit(".", 1)[0] + SUFFIX)


def source_of(log: Path) -> Path:
    """The tracked file a history log belongs to (it may be gone)."""
    return log.with_name(log.name[: -len(SUFFIX)] + ".md")


def tracked(base: Path) -> list[Path]:
    """Every tracked file of one project, sorted."""
    out: list[Path] = []
    for folder, pattern in (
        (paths.ANALYSIS, "*.md"),
        (paths.WORK, "*.md"),
        (paths.RECORDS, "*.md"),
    ):
        root = base / folder
        if not root.is_dir():
            continue
        for path in root.rglob(pattern):
            if path.is_file() and not path.is_symlink() and describe(path, base):
                out.append(path)
    return sorted(set(out))


def logs(base: Path) -> list[Path]:
    """Every history log of one project, the logs of removed files included."""
    out: list[Path] = []
    for folder in (paths.ANALYSIS, paths.WORK, paths.RECORDS):
        root = base / folder
        if root.is_dir():
            out += [p for p in root.rglob(f"*{SUFFIX}") if p.is_file()]
    return sorted(out)


def digest(path: Path) -> str:
    """Short content hash, blind to line-ending conversion done by checkouts."""
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()[:HASH_LEN]


def bases(root: Path) -> list[Path]:
    try:
        return [workspace.scope_dir(root, s) for s in workspace.list_scopes(root)]
    except (OSError, ValueError, workspace.WorkspaceError):
        return []


def kept(root: Path, base: Path) -> bool:
    """True when the project keeps a log beside each file: always, except in an audience that
    leaves it to git (kitlib/audience.py, file_history) while git really records the spec."""
    if audience.profile(base)["file_history"]:
        return True
    from kitlib import checkpoint  # imported here: the checkpoint knows this module's files

    scope = str(workspace.load(base / workspace.FLAT_MANIFEST).get("scope") or "")
    return checkpoint.mode_for(root, scope) == "off" or not gitignore.recorded(base)


def snapshot(root: Path | None) -> dict[Path, str]:
    """Content hash of every tracked file of every project under a spec root."""
    out: dict[Path, str] = {}
    if root is None:
        return out
    for base in bases(root):
        for path in tracked(base):
            try:
                out[path] = digest(path)
            except OSError:
                continue
    return out


# ----------------------------------------------------------------------------- reading


def read(log: Path) -> list[dict[str, Any]]:
    """The lines of one history log, oldest first; unreadable lines are skipped."""
    if not log.is_file():
        return []
    out = []
    for line in log.read_text(encoding="utf-8").splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict) and isinstance(entry.get("at"), str):
            out.append(entry)
    out.sort(key=lambda e: e["at"])  # a union merge may interleave two people's lines
    return out


def known(log: Path) -> str | None:
    """What the file is known to be: the newest line's `after` hash ("" once removed)."""
    entries = read(log)
    if not entries:
        return None
    return str(entries[-1].get("after") or "")


# ----------------------------------------------------------------------------- writing


def _attributes(base: Path) -> None:
    """Make git keep both people's lines when two histories merge (`merge=union`)."""
    path = base / ATTRIBUTES
    try:
        current = path.read_text(encoding="utf-8") if path.is_file() else ""
        if RULE in current.splitlines():
            return
        glue = "" if current.endswith("\n") or not current else "\n"
        path.write_text(current + glue + RULE + "\n", encoding="utf-8")
    except OSError:
        pass


def append(base: Path, path: Path, entry: dict[str, Any]) -> None:
    """Add one line to a file's history log."""
    append_log(base, sidecar(path), entry)


def append_log(base: Path, log: Path, entry: dict[str, Any]) -> None:
    """Add one line to a history log."""
    _attributes(base)
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")


def _who(base: Path) -> dict[str, Any]:
    person = identity.current(base)
    out: dict[str, Any] = {"user": person.username, "name": person.name, "via": identity.via()}
    if not person.confirmed:
        out["unconfirmed"] = True
    return out


def _base_of(root: Path, path: Path) -> Path | None:
    for base in bases(root):
        try:
            path.relative_to(base)
        except ValueError:
            continue
        return base
    return None


def _git_known(root: Path) -> set[Path] | None:
    """Files git already tracks under the spec root; None without git or a repository."""
    try:
        done = subprocess.run(
            ["git", "ls-files", "-z", "--full-name", "--", "."],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0 or top.returncode != 0:
        return None
    repo = Path(top.stdout.strip())
    return {(repo / rel).resolve() for rel in done.stdout.split("\0") if rel}


def _since(root: Path) -> str:
    """When history began in a workspace without git (written once)."""
    path = root / MARKER
    try:
        return str(json.loads(path.read_text(encoding="utf-8")).get("since") or "")
    except (OSError, ValueError):
        pass
    stamp = identity.now()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"since": stamp}) + "\n", encoding="utf-8")
    except OSError:
        return ""
    return stamp


def _mtime(path: Path) -> str:
    from datetime import datetime, timezone

    stamp = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
    return stamp.strftime("%Y-%m-%dT%H:%M:%SZ")


def settle(
    root: Path | None,
    before: dict[Path, str],
    script: str,
    verb: str,
    argv: list[str] | None = None,
) -> int:
    """Log what a kit script changed, and what changed outside the kit before it; never raises.

    `before` is `snapshot(root)` taken just before the script ran. A script that changed no
    tracked file (a status, a check, a dry run) writes nothing at all. Otherwise, first: every
    tracked file whose hash before the script is not the one its log ends on was edited outside
    the kit since (by hand or an agent's editor), and gets a `detected` line named after the
    person working now. A file with no log counts as new when git does not know it yet (without
    git: when it is younger than the workspace's history); an older one starts with its next change.
    Then one line per file the script created, changed, moved or removed. `argv` names the item
    the script was pointed at (`target`), qualified with the project.
    """
    if root is None:
        return 0
    try:
        after = snapshot(root)
        if after == before:
            return 0
        logged = [base for base in bases(root) if kept(root, base)]
        if not logged:
            return 0
        moved = _moves(before, after)
        return _noticed(root, logged, before, after, moved, script) + _record(
            root, logged, before, after, moved, script, verb, argv
        )
    except (OSError, ValueError, workspace.WorkspaceError):
        return 0


def _moves(before: dict[Path, str], after: dict[Path, str]) -> dict[Path, Path]:
    """Old place -> new place for files that moved: same name, same content."""
    gone = {p: h for p, h in before.items() if p not in after}
    made = {p: h for p, h in after.items() if p not in before}
    out: dict[Path, Path] = {}
    for new_path, new_hash in sorted(made.items()):
        match = next(
            (o for o, h in sorted(gone.items()) if h == new_hash and o.name == new_path.name), None
        )
        if match is not None:
            out[match] = new_path
            del gone[match]
    return out


def _log_of(path: Path, moved: dict[Path, Path]) -> Path:
    """Where a file's log is now: beside it, or beside its new place when it moved."""
    log = sidecar(path)
    if not log.is_file() and path in moved:
        return sidecar(moved[path])
    return log


def _noticed(
    root: Path,
    logged: list[Path],
    before: dict[Path, str],
    after: dict[Path, str],
    moved: dict[Path, Path],
    script: str,
) -> int:
    written = 0
    git: set[Path] | None | bool = False  # False: not asked yet
    since = ""
    for base in logged:
        mine = sorted(p for p in before if _base_of(root, p) == base)
        for path in mine:
            now = before[path]
            log = _log_of(path, moved)
            last = known(log)
            if last == now:
                continue
            if last is None:
                if git is False:
                    git = _git_known(root)
                if git is not None:
                    if path.resolve() in git:
                        continue
                else:
                    since = since or _since(root)
                    if not since or not path.exists() or _mtime(path) <= since:
                        continue
                action = "created"
            else:
                action = "created" if last == "" else "edited"
            entry = {
                "at": identity.now(),
                "action": action,
                **_who(base),
                "detected": True,
                "script": script,
                "before": last or None,
                "after": now,
            }
            append_log(base, log, entry)
            written += 1
        for log in logs(base):
            src = source_of(log)
            if src in before or src in after or describe(src, base) is None:
                continue  # still there, or a log of a file the kit no longer keeps
            last = known(log)
            if last:  # the file went away outside the kit
                entry = {
                    "at": identity.now(),
                    "action": "removed",
                    **_who(base),
                    "detected": True,
                    "script": script,
                    "before": last,
                    "after": "",
                }
                append_log(base, log, entry)
                written += 1
    return written


def _record(
    root: Path,
    logged: list[Path],
    before: dict[Path, str],
    after: dict[Path, str],
    moved: dict[Path, Path],
    script: str,
    verb: str,
    argv: list[str] | None,
) -> int:
    from kitlib import activity

    written = 0
    scope_of = {workspace.scope_dir(root, s): s for s in workspace.list_scopes(root)}
    arrived = {new: old for old, new in moved.items()}
    for path in sorted(set(before) | set(after)):
        old, new = before.get(path), after.get(path)
        if old == new or path in moved:  # a moved file is logged once, at its new place
            continue
        base = _base_of(root, path)
        if base not in logged:
            continue
        if new is None and not sidecar(path).is_file():
            continue  # its folder went with it (withdrawn): no log to add to
        entry: dict[str, Any] = {"at": identity.now()}
        if path in arrived:
            entry["action"] = "moved"
            entry["from"] = arrived[path].relative_to(base).as_posix()
            old = new
            left = sidecar(arrived[path])
            if left.is_file() and not sidecar(path).exists():
                left.replace(sidecar(path))  # a file moved alone takes its log along
        else:
            entry["action"] = "created" if old is None else "removed" if new is None else "changed"
        entry.update(
            {
                **_who(base),
                "script": script,
                "verb": verb,
                "before": old,
                "after": new or "",
            }
        )
        target = activity.item(argv or [], scope_of.get(base, "")) if argv else None
        if target:
            entry["target"] = target
        append(base, path, entry)
        written += 1
    return written


# ----------------------------------------------------------------------------- data


def rows(base: Path, scope: str) -> list[dict[str, Any]]:
    """Every history line of one project, ready for the console (newest first)."""
    out: list[dict[str, Any]] = []
    for log in logs(base):
        path = source_of(log)
        described = describe(path, base)
        if described is None:
            continue
        kind, item, feature = described
        rel = path.relative_to(base).as_posix()
        for seq, entry in enumerate(read(log)):
            out.append(
                {
                    "seq": seq,
                    "entry": entry,
                    "kind": kind,
                    "item": f"{scope}:{item}",
                    "feature": f"{scope}:{feature}" if feature else None,
                    "file": rel,
                }
            )
    out.sort(key=lambda r: (r["entry"]["at"], r["file"], r["seq"]), reverse=True)
    return out
