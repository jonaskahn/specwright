"""Offline checks for idea wording, card generation and feature allocation."""

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


leakage = load("leakage", SCRIPTS / "sw-craft/scripts/leakage.py")
card_gen = load("card_gen", SCRIPTS / "sw-craft/scripts/card_gen.py")
new_feature = load("new_feature", SCRIPTS / "sw-craft/scripts/new_feature.py")

BEFORE = """---
id: IDEA-refunds
type: idea
scope: REF
status: draft
---
## Problem
Customers need a big green button that calls the payments API.

## Smallest valuable outcome
Customers get approval through a React screen.
"""

AFTER = """---
id: IDEA-refunds
type: idea
scope: REF
status: draft
---
## Problem
Customers cannot request a refund without contacting support; handling takes 3 days.

## Smallest valuable outcome
Customers submit a refund request and receive a recorded decision.
"""


class LeakageTests(unittest.TestCase):
    def test_implementation_words_are_reported_with_file_lines(self):
        words = leakage.load_words()
        findings = leakage.check(BEFORE, words)
        self.assertTrue(findings)
        self.assertTrue(any("green button" in str(item) for item in findings))

    def test_problem_led_brief_is_clean(self):
        self.assertEqual(leakage.check(AFTER, leakage.load_words()), [])

    def test_missing_sections_fail_closed(self):
        with self.assertRaises(ValueError):
            leakage.check("## Problem\nCustomers wait.\n", ["green button"])

    def test_coverage_names_what_was_scanned_and_what_was_not(self):
        brief = (
            "## Actors\nA clerk uses a green button today.\n\n## Problem\nCustomers wait.\n\n"
            "## Smallest valuable outcome\nThey get a result.\n\n"
            "## Assumptions\nA green button helps.\n"
        )
        words = ["green button"]
        found, scanned, skipped = leakage.scan(brief, words)
        self.assertEqual(found, [])  # a clean scan, yet design words sit in other sections
        self.assertEqual(scanned, ["Problem", "Smallest valuable outcome"])
        self.assertEqual(skipped, ["Actors", "Assumptions"])
        found, scanned, skipped = leakage.scan(brief, words, also=("assumptions",))
        self.assertEqual([word for _, word in found], ["green button"])
        self.assertEqual(skipped, ["Actors"])


class CardTests(unittest.TestCase):
    def feature_doc(self):
        return (ROOT / "workshop/fixtures/refund/feature/FEAT-001.feature.md").read_text()

    def test_generated_card_is_deterministic_and_within_limits(self):
        first = card_gen.generate(self.feature_doc())
        self.assertEqual(first, card_gen.generate(self.feature_doc()))
        card_gen.validate_card(first)
        self.assertLessEqual(len(first.splitlines()), 80)

    def test_cards_never_carry_acceptance_criteria(self):
        text = card_gen.generate(self.feature_doc())
        self.assertNotIn("Given ", text)
        self.assertNotIn("AC-001-1", text)

    def test_a_feature_without_rules_still_gets_a_card(self):
        text = self.feature_doc()
        start = text.index("## Business rules")
        text = text[:start] + text[text.index("## ", start + 3) :]
        card = card_gen.generate(text)
        self.assertNotIn("Key rule numbers", card)

    def test_a_rule_number_keeps_no_trailing_punctuation(self):
        text = self.feature_doc()
        head, tail = text.split("## Business rules\n", 1)
        text = f"{head}## Business rules\n\n- BR-009 Days 5, then 1,200,000 and 9.\n{tail}"
        self.assertIn("BR-009: 5, 1,200,000, 9", card_gen.generate(text))

    def test_the_card_points_at_the_feature_beside_it(self):
        self.assertIn("- Draft: FEAT-001.feature.md", card_gen.generate(self.feature_doc()))

    def test_invalid_feature_sections_are_rejected(self):
        with self.assertRaises(ValueError):
            card_gen.generate(self.feature_doc().replace("## Business rules", "## Other"))


class FeatureAllocationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_next_feature_is_allocated_from_historical_ids(self):
        (self.root / "work/general/FEAT-001").mkdir(parents=True)
        (self.root / "work" / "general" / "FEAT-001" / "FEAT-001.feature.md").write_text(
            "id: FEAT-001\n"
        )
        created = new_feature.create(self.root, "REF", "Notify customer", feature="FEAT-002")
        self.assertEqual(created.name, "FEAT-002.feature.md")
        self.assertTrue(created.is_file())

    def test_existing_file_is_not_overwritten(self):
        new_feature.create(self.root, "REF", "Request a refund")
        with self.assertRaises(ValueError):
            new_feature.create(self.root, "REF", "Request a refund", feature="FEAT-001")

    def test_invalid_scope_and_summary_are_rejected(self):
        with self.assertRaises(ValueError):
            new_feature.create(self.root, "ref", "Request a refund")
        with self.assertRaises(ValueError):
            new_feature.create(self.root, "REF", "x" * 101)

    def test_help_is_available(self):
        for script in (
            SCRIPTS / "sw-craft/scripts/leakage.py",
            SCRIPTS / "sw-craft/scripts/card_gen.py",
            SCRIPTS / "sw-craft/scripts/new_feature.py",
        ):
            result = subprocess.run(
                [sys.executable, str(script), "--help"],
                capture_output=True,
                text=True,
                check=True,
                timeout=10,
            )
            self.assertIn("usage", result.stdout.lower())


class TemplateTests(unittest.TestCase):
    def test_feature_template_sections_match_the_library(self):
        from kitlib import frontmatter, markdown, schema

        text = (ROOT / "skills/sw-craft/assets/jira-feature.md").read_text()
        fm, body = frontmatter.split(text)
        self.assertEqual(fm["type"], "feature")
        self.assertEqual([s.name for s in markdown.iter_sections(body)], schema.FEATURE_SECTIONS)

    def test_card_template_is_compact(self):
        text = (ROOT / "skills/sw-craft/assets/summary-card.md").read_text()
        self.assertLessEqual(len(text.splitlines()), 80)


if __name__ == "__main__":
    unittest.main()
