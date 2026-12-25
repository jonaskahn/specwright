"""Which framework of an app specwright has no folders for, so its official documentation is read
before folders are suggested. The steps stand in the foundation reference of the skills that draft
one.

`kitlib/structures.py` knows the folders of some frameworks. For any other one a guess would look
like a rule of the framework, so the agent looks them up and says what it found.
"""

from __future__ import annotations

import re
from typing import Any

from kitlib import convention, stacknames, structures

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


def record(
    profile: dict[str, Any] | None, tooling: dict[str, Any], layer: str | None, state: str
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
    return {**(tooling.get("research") or {}), layer: {**about, "state": state}}
