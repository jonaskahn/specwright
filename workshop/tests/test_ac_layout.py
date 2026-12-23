"""A criterion written as `- **Given** …` bullets reads exactly like the plain three-line form."""

import importlib.util
import re
import sys
import unittest
from pathlib import Path

from kitlib import illustration, markdown

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills/sw-craft/scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


export = load("export_feature")
card_gen = load("card_gen")
lint_spec = importlib.util.spec_from_file_location(
    "specwright_lint_layout", ROOT / "skills/_shared/scripts/sw_lint.py"
)
lint = importlib.util.module_from_spec(lint_spec)
sys.modules[lint_spec.name] = lint
lint_spec.loader.exec_module(lint)

FIXTURES = ROOT / "workshop/fixtures/lint"
DRAW = (FIXTURES / "illustration-draw.md").read_text()
GOOD = (FIXTURES / "good-feature.md").read_text()


def bulleted(text: str) -> str:
    return re.sub(r"(?m)^(Given|When|Then|And|But)\b", r"- **\1**", text)


class LayoutTests(unittest.TestCase):
    def test_the_bulleted_form_differs_from_the_plain_one(self):
        self.assertIn("- **Given** ", bulleted(GOOD))
        self.assertNotEqual(bulleted(GOOD), GOOD)

    def test_the_illustration_count_does_not_change(self):
        self.assertEqual(
            illustration.count_signals(bulleted(DRAW)), illustration.count_signals(DRAW)
        )

    def test_the_gherkin_export_is_the_same(self):
        plain, _ = export.render(GOOD, "FEAT-001")
        fancy, _ = export.render(bulleted(GOOD), "FEAT-001")
        self.assertEqual(plain.split("\n", 1)[1], fancy.split("\n", 1)[1])
        self.assertIn("    Given ", fancy)
        self.assertNotIn("**", fancy)

    def test_an_and_step_is_exported_as_a_step(self):
        feature_doc = bulleted(GOOD).replace(
            "- **Then**", "- **And** the owner is told\n- **Then**", 1
        )
        self.assertIn("    And the owner is told", export.render(feature_doc, "FEAT-001")[0])

    def findings(self, text):
        return lint.lint_document(
            lint.Doc.from_text("work/general/FEAT-001/FEAT-001.feature.md", text),
            lint.Context(
                Path("."), docs=[], gate="review", definitions=lint.definitions_for([], "REF")
            ),
        )

    def test_lint_still_finds_the_three_steps_in_order(self):
        for text in (GOOD, bulleted(GOOD)):
            self.assertNotIn("L-007", {f.rule for f in self.findings(text)})
        broken = bulleted(GOOD).replace("- **Given**", "- **Then**", 1)
        self.assertIn("L-007", {f.rule for f in self.findings(broken)})

    def test_a_card_may_not_repeat_a_bulleted_step(self):
        card = card_gen.generate(GOOD)
        card_gen.validate_card(card)
        with self.assertRaises(ValueError):
            card_gen.validate_card(card + "\n- **Given** a buyer\n")


TABLE = """## Acceptance criteria

### Asking for a refund

- **Given** an order delivered on 1 November
- **When** its customer asks for a refund

| ID | Given paid | When | Then |
|---|---|---|---|
| AC-001-1 | 1,200,000 VND | on day 7 | "Pending approval" is recorded for 1,200,000 VND |
| ~~AC-001-2~~ | withdrawn — CR-001 | | |
| AC-001-3 | - | on day 15 | the page says "a \\| b" |

### AC-001-4 — The amount shows first

- **Given** order ORD-1
- **When** its customer opens the order page
- **Then** the page names 1,200,000 VND
"""


class TableTests(unittest.TestCase):
    def section(self, text=TABLE):
        return markdown.sections(text)["Acceptance criteria"]

    def test_a_row_reads_as_the_steps_it_stands_for(self):
        found = markdown.ac_blocks(self.section())
        self.assertEqual(list(found), ["AC-001-1", "AC-001-3", "AC-001-4"])
        self.assertEqual(
            found["AC-001-1"].text.strip().splitlines(),
            [
                "- **Given** an order delivered on 1 November, paid 1,200,000 VND",
                "- **When** its customer asks for a refund, on day 7",
                '- **Then** "Pending approval" is recorded for 1,200,000 VND',
            ],
        )
        self.assertIn('"a | b"', found["AC-001-3"].text)
        self.assertNotIn("| ID", found["AC-001-4"].text)
        self.assertEqual(markdown.ac_tombstones(self.section()), ["AC-001-2"])

    def test_an_extract_keeps_the_table_and_only_the_named_rows(self):
        text = markdown.ac_extract(self.section(), ["AC-001-3"])
        self.assertIn("- **Given** an order delivered on 1 November", text)
        self.assertIn("| AC-001-3 |", text)
        self.assertNotIn("AC-001-1", text)
        self.assertNotIn("AC-001-4", text)

    def feature(self, table=TABLE):
        start = GOOD.index("## Acceptance criteria")
        return GOOD[:start] + table + "\n" + GOOD[GOOD.index("\n## ", start + 5) + 1 :]

    def rules(self, text):
        doc = lint.Doc.from_text("work/general/FEAT-001/FEAT-001.feature.md", text)
        ctx = lint.Context(
            Path("."), docs=[], gate="review", definitions=lint.definitions_for([], "REF")
        )
        return {f.rule for f in lint.lint_document(doc, ctx)}

    def test_lint_accepts_a_table_and_names_a_broken_row(self):
        self.assertFalse(self.rules(self.feature()) & {"L-003", "L-006", "L-007", "L-017"})
        short = TABLE.replace("| 1,200,000 VND | on day 7 |", "| on day 7 |")
        self.assertIn("L-007", self.rules(self.feature(short)))
        twice = TABLE.replace("AC-001-3", "AC-001-1")
        self.assertIn("L-003", self.rules(self.feature(twice)))

    def test_the_export_writes_one_scenario_per_row(self):
        text, _ = export.render(self.feature(), "FEAT-001")
        self.assertEqual(text.count("Scenario:"), 3)
        self.assertIn("When its customer asks for a refund, on day 7", text)


if __name__ == "__main__":
    unittest.main()
