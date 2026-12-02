"""Design documents: DESIGN.md + docs/design/, complete, confirmed and isolated from code."""

import tempfile
import unittest
from pathlib import Path

from kitlib import design, foundation
from tests.support import put

DESIGN = """---
version: alpha
name: Shop
colors:
  primary: "#3A80F5"
  on-primary: "#FFFFFF"
typography:
  body-md:
    fontFamily: Inter
    fontSize: 16px
rounded:
  md: 8px
components:
  button-primary:
    backgroundColor: "{colors.primary}"
---

## Overview

Busy shoppers on phones.

## Colors

Primary marks the one main action.

## Components

See the Map.

## Map

| File | What |
|---|---|
| components/button.md | Actions |
| screens/checkout.md | Pay for the cart |
"""
BUTTON = "# Button\n\n" + "".join(f"## {s}\n\nText.\n\n" for s in design.COMPONENT_SECTIONS)
CHECKOUT = (
    "# Checkout\n\n![Checkout](images/asset-001.png)\n\n"
    + "".join(f"## {s}\n\nText.\n\n" for s in design.SCREEN_SECTIONS)
    + "See [the button](../components/button.md).\n"
)


class DesignCheckTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        put(self.root / "DESIGN.md", DESIGN)
        put(self.root / "docs/design/components/button.md", BUTTON)
        put(self.root / "docs/design/screens/checkout.md", CHECKOUT)
        (self.root / "docs/design/screens/images").mkdir(parents=True)
        (self.root / "docs/design/screens/images/asset-001.png").write_bytes(b"png")

    def test_a_complete_isolated_set_passes(self):
        self.assertEqual(design.check(self.root), [])

    def test_the_skeleton_fails_until_every_value_is_confirmed(self):
        put(self.root / "DESIGN.md", design.design_md("Shop", [], "foundation"))
        found = design.check(self.root)
        self.assertIn(
            "DESIGN.md: token colors.primary is UNKNOWN; confirm it with the owner", found
        )
        self.assertTrue(any("a section still says UNKNOWN" in f for f in found), found)

    def test_code_and_framework_words_are_refused(self):
        for text, what in (
            ("Use styles.css here.", "a code file"),
            ('A <div class="x"> wrapper.', "markup"),
            ("Padding px-4 and bg-blue-500.", "a utility class"),
            ("Built with React.", "a framework name"),
            ("Use var(--primary).", "CSS"),
        ):
            put(self.root / "docs/design/screens/checkout.md", CHECKOUT + text)
            found = design.check(self.root)
            self.assertTrue(any(what in f for f in found), (text, found))

    def test_plain_english_is_not_a_utility_class(self):
        put(
            self.root / "docs/design/screens/checkout.md",
            CHECKOUT + "A text-only label, border-box.",
        )
        self.assertEqual(design.check(self.root), [])

    def test_every_link_and_image_stays_inside_the_set(self):
        put(
            self.root / "docs/design/screens/checkout.md",
            CHECKOUT + "[Figma](https://figma.com/x) ![m](../../../../assets/ASSET-001.png)",
        )
        found = design.check(self.root)
        self.assertTrue(any("links outside the design" in f for f in found), found)
        self.assertTrue(any("must be a copy in" in f for f in found), found)

    def test_the_map_and_the_files_match(self):
        put(self.root / "docs/design/components/card.md", BUTTON)
        put(self.root / "DESIGN.md", DESIGN + "| screens/gone.md | x |\n")
        found = design.check(self.root)
        self.assertIn("DESIGN.md: Map does not list components/card.md", found)
        self.assertIn("DESIGN.md: Map lists screens/gone.md, which does not exist", found)

    def test_screens_may_wait_for_their_story(self):
        (self.root / "docs/design/screens/checkout.md").unlink()
        put(
            self.root / "DESIGN.md",
            DESIGN.replace("| screens/checkout.md | Pay for the cart |\n", ""),
        )
        self.assertTrue(any("has no screen file" in f for f in design.check(self.root)))
        self.assertEqual(design.check(self.root, "per-story"), [])

    def test_the_skeleton_copies_mockups_inside_the_set(self):
        out = self.root / "out"
        mock = self.root / "ASSET-001.PNG"
        mock.write_bytes(b"png")
        written = design.write_skeleton(out, "Shop", [("ASSET-001", "mockup", mock)], "foundation")
        self.assertIn("docs/design/screens/images/asset-001.png", written)
        self.assertTrue((out / "DESIGN.md").read_text().startswith("---\nversion: alpha"))


class FoundationDesignTests(unittest.TestCase):
    profile = {"layers": {"frontend": {"language": "typescript"}}}

    def test_the_agent_files_question_offers_design_only_when_it_applies(self):
        plain = foundation.questions(self.profile)[-1]
        self.assertEqual(plain["options"], foundation.COMMON["ai_workflow"])
        wide = foundation.questions(self.profile, design=True)
        self.assertLessEqual(len(wide), 5)
        self.assertEqual(wide[-1]["options"], foundation.AGENT_FILES_WITH_DESIGN)

    def test_analyze_lists_design_only_for_a_ui_codebase(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertNotIn("design", foundation.setup_report([root])["missing"][str(root)])
            self.assertIn("design", foundation.setup_report([root], ui=True)["missing"][str(root)])

    def test_story_and_agents_file_point_to_the_design(self):
        tooling = {**foundation.default_tooling(self.profile), "design": "per-story"}
        sections = foundation.story_sections(tooling, None, "000")
        self.assertIn("UI work has one design source", sections["Acceptance criteria"])
        self.assertIn("Screen documents", sections["Out of scope"])
        agents = foundation.agents_md(tooling, "Shop", {})
        self.assertIn("UI work reads `DESIGN.md` first", agents)
        plain = {**tooling, "design": "none"}
        self.assertNotIn("DESIGN.md", foundation.agents_md(plain, "Shop", {}))
        self.assertNotIn(
            "design source", foundation.story_sections(plain, None, "000")["Acceptance criteria"]
        )


if __name__ == "__main__":
    unittest.main()
