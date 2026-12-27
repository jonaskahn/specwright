"""Decide what happens after a station finishes: continue on, confirm, or stop for the user.

The decision is computed from saved files (the lifecycle board), never from chat memory, so it
gives the same answer whichever skill asks and whichever state the work is in. It never writes a
spec file, never approves and never publishes: it only names the next local skill and the
lifecycle actions the agent may take on its own, or the reason the run has to stop.

Modes in the answer:

- ``continue``: under ``flow: auto`` load ``next_skill`` now, in the same turn, and run it for
  ``items``. ``transitions`` lists local, non-approving lifecycle actions to apply first
  (only ``submit-review``); the agent previews and confirms each token itself.
- ``confirm``: under ``flow: guided`` ask one "Continue to <next_skill>? (Y/n)" first.
- ``stop``: a human decision, a missing input or a blocker; ``reason`` and ``waiting`` say which.
- ``done``: the local pipeline is finished; the Markdown feature, plan and tasks are the delivery.

A technical concern is discussed where it was raised. ``concerns_waiting`` lists the open ones the
Dev role raised that touch a feature waiting for its plan: after sw-craft they are shown and never
stop the run, while a concern a BA station raised still waits for a person before the plan.
"""

from __future__ import annotations

from pathlib import Path

from kitlib import (
    blockers,
    changes,
    frontmatter,
    markdown,
    paths,
    progress,
    schema,
    workspace,
)

STATION_ORDER = ("shape", "spec", "review", "tasks", "plan", "publish")
# Which skill owns each station. The BA skill holds shape, spec, review and tasks; the Dev skill
# plans; publishing is optional and never runs on its own. Every BA station stays reachable from a
# generic continue, whatever the Dev role is doing: the BA is never told to wait for a plan.
BA_STATIONS = ("shape", "spec", "review", "tasks")
STATION_SKILL = {
    "shape": "sw-craft",
    "spec": "sw-craft",
    "review": "sw-craft",
    "tasks": "sw-craft",
    "plan": "sw-forge",
    "publish": "sw-ship",
}
# What each station waits for, in words, and whose turn it is. Every report that says "next"
# (explain.py, status.py, start.py) reads it through `step_of`, so none can disagree.
STATION_WORDS = {
    "shape": ("shape the idea and split it into features", "BA"),
    "spec": ("write or finish the feature", "BA"),
    "review": ("review the feature; the owner accepts it", "PO"),
    "tasks": ("write and confirm the feature's tasks", "BA"),
    "plan": ("plan the confirmed tasks (on the person's request)", "Dev"),
    "publish": ("publish to the tracker (only when asked)", "BA"),
}
# Skills whose run can end at a human decision (split acceptance, feature acceptance) go last, so
# every piece of work that needs no answer is finished before the run asks anything.
GATED = {"sw-craft"}
# sw-forge needs no answer inside itself, so *within an authorized forge run* it runs before the
# BA line. Crossing from craft into forge is the user's explicit request (say "forge", or ask for
# a task status): decide() drops plan rows from the runnable set unless `done` is sw-forge itself,
# so this order never lets a generic run (done=None) enter forge.
FREE_ORDER = ("sw-forge",)
GATED_ORDER = ("sw-craft",)
# Plans are never batched by one lead: each session's sw-forge claims the free tasks it plans,
# so plans run in parallel across people and sessions (sw-forge/references/scope-gate.md).
BATCHABLE = {"spec": "sw-craft", "review": "sw-craft", "tasks": "sw-craft"}
# A concern is discussed where it was raised. One a Dev station raised (sw-forge, outside a task)
# is the Dev role's: a finished BA run only reports it (`concerns_waiting`) and never stops for
# it. Every other concern (sw-start, sw-craft, a review lens, the owner) is the BA's to discuss.
DEV_CONCERN_STATIONS = ("sw-forge",)


def concern_role(raised_by: object) -> str:
    """`dev` for a concern a Dev station raised, `ba` for every other."""
    return "dev" if str(raised_by or "").strip() in DEV_CONCERN_STATIONS else "ba"


def _raised_by(base: Path, wanted: set[str]) -> dict[str, str]:
    """Who raised each of these concerns (`TC-NNN`), read from their records."""
    found: dict[str, str] = {}
    if not wanted:
        return found
    for path in paths.record_files(base, "TC"):
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        identity = str(fm.get("id") or path.name.split("--")[0])
        if identity in wanted:
            found[identity] = str(fm.get("raised_by") or "")
    return found


# Where an open change stands (changes.state_of) on the same stations as a feature. An in-place
# change that was not applied to its feature yet is `edit`.
CHANGE_STATION = {
    "edit": "spec",
    "accept": "review",
    "tasks": "tasks",
    "plan": "plan",
    "build": "plan",
}


def annotate(root: Path, scope: str, rows: list[dict]) -> list[dict]:
    """Add the open business questions of each feature row, and the open technical concerns
    that must be decided before its plan (read from records, not the graph), then a row for each
    open change of these features: built work with a change is not finished."""
    base = workspace.scope_dir(root, scope)
    stories = {r["id"].split(":")[-1] for r in rows if ":FEAT-" in r.get("id", "")}
    for change in changes.open_rows(base, scope, stories) if stories else []:
        station, building = CHANGE_STATION[change["stage"]], change["stage"] == "build"
        status = "in-development" if building else "accepted"
        rows.append({**change, "station": station, "condition": "in-progress", "status": status})
    for row in rows:
        if row.get("kind", "feat") == "feat" and ":FEAT-" in row.get("id", ""):
            feat = row["id"].split(":")[-1]
            found = blockers.open_questions(base, scope, feat, stage="spec")
            row["questions"] = [f"{qid} {title}".strip() for qid, title in found]
            found_tc = blockers.plan_concerns(base, feat)
            row["concerns"] = [f"{tc} {title}".strip() for tc, title in found_tc]
            by = _raised_by(base, {tc for tc, _ in found_tc})
            # The ones a Dev station raised: informational after a BA run (concern_role).
            row["dev_concerns"] = [
                f"{tc} {title}".strip()
                for tc, title in found_tc
                if concern_role(by.get(tc)) == "dev"
            ]
            feature_doc = paths.feature_doc(base, feat)
            if feature_doc.is_file():
                fm = frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {}
                row["origin"], row["feature_kind"] = fm.get("origin"), fm.get("kind")
    return rows


def step_of(row: dict) -> dict:
    """What one feature row waits for now: `skill` (None when nothing is left), `what`, `turn`."""
    station, status = row.get("station", ""), row.get("status")
    if row.get("condition") == "unknown" or station not in STATION_WORDS:
        return {"skill": None, "what": "unknown: read its blockers", "turn": "unknown"}
    if station == "plan":
        if status in ("done", "shipped"):
            return {"skill": None, "what": "nothing: built", "turn": "nobody"}
        if status == "in-development":
            what = "build the sessions that are left, then verify the feature"
            return {"skill": STATION_SKILL["plan"], "what": what, "turn": "Dev"}
        if row.get("condition") == "complete":
            what = "build it: start its first session"
            return {"skill": STATION_SKILL["plan"], "what": what, "turn": "Dev"}
    what, turn = STATION_WORDS[station]
    return {"skill": STATION_SKILL[station], "what": what, "turn": turn}


def _change_next(row: dict, done: str | None) -> dict:
    """The same answer for an open change request; its own `next` line says the step."""
    rid, stage = row["id"], row["stage"]
    if stage == "build":
        return {"item": rid, "complete": True}
    if stage == "plan":
        if done == STATION_SKILL["plan"]:
            return {"item": rid, "wait": "blocked", "why": row["next"]}
        return {"item": rid, "skill": STATION_SKILL["plan"]}
    shown = (stage == "accept" and not row["blockers"]) or row["tasks"] in ("unconfirmed", "stale")
    if done == STATION_SKILL["review"] and shown:
        return {"item": rid, "wait": "decision", "why": row["next"]}
    return {"item": rid, "skill": STATION_SKILL["review"]}


def _row_next(row: dict, done: str | None) -> dict:
    """What one board row needs next: a skill to run, or a reason to wait."""
    if row.get("kind") == "cr":
        return _change_next(row, done)
    rid, station, cond = row["id"], row.get("station", "spec"), row.get("condition", "unknown")
    blockers = list(row.get("blockers") or [])
    if cond == "unknown":
        return {"item": rid, "wait": "blocked", "why": "; ".join(blockers) or "unknown state"}
    if station == "shape":
        if done == STATION_SKILL["shape"]:
            return {"item": rid, "wait": "decision", "why": "owner accepts the reopened slice"}
        return {"item": rid, "skill": STATION_SKILL["shape"]}
    if station == "spec":
        if cond == "not-started":
            # A draft with no feature yet is work, not a failure: only a run that just wrote
            # features and left none is a stop.
            if done == STATION_SKILL["spec"] and row.get("feature_written"):
                return {
                    "item": rid,
                    "wait": "blocked",
                    "why": "the feature step finished without a feature",
                }
            return {"item": rid, "skill": STATION_SKILL["spec"]}
        if row.get("questions"):
            return {
                "item": rid,
                "wait": "input",
                "why": "answer open question " + "; ".join(row["questions"][:3]),
            }
        if done == STATION_SKILL["spec"]:
            # A finished draft goes to review on its own; submit-review is not approval and the
            # transition refuses while a business question is open or the review lint fails.
            return {"item": rid, "skill": STATION_SKILL["review"], "transition": "submit-review"}
        return {"item": rid, "skill": STATION_SKILL["spec"]}
    if station == "review":
        if done == STATION_SKILL["review"]:
            why = "the owner's finalize of the review pack just shown"
            return {"item": rid, "wait": "decision", "why": why}
        return {"item": rid, "skill": STATION_SKILL["review"]}
    if station == "tasks":
        # Written by sw-craft from the accepted feature; only the BA's own gates hold it (the
        # group's features, a dependency's tasks), never a plan or a build.
        if cond == "blocked":
            return {"item": rid, "wait": "blocked", "why": "; ".join(blockers) or "tasks held"}
        if done == STATION_SKILL["tasks"] and row.get("tasks") == "unconfirmed":
            return {"item": rid, "wait": "decision", "why": "the owner confirms the tasks shown"}
        return {"item": rid, "skill": STATION_SKILL["tasks"]}
    if station == "plan":
        # Version 1 of an existing feature is already built: finalizing it ends its pipeline.
        if cond == "complete" or row.get("origin") == "as-is":
            return {"item": rid, "complete": True}
        if done == STATION_SKILL["plan"]:
            planning = row.get("planning") or {}
            # A partial format-2 plan is a deliberate stop point: some tasks are planned,
            # the rest wait just-in-time. Forge stops here; the next forge run continues.
            if cond == "in-progress" and planning.get("partial") and not planning.get("findings"):
                return {
                    "item": rid,
                    "complete": True,
                    "partial": True,
                    "planned": planning.get("planned", []),
                    "pending": planning.get("pending", []),
                    "feature_status": planning.get("feature_status", ""),
                }
            if row.get("status") == "in-development" and not blockers:
                return {"item": rid, "complete": True, "building": True}
            why = "; ".join(blockers) or "the task check still fails"
            return {"item": rid, "wait": "blocked", "why": why}
        if row.get("concerns"):
            dev = [c for c in row["concerns"] if c in (row.get("dev_concerns") or [])]
            ba = [c for c in row["concerns"] if c not in dev]
            if done == "sw-craft" and not ba:
                # A BA run does not stop for a concern the Dev role raised: it is discussed in
                # sw-forge, where it came from. It is only reported (`concerns_waiting`).
                return {"item": rid, "skill": STATION_SKILL["plan"], "concerns": dev}
            # A BA concern (postponed in sw-craft, say) comes back here, before any plan.
            return {
                "item": rid,
                "wait": "input",
                "why": "decide technical concern "
                + "; ".join(row["concerns"][:3])
                + " before planning (concern.md)",
            }
        return {"item": rid, "skill": STATION_SKILL["plan"]}
    if station == "publish":
        return {
            "item": rid,
            "wait": "decision",
            "why": "publication runs only in sw-ship, after the user asks and confirms its dry-run",
        }
    return {"item": rid, "wait": "blocked", "why": f"unknown station {station}"}


def _beyond(row: dict, plan: dict, until: str | None) -> bool:
    """True when the next station lies beyond the one the user asked to stop after.

    A transition names the station it moves into (submit-review leaves spec), so the limit is
    applied to where the work goes next, not where it stands now.
    """
    if not until:
        return False
    station = plan.get("transition") and "review" or row.get("station")
    if station not in STATION_ORDER or until not in STATION_ORDER:
        return False
    return STATION_ORDER.index(station) > STATION_ORDER.index(until)


def decide(
    rows: list[dict],
    flow: str = schema.DEFAULT_GOVERNANCE["flow"],
    done: str | None = None,
    until: str | None = None,
    named: bool = False,
    fallback: str | None = None,
) -> dict:
    """Pick the next step for the board rows of one item (named) or one scope.

    fallback is the routed skill (from sw-start) to continue with when the board is empty, for
    example sw-craft for a draft idea that has no features yet.
    """
    plans = [_row_next(r, done) for r in rows]
    complete = [p["item"] for p in plans if p.get("complete")]
    partial = [p for p in plans if p.get("partial")]
    waiting = [
        {"item": p["item"], "kind": p["wait"], "why": p["why"]} for p in plans if "wait" in p
    ]
    # Explicit planning is routed directly to sw-forge. A generic resume, even for a named
    # item, is not permission to cross from BA into Dev. A completed forge run retains its
    # own progress checks below.
    authorized = done == STATION_SKILL["plan"]
    plan_next = sorted({p["item"] for p in plans if p.get("skill") == STATION_SKILL["plan"]})
    by_item = {r["id"]: r for r in rows}
    # Being built (a task started): the Dev role's work in flight, not something to plan.
    building = sorted(i for i in plan_next if by_item.get(i, {}).get("status") == "in-development")
    if not authorized:
        plan_next = [i for i in plan_next if i not in building]
    runnable_all = [p for p in plans if "skill" in p]
    held = [p for p in runnable_all if _beyond(by_item.get(p["item"], {}), p, until)]
    runnable = [
        p
        for p in runnable_all
        if not _beyond(by_item.get(p["item"], {}), p, until)
        and (authorized or p["skill"] != STATION_SKILL["plan"])
    ]

    answer = {
        "flow": flow,
        "done": done,
        "until": until,
        "complete": complete,
        "waiting": waiting,
        "held_by_until": [p["item"] for p in held],
        # Technical concerns the Dev role raised: shown, never a stop for a finished BA run.
        "concerns_waiting": sorted(
            {f"{c} ({p['item'].split(':')[-1]})" for p in plans for c in p.get("concerns", [])}
        ),
        "plan_next": plan_next,
        "building": building,
        "next_skill": None,
        "items": [],
        "transitions": [],
    }
    open_changes = [r for r in rows if r.get("kind") == "cr"]
    if open_changes:
        answer["changes"] = [
            {"item": r["id"], "feature": r["feature"], "next": r["next"]} for r in open_changes
        ]
    if not rows:
        forge = fallback == STATION_SKILL["plan"] and not authorized
        if fallback and fallback.startswith("sw-") and fallback != done and not forge:
            answer.update(mode="continue", next_skill=fallback, reason=f"{fallback}: routed")
            return _apply_flow(answer)
        if forge:
            answer.update(
                mode="stop",
                reason="planning is a separate request; say **forge** (or ask for a task status)",
                say="Say **forge** to plan the accepted work.",
            )
            return answer
        answer.update(mode="stop", reason="nothing on the board to advance; route with sw-start")
        return answer
    if not runnable:
        if waiting:
            answer.update(mode="stop", reason="waiting for the user: " + _summary(waiting))
        elif partial:
            p = partial[0]
            answer.update(
                mode="done",
                reason="partial plan is a deliberate stop point",
                say=(
                    f"Planned: {', '.join(p.get('planned', [])) or 'none'}. "
                    f"Not planned yet: {', '.join(p.get('pending', [])) or 'none'} "
                    f"(waits on {', '.join(p.get('waiting', [])) or 'nothing'}). "
                    f"Say **forge** for {p['item']} to continue."
                ),
                partial=True,
                item=p["item"],
            )
        elif held:
            answer.update(mode="stop", reason=f"stopped after {until}, as asked")
        elif done == "sw-craft":
            # The BA role is over. The Dev role is a separate request, never a next station.
            say = (
                f"Accepted: {', '.join(plan_next)}. Say **forge** to plan "
                + (", ".join(plan_next) if plan_next else "a feature")
                + "."
                if plan_next
                else "Accepted. Nothing is left in the BA line."
            )
            if answer["concerns_waiting"]:
                say += (
                    " Open technical concern(s) for the Dev role, discussed in sw-forge: "
                    + "; ".join(answer["concerns_waiting"][:3])
                    + "."
                )
            answer.update(
                mode="done",
                reason="BA line finished: accepted features, tasks and prompts are the delivery",
                say=say,
            )
        elif plan_next:
            # Plan rows wait for the user's word too: a generic "continue" never enters forge.
            menu = [
                {
                    "skill": STATION_SKILL["plan"],
                    "label": f"plan {', '.join(plan_next)}",
                    "args": _plan_args(plan_next, by_item),
                    "recommended": True,
                    "why": "implementation plans are the next station for these features",
                }
            ]
            answer.update(
                mode="stop",
                reason=(
                    "planning is a separate request; say **forge** (or ask for a task status) "
                    "for " + ", ".join(plan_next)
                ),
                say=f"Accepted: {', '.join(plan_next)}. Say **forge** to plan them.",
                menu=menu,
            )
        elif building:
            # Nothing waits for the BA; the Dev role is building. Report it, never a stop that
            # reads as if the BA had to wait.
            answer.update(
                mode="stop",
                reason="nothing waits in the BA line; being built: " + ", ".join(building),
                say=(
                    f"Being built: {', '.join(building)}. Nothing waits for the BA; "
                    "start a new idea or change with sw-craft, or say **forge** for progress."
                ),
                menu=[
                    {
                        "skill": "sw-craft",
                        "label": "shape a new idea or change with sw-craft",
                        "args": [],
                        "recommended": True,
                        "why": "the BA line is free while the Dev role builds",
                    },
                    {
                        "skill": STATION_SKILL["plan"],
                        "label": f"record progress or plan the rest of {', '.join(building)}",
                        "args": ["--feat", building[0]] if len(building) == 1 else [],
                        "recommended": False,
                        "why": "sw-forge owns the task statuses and the next plan",
                    },
                ],
            )
        else:
            answer.update(
                mode="done",
                reason="pipeline finished: feature, plan, tasks and agent prompts are the delivery",
            )
        return answer

    # Work that needs no answer first, in lifecycle order; stations that end in a question last.
    # sw-forge is the only skill that needs no answer inside itself, so it runs before the BA
    # line, which ends in the owner's finalize.
    order = [s for s in FREE_ORDER + GATED_ORDER]
    chosen = min(runnable, key=lambda p: order.index(p["skill"]) if p["skill"] in order else 99)
    skill = chosen["skill"]
    batch = [p for p in runnable if p["skill"] == skill]
    # A finished BA run hands its accepted features over instead of looping: its remaining
    # items all need the review step again, so the hand-off is the stop, not a failure.
    hand_over = done == skill and done != "sw-craft"
    if hand_over and not any(p.get("transition") for p in batch):
        answer.update(
            mode="stop",
            reason=f"no progress: {skill} just ran and the same items still need it; inspect",
            items=[p["item"] for p in batch],
        )
        return answer
    answer.update(
        mode="continue",
        next_skill=skill,
        items=[p["item"] for p in batch],
        transitions=[
            {"item": p["item"], "action": p["transition"]} for p in batch if p.get("transition")
        ],
        gated=skill in GATED,
        reason=_reason(skill, batch, named),
    )
    later = [p for p in runnable if p["skill"] != skill]
    if later:
        answer["after"] = sorted(
            {p["skill"] for p in later}, key=lambda s: order.index(s) if s in order else 99
        )
    return _apply_flow(answer)


def _apply_flow(answer: dict) -> dict:
    """auto continues, guided asks once per station, step stops and names the next station."""
    if answer.get("mode") != "continue":
        return answer
    if answer["flow"] == "guided":
        answer["mode"] = "confirm"
        answer["ask"] = f"Continue to {answer['next_skill']}? (Y/n)"
    elif answer["flow"] == "step":
        answer["mode"] = "stop"
        answer["reason"] = f"flow: step; name the next station ({answer['next_skill']}) to go on"
    return answer


def _summary(waiting: list[dict]) -> str:
    parts = [f"{w['item']} ({w['why']})" for w in waiting[:5]]
    more = f"; and {len(waiting) - 5} more" if len(waiting) > 5 else ""
    return "; ".join(parts) + more


def _reason(skill: str, batch: list[dict], named: bool) -> str:
    ids = ", ".join(p["item"] for p in batch)
    what = {
        "sw-craft": "the BA line: satisfy its gates, then ask the owner to accept",
        "sw-forge": "write the detailed plan, set the task statuses and generate the prompts",
        "sw-ship": "publish only after the user asks",
    }.get(skill, "run the station")
    if any(p.get("transition") for p in batch):
        what = "submit the finished drafts (not approval), then " + what
    return f"{skill} for {ids}: {what}" + ("" if named else " (whole scope, station by station)")


# ---------------------------------------------------------------------------------------------
# What to offer when the chain ends: the person picks the next step, or hands a problem back.

LATER = {
    "skill": None,
    "kind": "later",
    "label": "stop here and continue later",
    "args": [],
    "recommended": False,
    "why": "the files keep the state; say continue any time",
}
# Words in a blocker that point at the feature or its tasks: the BA line fixes those.
BA_WORDS = ("feature", "criteri", "AC-", "question", "tasks file", "task file", "trace", "accept")


def fixer(row: dict, why: str) -> str:
    """The skill that owns the fix for a blocker, by where the item stands and what it says."""
    station = row.get("station", "spec")
    if row.get("kind") == "cr":
        return STATION_SKILL[station]
    if station in BA_STATIONS:
        return "sw-craft"
    if station == "plan" and any(w.lower() in why.lower() for w in BA_WORDS):
        return "sw-craft"
    return STATION_SKILL.get(station, "sw-craft")


def _prompts(base: Path | None, item: str) -> list[str]:
    if base is None:
        return []
    bare = item.split(":")[-1]
    if bare.startswith("CR-"):
        found = paths.find_cr(base, bare)
        if found is None:
            return []
        folder = paths.cr_plan_dir(base, found[0], bare) / paths.PROMPTS
    else:
        folder = paths.prompts_dir(base, bare)
    if not folder.is_dir():
        return []
    return [p.relative_to(base).as_posix() for p in sorted(folder.glob("SESSION-*.md"))]


def suggest(answer: dict, rows: list[dict], base: Path | None = None) -> dict:
    """Add a `menu` and one `ask` when the chain ends, so the person picks what comes next.

    A chain that continues (`continue`, `confirm`) gets nothing: it is still moving. At its end:

    - after sw-forge: implement the planned feature now (its session prompt), plan the next
      feature, craft the next feature, or stop for later;
    - after sw-craft with accepted features: plan them with sw-forge, craft the next feature, or
      stop;
    - a blocker an earlier skill owns (a feature or tasks problem found while planning): hand it
      back to that skill first, carry on with the rest, or stop.
    """
    done = answer.get("done")
    if answer.get("mode") in ("continue", "confirm"):
        # The chain would roll on by itself. After a plan, or once accepted work is ready to
        # plan, the person chooses instead: build now, plan, keep crafting, or later.
        if not (done == "sw-forge" or (done == "sw-craft" and answer.get("plan_next"))):
            return answer
        answer = {
            **answer,
            "mode": "stop",
            "reason": f"{done} finished; the next step is the person's choice",
            "could_continue": {"skill": answer.get("next_skill"), "items": answer.get("items")},
        }
    if answer.get("mode") not in ("done", "stop"):
        return answer
    by_id = {r["id"]: r for r in rows}
    plan_next = list(answer.get("plan_next") or [])
    fixes: list[dict] = []
    for w in answer.get("waiting") or []:
        row = by_id.get(w["item"], {})
        if w["kind"] == "input":
            fixes.append(
                {
                    "skill": None,
                    "kind": "answer",
                    "label": f"answer the open questions of {w['item']}",
                    "args": [],
                    "items": [w["item"]],
                    "recommended": False,
                    "why": w["why"],
                }
            )
        elif w["kind"] == "blocked":
            owner = fixer(row, w["why"])
            if owner == STATION_SKILL["plan"]:
                # A plan still to write or finish is the next forge step, not an earlier problem.
                if w["item"] not in plan_next:
                    plan_next.append(w["item"])
                continue
            fixes.append(
                {
                    "skill": owner,
                    "kind": "handback",
                    "label": f"hand {w['item']} back to {owner} to fix it first",
                    "args": ["--item", w["item"]],
                    "items": [w["item"]],
                    "recommended": False,
                    "why": w["why"],
                }
            )

    ba_left = sorted(
        r["id"]
        for r in rows
        if r.get("station") in BA_STATIONS and r.get("condition") != "complete"
    )
    # Planned but not built yet, with a session prompt to work from.
    unbuilt = [
        i
        for i in answer.get("complete") or []
        if by_id.get(i, {}).get("status") not in ("done", "shipped")
    ]
    to_build = [i for i in unbuilt if _prompts(base, i)]
    partial = answer.get("item") if answer.get("partial") else None
    if partial and partial not in to_build and _prompts(base, partial):
        to_build.append(partial)

    menu: list[dict] = []
    asks: list[str] = []
    if done == "sw-forge" and to_build:
        first = to_build[0]
        started = by_id.get(first, {}).get("status") == "in-development"
        prompt = _prompts(base, first)[0]
        menu.append(
            {
                "skill": None,
                "kind": "implement",
                "label": f"{'go on building' if started else 'implement'} {first} now ({prompt})",
                "args": [],
                "items": [first],
                "prompt": prompt,
                "recommended": False,
                "why": "the plan is ready; the session prompt carries the steps and checks",
            }
        )
        verb = "is" if len(to_build) == 1 else "are"
        asks.append(
            f"{', '.join(to_build)} {verb} "
            + (
                "being built. Go on now, or later?"
                if started
                else "planned. Implement now, or later?"
            )
        )
    elif done == "sw-forge":
        menu, asks = _unfinished(base, unbuilt)
    if done in ("sw-forge", "sw-craft"):
        if plan_next:
            menu.append(_forge(plan_next, False, by_id))
            if done == "sw-craft":
                asks.append(
                    f"Accepted with tasks: {', '.join(plan_next)}. Plan now with sw-forge, "
                    + ("craft the next feature, or later?" if ba_left else "or later?")
                )
        if done == "sw-forge" and plan_next and not menu[:-1]:
            asks.append(f"{', '.join(plan_next)} can be planned next. Plan now, or later?")
        if ba_left and (plan_next or to_build or done == "sw-forge"):
            menu.append(_craft(ba_left, False))
    if fixes:
        held = ", ".join(sorted({f["items"][0] for f in fixes}))
        asks.append(
            f"A problem from an earlier step holds {held} back. Fix it first, or carry on?"
            if any(f["kind"] == "handback" for f in fixes)
            else f"{held} waits for your answers. Answer now, or later?"
        )
        # Building what is ready goes first; otherwise the fix does.
        menu = menu[:1] + fixes + menu[1:] if to_build and done == "sw-forge" else fixes + menu
    if not menu:
        return answer
    if answer.get("menu"):
        seen = {(m.get("skill"), m.get("label")) for m in menu}
        menu += [m for m in answer["menu"] if (m.get("skill"), m.get("label")) not in seen]
    menu[0] = {**menu[0], "recommended": True}
    menu.append(dict(LATER))
    ask = " ".join(asks) or "What next?"
    return {**answer, "menu": menu, "ask": ask}


def _unfinished(base: Path | None, items: list[str]) -> tuple[list[dict], list[str]]:
    """Planned work with no session left to build: every task is built and only the check of the
    whole feature is open, or its session prompts were not written yet."""
    if base is None:
        return [], []
    for item in items:
        feat = item.split(":")[-1]
        blocks = progress.task_blocks(base, feat) if feat.startswith("FEAT-") else {}
        states = {markdown.task_progress(b) for b in blocks.values()}
        if not states or not paths.plans_of(base, feat):
            continue  # version 1 of an existing feature has neither
        if states == {"done"}:
            kind, ask = "verify", f"Every task of {item} is built. Verify it now, or later?"
            label, why = f"verify {item}", "forge.py verify records the feature done"
        else:
            kind, ask = "plan", f"{item} has no session prompt yet. Write it now, or later?"
            label = f"finish the plan of {item}"
            why = "tasks.py --mark-ready, then finish.py writes the prompts"
        entry = {"skill": STATION_SKILL["plan"], "kind": kind, "label": label, "why": why}
        entry |= {"args": ["--feat", feat], "items": [item], "recommended": False}
        return [entry], [ask]
    return [], []


def _plan_args(items: list[str], by_id: dict[str, dict]) -> list[str]:
    """The sw-forge arguments for one item; none for several (its scope menu chooses)."""
    if len(items) != 1:
        return []
    row = by_id.get(items[0], {})
    if row.get("kind") == "cr":
        return ["--feat", row["feature"], "--cr", items[0].split(":")[-1]]
    return ["--feat", items[0]]


def _forge(items: list[str], recommended: bool, by_id: dict[str, dict]) -> dict:
    return {
        "skill": STATION_SKILL["plan"],
        "kind": "next",
        "label": f"plan {', '.join(items)} with sw-forge",
        "args": _plan_args(items, by_id),
        "items": items,
        "recommended": recommended,
        "why": "accepted features with confirmed tasks are ready to plan",
    }


def _craft(items: list[str], recommended: bool) -> dict:
    return {
        "skill": "sw-craft",
        "kind": "next",
        "label": f"craft the next feature ({', '.join(items[:3])})",
        "args": ["--item", items[0]],
        "items": items,
        "recommended": recommended,
        "why": "features still in the BA line",
    }
