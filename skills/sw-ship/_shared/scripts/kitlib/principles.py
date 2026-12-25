"""Which design principles suit a language or a framework, and the start of the two sections
about them in a conventions file.

The principles are offered, not imposed: the agent keeps the ones this app has a use for
(conventions.md) and writes each with an example in the project's language.
"""

from __future__ import annotations

HEADING = "Design principles"
LINE = "A principle is never a reason to add a layer."

SINGLE = "single responsibility"
OPEN = "open for more, closed for edits"
SUBSTITUTE = "substitution"
SMALL = "small interfaces"
DEPEND = "depend on the promise, not the product"
SIMPLE = ("KISS", "DRY", "YAGNI")
ALL = (SINGLE, OPEN, SUBSTITUTE, SMALL, DEPEND, *SIMPLE)

# Classes and interfaces carry the design: every principle has a place.
CLASSES = {"java", "kotlin", "csharp", "php", "swift", "dart", "ruby"}
# Per language that is not one of these: what fits and what to know when writing it.
LANGUAGES: dict[str, tuple[tuple[str, ...], str]] = {
    "typescript": (ALL, "Functions first: a class only where data and behavior belong together."),
    "python": (ALL, "Functions first: a class only where data and behavior belong together."),
    "javascript": (
        (SINGLE, OPEN, DEPEND, *SIMPLE),
        "Functions first: a class only where data and behavior belong together.",
    ),
    "go": (
        (SINGLE, SMALL, DEPEND, *SIMPLE),
        "An interface is small and stands where it is used. Build from parts.",
    ),
    "rust": (
        (SINGLE, SMALL, DEPEND, *SIMPLE),
        "A trait is small and exists because two types need it. Build from parts.",
    ),
    "c": ((SINGLE, *SIMPLE), ""),
}
# Frameworks that draw a user interface: a component is opened by passing content in.
SCREENS = {
    "angular",
    "astro",
    "expo",
    "flutter",
    "next",
    "nuxt",
    "react",
    "react-native",
    "react-router",
    "remix",
    "svelte",
    "sveltekit",
    "vue",
}


def fitting(name: str, kind: str) -> tuple[str, ...]:
    """The principles worth a rule in the file of this language or framework."""
    if kind == "framework":
        screens = ("content passed in", "small props") if name in SCREENS else ()
        return (SINGLE, *screens, *SIMPLE)
    return ALL if name in CLASSES else LANGUAGES.get(name, ((SINGLE, *SIMPLE), ""))[0]


def sections(name: str, kind: str, unset: str = "UNKNOWN") -> list[str]:
    """`## Clean code` and `## Design principles`, for the agent to fill."""
    note = LANGUAGES.get(name, ((), ""))[1] if kind == "language" else ""
    clean = (
        "names of components and events, one early return per state of a screen, values worked "
        "out and not copied"
        if name in SCREENS
        else "early returns, named numbers, few parameters, no switch by true or false, no "
        "hidden change"
    )
    chosen = "; ".join(fitting(name, kind))
    return [
        "## Clean code",
        "",
        f"{unset} — {clean}.",
        "",
        f"## {HEADING}",
        "",
        " ".join(["Use one when it makes this change simpler.", LINE, note]).strip(),
        "",
        f"{unset} — one rule for each that this app has a use for: {chosen}.",
        "",
    ]


def finding(text: str) -> str:
    """The section stands without the line that keeps it from growing layers."""
    if f"\n## {HEADING}" in f"\n{text}" and LINE not in " ".join(text.split()):
        return f'"{HEADING}" lacks the line "{LINE}"'
    return ""
