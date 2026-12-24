"""The coding conventions of the product repository: which files there are, the skeleton of
each for the chosen version, and what a finished one must hold.

One file per language and per framework of the stack, `docs/conventions/<slug>.md`. The coding
agent fills them when it implements the foundation (conventions.md). Nothing here
names the specification tool: the files belong to the product.
"""

from __future__ import annotations

import re
from typing import Any

from kitlib import agentfile, codenotes, principles, stacknames, topics

DIR = "docs/conventions"
# A conventions file stays short enough to read before every change. A ceiling, not a goal.
MAX_RULES = 35
MAX_LINES = 260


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
        "Accept interfaces, return concrete types.",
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
    """One conventions file per language, for the main framework, and for each library and topic
    the owner picked, in layer order.

    Each entry: `slug` (the file is docs/conventions/<slug>.md), `name`, `version` (empty when
    not known), `kind` (language, framework or topic), the `language` it is written in
    and the `tools` that check it. Empty when the owner chose `none`.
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
        for topic in entry.get("topics") or []:
            add(str(topic), "", "topic", lang, tools)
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


def change(target: dict[str, str]) -> str:
    """What somebody is changing when this file counts, for the table in AGENTS.md."""
    if target["kind"] == "topic":
        return topics.TOPICS[target["name"]][1]
    return "Any code" if target["kind"] == "language" else stacknames.changed(target["name"])


def versioned(target: dict[str, str]) -> str:
    """`TypeScript 5.9`, `JavaScript for Node.js 22`, or the name alone."""
    name, version = stacknames.written(target["name"]), target.get("version") or ""
    if not version:
        return name
    if target["name"] == "javascript":
        return f"{name} for Node.js {version}"
    return f"{name} {version}"


def page(target: dict[str, str]) -> str:
    """The skeleton of one conventions file, for the version the project uses.

    The coding agent fills it when it implements the foundation (conventions.md): the
    project's own rules first, then what the pages of that version say. The finished file holds
    rules and examples only: no source, no link, no word about how it was made."""
    kind, lang = target["kind"], target["language"]
    if kind == "topic":
        return topics.page(target)
    seed = [f"- {rule}" for rule in clean_code(lang)] if kind == "language" else []
    shown = versioned(target)
    pinned = "" if target.get("version") else ", for the version in the lockfile"
    if kind == "language":
        opening = f"How we write {shown} in this repository{pinned}."
        design_after = "Naming"
        sections = [
            ("Naming", "files, types, functions, tests: only what the linter does not check"),
            ("Errors", "how failure is raised, wrapped and shown"),
            ("Tests", "what a unit test looks like here and what to fake"),
            ("Idioms", "the idioms of this version that this code needs"),
        ]
    else:
        opening = (
            f"How we use {shown} in this repository{pinned} ({stacknames.written(lang)}). The "
            f"rules of `{lang}.md` hold here too, the comment rule included."
        )
        design_after = "Idioms" if stacknames.role(target["name"]) == "framework" else ""
        sections = [
            ("How we use it", "which parts are used and which are not"),
            ("Idioms", "its own way to do state, data and errors in this version"),
            ("Tests", "how code that uses it is tested here"),
        ]
    lines = [
        f"# {stacknames.written(target['name'])} conventions",
        "",
        opening,
        "",
        "Tooling: UNKNOWN — the formatter and the linter, their config files, and what they "
        "already refuse. That is not repeated here.",
        "",
    ]
    if kind == "language":
        lines += codenotes.section(target)
    for title, hint in sections:
        body = [f"UNKNOWN — {hint}."]
        if title == "Idioms" and seed:
            body = [*seed, "", *body]
        lines += [f"## {title}", "", *body, ""]
        # A library has rules for how it is used, not for how the app is built.
        if title == design_after:
            lines += principles.sections(target["name"], kind)
    return "\n".join(lines).rstrip() + "\n"


OUTSIDE = re.compile(r"\bhttps?://(?!localhost|127\.0\.0\.1)[^\s)>`]+")


def rule_findings(text: str) -> list[str]:
    """What is wrong with one conventions file: its size, a rule without both examples, a source
    or an outside link. A rule is a top-level `- ` line."""
    findings: list[str] = []
    lines = text.splitlines()
    if len(lines) > MAX_LINES:
        findings.append(f"{len(lines)} lines, over {MAX_LINES}; keep the rules that matter")
    rules, bare = 0, 0
    for i, line in enumerate(lines):
        if not line.startswith("- "):
            continue
        rules += 1
        below = []
        for nxt in lines[i + 1 :]:
            if nxt.strip() and not nxt.startswith((" ", "\t")):
                break
            below.append(nxt)
        said = "\n".join(below)
        if not all(re.search(rf"^\s+[-*]\s*{word}\b", said, re.M) for word in ("Good", "Bad")):
            bare += 1
    if rules > MAX_RULES:
        findings.append(f"{rules} rules, over {MAX_RULES}; keep the rules that matter")
    if bare:
        findings.append(f"{bare} rule(s) without both a Good and a Bad example")
    if lacking := principles.finding(text):
        findings.append(lacking)
    # An example may show an address in code; a link to a page never belongs here.
    prose = re.sub(r"^\s*```.*?^\s*```", "", text, flags=re.M | re.S)
    prose = re.sub(r"`[^`\n]*`", "", prose)
    if re.search(r"^## Sources\b", text, re.M) or re.search(r"\s\[\d+\]\s*$", prose, re.M):
        findings.append("names its sources; the pages read go in foundation/notes.md")
    links = OUTSIDE.findall(prose)
    if links:
        findings.append(f"links outside the repository ({links[0]}); the page goes in the notes")
    return findings
