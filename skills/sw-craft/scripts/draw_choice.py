"""Which style a drawing gets, and which styles suit a project.

The order is: the drawing's own `style`, then `diagrams.style` in project.yaml, then Field. The
recommendation reads the project's own text and says which words it found; it only advises.
"""

from __future__ import annotations

import contextlib
import re
from dataclasses import dataclass
from pathlib import Path

import draw_look
from draw_look_boxes import ink_problem

from kitlib import design, frontmatter, illustration, paths, workspace

# style -> (how it looks, whom it suits). The words are shown to the person who chooses.
FITS = {
    "field": (
        "white pieces on flat areas of the owner's colour",
        "any project that wants a calm picture",
    ),
    "ticket": (
        "tickets with a coloured stub that names the owner",
        "business apps where several roles hand work over",
    ),
    "manifest": (
        "strict document boxes in fixed-width type, with ID and owner in a footer",
        "money, health and any work that gets audited",
    ),
    "draft": (
        "thin technical drawing with dimension lines",
        "APIs, platforms and infrastructure",
    ),
    "ink": (
        "one colour, the project's own if it has one, in different strengths",
        "teams with one clear brand colour",
    ),
    "sketch": (
        "pen lines with a marker stroke behind each name",
        "early ideas that will still change",
    ),
    "overprint": (
        "bold print colours with a slight shift, like a poster",
        "open-source and creative projects",
    ),
    "rail": (
        "thick coloured lines with stops, like a transport map",
        "bookings, deliveries and other long journeys",
    ),
    "bento": (
        "one board of coloured tiles, with small pictures of the numbers",
        "products built on plans, limits and numbers",
    ),
    "objects": (
        "a small drawn object for each step",
        "consumer apps and readers who are not technical",
    ),
}
# Words that point to a style. A word counts once per document and at most three times.
WORDS = {
    "manifest": """audit auditor compliance ledger invoice payroll tax accounting reconciliation
        settlement refund payment insurance claim reimbursement patient hospital clinic medical
        prescription diagnosis regulator retention contract loan bank finance""",
    "draft": """api endpoint webhook sdk cli queue broker cluster kubernetes container deployment
        infrastructure platform service gateway latency throughput database replica pipeline
        cache schema protocol telemetry server""",
    "rail": """booking reservation delivery shipment courier parcel tracking itinerary trip journey
        route passenger driver flight train appointment onboarding dispatch warehouse pickup""",
    "bento": """quota limit tier plan usage percent threshold allowance credit points score budget
        balance subscription metric rate cap""",
    "objects": """family kids child parent shopper recipe game pet home photo hobby guest traveller
        reader student neighbour friend phone app""",
    "sketch": """prototype experiment spike pilot mvp hypothesis assumption brainstorm draft idea
        exploration unknown""",
    "overprint": """open-source opensource contributor maintainer plugin theme community music art
        artist festival magazine gallery portfolio creative studio poster""",
}
FALLBACK = ("ticket", "field", "manifest")
STRONG = 4  # a score under this is a guess, and the output says so


@dataclass
class Pick:
    style: str
    score: int
    reason: str


def project_of(path: Path) -> Path | None:
    """The project folder a drawing lies in: the nearest one above it with a project.yaml."""
    for folder in Path(path).resolve().parents:
        if (folder / workspace.FLAT_MANIFEST).is_file():
            return folder
    return None


def saved(base: Path | None) -> dict:
    """The project's saved choice, checked: {} when nobody has chosen."""
    if base is None:
        return {}
    found = workspace.diagrams_of(base)
    if "style" in found and found["style"] not in draw_look.STYLES:
        raise ValueError(
            f"{base / workspace.FLAT_MANIFEST}: diagrams.style must be one of "
            f"{', '.join(draw_look.STYLES)}"
        )
    if "ink" in found:
        problem = ink_problem(found["ink"])
        if problem:
            raise ValueError(f"{base / workspace.FLAT_MANIFEST}: diagrams.{problem}")
    return found


def resolve(spec: dict, base: Path | None, style: str | None = None) -> dict:
    """The spec with its style filled in; what the drawing says for itself always wins."""
    if not isinstance(spec, dict):
        return spec
    found = saved(base)
    out = dict(spec)
    if style:
        out["style"] = style
    elif "style" not in out and "style" in found:
        out["style"] = found["style"]
    if out.get("style") == "ink" and "ink" not in out and "ink" in found:
        out["ink"] = found["ink"]
    return out


# ---- recommendation ------------------------------------------------------------------------


def brand_colour(base: Path) -> str | None:
    """The primary colour of the project's DESIGN.md, when words can be read in it."""
    root = workspace.find_root(base)
    folders = [base, base.parent]
    if root is not None:
        with contextlib.suppress(workspace.WorkspaceError, OSError):
            folders.insert(0, workspace.code_root(root, workspace.resolve(root, cwd=base)))
    for folder in folders:
        target = folder / design.DESIGN_FILE if folder else None
        if target is None or not target.is_file():
            continue
        fm = frontmatter.parse(target.read_text(encoding="utf-8")).fm or {}
        colours = fm.get("colors")
        colour = colours.get("primary") if isinstance(colours, dict) else None
        if isinstance(colour, str) and ink_problem(colour) is None:
            return colour.lower()
    return None


def _texts(base: Path) -> list[str]:
    """What the project says about itself: its name and goals, its briefs and its features."""
    manifest = workspace.load(base / workspace.FLAT_MANIFEST)
    own = [str(manifest.get("name") or "")]
    for key in ("groups", "milestones"):
        own += [str(row.get("goal") or "") for row in manifest.get(key) or [] if _is_map(row)]
    out = [" ".join(own)]
    files = sorted((base / paths.IDEAS).glob("IDEA-*.md")) + paths.feature_docs(base)
    for path in files:
        body = frontmatter.parse(path.read_text(encoding="utf-8")).body
        # Headings and comments come from a template, so they say nothing about the project.
        body = re.sub(r"<!--.*?-->", " ", body, flags=re.S)
        out.append("\n".join(ln for ln in body.split("\n") if not ln.lstrip().startswith("#")))
    return out


def _is_map(row) -> bool:
    return isinstance(row, dict)


def _found(words: str, texts: list[str]) -> dict[str, int]:
    """word -> how many documents use it, at most three."""
    counts = {}
    for word in words.split():
        ending = "(?:ies|y)" if word.endswith("y") else "(?:e?s)?"
        stem = word[:-1] if word.endswith("y") else word
        pattern = re.compile(rf"(?<![\w-]){re.escape(stem)}{ending}(?![\w-])", re.I)
        hits = sum(1 for text in texts if pattern.search(text))
        if hits:
            counts[word] = min(hits, 3)
    return counts


def _listed(words) -> str:
    words = list(words)
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def recommend(base: Path) -> list[Pick]:
    """The three styles that suit this project best, each with the reason."""
    texts = _texts(base)
    picks = []
    for style, words in WORDS.items():
        found = _found(words, texts)
        if len(found) < 2:
            continue  # one word is chance
        top = sorted(found, key=lambda w: (-found[w], w))[:3]
        picks.append(Pick(style, sum(found.values()), f"the project speaks of {_listed(top)}"))
    roles = illustration.roles("\n".join(texts)) - {"actor", "owner", "user"}
    if len(roles) >= 2:
        named = _listed(sorted(roles)[:3])
        picks.append(Pick("ticket", 2 * len(roles) + 2, f"{len(roles)} roles, such as {named}"))
    colour = brand_colour(base)
    if colour:
        picks.append(Pick("ink", 6, f"DESIGN.md has one main colour, {colour}"))
    order = list(draw_look.STYLES)
    picks.sort(key=lambda p: (-p.score, order.index(p.style)))
    named = {p.style for p in picks}
    for style in FALLBACK:
        if len(picks) < 3 and style not in named:
            picks.append(Pick(style, 0, f"it suits {FITS[style][1]}"))
    return picks[:3]


# ---- pictures ------------------------------------------------------------------------------


def pictures(base: Path) -> list[Path]:
    """The JSON of every drawn picture of the project."""
    return [
        path
        for path in paths.diagram_files(base, "*.json")
        if path.with_suffix(".svg").is_file() and not path.is_symlink()
    ]
