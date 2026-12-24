"""The text of `AGENTS.md`: the rules an agent follows in the product repository.

One section owns one topic, and nothing is said twice: an agent that meets a rule in two
places has to work out whether they differ. Every rule is an order with one meaning. The file
stands alone: no link, no name of the tool that wrote it, no word that only makes sense inside
it (`kitlib/foundation.py` `repo_findings` checks this).

| Section | Owns |
| --- | --- |
| opening lines | what the app is, what a mistake costs, which rule wins |
| Stack | the versions |
| Where things are | the folders |
| Read before you write | which file to open for which change |
| How to make a change | the order of work |
| Work with ... | the contract with another project of the repository |
| Limits | what never to do |
| Stop and ask | when and how to ask |
| Commands, Commits, Replies | what their names say |

The comment rule and every rule about code are in `docs/conventions/`.
"""

from __future__ import annotations

import re
from typing import Any

PRIORITY = "correct and safe, then simple, then short"
WAY_OF_WORK = "## How to make a change"
LADDER = (
    "Change nothing, because the need is already met.",
    "Reuse code from this repository.",
    "Use the platform or the standard library.",
    "Use an installed dependency.",
    "Write the least new code.",
)
COMMIT_TYPES = "feat, fix, refactor, perf, docs, test, chore, build, ci, style, revert"
REPLIES = (
    "Start with the result. Then give the reason, what you did not do or check, and any risk.",
    "Use short words and one idea per sentence. Leave out greetings, recaps and offers of more "
    "help.",
    "Copy commands, paths, numbers and error lines exactly. Show only the changed lines of a file.",
    "Use full sentences for a warning, a question, and steps with a fixed order.",
)


def bullets(items: list[str] | tuple[str, ...]) -> list[str]:
    return [f"- {item}" for item in items]


def table(heads: tuple[str, ...], rows: list[tuple[str, ...]]) -> list[str]:
    return [
        "| " + " | ".join(heads) + " |",
        "|" + " --- |" * len(heads),
        *("| " + " | ".join(row) + " |" for row in rows),
    ]


def joined(items: list[str]) -> str:
    """`a`, `a and b`, `a, b and c`."""
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def opening(one_of_several: bool = False) -> list[str]:
    """What the app is, then which rule wins. The words come from the facts about the app
    (conventions.md), so they are left to fill."""
    lines = [
        "UNKNOWN — two to four short sentences: who uses the app and for what, what a mistake "
        "costs, who keeps it.",
        "",
        f"When two rules conflict, follow this order: {PRIORITY}.",
    ]
    if one_of_several:
        lines += ["", "UNKNOWN — what this project does in the whole, in one or two sentences."]
    return lines


def stack(words: str, versioned: bool) -> list[str]:
    which = "these versions" if versioned else "the versions in the lockfile"
    lead = f"{words}. " if words else ""
    return [f"{lead}Write code for {which}, even when newer ones exist."]


def reading(files: list[tuple[str, str]], design: bool) -> list[tuple[str, str]]:
    """The rows of "Read before you write": the first file is for any code, each further one
    is read as well when its kind of change is made."""
    rows = [
        (change, f"`{path}`" if n == 0 else f"also `{path}`")
        for n, (change, path) in enumerate(files)
    ]
    if design:
        also = "also " if rows else ""
        rows.append(
            ("Anything a person can see", f"{also}`DESIGN.md`, and any file it names for that part")
        )
    return rows


def way_of_work(has_table: bool, e2e: bool) -> list[str]:
    read = (
        "Read the request, the code it touches, and the files from the table above."
        if has_table
        else "Read the request and the code it touches."
    )
    verify = (
        "Run `make check`. Run `make e2e` too when a user or API flow changed. When one fails, "
        "fix the code; never weaken the check."
        if e2e
        else "Run `make check`. When it fails, fix the code; never weaken the check."
    )
    return [
        "Follow the steps in order. A typo or a text fix needs only steps 4 to 6.",
        "",
        f"1. **Understand.** {read}",
        "2. **Define done.** Name the check that proves the result.",
        "   - New behavior: a test that describes it.",
        "   - Bug: a test that fails because of it.",
        "   - Refactor: the tests that pass today.",
        "3. **Choose.** Go down this list and stop at the first one that does the whole job.",
        *(f"   {n}. {step}" for n, step in enumerate(LADDER, 1)),
        "4. **Change.** Find every caller, test and config the change reaches, and update them "
        "together. Fix a bug at its cause, once. Remove only what your change left unused.",
        f"5. **Verify.** {verify}",
        "6. **Report.** Use the format under Replies.",
    ]


def limits(screens: bool, extra: list[str]) -> list[str]:
    kept = ["a check on outside data", "error handling that protects data", "a security measure"]
    if screens:
        kept.append("an accessibility feature")
    return bullets(
        [
            "Build only what was asked. No option, wrapper or setting for later.",
            "Leave unrelated code as it is, and name the problem in your report.",
            f"Never remove {', '.join(kept[:-1])} or {kept[-1]}.",
            *extra,
        ]
    )


def asking(design: bool) -> list[str]:
    return [
        "Ask before you continue when:",
        "",
        *bullets(
            [
                "the request has two meanings that lead to different results",
                "a simpler way gives the same result as the one requested",
                "you need a new dependency or a new major version",
                *(
                    ["the design has no screen, component or token for what you need"]
                    if design
                    else []
                ),
                "the step deletes data or cannot be undone",
            ]
        ),
        "",
        "Ask one question, with the options and your pick. When nobody can answer, do the part "
        "that is clear, leave the rest, and say so in your report.",
    ]


def commands(coverage: Any, types: bool, url: str | None, e2e: bool) -> list[tuple[str, str]]:
    checks = "format check, lint, types and unit tests" if types else "format check, lint and tests"
    rows = [
        ("`make setup`", "Installs the exact dependency versions"),
        ("`make dev`", f"Starts the app at {url}" if url else "Starts the app for development"),
        ("`make fmt`", "Formats the code"),
        ("`make check`", f"Runs {checks}; fails below {coverage}% line coverage"),
    ]
    if e2e:
        rows.append(("`make e2e`", "Runs the end-to-end tests; needs the running app"))
    return rows


def commit_rules(scope: str = "") -> list[str]:
    which = f"The scope is `{scope}`." if scope else "The scope is optional."
    return [
        f"Subject: `<type>(<scope>): <summary>`. {which} Types: {COMMIT_TYPES}.",
        "Write the summary as an order (`add`, not `added`), in 72 characters or less, with "
        "no period at the end.",
        "Add a body only for a reason or a known limit that the diff cannot show. Wrap it at "
        "72 characters.",
        "Always add a body for a breaking change (`!` after the type and a `BREAKING CHANGE:` "
        "footer), a security fix, a data migration or a revert.",
        "Leave out emoji and any mention of a tool or an AI.",
    ]


def neighbours(spot: dict[str, Any]) -> list[tuple[str, list[str]]]:
    """The sections of one project that say how to work with the others.

    `spot`: `parent` (the way back to the parent folder, `../`, or empty when this project
    sits at the root beside the others), `submodule`, and two lists of
    `{"name", "folder"}`: `owners` (projects this one calls) and `users` (projects that call
    this one). A git submodule is its own repository, so nothing in it points outside."""
    inside = not spot.get("submodule")
    parent = str(spot.get("parent") or "")
    contract = f"`{parent}docs/integration.md`" if inside else ""
    out: list[tuple[str, list[str]]] = []
    owners, users = spot.get("owners") or [], spot.get("users") or []

    def names(items: list[dict[str, str]]) -> str:
        return joined([item["name"] for item in items])

    if owners:
        who = names(owners)
        own = "owns the" if len(owners) == 1 else "each own their"
        read = (
            f"Read {contract} before you call it."
            if contract
            else "Ask for the contract when this repository does not hold it."
        )
        out.append(
            (
                f"Work with {who}",
                [
                    f"{who[0].upper()}{who[1:]} {own} contract: endpoints, fields and errors. "
                    + read,
                    "Use only what the contract offers. Never import code or copy files from "
                    "there.",
                    "When the contract does not have what you need, stop and ask for the change "
                    "there. Do not work around it here.",
                ],
            )
        )
    if users:
        who = names(users)
        folders = joined([f"`{parent}{item['folder']}/`" for item in users])
        out.append(
            (
                f"Work with {who}",
                [
                    "This project owns the contract: endpoints, fields and errors. "
                    + (
                        f"Change {contract} first, then the code here, then {folders}."
                        if contract
                        else f"Agree a change with {who} first, then change the code here."
                    ),
                    f"Keep the old field or endpoint until {who} no longer "
                    + ("uses it." if len(users) == 1 else "use it."),
                    *(
                        [f"Leave the files of {folders} alone when the contract stays the same."]
                        if inside
                        else []
                    ),
                ],
            )
        )
    if not out and inside and parent:
        out.append(
            (
                "Work with the other projects",
                [f"Stay in this folder. `{parent}AGENTS.md` names the other projects."],
            )
        )
    if spot.get("submodule"):
        out.append(
            (
                "Its own repository",
                [
                    "This folder is a git submodule. Commit here first, then commit the new "
                    "pointer in the repository that holds it."
                ],
            )
        )
    return out


def render(title: str, opening: list[str], sections: list[tuple[str, list[str]]]) -> str:
    """The file: the title, the opening lines, then each section that has something to say."""
    lines = [f"# {title}", "", *opening, ""]
    for heading, body in sections:
        if body:
            lines += [f"## {heading}", "", *body, ""]
    return "\n".join(lines).rstrip() + "\n"


# ---- words that only make sense in the kit ------------------------------------------------

# Whole phrases an earlier version of this file held. Single words such as "owner" or "lock" are
# not listed: a team may use them in its own rules.
KIT_PHRASES = (
    r"^## Stack \((?:fixed|locked|proposed)[^\n]*",
    r"\(locked sha256[^\n)]*\)?",
    r"\bsha256:[0-9a-f]{6,}",
    r"^Source: https?://\S+",
    r"Principles adapted from[^\n]*",
    r"^# .* — (?:instructions|guide) for coding agents$",
    r"outside the fixed stack",
    r"Every acceptance criterion [^\n]* has a test",
    r"is a question for the owner, never drawn in a task",
    r"^## Definition of done$",
    r"^## Code describes itself$",
)


def kit_phrases(text: str) -> list[str]:
    """What an earlier version left in a product file, as it stands there."""
    found = [m.group(0) for p in KIT_PHRASES for m in re.finditer(p, text, re.M)]
    # The hash inside a heading is part of that heading: name it once.
    return [f for f in found if not any(f != other and f in other for other in found)]


# ---- the same thing said twice ------------------------------------------------------------

PHRASE = 6


def _phrases(text: str) -> list[tuple[str, ...]]:
    """Every run of six words inside one sentence. Code, commands and tables do not count."""
    text = re.sub(r"^```.*?^```", "", text, flags=re.M | re.S)
    text = re.sub(r"^\s*\|.*$", "", text, flags=re.M)
    text = re.sub(r"`[^`\n]*`", " | ", text)
    # A line break inside a paragraph does not end a sentence; a list item or an empty line does.
    text = re.sub(r"\n(?=\s*(?:[-*#]|\d+\.)\s)|\n\s*\n", " | ", text)
    out = []
    for sentence in re.split(r"[.;:!?|]", text):
        words = re.findall(r"\w+(?:['’-]\w+)*", sentence.lower())
        out += [tuple(words[i : i + PHRASE]) for i in range(len(words) - PHRASE + 1)]
    return out


def _spans(phrases: list[tuple[str, ...]]) -> list[str]:
    """Overlapping runs as one quote each, in the order they were found."""
    out: list[list[str]] = []
    last: tuple[str, ...] = ()
    for phrase in phrases:
        if last and phrase[:-1] == last[1:]:
            out[-1].append(phrase[-1])
        else:
            out.append(list(phrase))
        last = phrase
    return [" ".join(words) for words in out]


def repeats(text: str, other: str | None = None) -> list[str]:
    """Phrases of six words or more that stand twice in `text`, or in `text` and `other`."""
    mine = _phrases(text)
    if other is None:
        seen: set[tuple[str, ...]] = set()
        twice = []
        for phrase in mine:
            if phrase in seen and phrase not in twice:
                twice.append(phrase)
            seen.add(phrase)
        return _spans(twice)
    theirs = set(_phrases(other))
    return _spans([p for p in dict.fromkeys(mine) if p in theirs])
