"""One offline page with the same drawing in every style, so a person can choose by looking."""

from __future__ import annotations

import re

import draw_choice
import draw_look
from draw_common import esc

PAGE = """
body { margin: 0; padding: 32px 24px 64px; background: #ffffff; color: #1b2733;
    font: 16px/1.5 system-ui, sans-serif; }
main { max-width: 1120px; margin: 0 auto; }
h1 { font-size: 28px; line-height: 1.25; margin: 0 0 8px; }
h2 { font-size: 20px; margin: 48px 0 4px; }
p { margin: 0 0 12px; max-width: 70ch; }
code { font: 14px ui-monospace, monospace; }
.sheet { margin: 16px 0; border: 1px solid #c9d1d9; }
.sheet svg { display: block; width: 100%; height: auto; max-height: 900px; }
@media (prefers-color-scheme: dark) {
    body { background: #10161c; color: #e8edf2; }
    .sheet { border-color: #38444f; }
}
"""


def _rules(css):
    """(selector, body) of each rule on the top level; braces inside a body are kept."""
    at = 0
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    while (start := css.find("{", at)) >= 0:
        depth, end = 1, start + 1
        while depth:
            depth += {"{": 1, "}": -1}.get(css[end], 0)
            end += 1
        yield css[at:start].strip(), css[start + 1 : end - 1]
        at = end


def _own(selector, home):
    """One selector, kept inside the drawing it belongs to."""
    if selector.startswith(":root"):
        condition = selector[len(":root") :]
        return f":root{condition} {home}" if condition else home
    return f"{home} {selector}"


def scoped(css, home):
    """The stylesheet of one drawing, so that ten of them can share a page."""
    out = []
    for selector, body in _rules(css):
        if selector.startswith("@media"):
            out.append(f"{selector} {{ {scoped(body, home)} }}")
        elif selector.startswith("@"):
            out.append(f"{selector} {{{body}}}")
        elif selector != "body":  # the page keeps its own type and paper
            names = ", ".join(_own(part.strip(), home) for part in selector.split(","))
            out.append(f"{names} {{{body}}}")
    return "\n".join(out)


def alone(svg, prefix):
    """A drawing whose ids and rules touch no other drawing on the page."""
    names = set(re.findall(r'\bid="([^"]+)"', svg))
    for name in sorted(names, key=len, reverse=True):
        svg = re.sub(rf'\bid="{re.escape(name)}"', f'id="{prefix}-{name}"', svg)
        svg = re.sub(rf"url\(#{re.escape(name)}\)", f"url(#{prefix}-{name})", svg)
    svg = re.sub(
        r'aria-labelledby="([^"]+)"',
        lambda m: 'aria-labelledby="' + " ".join(f"{prefix}-{n}" for n in m[1].split()) + '"',
        svg,
    )
    css = re.search(r"<style>(.*?)</style>", svg, re.S)
    return svg.replace(css[0], f"<style>{scoped(css[1], f'#{prefix}')}</style>", 1)


def page(drawings, picks, chosen=None):
    """The whole page. `drawings` holds, per style, the finished SVGs and whether each is clean."""
    ranks = {pick.style: (n, pick) for n, pick in enumerate(picks, 1)}
    order = [p.style for p in picks] + [s for s in draw_look.STYLES if s not in ranks]
    parts = [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>Choose how the pictures look</title><style>{PAGE}</style></head><body><main>",
        "<h1>Choose how the pictures look</h1>",
        "<p>The same drawing in ten styles. The first three are advice; every style is free to "
        "choose, now and later, and a change redraws the pictures without touching any text.</p>",
    ]
    for style in order:
        look, fits = draw_choice.FITS[style]
        parts.append(f"<h2>{style.capitalize()}</h2>")
        note = f"{look[0].upper()}{look[1:]}. For {fits}."
        if style in ranks:
            rank, pick = ranks[style]
            note += f" <strong>Advice {rank}:</strong> {esc(pick.reason)}."
        if style == chosen:
            note += " <strong>In use now.</strong>"
        parts.append(f"<p>{note}<br><code>drawing_style.py set {style}</code></p>")
        for n, (svg, clean) in enumerate(drawings[style], 1):
            parts.append(f'<div class="sheet" id="{style}-{n}">{alone(svg, f"{style}-{n}")}</div>')
            if not clean:
                parts.append("<p>In this style the drawing needs shorter text or a split.</p>")
    parts.append("</main></body></html>")
    return "\n".join(parts) + "\n"
