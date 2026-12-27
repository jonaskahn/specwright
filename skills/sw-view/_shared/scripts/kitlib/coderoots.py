"""Where a project's code lives: inside the spec repo, beside it, or nowhere.

Code is read-only evidence. A project may own several code roots (an API repo and a web repo
beside the spec folder). They are stored in the project manifest as ``code_roots``: a list of
``{name, path}`` with ``path`` relative to the project folder (``..`` allowed, because code
often sits next to the docs). Without ``code_roots``, the project's own ``code``
folder counts.

``detect`` proposes roots without writing: the repository the workspace is embedded in, and
neighbouring folders that hold build files. Registering them is a separate, confirmed step.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kitlib import fsio, miniyaml, workspace

BUILD_MARKERS = (
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "package.json",
    "pyproject.toml",
    "requirements.txt",
    "go.mod",
    "pubspec.yaml",
    "Cargo.toml",
    "composer.json",
    "Gemfile",
)
MAX_CANDIDATES = 6
GENERIC = {
    "api",
    "web",
    "app",
    "docs",
    "doc",
    "spec",
    "specs",
    "service",
    "server",
    "client",
    "frontend",
    "backend",
    "repo",
    "code",
    "src",
    "main",
    "project",
}
SKIP = {".git", "node_modules", ".specwright", ".venv", "venv", "dist", "build", "target"}


def _probe(path: Path) -> bool:
    """``path.is_file()`` that treats an unreadable path as absent, never fatal."""
    try:
        return path.is_file()
    except OSError:
        return False


def _has_build(folder: Path) -> bool:
    if any(_probe(folder / m) for m in BUILD_MARKERS):
        return True
    try:
        if any(folder.glob("*.csproj")) or any(folder.glob("*.sln")):
            return True
    except OSError:
        return False
    # A monorepo keeps build files one level down (apps/api/pom.xml). A folder we
    # may not read (another user's, a protected temp dir) is skipped, never fatal.
    try:
        children = list(folder.iterdir()) if folder.is_dir() else []
    except OSError:
        return False
    for child in children:
        if child.name in SKIP:
            continue
        try:
            if child.is_dir() and any(_probe(child / m) for m in BUILD_MARKERS):
                return True
        except OSError:
            continue
    return False


def registered(root: Path, scope: str) -> list[dict[str, Any]]:
    """Code roots the manifest names, resolved; missing folders are reported, not dropped."""
    base = workspace.scope_dir(root, scope)
    manifest = workspace.load(base / workspace.FLAT_MANIFEST)
    out = []
    for entry in manifest.get("code_roots") or []:
        if isinstance(entry, dict) and entry.get("path"):
            path = (base / str(entry["path"])).resolve()
            out.append(
                {
                    "name": str(entry.get("name") or path.name),
                    "path": str(entry["path"]),
                    "abs": str(path),
                    "exists": path.is_dir(),
                }
            )
    if not out:
        own = workspace.code_root(root, scope)
        if own:
            out.append({"name": own.name, "path": "", "abs": str(own), "exists": True})
    return out


def detect(root: Path, scope: str) -> list[dict[str, Any]]:
    """Candidate code roots not yet registered: the enclosing repo and build-file neighbours."""
    base = workspace.scope_dir(root, scope).resolve()
    known = {r["abs"] for r in registered(root, scope)}
    found: dict[str, dict[str, Any]] = {}
    repo = workspace.code_repo_root(root)
    if repo and _has_build(repo):
        found[str(repo.resolve())] = {"reason": "the repository this workspace sits in"}
    # Neighbours of the spec folder and of its repository (docs repo beside code repos).
    parents = {base.parent}
    if repo:
        parents.add(repo.resolve().parent)
    for parent in parents:
        try:
            children = sorted(parent.iterdir())
        except OSError:
            continue
        for child in children:
            try:
                usable = (
                    child.is_dir()
                    and child.name not in SKIP
                    and not child.name.startswith(".")
                    and child.resolve() != base
                    and _has_build(child)
                )
            except OSError:
                continue
            if usable:
                found.setdefault(
                    str(child.resolve()), {"reason": "a neighbouring folder with build files"}
                )
    # Rank neighbours by name overlap with the project (shop-docs ↔ shop-api), keep the top few.
    # Only the project's own names count: a parent folder name ("tmp", "home", "work") is
    # shared by unrelated siblings and would turn a scratch folder into a code root.
    names = {
        base.name,
        str(workspace.load(base / workspace.FLAT_MANIFEST).get("name") or ""),
    }
    if repo:
        names.add(repo.name)
    tokens = {w for n in names for w in _tokens(n)}
    out = []
    known_paths = [Path(k) for k in known]
    for abs_path, info in found.items():
        # Already registered, or a sub-folder of a registered root (api/ inside the repo).
        if abs_path in known or any(k in Path(abs_path).parents for k in known_paths):
            continue
        p = Path(abs_path)
        rel = Path(_relpath(p, base))
        score = 100 if "repository" in info["reason"] else len(_tokens(p.name) & tokens)
        # A neighbour with no name relationship to the project (score 0) is a stranger:
        # a sibling in a shared temp folder or a unrelated checkout. Never a code root.
        if score == 0:
            continue
        out.append(
            {"name": p.name, "path": rel.as_posix(), "abs": abs_path, "score": score, **info}
        )
    out.sort(key=lambda d: (-d["score"], d["name"]))
    return out[:MAX_CANDIDATES]


def _tokens(name: str) -> set[str]:
    import re

    return {w for w in re.split(r"[^a-z0-9]+", name.lower()) if len(w) >= 3 and w not in GENERIC}


def _relpath(target: Path, start: Path) -> str:
    import os

    return os.path.relpath(target, start)


def register(root: Path, scope: str, paths: list[str]) -> list[dict[str, Any]]:
    """Add code roots (paths relative to the project folder or absolute) to the manifest."""
    base = workspace.scope_dir(root, scope)
    manifest_path = base / workspace.FLAT_MANIFEST
    manifest = workspace.load(manifest_path)
    entries = [e for e in manifest.get("code_roots") or [] if isinstance(e, dict)]
    have = {(base / str(e.get("path", ""))).resolve() for e in entries}
    for raw in paths:
        p = Path(raw)
        p = (p if p.is_absolute() else base / p).resolve()
        if not p.is_dir():
            raise workspace.WorkspaceError(f"not a folder: {raw}")
        if p in have:
            continue
        entries.append({"name": p.name, "path": Path(_relpath(p, base.resolve())).as_posix()})
        have.add(p)
    manifest["code_roots"] = entries
    fsio.atomic_write(manifest_path, miniyaml.dumps(manifest))
    return registered(root, scope)


def all_roots(root: Path, scope: str) -> list[Path]:
    """Existing registered code roots as paths (empty when the project has no code)."""
    return [Path(r["abs"]) for r in registered(root, scope) if r["exists"]]


# ---- app folders: one repository that holds several apps ----------------------------------

# Folders that only hold apps one level down (apps/web, packages/api, services/orders).
CONTAINERS = {"apps", "packages", "services", "projects", "modules"}
# What a build file says the folder is, from its name only (nothing is read).
KIND_OF_MARKER = {
    "pubspec.yaml": "mobile",
    "package.json": "web",
    "pom.xml": "service",
    "build.gradle": "service",
    "build.gradle.kts": "service",
    "pyproject.toml": "service",
    "requirements.txt": "service",
    "go.mod": "service",
    "Cargo.toml": "service",
    "composer.json": "service",
    "Gemfile": "service",
}
# Common folder names and the project code they suggest.
SCOPE_HINTS = {
    "mobile": "MOB",
    "app": "APP",
    "android": "AND",
    "ios": "IOS",
    "frontend": "WEB",
    "web": "WEB",
    "webapp": "WEB",
    "client": "WEB",
    "admin": "ADM",
    "backend": "API",
    "api": "API",
    "server": "API",
    "service": "SVC",
    "worker": "WRK",
    "infra": "OPS",
}
KIND_BY_NAME = {
    "mobile": "mobile",
    "android": "mobile",
    "ios": "mobile",
    "frontend": "web",
    "web": "web",
    "webapp": "web",
    "client": "web",
    "admin": "web",
    "backend": "service",
    "api": "service",
    "server": "service",
}


def _marker(folder: Path) -> str | None:
    for name in BUILD_MARKERS:
        if _probe(folder / name):
            return name
    try:
        if any(folder.glob("*.csproj")) or any(folder.glob("*.sln")):
            return "*.csproj"
        if any(folder.glob("*.xcodeproj")) or _probe(folder / "Package.swift"):
            return "Package.swift"
    except OSError:
        return None
    return None


def _scope_code(name: str, taken: set[str]) -> str:
    """A 2-5 letter project code for a folder: a known hint, else its first letters."""
    import re

    letters = re.sub(r"[^A-Za-z]", "", name).upper()
    first = SCOPE_HINTS.get(name.lower()) or (letters[:3] if len(letters) >= 2 else "APP")
    code, n = first, 2
    while code in taken:  # two folders that suggest the same code: MOB, MOBB, MOBC ...
        code = (first + chr(ord("A") + n - 1))[:5]
        n += 1
    taken.add(code)
    return code


def apps(folder: Path) -> list[dict[str, Any]]:
    """Separate apps under one folder (platform/mobile, platform/frontend, apps/api ...).

    Looks at folder names, which build files exist and the git submodules `.gitmodules`
    declares; opens no other file. Two or more apps
    suggest a program with one project per app (sw-start asks; one project stays the default).
    """
    found: list[tuple[Path, str]] = []

    def visit(parent: Path, depth: int) -> None:
        try:
            children = sorted(parent.iterdir(), key=lambda p: p.name.lower())
        except OSError:
            return
        for child in children:
            try:
                if not child.is_dir() or child.name in SKIP or child.name.startswith("."):
                    continue
            except OSError:
                continue
            marker = _marker(child)
            if marker:
                found.append((child, marker))
            elif depth == 0 and child.name.lower() in CONTAINERS:
                visit(child, 1)

    from kitlib import layout

    folder = folder.resolve()
    # A git submodule is an app of its own, even before it is cloned or has a build file.
    subs = [rel for rel in layout.submodules(folder) if (folder / rel).is_dir()]
    if (
        _marker(folder)
        and not subs
        and not any((folder / name).is_dir() for name in (*SCOPE_HINTS, *CONTAINERS))
    ):
        return []  # one app at the root: nothing to split
    visit(folder, 0)
    seen = {path.resolve() for path, _ in found}
    for rel in subs:
        path = folder / rel
        if path.resolve() not in seen and not any(path.resolve().is_relative_to(p) for p in seen):
            found.append((path, _marker(path) or ".gitmodules"))
    taken: set[str] = set()
    out = []
    for path, marker in found:
        name = path.name
        kind = KIND_BY_NAME.get(name.lower()) or KIND_OF_MARKER.get(marker, "app")
        out.append(
            {
                "folder": path.relative_to(folder).as_posix(),
                "marker": marker,
                "kind": kind,
                "scope": _scope_code(name, taken),
                "name": name.replace("-", " ").replace("_", " ").title(),
                **({"submodule": True} if path.relative_to(folder).as_posix() in subs else {}),
            }
        )
    return out
