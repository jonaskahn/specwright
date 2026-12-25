"""The review of the built screens: nothing is right in advance, the owner picks, one re-check."""

import json
import tempfile
import unittest
from pathlib import Path

from kitlib import designflow, designreview, plan_doc

FEAT = "FEAT-001"
SCREENS = ["Refund form", "Home"]


def difference(verdict="screen", screen="Refund form", **more):
    row = {
        "screen": screen,
        "what": "the total stands under the button",
        "proof": "#total top 412 px, button top 360 px at 390 px",
        "verdict": verdict,
        "fix": "move the total above the button",
        "reason": "the button keeps its place on every page" if verdict == "fine" else "",
    }
    return {**row, **more}


def report(*differences, round_=1, screens=SCREENS):
    seen = [
        {"screen": s, "seen": f"http://localhost:3000/{n}, 390 px"} for n, s in enumerate(screens)
    ]
    return {
        "status": "done",
        "skill": "design-engine",
        "round": round_,
        "checks": "88/100",
        "reviewed": seen,
        "differences": list(differences),
    }


class RecordTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.doc = self.base / "work/general/FEAT-001/FEAT-001.feature.md"
        self.doc.parent.mkdir(parents=True)
        self.doc.write_text("---\nid: FEAT-001\ndesign: confirmed\n---\n\n## Goal\n\nx\n")

    def take(self, *rows, round_=1, screens=SCREENS, cover=SCREENS):
        data = report(*rows, round_=round_, screens=screens)
        return designreview.take(self.base, FEAT, None, data, SCREENS, cover)

    def record(self):
        return designreview.load(self.base, FEAT)

    def decide(self, *picks, tokens=()):
        record = self.record()
        designreview.decide(self.base, record, list(picks))
        designreview.approve_tokens(self.base, record, list(tokens))
        designreview.save(self.base, FEAT, None, record)

    def waits(self):
        return designreview.waits(self.base, FEAT)

    def test_no_review_is_open_and_a_clean_one_is_settled(self):
        self.assertIn("start the app", self.waits()[0])
        self.assertEqual(self.take()[0], [])
        self.assertEqual(self.waits(), [])
        self.assertEqual(designreview.summary(self.record()), "design review: no difference")

    def test_every_screen_is_seen_running(self):
        findings, record = self.take(screens=["Home"])
        self.assertIsNone(record)
        self.assertEqual(findings, ["the running screen Refund form was not looked at"])
        data = {**report(), "reviewed": [{"screen": "Home", "seen": ""}]}
        findings, _ = designreview.take(self.base, FEAT, None, data, SCREENS, SCREENS)
        self.assertIn("seen running", findings[0])
        self.assertIsNone(self.record())

    def test_a_difference_needs_a_verdict_a_proof_and_a_fix_or_a_reason(self):
        for change, words in (
            ({"verdict": "ugly"}, "verdict is 'ugly'"),
            ({"proof": " "}, "proof is empty"),
            ({"fix": ""}, "fix is empty"),
            ({"verdict": "fine", "reason": ""}, "needs its reason"),
            ({"screen": "Admin"}, "not one of the reviewed screens"),
            ({"token": "colors.primary"}, "affects lists every screen"),
        ):
            findings, _ = self.take({**difference(), **change})
            self.assertTrue(any(words in f for f in findings), (words, findings))

    def test_a_kept_difference_needs_no_recheck(self):
        self.take(difference(), difference("fine", what="the title is centred"))
        self.assertIn("the owner picks for D1.", self.waits()[0])
        with self.assertRaisesRegex(ValueError, "needs the owner's reason"):
            self.decide("D1=keep")
        self.decide("D1=keep:the table is long, the total stays below")
        self.assertEqual(self.waits(), [])
        self.assertEqual(
            [d["reason"][:9] for d in designreview.kept(self.base, FEAT)],
            ["the table", "the butto"],
        )

    def test_the_owner_may_overrule_a_verdict(self):
        self.take(difference("fine"))
        self.assertEqual(self.waits(), [])
        self.decide("D1=screen")
        self.assertIn("change the code for D1", self.waits()[0])

    def test_yes_takes_every_verdict_but_never_a_token(self):
        token = difference("design", token="colors.primary", affects=["Refund form", "Home"])
        self.take(difference(), token)
        self.decide("yes")
        self.assertIn("D2 changes a shared token", self.waits()[0])
        self.assertIsNone(designreview.redesign_notes(self.record()))
        self.decide(tokens=["D2"])
        notes = designreview.redesign_notes(self.record())
        self.assertIn("said yes to changing colors.primary", notes)
        self.assertNotIn("Home: ", notes)

    def test_the_design_is_confirmed_before_the_recheck(self):
        self.take(difference("both"))
        self.decide("yes")
        designflow.update(self.base, FEAT, {"design": "redesign"})
        self.assertIn("the design first", self.waits()[0])
        self.assertIn("re-check the changed screens once", self.waits()[1])
        with self.assertRaisesRegex(ValueError, "the design first"):
            designreview.next_round(self.base, FEAT)
        designflow.update(self.base, FEAT, {"design": "confirmed"})
        self.assertEqual(designreview.next_round(self.base, FEAT), 2)

    def test_the_recheck_looks_at_the_changed_screens_only(self):
        self.take(difference(), difference("fine", screen="Home"))
        self.decide("D1=screen")
        self.assertEqual(designreview.recheck_screens(self.record(), SCREENS), ["Refund form"])
        token = difference("design", token="colors.primary", affects=["Home"])
        record = {"differences": [{"id": "D1", "decision": "design", "token_yes": "x", **token}]}
        self.assertEqual(designreview.recheck_screens(record, SCREENS), SCREENS)

    def test_one_review_one_recheck_then_the_owner(self):
        self.take(difference(), difference("fine"))
        self.decide("yes")
        findings, _ = self.take(round_=2)
        self.assertIn("D1: say whether it is settled", findings[0])
        back = {"id": "D1", "settled": False, "proof": "#total top 380 px"}
        self.assertEqual(self.take(back, round_=2)[0], [])
        self.assertIn("the owner picks for D1.", self.waits()[0])
        self.decide("D1=screen")
        self.assertIn("the re-check is done, D1", self.waits()[0])
        with self.assertRaises(ValueError):
            designreview.next_round(self.base, FEAT)
        record = self.record()
        designreview.prove(record, "D1", "#total top 300 px")
        designreview.save(self.base, FEAT, None, record)
        self.assertEqual(self.waits(), [])
        self.assertEqual(designreview.summary(self.record()), "design review: 1 fixed, 1 kept")

    def test_a_saved_result_is_not_taken_twice(self):
        self.take(difference())
        self.decide("yes")
        self.assertIn("this is round 2", self.take(difference())[0][0])

    def test_a_skip_needs_a_reason_and_no_review(self):
        with self.assertRaisesRegex(ValueError, "needs --reason"):
            designreview.skip(self.base, FEAT, None, " ")
        designreview.skip(self.base, FEAT, None, "no emulator here")
        self.assertEqual(self.waits(), [])
        self.assertIn("no emulator here", designreview.summary(self.record()))
        self.take(difference())
        with self.assertRaisesRegex(ValueError, "settle its differences"):
            designreview.skip(self.base, FEAT, None, "too late")

    def test_a_screen_task_that_starts_again_asks_for_another_look(self):
        self.assertFalse(designreview.reopen(self.base, FEAT, "TASK-001-1"))
        self.take()
        self.assertTrue(designreview.reopen(self.base, FEAT, "TASK-001-1"))
        self.assertIn("TASK-001-1 changed since the review", self.waits()[0])
        self.assertEqual(self.take(round_=2)[0], [])
        self.assertEqual(self.waits(), [])


class LineTests(unittest.TestCase):
    def plan(self, line):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "p.plan.md"
        path.write_text(f"---\nfeat: FEAT-001\n---\n\n## Feature DoD\n\n- Gate green.\n{line}\n")
        return plan_doc.parse(path)

    def test_the_line_makes_the_rule(self):
        self.assertFalse(designreview.required(self.plan("")))
        self.assertFalse(designreview.required(None))
        self.assertTrue(designreview.required(self.plan(designreview.dod_line("design-engine"))))
        none = self.plan("- Design review: None — no task changes a screen")
        self.assertFalse(designreview.required(none))
        self.assertIsNotNone(designreview.value(none))

    def test_a_broken_record_is_named(self):
        with tempfile.TemporaryDirectory() as folder:
            path = designreview.record_path(Path(folder), FEAT)
            path.parent.mkdir(parents=True)
            path.write_text("{")
            with self.assertRaisesRegex(ValueError, "review.json is not valid JSON"):
                designreview.load(Path(folder), FEAT)
            path.write_text(json.dumps([]))
            with self.assertRaisesRegex(ValueError, "holds no review"):
                designreview.load(Path(folder), FEAT)


if __name__ == "__main__":
    unittest.main()
