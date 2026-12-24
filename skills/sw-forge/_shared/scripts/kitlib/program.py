"""Where a project's foundation lands in a program, and the guide to the program's projects.

In a program every project owns its code folder (`mobile/`, `backend/`), a plain folder or a git
submodule, and everything its foundation sets up lands there: `AGENTS.md`, `DESIGN.md`,
`docs/architecture.md`, `docs/conventions/`, `docs/design/`, the Makefile, CI, hooks. The parent
folder holds the guide `AGENTS.md` (which projects there are, where each lives, what it is built
with, its conventions and design, how they depend on each other) and the shared `docs/` of the
big picture (kitlib/layout.py). It holds no language rule; those are each project's.

A one-project workspace has no program: its foundation lands at the repository root, as before.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kitlib import (
    agentfile,
    coderoots,
    convention,
    deps,
    layout,
    paths,
    stack,
    stacknames,
    workspace,
)

MAP_DIR = "program"  # the parent folder's reference copies, beside a project's foundation
MAP_FILE = f"{MAP_DIR}/AGENTS.md"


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
        "submodule": layout.is_submodule(repo, rel),
    }


def program_name(root: Path) -> str:
    repo = workspace.code_repo_root(root) or root.parent
    return repo.name.replace("-", " ").replace("_", " ").title() or "Program"


def projects(root: Path) -> list[dict[str, Any]]:
    """One row per project: name, folder, stack line and what it waits for elsewhere."""
    from kitlib import foundation

    rows = []
    for scope in workspace.list_scopes(root):
        base = workspace.scope_dir(root, scope)
        manifest = workspace.load(base / workspace.FLAT_MANIFEST)
        try:
            spot = place(root, scope)
        except NoCodeFolder:
            spot = None
        profile = stack.effective(root, scope)
        needs: set[str] = set()
        for feature_doc in paths.feature_documents(base):
            feat = feature_doc.name.split(".")[0]
            needs |= {d.scope for d in deps.of_feature(root, scope, feat) if d.scope != scope}
        tooling = (stack.load(stack.path_for(root, scope)) or {}).get("tooling") or {}
        shown = tooling if tooling.get("layers") else foundation.default_tooling(profile)
        conventions = _conventions(profile, tooling)
        folder = spot["folder"] if spot else None
        rows.append(
            {
                "scope": scope,
                "name": str(manifest.get("name") or scope),
                "folder": folder,
                "stack": stacknames.stack_words(profile, shown, tools=False),
                "needs": sorted(needs),
                "conventions": [f"{folder}/{c}" for c in conventions] if folder else [],
                "design": bool(folder) and tooling.get("design", "none") != "none",
                "submodule": bool(spot and spot.get("submodule")),
            }
        )
    return rows


def _conventions(profile: dict[str, Any] | None, tooling: dict[str, Any]) -> list[str]:
    """The conventions files a project's foundation writes, relative to its folder."""
    from kitlib import foundation

    if tooling.get("declined") or tooling.get("ai_workflow") == "none":
        return []
    shown = tooling if tooling.get("layers") else {**foundation.default_tooling(profile), **tooling}
    return [f"{convention.DIR}/{t['slug']}.md" for t in convention.targets(profile, shown)]


def entries(root: Path) -> list[dict[str, Any]]:
    """The projects as rows of the parent's guide (`layout.entry`)."""
    rows = projects(root)
    name_of = {r["scope"]: r["name"] for r in rows}
    return [
        layout.entry(
            r["name"],
            r["folder"] or "",
            r["stack"],
            r["conventions"],
            r["design"],
            submodule=r["submodule"],
            needs=[name_of.get(n, n) for n in r["needs"]],
        )
        for r in rows
    ]


def map_md(root: Path) -> str:
    """The parent folder's AGENTS.md: a guide to the projects, no rules of their own.

    It stands alone like every agent file: no specification tool, folder or item ID is named.
    """
    return layout.guide_md(program_name(root), entries(root), agentfile.commit_rules())


def shared_docs(root: Path) -> dict[str, str]:
    """The parent folder's shared documents, relative to it: file -> skeleton."""
    name = program_name(root)
    return {rel: layout.shared_doc_md(rel, name) for rel, _, _ in layout.SHARED_DOCS}
