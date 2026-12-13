"""Where a project's foundation lands in a program, and the map of the program's projects.

In a program every project owns its code folder (`mobile/`, `backend/`), and everything its
foundation sets up lands there: `AGENTS.md`, `DESIGN.md`, `docs/conventions/`, `docs/design/`,
the Makefile, CI, hooks. The parent folder holds only one file of its own, the program map
`AGENTS.md`: which projects there are, where each lives, what it is built with, and how they
depend on each other. It holds no language rule; those are each project's.

A one-project workspace has no program: its foundation lands at the repository root, as before.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kitlib import coderoots, deps, paths, stack, workspace

MAP_FILE = "program/AGENTS.md"  # the reference copy, beside a project's foundation feature


class NoCodeFolder(ValueError):
    """A program project whose foundation has nowhere to land."""


def place(root: Path, scope: str) -> dict[str, Any] | None:
    """The folder a project's foundation lands in, relative to the repository; None when the
    workspace is one project (it lands at the repository root)."""
    if workspace.mode_of(root) != "program":
        return None
    repo = workspace.code_repo_root(root)
    folder = workspace.code_root(root, scope)
    if folder is None:
        found = coderoots.all_roots(root, scope)
        folder = found[0] if found else None
    if folder is None or repo is None:
        raise NoCodeFolder(
            f"project {scope} has no code folder, so its AGENTS.md, conventions and gate have "
            "nowhere to land; register it first: sw-craft/scripts/analyze.py roots --add "
            "<folder> --scope " + scope
        )
    rel = folder.resolve().relative_to(repo.resolve()).as_posix()
    if rel in ("", "."):
        raise NoCodeFolder(
            f"project {scope} uses the whole repository as its code folder; in a program each "
            "project needs its own folder (e.g. mobile/, backend/) so its rules stay its own"
        )
    return {
        "folder": rel,
        "parent": "../" * len(rel.split("/")),
        "program": program_name(root),
        "scope": scope,
    }


def program_name(root: Path) -> str:
    repo = workspace.code_repo_root(root) or root.parent
    return repo.name.replace("-", " ").replace("_", " ").title() or "Program"


def projects(root: Path) -> list[dict[str, Any]]:
    """One row per project: name, folder, stack line and what it waits for elsewhere."""
    rows = []
    for scope in workspace.list_scopes(root):
        base = workspace.scope_dir(root, scope)
        manifest = workspace.load(base / workspace.FLAT_MANIFEST)
        try:
            spot = place(root, scope)
        except NoCodeFolder:
            spot = None
        profile = stack.effective(root, scope)
        layers = [
            line
            for layer in ("backend", "frontend", "mobile")
            if (line := stack.layer_line(profile or {}, layer))
        ]
        needs: set[str] = set()
        for feature_doc in paths.feature_documents(base):
            feat = feature_doc.name.split(".")[0]
            needs |= {d.scope for d in deps.of_feature(root, scope, feat) if d.scope != scope}
        rows.append(
            {
                "scope": scope,
                "name": str(manifest.get("name") or scope),
                "folder": spot["folder"] if spot else None,
                "stack": "; ".join(layers) or "not fixed yet",
                "needs": sorted(needs),
            }
        )
    return rows


def map_md(root: Path) -> str:
    """The parent folder's AGENTS.md: a map of the projects, no rules of their own.

    It stands alone like every agent file: no specification tool, folder or item ID is named.
    """
    rows = projects(root)
    folder_of = {r["scope"]: r["folder"] for r in rows}
    lines = [
        f"# {program_name(root)} — map for coding agents",
        "",
        f"This repository holds {len(rows)} projects. Each one is built, checked and released "
        "on its own, with its own instructions. Work inside one project at a time.",
        "",
        "## Before writing code",
        "",
        "1. Find the project the change belongs to in the table below.",
        "2. Read that project's `AGENTS.md` first. Its rules, conventions, design and commands "
        "apply inside its folder only; nothing here overrides them.",
        "3. Run the commands from inside that folder.",
        "",
        "## Projects",
        "",
        "| Project | Folder | Built with | Its instructions |",
        "| --- | --- | --- | --- |",
    ]
    for r in rows:
        where = f"`{r['folder']}/`" if r["folder"] else "not set yet"
        guide = f"`{r['folder']}/AGENTS.md`" if r["folder"] else "—"
        lines.append(f"| {r['name']} | {where} | {r['stack']} | {guide} |")
    name_of = {r["scope"]: r["name"] for r in rows}

    def called(scope: str) -> str:
        folder = folder_of.get(scope)
        return f"{name_of.get(scope, scope)} (`{folder}/`)" if folder else name_of.get(scope, scope)

    links = [
        f"- {called(r['scope'])} builds on " + ", ".join(called(n) for n in r["needs"])
        for r in rows
        if r["needs"]
    ]
    lines += [
        "",
        "## Working across projects",
        "",
        *(links or ["- No project builds on another yet."]),
        "- A change that needs another project's work waits for it: either until it is built, "
        "or only until its contract (endpoints, messages, fields, errors) is fixed, and then "
        "calls exactly that contract, never the other project's code.",
        "- Never edit another project's files from a task of this one. A contract that must "
        "change is agreed first, then changed in the project that owns it.",
        "- Each project has its own gate: run `make check` in every folder you changed.",
        "",
    ]
    return "\n".join(lines)
