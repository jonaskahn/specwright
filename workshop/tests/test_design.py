"""Design documents: DESIGN.md + docs/design/, complete, confirmed and isolated from code."""

import shutil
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
BUTTON = """# Button

## Role

The one main action of a screen.

## Anatomy

Label, with an optional icon before it.

## Variants

Primary (`button-primary`).

## States

Hover darkens the fill; disabled drops to half strength.

## Behaviour

Enter and Space press it. A long label wraps to two lines.

## Style

| Part | Property | Token |
|---|---|---|
| fill | background | `{colors.primary}` |

```css
.button {
  background: var(--color-primary);
  color: var(--color-on-primary);
  border-radius: var(--rounded-md);
}
```

## Rules

One primary button per screen.
"""
CHECKOUT = """# Checkout

## Purpose

Pay for the cart.

## Layout

Header, order summary, payment form, action bar.

## Components

1. [Button](../components/button.md), primary, "Pay now", in the action bar.

## Look

Calm and sparse; the pay button is the only filled colour.

## States

Loading shows the button busy.

## Navigation

From the cart; success leads to the receipt.

## Reference

The picture is a reference only.

![Checkout](images/asset-001.png)
"""


class DesignCheckTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        put(self.root / "DESIGN.md", DESIGN)
        put(self.root / "docs/design/components/button.md", BUTTON)
        put(self.root / "docs/design/screens/checkout.md", CHECKOUT)
        (self.root / "docs/design/screens/images").mkdir(parents=True, exist_ok=True)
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
            ("Then .box { color: red; } applies.", "CSS"),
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
            CHECKOUT + "[Figma](https://figma.com/x) ![m](../../../../assets/mock.png)",
        )
        found = design.check(self.root)
        self.assertTrue(any("links outside the design" in f for f in found), found)
        self.assertTrue(any("must be a copy in" in f for f in found), found)

    def test_a_component_carries_its_css_and_only_tokens(self):
        target = self.root / "docs/design/components/button.md"
        put(target, BUTTON.split("```css")[0] + "## Rules\n\nOne per screen.\n")
        self.assertTrue(any("fenced css block" in f for f in design.check(self.root)))
        put(target, BUTTON.replace("var(--color-primary)", "#3A80F5"))
        self.assertTrue(any("writes a colour value" in f for f in design.check(self.root)))
        put(target, BUTTON.replace("var(--rounded-md)", "var(--rounded-huge)"))
        found = design.check(self.root)
        self.assertTrue(any("var(--rounded-huge), which is not a token" in f for f in found))

    def test_a_screen_lists_components_in_order_and_keeps_the_picture_last(self):
        target = self.root / "docs/design/screens/checkout.md"
        put(target, CHECKOUT.replace("1. [Button]", "- [Button]"))
        self.assertTrue(any("numbered list" in f for f in design.check(self.root)))
        put(target, CHECKOUT.replace("# Checkout\n", "# Checkout\n\n![x](images/asset-001.png)\n"))
        self.assertTrue(any("belongs under '## Reference'" in f for f in design.check(self.root)))
        put(target, CHECKOUT.split("## Reference")[0])
        self.assertEqual(design.check(self.root), [])

    def test_the_design_names_no_specification_item(self):
        target = self.root / "docs/design/screens/checkout.md"
        put(target, CHECKOUT.replace("Pay for the cart.", "Pay for the cart (" + "FEAT" + "-004)."))
        self.assertTrue(any("names a specification item" in f for f in design.check(self.root)))

    def test_new_files_start_as_questions_and_fail_until_answered(self):
        self.assertEqual(
            design.new_doc(self.root, "component", "Text Field"),
            "docs/design/components/text-field.md",
        )
        rel = design.new_doc(self.root, "screen", "cart", "asset-001.png")
        text = (self.root / rel).read_text()
        self.assertLess(text.index("## Components"), text.index("## Reference"))
        self.assertTrue(text.rstrip().endswith("![Cart](images/asset-001.png)"))
        with self.assertRaises(ValueError):
            design.new_doc(self.root, "screen", "cart")
        self.assertTrue(any("still says UNKNOWN" in f for f in design.check(self.root)))

    def test_the_map_and_the_files_match(self):
        put(self.root / "docs/design/components/card.md", BUTTON)
        put(self.root / "DESIGN.md", DESIGN + "| screens/gone.md | x |\n")
        found = design.check(self.root)
        self.assertIn("DESIGN.md: Map does not list components/card.md", found)
        self.assertIn("DESIGN.md: Map lists screens/gone.md, which does not exist", found)

    def test_a_map_row_may_name_a_folder_that_exists(self):
        """The mockups live together in screens/images/, and the Map is where a reader is told
        so. A folder row is valid when the folder exists, and it is not a document, so it is
        never a "does not list" finding."""
        (self.root / "docs/design/screens/images").mkdir(parents=True, exist_ok=True)
        put(
            self.root / "DESIGN.md",
            DESIGN.replace(
                "| screens/checkout.md | Pay for the cart |\n",
                "| screens/checkout.md | Pay for the cart |\n| screens/images/ | Mockups |\n",
            ),
        )
        self.assertEqual(design.check(self.root), [])

    def test_a_map_row_naming_a_missing_folder_still_fails(self):
        put(self.root / "DESIGN.md", DESIGN + "| screens/pictures/ | Mockups |\n")
        found = design.check(self.root)
        self.assertIn("DESIGN.md: Map lists screens/pictures/, which does not exist", found)

    def test_screens_may_wait_for_their_feature(self):
        (self.root / "docs/design/screens/checkout.md").unlink()
        put(
            self.root / "DESIGN.md",
            DESIGN.replace("| screens/checkout.md | Pay for the cart |\n", ""),
        )
        self.assertTrue(any("has no screen file" in f for f in design.check(self.root)))
        self.assertEqual(design.check(self.root, "per-feature"), [])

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

    def test_feature_and_agents_file_point_to_the_design(self):
        tooling = {**foundation.default_tooling(self.profile), "design": "per-feature"}
        sections = foundation.feature_sections(tooling, None, "000")
        acs = sections["Acceptance criteria"]
        self.assertIn("The confirmed design is in the repository and its tokens are code", acs)
        self.assertIn("Drawing or changing the design", sections["Out of scope"])
        agents = foundation.agents_md(tooling, "Shop")
        self.assertIn("| Anything a person can see | `DESIGN.md`", agents)
        plain = {**tooling, "design": "none"}
        self.assertNotIn("DESIGN.md", foundation.agents_md(plain, "Shop"))
        self.assertNotIn(
            "confirmed design",
            foundation.feature_sections(plain, None, "000")["Acceptance criteria"],
        )


if __name__ == "__main__":
    unittest.main()


ENGINE = """---
version: alpha
name: Shop
colors:
  primary: "#3A80F5"
settings:
  status: confirmed 2026-12-18
  library: docs/designs/
  look: native        # native targets only
---

## Overview

Busy shoppers on phones.

## Screens
| screen | file | source | status |
|---|---|---|---|
| Checkout | [screens/checkout.md](docs/designs/screens/checkout.md) | /checkout | designed |
| Orders | - | - | planned |
"""


class ExternalCheckTests(unittest.TestCase):
    """A named design skill keeps its own library: only what specwright relies on is checked."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        put(self.root / "DESIGN.md", ENGINE)
        put(self.root / "docs/designs/color-palette.md", "# Palette\n\nWarm blues.\n")
        put(self.root / "docs/designs/screens/checkout.md", "# Checkout\n\nPay once.\n")

    def test_a_confirmed_library_in_its_own_format_passes(self):
        self.assertEqual(design.library_of(self.root), "docs/designs")
        self.assertEqual(design.check_external(self.root, ["Checkout", "Orders"]), [])
        # The strict check would reject the same set: that is why the skill gets its own.
        self.assertTrue(design.check(self.root))

    def test_a_draft_a_missing_screen_and_a_spec_id_are_findings(self):
        put(self.root / "DESIGN.md", ENGINE.replace("confirmed 2026-12-18", "draft"))
        put(self.root / "docs/designs/screens/checkout.md", "# Checkout\n\nFrom FEAT-004.\n")
        found = design.check_external(self.root, ["Checkout", "Refunds"])
        self.assertTrue(any("settings.status is draft" in f for f in found), found)
        self.assertTrue(any("FEAT-004" in f for f in found), found)
        self.assertTrue(any("screen Refunds" in f for f in found), found)

    def test_the_library_stays_inside_the_folder(self):
        put(self.root / "DESIGN.md", ENGINE.replace("docs/designs/", "../elsewhere/"))
        found = design.check_external(self.root)
        self.assertTrue(any("leaves the folder" in f for f in found), found)

    def test_a_hand_written_set_is_not_the_skills(self):
        # No settings block: the skill always writes one, so the set was made by hand.
        bare = ENGINE.split("settings:")[0] + "---\n\n## Overview\n\nShop.\n"
        put(self.root / "DESIGN.md", bare)
        found = design.check_external(self.root, skill="design-engine")
        self.assertTrue(any("no settings block" in f for f in found), found)
        self.assertTrue(any("design-engine" in f for f in found), found)
        # Specwright's own Map is the self route's layout, not the skill's.
        put(self.root / "DESIGN.md", ENGINE + "\n## Map\n\n- docs/design/screens/a.md\n")
        found = design.check_external(self.root)
        self.assertTrue(any("'## Map'" in f for f in found), found)

    def test_the_library_defaults_to_the_engines_folder_when_it_exists(self):
        put(self.root / "DESIGN.md", ENGINE.replace("  library: docs/designs/\n", ""))
        self.assertEqual(design.library_of(self.root), "docs/designs")
        empty = self.root / "other"
        empty.mkdir()
        self.assertEqual(design.library_of(empty), "docs/design")

    def test_a_set_that_is_design_md_alone_passes_for_the_engine(self):
        shutil.rmtree(self.root / "docs")
        # The index still links to library files: they have to be there.
        found = design.check_external(self.root, ["Checkout"], "design-engine")
        self.assertEqual(len(found), 1, found)
        self.assertIn("links to docs/designs/screens/checkout.md", found[0])
        core = ENGINE.replace("[screens/checkout.md](docs/designs/screens/checkout.md)", "—")
        put(self.root / "DESIGN.md", core)
        for skill in ("design-engine", "design-engine:design-engine"):
            self.assertEqual(design.check_external(self.root, ["Checkout"], skill), [])
        # A previews folder alone changes nothing; another skill still needs its library.
        put(self.root / "docs/designs/previews/checkout.html", "<html></html>")
        self.assertEqual(design.check_external(self.root, ["Checkout"], "design-engine"), [])
        shutil.rmtree(self.root / "docs")
        self.assertIn("docs/designs/ is missing", design.check_external(self.root, skill="other"))
        self.assertEqual(design.index_names(self.root, "Screens"), ["Checkout", "Orders"])

    def test_a_skill_keeps_its_name_with_and_without_its_plugin(self):
        engine, plugin = "design-engine", "design-engine:design-engine"
        self.assertTrue(design.is_engine(engine) and design.is_engine(plugin))
        self.assertTrue(design.same_skill(engine, plugin) and design.same_skill(plugin, engine))
        self.assertFalse(design.same_skill("a:draw", "b:draw"))
        self.assertFalse(design.same_skill(None, engine))
        self.assertFalse(design.is_engine("self"))

    def test_the_skill_setting_names_who_draws(self):
        self.assertFalse(design.external({}))
        self.assertFalse(design.external({"design_skill": design.SELF}))
        self.assertTrue(design.external({"design_skill": "design-engine"}))
        self.assertIsNotNone(design.skill_problem("Two Words"))
        self.assertIsNone(design.skill_problem("design-engine"))
