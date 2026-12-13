"""Technical concerns: a cache, a slow query, a race, a migration, found before or during building.

A concern (`TC-NNN`, records/concerns/) is raised by a station (sw-start, sw-craft, a review
lens) or by the builder on a task (`forge.py concern`). A person decides its outcome, the
smallest that fits (the concern.md reference):

- ``absorb``: fixed inside the current task; no criterion, stack item or file outside the plan
  changes. The builder may record this alone (``absorbed``); finish lists it once for the owner.
- ``task``: technical tasks in the same feature, tracing to the concern (`Traces to: TC-NNN`).
  A started feature takes them in place: the feature stays as it is, the tasks are confirmed
  again and only the new tasks are planned. A built feature gets a technical feature instead.
- ``feature``: a feature in group `technical` whose feature names the concern (`concern: TC-NNN`).
- ``defer``: kept on the deferred list until someone decides again.
- ``reject``: closed with the reason.

A concern raised in sw-craft may be **postponed**: the analysis cannot judge it yet, so it stays
open, names the features it touches and stops no business work. It comes back before their
plan: `chain.plan_gate` and `forge.py plan` refuse while it is open (blockers.plan_concerns).

`task`, `feature` and `reject` cite the decision record (`DEC-NNN`) that holds who decided and why.
The concern closes once the work it led to is done (`close` refuses before that).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from kitlib import frontmatter, ids, markdown, paths, progress
from kitlib.recordops import Ctx, Plan, RecordError, _line, _record, affects_list, new_plan

KINDS = (
    "cache",
    "performance",
    "concurrency",
    "data-migration",
    "security",
    "resilience",
    "observability",
    "dependency",
    "debt",
    "other",
)
OUTCOMES = ("absorb", "task", "feature", "defer", "reject")
NEEDS_DECISION = ("task", "feature", "reject")
STATIONS = ("sw-start", "sw-craft", "review", "sw-forge", "owner")
TECHNICAL_GROUP = "technical"
_TASK = re.compile(r"^TASK-\d{3}-\d+$")


def _raised_by(value: str) -> str:
    value = value.strip()
    if value in STATIONS or _TASK.match(value):
        return value
    raise RecordError(f"raised by must be a TASK id or one of {', '.join(STATIONS)}")


def _kind(value: str) -> str:
    if value not in KINDS:
        raise RecordError(f"kind must be one of {', '.join(KINDS)}")
    return value


def _body(title: str, evidence: str, fix: str = "") -> str:
    parts = [
        f"## Concern\n\n{title}\n",
        f"## Evidence\n\n{evidence.strip() or 'None yet: the first step is to measure.'}\n",
        "## Options\n\n- Not yet discussed.\n",
        "## Decision\n\nOpen.\n",
    ]
    if fix:
        parts[-1] = "## Decision\n\nAbsorbed by the builder inside the task.\n"
        parts.append(f"## Fix\n\n{fix.strip()}\n")
    return "\n".join(parts)


def concern_new(
    ctx: Ctx,
    title: str,
    kind: str,
    evidence: str,
    touches: list[str],
    raised_by: str,
    fix: str = "",
    plan: Plan | None = None,
) -> Plan:
    """A new concern; with `fix` it is recorded as already absorbed (closed, not yet reported)."""
    title = _line(title, "title", 120)
    who = _raised_by(raised_by)
    # A concern raised at the start may touch no feature yet; a builder's touches its own.
    wanted = list(touches)
    if not wanted and _TASK.match(who):
        wanted = ["FEAT-" + who.split("-")[1]]
    targets = affects_list(ctx, wanted, "touches") if wanted else []
    if fix and not _TASK.match(who):
        raise RecordError("only the builder absorbs a concern, inside a task: raise it by TASK id")
    plan = plan or new_plan(ctx)
    identity = plan.next_id("TC")
    fm: dict[str, Any] = {
        "id": identity,
        "type": "concern",
        "scope": ctx.scope,
        "title": title,
        "aliases": [],
        "status": "closed" if fix else "open",
        "kind": _kind(kind),
        "raised_by": who,
        "touches": targets,
        "outcome": "absorb" if fix else "",
        "decision": "",
        "created": ctx.today,
    }
    if fix:
        fm["reported"] = False
    path = paths.record_dir(ctx.base, identity) / ids.record_filename(identity, title)
    plan.creates[path] = frontmatter.render(fm, _body(title, evidence, fix))
    plan.summary.append(
        f"create {path.relative_to(ctx.base).as_posix()} ({fm['status']}, {kind}, by {who})"
    )
    return plan


def concern_postpone(ctx: Ctx, identity: str, touches: list[str], why: str) -> Plan:
    """Keep an open concern for the plan of the features it touches (they must be named)."""
    path, fm, body = _record(ctx, identity)
    if fm.get("type") != "concern":
        raise RecordError(f"{identity} is not a concern")
    if fm.get("status") != "open":
        raise RecordError(f"{identity} is {fm.get('status')}; only an open concern is postponed")
    if _TASK.match(str(fm.get("raised_by") or "")):
        raise RecordError(f"{identity} came from a task being built: it is decided now")
    if not why.strip():
        raise RecordError("postpone needs --why: what the analysis cannot judge yet")
    merged = list(fm.get("touches") or [])
    for target in affects_list(ctx, touches, "touches") if touches else []:
        if target not in merged:
            merged.append(target)
    if not merged:
        raise RecordError("postpone names the features it waits for: --touches FEAT-NNN")
    fm = {**fm, "touches": merged, "postponed": "plan"}
    text = f"Postponed until the plan of {', '.join(merged)}: {_line(why, 'why', 400)}"
    body = re.sub(r"## Decision\n\n.*?(?=\n## |\Z)", f"## Decision\n\n{text}\n", body, flags=re.S)
    plan = new_plan(ctx)
    plan.rewrites[path] = frontmatter.render(fm, body)
    plan.summary.append(f"postpone {identity} until the plan of {', '.join(merged)}")
    return plan


def _decisions(ctx: Ctx) -> set[str]:
    return {p.name.split("--")[0].split(".")[0] for p in paths.record_files(ctx.base, "DEC")}


def concern_decide(ctx: Ctx, identity: str, outcome: str, dec: str = "", why: str = "") -> Plan:
    """Record the person's outcome; `task`, `feature` and `reject` cite a DEC, `defer` a reason."""
    path, fm, body = _record(ctx, identity)
    if fm.get("type") != "concern":
        raise RecordError(f"{identity} is not a concern")
    if outcome not in OUTCOMES:
        raise RecordError(f"outcome must be one of {', '.join(OUTCOMES)}")
    state = str(fm.get("status"))
    if state == "closed":
        raise RecordError(f"{identity} is closed; raise a new concern if it came back")
    if state == "decided" and fm.get("outcome") != "defer":
        raise RecordError(
            f"{identity} is decided ({fm.get('outcome')}); only a deferred one is decided again"
        )
    if outcome in NEEDS_DECISION:
        if not ids.matches_type("dec", dec):
            raise RecordError(f"{outcome} cites the decision: --dec DEC-NNN (record.py dec new)")
        if dec not in _decisions(ctx):
            raise RecordError(f"no decision {dec} in records/decisions/")
    if outcome == "defer" and not why.strip():
        raise RecordError("defer needs --why: what must happen before it is picked up")
    fm = {**fm, "status": "closed" if outcome == "reject" else "decided", "outcome": outcome}
    fm["decision"] = dec
    fm.pop("postponed", None)
    text = f"Outcome: {outcome}" + (f" ({dec})" if dec else "") + "."
    if why.strip():
        text += f" {_line(why, 'why', 400)}"
    body = re.sub(r"## Decision\n\n.*?(?=\n## |\Z)", f"## Decision\n\n{text}\n", body, flags=re.S)
    plan = new_plan(ctx)
    plan.rewrites[path] = frontmatter.render(fm, body)
    plan.summary.append(f"decide {identity}: {outcome}" + (f" ({dec})" if dec else ""))
    return plan


def work_of(base: Path, identity: str) -> dict[str, dict[str, str]]:
    """The tasks that trace to the concern and the features that carry it, with their states."""
    tasks: dict[str, str] = {}
    for tasks_path in paths.tasks_files(base):
        feat = tasks_path.name.split(".")[0]
        for tid, block in progress.task_blocks(base, feat).items():
            refs = {r.id for r in ids.find_refs(block.field_line("Traces to"))}
            if identity in refs:
                tasks[tid] = markdown.task_progress(block)
    features: dict[str, str] = {}
    for feat in paths.feature_ids(base):
        feature_doc = paths.feature_doc(base, feat)
        fm = frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {}
        if str(fm.get("concern") or "") == identity:
            features[feat] = str(fm.get("status") or "")
    return {"tasks": tasks, "features": features}


def unfinished(base: Path, identity: str, outcome: str) -> list[str]:
    """Why a decided concern cannot close yet; empty once its work is done."""
    work = work_of(base, identity)
    if outcome == "task":
        if not work["tasks"]:
            return ["no task traces to it yet"]
        return [f"{t} is {s}" for t, s in sorted(work["tasks"].items()) if s != "done"]
    if outcome == "feature":
        if not work["features"]:
            return ["no technical feature names it yet (concern: in its front matter)"]
        return [
            f"{f} is {s}"
            for f, s in sorted(work["features"].items())
            if s not in ("done", "shipped")
        ]
    if outcome == "defer":
        return ["it is deferred: decide it again first"]
    return []


def concern_close(ctx: Ctx, identity: str, reason: str = "") -> Plan:
    path, fm, body = _record(ctx, identity)
    if fm.get("type") != "concern":
        raise RecordError(f"{identity} is not a concern")
    if fm.get("status") != "decided":
        raise RecordError(f"{identity} is {fm.get('status')}; only a decided concern closes")
    waiting = unfinished(ctx.base, identity, str(fm.get("outcome")))
    if waiting:
        raise RecordError(f"{identity} is not finished: " + "; ".join(waiting))
    if reason.strip():
        body = body.rstrip("\n") + f"\n\n## Closed\n\n{_line(reason, 'reason', 400)}\n"
    plan = new_plan(ctx)
    plan.rewrites[path] = frontmatter.render({**fm, "status": "closed"}, body)
    plan.summary.append(f"close {identity}")
    return plan


def mark_reported(ctx: Ctx, identities: list[str]) -> Plan:
    """Absorbed concerns the owner has now been shown once (finish.py)."""
    plan = new_plan(ctx)
    for identity in identities:
        path, fm, body = _record(ctx, identity)
        plan.rewrites[path] = frontmatter.render({**fm, "reported": True}, body)
        plan.summary.append(f"reported {identity}")
    return plan


def listing(base: Path) -> dict[str, list[dict[str, Any]]]:
    """Every concern by what it needs: discussion now or before a plan (postponed), work,
    closing, or nothing (reported)."""
    out: dict[str, list[dict[str, Any]]] = {
        "open": [],
        "postponed": [],
        "in_work": [],
        "ready_to_close": [],
        "deferred": [],
        "absorbed_unreported": [],
    }
    for path in paths.record_files(base, "TC"):
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        row = {
            "id": str(fm.get("id") or path.name.split("--")[0]),
            "title": str(fm.get("title") or ""),
            "kind": str(fm.get("kind") or ""),
            "touches": [str(t) for t in fm.get("touches") or []],
            "raised_by": str(fm.get("raised_by") or ""),
            "outcome": str(fm.get("outcome") or ""),
        }
        state = str(fm.get("status"))
        if state == "open":
            out["postponed" if fm.get("postponed") else "open"].append(row)
        elif state == "decided" and row["outcome"] == "defer":
            out["deferred"].append(row)
        elif state == "decided":
            waiting = unfinished(base, row["id"], row["outcome"])
            row["waiting"] = waiting
            out["in_work" if waiting else "ready_to_close"].append(row)
        elif row["outcome"] == "absorb" and fm.get("reported") is False:
            out["absorbed_unreported"].append(row)
    return out


def line(row: dict[str, Any]) -> str:
    touches = f" ({', '.join(row['touches'])})" if row.get("touches") else ""
    return f"{row['id']} [{row['kind']}] {row['title']}{touches}"
