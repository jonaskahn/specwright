"""Debate record check (sw-craft) and change merge checks (sw-craft)."""

import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "_shared" / "scripts"))
sys.path.insert(0, str(ROOT / "skills" / "sw-craft" / "scripts"))

import debate  # noqa: E402

from kitlib import frontmatter, purpose, review, workspace  # noqa: E402

SPEC = importlib.util.spec_from_file_location(
    "review_cli", ROOT / "skills/sw-craft/scripts/review.py"
)
review_cli = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(review_cli)


def add_rows(record, rows):
    """Put finding rows under the Findings table's separator line."""
    lines = record.read_text().splitlines(keepends=True)
    at = next(i for i, line in enumerate(lines) if line.startswith("| ---")) + 1
    record.write_text("".join([*lines[:at], rows, *lines[at:]]))


FEATURE = (
    "---\nid: FEAT-001\ntype: feature\nstatus: in-review\n---\n\n## Goal\n\nAs a user, I want x.\n"
)


class Debate(unittest.TestCase):
    """One round: a rebutted blocker gets one reply; one that holds goes to the owner."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.feature_doc = self.base / "work/general/FEAT-001/FEAT-001.feature.md"
        self.feature_doc.parent.mkdir(parents=True)
        self.feature_doc.write_text(FEATURE)
        debate.start(self.base, "FEAT-001", "subagent")
        self.record = self.base / "work/general/FEAT-001/review" / "FEAT-001.debate.md"

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, rows):
        add_rows(self.record, rows)

    def test_a_table_without_the_reply_column_is_refused(self):
        text = self.record.read_text()
        text = text.replace(" Reply |\n", "\n", 1).replace(" --- | --- |\n", " --- |\n", 1)
        self.record.write_text(text)
        self.add("| F-1 | critic | blocker | z | AC-001-2 | rebutted | BR-001 says so |\n")
        findings = debate.check(self.base, "FEAT-001")["findings"]
        self.assertIn("the Findings table needs a Reply column; see debate.py start", findings)

    def test_accepted_fix_needs_seal(self):
        self.add("| F-1 | critic | major | x | AC-001-1 | accepted | added AC-001-3 | |\n")
        self.feature_doc.write_text(FEATURE + "\nmore\n")
        self.assertIn("seal", " ".join(debate.check(self.base, "FEAT-001")["findings"]))
        debate.seal(self.base, "FEAT-001")
        self.assertTrue(debate.check(self.base, "FEAT-001")["finalizable"])

    def test_open_blocker_blocks_and_held_blocker_is_a_dispute(self):
        self.add(
            "| F-1 | critic | blocker | y | AC-001-1 | open | Q-001 |\n"
            "| F-2 | critic | blocker | z | AC-001-2 | rebutted | BR-001 says so | holds BR-001 |\n"
        )
        r = debate.check(self.base, "FEAT-001")
        self.assertFalse(r["finalizable"])
        self.assertEqual(len(r["disputes"]), 2)

    def test_one_round_sends_each_rebutted_blocker_to_the_owner(self):
        self.add(
            "| F-1 | critic | blocker | z | AC-001-2 | rebutted | BR-001 says so | holds BR-001 |\n"
            "| F-2 | critic | blocker | w | AC-001-1 | rebutted | BR-001 | withdrawn |\n"
            "| F-3 | critic | major | v | AC-001-1 | rebutted | BR-001 says so | |\n"
        )
        r = debate.check(self.base, "FEAT-001")
        self.assertEqual([d.split(" ")[0] for d in r["disputes"]], ["F-1"])
        self.assertNotIn("Second round", debate.brief(self.base, "FEAT-001").read_text())

    def test_evidence_and_response_required(self):
        self.add("| F-1 | critic | minor | vague | none | rebutted | no | |\n")
        text = " ".join(debate.check(self.base, "FEAT-001")["findings"])
        self.assertIn("no evidence", text)
        self.assertIn("rebuttal needs evidence", text)

    def test_changed_draft_opens_new_round(self):
        debate.seal(self.base, "FEAT-001")
        self.feature_doc.write_text(FEATURE + "\nchanged\n")
        self.assertFalse(debate.check(self.base, "FEAT-001")["finalizable"])
        debate.start(self.base, "FEAT-001", "subagent")
        self.assertIn("Earlier findings", self.record.read_text())
        self.assertEqual(
            debate.check(self.base, "FEAT-001")["findings"],
            ["no findings and no round recorded; run the reviewers"],
        )


class Lenses(unittest.TestCase):
    """Extra reviewers come from what the feature is about, not from a fixed list."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.feature_doc = self.base / "work/general/FEAT-001/FEAT-001.feature.md"
        self.feature_doc.parent.mkdir(parents=True)

    def write(self, body, idea=""):
        head = "---\nid: FEAT-001\ntype: feature\nstatus: in-review\n"
        self.feature_doc.write_text(head + (f"idea: {idea}\n" if idea else "") + "---\n\n" + body)

    def names(self):
        return [row["lens"] for row in debate.lenses(self.base, "FEAT-001")["suggested"]]

    def test_a_plain_feature_gets_no_lens(self):
        self.write("## Goal\n\nAs a reader, I want the list sorted by title.\n")
        found = debate.lenses(self.base, "FEAT-001")
        self.assertEqual((found["suggested"], found["core"]), ([], ["critic"]))

    def test_lenses_follow_the_feature_with_the_lines_that_call_for_them(self):
        self.write(
            "## Goal\n\nAs a customer, I want a refund to my card.\n\n"
            "## Business rules\n\n- A refund over 500 USD needs an admin role.\n"
            "- The payment provider is called once per refund.\n"
        )
        found = debate.lenses(self.base, "FEAT-001")["suggested"]
        self.assertEqual([row["lens"] for row in found][0], "money")
        self.assertIn("security", [row["lens"] for row in found])
        self.assertTrue(
            found[0]["evidence"][0].startswith("work/general/FEAT-001/FEAT-001.feature.md:")
        )

    def test_the_idea_brief_counts_and_a_source_does_not(self):
        self.write("## Goal\n\nAs a nurse, I want the ward list.\n", idea="IDEA-ward")
        self.assertEqual(self.names(), [])
        ideas = self.base / "analysis/ideas"
        ideas.mkdir(parents=True)
        (ideas / "IDEA-ward.md").write_text(
            "---\nid: IDEA-ward\n---\n\nNames hold personal data.\n"
        )
        sources = self.base / "inputs/sources"
        sources.mkdir(parents=True)
        (sources / "SRC-0001--old.md").write_text("payment refund invoice tax\n")
        self.assertEqual(self.names(), ["privacy"])

    def test_at_most_three_are_suggested_and_the_rest_are_listed(self):
        self.write(
            "## Goal\n\nLogin with a password, then pay the invoice.\n\n"
            "The API of the payment provider is called; we migrate old records.\n\n"
            "The page has one button; latency stays under 2 s at peak.\n"
        )
        found = debate.lenses(self.base, "FEAT-001")
        self.assertEqual(len(found["suggested"]), debate.MAX_LENSES)
        self.assertTrue(found["also_seen"])

    def test_chosen_lenses_reach_the_brief_and_the_record(self):
        self.write("## Goal\n\nAs a nurse, I want the ward list.\n")
        text = debate.brief(self.base, "FEAT-001", ["privacy", "domain:clinical"]).read_text()
        self.assertIn("- privacy: Act for the person the data is about", text)
        self.assertIn("- domain:clinical: Act as an expert in clinical", text)
        record = debate.start(self.base, "FEAT-001", "subagent", ["privacy", "domain:clinical"])
        self.assertEqual(
            frontmatter.parse(record.read_text()).fm["lenses"], ["privacy", "domain:clinical"]
        )
        add_rows(
            record, "| 1 | privacy | major | Names shown to all staff | L7 | open | owner | |\n"
        )
        result = debate.check(self.base, "FEAT-001")
        self.assertEqual(
            (result["findings"], result["lenses"]), ([], ["privacy", "domain:clinical"])
        )

    def test_a_finding_from_a_lens_nobody_chose_is_refused(self):
        self.write("## Goal\n\nAs a nurse, I want the ward list.\n")
        record = debate.start(self.base, "FEAT-001", "subagent")
        add_rows(record, "| 1 | money | major | Rounding unclear | L7 | open | owner | |\n")
        self.assertIn("role must be", debate.check(self.base, "FEAT-001")["findings"][0])

    def test_an_unknown_lens_is_refused(self):
        self.write("## Goal\n\nx\n")
        with self.assertRaisesRegex(ValueError, "unknown lens"):
            debate.brief(self.base, "FEAT-001", ["astrology"])


class Replies(unittest.TestCase):
    """One reply on a rebuttal: the reviewer withdraws, or holds with evidence for the owner."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.feature_doc = self.base / "work/general/FEAT-001/FEAT-001.feature.md"
        self.feature_doc.parent.mkdir(parents=True)
        self.feature_doc.write_text(FEATURE)
        self.record = debate.start(self.base, "FEAT-001", "subagent")

    def test_the_record_and_brief_carry_a_reply_column(self):
        self.assertIn(debate.HEADER, self.record.read_text())
        text = debate.brief(self.base, "FEAT-001").read_text()
        self.assertIn(debate.HEADER, text)
        self.assertIn("`withdrawn`", text)

    def test_one_critic_reviews_at_any_depth(self):
        self.assertEqual(debate.ROLES, ("critic",))
        record = frontmatter.parse(self.record.read_text()).fm
        self.assertEqual(record["roles"], ["critic"])

    def test_a_rebutted_blocker_waits_for_the_reply_and_check_fails(self):
        add_rows(
            self.record,
            "| F-1 | critic | blocker | No limit | AC-001-2 | rebutted | BR-001 caps it | |\n"
            "| F-2 | critic | major | Wording | AC-001-1 | rebutted | BR-001 says so | |\n",
        )
        waiting = debate.rebuttals(self.base, "FEAT-001")["waiting"]
        self.assertEqual([(w["id"], w["author"]) for w in waiting], [("F-1", "BR-001 caps it")])
        result = debate.check(self.base, "FEAT-001")
        self.assertFalse(result["finalizable"])
        self.assertIn("critic reviewer has not replied", " ".join(result["findings"]))

    def test_a_withdrawn_reply_closes_the_dispute(self):
        add_rows(
            self.record,
            "| F-1 | critic | blocker | No limit | AC-001-2 | rebutted | BR-001 caps it "
            "| withdrawn |\n",
        )
        result = debate.check(self.base, "FEAT-001")
        self.assertEqual((result["findings"], result["disputes"]), ([], []))
        self.assertTrue(result["finalizable"])
        self.assertEqual(debate.rebuttals(self.base, "FEAT-001")["waiting"], [])

    def test_a_reply_that_holds_needs_evidence_and_goes_to_the_owner(self):
        add_rows(
            self.record,
            "| F-1 | critic | blocker | No limit | AC-001-2 | rebutted | BR-001 caps it "
            "| holds: I disagree |\n",
        )
        self.assertIn(
            "holds needs evidence", " ".join(debate.check(self.base, "FEAT-001")["findings"])
        )
        self.record.write_text(
            self.record.read_text().replace(
                "holds: I disagree", "holds: BR-001 caps reads, not writes"
            )
        )
        result = debate.check(self.base, "FEAT-001")
        self.assertTrue(result["finalizable"])
        self.assertEqual(result["disputes"], ["F-1 (blocker, critic): No limit — owner decides"])

    def test_only_a_rebutted_blocker_gets_a_reply(self):
        add_rows(
            self.record, "| F-1 | critic | major | x | AC-001-1 | rebutted | BR-001 | holds |\n"
        )
        self.assertIn("only a rebutted", " ".join(debate.check(self.base, "FEAT-001")["findings"]))
        add_rows(
            self.record, "| F-2 | critic | blocker | y | AC-001-1 | rebutted | BR-001 | maybe |\n"
        )
        self.assertIn(
            "F-2: Reply must start", " ".join(debate.check(self.base, "FEAT-001")["findings"])
        )

    def test_the_pack_leads_with_the_goal_and_the_choices_to_check(self):
        feature = next(self.base.rglob("FEAT-001.feature.md"))
        text = feature.read_text(encoding="utf-8")
        chosen = "## Check before you accept\n\n- The request day fixes the amount.\n\n"
        feature.write_text(f"{text.rstrip()}\n\n{chosen}", encoding="utf-8")
        pack = debate.pack(self.base, "FEAT-001").read_text(encoding="utf-8")
        self.assertLess(pack.index("The request day fixes"), pack.index("Not yet reviewed"))

    def test_the_pack_shows_both_sides_of_a_held_finding(self):
        add_rows(
            self.record,
            "| F-1 | critic | blocker | No limit | AC-001-2 | rebutted | BR-001 caps it "
            "| holds: BR-001 caps reads only |\n"
            "| F-2 | critic | major | No test data | AC-001-1 | open | owner | |\n",
        )
        text = debate.pack(self.base, "FEAT-001").read_text()
        self.assertIn("## Disputes for you to decide", text)
        self.assertIn("### F-1 (blocker, critic): No limit", text)
        self.assertIn("- Reviewer: holds: BR-001 caps reads only", text)
        self.assertIn("- Author: BR-001 caps it", text)
        self.assertIn("- F-2 (major, critic): No test data — owner", text)
        self.assertNotIn("- F-1 (blocker", text)


class Personas(unittest.TestCase):
    """A persona reviewer is one of the People the agreed idea brief names, and nobody else."""

    BRIEF = (
        "---\nid: IDEA-ward\ntype: idea\n---\n\n## Purpose card\n\nNurses see the ward.\n\n"
        "## People\n\n- **Ward nurse** — checks the list on a shared tablet each shift.\n"
        "- Night porter: moves patients, reads the list on a phone.\n\n"
        "| Who | Context |\n|---|---|\n| Bed manager | desk PC, every hour |\n\n"
        "## Today\n\nPaper lists.\n"
    )

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        feature = self.base / "work/general/FEAT-001/FEAT-001.feature.md"
        feature.parent.mkdir(parents=True)
        feature.write_text(
            "---\nid: FEAT-001\ntype: feature\nstatus: in-review\nidea: IDEA-ward\n---\n\n"
            "## Goal\n\nAs a nurse, I want the ward list.\n"
        )
        self.idea = self.base / "analysis/ideas/IDEA-ward.md"
        self.idea.parent.mkdir(parents=True)

    def agree(self, text=None):
        text = text or self.BRIEF
        agreed = f"{purpose.purpose_hash(text)} | 2026-12-17 | human"
        self.idea.write_text(frontmatter.update(text, {purpose.FIELD: agreed}))

    def test_lenses_lists_the_people_of_the_agreed_brief_as_personas(self):
        self.idea.write_text(self.BRIEF)
        self.assertEqual(debate.lenses(self.base, "FEAT-001")["personas"], [])
        self.agree()
        found = debate.lenses(self.base, "FEAT-001")
        self.assertEqual(
            [p["lens"] for p in found["personas"]],
            ["persona:ward-nurse", "persona:night-porter", "persona:bed-manager"],
        )
        self.assertIn("shared tablet", found["personas"][0]["who"])
        self.assertEqual(found["max_personas"], debate.MAX_PERSONAS)

    def test_a_persona_from_the_brief_reaches_the_brief_and_the_record(self):
        self.agree()
        text = debate.brief(self.base, "FEAT-001", ["persona:Ward Nurse"]).read_text()
        self.assertIn("- persona:ward-nurse: Act as ward nurse (the idea brief:", text)
        self.assertIn("what they do today instead", text)
        record = debate.start(self.base, "FEAT-001", "subagent", ["persona:ward-nurse"])
        self.assertEqual(frontmatter.parse(record.read_text()).fm["lenses"], ["persona:ward-nurse"])

    def test_a_persona_the_brief_does_not_name_is_refused(self):
        self.agree()
        with self.assertRaisesRegex(ValueError, "unknown persona 'persona:surgeon'"):
            debate.brief(self.base, "FEAT-001", ["persona:surgeon"])
        with self.assertRaisesRegex(ValueError, "unknown persona"):
            debate.start(self.base, "FEAT-001", "subagent", ["persona:surgeon"])

    def test_no_persona_without_an_agreed_brief(self):
        self.idea.write_text(self.BRIEF)
        with self.assertRaisesRegex(ValueError, "no agreed idea brief"):
            debate.brief(self.base, "FEAT-001", ["persona:ward-nurse"])
        self.agree()
        self.idea.write_text(self.idea.read_text() + "\nEdited after the agreement.\n")
        with self.assertRaisesRegex(ValueError, "unknown persona"):
            debate.brief(self.base, "FEAT-001", ["persona:ward-nurse"])

    def test_two_personas_at_most_and_they_do_not_count_as_lenses(self):
        self.agree()
        lenses = ["security", "privacy", "data", "persona:ward-nurse", "persona:night-porter"]
        self.assertEqual(
            debate.check_lenses(lenses, debate.people(self.base, {"idea": "IDEA-ward"})), lenses
        )
        with self.assertRaisesRegex(ValueError, "at most 2 personas"):
            debate.brief(self.base, "FEAT-001", [*lenses, "persona:bed-manager"])

    def test_three_lenses_at_most(self):
        with self.assertRaisesRegex(ValueError, "at most 3 lenses"):
            debate.brief(self.base, "FEAT-001", ["security", "privacy", "data", "money"])

    def test_check_refuses_a_record_over_the_caps(self):
        self.agree()
        record = debate.start(self.base, "FEAT-001", "subagent", ["security"])
        record.write_text(
            record.read_text().replace(
                "lenses: [security]", "lenses: [security, privacy, data, money]"
            )
        )
        debate.seal(self.base, "FEAT-001")
        result = debate.check(self.base, "FEAT-001")
        self.assertFalse(result["finalizable"])
        self.assertIn("lenses: at most 3 lenses", " ".join(result["findings"]))

    def test_a_persona_finding_names_the_persona_in_the_role_column(self):
        self.agree()
        record = debate.start(self.base, "FEAT-001", "subagent", ["persona:night-porter"])
        add_rows(
            record, "| 1 | persona:night-porter | major | Tiny text | AC-001-1 | open | owner |\n"
        )
        self.assertEqual(debate.check(self.base, "FEAT-001")["findings"], [])


class FormalReviewGate(unittest.TestCase):
    def test_verify_is_read_only_and_promote_requires_debate(self):
        with tempfile.TemporaryDirectory() as tmp:
            draft = Path(tmp) / "FEAT-001.feature.md"
            draft.write_text(FEATURE)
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
                patch.object(review_cli, "_require_debate", return_value=None) as gate,
            ):
                self.assertEqual(review_cli.main(["verify", *flags]), 0)
                gate.assert_not_called()
                self.assertEqual(draft.read_text(), FEATURE)
                gate.side_effect = review.ApprovalError("independent review required")
                self.assertEqual(review_cli.main(["promote", *flags]), 2)
                self.assertEqual(draft.read_text(), FEATURE)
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
        self.assertIn("v1", done.stdout)


@unittest.skipUnless(shutil.which("git"), "git needed")
class PromotionDebateGate(unittest.TestCase):
    """`review.py promote` obeys the same independent-review gate as `accept`."""

    key = "REF:FEAT-001"
    feature_text = (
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
        )
        self.draft = self.root / "work/general/FEAT-001/FEAT-001.feature.md"
        self.draft.parent.mkdir(parents=True, exist_ok=True)
        self.draft.write_text(self.feature_text)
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


@unittest.skipUnless(shutil.which("git"), "git needed")
class LightCriticGate(unittest.TestCase):
    """At light depth one critic reviews each feature; accept waits for it or a recorded reason."""

    feature_text = PromotionDebateGate.feature_text

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / ".specwright"
        workspace.init(
            self.root,
            "flat",
            "REF",
            "Refunds",
            governance={"depth": "light"},
        )
        self.draft = self.root / "work/general/FEAT-001/FEAT-001.feature.md"
        self.draft.parent.mkdir(parents=True, exist_ok=True)
        self.draft.write_text(self.feature_text)

    def accept(self, *extra):
        return subprocess.run(
            [
                sys.executable,
                str(ROOT / "skills/sw-craft/scripts/review.py"),
                "accept",
                "--draft",
                str(self.draft),
                "--scope-id",
                "REF:FEAT-001",
                "--manifest",
                str(self.root / "project.yaml"),
                "--by",
                "human",
                *extra,
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )

    def test_light_depth_runs_one_critic(self):
        text = debate.brief(self.root, "FEAT-001").read_text()
        self.assertIn("- critic: Find ambiguity", text)
        self.assertNotIn("- builder:", text)
        record = debate.start(self.root, "FEAT-001", "subagent")
        self.assertEqual(frontmatter.parse(record.read_text()).fm["roles"], ["critic"])
        add_rows(record, "| 1 | builder | minor | x | AC-001-1 | accepted | fixed | |\n")
        self.assertIn("role must be critic", debate.check(self.root, "FEAT-001")["findings"][0])

    def test_accept_refuses_until_the_critic_review_passes(self):
        before = self.draft.read_text()
        done = self.accept()
        self.assertEqual(done.returncode, 2)
        self.assertIn("run one critic", done.stderr)
        self.assertEqual(self.draft.read_text(), before)
        record = debate.start(self.root, "FEAT-001", "subagent")
        add_rows(record, "| 1 | critic | blocker | Vague | AC-001-1 | open | Q-001 | |\n")
        debate.seal(self.root, "FEAT-001")
        self.assertIn("not finalizable", self.accept().stderr)
        record.write_text(record.read_text().replace("| open | Q-001 |", "| accepted | fixed |"))
        debate.seal(self.root, "FEAT-001")
        self.assertIsNone(review_cli._require_debate(self.gate_args()))

    def gate_args(self, skip=None):
        return SimpleNamespace(draft=self.draft, scope_id="REF:FEAT-001", skip_debate=skip)

    def test_a_recorded_skip_reason_replaces_the_critic(self):
        with self.assertRaisesRegex(review.ApprovalError, "run one critic"):
            review_cli._require_debate(self.gate_args())
        note = review_cli._require_debate(self.gate_args("one-line copy change"))
        self.assertEqual(note, "Skipped by the owner before finalize: one-line copy change")


if __name__ == "__main__":
    unittest.main()
