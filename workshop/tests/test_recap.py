"""Recaps: each file says what it holds, and one call answers where a feature stands."""

import importlib.util
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import chain, frontmatter, hashing, recap
from tests import test_increment

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "workshop/fixtures/refund/after-spec"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cli = load("recap_cli", ROOT / "skills/_shared/scripts/recap.py")
sys.path.insert(0, str(ROOT / "skills/sw-craft/scripts"))
to_md = load("recap_to_md", ROOT / "skills/sw-craft/scripts/to_md.py")


class FeatureRecap(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "ws"
        shutil.copytree(FIXTURE, self.root)
        self.feature_doc = self.root / "work/general/FEAT-001/FEAT-001.feature.md"

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main([*argv, "--cwd", str(self.root)])
        return code, out.getvalue(), err.getvalue()

    def test_a_feature_recap_holds_its_counts(self):
        found = recap.build(self.feature_doc)
        self.assertNotIn("summary", found, "no text is lifted from the body")
        self.assertNotIn("brief", found, "the brief is written by the agent, not extracted")
        self.assertEqual((found["criteria"], found["rules"], found["edge_cases"]), (2, 1, 1))
        self.assertEqual(found["questions"], ["Q-001"])

    def test_stamping_is_idempotent_and_never_touches_the_body(self):
        before = self.feature_doc.read_text()
        self.assertTrue(recap.stamp(self.feature_doc))
        after = self.feature_doc.read_text()
        self.assertEqual(hashing.draft_hash(after), hashing.draft_hash(before), "accepts hold")
        self.assertEqual(frontmatter.parse(after).body, frontmatter.parse(before).body)
        self.assertFalse(recap.stamp(self.feature_doc), "a second stamp writes nothing")

    def test_a_stale_recap_is_rebuilt_on_read(self):
        recap.stamp(self.feature_doc)
        self.feature_doc.write_text(
            self.feature_doc.read_text().replace(
                "### AC-001-2", "### AC-001-3 — Third\nx\n\n### AC-001-2"
            )
        )
        self.assertEqual(recap.read(self.feature_doc)["criteria"], 3)

    def test_feature_and_group_answer_in_one_call(self):
        code, out, _ = self.run_cli("feature", "FEAT-001", "--format", "json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(
            (data["feature"], data["status"], data["group"]), ("FEAT-001", "in-review", "general")
        )
        self.assertEqual(data["questions"], {"Q-001": "open"})
        code, out, _ = self.run_cli("group", "general")
        self.assertIn("- FEAT-001 · Submit a refund request · in-review · tasks: 0 · plans: 0", out)
        code, out, _ = self.run_cli("stamp", "--all", "--format", "json")
        self.assertEqual(len(json.loads(out)["stamped"]), 2)
        self.assertIn("recap:", self.feature_doc.read_text())

    def test_the_brief_is_written_kept_and_goes_stale(self):
        text = "Lets a customer ask for a refund online and track it until money is back."
        code, out, err = self.run_cli(
            "brief", "work/general/FEAT-001/FEAT-001.feature.md", "--text", text
        )
        self.assertEqual(code, 0, err)
        before = self.feature_doc.read_text()
        self.assertEqual(recap.read(self.feature_doc)["brief"], text)
        self.assertEqual(recap.brief_state(self.feature_doc), "current")
        recap.stamp(self.feature_doc)
        self.assertEqual(recap.read(self.feature_doc)["brief"], text, "a stamp keeps the brief")
        self.assertEqual(
            hashing.draft_hash(self.feature_doc.read_text()), hashing.draft_hash(before)
        )
        self.feature_doc.write_text(
            before.replace("### AC-001-2", "### AC-001-3 — Third\nx\n\n### AC-001-2")
        )
        self.assertEqual(recap.brief_state(self.feature_doc), "stale")
        self.assertEqual(recap.read(self.feature_doc)["brief"], text, "kept on a rebuild")
        due = recap.briefs_due(self.root)
        self.assertIn({"file": "work/general/FEAT-001/FEAT-001.feature.md", "state": "stale"}, due)
        code, _, err = self.run_cli(
            "brief", "work/general/FEAT-001/FEAT-001.feature.md", "--confirm"
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(recap.brief_state(self.feature_doc), "current")
        code, out, _ = self.run_cli("group", "general")
        self.assertIn(text, out)

    def test_only_features_and_plans_are_asked_for_a_brief(self):
        legacy = self.root / "work/general/FEAT-001/FEAT-001.tasks.md"
        legacy.write_text("---\nid: FEAT-001\ntype: tasks\n---\n\n## TASK-001-1 — Build it\n")
        due = {row["file"] for row in recap.briefs_due(self.root)}
        self.assertIn("work/general/FEAT-001/FEAT-001.feature.md", due)
        self.assertNotIn("work/general/FEAT-001/FEAT-001.tasks.md", due)

    def test_a_brief_is_short_and_in_the_agents_own_words(self):
        body = frontmatter.parse(self.feature_doc.read_text()).body
        self.assertEqual(recap.brief_problems("", body), ["the brief is empty"])
        self.assertTrue(recap.brief_problems("x" * 241, body))
        self.assertTrue(recap.brief_problems("One. Two. Three.", body))
        copied = "Let customers request a refund online; supports BO-001."
        self.assertIn("copies the body", " ".join(recap.brief_problems(copied, body)))
        code, _, err = self.run_cli(
            "brief", "work/general/FEAT-001/FEAT-001.feature.md", "--text", copied
        )
        self.assertEqual(code, 2)
        self.assertIn("copies the body", err)

    def test_errors_are_plain(self):
        code, _, err = self.run_cli("group", "nope")
        self.assertEqual(code, 2)
        self.assertIn("no group 'nope'", err)


class PlannedFeatureRecap(test_increment.Base):
    """A planned feature: tasks, plan, statuses."""

    def test_tasks_and_plans_and_one_task(self):
        before = chain.feature_state(self.base, "FEAT-001")["tasks"]["state"]
        self.forge("plan", "--feat", "FEAT-001")
        tasks_file = self.base / "work/general/FEAT-001/FEAT-001.tasks.md"
        plan_file = self.base / "work/general/FEAT-001/plans/FEAT-001.plan.md"
        self.assertIn("recap:", tasks_file.read_text(), "forge.py stamps the feature's files")
        self.assertEqual(recap.read(plan_file)["tasks"], ["TASK-001-1", "TASK-001-2"])
        self.assertTrue(recap.read(plan_file)["verify"])
        got = recap.feature(self.base, "FEAT-001")
        self.assertEqual([t["status"] for t in got["tasks"]], ["planned", "planned"])
        self.assertEqual(got["progress"], "planned 2")
        one = recap.task(self.base, "TASK-001-2")
        self.assertTrue(one["block"].startswith("### TASK-001-2"))
        self.assertNotIn("TASK-001-1", one["block"], "only the task asked for")
        self.assertIn("Files:", one["plan"])
        after = chain.feature_state(self.base, "FEAT-001")["tasks"]["state"]
        self.assertEqual(after, before, "a recap never changes the tasks' state")


class SourceRecap(unittest.TestCase):
    def test_an_imported_source_carries_its_outline(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "policy.md"
            src.write_text(
                "# Refund policy\n\nRefunds are accepted within 30 days. Shipping is not."
                "\n\n"
                "## Exceptions\n\nDigital goods.\n"
            )
            out = Path(tmp) / "project/inputs/sources"
            result = to_md.ingest(src, out, scope="REF")
            snap = next(out.glob(f"{result['id']}--*.md"))
            fm = frontmatter.parse(snap.read_text()).fm
            self.assertEqual(fm["recap"]["headings"], ["Refund policy", "Exceptions"])
            self.assertNotIn("summary", fm["recap"])
            self.assertEqual(recap.read(snap), fm["recap"], "fresh at import")


if __name__ == "__main__":
    unittest.main()
