"""The coding conventions of the product repository: which files there are, the skeleton of
each, and what a finished one must hold.

One file per language and per framework of the stack, `docs/conventions/<slug>.md`. The coding
agent fills them when it implements the foundation (references/foundation.md). Nothing here
names the specification tool: the files belong to the product.
"""

from __future__ import annotations

import re
from typing import Any

from kitlib import agentfile, codenotes, stacknames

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


def _layers(
    profile: dict[str, Any] | None, tooling: dict[str, Any] | None
) -> list[tuple[str, dict[str, Any], dict[str, Any]]]:
    """Each app of the project: its layer, its tools and what the stack says about it."""
    known = (profile or {}).get("layers") or {}
    entries = ((tooling or {}).get("layers") or {}).items()
    return [(layer, entry, known.get(layer) or entry) for layer, entry in entries]


def groups(entry: dict[str, Any], values: dict[str, Any]) -> dict[str, list[tuple[str, str]]]:
    """The frameworks and libraries of one app, sorted by what they mean for its rules.

    `main`: the framework new code is written with. `named`: others the owner wrote beside it.
    `rivals`: frameworks for the same job, found in the build files. `shapes`: libraries that
    decide how much of the code is written, the ones for data first. The rest is `small`."""
    named = stacknames.frameworks(values)
    more = stacknames.extras(values)
    rivals = [x for x in more if stacknames.role(x[0]) == "framework"]
    chosen = str(entry.get("main") or "").lower()
    main = named[:1]
    if chosen and main and chosen != main[0][0].lower():
        swap = next((x for x in rivals if x[0].lower() == chosen), None)
        if swap:
            rivals = [main[0], *(x for x in rivals if x != swap)]
            main = [swap]
    data = [x for x in more if stacknames.role(x[0]) == "data"]
    shape = [x for x in more if stacknames.role(x[0]) == "shape"]
    return {
        "main": main,
        "named": named[1:],
        "rivals": rivals,
        "shapes": data + shape,
        "small": [x for x in more if stacknames.role(x[0]) == "small"],
    }


def _words(items: list[tuple[str, str]]) -> str:
    return agentfile.joined([f"{stacknames.written(n)} {v}".strip() for n, v in items])


def questions(
    profile: dict[str, Any] | None, tooling: dict[str, Any] | None
) -> list[dict[str, Any]]:
    """Which framework new code uses, and which ones get their own rules. Asked only when the
    build files name more than one and no answer is saved."""
    if (tooling or {}).get("conventions", "docs") == "none":
        return []
    out = []
    several = len(_layers(profile, tooling)) > 1
    for layer, entry, values in _layers(profile, tooling):
        found = groups(entry, values)
        where = f" in {layer}" if several else ""
        flag = f" --layer {layer}" if several else ""
        main, rivals, shapes = found["main"], found["rivals"], found["shapes"]
        if rivals and not entry.get("main"):
            both = [*main, *rivals]
            out.append(
                {
                    "key": f"main_{layer}",
                    "q": f"I found {_words(both)}{where}, for the same job. Which one is for new "
                    "code?",
                    "options": [_words([x]) for x in both],
                    "why": "the others stay as they are and get no new code",
                    "default": 0,
                    "save": [f"set{flag} --main {n}" for n, _ in both],
                }
            )
        if shapes and "rules_for" not in entry:
            base = main or [(str(entry.get("language") or ""), "")]
            data = [x for x in shapes if stacknames.role(x[0]) == "data"]
            picks = [data, [], shapes] if data and data != shapes else [data, shapes, []]
            if not data:
                picks = [[], shapes]
            picks = [p for n, p in enumerate(picks) if p not in picks[:n]]
            out.append(
                {
                    "key": f"rules_for_{layer}",
                    "q": f"I found {_words([*main, *shapes])}{where}. Which ones get their own "
                    "rules?",
                    "options": [
                        _words([(n, "") for n, _ in [*base, *pick]]) + ("" if pick else " only")
                        for pick in picks
                    ],
                    "why": f"{_words([(n, '') for n, _ in data])} is used in every query"
                    if data
                    else "each file is one more to read; its rules pay off when much of the code "
                    "uses it",
                    "default": 0,
                    "save": [
                        f"set{flag} --rules-for {','.join(n for n, _ in pick) or 'none'}"
                        for pick in picks
                    ],
                }
            )
    return out


def targets(profile: dict[str, Any] | None, tooling: dict[str, Any] | None) -> list[dict[str, str]]:
    """One conventions file per language, for the main framework and for each library the owner
    picked, in layer order.

    Each entry: `slug` (the file is docs/conventions/<slug>.md), `name`, `version` (empty when
    not known), `kind` (language or framework), the `language` it is written in and the `tools`
    that check it. Empty when the owner chose `none`.
    """
    if (tooling or {}).get("conventions", "docs") == "none":
        return []
    out: list[dict[str, str]] = []

    def add(name: str, version: str, kind: str, language: str, tools: str) -> None:
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        if slug and all(t["slug"] != slug for t in out):
            out.append(
                {
                    "slug": slug,
                    "name": name,
                    "version": version,
                    "kind": kind,
                    "language": language,
                    "tools": tools,
                }
            )

    for _, entry, values in _layers(profile, tooling):
        lang = str(entry.get("language") or "")
        tools = " ".join(str(entry.get(key) or "") for key in ("format", "lint", "test"))
        if lang:
            # The version of a JavaScript app is the one of Node.js, which its page names.
            add(lang, str(values.get("version") or ""), "language", lang, tools)
        found = groups(entry, values)
        picked = [str(n).lower() for n in entry.get("rules_for") or []]
        for name, version in [
            *found["main"],
            *found["named"],
            *(x for x in found["shapes"] if x[0].lower() in picked),
        ]:
            if name.lower() != lang:
                add(name, version, "framework", lang, tools)
    return out


def old_frameworks(
    profile: dict[str, Any] | None, tooling: dict[str, Any] | None
) -> list[tuple[str, str]]:
    """The frameworks that get no new code, each with the one that replaces it."""
    out = []
    for _, entry, values in _layers(profile, tooling):
        found = groups(entry, values)
        if entry.get("main") and found["main"]:
            new = stacknames.written(found["main"][0][0])
            out += [(stacknames.written(name), new) for name, _ in found["rivals"]]
    return out


def pick(profile: dict[str, Any] | None, entry: dict[str, Any], layer: str, names: str) -> list:
    """The libraries `--rules-for` names, checked against the ones the stack has."""
    values = ((profile or {}).get("layers") or {}).get(layer) or entry
    have = {n.lower(): n for n, _ in groups(entry, values)["shapes"]}
    asked = [n.strip().lower() for n in names.split(",") if n.strip().lower() not in ("", "none")]
    wrong = [n for n in asked if n not in have]
    if wrong:
        raise ValueError(
            f"--rules-for: {', '.join(wrong)} is not in the stack of {layer}; it has "
            + (", ".join(have) or "none")
        )
    return [have[n] for n in asked]


def page(target: dict[str, str]) -> str:
    """The skeleton of one conventions file. The coding agent fills it when it implements the
    foundation: the project's own rules first, then a few trusted pages for the locked
    versions. Each rule is one line with a source tag and a Good/Bad example; nothing here
    names the spec tool."""
    name, kind, lang = target["name"], target["kind"], target["language"]
    seed = [f"- {rule}" for rule in clean_code(lang)] if kind == "language" else []
    if kind == "language":
        sections = [
            ("Naming", "Files, types, functions, tests: only what the linter does not check."),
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
