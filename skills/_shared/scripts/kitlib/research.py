"""Which framework of an app specwright has no folders for, so its official documentation is read
before folders are suggested. The steps stand in the foundation reference of the skills that draft
one.

`kitlib/structures.py` knows the folders of some frameworks. For any other one a guess would look
like a rule of the framework, so the agent looks them up and says what it found.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from kitlib import appnotes, convention, stacknames, structures

# Their own documentation leaves the folders to the app, so the structures of kitlib/structures.py
# fit as they are.
LEFT_OPEN = {
    "asp.net",
    "aspnet",
    "dotnet",
    "express",
    "fastapi",
    "fastify",
    "flask",
    "react",
    "react-native",
    "svelte",
    "vite",
    "vue",
}
# What runs the code is no framework.
RUNTIMES = {"bun", "deno", "java", "jvm", "node", "node.js"}
# The first main version the known folders are for; the one before had others.
SINCE = {"next": 13, "nuxt": 4, "react-router": 7}
# `open`: the documentation leaves the folders to the app. `unchecked`: no official page could be
# read.
STATES = ("open", "unchecked")
# `needs`: a tool of the framework looks there. `usual`: its documentation shows it. `ours`: the
# documentation says nothing about it.
MARKS = ("needs", "usual", "ours")


def line(version: str) -> str:
    """The main version: `16.2` is 16. Before 1.0 the second number counts: `0.8.1` is 0.8."""
    parts = re.findall(r"\d+", version.split("-")[0])
    return ".".join(parts[:2] if parts[:1] == ["0"] else parts[:1])


def saved(tooling: dict[str, Any], layer: str, framework: str, version: str) -> dict[str, Any]:
    """What an earlier search found, while it is about this framework and main version."""
    have = (tooling.get("research") or {}).get(layer) or {}
    if have.get("framework") != framework:
        return {}
    return have if line(str(have.get("version") or "")) == line(version) else {}


def asked(profile: dict[str, Any] | None, tooling: dict[str, Any]) -> list[dict[str, str]]:
    """The layers whose folders have to be looked up, and why, whether that is done or not."""
    layers = tooling.get("layers") or {}
    out = []
    for layer, values in ((profile or {}).get("layers") or {}).items():
        if layer not in ("backend", "frontend", "mobile"):
            continue
        entry = layers.get(layer) or {}
        language = str(entry.get("language") or values.get("language") or "").strip().lower()
        if layers and not entry and language in structures.HOMES:
            continue  # one app stands for both parts of the stack
        name, version = next(iter(convention.groups(entry, values)["main"]), ("", ""))
        if name.lower() in {*RUNTIMES, language}:
            name = ""
        shown = stacknames.written(name or language)
        name = name.lower()
        since = SINCE.get(name)
        if name and since and version and float(line(version) or since) < since:
            why = f"the folders specwright knows are for {shown} {since} and newer"
        elif name and name not in structures.OWN and name not in LEFT_OPEN:
            why = f"specwright has no folders for {shown}"
        elif not name and language and language not in structures.HOMES:
            name, version = language, str(values.get("version") or "")
            why = f"specwright has no folders for {shown}"
        else:
            continue
        out.append(
            {
                "layer": layer,
                "framework": name,
                "version": version,
                "shown": f"{shown} {version}".strip(),
                "why": why,
            }
        )
    return out


def needed(profile: dict[str, Any] | None, tooling: dict[str, Any]) -> list[dict[str, str]]:
    """The layers whose folders nobody looked up yet for this framework and main version."""
    return [
        item
        for item in asked(profile, tooling)
        if not saved(tooling, item["layer"], item["framework"], item["version"])
    ]


def framework(
    profile: dict[str, Any] | None, tooling: dict[str, Any], layer: str
) -> structures.Researched | None:
    """The framework of a layer with the folders that were found, when it is one to look up."""
    for item in asked(profile, tooling):
        if item["layer"] == layer:
            have = saved(tooling, layer, item["framework"], item["version"])
            return structures.Researched(
                item["framework"], line(item["version"]), have.get("folders") or []
            )
    return None


def read(path: Path) -> dict[str, Any]:
    """The result of a search from a JSON file: `folders` (path, holds, mark, and which others it
    may import) and `pages` (page, version, read, and the folders it names)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    folders, pages = [], []
    if not isinstance(data, dict) or not data.get("folders"):
        raise ValueError(
            f"{path.name} names no folders; when there are none, save open or unchecked"
        )
    for row in data["folders"]:
        at = str(row.get("path") or "").strip("` ").replace("\\", "/")
        if not at or at.startswith("/") or ".." in at.split("/"):
            raise ValueError(
                f"{path.name}: {at or 'a folder without a path'} is not inside the app"
            )
        holds = " ".join(str(row.get("holds") or "").split()).replace("|", "/")
        if not holds:
            raise ValueError(f"{path.name}: say what {at} holds")
        if row.get("mark") not in MARKS:
            raise ValueError(f"{path.name}: the mark of {at} is one of {', '.join(MARKS)}")
        may = {"may_import": [str(to) for to in row["may_import"]]} if "may_import" in row else {}
        folders.append({"path": at, "holds": holds, "mark": row["mark"], **may})
    named = {row["path"] for row in folders}
    for row in folders:
        if lost := [to for to in row.get("may_import", []) if to not in named]:
            raise ValueError(f"{path.name}: {row['path']} may import {lost[0]}, which is no folder")
    for row in data.get("pages") or []:
        if lost := [f for f in row.get("folders") or [] if f not in named]:
            raise ValueError(f"{path.name}: a page names {lost[0]}, which is no folder of the list")
        if not re.match(r"https?://", str(row.get("page") or "")):
            raise ValueError(f"{path.name}: every page needs its address")
        pages.append(
            {
                "page": str(row["page"]).strip(),
                "version": str(row.get("version") or "").strip(),
                "read": str(row.get("read") or "").strip(),
                "folders": list(row.get("folders") or []),
            }
        )
    return {"folders": folders, "pages": pages}


def findings(profile: dict[str, Any] | None, tooling: dict[str, Any]) -> list[str]:
    """Folders a framework is said to need or to show while no page about the chosen version
    says so."""
    out = []
    for item in asked(profile, tooling):
        have = saved(tooling, item["layer"], item["framework"], item["version"])
        pages = have.get("pages") or []
        for row in have.get("folders") or []:
            if row["mark"] == "ours":
                continue
            about = [p for p in pages if row["path"] in p["folders"]]
            if not about:
                out.append(f"no official page of {item['shown']} supports {row['path']}")
            elif not any(appnotes.fits(p["version"], item["version"]) for p in about):
                out.append(f"the page that supports {row['path']} is not about {item['shown']}")
    return out


def pages(tooling: dict[str, Any]) -> list[list[str]]:
    """The rows for `Pages read` in the notes: page, what it is for, version, day."""
    return [
        [p["page"], "folders: " + ", ".join(p["folders"]), p["version"], p["read"]]
        for have in (tooling.get("research") or {}).values()
        for p in have.get("pages") or []
    ]


def record(
    profile: dict[str, Any] | None,
    tooling: dict[str, Any],
    layer: str | None,
    state: str,
    found: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The saved results with the one of `layer` added."""
    items = {item["layer"]: item for item in asked(profile, tooling)}
    if not items:
        raise ValueError("specwright knows the folders of this stack; there is nothing to look up")
    if not layer and len(items) == 1:
        layer = next(iter(items))
    if layer not in items:
        raise ValueError(f"--folders needs --layer, one of: {', '.join(items)}")
    about = {key: items[layer][key] for key in ("framework", "version")}
    return {**(tooling.get("research") or {}), layer: {**about, "state": state, **(found or {})}}
