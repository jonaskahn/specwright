"""Live status: what the console shows while work is still running.

Two layers, so a reader can always tell checked work from work in flight:

    heartbeats  `.metadata/run/progress/<ITEM>.json`, one file per item of the open run.
                Written by `batch.py` (claim, settle) and by the item's own worker (`beat`).
                Unchecked: they say who is working on what, never that it is right.
    data        `.metadata/generated/data/*.json`, rebuilt by `refresh` after an item is
                settled (its write guard and checks passed) or a task status is recorded.

Keeping the data fresh, so nobody has to export by hand:

    scripts     every script that writes spec files is wrapped in `fresh_after`: when it ends,
                `sync` rebuilds the data of each shown project whose inputs changed.
    the console `view.py serve` builds the data when it starts, and every `/live` poll runs a
                `Keeper` tick: a file the agent edited by hand (a feature, a plan, a ticked task)
                shows within a poll or two. A project with an open run is left to `batch.py`,
                which refreshes after each settled item, so unchecked writes never show as data.

`refresh` rebuilds the graph and then every data kind in one process, so every file carries the
same `inputsDigest` and the console never sees a half-updated set as stale. It only writes
`.metadata/generated/` (and the generated INDEX.md boards), which nobody hand-writes, so it is
safe while other workers are still writing their own files.
"""

from __future__ import annotations

import functools
import hashlib
import inspect
import json
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from kitlib import activity, dataformat, fsio, graph, history, paths, schema, workspace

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


# Files some kinds read besides the spec files: newer than the index means stale. The activity
# log is one: an agent's "working" or "done" note changes no spec file but must still show.
REPORTS = (paths.LINT_REPORT, paths.RTM, activity.LOG)


def _is_fresh(root: Path, folder: Path, scopes: list[str]) -> bool:
    """True when the index names every kind, from this kit, built from today's inputs."""
    index = read_json(folder / "index.json")
    if not index or index.get("kit") != schema.KIT_VERSION:
        return False
    files = index.get("files") or {}
    if {spec.file for spec in dataformat.KINDS.values()} - set(files):
        return False
    built = (folder / "index.json").stat().st_mtime_ns
    for scope in scopes:
        base = workspace.scope_dir(root, scope)
        for name in REPORTS:
            report = base / name
            if report.is_file() and report.stat().st_mtime_ns > built:
                return False
    digest = dataformat.inputs_digest(root, scopes)
    return all((entry or {}).get("inputsDigest") == digest for entry in files.values())


def running(root: Path, scope: str) -> bool:
    """True while a parallel run of the project is open (batch.py start until finish)."""
    return (progress_dir(workspace.scope_dir(root, scope)) / RUN_FILE).is_file()


def stale(root: Path, scope: str | None = None, create: bool = False) -> list[str]:
    """The projects whose data is out of date; without `create`, only projects already shown."""
    root = root.resolve()
    out: list[str] = []
    for folder, _label, scopes in dataformat.targets(root, scope):
        shown = (folder / "index.json").is_file()
        if not shown and not create:
            continue
        if not _is_fresh(root, folder, scopes):
            out += [s for s in scopes if s not in out]
    return out


def sync(
    root: Path, scope: str | None = None, create: bool = False, skip_running: bool = False
) -> list[str]:
    """Rebuild the data of every project that is stale; a fresh project costs one digest.

    `create` also builds data that was never exported (the console asks for it); `skip_running`
    leaves a project with an open run to batch.py. Returns warnings, never raises for data.
    """
    warnings: list[str] = []
    try:
        todo = stale(root, scope, create)
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        return [f"data not checked: {exc}"]
    if skip_running:
        todo = [s for s in todo if not running(root, s)]
    for name in todo:
        warnings += refresh(root, name)
    return warnings


def refresh_if_shown(root: Path, scope: str | None = None) -> None:
    """Keep existing data files current after a write; warnings go to stderr.

    A project that never exported data pays nothing: `view.py serve` builds it on first open.
    """
    for line in sync(root, scope):
        print(f"warning: {line}", file=sys.stderr)


ROOT_FLAGS = ("--cwd", "--scope-root", "--root")


def _start(argv: list[str] | None) -> Path:
    """Where a script was pointed: its --cwd (or --scope-root, --root), else the first path it
    was given that exists (a draft, a manifest), else the shell folder."""
    args = [str(a) for a in (sys.argv[1:] if argv is None else argv)]
    for i, arg in enumerate(args):
        for flag in ROOT_FLAGS:
            if arg == flag and i + 1 < len(args):
                return Path(args[i + 1])
            if arg.startswith(flag + "="):
                return Path(arg.split("=", 1)[1])
    for arg in args:
        value = arg.split("=", 1)[1] if arg.startswith("--") and "=" in arg else arg
        if value.startswith("-") or ("/" not in value and "\\" not in value):
            continue
        path = Path(value)
        try:
            if path.exists():
                return path if path.is_dir() else path.parent
        except OSError:
            continue
    return Path.cwd()


def after_script(argv: list[str] | None = None) -> None:
    """Bring the shown data up to date after a script ran; quiet when nothing changed."""
    try:
        root = workspace.find_root(_start(argv).resolve())
        # An open run shows checked work only: batch.py refreshes after each settled item.
        lines = sync(root, skip_running=True) if root is not None else []
    except Exception as exc:  # the script's own result stands, whatever the data step does
        lines = [f"data not refreshed: {exc}"]
    for line in lines:
        print(f"warning: {line}", file=sys.stderr)


def fresh_after(main):
    """Wrap a script's `main` so the console data follows whatever the script wrote.

    The exit code is the script's own; a data problem is only a warning on stderr.
    """

    @functools.wraps(main)
    def run(argv=None, *rest, **kwargs):
        args = [str(a) for a in (sys.argv[1:] if argv is None else argv)]
        try:
            root = workspace.find_root(_start(args).resolve())
        except Exception:  # a script pointed nowhere still runs; it only leaves no note
            root = None
        script = Path(inspect.getfile(main))
        # Every spec file's hash, so its history can say what this script changed, and what
        # changed outside the kit before it (kitlib/history.py).
        tracked = history.snapshot(root)
        before = activity.digests(root)
        try:
            return main(argv, *rest, **kwargs)
        finally:
            # The notes go first, so the data the refresh writes already lists them.
            activity.record_changes(root, before, script, args)
            history.settle(
                root,
                tracked,
                activity.script_label(script, args),
                activity.verb(script, args),
                args,
            )
            after_script(argv)

    return run


class Keeper:
    """Keeps a served workspace's data current while the console polls `/live`.

    One tick at most every `gap` seconds and one at a time, so several open tabs never rebuild
    together. A tick that finds nothing changed costs one digest of the inputs per project.
    """

    def __init__(self, root: Path, gap: float = 1.0) -> None:
        self.root = root.resolve()
        self.gap = gap
        self.last = 0.0
        self.lock = threading.Lock()
        self.warnings: list[str] = []

    def tick(self) -> bool:
        now = time.monotonic()
        if now - self.last < self.gap or not self.lock.acquire(blocking=False):
            return False
        try:
            self.last = now
            self.warnings = sync(self.root, create=True, skip_running=True)
            return True
        finally:
            self.lock.release()
