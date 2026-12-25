"""Why the product's rules are what they are: `foundation/notes.md`, beside the foundation
feature.

A rule fits an app only when something is known about the app. The notes keep that knowledge:
the facts, each rule that was added, changed or left out because of one, and the pages that were
read. They stay in the kit; the product repository gets the rules only. When a fact changes
later, the notes name the rules to look at again.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from kitlib import paths, runapp, stacknames, tables

FILE = paths.FOUNDATION_NOTES
UNSET = "UNKNOWN"
NOT_KNOWN = "not known"
# key, the fact as the table names it, where the answer usually comes from.
FACTS = (
    ("purpose", "What it does, and for whom", "the agreed brief"),
    ("kind", "Kind of software", "the stack, the code"),
    ("cost", "What a mistake costs", "the agreed brief, or the owner"),
    ("data", "Sensitive data", "the agreed brief"),
    ("life", "How long it lives, who keeps it", "the owner"),
    ("versions", "Versions", "the stack, the package files"),
)
KEYS = tuple(key for key, _, _ in FACTS)
# Known from the brief, and only the folders follow from it: no row in the notes, no question.
AREAS = "areas"
# The only facts worth a question: each one changes many rules, and code never shows it.
QUESTIONS = (
    {
        "key": "cost",
        "q": "What is the worst that happens when the app makes a mistake?",
        "options": [
            "someone loses money, or sees another person's data",
            "work is lost or has to be done again",
            "nothing serious: it is an experiment or a small tool",
        ],
        "why": "it decides how strict the rules on checks, money and tests are",
    },
    {
        "key": "life",
        "q": "How long will the app live, and who looks after it?",
        "options": [
            "years, kept by a team",
            "years, kept by one person",
            "weeks: a prototype to learn from",
        ],
        "why": "it decides how many rules there are, and how much structure",
    },
)
DECISIONS = ("added", "changed", "kept", "left out")
KIND_WORDS = {"web": "web app with a user interface", "mobile": "mobile app", "api": "service"}


def kind_of(profile: dict[str, Any] | None, tooling: dict[str, Any]) -> str:
    """What the stack itself says about the kind of software, or nothing."""
    if not (tooling.get("layers") or {}):
        return ""
    kind = runapp.ui_kind(profile, tooling)
    named = [
        n
        for v in ((profile or {}).get("layers") or {}).values()
        for n, _ in stacknames.frameworks(v)
    ]
    # A bare language may be a service, a library or a command-line tool: that is not a fact.
    return KIND_WORDS[kind] if kind != "api" or named else ""


def known(profile: dict[str, Any] | None, tooling: dict[str, Any]) -> dict[str, tuple[str, str]]:
    """The facts already settled: key -> (answer, where it comes from)."""
    out: dict[str, tuple[str, str]] = {}
    if kind := kind_of(profile, tooling):
        out["kind"] = (kind, "the stack")
    if stacknames.versioned(profile, tooling):
        out["versions"] = (stacknames.stack_words(profile, tooling, tools=False), "the stack")
    for key, answer in (tooling.get("facts") or {}).items():
        if key in KEYS and str(answer).strip():
            out[key] = (str(answer).strip(), "the owner")
    return out


def areas(tooling: dict[str, Any]) -> list[str]:
    """The business areas the brief names: `orders, billing, stock`."""
    said = str((tooling.get("facts") or {}).get(AREAS) or "")
    return [part.strip() for part in re.split(r"[,;]|\band\b", said) if part.strip()]


def questions(tooling: dict[str, Any]) -> list[dict[str, Any]]:
    """At most two, and only when neither the brief nor an earlier answer settles them."""
    have = tooling.get("facts") or {}
    return [q for q in QUESTIONS if not have.get(q["key"])]


def skeleton(name: str, profile: dict[str, Any] | None, tooling: dict[str, Any]) -> str:
    facts = known(profile, tooling)
    rows = [[label, *(facts.get(key) or (UNSET, source))] for key, label, source in FACTS]
    return "\n".join(
        [
            f"# Notes for the agent files: {name}",
            "",
            "Kept beside the foundation feature. Never copied into the product repository.",
            "",
            "## Facts",
            "",
            f'An answer, or "{NOT_KNOWN}". Never a guess.',
            "",
            tables.Table(["Fact", "Answer", "From"], rows).render(),
            "## Rules that a fact added, changed or left out",
            "",
            f"Decision: {', '.join(DECISIONS)}. Because: the fact, in a few words.",
            "",
            tables.Table(["Rule", "Decision", "Because"], []).render(),
            "## Pages read",
            "",
            "For: the name of the conventions file. Version: the one the page is about, or `any`.",
            "",
            tables.Table(["Page", "For", "Version", "Read"], []).render(),
        ]
    )


def with_pages(text: str, rows: list[list[str]]) -> str:
    """The notes with these rows under `Pages read`; a row that is there already stays."""
    have = section(text, "Pages read")
    new = [row for row in rows if not have or row not in have.rows]
    if not (have and new):
        return text
    table = tables.Table(["Page", "For", "Version", "Read"], [*have.rows, *new]).render()
    head, found, rest = text.partition("## Pages read")
    before = rest[: rest.index("|")]
    after = re.search(r"\n(?=## )", rest)
    return head + found + before + table.rstrip() + "\n" + (rest[after.start() :] if after else "")


OLD_RULES = ("Old rule", "From", "Now in")


def with_old_rules(text: str, old: list[tuple[str, str]]) -> str:
    """The notes with one row for every rule (rule, file) of a file that is migrated. A row
    that is there already keeps its answer."""
    if not old:
        return text
    have = section(text, "Old rules")
    rows = list(have.rows) if have else []
    done = {(row[0], row[1]) for row in rows}
    rows += [[rule, rel, UNSET] for rule, rel in old if (rule, rel) not in done]
    if have:
        body = re.sub(r"^## Old rules.*?\n(?=^## |\Z)", "", text, flags=re.M | re.S).rstrip()
    else:
        body = text.rstrip()
    return "\n".join(
        [
            body,
            "",
            "## Old rules",
            "",
            "Now in: the file that holds the rule today. A rule with no place goes to the owner: "
            "write what they decided.",
            "",
            tables.Table(list(OLD_RULES), rows).render(),
        ]
    )


def section(text: str, heading: str) -> tables.Table | None:
    """The table under the first `## ` heading that starts with `heading`."""
    found = re.search(rf"^## {re.escape(heading)}.*?\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return tables.parse(found.group(1)).table if found else None


def _empty(cell: str) -> bool:
    return cell.strip() in ("", tables.EMPTY, "-", UNSET)


def counts(path: Path) -> dict[str, int]:
    """How many rules each decision has, for the report."""
    if not path.is_file():
        return {}
    rules = section(path.read_text(encoding="utf-8"), "Rules that")
    said = [(row + ["", ""])[1].strip().lower() for row in (rules.rows if rules else [])]
    found = {d: sum(1 for word in said if word.startswith(d)) for d in DECISIONS}
    return {d: n for d, n in found.items() if n}


def fits(read: str, chosen: str) -> bool:
    """A page about 15 fits 15.2, and one about 15.2 fits 15; `any` always fits."""
    if read.strip().lower() == "any" or not chosen:
        return bool(read.strip())
    a, b = (re.findall(r"\d+", v) for v in (read, chosen))
    return bool(a and b) and all(x == y for x, y in zip(a, b, strict=False))


def findings(path: Path, targets: list[dict[str, str]] | None = None) -> list[str]:
    """What the notes still lack: a fact without an answer, a rule without a reason, a
    conventions file (`targets`, kitlib/convention.py) without a page for its version."""
    if not path.is_file():
        return [f"{FILE} is missing: run foundation.py draft"]
    text = path.read_text(encoding="utf-8")
    out = []
    facts = section(text, "Facts")
    for _, label, _ in FACTS:
        if facts is None or _empty(facts.value(label, "Answer", UNSET)):
            out.append(f'{FILE}: "{label}" has no answer; write it, or "{NOT_KNOWN}"')
    rules = section(text, "Rules that")
    for row in rules.rows if rules else []:
        rule, decision, because = (row + ["", "", ""])[:3]
        if not any(decision.lower().startswith(d) for d in DECISIONS):
            out.append(f'{FILE}: rule "{rule}" needs a decision: {", ".join(DECISIONS)}')
        if _empty(because):
            out.append(f'{FILE}: rule "{rule}" has no reason; name the fact, or drop the rule')
    old = section(text, "Old rules")
    for row in old.rows if old else []:
        if _empty((row + ["", "", ""])[2]):
            out.append(
                f'{FILE}: the old rule "{row[0][:60]}" has no place; name the file that holds it '
                "now, or what the owner decided"
            )
    pages = section(text, "Pages read")
    for target in targets or []:
        if target.get("kind") == "topic":
            continue  # the project's own decisions; there is no version to read about
        slug, chosen = target["slug"], target.get("version") or ""
        rows = [r for r in (pages.rows if pages else []) if r[1].strip() == slug]
        if not rows:
            out.append(f"{FILE}: no page read for {slug}; read the official one for its version")
        elif not any(fits(r[2], chosen) for r in rows):
            out.append(f"{FILE}: no page read for {slug} is about version {chosen}")
    return out
