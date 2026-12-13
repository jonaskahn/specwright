"""Console actions: the only way sw-view writes, and always through the kit's own scripts.

The console never holds a rule of its own. Each action maps to one script call the agent would
make (`record.py q answer`, `review.py accept`, `forge.py status` …), with fixed arguments and
values checked here only for shape. The script decides; its refusal is shown word for word.

Two steps, both through the same script:

    check   runs the call on a throwaway copy of the workspace and reports what would change
            (or the script's refusal). A lifecycle move uses the script's own preview instead.
    do      runs the call for real, if nothing the item depends on changed since the check.

Guards on every write: the console must not be read-only, the project must have no open
parallel run (batch.py owns its items until finish), and the item's files must still match what
the person saw (`seen`). Every write is logged to `.metadata/run/console.log`, which the next
agent session reads (`changes_since`). Task Done is not an action: it needs real checks.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from kitlib import (
    activity,
    chain,
    changes,
    frontmatter,
    graph,
    hashing,
    ids,
    increment,
    lifecycle,
    live,
    markdown,
    paths,
    purpose,
    questions,
    schema,
    workspace,
)

LOG = paths.CONSOLE_LOG
SEEN = f"{paths.RUN}/console.seen"
TIMEOUT = 180
MAX_TEXT = 2000
TASK_STATES = ("planned", "in-progress", "blocked")
LIFECYCLE = {
    "submit-review": "Submit for review",
    "return-spec": "Return to spec",
    "return-review": "Return to review",
    "reopen-shape": "Reopen the slice",
    "accept-slice": "Accept the slice",
}
MOVE_NOTES = {
    "submit-review": "Needs every business question answered and a passing lint.",
    "return-spec": "Back to draft: the accept no longer holds, tasks and plans wait.",
    "return-review": "Back to review: the plans wait for a fresh accept.",
    "reopen-shape": "Reopens the slice itself; sw-craft reshapes it.",
}
BOARD = "INDEX.md"  # rebuilt by graph.py after any write: never what the person saw
SKIP_COPY = {".git", "node_modules", "__pycache__", ".ruff_cache"}
_ID = re.compile(r"^(?:[A-Z][A-Z0-9]*-\d+(?:-\d+)?|IDEA-[a-z0-9][a-z0-9-]{0,60})$")

_lock = threading.Lock()


class Refused(ValueError):
    """The request is understood but may not run now; the message says why."""


# ---------------------------------------------------------------------------------------------
# Requests and fields


@dataclass(frozen=True)
class Field:
    name: str
    label: str
    kind: str = "text"  # text | long | choice | effects
    required: bool = True
    choices: tuple[str, ...] = ()
    hint: str = ""


@dataclass
class Req:
    root: Path
    scope: str
    item: str  # bare ID: FEAT-001, Q-003, TASK-001-2, DEC-004
    fields: dict[str, Any]
    where: Path = field(default_factory=Path)  # the root the call runs against (real or copy)

    @property
    def key(self) -> str:
        return f"{self.scope}:{self.item}"

    @property
    def base(self) -> Path:
        return workspace.scope_dir(self.where, self.scope)


@dataclass(frozen=True)
class Action:
    name: str
    label: str
    target: str  # feature | question | task | decision | idea
    skill: str  # the skill folder that holds the script; "_shared" for shared scripts
    script: str
    argv: Callable[[Req], list[str]]
    fields: tuple[Field, ...] = ()
    preview: str = "copy"  # copy | token
    note: str = ""
    lint_first: bool = False  # the gate reads a fresh lint report, as in the agent's procedure

    def describe(self, enabled: bool = True, why: str = "", **extra: Any) -> dict:
        return {
            "action": self.name,
            "label": self.label,
            "enabled": enabled,
            "why": why,
            "note": self.note,
            "fields": [
                {
                    "name": f.name,
                    "label": f.label,
                    "kind": f.kind,
                    "required": f.required,
                    "choices": list(f.choices),
                    "hint": f.hint,
                }
                for f in self.fields
            ],
            **extra,
        }


def _text(req: Req, name: str, required: bool = True) -> str:
    value = req.fields.get(name, "")
    if not isinstance(value, str):
        raise Refused(f"{name} must be text")
    value = value.strip()
    if any(ord(c) < 32 and c not in "\n\t" for c in value):
        raise Refused(f"{name} holds control characters")
    if len(value) > MAX_TEXT:
        raise Refused(f"{name} is longer than {MAX_TEXT} characters")
    if required and not value:
        raise Refused(f"{name} is needed")
    return value


def _choice(req: Req, name: str, choices: tuple[str, ...]) -> str:
    value = _text(req, name)
    if value not in choices:
        raise Refused(f"{name} must be one of {', '.join(choices)}")
    return value


def _feature(req: Req) -> Path:
    return paths.feature_doc(req.base, req.item)


def _feature_of(task: str) -> str:
    return "FEAT-" + task.split("-")[1]


# ---------------------------------------------------------------------------------------------
# Argument builders: one per action, the same flags the agent's procedure uses


def _who(req: Req) -> list[str]:
    """The decider, when the person gave one; a project with optional sign-off needs none."""
    out = []
    for name, flag in (
        ("role", "--decided-by-role"),
        ("name", "--decided-by-name"),
        ("evidence_kind", "--evidence-kind"),
        ("evidence", "--evidence-ref"),
    ):
        value = _text(req, name, required=False)
        if value:
            out.append(f"{flag}={value}")
    return out


def _q_answer(req: Req) -> list[str]:
    argv = ["q", "answer", req.item, f"--answer={_text(req, 'answer')}", "--as", "sw-craft"]
    argv += _who(req)
    effects = req.fields.get("effects") or []
    if not isinstance(effects, list):
        raise Refused("effects must be a list")
    for effect in effects:
        if not isinstance(effect, dict):
            raise Refused("each effect names a feature and its change")
        feat = str(effect.get("feature", "")).split(":")[-1]
        if not ids.matches_type("feature", feat):
            raise Refused(f"not a feature: {feat!r}")
        if effect.get("change") == "none":
            argv.append(f"--no-change={feat}")
        elif effect.get("change") == "amend":
            sub = Req(req.root, req.scope, req.item, effect)
            current, proposed = _text(sub, "current"), _text(sub, "proposed")
            if "||" in current + proposed:
                raise Refused("wording may not hold '||'")
            argv.append(f"--amend={feat}||{current}||{proposed}")
        else:
            raise Refused(f"{feat}: choose no wording change or a wording change")
    return [*argv, "--cwd", str(req.base)]


def _q_stage(req: Req) -> list[str]:
    to = _choice(req, "to", ("spec", "dev"))
    reason = _text(req, "reason")
    return ["q", "stage", req.item, f"--to={to}", f"--reason={reason}", "--cwd", str(req.base)]


def _q_withdraw(req: Req) -> list[str]:
    reason = _text(req, "reason")
    return ["q", "withdraw", req.item, f"--reason={reason}", "--cwd", str(req.base)]


def _accept(req: Req) -> list[str]:
    argv = [
        "accept",
        "--draft",
        str(_feature(req)),
        "--scope-id",
        req.key,
        "--manifest",
        str(req.base / "project.yaml"),
        "--by",
        "human",
        "--session-ref=sw-view console",
    ]
    skip = _text(req, "skip_review", required=False)
    return [*argv, f"--skip-debate={skip}"] if skip else argv


def _confirm_tasks(req: Req) -> list[str]:
    return ["confirm", req.item, "--tasks", "--by", "human", "--cwd", str(req.base)]


def _task_status(req: Req) -> list[str]:
    state = _choice(req, "state", TASK_STATES)
    argv = ["status", req.item, state, "--cwd", str(req.base)]
    if state == "blocked":
        argv.append(f"--reason={_text(req, 'reason')}")
    return argv


def _plan_ready(req: Req) -> list[str]:
    return ["--feat", req.item, "--mark-ready", "--cwd", str(req.base)]


def _dec_apply(req: Req) -> list[str]:
    feat = _text(req, "to").split(":")[-1]
    if not ids.matches_type("feature", feat):
        raise Refused(f"not a feature: {feat!r}")
    layer = _choice(req, "layer", ("feature", "tasks", "plan"))
    return ["apply", req.item, "--to", feat, "--layer", layer, "--cwd", str(req.base)]


def _purpose_agree(req: Req) -> list[str]:
    # The hash of the brief the page showed: discover.py refuses when the brief changed since.
    shown = _text(req, "hash")
    if not re.fullmatch(r"[0-9a-f]{6,64}", shown):
        raise Refused("hash must be the brief's hash as shown")
    return ["agree", req.item, f"--hash={shown}", "--by", "human", "--cwd", str(req.base)]


def _change(req: Req) -> list[str]:
    title = _text(req, "title")
    why = _text(req, "why", required=False)
    # `change` picks the path itself: in place while no task has started, else a nested CR
    # inside the feature (kitlib/changes.py).
    argv = ["change", f"--of={req.item}", f"--title={title}", "--cwd", str(req.base)]
    argv += _who(req)
    return [*argv, f"--why={why}"] if why else argv


def _feat_of_cr(req: Req) -> str:
    found = paths.find_cr(req.base, req.item)
    if found is None:
        raise Refused(f"{req.item} is not a nested change request of a feature")
    return found[0]


def _cr_accept(req: Req) -> list[str]:
    return [
        "accept-change",
        f"--of={_feat_of_cr(req)}",
        f"--cr={req.item}",
        "--by=human",
        "--cwd",
        str(req.base),
    ]


def _cr_tasks_confirm(req: Req) -> list[str]:
    feat = _feat_of_cr(req)
    return ["confirm", feat, "--tasks", f"--cr={req.item}", "--by", "human", "--cwd", str(req.base)]


def _move(name: str) -> Callable[[Req], list[str]]:
    def argv(req: Req) -> list[str]:
        out = [name, "--item", req.key, "--cwd", str(req.base)]
        if req.fields.get("confirm"):
            out += ["--confirm", str(req.fields["confirm"])]
        return out

    return argv


REASON = Field("reason", "Reason", "long")
WHO = (
    Field("role", "Your role", required=False, hint="Needed when sign-off is required (PO, BA…)."),
    Field("name", "Your name", required=False),
    Field(
        "evidence_kind",
        "Evidence kind",
        "choice",
        required=False,
        choices=("", *schema.EVIDENCE_KINDS),
        hint="With required sign-off: where your decision is written down.",
    ),
    Field("evidence", "Evidence (a link, ticket or minutes ID)", required=False),
)
ACTIONS: dict[str, Action] = {
    a.name: a
    for a in (
        Action(
            "q-answer",
            "Answer",
            "question",
            "_shared",
            "record.py",
            _q_answer,
            (
                Field("answer", "Answer", "long", hint="Pick an option or write the answer."),
                Field(
                    "effects",
                    "What it changes in each feature",
                    "effects",
                    hint="No wording change, or the exact current text and the new text.",
                ),
                *WHO,
            ),
            note="Records a decision. A wording change waits for sw-craft to apply it.",
        ),
        Action(
            "q-stage",
            "Move to another stage",
            "question",
            "_shared",
            "record.py",
            _q_stage,
            (Field("to", "Stage", "choice", choices=("spec", "dev")), REASON),
        ),
        Action(
            "q-withdraw",
            "Withdraw",
            "question",
            "_shared",
            "record.py",
            _q_withdraw,
            (REASON,),
            note="The question closes; its ID stays.",
        ),
        Action(
            "feature-accept",
            "Accept feature",
            "feature",
            "sw-craft",
            "review.py",
            _accept,
            (
                Field(
                    "skip_review",
                    "Reason to accept without the independent review",
                    "long",
                    required=False,
                    hint="Leave empty unless you mean it; the reason is recorded.",
                ),
            ),
            note="Your plain-words accept, bound to the feature text as it is now.",
            lint_first=True,
        ),
        Action(
            "tasks-confirm",
            "Confirm tasks",
            "feature",
            "_shared",
            "chain.py",
            _confirm_tasks,
            note="The feature can be planned once its tasks are confirmed.",
        ),
        Action(
            "plan-ready",
            "Mark plan ready",
            "feature",
            "sw-forge",
            "tasks.py",
            _plan_ready,
            note="Records that the plans cover every task; it is not an approval.",
        ),
        Action(
            "change",
            "Request a change",
            "feature",
            "_shared",
            "record.py",
            _change,
            (
                Field("title", "The change, in one line"),
                Field("why", "Why the feature needs it", "long", required=False),
                *WHO,
            ),
            note=(
                "Nothing built yet: the change lands in this feature (feature, tasks, plans) and "
                "it is accepted again. Building began: the feature stays as it is, and a change "
                "request inside it carries the change with its own criteria, tasks and plan."
            ),
        ),
        Action(
            "cr-accept",
            "Accept change request",
            "change",
            "_shared",
            "record.py",
            _cr_accept,
            note="Your plain-words accept, bound to the change request as it is now.",
        ),
        Action(
            "cr-tasks-confirm",
            "Confirm change tasks",
            "change",
            "_shared",
            "chain.py",
            _cr_tasks_confirm,
            note="The change can be planned once its tasks are confirmed.",
        ),
        Action(
            "purpose-agree",
            "Agree the purpose",
            "idea",
            "sw-craft",
            "discover.py",
            _purpose_agree,
            (Field("hash", "Hash of the brief you read", hint="Filled in from the brief shown."),),
            note="Your agreement, bound to the brief as shown. sw-craft shapes the slices next.",
        ),
        Action(
            "task-status",
            "Set status",
            "task",
            "sw-forge",
            "forge.py",
            _task_status,
            (
                Field("state", "Status", "choice", choices=TASK_STATES),
                Field("reason", "What is missing", "long", required=False),
            ),
            note="Done is set by the agent after the plan's checks pass.",
        ),
        Action(
            "dec-apply",
            "Apply to a feature",
            "decision",
            "_shared",
            "chain.py",
            _dec_apply,
            (
                Field("to", "Feature", "choice"),
                Field("layer", "Layer", "choice", choices=("feature", "tasks", "plan")),
            ),
            note="Records that the layer already reflects the decision.",
        ),
        *(
            Action(
                name,
                label,
                "feature",
                "sw-start",
                "transition.py",
                _move(name),
                (),
                "token",
                MOVE_NOTES.get(name, ""),
                lint_first=name == "submit-review",
            )
            for name, label in LIFECYCLE.items()
        ),
    )
}


# ---------------------------------------------------------------------------------------------
# Finding the scripts


def skills_root() -> Path | None:
    """The folder that holds the installed skills, side by side (sw-start, sw-craft …)."""
    for parent in Path(__file__).resolve().parents:
        if (parent / "sw-view").is_dir() and (parent / "sw-start").is_dir():
            return parent
    return None


def locate(action: Action) -> Path | None:
    here = Path(__file__).resolve().parent.parent  # the scripts folder holding kitlib
    home = skills_root()
    if action.skill == "_shared":
        found = [here / action.script]
        if home is not None:
            found.append(home / "_shared" / "scripts" / action.script)
            found += sorted(home.glob(f"sw-*/_shared/scripts/{action.script}"))
    else:
        found = [home / action.skill / "scripts" / action.script] if home else []
    return next((p for p in found if p.is_file()), None)


# ---------------------------------------------------------------------------------------------
# What may be done to an item


def split_key(root: Path, key: str) -> tuple[str, str]:
    scopes = workspace.list_scopes(root)
    scope, _, item = key.rpartition(":")
    if not scope:
        if len(scopes) != 1:
            raise Refused("name the project: SCOPE:ID")
        scope = scopes[0]
    if scope not in scopes:
        raise Refused(f"no project {scope!r}")
    if not _ID.match(item):
        raise Refused(f"not an item id: {item!r}")
    return scope, item


def kind_of(item: str) -> str:
    if ids.matches_type("feature", item):
        return "feature"
    if item.startswith("Q-"):
        return "question"
    if item.startswith("TASK-"):
        return "task"
    if item.startswith("DEC-"):
        return "decision"
    if ids.matches_type("cr", item):
        return "change"
    if item.startswith("IDEA-"):
        return "idea"
    raise Refused(f"the console has no actions for {item}")


def _record(base: Path, item: str) -> tuple[Path, dict, str]:
    path = paths.record_file(base, item)
    if path is None:
        raise Refused(f"no record {item}")
    fm, body = frontmatter.split(path.read_text(encoding="utf-8"))
    return path, fm or {}, body


def item_files(root: Path, scope: str, item: str) -> list[Path]:
    """The files an action on the item depends on: what `seen` fingerprints."""
    base = workspace.scope_dir(root, scope)
    kind = kind_of(item)
    if kind == "idea":
        brief = purpose.brief_path(base, item)
        return [brief] if brief.is_file() else []
    if kind == "feature" or kind == "task":
        feat = item if kind == "feature" else _feature_of(item)
        folder = paths.feature_dir(base, feat)
        if not folder.is_dir():
            return []
        return sorted(p for p in folder.rglob("*") if p.is_file() and p.name != BOARD)
    nested = paths.find_cr(base, item) if kind == "change" else None
    if nested is not None:
        feat, path = nested
        feature_doc = paths.feature_doc(base, feat)
        folder = paths.cr_dir(base, feat, item)
        return sorted(
            [
                *(p for p in folder.rglob("*") if p.is_file()),
                *([feature_doc] if feature_doc.is_file() else []),
            ]
        )
    path, fm, _ = _record(base, item)
    files = [path]
    for target in fm.get("affects") or []:
        feature_doc = paths.feature_doc(base, str(target).split(":")[-1])
        if feature_doc.is_file():
            files.append(feature_doc)
    return files


def fingerprint(root: Path, scope: str, item: str) -> str:
    digest = hashlib.sha256()
    for path in item_files(root, scope, item):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()[:16]


def _question(base: Path, item: str) -> dict:
    _, fm, body = _record(base, item)
    choices = questions.question_choices(body)
    options = [text.split(") ", 1)[1] for text in choices["options"]]
    status = str(fm.get("status") or "")
    affects = [str(a) for a in fm.get("affects") or []]
    return {
        "status": status,
        "options": options,
        "affects": affects,
        "title": fm.get("title"),
        # The option sw-craft suggests (its letter, or its own words) and why; never applied.
        "suggested": choices["suggested"],
        "suggestedWhy": choices["why"],
        "blocking": graph.is_blocking(fm),
    }


def _idea(root: Path, scope: str, base: Path, item: str) -> dict:
    """The Purpose card the person agrees to, its hash, and what the brief's check says."""
    depth = workspace.governance(root, scope)["depth"]
    text = purpose.brief_path(base, item).read_text(encoding="utf-8")
    body = frontmatter.parse(text).body
    card = markdown.sections(body).get("Purpose card")
    errors, discuss = purpose.check(base, item, depth)
    return {
        "title": (frontmatter.parse(text).fm or {}).get("title") or item,
        "card": [line for _, line in card.lines if line.strip()] if card else [],
        "hash": hashing.short(purpose.purpose_hash(text)),
        "agreement": purpose.status(base, item),
        "errors": errors,
        "discuss": discuss,
    }


# How the page lays the actions out: the next step first, then the rest, going back last.
ORDER = (
    "purpose-agree",
    "q-answer",
    "feature-accept",
    "tasks-confirm",
    "plan-ready",
    "submit-review",
    "accept-slice",
    "change",
    "cr-accept",
    "cr-tasks-confirm",
    "task-status",
    "dec-apply",
    "q-stage",
    "return-review",
    "return-spec",
    "reopen-shape",
    "q-withdraw",
)
FORWARD = {"q-answer", "feature-accept", "tasks-confirm", "plan-ready", "submit-review"}
FORWARD |= {"accept-slice", "change", "purpose-agree", "cr-accept", "cr-tasks-confirm"}
BACK = {"return-review", "return-spec", "reopen-shape", "q-withdraw"}


def _arrange(entries: list[dict]) -> list[dict]:
    for entry in entries:
        name = entry["action"]
        entry["step"] = "next" if name in FORWARD else "back" if name in BACK else "more"
    return sorted(entries, key=lambda e: (not e["enabled"], ORDER.index(e["action"])))


def options(root: Path, key: str, edit: bool = True) -> dict:
    """The actions the console offers for one item, each enabled or with the reason it is not."""
    scope, item = split_key(root, key)
    base = workspace.scope_dir(root, scope)
    kind = kind_of(item)
    out: list[dict] = []
    extra: dict[str, Any] = {}
    if kind == "question":
        q = _question(base, item)
        extra = {"question": q}
        open_ = q["status"] in ("open", "proposed", "assumed")
        why = "" if open_ else f"the question is {q['status'] or 'closed'}"
        for name in ("q-answer", "q-stage", "q-withdraw"):
            out.append(ACTIONS[name].describe(open_, why))
    elif kind == "decision":
        _, fm, _ = _record(base, item)
        affects = [str(a).split(":")[-1] for a in fm.get("affects") or []]
        feats = tuple(a for a in affects if ids.matches_type("feature", a))
        action = ACTIONS["dec-apply"]
        described = action.describe(bool(feats), "" if feats else "it affects no feature")
        described["fields"][0]["choices"] = list(feats)
        out.append(described)
    elif kind == "change":
        extra = _change_extra(base, item)
        out += _change_options(extra)
    elif kind == "task":
        out.append(ACTIONS["task-status"].describe())
    elif kind == "idea":
        extra = {"idea": _idea(root, scope, base, item)}
        state = extra["idea"]
        why = (
            "already agreed to this brief"
            if state["agreement"] == "fresh"
            else "the brief does not pass its check yet: " + "; ".join(state["errors"][:3])
            if state["errors"]
            else ""
        )
        out.append(ACTIONS["purpose-agree"].describe(not why, why))
    else:
        out += _feature_options(base, scope, item)
        extra = {"changes": changes.states(base, item)}
    if workspace.governance(root, scope)["signoff"] == "optional":
        # The owner decides alone: no decider or evidence to ask for.
        who = {f.name for f in WHO}
        for entry in out:
            entry["fields"] = [f for f in entry["fields"] if f["name"] not in who]
    if not edit:
        for entry in out:
            entry.update(enabled=False, why="the console is read-only (view.py serve --read-only)")
    if live.running(root, scope):
        for entry in out:
            entry.update(enabled=False, why="a parallel run is open; wait until it finishes")
    for entry in out:
        if entry["enabled"] and locate(ACTIONS[entry["action"]]) is None:
            missing = ACTIONS[entry["action"]].skill
            entry.update(enabled=False, why=f"install {missing} next to sw-view to do this here")
    return {
        "key": f"{scope}:{item}",
        "kind": kind,
        "seen": fingerprint(root, scope, item),
        "actions": _arrange(out),
        **extra,
    }


def _feature_options(base: Path, scope: str, feat: str) -> list[dict]:
    out = []
    state = chain.feature_state(base, feat)
    feature_doc, tasks = state["feature"]["state"], state["tasks"]["state"]
    if feature_doc == "missing":
        why = "no feature yet: sw-craft writes it"
        return [ACTIONS["feature-accept"].describe(False, why)]
    if increment.built(base, feat):
        return [ACTIONS["change"].describe()]
    feature_why = {"confirmed": "already accepted"}.get(feature_doc, "")
    out.append(ACTIONS["feature-accept"].describe(not feature_why, feature_why))
    tasks_why = {
        "missing": "no tasks yet: sw-craft writes them after the group's features are accepted",
        "stale-feature": "the feature changed after the tasks: sw-craft updates them first",
        "confirmed": "already confirmed",
    }.get(tasks, "")
    out.append(ACTIONS["tasks-confirm"].describe(not tasks_why, tasks_why))
    plans = state.get("plans") or []
    plan_why = "" if plans else "no plan yet: sw-forge writes it"
    out.append(ACTIONS["plan-ready"].describe(not plan_why, plan_why))
    try:
        current = lifecycle.feature(base, f"{scope}:{feat}")
    except (ValueError, OSError):
        current = {"available": [], "publication": {}}
    for name in _moves(current):
        out.append(ACTIONS[name].describe())
    if feature_doc == "confirmed":
        # One way to change an accepted feature (record.py change); it decides in place or a
        # nested change request from whether building began.
        out.append(ACTIONS["change"].describe())
    return out


def _change_extra(base: Path, item: str) -> dict[str, Any]:
    """What the page shows of a nested change request: its stage, hashes' states and next step."""
    found = paths.find_cr(base, item)
    if found is None:
        return {"change": None}
    return {"change": changes.state_of(base, found[0], item)}


def _change_options(extra: dict[str, Any]) -> list[dict]:
    state = extra.get("change")
    if state is None:
        return []
    accept_why = {"fresh": "already accepted"}.get(state["accept"]["state"], "")
    if state["status"] in changes.CLOSED:
        accept_why = f"the change request is {state['status']}"
    elif not accept_why and state["blockers"] and state["stage"] == "accept":
        accept_why = "not complete yet: " + "; ".join(state["blockers"][:3])
    tasks_why = ""
    if state["status"] in changes.CLOSED:
        tasks_why = f"the change request is {state['status']}"
    elif state["accept"]["state"] != "fresh":
        tasks_why = "accept the change request first"
    elif state["tasks"]["state"] in ("missing", "stale-cr"):
        tasks_why = (
            "no tasks yet: the agent writes them (chain.py draft)"
            if state["tasks"]["state"] == "missing"
            else "the change request changed after its tasks: update them first"
        )
    elif state["tasks"]["state"] == "confirmed":
        tasks_why = "already confirmed"
    return [
        ACTIONS["cr-accept"].describe(not accept_why, accept_why),
        ACTIONS["cr-tasks-confirm"].describe(not tasks_why, tasks_why),
    ]


def _moves(current: dict) -> list[str]:
    """Lifecycle moves worth offering from where the feature stands; transition.py decides."""
    available = set(current.get("available") or [])
    station = current.get("station")
    published = (current.get("publication") or {}).get("published")
    moves = [m for m in ("submit-review", "accept-slice") if m in available]
    if station in ("review", "tasks", "plan", "publish") and not published:
        moves.append("return-spec")
    if station in ("tasks", "plan") and not published:
        moves.append("return-review")
    if station == "spec" and current.get("status") == "draft":
        moves.append("reopen-shape")
    return moves


# ---------------------------------------------------------------------------------------------
# Running


def _copy(root: Path) -> Path:
    """A throwaway copy of the workspace without the console, its data or caches."""
    holder = Path(tempfile.mkdtemp(prefix="sw-console-"))

    def ignore(folder: str, names: list[str]) -> set[str]:
        here = Path(folder)
        skip = {n for n in names if n in SKIP_COPY}
        if here.name == "generated" and here.parent.name == ".metadata":
            skip.add("data")  # reports (the lint gate) stay; the console's data does not
        if (here / "project.yaml").is_file() or (here / "workspace.yaml").is_file():
            skip.add("console")
        return skip

    target = holder / root.name
    shutil.copytree(root, target, ignore=ignore, symlinks=True)
    return target


def _tree(root: Path) -> dict[str, str]:
    """Every spec file under root with its hash; skips what `_copy` skips."""
    out = {}
    for folder, dirs, files in os.walk(root):
        here = Path(folder)
        drop = SKIP_COPY | ({"generated"} if here.name == ".metadata" else set())
        if (here / "project.yaml").is_file() or (here / "workspace.yaml").is_file():
            drop = drop | {"console"}
        dirs[:] = [d for d in dirs if d not in drop]
        for name in files:
            path = here / name
            if not path.is_symlink():
                rel = path.relative_to(root).as_posix()
                out[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
    return out


def _changed(before: dict[str, str], after: dict[str, str]) -> list[str]:
    """The spec files a person cares about: no boards, logs or kit bookkeeping."""
    out = []
    for rel in sorted(set(before) | set(after)):
        name = rel.rsplit("/", 1)[-1]
        if before.get(rel) == after.get(rel) or name in (BOARD, ".gitignore"):
            continue
        if "/.metadata/" in f"/{rel}":
            continue
        out.append(("new " if rel not in before else "gone " if rel not in after else "") + rel)
    return out


def _run(action: Action, argv: list[str], cwd: Path) -> dict:
    script = locate(action)
    if script is None:
        raise Refused(f"install {action.skill} next to sw-view to do this here")
    try:
        proc = subprocess.run(
            [sys.executable, str(script), *argv],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=TIMEOUT,
            # The activity list says "you" for what the person did here (kitlib/activity.py).
            env={**os.environ, activity.ACTOR_ENV: "you"},
        )
    except subprocess.TimeoutExpired as exc:
        raise Refused(f"{action.script} did not finish in {TIMEOUT} s") from exc
    said = readable(proc.stdout) + readable(proc.stderr)
    return {"code": proc.returncode, "said": said[-40:], "stdout": proc.stdout}


HIDDEN_KEYS = {"inputs", "dry_run", "applied", "made", "plan"}


def readable(text: str) -> list[str]:
    """A script's output as short lines for a person: JSON flattened, headers and noise dropped."""
    stripped = text.strip()
    if not stripped:
        return []
    try:
        whole = json.loads(stripped)
    except ValueError:
        whole = None
    if isinstance(whole, dict):
        return _flat(whole)
    out = []
    for line in stripped.splitlines():
        line = line.strip()
        if not line or line in ("done:", "plan:") or line.startswith("warning: data"):
            continue
        try:
            item = json.loads(line)
        except ValueError:
            item = None
        out += _flat(item) if isinstance(item, dict) else [line.removeprefix("error: ")]
    return out


def _flat(doc: dict) -> list[str]:
    out = []
    for key, value in doc.items():
        if key in HIDDEN_KEYS or value in (None, "", [], {}):
            continue
        if isinstance(value, bool):
            value = "yes" if value else "no"
        elif isinstance(value, list):
            value = ", ".join(str(v) for v in value)
        elif isinstance(value, dict):
            continue
        out.append(f"{key.replace('_', ' ')}: {value}")
    return out


LINT = Action("lint", "Lint", "feature", "_shared", "sw_lint.py", lambda req: [])


def _lint(action: Action, req: Req, where: Path) -> dict | None:
    """Run the review lint first when the action's gate needs it; its findings if it blocks."""
    if not action.lint_first:
        return None
    argv = ["--root", str(where), "--scope", req.scope, "--gate", "review"]
    result = _run(LINT, argv, workspace.scope_dir(where, req.scope))
    if result["code"] == 0:
        return None
    lines = [line for line in result["said"] if " error " in line or "blocking" in line]
    return {**result, "said": ["the review lint blocks it:", *lines[:12]]}


def _guard(root: Path, scope: str, item: str, seen: str | None, edit: bool) -> None:
    if not edit:
        raise Refused("the console is read-only (view.py serve --read-only)")
    if live.running(root, scope):
        raise Refused("a parallel run is open in this project; wait until it finishes")
    if seen is not None and seen != fingerprint(root, scope, item):
        raise Refused("this item changed since you opened it; the page reloads, then try again")


def _prepare(root: Path, body: dict) -> tuple[Action, Req]:
    name = str(body.get("action") or "")
    action = ACTIONS.get(name)
    if action is None:
        raise Refused(f"unknown action {name!r}")
    scope, item = split_key(root, str(body.get("key") or ""))
    if kind_of(item) != action.target:
        raise Refused(f"{action.label} does not apply to {item}")
    fields = body.get("fields") or {}
    if not isinstance(fields, dict):
        raise Refused("fields must be an object")
    return action, Req(root, scope, item, dict(fields), root)


def check(root: Path, body: dict, edit: bool = True) -> dict:
    """What the action would do, from the script itself, without touching the workspace."""
    action, req = _prepare(root, body)
    _guard(root, req.scope, req.item, None, edit)
    seen = fingerprint(root, req.scope, req.item)
    copy = _copy(root)
    try:
        blocked = _lint(action, req, copy)
        if blocked:
            return _answer(action, req, False, blocked, [], seen)
        if action.preview == "token":
            # transition.py previews by itself; the copy carries the fresh lint report it reads.
            req.where = copy
            result = _run(action, action.argv(req), req.base)
            return _answer(action, req, result["code"] == 0, result, [], seen)
        req.where = copy
        argv = action.argv(req)
        before = _tree(copy)
        result = _run(action, argv, workspace.scope_dir(copy, req.scope))
        after = _tree(copy)
    finally:
        shutil.rmtree(copy.parent, ignore_errors=True)
    return _answer(action, req, result["code"] == 0, result, _changed(before, after), seen)


def do(root: Path, body: dict, edit: bool = True) -> dict:
    """Run the action for real; refuse when the item changed since `seen`."""
    action, req = _prepare(root, body)
    seen = body.get("seen")
    if not isinstance(seen, str) or not seen:
        raise Refused("run the check first")
    with _lock:
        _guard(root, req.scope, req.item, seen, edit)
        blocked = _lint(action, req, root)
        if blocked:
            return _answer(action, req, False, blocked, [], seen)
        if action.preview == "token":
            preview = _run(action, action.argv(req), req.base)
            if preview["code"] != 0:
                return _answer(action, req, False, preview, [], seen)
            try:
                token = json.loads(preview["stdout"])["confirm"]
            except (ValueError, KeyError, TypeError) as exc:
                raise Refused("the preview gave no confirmation") from exc
            req.fields["confirm"] = token
        before = _tree(root)
        result = _run(action, action.argv(req), req.base)
        after = _tree(root)
        changed = _changed(before, after)
        ok = result["code"] == 0
        if ok:
            _log(root, req, action)
            live.refresh_if_shown(root, req.scope)
        return _answer(action, req, ok, result, changed, fingerprint(root, req.scope, req.item))


def _answer(action: Action, req: Req, ok: bool, result: dict, changed: list, seen: str) -> dict:
    return {
        "action": action.name,
        "key": req.key,
        "ok": ok,
        "said": result["said"],
        "changed": changed,
        "seen": seen,
    }


# ---------------------------------------------------------------------------------------------
# The log the agent reads


def _log(root: Path, req: Req, action: Action) -> None:
    base = workspace.scope_dir(root, req.scope)
    fields = {k: v for k, v in req.fields.items() if k != "confirm"}
    entry = {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "action": action.name,
        "label": action.label,
        "key": req.key,
        "fields": fields,
    }
    path = base / LOG
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def changes_since(base: Path, mark: bool = False) -> list[dict]:
    """Console writes not yet seen by an agent session; `mark` records them as seen."""
    path = base / LOG
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    seen_file = base / SEEN
    try:
        start = int(seen_file.read_text(encoding="utf-8").strip() or 0)
    except (OSError, ValueError):
        start = 0
    out = []
    for line in lines[start:]:
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    if mark:
        seen_file.write_text(f"{len(lines)}\n", encoding="utf-8")
    return out


def words(entry: dict) -> str:
    """'Answer Q-003: Include shipping' — one line for the agent's brief."""
    text = f"{entry.get('label', entry.get('action'))} {entry.get('key', '')}"
    fields = entry.get("fields") or {}
    for name in ("answer", "state", "reason", "title", "to"):
        if fields.get(name):
            text += f": {str(fields[name])[:80]}"
            break
    return text
