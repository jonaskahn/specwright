"""Design documents for a UI codebase: DESIGN.md plus docs/design/{components,screens}/.

DESIGN.md follows the open DESIGN.md format (google-labs-code/design.md, version alpha): YAML
design tokens in front matter, then prose sections in a fixed order. Specwright adds one
section, `## Map`, that lists every component and screen document.

The words are the design. A component file says what the component is for, how it behaves and
how it is styled: plain CSS in a fenced block, written with custom properties named after the
tokens. A screen file lists its components in the order they appear and says how the screen
looks; a mockup picture, when there is one, sits last as a reference and never decides.

The set is isolated: it names no JavaScript, framework or utility class, no CSS outside a
fenced block, every colour is a token, every image is copied into docs/design/screens/images/,
and no link leaves the set. A reader needs nothing but these files. `check` enforces that.

The BA line draws the set in the project design set (paths.design_set_dir) from confirmed
mockups; FEAT-000 only brings it into the repository. A value the mockups do not prove stays
`UNKNOWN` and fails `check` until a person confirms it, so nothing unclear reaches code.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

from kitlib import frontmatter, paths, schema

DESIGN_FILE = "DESIGN.md"
DOCS = "docs/design"
COMPONENTS = f"{DOCS}/components"
SCREENS = f"{DOCS}/screens"
IMAGES = f"{SCREENS}/images"
UNKNOWN = "UNKNOWN"

# When the screen documents are written: from the mockups inside the foundation feature, or by
# each later feature's UI tasks once that feature is planned in sw-forge.
SCREEN_MODES = ("foundation", "per-feature")
MODES = ("none", *SCREEN_MODES)

# Who draws the pictures (`tooling.design_skill`): an installed design skill by name, or `self`,
# the design subagent with the model's own skill. A named skill keeps its own library format,
# so `check` is replaced by `check_external` for it (design-handoff.md).
SELF = "self"
ENGINE = "design-engine"
_SKILL_NAME = re.compile(r"^[a-z0-9][a-z0-9._:-]{0,63}$")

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
COMPONENT_SECTIONS = ("Role", "Anatomy", "Variants", "States", "Behaviour", "Style", "Rules")
SCREEN_SECTIONS = ("Purpose", "Layout", "Components", "Look", "States", "Navigation")
# A screen may end with its mockup. The picture is a reference: the text above it decides.
REFERENCE = "Reference"
# What each section holds; the skeletons print these as the question to answer.
COMPONENT_HINTS = {
    "Role": "what it is for, and where it is used and where it is not.",
    "Anatomy": "its parts in order (icon, label, helper text), which are optional.",
    "Variants": "each variant, when to pick it, and its token entry in DESIGN.md.",
    "States": "default, hover, focus, pressed, disabled, loading, error as they apply, each "
    "with what changes to the eye.",
    "Behaviour": "what happens on click, tap and keyboard; focus order; how it reacts to long "
    "text and narrow widths; any motion with its duration.",
    "Style": "a table of part, property and token, then the plain CSS in a fenced block; "
    "colours, radii and spacing only as custom properties named after the tokens.",
    "Rules": "do and do not; contrast, target size and label for accessibility.",
}
SCREEN_HINTS = {
    "Purpose": "what the user comes here to do, in one or two sentences.",
    "Layout": "the regions top to bottom and how they adapt to narrow widths.",
    "Components": "a numbered list in the order they appear: component (linked), variant, "
    "what it shows, which region it sits in.",
    "Look": "how the screen looks in words: what stands out first, density, alignment, "
    "spacing rhythm, where colour is used.",
    "States": "empty, loading, error and success as they apply, each with what is shown.",
    "Navigation": "where the user comes from and where each action leads.",
}
# How a token is written in CSS: {colors.primary} is var(--color-primary).
CSS_PREFIX = {"colors": "color", "rounded": "rounded", "spacing": "spacing"}
_CSS_FENCE = re.compile(r"```css\n(.*?)```", re.S)
_CSS_VAR = re.compile(r"var\(\s*--([a-z0-9-]+)")
_CSS_COLOR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(?:rgb|rgba|hsl|hsla|oklch)\(")
_ITEM_ID = re.compile(r"\b(?:FEAT|TASK|AC|BR|ASSET|SRC|DEC|Q)-\d+")

# Code leaking into a design document. Words, not a parser: a design document has no reason to
# name any of these, so a match is always a finding.
LEAKS = (
    (
        re.compile(r"\.(?:css|scss|sass|less|js|jsx|ts|tsx|vue|svelte|dart|kt|swift)\b", re.I),
        "a code file",
    ),
    (re.compile(r"\bclass(?:Name)?\s*=|\bstyle\s*=|<\s*(?:div|span|button|View|Text)\b"), "markup"),
    # CSS belongs in a component's fenced css block. A token's custom property may be named
    # in a sentence; a rule or an at-rule may not.
    (re.compile(r"@media\b|@import\b|!important\b|[a-z-]+\s*:\s*[^;{}\n]+;\s*}"), "CSS"),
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
        # The store records the bare file name, inside the assets folder.
        found = [p for p in (base / paths.ASSETS / rel,) if rel and p.is_file()]
        if found:
            out.append((asset, kind, found[0]))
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
            "image (an asset, or an image under inputs/sources/); use --design per-feature"
        )
    return None


def undecided(profile: dict[str, Any] | None, tooling: dict[str, Any] | None) -> bool:
    """The stack draws a UI and the foundation answers hold no design decision yet."""
    answers = set(tooling or {}) - {"deferred", "declined"}
    return offered(profile) and bool(answers) and "design" not in (tooling or {})


def drawer_question(
    profile: dict[str, Any] | None, tooling: dict[str, Any] | None
) -> dict[str, Any] | None:
    """Ask once who draws the screens, or None: no UI layer, no design wanted, or answered.

    The answer also decides who looks at the built screens (kitlib/designreview.py): a named
    skill reviews them before the feature is done, `self` and no answer mean no review."""
    tooling = tooling or {}
    if not offered(profile) or skill_of(tooling) or tooling.get("design") == "none":
        return None
    return {
        "key": "design_skill",
        "q": "Who draws the screens? A design skill you pick also reviews the built screens "
        "before a feature with screens is done.",
        "options": [
            "<the design skill installed here, by its name>",
            f"{ENGINE} (github.com/jonaskahn/{ENGINE}); you install it",
            "self: specwright draws them; no design review of the built screens",
        ],
        "default": 0,
        "why": "whoever drew the screens can say best whether the built ones hold up",
        "note": "look at your own skills first and offer the one found; none found: leave out "
        "the first option. A skill the owner already named is saved, never asked",
        "save": "foundation.py set --design-skill <name>|self",
    }


def skill_problem(name: str) -> str | None:
    """Why `name` cannot be saved as the design skill, or None."""
    if not _SKILL_NAME.match(name or ""):
        return "--design-skill is `self` or a skill name (lower case letters, digits, . _ : -)"
    return None


def skill_of(tooling: dict[str, Any] | None) -> str | None:
    """The design skill that draws the project design set, `self`, or None when not chosen."""
    value = (tooling or {}).get("design_skill")
    return str(value) if value else None


def plain_name(skill: str | None) -> str:
    """The skill's own name, without the plugin it was installed with: a plugin install is
    called `<plugin>:<skill>`, so `design-engine:design-engine` is `design-engine`."""
    return str(skill or "").rsplit(":", 1)[-1]


def same_skill(a: str | None, b: str | None) -> bool:
    """Both name one skill; a name without its plugin matches the full one."""
    if not a or not b:
        return False
    return a == b or (plain_name(a) == plain_name(b) and not (":" in a and ":" in b))


def is_engine(skill: str | None) -> bool:
    """design-engine, in either edition and however it was installed."""
    return plain_name(skill) == ENGINE


def external(tooling: dict[str, Any] | None) -> bool:
    """A named design skill owns the design set and keeps it in its own format."""
    skill = skill_of(tooling)
    return bool(skill) and skill != SELF


def design_md(name: str, assets: list[tuple[str, str, Path]], screens: str) -> str:
    """The DESIGN.md skeleton. Every value starts UNKNOWN; the agent fills it from the mockups."""
    pictures = [a for a, k, _ in assets if k != "figma"]
    if not pictures:
        origin = "taken from the confirmed experience rules; no mockup was captured"
    else:
        origin = f"taken from the confirmed mockups ({len(pictures)} image(s))"
    screen_rule = (
        "Every screen in the mockups has a file in docs/design/screens/."
        if screens == "foundation"
        else "A feature with UI tasks adds or updates its screen files when it is built."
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
        "Tokens for each component are in the front matter under `components`. Its role, "
        "behaviour, states and CSS are in its file under docs/design/components/. In CSS a "
        "token is a custom property named after it: `{colors.primary}` is "
        "`var(--color-primary)`, `{rounded.md}` is `var(--rounded-md)`, `{spacing.md}` is "
        "`var(--spacing-md)`.",
        "",
        "## Do's and Don'ts",
        "",
        f"- {UNKNOWN}",
        "",
        "## Map",
        "",
        "This file and docs/design/ are the whole design. The words decide: a mockup picture is "
        "a reference only. They name no JavaScript, framework or utility class, and every "
        "image is a copy inside docs/design/screens/images/. " + screen_rule,
        "",
        "| File | What |",
        "|---|---|",
        "",
    ]
    return "\n".join(lines)


def component_md(name: str) -> str:
    """The skeleton of one component file: every section is a question still to answer."""
    title = name.replace("-", " ").title()
    body = [f"# {title}", ""]
    for section in COMPONENT_SECTIONS:
        body += [f"## {section}", "", f"{UNKNOWN}: {COMPONENT_HINTS[section]}", ""]
        if section == "Style":
            body += [
                "| Part | Property | Token |",
                "|---|---|---|",
                f"| {UNKNOWN} | {UNKNOWN} | {UNKNOWN} |",
                "",
                "```css",
                f".{name} {{",
                "  /* background: var(--color-primary); */",
                "}",
                "```",
                "",
            ]
    return "\n".join(body)


def screen_md(name: str, image: str | None) -> str:
    """The skeleton of one screen file. The mockup, when there is one, goes last."""
    title = name.replace("-", " ").title()
    body = [f"# {title}", ""]
    for section in SCREEN_SECTIONS:
        body += [f"## {section}", "", f"{UNKNOWN}: {SCREEN_HINTS[section]}", ""]
        if section == "Components":
            body += [f"1. {UNKNOWN}", ""]
    if image:
        body += [
            f"## {REFERENCE}",
            "",
            "The picture is a reference only. Where it and the text above disagree, the text "
            "is right.",
            "",
            f"![{title}](images/{image})",
            "",
        ]
    return "\n".join(body)


def new_doc(root: Path, kind: str, name: str, image: str | None = None) -> str:
    """Write the skeleton of one component or screen file; returns its path relative to root."""
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not slug:
        raise ValueError("the name needs a letter or a digit")
    if kind == "component":
        rel, text = f"{COMPONENTS}/{slug}.md", component_md(slug)
    elif kind == "screen":
        if image and not (root / IMAGES / image).is_file():
            raise ValueError(f"{IMAGES}/{image} does not exist; copy the mockup there first")
        rel, text = f"{SCREENS}/{slug}.md", screen_md(slug, image)
    else:
        raise ValueError("kind is component or screen")
    target = root / rel
    if target.exists():
        raise ValueError(f"{rel} already exists")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return rel


def _token_vars(fm: dict[str, Any]) -> set[str]:
    """Every CSS custom property the tokens give: colors.primary -> color-primary."""
    out = set()
    for group, prefix in CSS_PREFIX.items():
        for key in fm.get(group) or {}:
            out.add(f"{prefix}-{key}")
    return out


def _component_findings(rel: str, body: str, fm: dict[str, Any]) -> list[str]:
    """A component file carries its CSS, and that CSS uses only the tokens."""
    found = []
    blocks = _CSS_FENCE.findall(_section_body(body, "Style"))
    if not blocks:
        return [f"{rel}: Style needs the component's CSS in a fenced css block"]
    known = _token_vars(fm)
    for css in blocks:
        css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        hit = _CSS_COLOR.search(css)
        if hit:
            found.append(
                f"{rel}: CSS writes a colour value ({hit.group(0)}); use its token, "
                "var(--color-<name>)"
            )
        for var in sorted(set(_CSS_VAR.findall(css))):
            if var.split("-")[0] in CSS_PREFIX.values() and var not in known:
                found.append(f"{rel}: CSS uses var(--{var}), which is not a token in {DESIGN_FILE}")
    return found


def _screen_findings(rel: str, body: str) -> list[str]:
    """A screen lists its components in order; its picture is last and only a reference."""
    found = []
    listed = _section_body(body, "Components")
    if not re.search(r"^\d+\. ", listed, re.M):
        found.append(f"{rel}: Components is a numbered list, in the order they appear")
    elif "../components/" not in listed:
        found.append(f"{rel}: Components links each component to its file under components/")
    reference = _section_body(body, REFERENCE)
    for target in _IMAGE.findall(body.replace(reference, "") if reference else body):
        found.append(
            f"{rel}: image {target} belongs under '## {REFERENCE}', last; the text "
            "describes the screen, the picture only supports it"
        )
    heads = _headings(body)
    if REFERENCE in heads and heads[-1] != REFERENCE:
        found.append(f"{rel}: '## {REFERENCE}' is the last section")
    return found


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
    """Findings for a design set rooted at `root` (a repo, or the project design set)."""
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
    # A row may name a folder instead of one file: the mockups live together under
    # screens/images/, and the design map is where a reader is told so. A folder row is valid
    # when the folder exists; it is not a document, so it is never a "does not list" finding.
    folders = {
        rel.rstrip("/") + "/"
        for rel in listed
        if rel.endswith("/") and (root / DOCS / rel.rstrip("/")).is_dir()
    }
    for rel in sorted(listed - present - folders):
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
            if rel.startswith(COMPONENTS):
                found += _component_findings(rel, body, fm)
            else:
                found += _screen_findings(rel, body)
        item = _ITEM_ID.search(body)
        if item:
            found.append(
                f"{rel}: names a specification item ({item.group(0)}); the design stands alone"
            )
        if path == design and re.search(rf"^{UNKNOWN}\b|^- {UNKNOWN}\b", parsed.body, re.M):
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


# design-engine's default library folder. Its DESIGN.md names the folder in `settings.library`;
# this default is only read when that key is missing. Only its full edition fills the folder:
# the core edition keeps the whole design in DESIGN.md, and its index rows name no file.
ENGINE_LIBRARY = "docs/designs"


def library_of(root: Path, skill: str | None = None) -> str:
    """Where a named design skill keeps its files: `settings.library`, else design-engine's
    `docs/designs` when that skill draws or the folder exists, else docs/design."""
    design = root / DESIGN_FILE
    fm = frontmatter.parse(design.read_text(encoding="utf-8")).fm if design.is_file() else None
    engine = is_engine(skill) or (root / ENGINE_LIBRARY).is_dir()
    fallback = ENGINE_LIBRARY if engine else DOCS
    value = str(((fm or {}).get("settings") or {}).get("library") or fallback)
    return value.strip().strip("/") or fallback


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def index_names(root: Path, section: str) -> list[str]:
    """The names in one index table of DESIGN.md (`Components`, `Screens`): the first cell of
    each row, without parts that were removed from the product."""
    path = root / DESIGN_FILE
    if not path.is_file():
        return []
    names, header = [], True
    for line in _section_body(path.read_text(encoding="utf-8"), section).splitlines():
        if not line.strip().startswith("|"):
            header = True
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header or set("".join(cells)) <= set("-: "):
            header = False
            continue
        if cells[0] and cells[-1].lower() != "removed":
            names.append(cells[0].strip("`"))
    return names


def _dead_links(root: Path, text: str) -> list[str]:
    """Design files DESIGN.md links to that are not on disk."""
    targets = {t.split("#", 1)[0] for t in _LINK.findall(text) if "://" not in t}
    return sorted(t for t in targets if t.endswith(".md") and not (root / t).is_file())


def check_external(
    root: Path, screens: list[str] | None = None, skill: str | None = None, trace: bool = False
) -> list[str]:
    """Findings for a design set that a named design skill owns (design-handoff.md).

    The skill keeps its own library layout and sections, so only what specwright relies on is
    checked: DESIGN.md was made by the skill (it carries the skill's `settings:` block and not
    specwright's own `## Map`), has its tokens and is confirmed, nothing is UNKNOWN or TBD, no
    design file names a specification item, the library stays inside the folder, and every
    screen asked for is in the Screens index or has its own file.

    design-engine's core edition writes DESIGN.md alone, so for that skill a set with no
    library file is complete when DESIGN.md links to none.

    `trace` (the agents audience): a screen file in the library's screens/ folder may name the
    stories and criteria it serves; every other design file stays free of specification IDs.
    """
    who = skill or "the named design skill"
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
    for token in _unknown_tokens({k: v for k, v in fm.items() if k != "settings"}, ""):
        found.append(f"{DESIGN_FILE}: token {token} is UNKNOWN; confirm it with the owner")
    settings = fm.get("settings") or {}
    status = str(settings.get("status") or "")
    if not isinstance(settings, dict) or not settings:
        # A set the skill made always carries its settings block; a hand-written one does not.
        found.append(
            f"{DESIGN_FILE}: has no settings block, so {who} did not make it; run {who} "
            "(design_handoff.py brief --mode system), never write the set by hand"
        )
    elif not status.startswith("confirmed"):
        found.append(f"{DESIGN_FILE}: settings.status is {status or 'empty'}; confirm the design")
    if MAP in _headings(parsed.body if fm else text):
        found.append(
            f"{DESIGN_FILE}: has specwright's own '## {MAP}' section, the self route's layout; "
            f"{who} keeps its own indexes"
        )
    library = library_of(root, skill)
    folder = (root / library).resolve()
    if folder != root.resolve() and root.resolve() not in folder.parents:
        found.append(f"{DESIGN_FILE}: settings.library {library} leaves the folder")
        folder = None
    elif not folder.is_dir():
        if not is_engine(skill):
            found.append(f"{library}/ is missing")
        folder = None
    files = [design] + (sorted(p for p in folder.rglob("*.md") if p.is_file()) if folder else [])
    if is_engine(skill) and len(files) == 1:
        for rel in _dead_links(root, text):
            found.append(
                f"{DESIGN_FILE}: links to {rel}, which does not exist; write the file, or keep "
                "the design in DESIGN.md alone (no link, `—` in the index)"
            )
    for path in files:
        rel = path.relative_to(root).as_posix()
        body = path.read_text(encoding="utf-8")
        item = _ITEM_ID.search(body)
        traced = trace and folder is not None and path.parent == folder / "screens"
        if item and not traced:
            found.append(
                f"{rel}: names a specification item ({item.group(0)}); the design stands alone"
            )
        if re.search(r"\bTBD\b", body):
            found.append(f"{rel}: still says TBD")
    if screens:
        index = _section_body(parsed.body if fm else text, "Screens").lower()
        names = {p.stem for p in (folder / "screens").glob("*.md")} if folder else set()
        for screen in screens:
            slug = _slug(screen)
            if slug not in names and screen.lower() not in index and slug not in index:
                found.append(f"screen {screen} is neither in the Screens index nor in screens/")
    return found
