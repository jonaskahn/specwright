"""Where the foundation's files land when one repository holds several sub-projects.

A repository is either one app (everything at its root) or a parent with sub-projects: plain
folders (`backend/`, `frontend/`) or git submodules. With sub-projects the parent folder keeps
only what spans all of them:

- `AGENTS.md`, the index: the projects, which file to read for which change, how to change a
  contract between them. No rule of a project is repeated there.
- `docs/`, the big picture: overview, architecture, integration, getting started, deployment,
  glossary and decisions.

Each sub-project gets its own complete set: `AGENTS.md`, `Makefile`, `docs/architecture.md`,
`docs/conventions/` for its own languages and frameworks, and `DESIGN.md` with `docs/design/`
when it draws a user interface. A git submodule is its own repository, so its files stand alone
and are committed there; the parent then commits the new submodule pointer.

One code layout serves both spec shapes: one spec project whose apps live in their own folders
(`shape: split`) and a program of projects (kitlib/program.py). Every file here stands alone:
none names the specification tool, its folder or an item ID.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from kitlib import agentfile

# The shared documents of a parent folder: file, title, what it holds.
SHARED_DOCS: tuple[tuple[str, str, str], ...] = (
    (
        "docs/overview.md",
        "Overview",
        "What the system is, who it is for, the problems it solves and its main flows.",
    ),
    (
        "docs/architecture.md",
        "Architecture",
        "How the projects fit together: the system context, which project owns which data, "
        "how requests and data flow between them, with a diagram.",
    ),
    (
        "docs/integration.md",
        "Integration",
        "The contracts between projects: APIs, messages and events, authentication, shared "
        "data formats and who owns each contract.",
    ),
    (
        "docs/getting-started.md",
        "Getting started",
        "How to clone, set up and run the whole system locally, in order.",
    ),
    (
        "docs/deployment.md",
        "Deployment",
        "The environments, how each project is released, and the order of releases.",
    ),
    (
        "docs/glossary.md",
        "Glossary",
        "The domain terms every project uses, one line each.",
    ),
    (
        "docs/decisions/README.md",
        "Decisions",
        "Decisions that affect more than one project, one file each (ADR-001-<slug>.md): "
        "context, decision, consequences.",
    ),
)
ARCHITECTURE_FILE = "docs/architecture.md"


def submodules(repo: Path | None) -> list[str]:
    """Folders the repository declares as git submodules (`.gitmodules` `path = ...`).

    Reads that one file only; a missing or unreadable file means no submodule."""
    if repo is None:
        return []
    try:
        text = (repo / ".gitmodules").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    found = []
    for match in re.finditer(r"^\s*path\s*=\s*(.+?)\s*$", text, re.M):
        path = match.group(1).strip().strip('"').replace("\\", "/").strip("/")
        if path and ".." not in path.split("/") and ":" not in path and path not in found:
            found.append(path)
    return found


def is_submodule(repo: Path | None, folder: str | None) -> bool:
    return bool(folder) and folder in submodules(repo)


def shared_doc_md(rel: str, project: str) -> str:
    """The skeleton of one shared document of the parent folder."""
    title, hint = next((t, h) for f, t, h in SHARED_DOCS if f == rel)
    lines = [
        f"# {project} — {title.lower()}" if title != "Decisions" else f"# {project} — decisions",
        "",
        hint,
        "This file covers the whole system. Detail that belongs to one project lives in that "
        "project's own `docs/`.",
        "",
    ]
    if rel == "docs/decisions/README.md":
        lines += [
            "## How to add a decision",
            "",
            "1. Copy the template below to `ADR-<next number>-<slug>.md`.",
            "2. Fill Context, Decision and Consequences; name the projects it affects.",
            "3. Link it from the projects' own documents that it changes.",
            "",
            "## Template",
            "",
            "```markdown",
            "# ADR-NNN — <title>",
            "",
            "Status: proposed | accepted | replaced by ADR-NNN",
            "Projects: <the folders it affects>",
            "",
            "## Context",
            "## Decision",
            "## Consequences",
            "```",
            "",
            "## Decisions",
            "",
            "| Decision | Status | Projects |",
            "| --- | --- | --- |",
            "",
        ]
    else:
        lines += ["UNKNOWN — write this from what the projects are for and from their code.", ""]
    return "\n".join(lines)


def architecture_md(
    name: str,
    kind: str,
    structure: list[str] | None = None,
    several: bool = True,
    shared: bool = True,
) -> str:
    """The detailed design of one project: its folders and their imports (`structure`,
    kitlib/structures.py), what the shared architecture leaves to it (`several`), and the place
    for the change map (`shared`: the app will have parts that several features use)."""
    from kitlib import changemap

    sections = [
        ("Purpose", "What this project does in the system and what it does not."),
        ("Modules", "Its main modules or packages and what each one owns."),
    ]
    if not several:
        # AGENTS.md of a project that stands alone already says both.
        sections = []
    sections += [
        ("Data", "The data it owns: entities, storage, migrations."),
    ]
    if kind in ("backend", "data"):
        sections.append(("API", "Its endpoints or messages, errors and versioning rules."))
    if kind in ("frontend", "mobile", "design"):
        sections.append(("Screens and state", "Navigation, state management, data fetching."))
    sections += [
        (
            "Depends on",
            f"Other {'projects and ' if several else ''}services it calls, through which contract.",
        ),
        ("Decisions", "Choices specific to this project, with the reason."),
    ]
    lines = [
        f"# {name} — architecture",
        "",
        "The detailed design of this project."
        + (
            " The system-wide picture is in the parent repository's `docs/architecture.md` "
            "when there is one."
            if several
            else ""
        ),
        "",
        *(structure or []),
        *(changemap.place() if shared else []),
    ]
    for title, hint in sections:
        lines += [f"## {title}", "", f"UNKNOWN — {hint}", ""]
    return "\n".join(lines)


def entry(
    name: str,
    folder: str,
    stack_line: str,
    conventions: list[str],
    design: bool,
    submodule: bool = False,
    needs: list[str] | None = None,
) -> dict[str, Any]:
    """One project of the guide. `folder` is relative to the parent, `.` for the root, empty
    when the project has no folder yet. `needs` names the projects it calls."""
    return {
        "name": name,
        "folder": folder,
        "stack": stack_line or "not chosen yet",
        "conventions": conventions,
        "design": design,
        "submodule": submodule,
        "needs": needs or [],
    }


def _at(folder: str, rel: str) -> str:
    return rel if folder in ("", ".") else f"{folder}/{rel}"


NUMBERS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")


def _count(n: int, word: str) -> str:
    number = NUMBERS[n] if n < len(NUMBERS) else str(n)
    return f"{number} {word}" + ("" if n == 1 else "s")


def relations(entries: list[dict[str, Any]], name: str) -> dict[str, list[dict[str, str]]]:
    """The projects `name` calls (`owners` of the contracts) and the ones that call it
    (`users`), as `kitlib/agentfile.py` `neighbours` reads them."""

    def spot(e: dict[str, Any]) -> dict[str, str]:
        return {"name": KINDS.get(e["name"], e["name"]), "folder": e["folder"]}

    placed = [e for e in entries if e["folder"]]
    needs = next((e["needs"] for e in entries if e["name"] == name), [])
    return {
        "owners": [spot(e) for e in placed if e["name"] in needs],
        "users": [spot(e) for e in placed if name in e["needs"]],
    }


# A project named after what it is; any other name is a proper name and stays as it is.
KINDS = {"Backend": "the backend", "Frontend": "the frontend", "Mobile": "the mobile app"}


def _contract_order(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The projects tied by a contract, each one after the projects it calls."""
    tied = {n for e in entries for n in e["needs"]} | {e["name"] for e in entries if e["needs"]}
    waiting = [e for e in entries if e["name"] in tied]
    names = {e["name"] for e in waiting}
    done: list[dict[str, Any]] = []
    while waiting:
        have = {e["name"] for e in done}
        # A circle of calls has no first project: keep the order of the table.
        ready = next((e for e in waiting if not (set(e["needs"]) & names) - have), waiting[0])
        waiting.remove(ready)
        done.append(ready)
    return done


def _across(entries: list[dict[str, Any]], root_rules: bool) -> list[str]:
    placed = [e for e in entries if e["folder"]]
    order = [
        "the root" if e["folder"] == "." else f"`{e['folder']}/`" for e in _contract_order(placed)
    ]
    lines = [
        "Change only the project the request is about, unless the contract between them changes.",
        (
            "Change a contract in this order: "
            + ", then ".join(["`docs/integration.md`", *order])
            + "."
            if order
            else "Write a contract between two projects in `docs/integration.md` before the code."
        ),
        "Run `make check` in each project you changed.",
        "Make one commit for each project, with the project as the scope."
        + ("" if root_rules else " Leave the scope out for a file of this folder."),
    ]
    subs = [f"`{e['folder']}/`" for e in placed if e.get("submodule")]
    if subs:
        which = agentfile.joined(subs)
        lines += [
            (f"{which} is a git submodule." if len(subs) == 1 else f"{which} are git submodules.")
            + " Commit there first, then commit the new pointer here.",
            "After a pull, run `git submodule update --init --recursive`.",
        ]
    return agentfile.bullets(lines)


def guide_md(
    title: str,
    entries: list[dict[str, Any]],
    root_rules: bool = False,
    makefile: bool = True,
) -> str:
    """The parent folder's AGENTS.md: an index of the projects, no rule of their own.

    It names what to read for which change, how to change a contract and the commands for all.
    `root_rules`: one project's code sits at the root, so its complete rules stand above in
    the same file and only the part about the others is returned. `makefile`: the parent folder
    has a Makefile that runs every project's own."""
    others = [e for e in entries if not (root_rules and e["folder"] == ".")]
    projects = [
        (
            f"`{e['folder']}/`" if e["folder"] else "not set yet",
            f"UNKNOWN — what {KINDS.get(e['name'], e['name'])} does, in one or two sentences",
            e["stack"],
        )
        for e in others
    ]
    placed = [e for e in others if e["folder"]]
    reading = [(f"Code in `{e['folder']}/`", f"`{_at(e['folder'], 'AGENTS.md')}`") for e in placed]
    reading += [
        (
            f"A screen or a component in `{e['folder']}/`",
            f"also `{_at(e['folder'], 'DESIGN.md')}`, and any file it names for that part",
        )
        for e in placed
        if e["design"]
    ]
    reading += [
        ("What one project sends to another", "also `docs/integration.md`"),
        ("How the projects fit together", "also `docs/architecture.md`"),
    ]
    heads = ("Folder", "What it does", "Built with")
    if root_rules:
        parts = [
            "## Other projects in this repository",
            "",
            "The rules above are for the code at the root. Each folder below is its own project, "
            "and its `AGENTS.md` replaces them there.",
            "",
            *agentfile.table(heads, projects),
            "",
            *agentfile.table(("You change", "Read first"), reading),
            "",
            "## Work across projects",
            "",
            *_across(entries, root_rules),
        ]
        return "\n".join(parts) + "\n"
    opening = [
        f"This repository holds {_count(len(entries), 'project')}. Each has its own complete "
        "`AGENTS.md`, and that file rules inside its folder. This one only shows the way."
    ]
    every = "both projects" if len(entries) == 2 else "every project"
    commands = [
        ("`make setup`", f"Sets up {every}"),
        ("`make dev`", f"Starts {every}"),
        ("`make check`", f"Runs the check of {every}"),
    ]
    return agentfile.render(
        title,
        opening,
        [
            ("Projects", agentfile.table(heads, projects)),
            ("Read before you write", agentfile.table(("You change", "Read first"), reading)),
            ("Work across projects", _across(entries, root_rules)),
            ("Commands", agentfile.table(("Command", "Does"), commands) if makefile else []),
        ],
    )
