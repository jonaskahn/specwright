"""Rules about one subject that crosses the code: the API, the database, security, logs.

A topic is offered only when something known about the app asks for it, and written only when
the owner picks it. Its file stands beside the language's, `docs/conventions/<topic>.md`.
"""

from __future__ import annotations

from typing import Any

from kitlib import agentfile, stacknames, structures

# topic -> its name, the change that needs it, the opening line, and its sections.
TOPICS: dict[str, tuple[str, str, str, tuple[tuple[str, str], ...]]] = {
    "api": (
        "API",
        "An endpoint, its answer or its errors",
        "How we design the API of this repository.",
        (
            ("Names", "paths, methods and fields, with one full request and answer"),
            ("Errors", "the one shape of an error, and which status means what"),
            ("Changes", "what may change in place, and what needs a new version"),
            ("Long lists", "how a caller asks for the next part"),
        ),
    ),
    "database": (
        "Database",
        "A table or a migration",
        "How we store data in this repository.",
        (
            ("Tables", "names, keys, and the rules the database itself refuses to break"),
            ("Migrations", "one change at a time, and how code and table change in steps"),
            ("Transactions", "what is saved together or not at all"),
        ),
    ),
    "security": (
        "Security",
        "Sign-in, rights, or personal data",
        "How we protect people and data in this repository.",
        (
            ("Rights", "where the check of who may do what stands, and that every way in has it"),
            ("Data from outside", "what is checked, and where"),
            ("Personal data", "what is kept, who sees it, and what never leaves the server"),
            ("Secrets", "where they come from, and where they never stand"),
        ),
    ),
    "logging": (
        "Logging",
        "A log line, a metric or an alert",
        "What this app writes down about its own work.",
        (
            ("What we log", "one event for each result, with its fields"),
            ("What we never log", "personal data, secrets, whole requests"),
            ("Alerts", "what wakes somebody up, and what only counts"),
        ),
    ),
}
# Frameworks that run at the user's side: the server they call has these topics, not they.
CLIENT_ONLY = {
    "angular",
    "astro",
    "expo",
    "flutter",
    "react",
    "react-native",
    "solid",
    "svelte",
    "vite",
    "vue",
}
NOTHING = ("", "none", "no", "not known")


def asked_for(
    profile: dict[str, Any] | None, tooling: dict[str, Any], layer: str
) -> list[tuple[str, str]]:
    """The topics something known about the app asks for, each with that reason."""
    layers = (profile or {}).get("layers") or {}
    values = layers.get(layer) or (tooling.get("layers") or {}).get(layer) or {}
    facts = tooling.get("facts") or {}
    cost, data, life = (str(facts.get(key) or "") for key in ("cost", "data", "life"))
    others = [k for k in tooling.get("layers") or {} if k != layer]
    framework = next((n for n, _ in stacknames.frameworks(values)), "").lower()
    serves = bool(framework) and framework not in CLIENT_ONLY
    out = []
    if serves and others and layer == "backend":
        out.append(("api", f"{agentfile.joined(others)} calls it"))
    stored = [n for n, _ in stacknames.extras(values) if stacknames.role(n) == "data"]
    kept = "data" in layers and layer in ("backend", next(iter(tooling.get("layers") or {}), ""))
    if stored or kept:
        out.append(("database", "the project owns a database"))
    if serves and (data.strip().lower() not in NOTHING or structures.SERIOUS.search(cost)):
        reason = f"it holds {data.strip()}" if data.strip().lower() not in NOTHING else ""
        out.append(("security", reason or "a mistake costs money or shows somebody's data"))
    if serves and structures.LASTING.search(life):
        out.append(("logging", "it runs for people, for years"))
    return out


def questions(profile: dict[str, Any] | None, tooling: dict[str, Any]) -> list[dict[str, Any]]:
    """Which topics get rules of their own; one question for each app, until it is answered."""
    out = []
    if tooling.get("conventions", "docs") == "none":
        return out
    layers = tooling.get("layers") or {}
    for layer, entry in layers.items():
        found = asked_for(profile, tooling, layer)
        if not found or "topics" in entry:
            continue
        flag = f" --layer {layer}" if len(layers) > 1 else ""
        where = f" of {layer}" if len(layers) > 1 else ""
        names = [key for key, _ in found]
        item = {
            "key": f"topics_{layer}",
            "q": f"Which topics{where} also get rules of their own?",
            "options": [", ".join(names), "none"],
            "why": "; ".join(f"{key}: {why}" for key, why in found),
            "default": 0,
            "save": [f"set{flag} --topics {','.join(names)}", f"set{flag} --topics none"],
        }
        if len(names) > 1:
            item["options"].insert(1, "only some of them")
            item["save"].insert(1, f"set{flag} --topics <names>")
        out.append(item)
    return out


def pick(names: str) -> list[str]:
    """The topics `--topics` names."""
    asked = [n.strip().lower() for n in names.split(",") if n.strip().lower() not in NOTHING]
    wrong = [n for n in asked if n not in TOPICS]
    if wrong:
        raise ValueError(f"--topics: {', '.join(wrong)} is none of {', '.join(TOPICS)}")
    return asked


def page(target: dict[str, str]) -> str:
    """The skeleton of one topic's file; the agent fills it like the others."""
    name, _, opening, sections = TOPICS[target["name"]]
    lines = [f"# {name} conventions", "", f"{opening} The other files of this folder hold too.", ""]
    for title, hint in sections:
        lines += [f"## {title}", "", f"UNKNOWN — {hint}.", ""]
    return "\n".join(lines).rstrip() + "\n"
