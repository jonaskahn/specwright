#!/usr/bin/env python3
"""Run several items through one station, one item at a time or several at once.

The same loop serves every host. A host without sub-agents takes one item at a time; a host
with them takes every item that may start and gives each to a worker (`--max N` takes fewer).
Either way each item is settled the moment it is done, so its status reaches the console
(sw-view) at once.

    batch.py start --round features|tasks|review|design [--group G] [--items FEAT-001 ...]
    batch.py next   [--max N]            claim the items that may start now
    batch.py beat   ITEM --note TEXT     a worker says what it is doing (its own file only)
    batch.py settle ITEM [--failed WHY]  write guard for this item, then refresh the data
    batch.py retry  ITEM [--approved]    give a failed item back to its worker (once)
    batch.py show                        the run, its items and what each waits for
    batch.py finish [--abandon]          close the run once nothing is working

An item may start when every item of the run it names (feature `depends_on` or `needs_contract`,
same project) is settled; items outside the run count as complete, as in kitlib/waves.py, and
the round's own gate (kitlib/chain.py, kitlib/deps.py) already held back what waits outside
it. `next` re-reads the dependencies each time, so one the lead adds during the run counts from
the next call.

An external builder may record progress by hand while a run goes on (parallel_guard.py,
`--builder-progress`): the start snapshot keeps the text of every feature, tasks and plan file, and
settle lets through a change that is exactly the builder's own fields (a task's Status, Status
by, Evidence, Checks, Blocked because; a feature's or plan's front matter status) and rejects the
rest as a stray write, with the reason. Dev-owned files (`DEV_OWNED`: plans, session prompts,
concern records) are left out of the guard: sw-forge may write them at any time.

Writes: `.metadata/run/progress/` (the run, its guard snapshot, one heartbeat per item) and,
on settle and finish, `.metadata/generated/` (graph and data, kitlib/live.py). Never a spec
file, a record or the registry: those stay the lead's, once, after `finish`.
Settings: `workspace.py governance set parallel auto|on|off` (off: one item at a time).
Exit codes: 0 done, 1 refused or the item failed its guard, 2 usage or unreadable workspace.
"""

from __future__ import annotations

import sys
from pathlib import Path

_here = Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import argparse
import json
import shutil

import parallel_guard

from kitlib import activity, chain, deps, designflow, groups, history, live, paths, recap, workspace

# No plans round: each person's sw-forge plans the free tasks it claims (kitlib/claims.py).
# design: one design subagent per feature draws its pictures (references/design-handoff.md).
ROUNDS = ("features", "tasks", "review", "design")
SNAPSHOT = "_snapshot.json"
# Rebuilt while workers run, never hand-written: the guard leaves them out.
# Generated data, the run's heartbeats, the activity notes every writing script appends, and
# the history lines it adds beside each spec file it touches (kitlib/history.py).
IGNORE = (
    f"{paths.GENERATED}/**",
    f"{live.PROGRESS}/**",
    activity.LOG,
    activity.ATTRIBUTES,
    f"**/*{history.SUFFIX}",
    history.ATTRIBUTES,
    history.MARKER,
)
# Dev-side work goes on beside a BA run and never fails it (kernel.md, Gates): sw-forge writes
# plans and session prompts, a builder's concern records and the write log their records add.
# A BA worker writes none of these; the lead writes records after `finish`.
DEV_OWNED = (
    f"{paths.WORK}/*/FEAT-*/{paths.PLANS}/**",
    f"{paths.WORK}/*/FEAT-*/{paths.CHANGES_DIR}/CR-*/{paths.PLANS}/**",
    f"{paths.CONCERNS}/**",
    paths.WRITE_LOG,
)
MAX_ATTEMPTS = 2  # the first try and one retry; after that the person decides


class Refused(ValueError):
    """The request is understood but not allowed now (exit 1)."""


# ---- items and their files ---------------------------------------------------------------


def allow_patterns(base: Path, feat: str, round_: str) -> list[str]:
    """The files one worker of this round may write, relative to the project folder."""
    rel = paths.feature_dir(base, feat).relative_to(base).as_posix()
    if round_ == "features":
        return [
            f"{rel}/{feat}.*",
            f"{rel}/{paths.DIAGRAMS}/{feat}.*",
            f"{paths.RUN}/work/illustration-{feat}.json",
        ]
    if round_ == "tasks":
        # Tasks are written in the feature's Tasks section.
        return [f"{rel}/{feat}.feature.md"]
    if round_ == "design":
        # The feature's own pictures, and its result file. The foundation feature owns the
        # design system itself (DESIGN.md and the library beside it).
        allowed = [f"{rel}/{designflow.FOLDER}/**", f"{paths.RUN}/work/design-{feat}.json"]
        if (paths.feature_dir(base, feat) / paths.FOUNDATION).is_dir():
            allowed += [f"{rel}/{paths.FOUNDATION}/DESIGN.md", f"{rel}/{paths.FOUNDATION}/docs/**"]
        return allowed
    return [f"{rel}/{paths.REVIEW}/**"]


def default_items(base: Path, round_: str, group: str) -> list[str]:
    """What the round would work on when the lead names nothing."""
    state = chain.group_state(base, group)["features"]
    if round_ == "features":
        return [f for f, row in state.items() if row["feature"]["state"] != "confirmed"]
    if round_ == "tasks":
        return [
            f
            for f, row in state.items()
            if row["tasks"]["state"] in ("missing", "stale-feature")
            and not chain.tasks_gate(base, f)
        ]
    if round_ == "design":
        return designflow.to_draw(base, list(state))
    return []


def depends(base: Path, run: dict, item: str) -> list[str]:
    """Items of this run that must be settled before `item` starts."""
    if run["round"] in ("review", "design"):
        return []
    # Both kinds order the writing. Another project's feature is never part of a run.
    scope = str(workspace.load(base / workspace.FLAT_MANIFEST).get("scope") or "")
    root = workspace.find_root(base) or base
    return [d for d in deps.local(root, scope, item) if d in run["items"] and d != item]


# ---- run state ----------------------------------------------------------------------------


def _run_path(base: Path) -> Path:
    return live.progress_dir(base) / live.RUN_FILE


def load_run(base: Path) -> dict:
    run = live.read_json(_run_path(base))
    if not run:
        raise Refused("no open run; start one with batch.py start --round ...")
    return run


def save_run(base: Path, run: dict) -> None:
    run["updated"] = live.now()
    live.write_json(_run_path(base), run)


def slots(root: Path, scope: str) -> tuple[str, int | None]:
    """The parallel mode and how many items may work at once: one when off, else no cap."""
    mode = workspace.governance(root, scope)["parallel"]
    return mode, 1 if mode == "off" else None


def states(base: Path, run: dict) -> dict[str, dict]:
    beats = {b["item"]: b for b in live.heartbeats(base)}
    return {item: beats.get(item, {"item": item, "state": "queued"}) for item in run["items"]}


def overview(base: Path, root: Path, scope: str, run: dict) -> dict:
    """Every item by state; a queued item says what it waits for."""
    current = states(base, run)
    by_state: dict[str, list] = {"working": [], "settled": [], "failed": [], "ready": []}
    waiting = []
    for item, beat in current.items():
        state = beat.get("state")
        if state in ("working", "settled", "failed"):
            entry = item if state != "failed" else {"item": item, "why": beat.get("why")}
            by_state[state].append(entry)
            continue
        unmet = [d for d in depends(base, run, item) if current[d].get("state") != "settled"]
        if unmet:
            waiting.append({"item": item, "waits_for": unmet})
        else:
            by_state["ready"].append(item)
    mode, at_once = slots(root, scope)
    out = {
        "round": run["round"],
        "group": run.get("group"),
        "parallel": mode,
        "at_once": at_once,
        **by_state,
        "waiting": waiting,
        "done": not by_state["working"] and not by_state["ready"] and not waiting,
    }
    if not by_state["working"] and not by_state["ready"] and waiting:
        blocked = sorted({d for w in waiting for d in w["waits_for"]})
        out["stuck"] = (
            f"nothing can start: {', '.join(blocked)} must settle first "
            "(a failed item, or a dependency cycle that lint reports)"
        )
    return out


# ---- commands -----------------------------------------------------------------------------


def cmd_start(root: Path, scope: str, base: Path, args) -> dict:
    if live.read_json(_run_path(base)):
        raise Refused("a run is already open; finish it first (batch.py show, batch.py finish)")
    group = args.group or chain.current_group(base) or (groups.names(base) or [None])[-1]
    items = [i.split(":")[-1] for i in (args.items or [])]
    if not items:
        if args.round == "review":
            raise Refused("name the features to review with --items")
        if group is None:
            raise Refused("no group to work on; name one with --group")
        items = default_items(base, args.round, group)
    if not items:
        raise Refused(f"nothing to do in the {args.round} round of group {group}")
    for item in items:
        if not paths.feature_dir(base, item).is_dir():
            raise Refused(f"{item} has no folder in this project")
    if len(set(items)) != len(items):
        raise ValueError("an item is listed twice")
    folder = live.progress_dir(base)
    if folder.is_dir():
        shutil.rmtree(folder)  # heartbeats of a run that was never finished
    # Refresh first: a first refresh may create ignore files the guard would call stray.
    warnings = live.refresh(root, scope)
    folder.mkdir(parents=True)
    live.write_json(folder / SNAPSHOT, parallel_guard.snapshot(base))
    run = {
        "round": args.round,
        "group": group,
        "items": items,
        "allow": {item: allow_patterns(base, item, args.round) for item in items},
        "started": live.now(),
    }
    save_run(base, run)
    return {**overview(base, root, scope, run), "warnings": warnings}


def cmd_next(root: Path, scope: str, base: Path, args) -> dict:
    run = load_run(base)
    view = overview(base, root, scope, run)
    cap = view["at_once"]
    free = len(view["ready"]) if cap is None else cap - len(view["working"])
    if args.max is not None:
        free = min(free, args.max - len(view["working"]))
    claimed = []
    for item in view["ready"][: max(free, 0)]:
        live.beat(base, item, "working", round=run["round"], attempt=1, note=None, why=None)
        claimed.append({"item": item, "allow": run["allow"][item]})
    save_run(base, run)
    view = overview(base, root, scope, run)
    return {**view, "claimed": claimed}


def _beat_of(base: Path, run: dict, item: str) -> dict:
    if item not in run["items"]:
        raise Refused(f"{item} is not part of this run")
    return live.read_json(live.heartbeat_path(base, item)) or {}


def cmd_beat(root: Path, scope: str, base: Path, args) -> dict:
    run = load_run(base)
    item = args.item.split(":")[-1]
    if _beat_of(base, run, item).get("state") != "working":
        raise Refused(f"{item} is not working; only a claimed item reports progress")
    return live.beat(base, item, note=args.note.strip() or None)


def cmd_settle(root: Path, scope: str, base: Path, args) -> dict:
    run = load_run(base)
    item = args.item.split(":")[-1]
    if _beat_of(base, run, item).get("state") != "working":
        raise Refused(f"{item} is not working; claim it with batch.py next first")
    saved = live.read_json(live.progress_dir(base) / SNAPSHOT)
    if saved is None:
        raise ValueError("the run's guard snapshot is missing; finish and start the run again")
    before, texts = parallel_guard.load_snapshot(saved)
    # An external builder records progress by hand while the run goes on: only its own fields
    # in a tasks, feature or plan file pass, judged against the baseline kept at start.
    builder = parallel_guard.Builder(before, texts, parallel_guard.reader(base))
    guard = parallel_guard.compare(
        before,
        parallel_guard.tree(base),
        run["allow"],
        only=item,
        ignore=[*IGNORE, *DEV_OWNED],
        builder=builder,
    )
    problems = [
        f"stray write: {p}" + (f" ({guard['reasons'][p]})" if p in guard["reasons"] else "")
        for p in guard["stray"]
    ]
    problems += [f"collision: {c['path']} ({', '.join(c['workers'])})" for c in guard["collisions"]]
    if args.failed:
        problems.insert(0, args.failed.strip())
    files = guard["owned"].get(item, [])
    if problems:
        live.beat(base, item, "failed", why="; ".join(problems), files=files)
        save_run(base, run)
        return {"item": item, "settled": False, "problems": problems, "files": files}
    live.beat(base, item, "settled", why=None, files=files, note=None)
    if item.startswith("FEAT-"):
        recap.stamp_feature(base, item)  # after the guard: the kit's own front matter
    save_run(base, run)
    warnings = live.refresh(root, scope)
    return {
        "item": item,
        "settled": True,
        "files": files,
        "builder_progress": guard["progress"],
        "warnings": warnings,
        "next": overview(base, root, scope, run),
    }


def cmd_retry(root: Path, scope: str, base: Path, args) -> dict:
    run = load_run(base)
    item = args.item.split(":")[-1]
    beat = _beat_of(base, run, item)
    if beat.get("state") != "failed":
        raise Refused(f"{item} has not failed")
    attempt = int(beat.get("attempt") or 1) + 1
    if attempt > MAX_ATTEMPTS and not args.approved:
        raise Refused(
            f"{item} failed twice: show the person why ({beat.get('why')}); "
            "retry again only after their yes, with --approved"
        )
    live.beat(base, item, "working", attempt=attempt, why=None, note="retry")
    save_run(base, run)
    return {"item": item, "attempt": attempt, "allow": run["allow"][item]}


def cmd_show(root: Path, scope: str, base: Path, args) -> dict:
    run = load_run(base)
    return {**overview(base, root, scope, run), "items": list(states(base, run).values())}


def cmd_finish(root: Path, scope: str, base: Path, args) -> dict:
    run = load_run(base)
    view = overview(base, root, scope, run)
    if view["working"] and not args.abandon:
        raise Refused(
            f"still working: {', '.join(view['working'])}; settle them, or --abandon "
            "to close the run and check those items by hand"
        )
    shutil.rmtree(live.progress_dir(base))
    warnings = live.refresh(root, scope)
    return {
        "round": run["round"],
        "settled": view["settled"],
        "failed": view["failed"],
        "not_started": view["ready"] + [w["item"] for w in view["waiting"]],
        "abandoned": view["working"] if args.abandon else [],
        "warnings": warnings,
    }


COMMANDS = {
    "start": cmd_start,
    "next": cmd_next,
    "beat": cmd_beat,
    "settle": cmd_settle,
    "retry": cmd_retry,
    "show": cmd_show,
    "finish": cmd_finish,
}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name: str, text: str) -> argparse.ArgumentParser:
        command = sub.add_parser(name, help=text)
        command.add_argument("--cwd", default=".")
        command.add_argument("--scope")
        return command

    start = add("start", "open a run for one round")
    start.add_argument("--round", required=True, choices=ROUNDS)
    start.add_argument("--group", help="the group to work on (default: the current group)")
    start.add_argument("--items", nargs="+", help="the features of the run (default: the round's)")
    nxt = add("next", "claim the items that may start now")
    nxt.add_argument("--max", type=int, help="take at most this many working at once")
    beat = add("beat", "a worker reports what it is doing")
    beat.add_argument("item")
    beat.add_argument("--note", required=True)
    settle = add("settle", "check one finished item and refresh the data")
    settle.add_argument("item")
    settle.add_argument("--failed", metavar="WHY", help="the item's own check failed: why")
    retry = add("retry", "give a failed item back to its worker")
    retry.add_argument("item")
    retry.add_argument("--approved", action="store_true", help="the person said yes to retry")
    add("show", "the run and its items")
    finish = add("finish", "close the run")
    finish.add_argument("--abandon", action="store_true", help="close with items still working")
    return parser


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    if getattr(args, "max", None) is not None and args.max < 1:
        print("error: --max must be 1 or more", file=sys.stderr)
        return 2
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace; run the sw-start workspace setup first")
        item = getattr(args, "item", None) or (
            args.items[0] if getattr(args, "items", None) else None
        )
        scope = workspace.resolve(root, args.scope, item, cwd, args.command != "show")
        base = workspace.scope_dir(root, scope)
        result = COMMANDS[args.command](root, scope, base, args)
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=1, sort_keys=True))
    return 1 if args.command == "settle" and not result["settled"] else 0


if __name__ == "__main__":
    sys.exit(main())
