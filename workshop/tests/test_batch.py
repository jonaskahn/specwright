"""batch.py: one item at a time or several at once, each settled and shown as it finishes."""

import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import designflow, live, workspace

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("batch", ROOT / "skills/_shared/scripts/batch.py")
batch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(batch)

FIXTURE = ROOT / "workshop/fixtures/refund/after-spec"


class BatchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / ".specwright"
        shutil.copytree(FIXTURE, self.root)
        feature_doc = self.root / "work/general/FEAT-002/FEAT-002.feature.md"
        feature_doc.write_text(
            feature_doc.read_text().replace(
                "aliases: []\n", "aliases: []\ndepends_on: [FEAT-001]\n", 1
            )
        )

    def run_batch(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = batch.main([*argv, "--cwd", str(self.root)])
        data = json.loads(out.getvalue()) if out.getvalue().strip() else None
        return code, data, err.getvalue()

    def write(self, rel, text="more\n"):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(text)

    def test_a_dependent_item_waits_until_its_dependency_is_settled(self):
        code, data, _ = self.run_batch("start", "--round", "features")
        self.assertEqual(code, 0)
        self.assertEqual(data["ready"], ["FEAT-001"])
        self.assertEqual(data["waiting"], [{"item": "FEAT-002", "waits_for": ["FEAT-001"]}])
        _, data, _ = self.run_batch("next")
        self.assertEqual([c["item"] for c in data["claimed"]], ["FEAT-001"])
        self.write("work/general/FEAT-001/FEAT-001.feature.md")
        code, data, _ = self.run_batch("settle", "FEAT-001")
        self.assertEqual(code, 0)
        self.assertEqual(data["files"], ["work/general/FEAT-001/FEAT-001.feature.md"])
        self.assertEqual(data["next"]["ready"], ["FEAT-002"])

    def test_settling_refreshes_every_data_kind_from_the_same_inputs(self):
        self.run_batch("start", "--round", "features", "--items", "FEAT-001")
        self.run_batch("next")
        self.write("work/general/FEAT-001/FEAT-001.feature.md")
        self.run_batch("settle", "FEAT-001")
        folder = self.root / ".metadata/generated/data"
        digests = {
            json.loads(p.read_text()).get("inputsDigest")
            for p in folder.glob("*.json")
            if p.name != "index.json"
        }
        self.assertEqual(len(digests), 1)
        self.assertTrue((folder / "features.json").is_file())

    def test_a_stray_write_fails_the_item_and_one_retry_is_free(self):
        self.run_batch("start", "--round", "features")
        self.run_batch("next")
        self.write("records/questions/Q-099.md")
        code, data, _ = self.run_batch("settle", "FEAT-001")
        self.assertEqual(code, 1)
        self.assertEqual(data["problems"], ["stray write: records/questions/Q-099.md"])
        beat = live.read_json(live.heartbeat_path(self.root, "FEAT-001"))
        self.assertEqual(beat["state"], "failed")
        self.assertEqual(self.run_batch("retry", "FEAT-001")[0], 0)
        self.assertEqual(self.run_batch("settle", "FEAT-001", "--failed", "hash check")[0], 1)
        code, _, err = self.run_batch("retry", "FEAT-001")
        self.assertEqual(code, 1)
        self.assertIn("failed twice", err)
        self.assertEqual(self.run_batch("retry", "FEAT-001", "--approved")[0], 0)

    def test_a_siblings_files_do_not_fail_the_item_being_settled(self):
        self.run_batch("start", "--round", "features", "--items", "FEAT-001", "FEAT-002")
        feature_doc = self.root / "work/general/FEAT-002/FEAT-002.feature.md"
        feature_doc.write_text(feature_doc.read_text().replace("depends_on: [FEAT-001]\n", ""))
        _, data, _ = self.run_batch("next")
        self.assertEqual(sorted(c["item"] for c in data["claimed"]), ["FEAT-001", "FEAT-002"])
        self.write("work/general/FEAT-001/FEAT-001.feature.md")
        self.write("work/general/FEAT-002/FEAT-002.card.md")
        self.assertEqual(self.run_batch("settle", "FEAT-001")[0], 0)
        code, data, _ = self.run_batch("settle", "FEAT-002")
        self.assertEqual(code, 0, data)

    def test_dev_writes_beside_the_run_are_never_stray(self):
        self.run_batch("start", "--round", "features", "--items", "FEAT-001")
        self.run_batch("next")
        self.write("work/general/FEAT-001/FEAT-001.feature.md")
        for rel in (
            "work/general/FEAT-002/plans/FEAT-002.plan.md",
            "work/general/FEAT-002/plans/prompts/SESSION-1.md",
            "work/general/FEAT-002/changes/CR-004/plans/CR-004.plan.md",
            "records/concerns/TC-001-list-reads-repeat.md",
            ".metadata/write-log.md",
        ):
            self.write(rel)
        code, data, _ = self.run_batch("settle", "FEAT-001")
        self.assertEqual(code, 0, data)
        self.assertEqual(data["files"], ["work/general/FEAT-001/FEAT-001.feature.md"])

    def builder_tasks(self):
        path = self.root / "work/general/FEAT-002/FEAT-002.feature.md"
        path.write_text(
            "---\nid: FEAT-002\n---\n\n## Tasks\n\n### TASK-002-1 - Build it\n\n"
            "Do:\n- Write it.\n\nDone when: it works.\nStatus: planned\n",
            encoding="utf-8",
        )
        return path

    def test_an_external_builders_progress_passes_the_guard_and_is_named(self):
        tasks = self.builder_tasks()
        self.run_batch("start", "--round", "features", "--items", "FEAT-001")
        saved = json.loads((self.root / live.PROGRESS / "_snapshot.json").read_text())
        self.assertIn("work/general/FEAT-002/FEAT-002.feature.md", saved["baseline"])
        self.run_batch("next")
        self.write("work/general/FEAT-001/FEAT-001.feature.md")
        tasks.write_text(
            tasks.read_text().replace(
                "Status: planned", "Status: done\nEvidence: it works\nChecks: make test"
            )
        )
        code, data, _ = self.run_batch("settle", "FEAT-001")
        self.assertEqual(code, 0, data)
        self.assertEqual(data["builder_progress"], ["work/general/FEAT-002/FEAT-002.feature.md"])
        self.assertEqual(data["files"], ["work/general/FEAT-001/FEAT-001.feature.md"])

    def test_a_builder_edit_beyond_progress_fails_the_settle_with_its_reason(self):
        tasks = self.builder_tasks()
        self.run_batch("start", "--round", "features", "--items", "FEAT-001")
        self.run_batch("next")
        tasks.write_text(tasks.read_text().replace("Write it.", "Write it differently."))
        code, data, _ = self.run_batch("settle", "FEAT-001")
        self.assertEqual(code, 1)
        self.assertEqual(len(data["problems"]), 1)
        self.assertTrue(
            data["problems"][0].startswith(
                "stray write: work/general/FEAT-002/FEAT-002.feature.md (the body changed"
            ),
            data["problems"],
        )

    def test_a_run_started_before_the_baseline_existed_still_settles(self):
        self.run_batch("start", "--round", "features", "--items", "FEAT-001")
        path = self.root / live.PROGRESS / "_snapshot.json"
        path.write_text(json.dumps(json.loads(path.read_text())["files"]))
        self.run_batch("next")
        self.write("work/general/FEAT-001/FEAT-001.feature.md")
        self.assertEqual(self.run_batch("settle", "FEAT-001")[0], 0)

    def test_the_settings_limit_how_many_items_work_at_once(self):
        feature_doc = self.root / "work/general/FEAT-002/FEAT-002.feature.md"
        feature_doc.write_text(feature_doc.read_text().replace("depends_on: [FEAT-001]\n", ""))
        workspace.set_governance(self.root, "REF", "parallel", "off")
        self.run_batch("start", "--round", "features")
        _, data, _ = self.run_batch("next")
        self.assertEqual(len(data["claimed"]), 1)
        self.assertEqual(data["at_once"], 1)
        _, data, _ = self.run_batch("next")
        self.assertEqual(data["claimed"], [], "the one slot is taken")
        workspace.set_governance(self.root, "REF", "parallel", "auto")
        _, data, _ = self.run_batch("next", "--max", "1")
        self.assertEqual(data["claimed"], [], "--max 1 keeps a host without sub-agents serial")
        _, data, _ = self.run_batch("next")
        self.assertEqual(len(data["claimed"]), 1, "no cap: every item that may start is taken")
        self.assertIsNone(data["at_once"])

    def test_heartbeats_are_the_workers_and_finish_clears_them(self):
        self.run_batch("start", "--round", "features")
        code, _, err = self.run_batch("beat", "FEAT-001", "--note", "writing")
        self.assertEqual(code, 1, "an unclaimed item has no heartbeat to update")
        self.run_batch("next")
        stamp = live.snapshot(self.root)["stamp"]
        _, data, _ = self.run_batch("beat", "FEAT-001", "--note", "drawing the flow")
        self.assertEqual(data["note"], "drawing the flow")
        self.assertNotEqual(live.snapshot(self.root)["stamp"], stamp)
        code, _, err = self.run_batch("finish")
        self.assertEqual(code, 1)
        self.assertIn("still working: FEAT-001", err)
        code, data, _ = self.run_batch("finish", "--abandon")
        self.assertEqual(code, 0)
        self.assertEqual(data["abandoned"], ["FEAT-001"])
        self.assertFalse((self.root / live.PROGRESS).exists())

    def test_one_run_at_a_time_and_review_names_its_items(self):
        self.assertEqual(self.run_batch("start", "--round", "review")[0], 1)
        self.assertEqual(self.run_batch("start", "--round", "features")[0], 0)
        code, _, err = self.run_batch("start", "--round", "features")
        self.assertEqual(code, 1)
        self.assertIn("already open", err)
        self.assertEqual(self.run_batch("show")[0], 0)

    def test_the_design_round_draws_only_what_was_asked_and_keeps_to_its_folder(self):
        self.assertEqual(self.run_batch("start", "--round", "design")[0], 1)
        designflow.update(self.root, "FEAT-002", {"design_gate": "plan", "design": "pending"})
        code, data, _ = self.run_batch("start", "--round", "design")
        self.assertEqual(code, 0)
        # A design item never waits for another: FEAT-002 depends on FEAT-001 for its writing.
        self.assertEqual(data["ready"], ["FEAT-002"])
        self.run_batch("next")
        self.write("work/general/FEAT-002/design/checkout.png", "png")
        self.write(".metadata/run/work/design-FEAT-002.json", "{}")
        code, data, _ = self.run_batch("settle", "FEAT-002")
        self.assertEqual(code, 0, data)

    def test_a_design_worker_may_not_touch_the_feature_text(self):
        designflow.update(self.root, "FEAT-001", {"design_gate": "accept", "design": "redesign"})
        self.run_batch("start", "--round", "design")
        self.run_batch("next")
        self.write("work/general/FEAT-001/FEAT-001.feature.md")
        code, data, _ = self.run_batch("settle", "FEAT-001")
        self.assertEqual(code, 1)
        self.assertTrue(any("stray write" in p for p in data["problems"]), data)

    def test_the_live_snapshot_lists_each_project_and_its_items(self):
        self.run_batch("start", "--round", "features")
        self.run_batch("next")
        snap = live.snapshot(self.root)
        project = snap["projects"][0]
        self.assertEqual(project["scope"], "REF")
        self.assertEqual(project["run"]["round"], "features")
        self.assertEqual([b["item"] for b in project["items"]], ["FEAT-001"])
        self.assertEqual(project["items"][0]["state"], "working")


class GovernanceTests(unittest.TestCase):
    def test_an_old_workers_setting_is_ignored(self):
        gov = workspace.governance_of({"governance": {"workers": 3, "parallel": "nope"}})
        self.assertNotIn("workers", gov)
        self.assertEqual(gov["parallel"], "auto")


if __name__ == "__main__":
    unittest.main()
