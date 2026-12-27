#!/usr/bin/env python3
"""Everything the kit already holds about one item, in one read-only answer.

    explain.py pack <ref>          the item, where it stands, the next step and its owner,
                                   what helps (rules, decisions, sources, design, conventions,
                                   code, scripts), what a change reaches, and what is missing
    explain.py search <words>...   spec files whose text holds every word, when no ID, alias
                                   or title names the item

<ref> is an ID (FEAT-004, AC-004-2, TASK-004-1, BR-002, Q-003, DEC-001), an alias, a
Tracker key (`tracker:PROJ-12`) or a title fragment. A name that fits several items lists
them and exits 3; it never picks one. Writes no spec, record or tracker: at most it rebuilds
the derived graph under `.metadata/generated/` when it is stale.

Common: --cwd <project> [--scope S] [--format text|json].
Exit codes: 0 ok, 2 usage or unreadable workspace, 3 unknown or ambiguous name (candidates
are listed).
"""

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

import argparse  # noqa: E402
import json  # noqa: E402
from typing import Any  # noqa: E402

from kitlib import (  # noqa: E402
    changes,
    concerns,
    graph,
    graph_query,
    increment,
    paths,
    recap,
    workspace,
)

EXIT_ERROR, EXIT_ASK = 2, 3
SEARCH_LIMIT, SEARCH_FILES, SEARCH_BYTES = 10, 2000, 1_000_000
SEARCH_FOLDERS = ("work", "records", "analysis")

# What each station waits for, and which skill moves it.
STATION_NEXT = {
    "shape": ("sw-craft", "shape the idea and split it into features"),
    "spec": ("sw-craft", "write or finish the feature"),
    "review": ("sw-craft", "review the feature; the owner accepts it"),
    "tasks": ("sw-craft", "write and confirm the feature's tasks"),
    "plan": ("sw-forge", "plan the confirmed tasks (on the person's request)"),
    "publish": ("sw-ship", "publish to the tracker (only when asked)"),
}
ROLE_ORDER = (
    "objective",
    "rule",
    "decision",
    "question",
    "change-request",
    "amendment",
    "source",
    "snapshot",
    "idea",
    "diagram",
    "scenario",
    "artifact",
    "code",
)


class Ask(Exception):
    """The name fits no item, or several: the caller lists the candidates."""

    def __init__(self, message: str, options: list[str]) -> None:
        super().__init__(message)
        self.options = options


def _open(cwd: Path, scope: str | None, ref: str | None):
    root = workspace.find_root(cwd)
    if root is None:
        raise ValueError("no workspace; run /sw-start first")
    if scope is None and ref and ":" in ref and not ref.startswith(("tracker:", "code:")):
        scope = ref.split(":", 1)[0]
    if scope is None:
        if workspace.mode_of(root) == "flat":
            scope = workspace.list_scopes(root)[0]
        else:
            scope = workspace.resolve(root, None, None, cwd, False)
    workspace.resolve(root, scope, None, cwd, False)
    return root, scope, workspace.scope_dir(root, scope)


def _fresh_store(root: Path, scope: str) -> tuple[graph_query.Store, bool]:
    store = graph_query.Store(root, scope)
    if store.freshness() == "fresh":
        return store, False
    graph.build(root, scope)
    return graph_query.Store(root, scope), True


def _bare(key: str) -> str:
    return key.split(":", 1)[1] if ":" in key else key


# ---------------------------------------------------------------------------
# search: plain words inside the spec files
# ---------------------------------------------------------------------------


def _owner_of(rel: str) -> str:
    for part in rel.split("/"):
        if part.startswith(("FEAT-", "CR-", "Q-", "DEC-", "TC-", "BO-", "IDEA-")):
            return part.split(".")[0].split("--")[0]
    return "-"


def search(base: Path, words: list[str], limit: int = SEARCH_LIMIT) -> list[dict[str, Any]]:
    needles = [w.casefold() for w in words if w.strip()]
    if not needles:
        raise ValueError("give at least one word to search for")
    hits = []
    seen = 0
    for folder in SEARCH_FOLDERS:
        for path in sorted((base / folder).rglob("*.md")):
            if seen >= SEARCH_FILES:
                break
            seen += 1
            if paths.is_view(path, base) or path.stat().st_size > SEARCH_BYTES:
                continue
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError):
                continue
            low = [line.casefold() for line in lines]
            whole = "\n".join(low)
            if not all(n in whole for n in needles):
                continue
            first = next((i for i, line in enumerate(low) if needles[0] in line), 0)
            rel = path.relative_to(base).as_posix()
            hits.append(
                {
                    "item": _owner_of(rel),
                    "file": f"{rel}:{first + 1}",
                    "count": sum(line.count(n) for line in low for n in needles),
                    "line": lines[first].strip()[:160],
                }
            )
    hits.sort(key=lambda h: (-h["count"], h["file"]))
    return hits[:limit]


# ---------------------------------------------------------------------------
# pack: one item, everything the kit already knows about it
# ---------------------------------------------------------------------------


def _resolve(store: graph_query.Store, base: Path, ref: str) -> str:
    try:
        return store.resolve(ref, fuzzy=True)
    except graph_query.QueryError as exc:
        if exc.options:
            raise Ask(str(exc), exc.options) from exc
        found = search(base, ref.split())
        options = [f"{h['item']}  {h['file']}  {h['line']}" for h in found]
        raise Ask(f"no item is known as: {ref}", options) from exc


def _feature_of(store: graph_query.Store, key: str) -> list[str]:
    node = store.node(key)
    kind = node["kind"] if node else ""
    if kind == "feat":
        return [key]
    if ":group/" in key:
        return sorted(e.src for e in store.edges_for({key}, "in") if e.rel == "member_of")
    parents = [e.src for e in store.edges_for({key}, "in") if e.rel in ("has_ac", "has_task")]
    if parents:
        return sorted(set(parents))
    if key.startswith("tracker:"):
        return sorted(e.src for e in store.edges_for({key}, "in") if e.rel == "published_as")
    affected = {
        e.dst for e in store.edges_for({key}, "out") if e.rel == "affects" and ":FEAT-" in e.dst
    }
    return sorted(affected | set(graph_query.impact(store, key)["features"]))


def _related(store: graph_query.Store, feat: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for line in graph_query.context(store, feat, False, 0):
        role, _, rest = line.partition(": ")
        if role in ("self", "feature", "group"):
            continue
        key, _, loc = rest.partition(" ")
        loc = loc.split(" hash=")[0]
        out.setdefault(role, []).append(f"{_bare(key)} @ {loc}" if loc else _bare(key))
    return {role: out[role] for role in ROLE_ORDER if role in out} | {
        role: rows for role, rows in out.items() if role not in ROLE_ORDER
    }


def _code(store: graph_query.Store, feat: str) -> dict[str, list[str]]:
    children = {e.dst for e in store.edges_for({feat}, "out") if e.rel in ("has_ac", "has_task")}
    found: dict[str, list[str]] = {"exists": [], "missing": [], "other": []}
    for e in store.edges_for({feat, *children}, "out"):
        if e.rel != "touches":
            continue
        name = e.dst[5:] if e.dst.startswith("code:") else e.dst
        found.get(e.res, found["other"]).append(name)
    return {k: sorted(set(v)) for k, v in found.items() if v}


def _design(base: Path, code_root: Path | None) -> list[str]:
    out = []
    design = paths.design_set_dir(base)
    if design.is_dir():
        out += [p.relative_to(base).as_posix() for p in sorted(design.glob("*.md"))][:10]
    if code_root is not None:
        screens = code_root / "docs" / "design" / "screens"
        for p in sorted(screens.glob("*.md"))[:20]:
            out.append(p.relative_to(code_root).as_posix())
        for name in ("DESIGN.md",):
            if (code_root / name).is_file():
                out.append(name)
    return out


def _conventions(code_root: Path | None) -> list[str]:
    if code_root is None:
        return []
    out = [n for n in ("AGENTS.md", "CONTRIBUTING.md") if (code_root / n).is_file()]
    folder = code_root / "docs" / "conventions"
    out += [p.relative_to(code_root).as_posix() for p in sorted(folder.glob("*.md"))]
    if (code_root / "docs" / "architecture.md").is_file():
        out.append("docs/architecture.md")
    return out


def _concerns_of(base: Path, feat: str) -> list[str]:
    bare = _bare(feat)
    rows = []
    for state, items in concerns.listing(base).items():
        if state in ("deferred", "absorbed_unreported"):
            continue
        for row in items:
            if any(_bare(t).startswith(bare) for t in row.get("touches", [])):
                rows.append(f"{concerns.line(row)}: {state}")
    return rows


def _next(
    base: Path, feat: str, life: dict[str, Any], touched: list[str], status: str
) -> list[dict]:
    bare = _bare(feat)
    steps = [
        {
            "skill": "sw-forge" if change["stage"] in ("plan", "build") else "sw-craft",
            "what": f"open change {_bare(change['id'])}: {change['next']}",
            "command": "",
        }
        for change in changes.open_rows(base, feat.split(":")[0], {bare})
    ]
    for q in life.get("blocked_by_q") or []:
        steps.append(
            {
                "skill": "sw-craft",
                "what": f"answer {_bare(q)} first: it holds {bare}",
                "command": f"record.py q answer {_bare(q)} …",
            }
        )
    for blocker in life.get("blockers") or []:
        steps.append({"skill": "-", "what": f"clear the blocker: {blocker}", "command": ""})
    station = life.get("station", "")
    if station in STATION_NEXT and not (
        station == "plan" and (life.get("planning") or {}).get("passing")
    ):
        skill, what = STATION_NEXT[station]
        steps.append({"skill": skill, "what": what, "command": f"/{skill} {bare}"})
    if status in increment.ACCEPTED or status in increment.BUILDING:
        how = (
            "a nested change request under the same feature (" + "; ".join(touched) + ")"
            if touched
            else "in place: no task has started"
        )
        steps.append(
            {
                "skill": "sw-craft",
                "what": f"to change it: {how}",
                "command": f"record.py change --of {bare} --title …",
            }
        )
    return steps


def _gaps(
    store: graph_query.Store,
    base: Path,
    feat: str,
    life: dict[str, Any],
    rec: dict[str, Any],
    code: dict[str, list[str]],
    code_root: Path | None,
) -> list[dict[str, str]]:
    bare = _bare(feat)
    gaps: list[dict[str, str]] = []

    def add(code_: str, what: str, fix: str) -> None:
        gaps.append({"code": code_, "what": what, "fix": fix})

    if rec.get("feature_document") is None:
        add("X01", f"{bare} is reserved but not written", f"sw-craft writes {bare}")
        return gaps
    for q, state in sorted((rec.get("questions") or {}).items()):
        if state in ("open", "missing"):
            add("X02", f"question {q} is {state}", "the owner answers it (sw-craft or console)")
    if life.get("approval") in ("stale", "invalidated"):
        add("X03", f"the accept of {bare} is {life['approval']}", "sw-craft review, then accept")
    status = rec.get("status", "")
    if status in increment.ACCEPTED and not rec.get("tasks"):
        add("X04", f"{bare} is accepted but has no tasks", "sw-craft writes the tasks")
    if rec.get("tasks") and not rec.get("plans") and life.get("station") == "plan":
        add("X05", f"{bare} has confirmed tasks but no plan", f"/sw-forge {bare}, when asked")
    for e in store.edges_for({feat}, "out"):
        if e.res == "unresolved":
            add("X06", f"link {e.rel} to {_bare(e.dst)} points at nothing", f"{e.file}:{e.line}")
    for name in code.get("missing", []):
        add("X07", f"code path {name} named in a plan does not exist", "check the plan's Files:")
    if code and code_root is None:
        add("X08", "the plan names code but no code root is registered", "sw-craft as-is")
    brief = recap.brief_state(paths.feature_doc(base, bare))
    if brief in ("missing", "stale"):
        add("X09", f"the brief of {bare} is {brief}", "recap.py brief <file> --text …")
    if not (rec.get("feature_document") or {}).get("criteria"):
        add("X10", f"{bare} has no acceptance criteria", "sw-craft adds them")
    return gaps


def _scripts(bare: str, code_root: Path | None) -> list[str]:
    out = [
        f"recap.py feature {bare}",
        f"graph.py context {bare} --with-text --budget 4000",
        f"graph.py impact {bare}",
        f"chain.py changes {bare}",
        f"forge.py show --feat {bare}  (sw-forge)",
    ]
    if code_root is not None:
        out.append("analyze.py area <keyword>  (sw-craft, code pointers)")
    return out


def pack(cwd: Path, scope: str | None, ref: str) -> dict[str, Any]:
    root, scope, base = _open(cwd, scope, ref)
    store, rebuilt = _fresh_store(root, scope)
    key = _resolve(store, base, ref)
    node = store.node(key) or {}
    feats = _feature_of(store, key)
    code_root = workspace.code_root(root, scope)
    out: dict[str, Any] = {
        "graph": "rebuilt" if rebuilt else "fresh",
        "item": {
            "key": key,
            "kind": node.get("kind", ""),
            "title": node.get("title", ""),
            "status": node.get("status", ""),
            "at": node.get("loc", ""),
            "aliases": [a for a in node.get("aliases", "").split("|") if a],
        },
        "features": [_bare(f) for f in feats],
        "design": _design(base, code_root),
        "conventions": _conventions(code_root),
        "code_root": _code_root_label(root, code_root),
    }
    if len(feats) > 1:
        out["feature_states"] = [
            {
                "feature": _bare(row["id"]),
                "station": row.get("station"),
                "status": row.get("status"),
                "open_q": [_bare(q) for q in row.get("open_q") or []],
            }
            for row in graph_query.board(store)
            if row.get("id") in feats
        ]
    if key in feats or len(feats) == 1:
        feat = feats[0]
        bare = _bare(feat)
        boards = graph_query.board(store, feat)
        life = boards[0] if boards else {}
        rec = recap.feature(base, bare)
        touched = increment.touched(base, bare)
        code = _code(store, feat)
        out["state"] = {
            "station": life.get("station"),
            "condition": life.get("condition"),
            "status": rec.get("status") or node.get("status", ""),
            "approval": life.get("approval_label"),
            "brief": recap.brief_of(paths.feature_doc(base, bare)),
            "counts": {
                k: v
                for k, v in (rec.get("feature_document") or {}).items()
                if k != "questions" and v not in ([], "", None)
            },
            "tasks": rec.get("tasks") or [],
            "progress": rec.get("progress", ""),
            "plans": [p.get("file") for p in rec.get("plans") or []],
            "questions": rec.get("questions") or {},
            "concerns": _concerns_of(base, feat),
            "touched": touched,
        }
        out["next"] = _next(base, feat, life, touched, out["state"]["status"])
        out["helps"] = _related(store, feat) | ({"code": code} if code else {})
        out["scripts"] = _scripts(bare, code_root)
        out["gaps"] = _gaps(store, base, feat, life, rec, code, code_root)
    if node:
        reach = graph_query.impact(store, key)
        for feat in feats:
            if feat not in reach["features"]:
                more = graph_query.impact(store, feat)
                reach = {k: sorted(set(reach[k]) | set(more[k])) for k in reach}
        out["impact"] = reach
    return out


def _code_root_label(root: Path, code_root: Path | None) -> str | None:
    if code_root is None:
        return None
    repo = workspace.code_repo_root(root)
    try:
        rel = code_root.resolve().relative_to(repo.resolve()).as_posix() if repo else ""
    except ValueError:
        rel = ""
    return rel or "."


# ---------------------------------------------------------------------------
# output
# ---------------------------------------------------------------------------


def _text(data: dict[str, Any]) -> str:
    item = data["item"]
    lines = [
        f"graph: {data['graph']}",
        f"item: {item['key']} [{item['kind']}] {item['status']} {item['title']} @ {item['at']}",
    ]
    if item["aliases"]:
        lines.append("aliases: " + ", ".join(item["aliases"]))
    lines.append("features: " + (", ".join(data["features"]) or "none"))
    for row in data.get("feature_states", []):
        held = f", held by {', '.join(row['open_q'])}" if row["open_q"] else ""
        lines.append(f"feature: {row['feature']} {row['station']} ({row['status']}){held}")
    state = data.get("state")
    if state:
        lines.append(
            f"state: {state['station']} ({state['condition']}), status {state['status']}, "
            f"approval {state['approval']}"
        )
        if state["brief"]:
            lines.append(f"brief: {state['brief']}")
        counts = ", ".join(f"{k} {v}" for k, v in state["counts"].items())
        if counts:
            lines.append(f"counts: {counts}")
        for task in state["tasks"]:
            lines.append(f"task: {task['id']} {task['status']} {task['title']}")
        for plan in state["plans"]:
            lines.append(f"plan: {plan}")
        for q, s in state["questions"].items():
            lines.append(f"question: {q} {s}")
        for row in state["concerns"]:
            lines.append(f"concern: {row}")
        if state["touched"]:
            lines.append("touched: " + "; ".join(state["touched"]))
    for step in data.get("next", []):
        cmd = f"  [{step['command']}]" if step["command"] else ""
        lines.append(f"next: {step['skill']}: {step['what']}{cmd}")
    for role, rows in (data.get("helps") or {}).items():
        if isinstance(rows, dict):
            for res, names in rows.items():
                lines.append(f"helps {role} ({res}): " + ", ".join(names))
        else:
            lines += [f"helps {role}: {row}" for row in rows]
    for name in data.get("design", []):
        lines.append(f"helps design: {name}")
    for name in data.get("conventions", []):
        lines.append(f"helps convention: {name}")
    for cmd in data.get("scripts", []):
        lines.append(f"script: {cmd}")
    impact = data.get("impact")
    if impact:
        lines += [
            f"impact {k}: {', '.join(_bare(v) for v in vals) or 'none'}"
            for k, vals in impact.items()
        ]
    gaps = data.get("gaps")
    if gaps is not None:
        lines += [f"gap {g['code']}: {g['what']} -> {g['fix']}" for g in gaps] or ["gaps: none"]
    return "\n".join(lines)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("pack", "search"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--cwd", default=".")
        cmd.add_argument("--scope")
        cmd.add_argument("--format", choices=["text", "json"], default="text")
        if name == "pack":
            cmd.add_argument("ref")
        else:
            cmd.add_argument("words", nargs="+")
            cmd.add_argument("--limit", type=int, default=SEARCH_LIMIT)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    cwd = Path(args.cwd).resolve()
    try:
        if args.command == "search":
            _root, _scope, base = _open(cwd, args.scope, None)
            hits = search(base, args.words, max(1, min(args.limit, 50)))
            if args.format == "json":
                print(json.dumps({"hits": hits}, indent=1))
            else:
                rows = [f"{h['item']}\t{h['file']}\t{h['line']}" for h in hits]
                print("\n".join(rows) or "no spec file holds every word")
            return 0
        data = pack(cwd, args.scope, args.ref)
        print(json.dumps(data, indent=1) if args.format == "json" else _text(data))
        return 0
    except Ask as ask:
        print(f"error: {ask}", file=sys.stderr)
        for option in ask.options:
            print(f"  candidate: {option}", file=sys.stderr)
        return EXIT_ASK
    except workspace.AskUser as ask:
        print(f"{ask} options: {ask.options}", file=sys.stderr)
        return EXIT_ASK
    except graph_query.QueryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return exc.code
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
