"""Measured contrast of the drawing theme tokens (not a WCAG conformance claim)."""

import re
import unittest
from pathlib import Path

CSS = Path(__file__).resolve().parents[2] / "skills/sw-craft/assets/theme.css"


def luminance(color):
    channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def tokens(block):
    return dict(re.findall(r"--([a-z0-9-]+)\s*:\s*(#[0-9a-f]{6})", block))


class ThemeContrast(unittest.TestCase):
    def test_both_themes_meet_contrast(self):
        text = CSS.read_text(encoding="utf-8")
        light, dark = re.split(
            r"@media\s*\(\s*prefers-color-scheme\s*:\s*dark\s*\)", text, maxsplit=1
        )
        for theme in (tokens(light), tokens(re.split(r"\bbody\s*\{", dark, maxsplit=1)[0])):
            theme = {**tokens(light), **theme}
            for ground in ("sw-bg", "sw-surface"):
                for name in (
                    "sw-ink",
                    "sw-muted",
                    "sw-link",
                    "sw-focal",
                    "sw-fail",
                    "sw-ok",
                    "sw-warn",
                ):
                    self.assertGreaterEqual(ratio(theme[name], theme[ground]), 4.5, (name, ground))
                for name in ("sw-hair", "series-1", "series-2", "series-3", "series-4", "series-5"):
                    self.assertGreaterEqual(ratio(theme[name], theme[ground]), 3.0, (name, ground))
            for step in range(1, 6):
                self.assertGreaterEqual(
                    ratio(theme[f"ramp-tx-{step}"], theme[f"ramp-{step}"]), 4.5, ("ramp", step)
                )
            ramp = [luminance(theme[f"ramp-{step}"]) for step in range(1, 6)]
            self.assertEqual(
                ramp, sorted(ramp) if ramp[0] < ramp[-1] else sorted(ramp, reverse=True)
            )

    def test_text_is_readable_on_every_owner_colour(self):
        text = CSS.read_text(encoding="utf-8")
        light, dark = re.split(r"@media[^{]*dark[^{]*", text, maxsplit=1)
        for theme in (tokens(light), tokens(re.split(r"\bbody\s*\{", dark, maxsplit=1)[0])):
            zones = ["sw-canvas"] + [f"zone-{n}" for n in range(1, 7)]
            self.assertEqual(len({theme[z] for z in zones}), 7)
            for zone in zones:
                for ink in ("sw-ink", "sw-muted", "sw-line"):
                    self.assertGreaterEqual(ratio(theme[ink], theme[zone]), 4.5, (ink, zone))

    def test_theme_follows_system_and_explicit_choice(self):
        text = CSS.read_text(encoding="utf-8")
        self.assertIn(':root:not([data-theme="light"])', text)
        self.assertIn(':root[data-theme="dark"]', text)
        self.assertNotRegex(text, r"drop-shadow|box-shadow:\s*0 |gradient")

    def test_only_the_decorative_token_is_hidden_at_rest(self):
        text = CSS.read_text(encoding="utf-8")
        hidden = re.findall(r"([^{}]+)\{[^}]*\bopacity:\s*0\s*;", text)
        self.assertEqual([h.strip() for h in hidden], [".flow-token"])

    def test_no_single_side_borders(self):
        self.assertNotRegex(CSS.read_text(encoding="utf-8"), r"border-(left|right|top|bottom)\s*:")


if __name__ == "__main__":
    unittest.main()
