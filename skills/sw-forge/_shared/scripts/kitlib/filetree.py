"""Which folders of a repository get their own agent files, settled before a file is written.

One project keeps everything at its root; several projects each get their own set, and the
parent folder gets an index of them (`kitlib/layout.py`). A wrong choice touches every file, so
`look` settles it only from facts: the folders the stack was read from, the ones the owner
named, the package files and git submodules that exist. What those do not settle is a question
for the owner, shown as the files they will get. The answer is saved in `stack.yaml` under
`tooling.tree` with the folders seen at that moment; a new folder asks again.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kitlib import agentfile, coderoots, foundation, structures

# Folders that usually hold code several apps share, not an app.
SHARED_HOMES = ("packages", "libs", "shared")
KIND_WORDS = {"backend": "an API", "frontend": "a web app", "mobile": "a mobile app"}


def _evidence(values: dict[str, Any]) -> str | None:
    """The folder a layer was read from: `backend/pyproject.toml:1` -> `backend`."""
    for line in values.get("evidence") or []:
        path = Path(str(line).rsplit(":", 1)[0])
        return path.parent.as_posix()
    return None


def parts_of(tooling: dict[str, Any] | None) -> dict[str, str]:
    """The owner's answer per folder the stack does not name: `own` or `part`. Kept as
    `folder=answer` lines, because a folder may hold characters a key cannot."""
    lines = ((tooling or {}).get("tree") or {}).get("parts") or []
    return dict(str(line).rsplit("=", 1) for line in lines)


def folders_of(profile: dict[str, Any] | None, tooling: dict[str, Any] | None) -> dict[str, str]:
    """Each code layer's folder, from the owner's answer or from where the stack was read."""
    saved = (tooling or {}).get("folders") or {}
    out = {}
    for layer in foundation.code_layers(profile):
        values = ((profile or {}).get("layers") or {}).get(layer) or {}
        folder = saved.get(layer) or _evidence(values)
        if folder:
            out[layer] = folder
    return {**saved, **out}


def _agent_files(repo: Path, folders: list[str]) -> list[str]:
    return [f for f in [".", *folders] if (repo / f / "AGENTS.md").is_file()]


def look(
    repo: Path | None, profile: dict[str, Any] | None, tooling: dict[str, Any] | None
) -> dict[str, Any]:
    """What the repository is, and what is still open.

    `shape`: the structure the facts give (or the pick, while it is open). `folders`: each
    layer's folder. `seen`: the folders that hold an app or a package. `unnamed`: seen folders
    nothing explains. `code`: the folders each layer's code has today. `why`: one line per
    open point; empty means nothing to ask."""
    tooling = tooling or {}
    layers = foundation.code_layers(profile)
    apps = coderoots.apps(repo) if repo and repo.is_dir() else []
    seen = [a["folder"] for a in apps]
    at_root = bool(repo and coderoots._marker(repo))
    folders = folders_of(profile, tooling)
    answer = tooling.get("tree") or {}
    parts = parts_of(tooling)
    own = {f for f in folders.values() if f != "."}
    why: list[str] = []
    unnamed = [f for f in seen if f not in own and f not in parts]
    if len(layers) == 1 and len(seen) == 1 and not at_root:
        unnamed = []  # one app in the only folder that holds one
    apart = len({folders.get(layer, ".") for layer in layers}) == len(layers) > 1
    placed = all(layer in folders for layer in layers)
    if len(layers) > 1 and placed:
        shape = "split" if apart else "single"
        if not apart and len(set(folders.values())) > 1:
            why.append("two parts of the stack share a folder and another one does not")
    else:
        shape = foundation.suggested_shape(profile)
        if len(layers) > 1:
            named = agentfile.joined([KIND_WORDS[layer] for layer in layers])
            why.append(f"the stack has {named}, and no folder tells how they are kept")
    for folder in unnamed:
        kind = "shared code" if folder.split("/")[0] in SHARED_HOMES else "a package file"
        why.append(f"`{folder}/` holds {kind} and the stack does not name it")
    gets = {".", *(own if shape == "split" else ())}
    stray = [f for f in _agent_files(repo, seen) if f not in gets] if repo else []
    for folder in stray:
        why.append(f"`{folder}/AGENTS.md` exists, and one project has its rules at the root only")
    code = {}
    # A language without tools of its own here still has folders that stay as they are.
    for layer in layers or foundation.named_layers(profile):
        values = ((profile or {}).get("layers") or {}).get(layer) or {}
        at = folders.get(layer) or (".." if len(layers) > 1 else ".")
        if repo and at != "..":
            named = str(values.get("framework") or "").lower()
            code[layer] = structures.found(repo / at, str(values.get("language") or ""), named)
    settled = bool(answer) and not [f for f in seen if f not in (answer.get("seen") or [])]
    if settled:
        shape, why = tooling.get("shape") or shape, []
    return {
        "shape": shape,
        "folders": folders,
        "seen": seen,
        "unnamed": unnamed,
        "stray": stray,
        "code": code,
        "why": why,
        "open": bool(why),
    }


def trees(profile: dict[str, Any] | None, found: dict[str, Any], design: bool) -> dict[str, str]:
    """The files each structure gives, as the owner will see them in the repository."""
    screens = "docs/conventions/, DESIGN.md" if design else "docs/conventions/"
    rows = {
        "split": [
            ("AGENTS.md", "index of the projects"),
            ("docs/", "how the projects fit together"),
        ],
        "single": [("AGENTS.md", "complete rules"), ("docs/conventions/", "rules for the code")],
    }
    for layer in foundation.code_layers(profile):
        folder = found["folders"].get(layer) or layer
        folder = layer if folder == "." else folder
        drawn = screens if layer != "backend" else "docs/conventions/"
        rows["split"].append((f"{folder}/AGENTS.md", f"complete rules, {drawn}"))
    if design:
        rows["single"].append(("DESIGN.md", "the design"))
    wide = max(len(path) for part in rows.values() for path, _ in part) + 3
    return {
        shape: "\n".join(f"{path:<{wide}}{what}" for path, what in part)
        for shape, part in rows.items()
    }


def questions(
    profile: dict[str, Any] | None, found: dict[str, Any], design: bool = False
) -> list[dict[str, Any]]:
    """What to ask before anything is written: the structure, then the folders left over."""
    if not found["open"]:
        return []
    out = []
    layers = foundation.code_layers(profile)
    about_folders = [w for w in found["why"] if any(f"`{f}/`" in w for f in found["unnamed"])]
    if len(layers) > 1 and len(about_folders) < len(found["why"]):
        shown = trees(profile, found, design)
        label = {
            "split": f"separate apps: {len(layers)} projects inside one repository",
            "single": "one app: one project at the root",
        }
        order = [found["shape"], "single" if found["shape"] == "split" else "split"]
        out.append(
            {
                "key": "shape",
                "q": "Which files do you want?",
                "options": [label[shape] for shape in order],
                "trees": [shown[shape] for shape in order],
                "why": "; ".join(w for w in found["why"] if w not in about_folders),
                "default": 0,
                "save": [f"set --shape {shape}" for shape in order],
            }
        )
    if found["unnamed"]:
        listed = ", ".join(f"`{f}/`" for f in found["unnamed"])
        out.append(
            {
                "key": "parts",
                "q": f"Is one of these folders a project of its own? {listed}",
                "options": [
                    "no: each belongs to an app, whose rules hold there",
                    "yes: it gets its own AGENTS.md (name the folder)",
                ],
                "why": "; ".join(about_folders),
                "default": 0,
                "save": ["set --part <folder>=part", "set --part <folder>=own"],
            }
        )
    if not out:
        out.append(
            {
                "key": "shape",
                "q": "An AGENTS.md stands where this structure has none. Keep it there?",
                "options": ["yes: keep the file as it is", "no: carry its rules to the root file"],
                "why": "; ".join(found["why"]),
                "default": 0,
                "save": ["set --shape single", "set --shape single"],
            }
        )
    return out


def refusal(found: dict[str, Any]) -> str | None:
    """Why nothing may be written yet, or None."""
    if not found["open"]:
        return None
    return (
        "the file structure is not clear: "
        + "; ".join(found["why"])
        + ". Ask the first questions of foundation.py questions, save the answer "
        "(set --shape single|split, set --part <folder>=own|part), then draft again"
    )
