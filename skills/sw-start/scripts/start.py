#!/usr/bin/env python3
"""Report where a Specwright workspace stands and which skill comes next. Read-only.

Exit codes: 0 report produced, 2 usage or unreadable workspace, 3 a choice is required
(for example two spec roots in one folder). With --hook it prints at most ten lines, and
nothing at all when no spec root is found.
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

import argparse
import json

from kitlib import (  # noqa: E402
    activity,
    adopt,
    baseline,
    coderoots,
    concerns,
    console_act,
    design,
    foundation,
    frontmatter,
    graph_query,
    guard,
    handoff,
    hashing,
    history,
    identity,
    index,
    invest,
    live,
    paths,
    runtime,
    schema,
    specrepo,
    stack,
    stack_advisor,
    taskdoc,
    workspace,
)

CODE_MARKERS = (
    "package.json",
    "pyproject.toml",
    "go.mod",
    "Cargo.toml",
    "pom.xml",
    "build.gradle",
    "Gemfile",
    "composer.json",
    "src",
    "app",
    "lib",
)


def _status_counts(folder, pattern):
    counts = {}
    for path in sorted(folder.glob(pattern)) if folder.is_dir() else []:
        if path.is_symlink() or path.name.endswith(".card.md") or path.name == paths.VIEW_NAME:
            continue
        parsed = frontmatter.parse(path.read_text(encoding="utf-8"))
        status = str((parsed.fm or {}).get("status", "unknown"))
        counts[status] = counts.get(status, 0) + 1
    return counts


def baseline_state(root, scope, base, store, fresh):
    """Where an existing-baseline start stands: sources, snapshots and the legacy register."""
    sources = workspace.source_list(root, scope)
    snapshots = [p for p in (base / paths.SOURCES).glob("SRC-*.md") if not p.is_symlink()]
    register = index.read_register(base / baseline.REGISTER)
    mapped = set()
    if fresh:
        for node in store.nodes():
            if node["kind"] == "feat":
                mapped |= {a.casefold() for a in node.get("aliases", "").split("|") if a}
    unmapped = [r["legacy_id"] for r in register or [] if r["legacy_id"].casefold() not in mapped]
    return {
        "sources_registered": len(sources),
        "snapshots": len(snapshots),
        "register_items": len(register) if register is not None else None,
        "legacy_unmapped": len(unmapped),
    }


def baseline_step(state):
    """(skill, evidence, action) for the next existing-baseline step, or None.

    The flow applies while imported or registered sources exist but nothing has been shaped yet.
    """
    b = state["baseline"]
    started = b["sources_registered"] or b["snapshots"]
    if not started or state["ideas"] or state["feats"]:
        return None
    if b["register_items"] is not None:
        return (
            "sw-craft",
            f"a legacy register of {b['register_items']} item(s) is imported and not yet shaped",
            "baseline.py propose-grouping, then reserve and brief for each group",
        )
    if b["snapshots"]:
        return (
            "sw-craft",
            f"{b['snapshots']} snapshot(s) exist and no legacy register is imported",
            "baseline.py import-register <legacy register file> --dry-run",
        )
    return (
        "sw-craft",
        f"{b['sources_registered']} source(s) are registered and nothing is imported",
        "bulk_import.py --batch-id <id> --list-file <list> --dry-run",
    )


def scope_state(root, scope):
    base = workspace.scope_dir(root, scope)
    raw = base / paths.SOURCES / "raw"
    sources = (
        sum(1 for p in raw.rglob("*") if p.is_file() and p.name != ".gitkeep")
        if raw.is_dir()
        else 0
    )
    tasks = set(taskdoc.features(base))
    feats = _status_counts(base / paths.WORK, "*/FEAT-*/*.feature.md")
    drafts = paths.feature_ids(base)
    open_q = sum(
        n for s, n in _status_counts(base / paths.QUESTIONS, "Q-*.md").items() if s in schema.OPEN_Q
    )
    store = graph_query.Store(root, scope)
    freshness = store.freshness()
    rules = workspace.governance(root, scope)
    state_baseline = baseline_state(root, scope, base, store, freshness == "fresh")
    return {
        "baseline": state_baseline,
        "scope": scope,
        "sources": sources,
        "ideas": _status_counts(base / paths.IDEAS, "*.md"),
        "feats": feats,
        "feat_ids": drafts,
        "with_tasks": sorted(tasks),
        "open_questions": open_q,
        "concerns": _concern_counts(base),
        "graph": freshness,
        "graph_cmd": graph_command(root, scope),
        "output_default": workspace.output_default(root, scope),
        "flow": rules["flow"],
        "audience": rules["audience"],
        "work": work_state(root, scope),
        "agents": activity.agents(activity.read(base, 2 * activity.KEEP)),
        "board": graph_query.board(graph_query.Store(root, scope)) if freshness == "fresh" else [],
    }


def work_state(root, scope):
    """Where the work stands: the groups in work order, the current group and its round.

    Work goes one group at a time: each feature is written with its tasks and accepted with
    them, then the next group (`_shared/scripts/chain.py status`). `order_problems` lists
    dependencies that point at a later group; settle them (reorder the groups or move a
    feature) before new work.
    """
    from kitlib import chain, groups, waves

    base = workspace.scope_dir(root, scope)
    found = chain.status(base)
    rows = []
    for group in found["groups"]:
        wave = waves.feature_docs(base, group["group"])
        rows.append(
            {
                "group": group["group"],
                "goal": group.get("goal", ""),
                "round": group["round"],
                "features": [
                    {
                        "id": feat,
                        "wave": wave.get(feat, 0),
                        "feature": row["feature"]["state"],
                        "tasks": row["tasks"]["state"],
                        "plans": f"{row['plan']['covered']}/{row['plan']['tasks']}",
                    }
                    for feat, row in group["features"].items()
                ],
            }
        )
    return {
        "board": f"{paths.VIEW_NAME} at the project root (follow its Next: line)",
        "current_group": found["current"],
        "groups": rows,
        "order": groups.names(base),
        "order_problems": waves.order_problems(base),
        "reorder": "scripts/workspace.py group order <name> <name> ...",
    }


def _depends(base, feat_id):
    """Dependencies of a feature that are not yet published or ready for dev."""
    feature_doc = paths.feature_doc(base, feat_id)
    if not feature_doc.is_file():
        return []
    deps = (frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {}).get(
        "depends_on"
    ) or []
    unmet = []
    for dep in deps:
        path = paths.feature_doc(base, dep)
        status = (
            (frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}).get("status")
            if path.is_file()
            else None
        )
        if status not in ("published", "ready-for-dev"):
            unmet.append(str(dep))
    return unmet


def rank(root, scope, board, store):
    """Readiness advice for the active features: fewest blockers first. The user chooses."""
    base = workspace.scope_dir(root, scope)
    nodes = [n for n in store.nodes() if n["kind"] == "feat"]
    cells = {}
    for brief in sorted(p for p in (base / paths.IDEAS).glob("*.md") if p.name != paths.VIEW_NAME):
        body = frontmatter.parse(brief.read_text(encoding="utf-8")).body
        rows, _ = invest.parse(body) if invest.has_section(body) else ([], [])
        for row in rows:
            label = row["Feature"].casefold()
            for node in nodes:
                names = [node["title"].casefold(), node["key"].split(":")[-1].casefold()]
                names += [a.casefold() for a in node.get("aliases", "").split("|") if a]
                if any(n and n in label for n in names):
                    cells[node["key"]] = invest.row_summary(row)
    ranked = []
    for item in board:
        key = item["id"]
        feat_id = key.split(":")[-1]
        blocked, asked = item.get("blocked_by_q") or [], item.get("open_q") or []
        summary = cells.get(key, {"fail": 0, "unknown": 0})
        unmet = _depends(base, feat_id)
        score = (
            3 * len(blocked)
            + (len(asked) - len(blocked))
            + 2 * summary["fail"]
            + summary["unknown"]
            + 2 * len(unmet)
        )
        reasons = []
        if blocked:
            reasons.append(f"{len(blocked)} blocking question(s)")
        if len(asked) > len(blocked):
            reasons.append(f"{len(asked) - len(blocked)} other open question(s)")
        if summary["fail"]:
            reasons.append(f"{summary['fail']} failed INVEST cell(s)")
        if summary["unknown"]:
            reasons.append(f"{summary['unknown']} unknown INVEST cell(s), including size")
        if unmet:
            reasons.append("waits on " + ", ".join(unmet))
        ranked.append({"id": key, "score": score, "reasons": reasons or ["no blockers found"]})
    ranked.sort(key=lambda r: (r["score"], r["id"]))
    return ranked[:3]


def graph_command(root, scope):
    """The exact command that rebuilds this scope's graph, from this skill's own copy."""
    script = _shared / "graph.py"
    return f"python3 {script} build --cwd {root} --scope {scope}"


BATCH_STATIONS = tuple(handoff.BATCHABLE)


def batch_station(board):
    """The one station every active item is in, when that station's skill can take them together."""
    stations = {r["station"] for r in board}
    only = next(iter(stations)) if len(stations) == 1 else None
    return (
        only if only in BATCH_STATIONS and all(r["condition"] != "unknown" for r in board) else None
    )


def route(state):
    """Deterministic next action for one scope; each answer carries the evidence behind it."""
    if state["graph"] in ("missing", "incompatible"):
        return ("sw-start workspace upgrade dry-run", "board schema is missing or incompatible")
    if state["graph"] != "fresh":
        return (
            "shared graph build",
            "board is unavailable until the graph is fresh; run: " + state["graph_cmd"],
        )
    step = baseline_step(state)
    if step:
        return (step[0], "existing baseline: " + step[1])
    board = list(state.get("board", []))
    if len(board) > 1:
        top = state.get("ranking") or []
        hint = f"; most ready: {top[0]['id']} ({'; '.join(top[0]['reasons'])})" if top else ""
        station = batch_station(board)
        if station:
            names = ", ".join(r["id"] for r in board)
            return (
                f"batch {handoff.STATION_SKILL[station]}",
                f"{len(board)} features are all in {station}: {names}; take them together{hint}",
            )
        return ("choose item", "several active features; select a qualified item" + hint)
    if len(board) == 1:
        item = board[0]
        station = item["station"]
        skill = handoff.STATION_SKILL.get(station, "shared status")
        return (
            skill if item["condition"] != "unknown" else "shared status",
            f"{item['id']} remains in {station} ({item['condition']})",
        )
    feats, ideas = state["feats"], state["ideas"]
    needs_tasks = [f for f in state["feat_ids"] if f not in state["with_tasks"]]
    if feats.get("draft"):
        return ("sw-craft", "drafts remain in specification")
    if feats.get("in-review"):
        return ("sw-craft", "a feature was submitted to review")
    if feats.get("ready-to-publish"):
        return (
            "sw-forge",
            "reviewed requirements have no implementation plan yet; forge plans one feature",
        )
    if (feats.get("published") or feats.get("ready-for-dev")) and needs_tasks:
        return ("sw-forge", "approved features have no plan or tasks: " + ", ".join(needs_tasks))
    if ideas.get("accepted") and not feats:
        return ("sw-craft", "an accepted idea has no feature drafts")
    code = state.get("code") or {}
    if not feats and not ideas and (code.get("registered") or code.get("detected")):
        if not code.get("inventory"):
            return (
                "sw-craft",
                "existing code and no specs: adopt it (code roots, light inventory)",
            )
        return ("sw-craft", "inventory exists; choose a candidate feature to analyse in depth")
    if ideas.get("draft") and not feats:
        return ("sw-craft", "an idea is still a draft")
    if not state["sources"] and not ideas and not feats:
        return ("sw-craft", "the project has no sources, ideas or features; import or shape one")
    return ("shared status", "no single next step is evident; read the full report")


ROLE_ORDER = ("manifest", "read-first", "item", "parent", "source", "decision", "amendment")


def context_pack(root, scope, key, store, board_row):
    """Files to read for one item, in reading order, with hashes and its blocking questions."""
    if store.freshness() != "fresh":
        raise graph_query.QueryError(
            "the graph must be fresh for a context pack; run graph build", 3
        )
    base = workspace.scope_dir(root, scope)
    rows = {r["key"]: r for r in graph_query.meta_rows(store, "index.tsv")}
    if key not in rows:
        raise graph_query.QueryError(f"{key} is not in the master index; run graph build", 3)
    files = []

    def add(role, name, path, digest):
        files.append({"role": role, "name": name, "path": path, "hash": digest})

    manifest = base / workspace.FLAT_MANIFEST
    add(
        "manifest",
        "project manifest",
        str(manifest.relative_to(root)),
        hashing.bytes_hash(manifest.read_bytes())[:12],
    )
    first = base / ".metadata/READ-FIRST.md"
    if first.is_file():
        add(
            "read-first",
            "read-first list",
            str(first.relative_to(root)),
            hashing.bytes_hash(first.read_bytes())[:12],
        )
    row = rows[key]
    add("item", row["name"] or key, row["path"].rsplit(":", 1)[0], row["hash"])
    if row.get("parent") in rows:
        parent = rows[row["parent"]]
        add(
            "parent",
            parent["name"] or parent["key"],
            parent["path"].rsplit(":", 1)[0],
            parent["hash"],
        )
    blocking = set(board_row.get("blocked_by_q") or []) if board_row else set()
    questions = []
    for link in filter(None, row["links"].split(",")):
        rel, _, other = link.lstrip("~").partition(":")
        target = rows.get(other)
        if target is None:
            continue
        kind = target["kind"]
        role = {"snapshot": "source", "dec": "decision", "amendment": "amendment"}.get(kind)
        if kind == "q":
            questions.append(
                {
                    "key": other,
                    "title": target["name"],
                    "blocking": other in blocking,
                    "status": target["status"].split(",")[0],
                }
            )
        elif role and target["path"] != "-":
            add(role, target["name"] or other, target["path"].rsplit(":", 1)[0], target["hash"])
    files.sort(key=lambda f: ROLE_ORDER.index(f["role"]))
    return {
        "item": key,
        "files": files,
        "questions": sorted(questions, key=lambda q: (not q["blocking"], q["key"])),
    }


def action_for(item):
    """One concrete next action in plain words; the user decides whether to take it."""
    skill, reason = item["next"][0], item["next"][1]
    if reason.startswith("existing baseline"):
        return baseline_step(item)[2]
    active = list(item.get("board", []))
    if skill.startswith("batch "):
        names = ", ".join(r["id"] for r in active)
        return f"run {skill.removeprefix('batch ')} for {names} together (the default), or name one"
    if skill == "choose item":
        top = (item.get("ranking") or [{"id": "REF:FEAT-001"}])[0]["id"]
        return f"name the item to work on, for example {top}; the ranking is advice"
    if len(active) == 1:
        return f"run {skill} on {active[0]['id']}"
    return f"run {skill}"


def glance(cwd):
    """Filename-only look at the repository. No file bodies and no stack detection.

    Hidden names are skipped. ``empty`` means no code marker, doc directory, or README.
    """
    from kitlib import discovery

    here = Path(cwd).resolve()
    code, docs, names = [], [], []
    readme = False
    if here.is_dir():
        for child in sorted(here.iterdir(), key=lambda path: path.name.lower()):
            if child.name.startswith("."):
                continue
            if len(names) < 12:
                names.append(child.name)
            if child.name in CODE_MARKERS:
                code.append(child.name)
            if child.is_dir() and child.name.lower() in discovery.DOC_DIRS:
                docs.append(child.name)
            if child.is_file() and child.name.lower().startswith("readme"):
                readme = True
    # Several apps side by side (platform/mobile, platform/frontend ...): names and build
    # files only, nothing is opened. Fewer than two is one app, not a program.
    found = coderoots.apps(here) if here.is_dir() else []
    return {
        "empty": not code and not docs and not readme and not found,
        "code": code,
        "docs": docs,
        "readme": readme,
        "top_level": names,
        "apps": found if len(found) >= 2 else [],
    }


def report(cwd, target=None, pack=False):
    from kitlib import discovery

    info = workspace.detect(cwd)
    seen = glance(cwd)
    info["surface"] = seen
    info["context_intake"] = discovery.offer(seen)
    if info["mode"] == "none":
        detected = {}  # Repository content discovery waits for the owner's scan choice.
        return {
            **info,
            "fresh_setup": True,
            "code_detected": bool(seen["code"]),
            "detected_stack": detected,
            "intake": intake_questions(detected, seen),
            "intake_defaults": INTAKE_DEFAULTS,
            "next": ["sw-start", "set up .specwright/ and then ingest, shape or supply a baseline"],
            "scopes_state": [],
        }
    root = Path(info["spec_root"])
    scopes = [scope_state(root, s) for s in info["scopes"]]
    for item in scopes:
        if item["graph"] == "fresh":
            item["ranking"] = rank(
                root, item["scope"], item["board"], graph_query.Store(root, item["scope"])
            )
    if target:
        store = graph_query.Store(
            root, None if workspace.mode_of(root) == "program" else scopes[0]["scope"]
        )
        selected = store.resolve(target)
        scopes = [s for s in scopes if s["scope"] == selected.split(":")[0]]
        if not scopes or store.node(selected) is None:
            raise graph_query.QueryError(f"unknown item: {selected}", 3)
        scopes[0]["board"] = graph_query.board(
            graph_query.Store(root, scopes[0]["scope"]), selected
        )
        if pack:
            row = next((r for r in scopes[0]["board"] if r["id"] == selected), None)
            scopes[0]["pack"] = context_pack(
                root, scopes[0]["scope"], selected, graph_query.Store(root, scopes[0]["scope"]), row
            )
    for item in scopes:
        item["stack"] = stack_state(root, item["scope"])
        item["code"] = code_state(root, item["scope"])
        item["foundation"] = foundation_state(root, item["scope"], item["code"])
        item["next"] = list(route(item))
        item["action"] = action_for(item)
        item["handoff"] = handoff_for(root, item, named=bool(target))
        made = console_act.changes_since(workspace.scope_dir(root, item["scope"]))
        item["console"] = [console_act.words(e) for e in made]
    return {
        **info,
        "fresh_setup": False,
        "spec_repo": specrepo.status(root),
        "scopes_state": scopes,
    }


def foundation_state(root, scope, code):
    """Suggest the foundation feature for a new codebase that has none (and was not declined)."""
    base = workspace.scope_dir(root, scope)
    for feature_doc in paths.feature_docs(base):
        fm = frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {}
        if fm.get("kind") == "foundation":
            state = {"suggest": False, "feature": fm.get("id"), "status": fm.get("status")}
            tooling = (stack.load(stack.path_for(root, scope)) or {}).get("tooling")
            profile = stack.effective(root, scope)
            if design.undecided(profile, tooling):
                # The questions were asked before the stack had a UI layer.
                state["design"] = "undecided"
                state["action"] = (
                    "ask the design question (foundation.py questions), save "
                    "foundation.py set --design foundation|per-feature|none, then "
                    f"foundation.py draft --feat {fm.get('id')} again"
                )
            return state
    own = stack.load(stack.path_for(root, scope)) or {}
    decision = foundation.decision(own.get("tooling"))
    if decision == "declined":
        return {"suggest": False, "reason": "declined by the owner"}
    if decision == "deferred":
        return {
            "suggest": False,
            "deferred": True,
            "reason": "deferred by the owner; sw-forge asks before the first coding feature",
        }
    roots = coderoots.all_roots(root, scope)
    if not roots:
        from kitlib import program

        try:
            spot = program.place(root, scope)
        except program.NoCodeFolder as exc:
            # A program project's rules land in its own folder, never in the parent.
            return {"suggest": False, "reason": str(exc)}
        repo = workspace.code_repo_root(root)
        roots = [repo / spot["folder"]] if spot and repo else [root.parent]
    profile = stack.effective(root, scope)
    ui = design.offered(profile)
    scans = [adopt.scan(code, profile, own.get("tooling"), ui) for code in roots]
    work = [line for found in scans for line in found["work"]]
    if not work:
        return {
            "suggest": False,
            "reason": "the repository already has the gate, checks, CI, agent rules, "
            "conventions and design in their current form",
        }
    report = foundation.setup_report(roots)
    missing = sorted(
        {concern for found in report["missing"].values() for concern in found}
        | {
            name
            for found in scans
            for name in ("agents", "design", "conventions", "stack")
            if found[name]["state"] in ("migrate", "merge")
        }
    )
    if any(found["mode"] == "adopt" for found in scans):
        # Existing code: the feature adopts. It keeps what works, migrates what is there in an
        # older shape (AGENTS.md, DESIGN.md), and adds what is missing.
        return {
            "suggest": True,
            "mode": "adopt",
            "reason": "existing code needs work on: " + ", ".join(missing),
            "missing": missing,
            "work": work,
            "action": "run foundation.py scan --write, show the work list, settle and lock the "
            "stack first (stack.py detect --write, lock), then ask the foundation questions",
        }
    return {
        "suggest": True,
        "mode": "new",
        "reason": "new codebase without a foundation feature",
        "missing": missing,
    }


def code_state(root, scope):
    """Registered and detected code roots and whether a light inventory exists."""
    base = workspace.scope_dir(root, scope)
    return {
        "registered": [
            r["name"]
            for r in coderoots.registered(root, scope)
            if r["exists"] and (r["path"] or coderoots._has_build(Path(r["abs"])))
        ],
        "detected": [d["path"] for d in coderoots.detect(root, scope)],
        "inventory": (base / paths.ANALYSIS / "as-is" / "inventory.md").is_file(),
    }


def stack_state(root, scope):
    """Locked, proposed, deferred or missing; with a one-line summary per layer for the brief.

    `advise` is true when nothing can be read from build files and nothing was decided: offer
    the stack advisor (questions about the app, then 2-3 options), or let the owner decide later
    (`_shared/references/stack-advisor.md`).
    """
    own = stack.load(stack.path_for(root, scope)) or {}
    decided = stack_advisor.decision(own) if own else "open"
    profile = stack.effective(root, scope)
    code = workspace.code_root(root, scope)
    detectable = bool(code and coderoots._has_build(code))
    if profile is None or not profile.get("layers"):
        status = "deferred" if decided == "deferred" else "missing"
        return {
            "status": status,
            "detectable": detectable,
            "advise": status == "missing" and not detectable,
        }
    layers = {k: stack.layer_line(profile, k) for k in sorted(profile.get("layers") or {})}
    return {
        "status": profile["status"],
        "hash": (profile.get("locked") or {}).get("hash"),
        "layers": layers,
        "advise": False,
    }


# Asked on every first run, even when the message names the idea: the analysis is only as good
# as the material it sees. Everything picked is imported as a source before Discover.
MATERIAL_QUESTION = {
    "q": "What material do you have for this? Pick all that apply; attach or point to each.",
    "options": [
        "mockups or designs (Figma, screenshots)",
        "documents (spec, notes, meeting minutes, emails)",
        "tickets or a backlog (Jira, Trello, CSV)",
        "an app or code that already runs (repo, live link)",
        "links (competitors, references)",
        "nothing yet, just the idea",
    ],
    "multi": True,
    "default": "nothing yet, just the idea",
}


# Asked on a first run. `shared` is the default because a team then sees the spec; `local` is
# for a person who wants the spec tracked but not pushed with the code. Switchable by script.
REPO_QUESTION = {
    "q": "Where should the history of the spec live?",
    "options": [
        "with the code: committed in this repository and pushed with it (a team shares it)",
        "local only: its own git inside .specwright; the code repository never sees it and "
        "nothing is pushed (publishing to a tracker still works)",
    ],
    "default": "with the code: committed in this repository and pushed with it (a team shares it)",
    "sets": "workspace.py init --repo shared|local",
    "change_later": "workspace.py repo set shared|local (a script; no history is lost)",
}


# Not asked at setup: the read-back states each default and the user may change it there.
INTAKE_DEFAULTS = [
    {
        "q": "Who is the spec presented for?",
        "options": [
            "fusion: you, your team and the coding agent (cards, test cases, console, tracker)",
            "agents: the coding agent; you still agree, accept and decide every step, with "
            "less written for people",
        ],
        "default": "fusion: you, your team and the coding agent (cards, test cases, console, "
        "tracker)",
        "recommend_from": (
            "the message. Recommend agents when the owner says coding agents build it and no "
            "one else reads the spec; otherwise fusion."
        ),
        "sets": "workspace.py governance set audience fusion|agents",
    },
    {
        "q": "How much work can your coding agent take in one session?",
        "options": [
            "small (about 4 files)",
            "medium (about 8 files)",
            "large (about 15 files)",
        ],
        "default": "medium (about 8 files)",
        "sets": "workspace.py governance set session small|medium|large",
    },
]


def intake_questions(detected, surface=None):
    """First-run questions, most needed first; ask at most five per message, in this order.

    Defaults are suggestions, never applied silently (`INTAKE_DEFAULTS` are shown in the
    read-back instead of asked).

    An empty glance drops discover-docs and existing-system options. The user's message, when it
    already names the change, answers the starting-point question and must not be asked again.
    """
    seen = surface or {}
    if seen.get("empty"):
        start = {
            "q": "What should this run use as the idea? Checked the folder: no code and no docs.",
            "options": [
                "the change described in this conversation",
                "documents to import",
                "an existing register or Jira",
            ],
            "default": "the change described in this conversation",
        }
    else:
        found = []
        if seen.get("readme"):
            found.append("README")
        found.extend(seen.get("docs") or [])
        found.extend(seen.get("code") or [])
        hint = f" Glance found {', '.join(found[:6])}." if found else ""
        start = {
            "q": "What do you have to start from?" + hint,
            "options": [
                "discover existing repository docs and plans (ask before scanning)",
                "use selected files or Specwright items",
                "an idea in words",
                "documents to import",
                "an existing system or feature to analyse (code, docs, Jira)",
                "an existing register or Jira",
            ],
            "default": "an idea in words",
        }
    questions = [start]
    found = seen.get("apps") or []
    if found:
        listed = ", ".join(f"{a['scope']} → {a['folder']}/" for a in found)
        questions.append(
            {
                "q": f"This folder holds {len(found)} apps ({listed}). One spec project for all, "
                "or one project per app?",
                "options": [
                    "one project for all, each app a code root",
                    f"one project per app ({listed})",
                ],
                "default": "one project for all, each app a code root",
                "recommend_from": (
                    "how the work is owned. One project when one team ships them together and "
                    "most features touch every app; one per app when the apps are built, "
                    "released or tracked apart. Say which you saw; the person decides."
                ),
                "consequence": (
                    "Per app: a feature belongs to one app's project (MOB:FEAT-001); one that "
                    "needs another app's work names it in depends_on or needs_contract "
                    "(_shared/references/projects.md)."
                ),
                "sets": "workspace.py init --mode program --scope <CODE> --name <Name> "
                "--code <folder>, once per app; else --mode flat and register the folders "
                "as code roots",
                "apps": found,
            }
        )
    questions += [
        MATERIAL_QUESTION,
        {
            "q": "How far should this run go before it stops for good?",
            "options": [
                "features (spec)",
                "accepted features (review)",
                "plans and agent prompts (a Dev request)",
            ],
            "default": "accepted features (review)",
        },
        {
            "q": "How heavy should the process be?",
            "options": [
                "light: a shorter Discover, Value may stay unknown, then one critic and your "
                "accept",
                "full: every Discover area, Value must be answered, then one critic and your "
                "accept",
            ],
            "default": "light: a shorter Discover, Value may stay unknown, then one critic and "
            "your accept",
            # No fixed list of project kinds: the agent reads the idea and says what it saw.
            "recommend_from": (
                "the idea itself. Recommend full when a wrong feature would be costly here, and "
                "name the reason in the user's own terms (for example: other people's money, a "
                "legal or contract duty, personal data, safety, data that cannot be restored, "
                "several teams building from the same feature). Otherwise recommend light."
            ),
            "sets": "workspace.py governance set depth light|full",
        },
        REPO_QUESTION,
    ]
    if detected:
        summary = "; ".join(
            f"{k}: {stack.layer_line({'layers': detected}, k) or v.get('framework', '')}"
            for k, v in sorted(detected.items())
        )
        questions.append(
            {
                "q": f"Lock this stack for implementation? {summary}",
                "options": ["lock as detected", "edit first", "no stack lock"],
                "default": "edit first",
            }
        )
    else:
        questions.append(
            {
                "q": "Which stack should tasks and agent prompts use?",
                "options": ["name it now", "decide at plan time", "no stack lock"],
                "default": "decide at plan time",
            }
        )
    for question in questions:
        question["unanswered"] = "leave unresolved; do not apply the suggested default"
    return questions


def brief(data):
    """A short capability card fitted to what was detected; printed by --brief."""
    lines = [
        f"Specwright {data['kit_version']}: idea -> discovery -> clear features with tasks -> "
        "accepted -> plans and session-sized prompts for an implementing agent.",
        "- discover: talk the idea through: problem, users, today's workaround, value, risks, "
        "options",
        "- analyze: what an existing system or feature does today vs what it should do (gap table)",
        "- shape: problem-led brief and a feature split you accept",
        "- spec: Given/When/Then criteria, rules with numbers, tasks by code layer traced to "
        "criteria, diagrams when they help",
        "- review: your plain accept, bound to the content hash",
        "- plan: a coding plan per feature, on request, checked against a locked tech stack",
        "- ingest: documents, Jira or Confluence exports as cited snapshots",
        "- view: a local console that shows the work and lets you answer, accept and move it; "
        "publish: guarded write to Jira, GitHub or GitLab on request",
        "- proof: manual test cases for QA as CSV or JSON, only when you call /sw-proof",
        "- explain: ask what, why or what if about any item; a read-only answer from the specs",
        "Runs on its own between steps; stops only for your decisions.",
    ]
    states = data.get("scopes_state") or []
    if states and all(item.get("audience") == "agents" for item in states):
        # The agents audience has no sw-proof, console or tracker publishing, and draws
        # diagrams only on request (audience.md).
        lines = [line for line in lines if not line.startswith(("- proof:", "- view:"))]
        lines = [
            line.replace(", diagrams when they help", ", diagrams on request") for line in lines
        ]
    lines += identity_lines(data) + history_lines(data)
    if data.get("fresh_setup"):
        lines.append("Here: no workspace yet; it is created under .specwright/.")
        if data.get("detected_stack"):
            lines.append("Detected stack: " + ", ".join(sorted(data["detected_stack"])) + ".")
        return lines
    for item in data["scopes_state"][:3]:
        feats = ", ".join(f"{n} {s}" for s, n in sorted(item["feats"].items())) or "no features"
        st = item.get("stack", {})
        lock = st.get("status", "missing") + (f" {st['hash']}" if st.get("hash") else "")
        now = (item.get("work") or {}).get("current_group") or "none open"
        lines.append(f"Here: {item['scope']}: {feats}; stack {lock}; current group {now}.")
        lines += _console_lines(item)
        lines += _concern_lines(item)
        lines += _agent_lines(item)
        h = item.get("handoff") or {}
        if h.get("say"):
            lines.append("Next: " + h["say"])
        elif h.get("next_skill"):
            lines.append(
                f"Next: {h['next_skill']} for {', '.join(h.get('items') or []) or 'the scope'}."
            )
    return lines


def handoff_for(root, item, named=False):
    """How the run goes on from here (`flow`): continue, confirm, or stop for the user.

    An unbuilt graph and an existing-baseline step keep their own route; everything else is
    the shared hand-off decision over the board, the same answer `handoff.py next` gives.
    """
    if item["graph"] != "fresh":
        return {"mode": "stop", "reason": "graph is not fresh; rebuild it", "flow": item["flow"]}
    if item["next"][1].startswith("existing baseline"):
        return {"mode": "stop", "reason": item["next"][1], "flow": item["flow"]}
    rows = list(item.get("board", []))
    rows = handoff.annotate(root, item["scope"], [dict(r) for r in rows])
    answer = handoff.decide(rows, flow=item["flow"], named=named, fallback=item["next"][0])
    return _enrich_menu(root, item, answer)


def _enrich_menu(root: Path, item: dict, answer: dict) -> dict:
    """Add workspace-known options (tracker publish, the console, stop) to a hand-off menu."""
    menu = answer.get("menu") if isinstance(answer.get("menu"), list) else None
    if not menu:
        return answer
    scopes = item["scope"]
    has_tracker = site_is_real(root, scopes)
    has_node = bool(runtime_state().get("node"))
    seen = {m["skill"] for m in menu}
    extra = []
    if "sw-ship" not in seen and has_tracker:
        extra.append(
            {
                "skill": "sw-ship",
                "label": "publish to the tracker",
                "args": [],
                "recommended": False,
                "why": "a tracker is configured; publication needs a fresh yes",
            }
        )
    if "sw-view" not in seen and has_node:
        extra.append(
            {
                "skill": "sw-view",
                "label": "open the board console",
                "args": [],
                "recommended": False,
                "why": "read-only overview; never advances a station",
            }
        )
    extra.append(
        {
            "skill": "sw-start",
            "label": "stop here",
            "args": [],
            "recommended": False,
            "why": "leave the pipeline where it is",
        }
    )
    if extra:
        answer["menu"] = menu + extra
    return answer


def site_is_real(root: Path, scope: str) -> bool:
    """True when the project's tracker (Jira, GitHub or GitLab) is really configured."""
    try:
        return bool(workspace.tracker_of(root, scope).get("configured"))
    except workspace.WorkspaceError:
        return False


def runtime_state():
    """Python and Node status for the setup step; a missing Node only disables sw-view."""
    status = runtime.check()
    return {
        "python": status["python"]["ok"],
        "node": status["node"]["ok"],
        "node_version": status["node"]["version"],
        "node_plan": "sh _shared/scripts/runtime.sh plan node",
    }


def _console_lines(item: dict) -> list[str]:
    """What the person did in the console since an agent last looked; marks it as seen."""
    made = item.get("console") or []
    if not made:
        return []
    shown = "; ".join(made[:4]) + (f"; and {len(made) - 4} more" if len(made) > 4 else "")
    return [f"Done in the console since last session ({item['scope']}): {shown}."]


def _concern_counts(base: Path) -> dict[str, list[str]]:
    """Open, deferred and in-work technical concerns, one line each (kitlib/concerns.py)."""
    try:
        found = concerns.listing(base)
    except (OSError, ValueError):
        return {}
    keep = ("open", "postponed", "deferred", "in_work", "ready_to_close")
    return {k: [concerns.line(r) for r in found[k]] for k in keep if found[k]}


def _concern_lines(item: dict) -> list[str]:
    found = item.get("concerns") or {}
    if not found:
        return []
    parts = [
        f"{len(found[k])} {label}"
        for k, label in (
            ("open", "open (a person decides)"),
            ("postponed", "postponed to their plan"),
            ("in_work", "in work"),
            ("ready_to_close", "ready to close"),
            ("deferred", "deferred"),
        )
        if found.get(k)
    ]
    lines = [f"Technical concerns ({item['scope']}): " + ", ".join(parts) + "."]
    return lines + [f"  {row}" for row in (found.get("open") or [])[:3]]


def history_state(data: dict) -> dict:
    """Spec files and history logs per project; files with no log at all can be backfilled."""
    if data.get("fresh_setup") or not data.get("spec_root"):
        return {}
    root = Path(data["spec_root"])
    out = {}
    for item in data.get("scopes_state") or []:
        base = workspace.scope_dir(root, item["scope"])
        files, logs = len(history.tracked(base)), len(history.logs(base))
        out[item["scope"]] = {"files": files, "logs": logs, "backfill": files > 0 and logs == 0}
    return out


def identity_lines(data: dict) -> list[str]:
    """Who the kit names on every change (kitlib/identity.py); a line only when it matters."""
    who = data.get("identity") or {}
    if not who:
        return []
    if not who.get("confirmed"):
        return [
            f"You are not set up yet: changes are signed {who.get('username')} "
            f"({who.get('source')}, unconfirmed). Ask the person who they are, then run "
            "_shared/scripts/identity.py set --username <u> --name '<Name>' "
            "(identity.py suggest shows git's)."
        ]
    if who.get("note"):
        return [f"You: {who.get('name')} ({who.get('username')}); {who['note']}."]
    return []


def history_lines(data: dict) -> list[str]:
    """One line when a project's spec files predate their history."""
    old = [s for s, row in (data.get("history") or {}).items() if row.get("backfill")]
    if not old:
        return []
    return [
        f"History: {', '.join(old)} has spec files from before history was kept; offer "
        "_shared/scripts/history.py backfill (dry run first) to seed it from git."
    ]


def _agent_lines(item: dict) -> list[str]:
    """Other agents working here, from their own notes (kitlib/activity.py). Never a lock."""
    found = activity.describe(item.get("agents") or [], activity.who())
    return [f"Other agents ({item['scope']}):", *found] if found else []


def hook_lines(data):
    if data.get("fresh_setup"):
        return []
    lines = [
        f"Specwright {data['kit_version']}: {data['layout']} workspace at "
        f"{data['spec_root']} ({data['mode']})"
    ]
    for item in data["scopes_state"][:5]:
        feats = ", ".join(f"{n} {s}" for s, n in sorted(item["feats"].items())) or "no features"
        lines.append(f"- {item['scope']}: {feats}; graph {item['graph']}; next: {item['next'][0]}")
        lines += _console_lines(item)
        lines += _concern_lines(item)[:2]
        lines += _agent_lines(item)[:3]
    lines += identity_lines(data)
    if not data.get("runtime", {}).get("node", True):
        lines.append("Node 24 is not installed; sw-view needs it. Ask before installing it.")
    lines.append("Run /sw-start to continue.")
    return lines[:12]


def _mark_console_seen(cwd: Path, data: dict) -> None:
    root = workspace.find_root(cwd)
    for item in data.get("scopes_state") or []:
        if root is not None and item.get("console"):
            console_act.changes_since(workspace.scope_dir(root, item["scope"]), mark=True)


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--item", help="qualified feature to resume")
    parser.add_argument("--pack", action="store_true", help="with --item: files to read, in order")
    parser.add_argument("--hook", action="store_true", help="short session summary")
    parser.add_argument("--brief", action="store_true", help="capability card for this workspace")
    args = parser.parse_args(argv)
    problems = guard.check(_here.parent)
    if problems:
        print(guard.explain(problems), file=sys.stderr if not args.hook else sys.stdout)
        return 0 if args.hook else 2
    try:
        data = {
            "kit_version": schema.KIT_VERSION,
            **report(Path(args.cwd).resolve(), args.item, args.pack),
            "runtime": runtime_state(),
        }
        data["identity"] = identity.current(Path(args.cwd).resolve()).as_dict()
        data["history"] = history_state(data)
        if args.hook or args.brief:
            print("\n".join(hook_lines(data) if args.hook else brief(data)))
            _mark_console_seen(Path(args.cwd).resolve(), data)
            return 0
        print(json.dumps(data, indent=2, sort_keys=True))
        return 0
    except workspace.AskUser as ask:
        if args.hook:
            return 0
        print(f"{ask} options: {ask.options}", file=sys.stderr)
        return 3
    except graph_query.QueryError as exc:
        if args.hook:
            return 0
        print(f"error: {exc}", file=sys.stderr)
        return exc.code
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        if args.hook:
            return 0
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
