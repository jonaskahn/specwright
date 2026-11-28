"""Debate record check (sw-craft) and change merge checks (sw-craft)."""

import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "_shared" / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "sw-craft" / "scripts"))

import debate  # noqa: E402

from kitlib import frontmatter, review, workspace  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "review_cli", ROOT / "skills/sw-craft/scripts/review.py"
)
review_cli = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(review_cli)

STORY = (
    "---\nid: FEAT-001\ntype: feature\nstatus: in-review\n---\n\n## Goal\n\nAs a user, I want x.\n"
)


class Debate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.story = self.base / "features/FEAT-001/FEAT-001.story.md"
        self.story.parent.mkdir(parents=True)
        self.story.write_text(STORY)
        debate.start(self.base, "FEAT-001", "subagent")
        self.record = self.base / "features/FEAT-001/review" / "FEAT-001.debate.md"

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, rows):
        t = self.record.read_text()
        t = t.replace(
            "| --- | --- | --- | --- | --- | --- | --- |\n",
            "| --- | --- | --- | --- | --- | --- | --- |\n" + rows,
        )
        self.record.write_text(t)

    def test_accepted_fix_needs_seal(self):
        self.add("| F-1 | builder | major | x | AC-001-1 | accepted | added AC-001-3 |\n")
        self.story.write_text(STORY + "\nmore\n")
        self.assertIn("seal", " ".join(debate.check(self.base, "FEAT-001")["findings"]))
        debate.seal(self.base, "FEAT-001")
        self.assertTrue(debate.check(self.base, "FEAT-001")["finalizable"])

    def test_open_blocker_blocks_and_held_major_is_a_dispute(self):
        self.add(
            "| F-1 | critic | blocker | y | AC-001-1 | open | Q-001 |\n"
            "| F-2 | tester | major | z | AC-001-2 | rebutted | BR-001 says so · holds |\n"
        )
        r = debate.check(self.base, "FEAT-001")
        self.assertFalse(r["finalizable"])
        self.assertEqual(len(r["disputes"]), 2)

    def test_evidence_and_response_required(self):
        self.add("| F-1 | critic | minor | vague | none | rebutted | no |\n")
        text = " ".join(debate.check(self.base, "FEAT-001")["findings"])
        self.assertIn("no evidence", text)
        self.assertIn("rebuttal needs evidence", text)

    def test_changed_draft_opens_new_round(self):
        debate.seal(self.base, "FEAT-001")
        self.story.write_text(STORY + "\nchanged\n")
        self.assertFalse(debate.check(self.base, "FEAT-001")["finalizable"])
        debate.start(self.base, "FEAT-001", "subagent")
        self.assertIn("Earlier findings", self.record.read_text())
        self.assertEqual(
            debate.check(self.base, "FEAT-001")["findings"],
            ["no findings and no round recorded; run the reviewers"],
        )


class FormalReviewGate(unittest.TestCase):
    def test_verify_is_read_only_and_promote_requires_debate(self):
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "FEAT-001.story.md"
            draft.write_text(STORY)
            flags = [
                "--draft",
                str(draft),
                "--scope-id",
                "REF",
                "--manifest",
                str(Path(tmp) / "manifest.json"),
                "--author",
                "owner",
                "--role",
                "owner",
                "--name",
                "Owner",
                "--url",
                "https://example.invalid/approval",
                "--kind",
                "comment",
            ]
            # Evidence verification is isolated here; these assertions cover CLI write routing.
            flags[flags.index("--kind") + 1] = sorted(review.KINDS)[0]
            with (
                patch.object(review_cli.review, "verify_evidence", return_value={}),
                patch.object(review_cli.review, "promote", return_value="promoted\n"),
                patch.object(review_cli, "_require_debate") as gate,
            ):
                self.assertEqual(review_cli.main(["verify", *flags]), 0)
                gate.assert_not_called()
                self.assertEqual(draft.read_text(), STORY)
                gate.side_effect = review.ApprovalError("independent review required")
                self.assertEqual(review_cli.main(["promote", *flags]), 2)
                self.assertEqual(draft.read_text(), STORY)
                gate.side_effect = None
                self.assertEqual(review_cli.main(["promote", *flags]), 0)
                self.assertEqual(draft.read_text(), "promoted\n")


@unittest.skipUnless(shutil.which("git"), "git needed")
class MergeCli(unittest.TestCase):
    def test_help_runs(self):
        done = subprocess.run(
            [sys.executable, str(ROOT / "skills/sw-craft/scripts/merge.py"), "--help"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(done.returncode, 0)
        self.assertIn("finish", done.stdout)


@unittest.skipUnless(shutil.which("git"), "git needed")
class PromotionDebateGate(unittest.TestCase):
    """`review.py promote` obeys the same independent-review gate as `accept`."""

    key = "REF:FEAT-001"
    story_text = (
        "---\nid: FEAT-001\ntype: feature\nscope: REF\nstatus: in-review\n---\n\n"
        "## Goal\n\nAs a user, I want x.\n"
    )

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / ".specwright"
        workspace.init(
            self.root,
            "flat",
            "REF",
            "Refunds",
            approvers=[{"role": "PO", "name": "Lan", "account_id": "712020:aa11"}],
            governance={"signoff": "required"},
        )
        self.draft = self.root / "features/FEAT-001/FEAT-001.story.md"
        self.draft.parent.mkdir(parents=True, exist_ok=True)
        self.draft.write_text(self.story_text)
        self.manifest = self.root / "project.yaml"

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "skills/sw-craft/scripts/review.py"), *args],
            capture_output=True,
            text=True,
            timeout=60,
        )

    def evidence_args(self):
        return [
            "--draft",
            str(self.draft),
            "--scope-id",
            self.key,
            "--manifest",
            str(self.manifest),
            "--author",
            "712020:aa11",
            "--role",
            "PO",
            "--name",
            "Lan",
            "--url",
            "https://example.test/c/1",
            "--kind",
            "comment",
            "--body",
            review.marker_for(self.draft.read_text(), self.key),
        ]

    def test_promote_refuses_without_a_passing_debate_or_a_recorded_reason(self):
        before = self.draft.read_text()
        done = self.run_cli("promote", *self.evidence_args())
        self.assertEqual(done.returncode, 2)
        self.assertIn("not finalizable", done.stderr)
        self.assertEqual(self.draft.read_text(), before)

    def test_promote_runs_when_the_owner_records_a_skip_reason(self):
        done = self.run_cli("promote", *self.evidence_args(), "--skip-debate", "owner decided")
        self.assertEqual(done.returncode, 0, done.stderr)
        fm, _ = frontmatter.split(self.draft.read_text())
        self.assertEqual(fm["status"], "ready-to-publish")
        record = self.draft.parent / "review/FEAT-001.debate.md"
        self.assertIn("owner decided", record.read_text(encoding="utf-8"))

    def test_promote_runs_on_a_passing_debate(self):
        base = self.root
        debate.start(base, "FEAT-001", "subagent")
        debate.seal(base, "FEAT-001")
        self.assertTrue(debate.check(base, "FEAT-001")["finalizable"])
        done = self.run_cli("promote", *self.evidence_args())
        self.assertEqual(done.returncode, 0, done.stderr)
        fm, _ = frontmatter.split(self.draft.read_text())
        self.assertEqual(fm["status"], "ready-to-publish")

    def test_verify_stays_read_only(self):
        before = self.draft.read_text()
        done = self.run_cli("verify", *self.evidence_args())
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.draft.read_text(), before)
        self.assertFalse((self.draft.parent / "review/FEAT-001.debate.md").exists())


if __name__ == "__main__":
    unittest.main()
