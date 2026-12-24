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
        self.path.write_text(text + "".join(f"| {' | '.join(r)} |\n" for r in rules))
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
