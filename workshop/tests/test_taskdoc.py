"""A feature holds its own tasks: one file, one accept, and the feature's hash never moves."""

import json
import subprocess
import sys
from pathlib import Path

from kitlib import chain, frontmatter, hashing, jira_diff, paths, publish, rtm, taskdoc
from tests.support import put
from tests.test_workflow import WorkflowTestCase

SKILLS = Path(__file__).resolve().parents[2] / "skills"
sys.path.insert(0, str(SKILLS / "_shared/scripts"))
import parallel_guard  # noqa: E402

BLOCKS = (
    "### TASK-001-1 — [backend] Record a refund\n"
    "Status: not-started\nTraces to: AC-001-1\nDo: as AC-001-1\n\n"
    "### TASK-001-2 — [backend] Refuse a late refund\n"
    "Status: not-started\nTraces to: AC-001-2\nDo: as AC-001-2\n"
)


class TaskdocTests(WorkflowTestCase):
    signoff = "optional"

    def write_tasks(self, blocks=BLOCKS):
        chain.stamp_tasks(self.base, "FEAT-001")
        text = taskdoc.read(self.base, "FEAT-001")
        taskdoc.write(self.base, "FEAT-001", text.rstrip("\n") + "\n\n" + blocks)

    def test_tasks_are_a_section_of_the_feature_outside_its_hash(self):
        before = hashing.draft_hash(self.draft.read_text())
        self.write_tasks()
        text = self.draft.read_text()
        self.assertTrue(text.rstrip().endswith("Do: as AC-001-2"))
        self.assertIn("\n## Tasks\n", text)
        self.assertEqual(hashing.draft_hash(text), before)
        meta = frontmatter.parse(text).fm["tasks_meta"]
        self.assertEqual((meta["spec_hash"], meta["status"]), (before, "draft"))
        self.assertEqual(frontmatter.parse(text).fm["status"], "in-review")
        self.assertFalse(paths.tasks_file(self.base, "FEAT-001").exists())
        doc = frontmatter.parse(taskdoc.read(self.base, "FEAT-001"))
        self.assertEqual(doc.fm["feat"], "FEAT-001")
        self.assertEqual(sorted(taskdoc.features(self.base)), ["FEAT-001"])
        self.assertEqual(taskdoc.source(self.base, "FEAT-001"), self.draft)

    def test_writing_the_tasks_again_keeps_the_feature_as_written(self):
        self.write_tasks()
        first = self.draft.read_text()
        taskdoc.write(self.base, "FEAT-001", taskdoc.read(self.base, "FEAT-001"))
        self.assertEqual(self.draft.read_text(), first)
        body = frontmatter.parse(first).body
        self.assertNotIn("TASK-001", taskdoc.drop(body))
        self.assertIn("## Acceptance criteria", taskdoc.drop(body))

    def test_an_older_tasks_file_still_wins(self):
        legacy = put(
            paths.tasks_file(self.base, "FEAT-001"),
            "---\nfeat: FEAT-001\nspec_hash: x\nstatus: draft\n---\n\n## Tasks\n\n" + BLOCKS,
        )
        before = self.draft.read_text()
        chain.stamp_tasks(self.base, "FEAT-001")
        self.assertEqual(self.draft.read_text(), before)
        self.assertEqual(taskdoc.source(self.base, "FEAT-001"), legacy)
        self.assertIn(hashing.draft_hash(before), legacy.read_text())

    def test_an_edited_feature_makes_its_tasks_stale_until_they_are_stamped_again(self):
        self.write_tasks()
        self.assertEqual(chain.tasks_freshness(self.base, "FEAT-001"), "fresh")
        self.draft.write_text(self.draft.read_text().replace("traceable", "traced", 1))
        self.assertEqual(chain.tasks_freshness(self.base, "FEAT-001"), "stale")
        self.assertEqual(chain.stamp_tasks(self.base, "FEAT-001")["tasks"], 2)
        self.assertEqual(chain.tasks_freshness(self.base, "FEAT-001"), "fresh")

    def test_one_accept_confirms_the_feature_and_its_fresh_tasks(self):
        self.write_tasks()
        done = subprocess.run(
            [
                sys.executable,
                str(SKILLS / "sw-craft/scripts/review.py"),
                "accept",
                "--draft",
                str(self.draft),
                "--scope-id",
                "REF:FEAT-001",
                "--manifest",
                str(self.manifest),
                "--by",
                "human",
                "--skip-debate",
                "unit test",
            ],
            capture_output=True,
            text=True,
            cwd=self.root,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        result = json.loads(done.stdout.strip().splitlines()[-1])
        self.assertEqual(result["tasks"], "confirmed")
        state = chain.feature_state(self.base, "FEAT-001")
        self.assertEqual(state["feature"]["state"], "confirmed")
        self.assertEqual(state["tasks"]["state"], "confirmed")

    def test_the_tasks_are_not_part_of_the_features_description(self):
        self.write_tasks()
        _, text = publish.content(self.base, {"id": "REF:FEAT-001", "level": "feature"})
        self.assertNotIn("TASK-001-1", text)
        self.assertNotIn("Tasks", jira_diff.by_section(self.draft.read_text()))
        _, task = publish.content(self.base, {"id": "REF:TASK-001-1", "level": "task"})
        self.assertIn("as AC-001-1", task)

    def test_the_matrix_reads_the_tasks_as_tasks_not_as_feature_references(self):
        self.write_tasks()
        entities, _ = rtm.scan(self.root)
        self.assertEqual(entities["REF:TASK-001-1"].parent, "REF:FEAT-001")
        self.assertNotIn("REF:TASK-001-1", entities["REF:FEAT-001"].refs)

    def test_a_builders_progress_in_the_feature_is_progress_and_nothing_more(self):
        self.write_tasks()
        rel = self.draft.relative_to(self.root).as_posix()
        before = self.draft.read_text()
        moved = before.replace("Status: not-started", "Status: in-progress", 1)
        self.assertIsNone(parallel_guard.progress_violation(rel, before, moved))
        edited = before.replace("as AC-001-1", "as AC-001-2", 1)
        self.assertEqual(parallel_guard.progress_violation(rel, before, edited), "the body changed")
