"""Switch a project between the two work layouts by script, without changing any content.

    layered  epic → story → tasks → plan   tasks/FEAT-N/FEAT-N.tasks.md     tasks/FEAT-N/prompts/
    compact  feature → plan                features/FEAT-N/FEAT-N.tasks.md  plans/FEAT-N/prompts/

`switch` without `apply` lists what would happen and changes nothing. With `apply` it

1. moves each tasks file and each prompt to the home the target layout keeps it in; a
   destination that already exists is never overwritten (an identical copy is dropped, a
   different one is left in place and reported);
2. rewrites the paths that point at the moved files, in every authored Markdown file;
3. sets `layout:` in the project manifest;
4. removes the folders the target layout does not use when they are left empty, creates the ones
   it needs, and rebuilds the generated views.

A failure in steps 1-3 undoes everything already done. No step needs a model: content is never
edited, IDs and statuses stay, and every hash reads the two layouts alike (`paths.respell`), so
no approval, confirmation or plan link goes stale. What a script cannot decide is returned as
`conflicts` (computed from the files, so the list is the same in a later session) for an agent
to settle: a feature with two different tasks files, or, in the layered layout, a feature that
no epic groups.
"""

from __future__ import annotations

import contextlib
import os
import re
import shutil
from pathlib import Path
from typing import Any

from kitlib import (
    chain,
    frontmatter,
    fsio,
    ids,
    miniyaml,
    paths,
    schema,
    tables,
    workspace,
    writelog,
)

SKILL = "sw-start"
ACTION = "layout-switch"
# A project past this many active features is better confirmed layer by layer.
COMPACT_MAX_FEATURES = 12
_FEAT_DIR = re.compile(r"^FEAT-\d{3,}$")
# Folders whose text a switch never rewrites: frozen sources and snapshots, user assets, derived
# and run-time files, and code that is not a specification.
_NO_RELINK = {
    paths.META,
    paths.SOURCES,
    "snapshots",
    "assets",
    "projects",
    "console",
    "skills",
    "node_modules",
    ".git",
}
_INACTIVE = ("withdrawn", "superseded")
_BLOCKED = ("conflict", "link")


class LayoutError(workspace.WorkspaceError):
    """The switch cannot start, or it failed and was undone."""


def other(layout: str) -> str:
    return paths.LAYERED if layout == paths.COMPACT else paths.COMPACT


def _rel(path: Path, base: Path) -> str:
    return path.relative_to(base).as_posix()


def _features(base: Path) -> list[str]:
    """Every feature that has a folder in any item folder of either layout."""
    found: set[str] = set()
    for folder in (paths.FEATURES, paths.TASKS, paths.PLANS):
        root = base / folder
        if root.is_dir():
            found |= {p.name for p in root.iterdir() if p.is_dir() and _FEAT_DIR.match(p.name)}
    return sorted(found)


def moves(base: Path, target: str) -> list[dict[str, Any]]:
    """Each file that lies in the other layout's home: where it goes, and whether it can.

    `state` is `move` (the destination is free), `same` (an identical file is already there, so
    this copy is dropped), `conflict` (a different file is there; nothing is touched), `link`
    (a symbolic link; never moved) or `held` (a prompt whose folder has a conflict: a feature's
    prompts move together or not at all, so they never end up split over two folders).
    """
    source = other(target)
    out: list[dict[str, Any]] = []

    def add(feat: str, kind: str, src: Path, dst: Path) -> None:
        if src.is_symlink():
            state = "link"
        elif not dst.exists():
            state = "move"
        elif dst.is_file() and dst.read_bytes() == src.read_bytes():
            state = "same"
        else:
            state = "conflict"
        out.append({"feat": feat, "kind": kind, "src": src, "dst": dst, "state": state})

    for feat in _features(base):
        name = f"{feat}.tasks.md"
        src = paths.tasks_home(base, feat, source) / name
        if src.is_file() or src.is_symlink():
            add(feat, "tasks", src, paths.tasks_home(base, feat, target) / name)
        folder = paths.prompts_home(base, feat, source)
        if folder.is_symlink():
            add(feat, "prompts", folder, paths.prompts_home(base, feat, target))
        elif folder.is_dir():
            home = paths.prompts_home(base, feat, target)
            for path in sorted(p for p in folder.rglob("*") if p.is_file() or p.is_symlink()):
                add(feat, "prompts", path, home / path.relative_to(folder))
    stuck = {m["feat"] for m in out if m["kind"] == "prompts" and m["state"] in _BLOCKED}
    for item in out:
        if item["kind"] == "prompts" and item["feat"] in stuck and item["state"] not in _BLOCKED:
            item["state"] = "held"
    return out


def _relinkable(base: Path) -> list[Path]:
    """Authored Markdown files whose paths a switch may respell."""
    found = []
    for path in sorted(base.rglob("*.md")):
        parts = path.relative_to(base).parts
        if _NO_RELINK & set(parts) or "raw" in parts:
            continue
        if path.is_symlink() or not path.is_file() or paths.is_view(path, base):
            continue
        if path.parent == base:  # the spec-root reading guide names both layouts on purpose
            continue
        found.append(path)
    return found


def _relinks(base: Path, target: str, tasks_of: set[str], prompts_of: set[str]) -> dict[Path, str]:
    """New text for each file that names a moved tasks file or prompts folder the old way."""
    changed: dict[Path, str] = {}
    if not tasks_of and not prompts_of:
        return changed
    for path in _relinkable(base):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        new = paths.respell(text, target, tasks_of, prompts_of)
        if new != text:
            changed[path] = new
    return changed


def _epic_files(base: Path) -> list[Path]:
    return [p for p in paths.epic_files(base) if not paths.is_view(p, base)]


def _only_scaffold(folder: Path) -> bool:
    """True when a folder holds nothing but empty folders, `.gitkeep` and a generated view."""
    for path in folder.rglob("*"):
        if path.is_dir():
            continue
        if path.name == ".gitkeep" or (path.name == paths.VIEW_NAME and path.parent == folder):
            continue
        return False
    return True


def _prune(folder: Path) -> bool:
    """Remove a folder left with only scaffold files; True when it is gone."""
    if not folder.is_dir() or folder.is_symlink() or not _only_scaffold(folder):
        return False
    shutil.rmtree(folder)
    return True


def _prune_empty_dirs(folder: Path) -> None:
    """Remove the empty folders a move left behind, deepest first; keep `folder` itself."""
    if not folder.is_dir():
        return
    for child in sorted((p for p in folder.rglob("*") if p.is_dir()), reverse=True):
        with contextlib.suppress(OSError):
            child.rmdir()


def folder_plan(base: Path, target: str) -> dict[str, list[str]]:
    """Top-level folders the switch creates, and those it removes when they end up empty."""
    if target == paths.COMPACT:
        return {"create": [], "remove_if_empty": list(schema.LAYERED_ONLY_DIRS)}
    create = [d for d in schema.LAYERED_ONLY_DIRS if not (base / d).is_dir()]
    return {"create": create, "remove_if_empty": []}


# ---- what is left for an agent -----------------------------------------------------------------


def _active_stories(base: Path) -> dict[str, dict]:
    found = {}
    for path in paths.stories(base):
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        if str(fm.get("status", "")) not in _INACTIVE:
            found[path.parent.name] = fm
    return found


def conflicts(base: Path, layout: str | None = None) -> list[dict[str, str]]:
    """What the files of this project still owe its layout. Computed, never stored.

    `by: script` items go away by running the switch again for the current layout; `by: agent`
    items need a decision or an edit a script must not make. Naming another `layout` answers
    for a switch that has not run yet: what it would leave for an agent.
    """
    preview = layout is not None and layout != paths.work_layout(base)
    layout = layout or paths.work_layout(base)
    out: list[dict[str, str]] = []
    pending = moves(base, layout)
    stuck = sorted(
        {m["feat"] for m in pending if m["kind"] == "prompts" and m["state"] in _BLOCKED}
    )
    for feat in stuck:
        here = _rel(paths.prompts_home(base, feat, layout), base)
        there = _rel(paths.prompts_home(base, feat, other(layout)), base)
        linked = any(
            m["state"] == "link" for m in pending if m["feat"] == feat and m["kind"] == "prompts"
        )
        out.append(
            {
                "kind": "link" if linked else "duplicate",
                "item": feat,
                "detail": (
                    f"{there} holds a symbolic link, so the prompts were not moved"
                    if linked
                    else f"prompts lie in {there} and in {here}, and they differ"
                ),
                "fix": (
                    f"prompts are derived: delete {there}, rerun the switch, then let "
                    "finish.py --skill sw-forge write them again from the plan"
                ),
                "by": "agent",
            }
        )
    for item in pending:
        if item["kind"] == "prompts":
            continue
        src, dst = _rel(item["src"], base), _rel(item["dst"], base)
        if item["state"] == "conflict":
            out.append(
                {
                    "kind": "duplicate",
                    "item": item["feat"],
                    "detail": f"{src} and {dst} both exist and differ",
                    "fix": (
                        f"compare them, keep the right content in {dst}, delete {src}; when the "
                        "content changed, run chain.py status and confirm what went stale"
                    ),
                    "by": "agent",
                }
            )
        elif item["state"] == "link":
            out.append(
                {
                    "kind": "link",
                    "item": item["feat"],
                    "detail": f"{src} is a symbolic link and was not moved",
                    "fix": f"replace the link with the real file at {dst}",
                    "by": "agent",
                }
            )
    waiting = sorted({i["feat"] for i in pending if i["state"] in ("move", "same")})
    if waiting and not preview:
        out.append(
            {
                "kind": "unfinished",
                "item": ", ".join(waiting),
                "detail": f"files still lie where the {other(layout)} layout keeps them",
                "fix": f"workspace.py layout set {layout} --apply",
                "by": "script",
            }
        )
    if layout == paths.LAYERED:
        stories = _active_stories(base)
        loose = [feat for feat in chain.ungrouped(base) if feat in stories]
        if loose:
            out.append(
                {
                    "kind": "no-epic",
                    "item": ", ".join(loose),
                    "detail": "the layered layout groups every feature under an epic",
                    "fix": (
                        "sw-craft Shape: propose the epic(s) and ask the owner; then record.py "
                        "accept-split --existing FEAT-NNN with --new-epic '<title>' or --epic "
                        "EPIC-NNN, set `epic: EPIC-NNN` in each story's front matter (front "
                        "matter is outside the hash), write the epic and chain.py confirm it"
                    ),
                    "by": "agent",
                }
            )
    return out


def followups(base: Path, target: str) -> list[str]:
    """One-time notes for the agent after a switch: what the new layout changes from here on."""
    epics = sorted({p.parent.name for p in _epic_files(base)})
    if target == paths.COMPACT:
        notes = [
            "From now on a feature is written and accepted whole: its story and its tasks, "
            "one accept (review.py accept confirms fresh tasks with the story).",
            "No epic is needed for a new split: record.py accept-split --item '<Title>' alone.",
        ]
        if epics:
            notes.append(
                f"{', '.join(epics)} stay as optional groups; nothing waits for them. A compact "
                "feature must stand alone: where a story relies on its epic for outcome or "
                "scope, propose the wording for its Context and ask the owner (an edited story "
                "needs a new accept)."
            )
        return notes
    return [
        "From now on work moves one layer at a time: confirm every epic, then accept every "
        "story, then confirm every tasks file, then plan (chain.py gate stories|tasks|plans).",
        "Tasks already confirmed with their story stay confirmed; run chain.py status to see "
        "what each layer still needs.",
    ]


# ---- advice ------------------------------------------------------------------------------------


def chosen(base: Path) -> bool:
    """True when the manifest names a layout: someone picked it at setup or by a switch."""
    try:
        return workspace.load(base / workspace.FLAT_MANIFEST).get("layout") in schema.LAYOUTS
    except workspace.WorkspaceError:
        return False


def _reserved(base: Path) -> set[str]:
    """Features the registry holds a live row for, written or not."""
    path = base / paths.ID_REGISTRY
    if not path.is_file():
        return set()
    table = tables.parse(path.read_text(encoding="utf-8")).table
    if table is None or "State" not in table.header:
        return set()
    state = table.header.index("State")
    found = set()
    for row in table.rows:
        feat = row[0].split(":")[-1]
        if ids.matches_type("feature", feat) and row[state] not in _INACTIVE:
            found.add(feat)
    return found


def suggest(
    outcomes: int = 1, features: int = 1, teams: int = 1, signoff: str = "optional"
) -> dict[str, Any]:
    """The layout that fits work of this size, before a workspace exists.

    The numbers are the agent's reading of what the user said about the work: how many separate
    outcomes, about how many features, how many teams build from the spec. They are never
    counted from a source, a backlog or the code. The answer is a suggestion with its reasons
    and with what would tip it the other way, so the user can disagree with something concrete.
    """
    if min(outcomes, features, teams) < 0:
        raise LayoutError("outcomes, features and teams cannot be negative")
    if signoff not in schema.SIGNOFF_MODES:
        raise LayoutError(f"signoff must be one of {list(schema.SIGNOFF_MODES)}")
    layered: list[str] = []
    if outcomes >= 2:
        layered.append(f"{outcomes} separate outcomes: each becomes an epic that groups features")
    if features > COMPACT_MAX_FEATURES:
        layered.append(
            f"about {features} features: confirming them layer by layer keeps them consistent"
        )
    if teams >= 2:
        layered.append(f"{teams} teams build from the spec: each layer is agreed before the next")
    if signoff == "required":
        layered.append("sign-off is required: each layer gets its own confirmation")
    if layered:
        return {
            "suggested": paths.LAYERED,
            "reasons": layered,
            "would_change_it": (
                "one outcome, one team, about a dozen features or fewer, and no required sign-off"
            ),
        }
    return {
        "suggested": paths.COMPACT,
        "reasons": [
            f"{outcomes} outcome, about {features} feature(s), {teams} team: each feature can "
            "carry its own tasks and go straight to its plan"
        ],
        "would_change_it": (
            f"a second separate outcome, more than {COMPACT_MAX_FEATURES} features, a second "
            "team, or required sign-off"
        ),
    }


def advice(root: Path, scope: str) -> dict[str, Any]:
    """Which layout fits the project as it stands, with the reasons. Advice, never a default."""
    base = workspace.scope_dir(root, scope)
    current = paths.work_layout(base)
    written = _active_stories(base)
    stories = (set(written) | (_reserved(base) - set(paths.story_ids(base)))) - {
        ids.FOUNDATION_FEAT
    }
    epics = []
    for path in _epic_files(base):
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        if path.parent.name != ids.FOUNDATION_EPIC and str(fm.get("status", "")) not in _INACTIVE:
            epics.append(path.parent.name)
    epics = sorted(set(epics))
    projects = len(workspace.list_scopes(root))
    layered: list[str] = []
    if len(epics) >= 2:
        layered.append(f"{len(epics)} product epics group the work")
    if len(stories) > COMPACT_MAX_FEATURES:
        layered.append(
            f"{len(stories)} features: confirming them layer by layer keeps them consistent"
        )
    if workspace.governance(root, scope)["signoff"] == "required":
        layered.append("sign-off is required: each layer gets its own confirmation")
    if projects > 1:
        layered.append(f"a program of {projects} projects shares epics across projects")
    if layered:
        suggested, reasons = paths.LAYERED, layered
    elif not stories and not epics:
        suggested, reasons = current, ["nothing is shaped yet; no evidence for either layout"]
    else:
        suggested = paths.COMPACT
        reasons = [
            f"{len(stories)} feature(s) and {len(epics)} product epic(s): each feature can "
            "carry its own tasks and go straight to its plan"
        ]
    return {
        "current": current,
        "chosen": chosen(base),
        "suggested": suggested,
        "reasons": reasons,
        "counts": {"features": len(stories), "epics": len(epics), "projects": projects},
    }


# ---- the switch --------------------------------------------------------------------------------


def _busy(base: Path) -> str | None:
    for rel in (paths.LIFECYCLE_LOCK, paths.LIFECYCLE_PENDING):
        if (base / rel).exists():
            return rel
    return None


def switch(root: Path, scope: str, target: str, apply: bool = False) -> dict[str, Any]:
    """Plan, or with `apply` perform, the switch of one project to `target`.

    Switching to the layout the project already has finishes a switch that left files behind
    (after a conflict was settled by hand) and is otherwise a no-op.
    """
    if target not in schema.LAYOUTS:
        raise LayoutError(f"layout must be one of {list(schema.LAYOUTS)}")
    base = workspace.scope_dir(root, scope)
    manifest_path = base / workspace.FLAT_MANIFEST
    current = paths.work_layout(base)
    planned = moves(base, target)
    doable = [m for m in planned if m["state"] == "move"]
    drops = [m for m in planned if m["state"] == "same"]
    tasks_of = {m["feat"] for m in (*doable, *drops) if m["kind"] == "tasks"}
    # A feature's prompts move as a whole (`moves` holds the rest back on a conflict), so a
    # respelled path always points at the folder that holds them.
    prompts_of = {m["feat"] for m in (*doable, *drops) if m["kind"] == "prompts"}
    folders = folder_plan(base, target)
    report: dict[str, Any] = {
        "scope": scope,
        "from": current,
        "to": target,
        "applied": False,
        "manifest": (
            f"{workspace.FLAT_MANIFEST}: layout {current} -> {target}"
            if current != target or "layout" not in workspace.load(manifest_path)
            else "unchanged"
        ),
        "moves": [f"{_rel(m['src'], base)} -> {_rel(m['dst'], base)}" for m in doable],
        "duplicates_dropped": [_rel(m["src"], base) for m in drops],
        "skipped": [_skipped(m, base) for m in planned if m["state"] in (*_BLOCKED, "held")],
        "folders": folders,
        "warnings": [],
    }
    # Files are read where they lie now and named where the switch puts them.
    report["relinked"] = sorted(
        _rel(_after_move(path, doable), base)
        for path in _relinks(base, target, tasks_of, prompts_of)
    )
    if not apply:
        report["conflicts"] = conflicts(base, target)
        report["next"] = (
            "nothing to do"
            if _nothing(report)
            else f"workspace.py layout set {target} --apply (after the owner's yes)"
        )
        return report
    busy = _busy(base)
    if busy:
        raise LayoutError(f"{busy} exists: a lifecycle transition is unfinished; recover it first")
    report["applied"] = True
    if _nothing(report):
        # Already there: no write, no log line, no rebuild.
        report["conflicts"] = conflicts(base)
        report["followups"] = []
        report["next"] = "nothing to do"
        return report
    _apply(base, scope, current, target, doable, drops, tasks_of, prompts_of, manifest_path)
    paths.forget_work_layout(base)
    report["warnings"] += _tidy(base, root, scope, folders)
    report["conflicts"] = conflicts(base)
    report["followups"] = followups(base, target) if current != target else []
    report["next"] = (
        "settle the conflicts listed (by: agent), then run finish.py for sw-start"
        if any(c["by"] == "agent" for c in report["conflicts"])
        else "run finish.py for sw-start to checkpoint the switch"
    )
    return report


def _skipped(item: dict[str, Any], base: Path) -> str:
    src = _rel(item["src"], base)
    if item["state"] == "conflict":
        return f"{src} (conflict: {_rel(item['dst'], base)} is in the way)"
    if item["state"] == "link":
        return f"{src} (symbolic link)"
    return f"{src} (held: another prompt of {item['feat']} has a conflict)"


def _missing_dirs(folder: Path, base: Path) -> list[Path]:
    """The folders `mkdir -p folder` would create, outermost first."""
    missing = []
    while folder != base and not folder.exists():
        missing.append(folder)
        folder = folder.parent
    return missing[::-1]


def _after_move(path: Path, doable: list[dict[str, Any]]) -> Path:
    for item in doable:
        if item["src"] == path:
            return item["dst"]
    return path


def _nothing(report: dict[str, Any]) -> bool:
    return (
        report["manifest"] == "unchanged"
        and not report["moves"]
        and not report["duplicates_dropped"]
        and not report["relinked"]
    )


def _apply(
    base: Path,
    scope: str,
    current: str,
    target: str,
    doable: list[dict[str, Any]],
    drops: list[dict[str, Any]],
    tasks_of: set[str],
    prompts_of: set[str],
    manifest_path: Path,
) -> None:
    """Moves, respelled paths and the manifest key, as one logged operation that undoes itself."""
    log = base / paths.WRITE_LOG
    tracked = writelog.logged_files(log)
    moved: list[tuple[Path, Path]] = []
    saved: dict[Path, bytes] = {}
    made: list[Path] = []
    with writelog.operation(log, SKILL, ACTION, f"{scope}:{current}->{target}") as op:
        try:
            for item in doable:
                src, dst = item["src"], item["dst"]
                made += _missing_dirs(dst.parent, base)
                dst.parent.mkdir(parents=True, exist_ok=True)
                os.replace(src, dst)
                moved.append((src, dst))
            for item in drops:
                saved[item["src"]] = item["src"].read_bytes()
                item["src"].unlink()
            for path, text in _relinks(base, target, tasks_of, prompts_of).items():
                saved[path] = path.read_bytes()
                fsio.atomic_write(path, text)
            saved[manifest_path] = manifest_path.read_bytes()
            data = workspace.load(manifest_path)
            data["layout"] = target
            fsio.atomic_write(manifest_path, miniyaml.dumps(data))
        except BaseException:
            for path, data_ in saved.items():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data_)
            for src, dst in reversed(moved):
                src.parent.mkdir(parents=True, exist_ok=True)
                os.replace(dst, src)
            for folder in reversed(made):
                with contextlib.suppress(OSError):
                    folder.rmdir()
            paths.forget_work_layout(base)
            raise
        # Only files the log already follows are recorded, so a file a worker edits by hand
        # does not start to look like drift because a switch respelled a path in it.
        for src, dst in moved:
            if _rel(src, base) in tracked:
                op.moved_away(_rel(src, base))
                op.wrote(dst)
        for item in drops:
            if _rel(item["src"], base) in tracked:
                op.moved_away(_rel(item["src"], base))
        op.wrote(*(p for p in saved if p.is_file() and _rel(p, base) in tracked))


def _tidy(base: Path, root: Path, scope: str, folders: dict) -> list[str]:
    """Folders and derived files after a successful switch. A failure here is a warning."""
    warnings: list[str] = []
    try:
        for feat_home in (paths.TASKS, paths.PLANS):
            _prune_empty_dirs(base / feat_home)
        removed = [name for name in folders["remove_if_empty"] if _prune(base / name)]
        folders["removed"] = removed
        kept = [n for n in folders["remove_if_empty"] if n not in removed and (base / n).is_dir()]
        folders["kept"] = kept
        for name in folders["create"]:
            (base / name).mkdir(parents=True, exist_ok=True)
            if not any((base / name).iterdir()):
                fsio.atomic_write(base / name / ".gitkeep", "")
        for name in (paths.PLANS,):
            folder = base / name
            if folder.is_dir() and not any(folder.iterdir()):
                fsio.atomic_write(folder / ".gitkeep", "")
    except OSError as exc:
        warnings.append(f"folders not tidied: {exc}")
    try:
        from kitlib import graph

        graph.build(root, scope)
    except (ValueError, OSError, workspace.WorkspaceError) as exc:
        warnings.append(f"derived files not rebuilt ({exc}); run graph.py build")
    return warnings


def status(root: Path, scope: str) -> dict[str, Any]:
    """The project's layout, the advice for it and what its files still owe it."""
    base = workspace.scope_dir(root, scope)
    found = advice(root, scope)
    return {
        "scope": scope,
        "layout": found["current"],
        "chosen": found["chosen"],
        "suggested": found["suggested"],
        "reasons": found["reasons"],
        "counts": found["counts"],
        "conflicts": conflicts(base),
    }
