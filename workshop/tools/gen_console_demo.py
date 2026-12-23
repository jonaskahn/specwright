#!/usr/bin/env python3
"""Write a demo data set for the console: a program of three projects, in the real format.

The golden fixtures are small and exact; this one is large and lifelike, so the console can be
developed and looked at with the volume a real program has (many groups, waves, cross-project
waits, missing links, open questions, a run of activity). Every file passes
``dataformat.validate`` and ``index.json`` carries real checksums, so the console loads it like
data a skill wrote. Nothing here is read by a skill.

    python3 workshop/tools/gen_console_demo.py            # writes workshop/fixtures/console-demo
    cd console && npm run dev:demo
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills" / "_shared" / "scripts"))

from kitlib import dataformat, schema  # noqa: E402

OUT = ROOT / "workshop" / "fixtures" / "console-demo" / "data"
# People (kitlib/identity.py) and the agent each one mostly works through.
PEOPLE = (("tuyen", "claude-code"), ("anh", "console"), ("duc", "codex"))
NAMES = {"tuyen": "Tuyen Nguyen", "anh": "Anh Bui", "duc": "Duc Tran"}
PROJECTS = (
    ("API", "Backend API", "../backend"),
    ("WEB", "Web app", "../frontend"),
    ("MOB", "Mobile app", "../mobile"),
)
GOALS = {
    "foundation": "Format, lint, tests, CI and one make check.",
    "login": "Sign in with email or Google, stay signed in.",
    "checkout": "Pay for a cart in one page.",
    "refunds": "Customers ask for a refund and get it back on the card they paid with.",
    "order-history": "See past orders and reorder.",
    "notifications": "Tell the customer when something changes.",
    "admin": "Staff manage orders and refunds.",
    "offline": "The app works without a network.",
}
SLICES = {
    "foundation": ["Foundation"],
    "login": ["Sign in with email", "Sign in with Google", "Stay signed in", "Reset password"],
    "checkout": ["Pay with a card", "Apply a coupon", "Choose a delivery slot", "Order summary"],
    "refunds": [
        "Submit a refund request",
        "Decide a refund request",
        "Refund to the original card",
        "Partial refunds",
        "Refund status",
    ],
    "order-history": ["List past orders", "Order detail", "Reorder"],
    "notifications": [
        "Push on refund decision",
        "Email on refund decision",
        "Notification settings",
    ],
    "admin": ["Refund queue", "Staff roles", "Audit log"],
    "offline": ["Cache last orders", "Queue actions offline"],
}
ORDER = {
    "API": [
        "foundation",
        "login",
        "checkout",
        "refunds",
        "order-history",
        "notifications",
        "admin",
    ],
    "WEB": ["foundation", "login", "checkout", "refunds", "order-history", "admin"],
    "MOB": [
        "foundation",
        "login",
        "checkout",
        "order-history",
        "refunds",
        "offline",
        "notifications",
    ],
}
CURRENT = {"API": "refunds", "WEB": "refunds", "MOB": "order-history"}
CRITERIA = [
    "works from the main screen",
    "shows a clear error",
    "is logged for audit",
    "respects the user role",
    "handles an empty list",
    "keeps the old value on cancel",
    "works with a slow network",
]
QUESTIONS = [
    "Which refund window applies?",
    "Do partial refunds need a manager's OK?",
    "Should Google sign-in link to an existing email account?",
    "How long does a session stay signed in?",
    "Which push provider do we use?",
    "Can staff refund without a request?",
    "Do coupons stack?",
    "What does the app show offline for prices?",
]
DECISIONS = [
    "Refunds go back to the original payment method",
    "Store amounts in cents",
    "Audit entries are never edited",
    "Sessions use refresh tokens",
    "One error format for every endpoint",
]
LAYER = {"API": "backend", "WEB": "frontend", "MOB": "mobile"}
STATE = {  # the console's stage → (state, station, condition)
    "shape": ("draft", "shape", "in-progress"),
    "spec": ("draft", "spec", "in-progress"),
    "review": ("in-review", "review", "in-progress"),
    "plan": ("ready-for-dev", "plan", "in-progress"),
    "build": ("in-development", "plan", "in-progress"),
    "done": ("done", "plan", "complete"),
}


def envelope(kind: str, scope: str) -> dict:
    spec = dataformat.KINDS[kind]
    return {
        "format": dataformat.FORMAT,
        "formatVersion": dataformat.FORMAT_VERSION,
        "kind": kind,
        "scope": scope,
        "owner": spec.owner,
        "kit": schema.KIT_VERSION,
        "inputsDigest": "sha256:demo",
        "banner": dataformat.BANNER,
    }


def build(seed: int) -> dict[str, dict]:
    rnd = random.Random(seed)
    features, tasks, records, nodes, edges, groups, scopes, activity = (
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    )
    edge = lambda a, rel, b: edges.append(  # noqa: E731
        {
            "from": a,
            "rel": rel,
            "to": b,
            "class": "declared",
            "file": None,
            "line": 0,
            "resolution": "resolved",
        }
    )

    def node(key, kind, title, status=None, path=None, station=None, condition=None):
        nodes.append(
            {
                "key": key,
                "kind": kind,
                "status": status,
                "title": title,
                "scope": key.split(":")[0],
                "path": path,
                "line": 1,
                "tracker": None,
                "aliases": [],
                "station": station,
                "condition": condition,
            }
        )

    by_title: dict[tuple[str, str, str], str] = {}
    for scope, _name, _code in PROJECTS:
        order = ORDER[scope]
        cur = order.index(CURRENT[scope])
        number = 0
        node(f"{scope}:BO-001", "bo", "Halve the time to handle a refund", "approved")
        for gi, gname in enumerate(order):
            rel = gi - cur
            slices = list(SLICES[gname])
            if gname != "foundation" and scope != "API":
                slices = [s for s in slices if rnd.random() > 0.15] or slices[:1]
            if rel >= 2 and rnd.random() < 0.35:
                slices = []
            feats_here: list[dict] = []
            for title in slices:
                if gname == "foundation" or rel < 0:
                    stage = "done"
                elif rel == 0:
                    stage = rnd.choice(["build", "build", "plan", "done", "build"])
                elif rel == 1:
                    stage = rnd.choice(["spec", "review", "review", "shape", "spec"])
                else:
                    stage = rnd.choice(["spec", "shape", "shape"])
                if title == "Submit a refund request":
                    stage = {"API": "build", "WEB": "plan", "MOB": "review"}[scope]
                if title == "Decide a refund request" and scope == "API":
                    stage = "plan"
                fid = "FEAT-000" if gname == "foundation" else f"FEAT-{(number := number + 1):03d}"
                key = f"{scope}:{fid}"
                by_title[(scope, gname, title)] = key
                state, station, condition = STATE[stage]
                feat = {
                    "id": key,
                    "scope": scope,
                    "title": title,
                    "state": state,
                    "station": station,
                    "condition": condition,
                    "blockers": [],
                    "lint": None,
                    "illustration": None,
                    "tracker": None,
                    "drift": None,
                    "openQuestions": [],
                    "openChanges": [],
                    "signoff": None,
                    "confirmedBy": None,
                    "acceptedBy": None,
                    "tasksConfirmedBy": None,
                    "updated": f"2026-12-{rnd.randint(1, 6):02d}" if rel >= 0 else "2026-11-20",
                    "snapshotDate": None,
                    "next": None,
                    "turn": None,
                    "bo": [f"{scope}:BO-001"],
                    "acCount": 0,
                    "taskCount": 0,
                    "path": f"work/{gname}/{fid}/{fid}.feature.md",
                    "line": 1,
                    "group": gname,
                    "groupOrder": gi + 1,
                    "groupGoal": GOALS[gname],
                    "groupRound": None,
                    "wave": 1,
                    "milestone": None,
                    "tags": [],
                    "dependsOn": [],
                    "needsContract": [],
                    "waitsFor": [],
                    "featureState": "confirmed"
                    if stage in ("plan", "build", "done")
                    else "unconfirmed",
                    "tasksState": "confirmed"
                    if stage in ("build", "done")
                    else ("unconfirmed" if stage == "plan" else "missing"),
                    "planCount": 0,
                    "plannedTasks": 0,
                    "doneTasks": 0,
                    "planStatus": None,
                    "hasContract": False,
                    "_stage": stage,
                }
                features.append(feat)
                feats_here.append(feat)
                node(key, "feat", title, state, feat["path"], station, condition)
                edge(key, "member_of", f"{scope}:GROUP-{gname}")
                edge(key, "realizes", f"{scope}:BO-001")
            # waves: a feature may wait for an earlier one of its group
            for i, feat in enumerate(feats_here):
                if i and rnd.random() < 0.5:
                    dep = feats_here[rnd.randint(0, i - 1)]
                    feat["dependsOn"] = [dep["id"]]
                    feat["wave"] = min(3, dep["wave"] + 1)
            rounds = {f["_stage"] for f in feats_here}
            round_ = (
                "empty"
                if not feats_here
                else "features"
                if rounds & {"shape", "spec", "review"}
                else "tasks"
                if "plan" in rounds
                else "done"
            )
            for feat in feats_here:
                feat["groupRound"] = round_
            groups.append(
                {
                    "scope": scope,
                    "name": gname,
                    "order": gi + 1,
                    "goal": GOALS[gname],
                    "round": round_,
                    "current": rel == 0,
                    "features": len(feats_here),
                }
            )
            node(f"{scope}:GROUP-{gname}", "group", gname)
        # criteria, tasks, plans
        ac_n = 0
        for feat in [f for f in features if f["scope"] == scope]:
            stage = feat.pop("_stage")
            if stage in ("shape",):
                continue
            fnum = feat["id"].split("-")[-1]
            n = (
                3
                if feat["title"] == "Submit a refund request" and scope == "API"
                else rnd.randint(2, 4)
            )
            acs = []
            for i in range(n):
                ac_n += 1
                akey = f"{scope}:AC-{fnum}-{i + 1}"
                title = (
                    [
                        "Request from the order page",
                        "Refund window is enforced",
                        "One open request per order",
                    ][i]
                    if feat["title"] == "Submit a refund request" and scope == "API"
                    else f"{feat['title']} {rnd.choice(CRITERIA)}"
                )
                node(akey, "ac", title, "active", feat["path"])
                edge(feat["id"], "has_ac", akey)
                acs.append(akey)
            feat["acCount"] = len(acs)
            if stage not in ("plan", "build", "done"):
                continue
            mine = []
            for i, akey in enumerate(acs):
                gap = (
                    feat["title"] == "Submit a refund request" and scope == "API" and i == 2
                ) or (rnd.random() < 0.05)
                if gap:
                    continue
                for _ in range(rnd.randint(1, 2)):
                    k = len(mine) + 1
                    tkey = f"{scope}:TASK-{fnum}-{k}"
                    layer = rnd.choice([LAYER[scope], LAYER[scope], "qa"])
                    progress = (
                        "done"
                        if stage == "done"
                        else "not-started"
                        if stage == "plan"
                        else rnd.choice(
                            ["done", "in-progress", "planned", "planned", "blocked", "done"]
                        )
                    )
                    verb = "Test" if layer == "qa" else "Build"
                    node(
                        tkey,
                        "task",
                        f"{verb}: {nodes_title(nodes, akey).lower()}",
                        "active",
                        feat["path"].replace("feature", "tasks"),
                    )
                    edge(feat["id"], "has_task", tkey)
                    edge(tkey, "implements", akey)
                    mine.append(
                        {
                            "id": tkey,
                            "feature": feat["id"],
                            "scope": scope,
                            "title": f"[{layer}] {'Test' if layer == 'qa' else 'Build'}: "
                            f"{nodes_title(nodes, akey).lower()}",
                            "status": "active",
                            "progress": progress,
                            "evidence": "make check: 0" if progress == "done" else None,
                            "traces": [akey],
                            "layer": layer,
                            "touches": None,
                            "visuals": None,
                            "path": feat["path"].replace("feature", "tasks"),
                            "line": 8 * k,
                            "blockedBecause": None,
                            "statusBy": None,
                            "change": None,
                            "plan": None,
                            "session": None,
                        }
                    )
            planned = stage != "plan" or rnd.random() < 0.6
            for i, task in enumerate(mine):
                if planned and not (stage == "plan" and rnd.random() < 0.12):
                    fid = feat["id"].split(":")[1]
                    task["plan"] = f"{fid}.plan.md"
                    task["session"] = f"SESSION-{i // 3 + 1}" if stage != "plan" else None
            feat["taskCount"] = len(mine)
            feat["plannedTasks"] = sum(1 for t in mine if t["plan"])
            feat["doneTasks"] = sum(1 for t in mine if t["progress"] == "done")
            feat["planCount"] = 1 if feat["plannedTasks"] else 0
            feat["planStatus"] = (
                None
                if not feat["plannedTasks"]
                else "done"
                if stage == "done"
                else "in-progress"
                if stage == "build"
                else rnd.choice(["draft", "ready"])
            )
            feat["hasContract"] = scope == "API" and feat["planStatus"] in (
                "ready",
                "in-progress",
                "done",
            )
            if feat["planCount"]:
                node(
                    f"{feat['id']}/plan",
                    "plan",
                    f"{feat['id'].split(':')[1]}.plan.md",
                    feat["planStatus"],
                )
            tasks += mine
        # the example of the mockup: one task of each status on API:FEAT refunds
    example = next(
        f for f in features if f["scope"] == "API" and f["title"] == "Submit a refund request"
    )
    shown = [t for t in tasks if t["feature"] == example["id"]]
    for task, progress in zip(shown, ["done", "in-progress", "blocked", "planned"], strict=False):
        task["progress"] = progress
    if len(shown) > 2:
        shown[2]["blockedBecause"] = "Waits for API:Q-001: the refund window is not decided"
    for task, (who, agent) in zip(shown, PEOPLE * 2, strict=False):
        task["statusBy"] = f"{who} via {agent}, 2026-12-06T11:0{len(task['id']) % 10}:00Z"
    example["confirmedBy"] = "human"
    example["acceptedBy"] = "Tuyen Nguyen (tuyen) · via claude-code · human"
    example["tasksConfirmedBy"] = "Anh Bui (anh) · via console · human"
    example["doneTasks"] = sum(1 for t in shown if t["progress"] == "done")
    # cross-project waits: the web and mobile twins need the API contract
    for feat in features:
        if feat["scope"] == "API" or feat["group"] == "foundation":
            continue
        twin = by_title.get(("API", feat["group"], feat["title"]))
        if twin and rnd.random() < 0.8:
            (feat["needsContract"] if rnd.random() < 0.8 else feat["dependsOn"]).append(twin)
    index = {f["id"]: f for f in features}
    for feat in features:
        feat["dependsOn"] = sorted(set(feat["dependsOn"]))
        feat["needsContract"] = sorted(set(feat["needsContract"]))
        waits = []
        for dep in feat["dependsOn"]:
            if index.get(dep, {}).get("state") != "done":
                waits.append(f"done:{dep}")
        for dep in feat["needsContract"]:
            if not index.get(dep, {}).get("hasContract"):
                waits.append(f"contract:{dep}")
        feat["waitsFor"] = sorted(waits)
        for dep in feat["dependsOn"]:
            edge(feat["id"], "depends_on", dep)
        for dep in feat["needsContract"]:
            edge(feat["id"], "needs_contract", dep)
    # records
    numbers = {scope: {"Q": 0, "DEC": 0, "CR": 0} for scope, _, _ in PROJECTS}

    def record(scope, prefix, kind, title, status, affects, **extra):
        numbers[scope][prefix] += 1
        rid = f"{scope}:{prefix}-{numbers[scope][prefix]:03d}"
        row = {
            "id": rid,
            "kind": kind,
            "scope": scope,
            "title": title,
            "status": status,
            "affects": sorted(set(affects)),
            "updated": f"2026-12-0{rnd.randint(1, 5)}",
            "path": f"records/{rid.split(':')[1]}.md",
            "line": 1,
            "created": f"2026-11-{rnd.randint(10, 28)}",
            "blocking": False,
            "stage": None,
            "pendingIn": [],
        }
        row.update(extra)
        records.append(row)
        node(rid, kind, title, status, row["path"])
        for a in row["affects"]:
            edge(rid, "affects", a)
        return rid

    decide = next(
        f for f in features if f["scope"] == "API" and f["title"] == "Decide a refund request"
    )
    record(
        "API",
        "Q",
        "q",
        QUESTIONS[0],
        "open",
        [example["id"], decide["id"]],
        blocking=False,
        stage="spec",
    )
    record("API", "Q", "q", QUESTIONS[1], "open", [decide["id"]], blocking=True, stage="spec")
    for _ in range(34):
        scope = rnd.choice(["API", "API", "WEB", "MOB"])
        pool = [
            f["id"]
            for f in features
            if f["scope"] == scope and f["state"] != "done" and f["group"] != "foundation"
        ]
        record(
            scope,
            "Q",
            "q",
            rnd.choice(QUESTIONS),
            "open" if rnd.random() < 0.4 else "answered",
            [rnd.choice(pool), rnd.choice(pool)],
            blocking=rnd.random() < 0.18,
            stage="dev" if rnd.random() < 0.15 else "spec",
        )
    for _ in range(14):
        scope = rnd.choice(["API", "WEB", "MOB"])
        pool = [f["id"] for f in features if f["scope"] == scope]
        record(
            scope,
            "DEC",
            "dec",
            rnd.choice(DECISIONS),
            "accepted",
            [rnd.choice(pool), rnd.choice(pool)],
        )
    for _ in range(6):
        scope = rnd.choice(["API", "WEB"])
        pool = [f["id"] for f in features if f["scope"] == scope and f["state"] == "done"]
        record(
            scope,
            "CR",
            "cr",
            rnd.choice(["Extra approval over 500 EUR", "Show refund reason to the customer"]),
            rnd.choice(["proposed", "accepted"]),
            [rnd.choice(pool)],
        )
    # a decision some features have not taken in yet: their features came before it
    for r in records:
        if r["kind"] == "dec" and rnd.random() < 0.4:
            r["pendingIn"] = sorted(a for a in r["affects"] if index[a]["state"] != "done")
    # ideas: one agreed and shaped, one waiting for the owner's yes, one agreed with slices to split
    ideas = [
        {
            "id": "API:IDEA-refunds",
            "scope": "API",
            "title": "Customers get refunds without a call",
            "status": "accepted",
            "agreement": "fresh",
            "ready": True,
            "slices": 5,
            "features": sorted(
                f["id"] for f in features if f["scope"] == "API" and f["group"] == "refunds"
            ),
            "updated": "2026-11-12",
            "path": "analysis/ideas/IDEA-refunds.md",
        },
        {
            "id": "API:IDEA-loyalty",
            "scope": "API",
            "title": "Reward repeat customers",
            "status": "draft",
            "agreement": "none",
            "ready": True,
            "slices": 0,
            "features": [],
            "updated": "2026-12-05",
            "path": "analysis/ideas/IDEA-loyalty.md",
        },
        {
            "id": "MOB:IDEA-offline",
            "scope": "MOB",
            "title": "The app works on the subway",
            "status": "accepted",
            "agreement": "fresh",
            "ready": True,
            "slices": 2,
            "features": [],
            "updated": "2026-12-03",
            "path": "analysis/ideas/IDEA-offline.md",
        },
    ]
    for feat in features:
        feat["openQuestions"] = sorted(
            r["id"]
            for r in records
            if r["kind"] == "q" and r["status"] == "open" and feat["id"] in r["affects"]
        )
    # activity, newest first: three agents and the person, each naming itself
    t = [x["id"] for x in shown] or [example["id"]]
    other = next((f for f in features if f["scope"] == "MOB" and f["id"] != example["id"]), example)
    web = next((f for f in features if f["scope"] == "WEB"), example)
    said = [
        # (time, who, skill, verb, item, step, mark, doing, outcome)
        (
            "11:36",
            "claude-code",
            "sw-forge",
            "set the status of",
            t[1 % len(t)],
            "build",
            "change",
            None,
            "ok",
        ),
        (
            "11:30",
            "codex",
            "sw-craft",
            "wrote the feature of",
            other["id"],
            "feature",
            "change",
            None,
            "ok",
        ),
        (
            "11:12",
            "claude-code",
            "sw-forge",
            "set the status of",
            t[0],
            "build",
            "change",
            None,
            "ok",
        ),
        (
            "11:05",
            "codex",
            "sw-craft",
            "is working on",
            other["id"],
            None,
            "working",
            "writing the features",
            "ok",
        ),
        ("10:58", "claude-code", "sw-craft", "asked", "API:Q-002", None, "change", None, "ok"),
        (
            "10:44",
            "claude-code",
            "sw-forge",
            "is working on",
            example["id"],
            None,
            "working",
            "building the tasks",
            "ok",
        ),
        (
            "10:40",
            "you",
            "sw-craft",
            "accepted the feature of",
            example["id"],
            "feature",
            "change",
            None,
            "ok",
        ),
        (
            "10:31",
            "codex",
            "sw-forge",
            "finished",
            example["id"],
            None,
            "done",
            "plan complete",
            "ok",
        ),
        ("10:20", "codex", "sw-forge", "planned", t[-1], "plan", "change", None, "ok"),
        (
            "10:02",
            "claude-code",
            "sw-forge",
            "marked the plan ready for",
            example["id"],
            "plan",
            "change",
            None,
            "ok",
        ),
        ("09:55", "claude-code", "sw-forge", "planned", t[0], "plan", "change", None, "ok"),
        (
            "09:47",
            "you",
            "sw-craft",
            "confirmed the tasks of",
            example["id"],
            "tasks",
            "change",
            None,
            "ok",
        ),
        (
            "09:30",
            "codex",
            "sw-craft",
            "wrote the tasks of",
            example["id"],
            "tasks",
            "change",
            None,
            "ok",
        ),
        (
            "09:15",
            "claude-code",
            "sw-craft",
            "wrote the feature of",
            example["id"],
            "feature",
            "change",
            None,
            "ok",
        ),
        ("08:52", "gemini-cli", "sw-forge", "planned", web["id"], "plan", "change", None, "ok"),
        (
            "08:40",
            "gemini-cli",
            "sw-forge",
            "is working on",
            web["id"],
            None,
            "working",
            "planning the tasks",
            "ok",
        ),
        ("08:31", "you", "sw-craft", "answered", "WEB:Q-001", None, "change", None, "ok"),
        (
            "08:15",
            "agent",
            "sw-ship",
            "published",
            "API:FEAT-001",
            "publish",
            "change",
            None,
            "error",
        ),
    ]
    credits: dict[tuple, dict] = {}
    by_agent = {"claude-code": "tuyen", "you": "anh", "codex": "duc", "gemini-cli": "duc"}
    for stamp, who, skill, verb, item, step, mark, doing, outcome in said:
        at = f"2026-12-06T{stamp}:00Z"
        user = by_agent.get(who)
        activity.append(
            {
                "at": at,
                "scope": item.split(":")[0],
                "who": who,
                "user": user,
                "name": NAMES.get(user or ""),
                "skill": skill,
                "verb": verb,
                "item": item,
                "step": step,
                "mark": mark,
                "doing": doing,
                "outcome": outcome,
            }
        )
        if step and outcome == "ok":
            credits.setdefault(
                (item, step, who, verb),
                {
                    "scope": item.split(":")[0],
                    "item": item,
                    "step": step,
                    "who": who,
                    "verb": verb,
                    "at": at,
                },
            )
    # Per agent: its newest note; codex finished on API but still works on MOB.
    agents = [
        {
            "who": "claude-code",
            "scope": "API",
            "item": example["id"],
            "skill": "sw-forge",
            "doing": "building the tasks",
            "since": "2026-12-06T10:44:00Z",
            "last": "2026-12-06T11:36:00Z",
            "lastVerb": "set the status of",
            "lastItem": t[1 % len(t)],
        },
        {
            "who": "codex",
            "scope": "MOB",
            "item": other["id"],
            "skill": "sw-craft",
            "doing": "writing the features",
            "since": "2026-12-06T11:05:00Z",
            "last": "2026-12-06T11:30:00Z",
            "lastVerb": "wrote the feature of",
            "lastItem": other["id"],
        },
        {
            "who": "gemini-cli",
            "scope": "WEB",
            "item": web["id"],
            "skill": "sw-forge",
            "doing": "planning the tasks",
            "since": "2026-12-06T08:40:00Z",
            "last": "2026-12-06T08:52:00Z",
            "lastVerb": "planned",
            "lastItem": web["id"],
        },
    ]
    for scope, name, code in PROJECTS:
        mine = [f for f in features if f["scope"] == scope]
        scopes.append(
            {
                "scope": scope,
                "name": name,
                "trackerKind": "jira",
                "trackerPlace": scope,
                "features": len(mine),
                "acs": sum(f["acCount"] for f in mine),
                "tasks": sum(f["taskCount"] for f in mine),
                "records": sum(1 for r in records if r["scope"] == scope),
                "sources": 0,
                "gate": "review",
                "currentGroup": CURRENT[scope],
                "currentMilestone": None,
                "codeRoots": [code],
            }
        )
    history = demo_history(example, shown)
    sort = lambda rows, *k: sorted(rows, key=lambda r: tuple(r[x] for x in k))  # noqa: E731
    # One nested change request on the first built feature, so the console shows the CR lane.
    built = next(f for f in sort(features, "id") if f["state"] == "done")
    scope, feat = built["id"].split(":")
    cr = f"{scope}:CR-900"
    # One request changes the built feature and another one of its project.
    other = next(f for f in features if f["scope"] == scope and f is not built)
    for f in features:
        f["changeIds"] = [cr] if f in (built, other) else []
    changes = [
        {
            "id": cr,
            "feature": built["id"],
            "features": [built["id"], other["id"]],
            "scope": scope,
            "title": "Also refund the shipping fee",
            "status": "approved",
            "stage": "tasks",
            "acceptState": "fresh",
            "acceptedBy": "Tuyen (tuyen) · via claude-code · human",
            "tasksState": "unconfirmed",
            "tasksConfirmedBy": None,
            "planState": "missing",
            "taskCount": 2,
            "plannedTasks": 0,
            "doneTasks": 0,
            "criteria": [f"{scope}:CR-900-AC-1"],
            "changes": [f"{scope}:CR-900-AC-1"],
            "mustNotChange": [f"{scope}:AC-{feat.split('-')[1]}-1"],
            "tasks": [],
            "blockers": [],
            "next": "confirm the CR tasks",
            "created": "2026-12-05",
            "path": f"work/{built['group']}/{feat}/changes/CR-900/CR-900.md",
            "line": 1,
        }
    ]
    return {
        "scopes": {
            "rows": sort(scopes, "scope"),
            "groups": sort(groups, "scope", "order"),
            "milestones": [],
        },
        "features": {"rows": sort(features, "id"), "changes": changes, "ideas": ideas},
        "tasks": {"rows": sort(tasks, "id")},
        "records": {"rows": sort(records, "id")},
        "graph": {"nodes": sort(nodes, "key"), "edges": sort(edges, "from", "rel", "to")},
        "activity": {
            "rows": activity,
            "agents": agents,
            "credits": sorted(
                credits.values(), key=lambda r: (r["item"], r["step"], r["at"], r["who"])
            ),
            "history": history,
        },
        "sources": {"rows": []},
        "registry": {"rows": []},
        "quality": {"results": [], "findings": [], "gates": []},
        "rtm": {"rows": []},
        "proofs": {"rows": [], "coverage": []},
    }


def demo_history(feature: dict, tasks: list[dict]) -> list[dict]:
    """The example feature with its tasks and plan, changed by three people over a week."""
    scope, feat = feature["id"].split(":")
    folder = f"work/{feature['group']}/{feat}"
    files = {
        "feature": (f"{folder}/{feat}.feature.md", feature["id"]),
        "tasks": (f"{folder}/{feat}.tasks.md", feature["id"]),
        "plan": (f"{folder}/plans/{feat}.plan.md", f"{feature['id']}/{feat}.plan.md"),
    }
    lines = [
        ("2026-11-28T09:12:00Z", "feature", "created", "tuyen", "git", None, None, True),
        (
            "2026-12-02T14:05:00Z",
            "feature",
            "changed",
            "tuyen",
            "claude-code",
            "wrote the feature of",
            feature["id"],
            False,
        ),
        ("2026-12-02T16:40:00Z", "feature", "edited", "anh", "claude-code", None, None, False),
        (
            "2026-12-03T10:02:00Z",
            "feature",
            "changed",
            "anh",
            "console",
            "accepted the feature of",
            feature["id"],
            False,
        ),
        (
            "2026-12-04T09:30:00Z",
            "tasks",
            "created",
            "tuyen",
            "claude-code",
            "wrote the tasks of",
            feature["id"],
            False,
        ),
        (
            "2026-12-04T11:15:00Z",
            "tasks",
            "changed",
            "anh",
            "console",
            "confirmed the tasks of",
            feature["id"],
            False,
        ),
        ("2026-12-05T08:20:00Z", "plan", "created", "duc", "codex", None, None, False),
        (
            "2026-12-05T08:47:00Z",
            "tasks",
            "changed",
            "duc",
            "codex",
            "planned",
            feature["id"],
            False,
        ),
    ]
    for n, task in enumerate(tasks[:3]):
        lines.append(
            (
                f"2026-12-06T1{n}:0{n}:00Z",
                "tasks",
                "changed",
                PEOPLE[n % 3][0],
                PEOPLE[n % 3][1],
                "set the status of",
                task["id"],
                False,
            )
        )
    out = []
    for digest, (at, kind, action, user, via, verb, target, backfilled) in enumerate(lines, 1):
        path, item = files[kind]
        detected = action == "edited" or (action == "created" and verb is None and not backfilled)
        out.append(
            {
                "scope": scope,
                "item": item,
                "feature": feature["id"],
                "kind": kind,
                "file": path,
                "at": at,
                "action": action,
                "user": user,
                "name": NAMES[user],
                "via": via,
                "verb": verb,
                "script": None if detected or backfilled else verb and verb.split()[0],
                "target": target,
                "before": None if action == "created" else f"{digest - 1:07x}a1b2c",
                "after": f"{digest:07x}a1b2c",
                "from": None,
                "commit": "3f9c2e1a7b40" if backfilled else None,
                "detected": detected,
                "backfilled": backfilled,
                "unconfirmed": False,
            }
        )
    out.sort(key=lambda r: (r["at"], r["scope"], r["file"]), reverse=True)
    return out


def nodes_title(nodes: list[dict], key: str) -> str:
    return next(n["title"] for n in nodes if n["key"] == key)


def write(out: Path, seed: int) -> None:
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for kind, payload in build(seed).items():
        doc = envelope(kind, "*") | payload
        errors = dataformat.validate(doc, kind)
        if errors:
            raise SystemExit(f"{kind}: {errors[:3]}")
        text = dataformat.render(doc)
        (out / f"{kind}.json").write_text(text, encoding="utf-8")
        spec = dataformat.KINDS[kind]
        files[spec.file] = {
            "owner": spec.owner,
            "sha256": "sha256:" + hashlib.sha256(text.encode()).hexdigest(),
            "bytes": len(text.encode()),
            "rows": dataformat.row_count(doc, spec),
            "inputsDigest": "sha256:demo",
        }
    index = envelope("features", "*") | {
        "kind": dataformat.INDEX,
        "owner": "sw-start",
        "inputsDigest": None,
        "files": dict(sorted(files.items())),
        "idleAfterDays": dataformat.IDLE_AFTER_DAYS,
        "layout": "docs",
        "mode": "program",
        "scopes": [p[0] for p in PROJECTS],
        "digest": "sha256:"
        + hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest(),
    }
    (out / "index.json").write_text(dataformat.render(index), encoding="utf-8")
    print(f"wrote {out}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--seed", type=int, default=11)
    args = parser.parse_args()
    write(args.out, args.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
