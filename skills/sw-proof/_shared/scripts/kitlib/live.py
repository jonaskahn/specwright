"""Live status: what the console shows while work is still running.

Two layers, so a reader can always tell checked work from work in flight:

    heartbeats  `.metadata/run/progress/<ITEM>.json`, one file per item of the open run.
                Written by `batch.py` (claim, settle) and by the item's own worker (`beat`).
                Unchecked: they say who is working on what, never that it is right.
    data        `.metadata/generated/data/*.json`, rebuilt by `refresh` after an item is
                settled (its write guard and checks passed) or a task status is recorded.

`refresh` rebuilds the graph and then every data kind in one process, so every file carries the
same `inputsDigest` and the console never sees a half-updated set as stale. It only writes
`.metadata/generated/` (and the generated INDEX.md boards), which nobody hand-writes, so it is
safe while other workers are still writing their own files.
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from kitlib import dataformat, fsio, graph, paths, workspace

PROGRESS = f"{paths.RUN}/progress"
# A heartbeat's state. queued is never written: an item with no file has not been claimed.
STATES = ("working", "settled", "failed")
RUN_FILE = "_run.json"


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def progress_dir(base: Path) -> Path:
    return base / PROGRESS


def heartbeat_path(base: Path, item: str) -> Path:
    if not item or "/" in item or item.startswith("."):
        raise ValueError(f"not an item id: {item!r}")
    return progress_dir(base) / f"{item}.json"


def read_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fsio.atomic_write(path, json.dumps(data, indent=1, sort_keys=True) + "\n")


def beat(base: Path, item: str, state: str | None = None, **fields: Any) -> dict[str, Any]:
    """Create or update one item's heartbeat; fields set to None are dropped."""
    if state is not None and state not in STATES:
        raise ValueError(f"heartbeat state must be one of {', '.join(STATES)}")
    path = heartbeat_path(base, item)
    data = read_json(path) or {"item": item, "started": now()}
    if state is not None:
        data["state"] = state
    for key, value in fields.items():
        if value is None:
            data.pop(key, None)
        else:
            data[key] = value
    data["updated"] = now()
    write_json(path, data)
    return data


def heartbeats(base: Path) -> list[dict[str, Any]]:
    """Every item heartbeat of a project, by item id; the run file is not one."""
    folder = progress_dir(base)
    if not folder.is_dir():
        return []
    out = []
    for path in sorted(folder.glob("*.json")):
        if path.name == RUN_FILE:
            continue
        data = read_json(path)
        if data and data.get("item"):
            out.append(data)
    return out


def _mtime(path: Path) -> str:
    try:
        return str(path.stat().st_mtime_ns)
    except OSError:
        return "-"


def snapshot(root: Path) -> dict[str, Any]:
    """The live view of every project: its open run (if any) and its heartbeats.

    `stamp` changes whenever a heartbeat or the data index changes, so a reader polls this one
    small answer and reloads the data only when the stamp moves.
    """
    root = root.resolve()
    projects = []
    marks: list[str] = []
    for scope in workspace.list_scopes(root):
        base = workspace.scope_dir(root, scope)
        run = read_json(progress_dir(base) / RUN_FILE)
        beats = heartbeats(base)
        marks.append(f"{scope}:{_mtime(dataformat.data_dir(root, scope) / 'index.json')}")
        # File times, not the `updated` field: two writes in one second must still differ.
        folder = progress_dir(base)
        if folder.is_dir():
            marks += [f"{p.name}:{_mtime(p)}" for p in sorted(folder.glob("*.json"))]
        projects.append({"scope": scope, "run": run, "items": beats})
    if workspace.mode_of(root) == "program":
        marks.append(f"*:{_mtime(dataformat.data_dir(root, None) / 'index.json')}")
    stamp = hashlib.sha256("\n".join(marks).encode("utf-8")).hexdigest()[:16]
    return {"stamp": stamp, "projects": projects}


def refresh(root: Path, scope: str | None = None) -> list[str]:
    """Rebuild the graph and every data kind of one project (all projects without scope).

    Best effort, like `dataformat.refresh`: a failure is returned as a warning and never stops
    the caller, because the spec files it records are already written.
    """
    warnings: list[str] = []
    root = root.resolve()
    try:
        graph.build(root, scope)
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        return [f"graph not rebuilt: {exc}"]
    try:
        warnings += dataformat.write_kinds(root, sorted(dataformat.KINDS), scope)
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        warnings.append(f"data not refreshed: {exc}")
    return warnings


def has_data(root: Path, scope: str | None = None) -> bool:
    """True once the data files exist (someone exported them or opened the console)."""
    return (dataformat.data_dir(root.resolve(), scope) / "index.json").is_file()


def refresh_if_shown(root: Path, scope: str | None = None) -> None:
    """Keep existing data files current after a status change; warnings go to stderr.

    A project that never exported data pays nothing: sw-view's doctor offers the first export.
    """
    if not has_data(root, scope):
        return
    for line in refresh(root, scope):
        print(f"warning: {line}", file=sys.stderr)
