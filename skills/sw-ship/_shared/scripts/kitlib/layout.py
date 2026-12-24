"""Where the foundation's files land when one repository holds several sub-projects.

A repository is either one app (everything at its root) or a parent with sub-projects: plain
folders (`backend/`, `frontend/`) or git submodules. With sub-projects the parent folder keeps
only what spans all of them:

- `AGENTS.md`, the guide: the projects, the repository structure, the shared conventions, the
  design overview and a link to every sub-project's own `AGENTS.md`. No language rule.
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
        lines += ["UNKNOWN — write this from the confirmed scope and the projects' code.", ""]
    return "\n".join(lines)


def architecture_md(name: str, kind: str) -> str:
    """The detailed design of one sub-project: what the shared architecture leaves to it."""
    sections = [
        ("Purpose", "What this project does in the system and what it does not."),
        ("Modules", "Its main modules or packages and what each one owns."),
        ("Data", "The data it owns: entities, storage, migrations."),
    ]
    if kind in ("backend", "data"):
        sections.append(("API", "Its endpoints or messages, errors and versioning rules."))
    if kind in ("frontend", "mobile", "design"):
        sections.append(("Screens and state", "Navigation, state management, data fetching."))
    sections += [
        ("Depends on", "Other projects and services it calls, through which contract."),
        ("Decisions", "Choices specific to this project, with the reason."),
    ]
    lines = [
        f"# {name} — architecture",
        "",
        "The detailed design of this project. The system-wide picture is in the parent "
        "repository's `docs/architecture.md` when there is one.",
        "",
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
    """One sub-project row of the guide. `folder` is relative to the parent, `.` for the root,
    empty when the project has no folder yet."""
    return {
        "name": name,
        "folder": folder,
        "stack": stack_line or "not fixed yet",
        "conventions": conventions,
        "design": design,
        "submodule": submodule,
        "needs": needs or [],
    }


def _at(folder: str, rel: str) -> str:
    return rel if folder in ("", ".") else f"{folder}/{rel}"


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


def guide_md(
    title: str,
    entries: list[dict[str, Any]],
    commit_rules: list[str] | None = None,
    root_rules: bool = False,
) -> str:
    """The parent folder's AGENTS.md: a guide to the sub-projects, no language rule.

    `root_rules` is true when one project's code sits at the root itself; its own rules then
    sit above this guide in the same file, and this guide says so."""
    named = {e["name"]: e for e in entries}

    def called(name: str) -> str:
        e = named.get(name)
        if not e or not e["folder"]:
            return name
        return f"{name} (`{e['folder']}/`)" if e["folder"] != "." else f"{name} (root)"

    lines = [
        *([] if root_rules else [f"# {title} — guide for coding agents", ""]),
        f"This repository holds {len(entries)} projects. Each one is built, checked and released "
        "on its own and has its own `AGENTS.md`, conventions and documents. This guide says "
        "where everything is; it holds no language or framework rule.",
        "",
        "## Before writing code",
        "",
        "1. Find the project the change belongs to in the table below.",
        "2. Read that project's `AGENTS.md` first. Its rules, conventions, design and commands "
        "apply inside its folder only; nothing here overrides them.",
        "3. Read the shared documents under `docs/` that the change touches, for the big picture.",
        "4. Run the commands from inside that project's folder.",
        "",
        "## Projects",
        "",
        "<!-- projects:start -->",
        "| Project | Folder | Built with | Instructions | Conventions | Design |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for e in entries:
        folder = e["folder"]
        if not folder:
            lines.append(f"| {e['name']} | not set yet | {e['stack']} | — | — | — |")
            continue
        where = "root" if folder in ("", ".") else f"`{folder}/`"
        if e.get("submodule"):
            where += " (git submodule)"
        conv = f"`{_at(folder, 'docs/conventions/')}`" if e["conventions"] else "—"
        design = f"`{_at(folder, 'DESIGN.md')}`" if e["design"] else "—"
        lines.append(
            f"| {e['name']} | {where} | {e['stack']} | `{_at(folder, 'AGENTS.md')}` | "
            f"{conv} | {design} |"
        )
    lines += ["<!-- projects:end -->", "", "## Structure", "", "```text"]
    lines.append("AGENTS.md                 this guide")
    lines.append("docs/                     the big picture, shared by every project")
    for rel, title, _ in SHARED_DOCS:
        lines.append(f"  {rel.removeprefix('docs/'):<24}{title.lower()}")
    for e in entries:
        if not e["folder"] or e["folder"] == ".":
            continue
        lines.append(f"{e['folder'] + '/':<26}{e['name']}: its own AGENTS.md, Makefile, docs/")
    lines += ["```", ""]
    lines += [
        "## Conventions",
        "",
        "Each project keeps the conventions of its own languages and frameworks in its own "
        "`docs/conventions/`; read them before writing code there:",
        "",
    ]
    for e in entries:
        files = ", ".join(f"`{c}`" for c in e["conventions"]) or "none yet"
        lines.append(f"- {e['name']}: {files}")
    lines.append("")
    if commit_rules:
        lines += [
            "Rules that hold in every project and for the files of this folder:",
            "",
            *(f"- {rule}" for rule in commit_rules),
            "",
        ]
    ui = [e for e in entries if e["design"] and e["folder"]]
    if ui:
        lines += ["## Design", ""]
        for e in ui:
            lines.append(
                f"- UI work in {called(e['name'])} reads `{_at(e['folder'], 'DESIGN.md')}` "
                f"first, then `{_at(e['folder'], 'docs/design/')}`."
            )
        lines += [
            "- Each project with a user interface owns its design; a token or component is "
            "never copied from another project's design files.",
            "",
        ]
    links = [
        f"- {called(e['name'])} builds on " + ", ".join(called(n) for n in e["needs"])
        for e in entries
        if e["needs"]
    ]
    lines += [
        "## Working across projects",
        "",
        *(links or ["- No project builds on another yet."]),
        "- A change that needs another project's work waits for it: either until it is built, "
        "or only until its contract (endpoints, messages, fields, errors) is fixed, and then "
        "calls exactly that contract, never the other project's code. Contracts are in "
        "`docs/integration.md`.",
        "- Never edit another project's files from a task of this one. A contract that must "
        "change is agreed first, then changed in the project that owns it.",
        "- Each project has its own gate: run `make check` in every folder you changed; "
        "`make check` here runs them all.",
        "- A file of this folder (this guide, `docs/`, the root Makefile, CI) changes only "
        "for work that spans projects.",
    ]
    subs = [e for e in entries if e.get("submodule")]
    if subs:
        lines += [
            "",
            "## Git submodules",
            "",
            "- "
            + ", ".join(f"`{e['folder']}/`" for e in subs)
            + (" is its own git repository." if len(subs) == 1 else " are their own repositories.")
            + " Commit a change inside the submodule first, then commit the new submodule "
            "pointer here.",
            "- After pulling, run `git submodule update --init --recursive`.",
        ]
    lines.append("")
    return "\n".join(lines)


def scope_note(others: list[str]) -> str:
    """For a project whose code sits at the root: its rules stop at the other projects."""
    listed = ", ".join(f"`{f}/`" for f in others)
    return "\n".join(
        [
            "## Where these rules apply",
            "",
            "The rules in this file apply to the code at the root of this repository. They do "
            f"not apply inside {listed}: each of those folders is its own project with its "
            "own `AGENTS.md`, which replaces these rules there.",
            "",
        ]
    )
