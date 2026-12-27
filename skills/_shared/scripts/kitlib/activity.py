"""Who did what, and which agent is working on what: one JSON line per note.

`live.fresh_after` wraps every script that writes spec files. Before the script runs it takes
the input digest of each project whose data is shown; after, a project whose digest moved gets
one "change" note: who did it (the agent's own name, or "you" when the person acted from the
console), the skill that owns the script, a verb in plain words, the item the script was pointed
at and the step it belongs to (feature, tasks, plan...). A script that changed nothing leaves no
note, and a project that never showed data pays nothing for change notes.

Agents also leave two explicit notes, whether or not the console is used: "working" when they
start on an item (`agents.py working`) and "done" when a station finishes (`finish.py` writes
it). Nothing here locks anything: the notes only report, and the person decides.

An agent names itself with SPECWRIGHT_AGENT (any short name); without it a few known hosts are
recognised from their environment, else the name is "agent". The console's own runs set
SPECWRIGHT_ACTOR=you. Every note also names the person (`user`, `name`) from kitlib/identity.py;
the per-file history of what changed lives beside each file (kitlib/history.py).

Notes are metadata only: no answer, reason or other field value. They live in
`.metadata/activity.log`, tracked by git with `merge=union` so a team that commits the spec
shares them; `data_export.export_activity` reads them.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from kitlib import dataformat, identity, paths, workspace

LOG = f"{paths.META}/activity.log"
ATTRIBUTES = f"{paths.META}/.gitattributes"
KEEP = 400  # lines kept per project; older ones are dropped when the log grows past twice this
ACTOR_ENV = "SPECWRIGHT_ACTOR"
AGENT_ENV = "SPECWRIGHT_AGENT"
PERSON = "you"
# Best effort when the agent did not name itself: an environment variable its host sets.
HOSTS = identity.HOSTS
MARKS = ("change", "working", "done")
STEPS = ("purpose", "split", "feature", "tasks", "plan", "build", "tests", "publish")
ACTIVE_MINUTES = 60  # an agent with a note this recent is working; older, it went quiet
QUIET_HOURS = 48  # a quiet agent is still listed this long, then dropped
PATH_FLAGS = ("--cwd", "--root", "--scope-root", "--manifest")
_ITEM = re.compile(r"(?:\b([A-Z][A-Z0-9]*):)?\b((?:FEAT|TASK|AC|Q|DEC|CR|IDEA|BO)-[A-Za-z0-9-]+)")
_NAME = re.compile(r"[^a-z0-9._-]+")

# (script, first word) → verb. The first word is the subcommand when the script has one.
VERBS: dict[tuple[str, str], str] = {
    ("record", "q"): "updated question",
    ("record", "dec"): "recorded a decision on",
    ("record", "accept-split"): "accepted the split of",
    ("record", "reserve"): "reserved",
    ("record", "regroup"): "moved to another group",
    ("record", "change"): "opened a change for",
    ("record", "accept-change"): "accepted the change request of",
    ("chain", "task"): "set the status of a change task of",
    ("chain", "draft"): "wrote the change tasks or plan of",
    ("new_feature", ""): "wrote the feature of",
    ("compile_feature", ""): "wrote the feature of",
    ("review", "accept"): "accepted the feature of",
    ("review", ""): "reviewed",
    ("debate", ""): "reviewed",
    ("chain", "confirm"): "confirmed the tasks of",
    ("chain", "apply"): "applied",
    ("tasks", ""): "wrote the tasks of",
    ("forge", "plan"): "planned",
    ("forge", "status"): "set the status of",
    ("forge", "takeover"): "took over",
    ("task_prompts", ""): "wrote the sessions of",
    ("transition", "submit-review"): "submitted for review",
    ("transition", "return-spec"): "returned to spec",
    ("transition", "return-review"): "returned to review",
    ("transition", "reopen-shape"): "reopened the slice of",
    ("transition", "accept-slice"): "accepted the slice of",
    ("transition", "request-publish"): "asked to publish",
    ("discover", "agree"): "agreed the purpose of",
    ("embed_diagram", ""): "drew a diagram for",
    ("render_diagram", ""): "drew a diagram for",
    ("cr", ""): "opened a change request on",
    ("publish", ""): "published",
    ("tracker_apply", ""): "published",
    ("status_sync", ""): "synced the tracker status of",
}
# The step of the work a script's change belongs to, for "who worked on it".
STEP_OF: dict[tuple[str, str], str] = {
    ("discover", "agree"): "purpose",
    ("record", "accept-split"): "split",
    ("record", "reserve"): "split",
    ("transition", "accept-slice"): "split",
    ("new_feature", ""): "feature",
    ("compile_feature", ""): "feature",
    ("review", ""): "feature",
    ("debate", ""): "feature",
    ("tasks", ""): "tasks",
    ("chain", "confirm"): "tasks",
    ("forge", "plan"): "plan",
    ("task_prompts", ""): "plan",
    ("forge", "status"): "build",
    ("publish", ""): "publish",
    ("tracker_apply", ""): "publish",
    ("status_sync", ""): "publish",
}
# Who writes through a shared script when neither its folder nor `--as` says (source tree).
OWNERS = {"record": "sw-craft", "chain": "sw-craft", "cite": "sw-craft", "foundation": "sw-start"}
# Scripts that leave their own note (finish.py writes "done"), so a change note would repeat it.
OWN_NOTE = ("finish",)
# Words of `record.py q …` that say more than "updated".
Q_VERBS = {"new": "asked", "answer": "answered", "stage": "moved", "withdraw": "withdrew"}


def name(text: str) -> str:
    """A short, safe agent name: lower case, letters, digits, dot, dash and underscore."""
    return _NAME.sub("-", (text or "").strip().lower()).strip("-._")[:32]


def agent() -> str:
    """This agent's name: SPECWRIGHT_AGENT, else a known host, else "agent"."""
    return identity.agent()


def person(cwd: Path | None = None) -> dict[str, str]:
    """The person behind the note (kitlib/identity.py): username and display name."""
    found = identity.current(cwd)
    return {"user": found.username, "name": found.name}


def _flag(argv: list[str], flag: str) -> str | None:
    for i, arg in enumerate(argv):
        if arg == flag and i + 1 < len(argv):
            return argv[i + 1]
        if arg.startswith(flag + "="):
            return arg.split("=", 1)[1]
    return None


def who(script: Path | None = None, argv: list[str] | None = None) -> str:
    """ "you" for the console's runs and a person's recorded act (`--by human`); else the agent."""
    if os.environ.get(ACTOR_ENV):
        return name(os.environ[ACTOR_ENV]) or PERSON
    if (_flag(argv or [], "--by") or "").lower() in ("human", "person", "owner", PERSON):
        return PERSON
    return agent()


def skill(script: Path, argv: list[str]) -> str:
    """The skill whose script ran: `--as`, else its sw-* folder, else the shared owner."""
    given = _flag(argv, "--as")
    if given:
        return given[:40]
    for part in reversed(script.resolve().parts[:-1]):
        if part.startswith("sw-"):
            return part
    return OWNERS.get(script.stem, "kit")


def script_label(script: Path, argv: list[str]) -> str:
    """`forge status`, `record q`, `review accept`: the script and its subcommand, if it has one."""
    name_, first = _key(script, argv)
    words = {w for (n, w) in (*VERBS, *STEP_OF) if n == name_ and w}
    return f"{name_} {first}" if first in words else name_


def _key(script: Path, argv: list[str]) -> tuple[str, str]:
    words = [a for a in argv if not a.startswith("-")]
    return script.stem, (words[0] if words else "")


def step(script: Path, argv: list[str]) -> str | None:
    name_, first = _key(script, argv)
    if name_ == "tasks" and "--mark-ready" in argv:
        return "plan"
    return STEP_OF.get((name_, first)) or STEP_OF.get((name_, ""))


def verb(script: Path, argv: list[str]) -> str:
    words = [a for a in argv if not a.startswith("-")]
    first = words[0] if words else ""
    name = script.stem
    if name == "tasks" and "--mark-ready" in argv:
        return "marked the plan ready for"
    if name == "record" and first == "q" and len(words) > 1:
        return Q_VERBS.get(words[1], "updated question")
    return VERBS.get((name, first)) or VERBS.get((name, "")) or "updated"


def item(argv: list[str], scope: str) -> str | None:
    """The first item ID the script was given, qualified with its project.

    Folders (`--cwd` and the like) are skipped, so a folder name never reads as an item.
    """
    skip = False
    for arg in argv:
        if skip:
            skip = False
            continue
        if arg in PATH_FLAGS:
            skip = True
            continue
        if arg.split("=", 1)[0] in PATH_FLAGS:
            continue
        found = _ITEM.search(arg.split("=", 1)[-1] if arg.startswith("--") else arg)
        if found:
            return f"{found.group(1) or scope}:{found.group(2)}"
    return None


def digests(root: Path | None) -> dict[str, str]:
    """Input digest of each project whose data is shown; empty when none is."""
    if root is None:
        return {}
    out: dict[str, str] = {}
    try:
        for folder, label, scopes in dataformat.targets(root):
            if label != "*" and (folder / "index.json").is_file():
                out[label] = dataformat.inputs_digest(root, scopes)
    except (OSError, ValueError, workspace.WorkspaceError):
        return {}
    return out


def _stamp(when: datetime | None = None) -> str:
    return (when or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(stamp: str) -> datetime | None:
    try:
        return datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def note(base: Path, entry: dict[str, Any]) -> None:
    """Append one line to the project's activity log, keeping it short.

    The first note also writes `.metadata/.gitattributes` so git merges two people's logs by
    keeping both sides' lines (`merge=union`) instead of raising a conflict.
    """
    path = base / LOG
    path.parent.mkdir(parents=True, exist_ok=True)
    attributes = base / ATTRIBUTES
    rule = "activity.log merge=union"
    try:
        current = attributes.read_text(encoding="utf-8") if attributes.is_file() else ""
        if rule not in current:
            attributes.write_text(
                current + ("" if current.endswith("\n") or not current else "\n") + rule + "\n",
                encoding="utf-8",
            )
    except OSError:
        pass
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
    lines = path.read_text(encoding="utf-8").splitlines()
    if len(lines) > 2 * KEEP:
        path.write_text("\n".join(lines[-KEEP:]) + "\n", encoding="utf-8")


def record_changes(
    root: Path | None, before: dict[str, str], script: Path, argv: list[str]
) -> None:
    """One "change" note per shown project whose inputs the script changed. Never raises."""
    if root is None or not before or script.stem in OWN_NOTE:
        return
    try:
        after = digests(root)
        stamp = _stamp()
        for scope, digest in after.items():
            if before.get(scope) in (None, digest):
                continue
            base = workspace.scope_dir(root, scope)
            entry = {
                "at": stamp,
                "who": who(script, argv),
                **person(base),
                "skill": skill(script, argv),
                "verb": verb(script, argv),
                "item": item(argv, scope),
                "mark": "change",
            }
            found = step(script, argv)
            if found:
                entry["step"] = found
            note(base, entry)
    except (OSError, ValueError, workspace.WorkspaceError):
        return


def mark(
    base: Path,
    scope: str,
    kind: str,
    items: list[str],
    skill_name: str = "",
    doing: str = "",
) -> list[dict[str, Any]]:
    """Write a "working" or "done" note for each item (one scope-wide note when none)."""
    if kind not in ("working", "done"):
        raise ValueError(f"unknown mark {kind!r}")
    stamp = _stamp()
    out = []
    for key in items or [None]:
        entry: dict[str, Any] = {
            "at": stamp,
            "who": who(),
            **person(base),
            "verb": "is working on" if kind == "working" else "finished",
            "item": item([key], scope) if key else None,
            "mark": kind,
        }
        if skill_name:
            entry["skill"] = skill_name[:40]
        if doing:
            entry["doing"] = dataformat.clean_text(doing, 80)
        note(base, entry)
        out.append(entry)
    return out


def read(base: Path, limit: int = 40) -> list[dict[str, Any]]:
    """The newest notes of one project, newest first."""
    found: list[dict[str, Any]] = []
    path = base / LOG
    if path.is_file():
        # Newest line first, so notes written in the same second keep their order.
        for line in reversed(path.read_text(encoding="utf-8").splitlines()):
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict) and isinstance(entry.get("at"), str):
                found.append(entry)
    found.sort(key=lambda e: e["at"], reverse=True)
    return found[:limit]


def open_items(base: Path) -> dict[tuple[str, str], list[str]]:
    """The items each agent (name, person) noted as working on and did not finish, newest first."""
    me = person(base)["user"]
    done: set[tuple[str, str, str]] = set()
    held: dict[tuple[str, str], list[str]] = {}
    for entry in read(base, KEEP):
        who = (str(entry.get("who")), str(entry.get("user") or me))
        for item in _ITEM.finditer(str(entry.get("item") or "")):
            key = (*who, item.group(2))
            if entry.get("mark") == "done":
                done.add(key)
            elif (
                entry.get("mark") == "working"
                and key not in done
                and item.group(2) not in held.setdefault(who, [])
            ):
                held[who].append(item.group(2))
    return held


def in_hand(base: Path) -> list[str]:
    """The items this agent said it works on and has not finished."""
    return open_items(base).get((who(), person(base)["user"]), [])


def agents(notes: list[dict[str, Any]], now: datetime | None = None) -> list[dict[str, Any]]:
    """Per agent seen lately and not finished: what it works on and its last step.

    `notes` are newest first. An agent whose newest note is "done" finished and is left out, as is
    the person ("you") and an agent quiet longer than QUIET_HOURS. `active` is true when its
    newest note is under ACTIVE_MINUTES old. Nothing here blocks anyone.
    """
    now = now or datetime.now(timezone.utc)
    seen: dict[str, list[dict[str, Any]]] = {}
    for entry in notes:
        seen.setdefault(str(entry.get("who") or "agent"), []).append(entry)
    out = []
    for agent_name, mine in seen.items():
        last = mine[0]
        when = parse(last.get("at", ""))
        if agent_name == PERSON or last.get("mark") == "done" or when is None:
            continue
        if now - when > timedelta(hours=QUIET_HOURS):
            continue
        claim = next((e for e in mine if e.get("mark") == "working"), None)
        if claim is not None and any(
            e.get("mark") == "done" and e["at"] >= claim["at"] for e in mine
        ):
            claim = None
        change = next((e for e in mine if e.get("mark", "change") == "change"), None)
        out.append(
            {
                "who": agent_name,
                "item": (claim or last).get("item"),
                "skill": (claim or last).get("skill"),
                "doing": (claim or {}).get("doing"),
                "since": (claim or last)["at"],
                "last": last["at"],
                "lastVerb": (change or last).get("verb") or "updated",
                "lastItem": (change or last).get("item"),
                "active": now - when <= timedelta(minutes=ACTIVE_MINUTES),
            }
        )
    out.sort(key=lambda r: r["last"], reverse=True)
    return out


def _ago(stamp: str, now: datetime) -> str:
    when = parse(stamp)
    if when is None:
        return "some time ago"
    minutes = int((now - when).total_seconds() // 60)
    if minutes < 1:
        return "just now"
    if minutes < 60:
        return f"{minutes} min ago"
    hours = minutes // 60
    return f"{hours} h ago" if hours < 48 else f"{hours // 24} days ago"


def describe(rows: list[dict[str, Any]], me: str, now: datetime | None = None) -> list[str]:
    """One plain line per other agent (from `agents`) for an agent's first look; not `me`."""
    now = now or datetime.now(timezone.utc)
    out = []
    for row in rows:
        if row["who"] == me:
            continue
        on = row.get("item") or "this project"
        doing = f" ({row['doing']})" if row.get("doing") else ""
        last = (
            ""
            if row.get("lastVerb") == "is working on"
            else f"; last: {row['lastVerb']} {row.get('lastItem') or ''}".rstrip()
        )
        if row["active"]:
            out.append(
                f"- {row['who']} is working on {on}{doing}, {_ago(row['last'], now)}{last}. "
                "Leave it alone unless the person says to take it over."
            )
        else:
            out.append(
                f"- {row['who']} went quiet on {on}{doing} {_ago(row['last'], now)}{last}. "
                "Ask the person before you carry it on."
            )
    return out
