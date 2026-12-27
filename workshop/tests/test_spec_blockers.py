"""A reserved feature keeps its name; an unanswered blocking question stops entry into review."""

import importlib.util
import subprocess
import sys
from pathlib import Path

from kitlib import blockers, frontmatter, lifecycle, rtm, schema
from tests.support import put
from tests.test_workflow import WorkflowTestCase

SCRIPT = Path(__file__).resolve().parents[2] / "skills/sw-craft/scripts/new_feature.py"
spec = importlib.util.spec_from_file_location("new_feature_blockers", SCRIPT)
new_feature = importlib.util.module_from_spec(spec)
spec.loader.exec_module(new_feature)


class BlockerTests(WorkflowTestCase):
    def setUp(self):
        super().setUp()
        self.draft.write_text(frontmatter.update(self.draft.read_text(), {"status": "draft"}))

    def question(self, ident="Q-001", **extra):
        fm = {
            "id": ident,
            "type": "q",
            "scope": "REF",
            "title": "Which window applies",
            "aliases": [],
            "status": "open",
            "affects": ["FEAT-001"],
        }
        fm.update(extra)
        put(self.base / f"records/questions/{ident}.md", frontmatter.render(fm, "# Q\n"))

    def reserve(self, ident="FEAT-002", **cells):
        values = {"Kind": "feature", "Title": "Decide a refund", "State": "reserved"}
        values.update(cells)
        rtm.registry_upsert(
            self.base / ".metadata/id-registry.md", f"REF:{ident}", values, "sw-craft"
        )

    # ---- blocking questions

    def test_only_open_blocking_questions_that_name_the_feature_count(self):
        self.question("Q-001")
        self.question("Q-002", blocking=False)
        self.question("Q-003", status="answered")
        self.question("Q-004", affects=["FEAT-002"])
        self.question("Q-005", status="proposed")
        found = blockers.blocking_questions(self.base, "REF", "FEAT-001")
        self.assertEqual([q for q, _ in found], ["Q-001", "Q-005"])

    def test_submitting_for_review_is_refused_until_business_questions_are_answered(self):
        self.question()
        with self.assertRaisesRegex(ValueError, "open questions are unanswered: Q-001"):
            lifecycle.transition(self.base, "REF:FEAT-001", "submit-review")
        self.question(status="answered")
        preview = lifecycle.transition(self.base, "REF:FEAT-001", "submit-review")
        self.assertIn("confirm", preview)

    def test_a_non_blocking_business_question_still_stops_review(self):
        self.question(blocking=False)
        with self.assertRaisesRegex(ValueError, "open questions are unanswered: Q-001"):
            lifecycle.transition(self.base, "REF:FEAT-001", "submit-review")

    def test_a_dev_stage_question_may_wait_for_forge_even_when_it_blocks(self):
        self.question(stage="dev")
        self.assertIn("confirm", lifecycle.transition(self.base, "REF:FEAT-001", "submit-review"))
        self.assertEqual(
            [q for q, _ in blockers.blocking_questions(self.base, "REF", "FEAT-001")], ["Q-001"]
        )

    def test_open_questions_split_by_stage_and_ignore_answered_ones(self):
        self.question("Q-001")
        self.question("Q-002", stage="dev")
        self.question("Q-003", blocking=False)
        self.question("Q-004", status="answered")

        def found(stage):
            return [q for q, _ in blockers.open_questions(self.base, "REF", "FEAT-001", stage)]

        self.assertEqual(found("spec"), ["Q-001", "Q-003"])
        self.assertEqual(found("dev"), ["Q-002"])
        self.assertEqual(found(None), ["Q-001", "Q-002", "Q-003"])
        with self.assertRaises(ValueError):
            blockers.open_questions(self.base, "REF", "FEAT-001", "later")

    # ---- reserved features

    def test_a_reserved_feature_is_specified_under_its_own_id_title_and_aliases(self):
        self.reserve(Aliases="LEG-200|payout-flow")
        kept = self.base / "work/general/FEAT-002/.gitkeep"
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text("")
        path = new_feature.create(self.base, "REF", "", reserved="FEAT-002")
        self.assertFalse(kept.exists(), "the feature holds its folder now")
        self.assertEqual(path.name, "FEAT-002.feature.md")
        fm = frontmatter.parse(path.read_text()).fm
        self.assertEqual(fm["title"], "Decide a refund")
        self.assertEqual(fm["aliases"], ["LEG-200", "payout-flow"])
        self.assertEqual(fm["id"], "FEAT-002")

    def test_only_a_live_reserved_feature_without_a_feature_can_be_specified(self):
        self.reserve("FEAT-003", State="withdrawn")
        for bad in ("FEAT-009", "FEAT-001", "FEAT-003", "FEATURE-2"):
            with self.assertRaises(ValueError, msg=bad):
                new_feature.create(self.base, "REF", "x", reserved=bad)

    def test_the_command_line_warns_about_blocking_questions_but_still_creates_the_draft(self):
        self.reserve()
        self.question("Q-001", affects=["FEAT-002"])
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--scope-root",
                str(self.base),
                "--scope",
                "REF",
                "--reserved",
                "FEAT-002",
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.base / "work/general/FEAT-002/FEAT-002.feature.md").is_file())
        self.assertIn("blocking question Q-001 is open", result.stderr)
        none = subprocess.run(
            [sys.executable, str(SCRIPT), "--scope-root", str(self.base), "--scope", "REF"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(none.returncode, 1)
        self.assertEqual(schema.OPEN_Q, {"proposed", "candidate", "open"})
