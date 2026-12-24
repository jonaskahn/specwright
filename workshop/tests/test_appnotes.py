"""The facts behind the rules: kept in the kit, checked before the foundation is done."""

import tempfile
import unittest
from pathlib import Path

from kitlib import appnotes, foundation

NEXT = {
    "layers": {
        "frontend": {
            "language": "typescript",
            "version": "5.9",
            "framework": "next",
            "framework_version": "15",
        }
    }
}


class Notes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / appnotes.FILE
        self.tooling = foundation.default_tooling(NEXT)

    def write(self, *rules):
        text = appnotes.skeleton("Shop", NEXT, self.tooling)
        text = text.replace("| UNKNOWN |", "| not known |")
        head, pages = text.split("\n## Pages read")
        table = "".join(f"| {' | '.join(r)} |\n" for r in rules)
        self.path.write_text(f"{head.rstrip()}\n{table}\n## Pages read{pages}")
        return appnotes.findings(self.path)

    def test_what_the_stack_says_is_filled_and_the_rest_is_open(self):
        self.path.write_text(appnotes.skeleton("Shop", NEXT, self.tooling))
        facts = appnotes.section(self.path.read_text(), "Facts")
        self.assertEqual(facts.value("Versions", "Answer"), "TypeScript 5.9, Next.js 15")
        self.assertEqual(facts.value("Kind of software", "Answer"), "web app with a user interface")
        found = appnotes.findings(self.path)
        self.assertEqual(len(found), 4)
        self.assertIn('"What a mistake costs" has no answer', "\n".join(found))

    def test_not_known_is_an_answer(self):
        self.assertEqual(self.write(), [])

    def test_a_rule_needs_a_decision_and_a_reason(self):
        good = ("Money in whole cents", "changed: names the unit", "money")
        self.assertEqual(self.write(good), [])
        found = self.write(good, ("Long lists load in parts", "left out", ""))
        self.assertEqual(len(found), 1)
        self.assertIn('rule "Long lists load in parts" has no reason', found[0])
        self.assertIn("needs a decision", self.write(("Cache", "maybe", "speed"))[0])

    def test_each_file_needs_a_page_about_its_version(self):
        files = [{"slug": "typescript", "version": "5.9"}, {"slug": "next", "version": "15.2"}]
        self.write()
        self.assertEqual(len(appnotes.findings(self.path, files)), 2)
        for rows, left in (
            (("ts | typescript | any", "docs | next | 15"), 0),
            (("ts | typescript | 5.9", "docs | next | 16"), 1),
            (("ts | typescript | 5", "docs | next | 15.2"), 0),
        ):
            self.write()
            text = self.path.read_text() + "".join(f"| {r} | 2026-12-24 |\n" for r in rows)
            self.path.write_text(text)
            self.assertEqual(len(appnotes.findings(self.path, files)), left, rows)

    def test_the_report_counts_the_rules_by_decision(self):
        self.write(("a", "added", "x"), ("b", "left out", "y"), ("c", "Added", "z"))
        self.assertEqual(appnotes.counts(self.path), {"added": 2, "left out": 1})

    def test_a_bare_language_is_no_fact_about_the_kind(self):
        profile = {"layers": {"backend": {"language": "go"}}}
        self.assertNotIn("kind", appnotes.known(profile, foundation.default_tooling(profile)))

    def test_the_owner_is_asked_only_what_is_missing(self):
        self.assertEqual([q["key"] for q in appnotes.questions({})], ["cost", "life"])
        saved = {"facts": {"cost": "money paid twice"}}
        self.assertEqual([q["key"] for q in appnotes.questions(saved)], ["life"])
        self.tooling["facts"] = saved["facts"]
        self.assertIn(
            "| What a mistake costs | money paid twice | the owner |",
            appnotes.skeleton("Shop", NEXT, self.tooling),
        )


if __name__ == "__main__":
    unittest.main()
