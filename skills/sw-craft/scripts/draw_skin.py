"""Colours of a style as CSS laid over assets/theme.css, from a few chosen values.

A style names its paper, its ink and one strong colour per owner; everything else follows:
the pale tint of an owner's area, and the words on a strong colour, which are dark or light by
measured contrast. `rules` are the style's own class rules.
"""

from __future__ import annotations

TONES = "123456r"
RULES = "".join(
    f"\n.own-{t} {{ fill: var(--own-{t}); }}\n.on-{t} {{ fill: var(--on-{t}); }}"
    f"\n.ln-{t} {{ stroke: var(--own-{t}); }}"
    for t in TONES
)


def mix(one, other, part):
    """`part` of the first colour over the second."""
    pairs = ((int(one[i : i + 2], 16), int(other[i : i + 2], 16)) for i in (1, 3, 5))
    return "#" + "".join(f"{round(a * part + b * (1 - part)):02x}" for a, b in pairs)


def readable(ground, *inks):
    """The first ink that reads well on this ground, else the one that reads best."""
    from draw_check import MIN_CONTRAST, contrast

    good = [ink for ink in inks if contrast(ink, ground) >= MIN_CONTRAST + 0.3]
    return good[0] if good else max(inks, key=lambda ink: contrast(ink, ground))


def tokens(paper, ink, soft, own, tint=0.16, surface=None, canvas=None, line=None, **more):
    """CSS variables of one theme; `own` holds the strong colours in the order of TONES."""
    dark = int(paper[1:3], 16) < 0x80
    surface = surface or (mix("#ffffff", paper, 0.06) if dark else "#ffffff")
    out = {
        "sw-bg": paper,
        "sw-surface": surface,
        "sw-canvas": canvas or mix(soft, paper, 0.14),
        "sw-ink": ink,
        "sw-muted": soft,
        "sw-hair": mix(soft, paper, 0.75),
        "sw-edge": mix(soft, paper, 0.4),
        "sw-rule": mix(soft, paper, 0.25),
        "sw-line": line or ink,
    }
    for tone, colour in zip(TONES, own, strict=True):
        out[f"own-{tone}"] = colour
        out[f"on-{tone}"] = readable(colour, ink, "#ffffff", "#14181c")
        if tone != "r":
            out[f"zone-{tone}"] = mix(colour, paper, tint)
    out["sw-refuse"] = mix(own[-1], paper, tint)
    out["sw-stripe"] = own[-1]
    out.update({k.replace("_", "-"): v for k, v in more.items()})
    return out


def sheet(light, dark, rules=""):
    """The style's CSS: light values, dark values for the system and the explicit choice, rules."""

    def block(values, pad):
        return "".join(f"{pad}--{name}: {value};\n" for name, value in values.items())

    return (
        "\n:root {\n" + block(light, "    ") + "}\n"
        '@media (prefers-color-scheme: dark) {\n    :root:not([data-theme="light"]) {\n'
        + block(dark, "        ")
        + '    }\n}\n:root[data-theme="dark"] {\n'
        + block(dark, "    ")
        + "}\n"
        + RULES
        + rules
    )
