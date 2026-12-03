"""Design documents for a UI codebase: DESIGN.md plus docs/design/{components,screens}/.

DESIGN.md follows the open DESIGN.md format (google-labs-code/design.md, version alpha): YAML
design tokens in front matter, then prose sections in a fixed order. Specwright adds one
section, `## Map`, that lists every component and screen document.

The set is isolated: it names no CSS, JavaScript, framework or class name, every value is
written inline or as a token reference, every image is copied into docs/design/screens/images/,
and no link leaves the set. A reader needs nothing but these files. `check` enforces that.

The foundation story drafts the set from confirmed mockups. A value the mockups do not prove
stays `UNKNOWN` and fails `check` until a person confirms it, so nothing unclear reaches code.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

from kitlib import frontmatter, schema

FORMAT_SOURCE = "google-labs-code/design.md (version alpha)"
DESIGN_FILE = "DESIGN.md"
DOCS = "docs/design"
COMPONENTS = f"{DOCS}/components"
SCREENS = f"{DOCS}/screens"
IMAGES = f"{SCREENS}/images"
UNKNOWN = "UNKNOWN"

# When the screen documents are written: from the mockups inside the foundation story, or by
# each later story's UI tasks once that story is planned in sw-forge.
SCREEN_MODES = ("foundation", "per-story")
MODES = ("none", *SCREEN_MODES)

# Canonical section order of the DESIGN.md format; Specwright's Map comes last.
SECTIONS = (
    "Overview",
    "Colors",
    "Typography",
    "Layout",
    "Elevation & Depth",
    "Shapes",
    "Components",
    "Do's and Don'ts",
)
ALIASES = {
    "Brand & Style": "Overview",
    "Layout & Spacing": "Layout",
    "Elevation": "Elevation & Depth",
}
MAP = "Map"
COMPONENT_SECTIONS = ("Purpose", "Anatomy", "Variants", "States", "Usage", "Do and don't")
SCREEN_SECTIONS = ("Purpose", "Layout", "Components", "States", "Navigation", "Serves")

# Code leaking into a design document. Words, not a parser: a design document has no reason to
# name any of these, so a match is always a finding.
LEAKS = (
    (
        re.compile(r"\.(?:css|scss|sass|less|js|jsx|ts|tsx|vue|svelte|dart|kt|swift)\b", re.I),
        "a code file",
    ),
    (re.compile(r"\bclass(?:Name)?\s*=|\bstyle\s*=|<\s*(?:div|span|button|View|Text)\b"), "markup"),
    (re.compile(r"var\(--|@media\b|@import\b|!important\b"), "CSS"),
    (
        re.compile(
            r"\b(?:bg|text|border|ring|fill|stroke)-[a-z]+-\d{2,3}\b"
            r"|\b(?:p|px|py|pt|pb|pl|pr|m|mx|my|mt|mb|gap|w|h)-\d+(?:\.5)?\b"
            r"|\b(?:text|rounded|shadow)-(?:xs|sm|base|lg|[2-9]?xl|full)\b"
        ),
        "a utility class",
    ),
    (
        re.compile(
            r"\b(?:tailwind|bootstrap|material[- ]ui|mui|chakra|react|vue|angular|svelte|"
            r"flutter|swiftui|jetpack compose|styled-components)\b",
            re.I,
        ),
        "a framework name",
    ),
)
_LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
_IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)")


def ui_layers(profile: dict[str, Any] | None) -> list[str]:
    """Stack layers that draw a user interface."""
    layers = (profile or {}).get("layers") or {}
    return [layer for layer in schema.UI_TASK_LAYERS if layer in layers]


IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg")


def source_images(base: Path) -> list[tuple[str, str, Path]]:
    """Image files that came in as sources (a bulk import, a raw copy), not as assets."""
    from kitlib import paths

    folder = base / paths.SOURCES
    if not folder.is_dir():
        return []
    out = []
    for path in sorted(folder.rglob("*")):
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES:
            name = re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-") or "image"
            out.append((f"src-{name}", "image", path))
    return out


def visual_assets(base: Path) -> list[tuple[str, str, Path]]:
    """(id, kind, file) for every mockup or image the design can be drawn from: captured
    assets first, then images that arrived as sources."""
    from kitlib import task_validation

    out = []
    files = task_validation.asset_files(base)
    for asset, (kind, _refs) in sorted(task_validation.asset_rows(base).items()):
        if kind not in ("mockup", "image", "figma"):
            continue
        rel = files.get(asset, "")
        path = base / rel if rel else None
        if path is not None and path.is_file():
            out.append((asset, kind, path))
    return out + source_images(base)


def has_mockups(base: Path) -> bool:
    """At least one picture of the product exists, as an asset or as a source."""
    return any(k != "figma" for _, k, _ in visual_assets(base))


def offered(profile: dict[str, Any] | None) -> bool:
    """A codebase with a UI layer gets the design question, with or without mockups: the
    design rules (DESIGN.md) are needed either way; only writing every screen now needs
    pictures."""
    return bool(ui_layers(profile))


def applies(profile: dict[str, Any] | None, base: Path) -> bool:
    """Every screen can be written now: a UI layer and at least one mockup."""
    return offered(profile) and has_mockups(base)


def mode_problem(mode: str, profile: dict[str, Any] | None, base: Path) -> str | None:
    """Why this design mode cannot be used here, or None."""
    if mode == "none":
        return None
    if not offered(profile):
        return "DESIGN.md needs a UI layer (frontend, mobile or design) in the stack"
    if mode == "foundation" and not has_mockups(base):
        return (
            "--design foundation writes every screen now and needs at least one mockup or "
            "image (an asset, or an image under inputs/sources/); use --design per-story"
        )
    return None


def undecided(profile: dict[str, Any] | None, tooling: dict[str, Any] | None) -> bool:
    """The stack draws a UI and the foundation answers hold no design decision yet."""
    answers = set(tooling or {}) - {"deferred", "declined"}
    return offered(profile) and bool(answers) and "design" not in (tooling or {})


def design_md(name: str, assets: list[tuple[str, str, Path]], screens: str) -> str:
    """The DESIGN.md skeleton. Every value starts UNKNOWN; the agent fills it from the mockups."""
    pictures = [a for a, k, _ in assets if k != "figma"]
    if not pictures:
        origin = "taken from the confirmed experience rules of the spec; no mockup was captured"
    elif len(pictures) > 8:
        origin = f"taken from the confirmed mockups ({len(pictures)} images)"
    else:
        origin = f"taken from the confirmed mockups ({', '.join(pictures)})"
    screen_rule = (
        "Every screen in the mockups has a file in docs/design/screens/."
        if screens == "foundation"
        else "A story with UI tasks adds or updates its screen files when it is built."
    )
    lines = [
        "---",
        "version: alpha",
        f"name: {name}",
        f"description: Visual language of {name}, {origin}.",
        "colors:",
        f"  primary: {UNKNOWN}",
        f"  on-primary: {UNKNOWN}",
        f"  surface: {UNKNOWN}",
        f"  on-surface: {UNKNOWN}",
        f"  error: {UNKNOWN}",
        "typography:",
        "  body-md:",
        f"    fontFamily: {UNKNOWN}",
        f"    fontSize: {UNKNOWN}",
        f"    fontWeight: {UNKNOWN}",
        f"    lineHeight: {UNKNOWN}",
        "  headline-md:",
        f"    fontFamily: {UNKNOWN}",
        f"    fontSize: {UNKNOWN}",
        f"    fontWeight: {UNKNOWN}",
        f"    lineHeight: {UNKNOWN}",
        "rounded:",
        f"  md: {UNKNOWN}",
        "spacing:",
        f"  md: {UNKNOWN}",
        "components: {}",
        "---",
        "",
        "## Overview",
        "",
        f"{UNKNOWN}: who uses the product and the feeling the interface must give, in two or "
        "three sentences.",
        "",
        "## Colors",
        "",
        f"{UNKNOWN}: what each color is for (primary action, surface, error), not only its value.",
        "",
        "## Typography",
        "",
        f"{UNKNOWN}: which style is used where (body, headline, label).",
        "",
        "## Layout",
        "",
        f"{UNKNOWN}: grid, spacing scale and how screens adapt to narrow widths.",
        "",
        "## Elevation & Depth",
        "",
        f"{UNKNOWN}: how layers are separated (shadow, border or tone), or `None — flat design`.",
        "",
        "## Shapes",
        "",
        f"{UNKNOWN}: corner radius and where each radius is used.",
        "",
        "## Components",
        "",
        "Tokens for each component are in the front matter under `components`; how and when to "
        "use each one is in its file under docs/design/components/.",
        "",
        "## Do's and Don'ts",
        "",
        f"- {UNKNOWN}",
        "",
        "## Map",
        "",
        "This file and docs/design/ are the whole design. They name no CSS, JavaScript, framework "
        "or class, and every image is a copy inside docs/design/screens/images/. " + screen_rule,
        "",
        "| File | What |",
        "|---|---|",
        "",
    ]
    return "\n".join(lines)


def component_md(name: str) -> str:
    title = name.replace("-", " ").title()
    body = [f"# {title}", ""]
    for section in COMPONENT_SECTIONS:
        body += [f"## {section}", "", f"{UNKNOWN}", ""]
    return "\n".join(body)


def screen_md(name: str, image: str | None) -> str:
    title = name.replace("-", " ").title()
    body = [f"# {title}", ""]
    if image:
        body += [f"![{title}](images/{image})", ""]
    for section in SCREEN_SECTIONS:
        body += [f"## {section}", "", f"{UNKNOWN}", ""]
    return "\n".join(body)


def write_skeleton(
    out: Path, name: str, assets: list[tuple[str, str, Path]], screens: str
) -> list[str]:
    """DESIGN.md plus one copied image per mockup; returns paths written, relative to `out`."""
    if screens not in SCREEN_MODES:
        raise ValueError(f"screens must be one of {', '.join(SCREEN_MODES)}")
    written = []
    out.mkdir(parents=True, exist_ok=True)
    target = out / DESIGN_FILE
    if not target.is_file():
        target.write_text(design_md(name, assets, screens), encoding="utf-8")
        written.append(DESIGN_FILE)
    images = out / IMAGES
    for asset, kind, path in assets:
        if kind == "figma":
            continue
        images.mkdir(parents=True, exist_ok=True)
        dest = images / f"{asset.lower()}{path.suffix.lower()}"
        if not dest.is_file():
            shutil.copyfile(path, dest)
            written.append(dest.relative_to(out).as_posix())
    for folder in (COMPONENTS, SCREENS):
        (out / folder).mkdir(parents=True, exist_ok=True)
    return written


# ------------------------------------------------------------------------------------- check


def _docs(root: Path) -> list[Path]:
    files = [root / DESIGN_FILE] if (root / DESIGN_FILE).is_file() else []
    folder = root / DOCS
    if folder.is_dir():
        files += sorted(p for p in folder.rglob("*.md") if p.is_file())
    return files


def _unknown_tokens(value: Any, path: str) -> list[str]:
    if isinstance(value, dict):
        return [hit for k, v in value.items() for hit in _unknown_tokens(v, f"{path}.{k}")]
    return [path.lstrip(".")] if str(value).strip().upper() == UNKNOWN else []


def _headings(text: str, level: int = 2) -> list[str]:
    mark = "#" * level + " "
    out, fenced = [], False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and line.startswith(mark):
            out.append(line[len(mark) :].strip())
    return out


def _section_body(text: str, name: str) -> str:
    match = re.search(rf"^## {re.escape(name)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return match.group(1) if match else ""


def _map_files(text: str) -> list[str]:
    out = []
    for line in _section_body(text, MAP).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[0] not in ("File", "") and not set(cells[0]) <= {"-", ":"}:
            out.append(cells[0].strip("`"))
    return out


def check(root: Path, screens: str = "foundation") -> list[str]:
    """Findings for a design set rooted at `root` (a repo, or the foundation reference folder)."""
    found: list[str] = []
    design = root / DESIGN_FILE
    if not design.is_file():
        return [f"{DESIGN_FILE} is missing"]
    text = design.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    fm = parsed.fm or {}
    if parsed.error or not fm:
        found.append(f"{DESIGN_FILE}: front matter tokens are missing or invalid")
    if not fm.get("name"):
        found.append(f"{DESIGN_FILE}: front matter needs a name")
    if not (fm.get("colors") or {}).get("primary"):
        found.append(f"{DESIGN_FILE}: colors.primary is missing")
    for token in _unknown_tokens({k: fm.get(k) for k in fm}, ""):
        found.append(f"{DESIGN_FILE}: token {token} is UNKNOWN; confirm it with the owner")
    order = [ALIASES.get(h, h) for h in _headings(parsed.body if fm else text)]
    known = [h for h in order if h in SECTIONS]
    if known != sorted(known, key=SECTIONS.index):
        found.append(f"{DESIGN_FILE}: sections are out of the format's order ({', '.join(known)})")
    if len(set(order)) != len(order):
        found.append(f"{DESIGN_FILE}: a section heading appears twice")
    if MAP not in order:
        found.append(f"{DESIGN_FILE}: needs a '## {MAP}' section listing the design files")
    listed = set(_map_files(text))
    present = {p.relative_to(root / DOCS).as_posix() for p in _docs(root) if p != design}
    for rel in sorted(listed - present):
        found.append(f"{DESIGN_FILE}: Map lists {rel}, which does not exist")
    for rel in sorted(present - listed):
        found.append(f"{DESIGN_FILE}: Map does not list {rel}")
    components = [p for p in present if p.startswith("components/")]
    screen_docs = [p for p in present if p.startswith("screens/")]
    if not components:
        found.append(f"{COMPONENTS}/ has no component file")
    if screens == "foundation" and not screen_docs:
        found.append(f"{SCREENS}/ has no screen file; the mockups' screens are written now")
    for path in _docs(root):
        rel = path.relative_to(root).as_posix()
        body = path.read_text(encoding="utf-8")
        if path != design:
            wanted = COMPONENT_SECTIONS if rel.startswith(COMPONENTS) else SCREEN_SECTIONS
            missing = [s for s in wanted if s not in _headings(body)]
            if missing:
                found.append(f"{rel}: missing section(s) {', '.join(missing)}")
            if re.search(rf"\b{UNKNOWN}\b", body):
                found.append(f"{rel}: still says {UNKNOWN}; confirm it with the owner")
        elif re.search(rf"^{UNKNOWN}\b|^- {UNKNOWN}\b", parsed.body, re.M):
            found.append(f"{rel}: a section still says {UNKNOWN}")
        prose = re.sub(r"```.*?```", "", body, flags=re.S)
        for pattern, what in LEAKS:
            hit = pattern.search(prose)
            if hit:
                found.append(f"{rel}: names {what} ({hit.group(0)}); describe the design instead")
        for target in _LINK.findall(body):
            if re.match(r"^[a-z]+:", target, re.I):
                found.append(f"{rel}: links outside the design ({target}); copy what is needed in")
                continue
            dest = (path.parent / target.split("#", 1)[0]).resolve()
            inside = dest == design.resolve() or (root / DOCS).resolve() in dest.parents
            if not inside:
                found.append(f"{rel}: link {target} leaves DESIGN.md and {DOCS}/")
            elif not dest.exists():
                found.append(f"{rel}: link {target} points to a missing file")
        for target in _IMAGE.findall(body):
            local = not re.match(r"^[a-z]+:", target, re.I) and not target.startswith("images/")
            if local and (root / IMAGES).resolve() not in (path.parent / target).resolve().parents:
                found.append(f"{rel}: image {target} must be a copy in {IMAGES}/")
    return found
