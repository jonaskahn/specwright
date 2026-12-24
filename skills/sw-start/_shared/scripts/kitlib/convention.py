"""The coding conventions of the product repository: which files there are, the skeleton of
each, and what a finished one must hold.

One file per language and per framework of the stack, `docs/conventions/<slug>.md`. The coding
agent fills them when it implements the foundation (references/foundation.md). Nothing here
names the specification tool: the files belong to the product.
"""

from __future__ import annotations

import re
from typing import Any

from kitlib import codenotes

DIR = "docs/conventions"
# A conventions file stays short enough to read before every change.
MAX_RULES = 20
MAX_LINES = 120


# Per language: the few rules that differ from the shared rules. Kept short on purpose; a rule a
# formatter or linter already enforces is not repeated here.
CLEAN_CODE: dict[str, list[str]] = {
    "java": [
        "Prefer immutable types (records, final fields); no null returns where Optional fits.",
        "Constructor injection only; no static mutable state.",
        "Throw specific exceptions; never catch Exception to hide a failure.",
    ],
    "kotlin": [
        "Prefer val and immutable collections; avoid !! outside tests.",
        "Model states with sealed types, not flags and nulls.",
        "Keep coroutines structured; never use GlobalScope.",
    ],
    "typescript": [
        "Enable strict mode; no `any`; narrow unknown input at the boundary.",
        "Prefer small pure functions and named exports; no default exports.",
        "Handle every promise; no floating promises.",
    ],
    "javascript": [
        "Use const and let, strict equality, and named exports.",
        "Handle every promise; no floating promises.",
        "Validate input at the boundary; keep functions small and pure where possible.",
    ],
    "python": [
        "Type-annotate public functions; keep modules small with one purpose.",
        "Raise specific exceptions; never use a bare except.",
        "Prefer dataclasses and pure functions; no mutable default arguments.",
    ],
    "go": [
        "Return errors and wrap them with context; no panics for expected failures.",
        "Accept interfaces, return concrete types; keep interfaces small.",
        "Pass context.Context first; no package-level mutable state.",
    ],
    "dart": [
        "Prefer const constructors and immutable models.",
        "Keep widgets small; move logic out of build methods.",
        "Await every Future or mark it unawaited on purpose.",
    ],
    "rust": [
        "Return Result and use `?`; no unwrap or expect outside tests.",
        "Prefer borrowing over cloning; avoid `unsafe`, and give each block a `// SAFETY:` note.",
        "Derive and implement standard traits instead of ad hoc helpers.",
    ],
    "c": [
        "Check every return value and allocation; free what you allocate in one place.",
        "Keep functions short; no global mutable state.",
        "Compile with warnings as errors.",
    ],
    "php": [
        "Declare strict_types in every file and type every parameter and return.",
        "Constructor injection only; no static helpers with state.",
        "Throw specific exceptions; never suppress errors with @.",
    ],
    "ruby": [
        "Keep methods short and objects single-purpose.",
        "Rescue specific errors only; never a bare rescue.",
        "Prefer plain objects and explicit dependencies over metaprogramming.",
    ],
    "swift": [
        "Prefer structs and let; avoid force unwraps outside tests.",
        "Model failure with throws and Result, not optionals alone.",
        "Keep types small; mark classes final unless designed for subclassing.",
    ],
    "csharp": [
        "Enable nullable reference types and treat warnings as errors.",
        "Constructor injection only; async all the way, no .Result or .Wait().",
        "Throw specific exceptions; never swallow them.",
    ],
}


def clean_code(language: str) -> list[str]:
    """The language's own rules; a language without an entry has none beyond the shared ones."""
    return CLEAN_CODE.get(language, [])


def targets(profile: dict[str, Any] | None, tooling: dict[str, Any] | None) -> list[dict[str, str]]:
    """One conventions file per language and per framework of the stack, in layer order.

    Each entry: `slug` (the file is docs/conventions/<slug>.md), `name`, `kind` (language or
    framework), the `language` it is written in and the `tools` that check it. Empty when the
    owner chose `none`.
    """
    if (tooling or {}).get("conventions", "docs") == "none":
        return []
    out: list[dict[str, str]] = []

    def add(name: str, kind: str, language: str, tools: str) -> None:
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        if slug and all(t["slug"] != slug for t in out):
            out.append(
                {"slug": slug, "name": name, "kind": kind, "language": language, "tools": tools}
            )

    for layer, entry in ((tooling or {}).get("layers") or {}).items():
        lang = str(entry.get("language") or "")
        tools = " ".join(str(entry.get(key) or "") for key in ("format", "lint", "test"))
        if lang:
            add(lang, "language", lang, tools)
        values = ((profile or {}).get("layers") or {}).get(layer) or {}
        for framework in re.split(r"\s*[,;+]\s*", str(values.get("framework") or "")):
            if framework and framework.lower() != lang:
                add(framework, "framework", lang, tools)
    return out


def page(target: dict[str, str]) -> str:
    """The skeleton of one conventions file. The coding agent fills it when it implements the
    foundation: the project's own rules first, then a few trusted pages for the locked
    versions. Each rule is one line with a source tag and a Good/Bad example; nothing here
    names the spec tool."""
    from kitlib import foundation

    name, kind, lang = target["name"], target["kind"], target["language"]
    seed = [f"- {rule}" for rule in clean_code(lang)] if kind == "language" else []
    if kind == "language":
        sections = [
            ("Naming", "Files, types, functions, tests: only what the linter does not check."),
            ("Structure", "Where each kind of code lives."),
            ("Errors", "How failure is raised, wrapped and shown."),
            ("Tests", "What a unit test looks like here and what to fake."),
            (
                "Idioms",
                "Keep a rule above only where a source backs it. Add the idioms this project "
                "needs; a principle such as DRY or YAGNI only as a concrete rule.",
            ),
        ]
    else:
        sections = [
            ("How we use it", "Which parts of the framework are used and which are not."),
            ("Structure", "Where routes, components, services, models and configuration live."),
            ("Idioms", "The framework's own way to do state, data and errors."),
            ("Tests", "How framework code is tested here."),
        ]
    lines = [
        f"# {name} conventions",
        "",
        f"How we write {name} in this repository"
        + (f" ({lang})." if kind == "framework" and lang else ".")
        + " A rule that differs from a cited guide says so.",
        "",
        "Tooling: UNKNOWN — the formatter and linter and their config files. What they enforce "
        "is not repeated here.",
        "",
        "Each rule: one imperative line with a source tag, then a Good and a Bad example of at "
        f"most three lines each. At most {MAX_RULES} rules.",
        "",
    ]
    if kind == "language":
        lines += codenotes.section(target)
    else:
        lines += [f"The rules of `{lang}.md` hold here too, the comment rule included.", ""]
    for title, hint in sections:
        body = [f"UNKNOWN — {hint}"]
        if title == "Structure" and kind == "language" and lang in foundation.CATALOG:
            body = [f"- Keep this layout: {foundation.CATALOG[lang]['structure']}."]
        if title == "Idioms" and seed:
            body = [*seed, "", *body]
        lines += [f"## {title}", "", *body, ""]
    lines += [
        "## Sources",
        "",
        "UNKNOWN — number each page and project file the tags cite: `1. <title>, <address or "
        "path>, read <date>`.",
        "",
    ]
    return "\n".join(lines)


def rule_findings(text: str) -> list[str]:
    """Size and rule format of one conventions file. A rule is a top-level `- ` line outside
    Sources; it needs a source tag (`[1]`) or an indented Good/Bad example under it."""
    findings: list[str] = []
    lines = text.splitlines()
    if len(lines) > MAX_LINES:
        findings.append(f"{len(lines)} lines, over {MAX_LINES}; keep the rules that matter")
    rules, bare, section = 0, 0, ""
    for i, line in enumerate(lines):
        if line.startswith("## "):
            section = line[3:].strip()
        if section == "Sources" or not line.startswith("- "):
            continue
        rules += 1
        below = []
        for nxt in lines[i + 1 :]:
            if not nxt.startswith((" ", "\t")):
                break
            below.append(nxt)
        example = any(re.match(r"\s+[-*]\s*(Good|Bad)\b", b) for b in below)
        if not example and not re.search(r"\[\d+\]", line):
            bare += 1
    if rules > MAX_RULES:
        findings.append(f"{rules} rules, over {MAX_RULES}; keep the rules that matter")
    if bare:
        findings.append(f"{bare} rule(s) with neither a source tag nor a Good/Bad example")
    return findings
