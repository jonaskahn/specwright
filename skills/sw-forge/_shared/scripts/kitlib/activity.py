"""What happened lately, for the console's activity list: one JSON line per change.

`live.fresh_after` wraps every script that writes spec files. Before the script runs it takes
the input digest of each project whose data is shown; after, a project whose digest moved gets
one note: who did it (the skill that owns the script, or "you" when the console ran it), a verb
in plain words, and the item the script was pointed at. A script that changed nothing leaves no
note, and a project that never showed data pays nothing.

Notes are metadata only: no answer, reason or other field value. They live in
`.metadata/run/activity.log` (git-ignored), and `data_export.export_activity` reads them.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from kitlib import dataformat, paths, workspace

LOG = f"{paths.RUN}/activity.log"
KEEP = 400  # lines kept per project; older ones are dropped when the log grows past twice this
ACTOR_ENV = "SPECWRIGHT_ACTOR"
PATH_FLAGS = ("--cwd", "--root", "--scope-root", "--manifest")
_ITEM = re.compile(r"(?:\b([A-Z][A-Z0-9]*):)?\b((?:FEAT|TASK|AC|Q|DEC|CR|IDEA|BO)-[A-Za-z0-9-]+)")

# (script, first word) → verb. The first word is the subcommand when the script has one.
VERBS: dict[tuple[str, str], str] = {
    ("record", "q"): "updated question",
    ("record", "dec"): "recorded a decision on",
    ("record", "accept-split"): "accepted the split of",
    ("record", "reserve"): "reserved",
    ("record", "regroup"): "moved to another group",
    ("record", "increment"): "opened a change for",
    ("new_story", ""): "wrote the story of",
    ("compile_story", ""): "wrote the story of",
    ("review", "accept"): "accepted the story of",
    ("review", ""): "reviewed",
    ("debate", ""): "reviewed",
    ("chain", "confirm"): "confirmed the tasks of",
    ("chain", "apply"): "applied",
    ("tasks", ""): "wrote the tasks of",
    ("forge", "plan"): "planned",
    ("forge", "status"): "set the status of",
    ("task_prompts", ""): "wrote the sessions of",
    ("transition", "submit-review"): "submitted for review",
    ("transition", "return-spec"): "returned to spec",
    ("transition", "return-review"): "returned to review",
    ("transition", "reopen-shape"): "reopened the slice of",
    ("transition", "accept-slice"): "accepted the slice of",
    ("transition", "request-publish"): "asked to publish",
    ("discover", "agree"): "agreed the purpose of",
    ("proof", ""): "wrote manual tests for",
    ("embed_diagram", ""): "drew a diagram for",
    ("render_diagram", ""): "drew a diagram for",
    ("cr", ""): "opened a change request on",
    ("publish", ""): "published",
    ("tracker_apply", ""): "published",
    ("status_sync", ""): "synced the tracker status of",
}
# Who writes through a shared script when neither its folder nor `--as` says (source tree).
OWNERS = {"record": "sw-craft", "chain": "sw-craft", "cite": "sw-craft", "foundation": "sw-start"}
# Words of `record.py q …` that say more than "updated".
Q_VERBS = {"new": "asked", "answer": "answered", "stage": "moved", "withdraw": "withdrew"}


def who(script: Path, argv: list[str]) -> str:
    """The console's runs are "you"; else the skill that owns the script (or `--as`)."""
    if os.environ.get(ACTOR_ENV):
        return os.environ[ACTOR_ENV][:40]
    for i, arg in enumerate(argv):
        if arg == "--as" and i + 1 < len(argv):
            return argv[i + 1][:40]
        if arg.startswith("--as="):
            return arg.split("=", 1)[1][:40]
    for part in reversed(script.resolve().parts[:-1]):
        if part.startswith("sw-"):
            return part
    return OWNERS.get(script.stem, "kit")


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


def note(base: Path, entry: dict[str, Any]) -> None:
    """Append one line to the project's activity log, keeping it short."""
    path = base / LOG
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    lines = path.read_text(encoding="utf-8").splitlines()
    if len(lines) > 2 * KEEP:
        path.write_text("\n".join(lines[-KEEP:]) + "\n", encoding="utf-8")


def record_changes(
    root: Path | None, before: dict[str, str], script: Path, argv: list[str]
) -> None:
    """One note per shown project whose inputs the script changed. Never raises."""
    if root is None or not before:
        return
    try:
        after = digests(root)
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        for scope, digest in after.items():
            if before.get(scope) in (None, digest):
                continue
            note(
                workspace.scope_dir(root, scope),
                {
                    "at": stamp,
                    "who": who(script, argv),
                    "verb": verb(script, argv),
                    "item": item(argv, scope),
                },
            )
    except (OSError, ValueError, workspace.WorkspaceError):
        return


def read(base: Path, limit: int = 40) -> list[dict[str, Any]]:
    """The newest notes of one project, newest first."""
    path = base / LOG
    if not path.is_file():
        return []
    out = []
    for line in reversed(path.read_text(encoding="utf-8").splitlines()):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict) and entry.get("at"):
            out.append(entry)
        if len(out) >= limit:
            break
    return out
