#!/usr/bin/env python3
"""Optional status sync to the project's tracker. Files and git are the record; the tracker
only mirrors status, and its own changes are reported as drift, never pulled back.

    status_sync.py enable  [--off]                 opt in (or out): sets tracker.status_sync
    status_sync.py plan    [--feat FEAT-NNN ...] [--remote KEY=Status ...] [--read]
    status_sync.py confirm --confirm "SYNC <SCOPE> <hash>" [same options]
    status_sync.py apply   --confirm "SYNC <SCOPE> <hash>" [same options]   (gh or glab)

The plan derives each published feature's delivery state from its files (spec, review,
accepted, planned, in-development, done, shipped, withdrawn: `progress.delivery_state`) and
maps it to what the tracker shows (`kitlib/tracker.py`, with manifest `status_map` entries on
top): a Jira status; a GitHub Project Status option and open/closed; a GitLab status or
`workflow::` label and open/closed. It compares that with the remote state, which the agent
reads (session tool) and passes as --remote, or which --read fetches through gh/glab.
Rows: `transition` (remote behind), `none`, `drift` (the tracker says done or closed, the
files do not: reported, never pulled back), `read` (remote state not supplied). Execution
happens only after a fresh yes to this exact plan (its token): a session tool per row, or
`apply` through gh/glab with the write log.

Exit codes: 0 plan printed, confirmed or applied, 1 confirm mismatch, 2 blocked or usage,
3 remote failure.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
_source_shared = _here.parent.parent / "_shared" / "scripts"
_local_shared = _here.parent / "_shared" / "scripts"
_shared = _local_shared if _local_shared.is_dir() else _source_shared
if not (_shared / "kitlib").is_dir():
    sys.exit(f"error: shared library missing at {_shared}/kitlib; reinstall this skill")
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from kitlib import (  # noqa: E402,E501
    audience,
    fsio,
    live,
    miniyaml,
    paths,
    progress,
    tracker,
    tracker_cli,
    workspace,
    writelog,
)


def _registry(base: Path) -> dict[str, str]:
    """Spec ID (unqualified) → Tracker key, from .metadata/id-registry.md."""
    path = base / ".metadata" / "id-registry.md"
    out, header = {}, None
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else []:
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header is None:
            header = cells
            continue
        if set("".join(cells)) <= {"-"}:
            continue
        row = dict(zip(header, cells, strict=False))
        key = row.get("Tracker key", "")
        if key and key not in ("—", "-", ""):
            out[row.get("Spec ID", "").split(":")[-1]] = key
    return out


def local_state(base: Path, feat: str) -> str:
    return progress.feature_delivery_state(base, feat)


def _block(manifest: dict) -> tuple[str, dict]:
    """The manifest block that holds the tracker settings (`tracker`, or the older `jira`)."""
    name = "tracker" if isinstance(manifest.get("tracker"), dict) else "jira"
    block = manifest.get(name)
    return name, dict(block) if isinstance(block, dict) else {}


def remote_text(found: tracker.Tracker, state: dict | None) -> str | None:
    """What --read found, in the same words the plan's target uses."""
    if state is None:
        return None
    return tracker.describe(
        {k: v for k, v in state.items() if k in ("status", "project_status", "label", "closed")}
    )


def plan(base: Path, scope: str, manifest: dict, feats: list[str], remote: dict[str, str]) -> dict:
    found = tracker.of(manifest)
    blocked = []
    if not found.configured:
        blocked.append(f"{found.kind} is not configured (workspace.py tracker set)")
    if _block(manifest)[1].get("status_sync") is not True:
        blocked.append("status sync is off (status_sync.py enable, after the owner's yes)")
    keys = _registry(base)
    rows = []
    for feat in sorted(feats or keys):
        key = keys.get(feat)
        if not key:
            continue
        state = local_state(base, feat)
        goal = tracker.target(found, state, manifest)
        want = (
            None
            if goal is None
            else (goal["status"] if found.kind == "jira" else tracker.describe(goal))
        )
        have = remote.get(key)
        done_words = {
            tracker.status_map(found, manifest).get("done"),
            tracker.describe(tracker.target(found, "done", manifest)),
        }
        if want is None:
            action = "none"
        elif have is None:
            action = "read"
        elif have == want:
            action = "none"
        elif state not in ("done", "shipped", "withdrawn") and (
            have in done_words or "closed" in have
        ):
            action = "drift"
        else:
            action = "transition"
        rows.append(
            {
                "feature": feat,
                "key": key,
                "local": state,
                "target": want,
                "set": goal,
                "remote": have,
                "action": action,
            }
        )
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()[:12]
    unread = [r["key"] for r in rows if r["action"] == "read"]
    if unread:
        blocked.append("read the remote status first (--remote or --read): " + ", ".join(unread))
    return {
        "scope": scope,
        "tracker": found.kind,
        "rows": rows,
        "transitions": [r for r in rows if r["action"] == "transition"],
        "drift": [r for r in rows if r["action"] == "drift"],
        "blocked": blocked,
        "token": None if blocked else f"SYNC {scope} {digest}",
    }


def read_remote(manifest: dict, base: Path, feats: list[str], runner=None) -> dict[str, str]:
    found = tracker.of(manifest)
    remote = tracker_cli.adapter(found, runner)
    keys = _registry(base)
    out = {}
    for feat in sorted(feats or keys):
        if keys.get(feat):
            out[keys[feat]] = remote_text(found, remote.read(keys[feat]))
    return out


def apply(manifest: dict, base: Path, result: dict, runner=None) -> list[str]:
    found = tracker.of(manifest)
    remote = tracker_cli.adapter(found, runner)
    log = base / paths.WRITE_LOG
    run = writelog.new_run_id()
    done = []
    for serial, row in enumerate(result["transitions"], 1):
        writelog.intent(log, run, serial, "sw-ship", "status", row["key"], row["target"])
        try:
            remote.apply_status(row["key"], row["set"])
        except tracker_cli.CliError as exc:
            if exc.sent:
                writelog.result(log, run, serial, "error", "failed")
            raise
        writelog.result(log, run, serial, "ok")
        done.append(f"{row['key']} → {row['target']}")
    return done


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("command", choices=["enable", "plan", "confirm", "apply"])
    parser.add_argument("--feat", action="append", default=[])
    parser.add_argument(
        "--remote", action="append", default=[], help="KEY=state read with a session tool"
    )
    parser.add_argument("--read", action="store_true", help="read the remote state with gh/glab")
    parser.add_argument("--confirm")
    parser.add_argument("--off", action="store_true")
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--scope")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace")
        scope = workspace.resolve(root, args.scope, args.feat[0] if args.feat else None, cwd, True)
        base = workspace.scope_dir(root, scope)
        refused = audience.refusal(base, "publish")
        if refused:
            raise ValueError(f"refused: {refused}")
        mpath = base / workspace.FLAT_MANIFEST
        manifest = workspace.load(mpath)
        if args.command == "enable":
            name, block = _block(manifest)
            block["status_sync"] = not args.off
            manifest[name] = block
            fsio.atomic_write(mpath, miniyaml.dumps(manifest))
            print(json.dumps({"status_sync": block["status_sync"]}))
            return 0
        remote = {}
        for pair in args.remote:
            key, _, status = pair.partition("=")
            if not status:
                raise ValueError(f"--remote needs KEY=Status, got {pair!r}")
            remote[key.strip()] = status.strip()
        feats = [f.split(":")[-1] for f in args.feat]
        if args.read:
            remote.update(read_remote(manifest, base, feats))
        result = plan(base, scope, manifest, feats, remote)
        if args.command == "plan":
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 2 if result["blocked"] else 0
        ok = bool(result["token"]) and args.confirm == result["token"]
        if args.command == "apply" and ok:
            if result["tracker"] == "jira":
                raise ValueError("Jira transitions go through the session jira tool")
            print(json.dumps({"applied": apply(manifest, base, result)}, ensure_ascii=False))
            return 0
        print(json.dumps({"confirmed": ok, "transitions": result["transitions"] if ok else []}))
        return 0 if ok else 1
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except tracker_cli.CliError as exc:
        print(f"remote: {exc}", file=sys.stderr)
        return 3
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
