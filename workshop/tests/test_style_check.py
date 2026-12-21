"""style_check.py reads its word lists from agent-style.md and counts no ID digit as a measure."""

import unittest

import style_check


class StyleCheckTests(unittest.TestCase):
    def words(self, text):
        return [(f["kind"], f["word"]) for f in style_check.check_text(text, "x.md")]

    def test_the_lists_come_from_agent_style(self):
        lists = style_check.word_lists(style_check.STYLE.read_text(encoding="utf-8"))
        self.assertIn("should probably", lists["hedge"])
        self.assertIn("to be decided", lists["hedge"])
        self.assertIn("in order to", lists["filler"])
        self.assertIn("normal", lists["vague"])
        self.assertIn("quickly", lists["vague"])

    def test_an_id_digit_is_no_measure_but_a_rule_is(self):
        self.assertEqual(self.words("The page loads fast per AC-001-2."), [("vague", "fast")])
        self.assertEqual(self.words("The page loads fast per NFR-PERF-001."), [])
        self.assertEqual(self.words("The page loads fast, within 2 s."), [])

    def test_quoted_text_and_front_matter_are_skipped(self):
        self.assertEqual(self.words('---\nnote: fast\n---\nShow "fast lane".\n'), [])


if __name__ == "__main__":
    unittest.main()
