"""Publishing follows the work layout, and a switch of layout leaves published items alone."""

import json

from kitlib import frontmatter, graph, layout, publish, rtm, tracker, workspace
from tests import test_tracker, test_workflow
from tests.support import put

EPIC = (
    "---\nid: EPIC-001\ntype: epic\nscope: REF\ntitle: Refunds\nstatus: approved\n"
    "bo: [BO-001]\nscopes: [REF]\n---\n\n## Outcome\n\nCustomers get money back.\n"
)
REGISTRY = ".metadata/id-registry.md"


class PublishLayoutTests(test_workflow.WorkflowTestCase):
    promote = test_workflow.PublishTests.promote
    token = test_tracker.PublishToGitHubTests.token

    def setUp(self):
        super().setUp()
        self.promote()
        workspace.set_tracker(self.root, "REF", "github", {"repo": "acme/shop", "project": "7"})
        self.manifest = workspace.load(self.root / "project.yaml")

    def group_under_epic(self):
        put(self.root / "epics/EPIC-001/EPIC-001--refunds.md", EPIC)
        # Front matter is outside the hash, so the accept stays current.
        self.draft.write_text(frontmatter.update(self.draft.read_text(), {"epic": "EPIC-001"}))
        graph.build(self.root, "REF")

    def options(self):
        return publish.level_options(self.root, "REF:FEAT-001", self.manifest)

    def record(self, item, key):
        rtm.registry_upsert(self.root / REGISTRY, item, {"Tracker key": key}, "sw-ship")

    def test_a_feature_without_an_epic_offers_no_epic_level(self):
        layout.switch(self.root, "REF", "compact", apply=True)
        found = self.options()
        self.assertEqual(found["layout"], "compact")
        self.assertEqual([lv["level"] for lv in found["levels"]], ["story", "task"])
        self.assertFalse(found["levels"][1]["available"], "tasks wait for the story's key")
        self.assertIn("top level", found["notes"][0])
        ctx = publish.context(self.root, "FEAT-001", "REF")
        with self.assertRaisesRegex(publish.PublishError, "compact layout"):
            publish.confirmed_levels(ctx, "epic")

    def test_a_layered_feature_offers_its_epic_first(self):
        self.group_under_epic()
        found = self.options()
        self.assertEqual([lv["level"] for lv in found["levels"]], ["epic", "story", "task"])
        self.assertEqual(found["levels"][0]["action"], "create")

    def test_the_levels_command_prints_the_same_options(self):
        cli = test_tracker._load("sw_ship_publish_levels", "skills/sw-ship/scripts/publish.py")
        out = test_tracker.io.StringIO()
        with test_tracker.redirect_stdout(out):
            code = cli.main(["levels", "--root", str(self.root), "--feat", "FEAT-001"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())["default"], "story")

    def test_a_new_story_is_created_under_its_published_epic(self):
        self.group_under_epic()
        self.record("REF:EPIC-001", "acme/shop#40")
        _, levels = self.token()
        row = levels["rows"][0]
        self.assertEqual((row["action"], row["parent"]), ("create", "acme/shop#40"))
        self.assertNotIn("keeps", row)

    def test_a_published_story_keeps_its_place_when_the_project_turns_layered(self):
        layout.switch(self.root, "REF", "compact", apply=True)
        ctx, levels = self.token()
        runner = test_tracker.FakeRunner("gh")
        found = tracker.of(self.manifest)
        keys = test_tracker.tracker_apply.apply(ctx, levels, found, runner)
        publish.record_levels(ctx.base, levels, keys, levels["draft_hash"])
        before = (self.root / REGISTRY).read_text()
        self.assertFalse([c for c in runner.calls if c[1].endswith("/sub_issues")])

        layout.switch(self.root, "REF", "layered", apply=True)
        self.assertEqual((self.root / REGISTRY).read_text(), before, "the switch keeps every key")
        self.group_under_epic()
        self.record("REF:EPIC-001", "acme/shop#40")
        ctx, again = self.token()
        row = again["rows"][0]
        self.assertEqual(
            (row["action"], row["key"], row["parent"]), ("update", "acme/shop#42", None)
        )
        self.assertIn("keeps its place", publish.render_levels(again))
        runner.calls.clear()
        test_tracker.tracker_apply.apply(ctx, again, found, runner)
        self.assertFalse(
            [c for c in runner.calls if c[1].endswith("/sub_issues")],
            "an update never files a published story under a parent",
        )
        op = test_tracker.tracker_apply.operations(ctx, again)[0]
        self.assertIsNone(op["parent"])

    def test_tasks_are_read_from_the_feature_folder_in_compact(self):
        layout.switch(self.root, "REF", "compact", apply=True)
        ctx, levels = self.token()
        runner = test_tracker.FakeRunner("gh")
        found = tracker.of(self.manifest)
        keys = test_tracker.tracker_apply.apply(ctx, levels, found, runner)
        publish.record_levels(ctx.base, levels, keys, levels["draft_hash"])
        self.assertTrue((self.root / "features/FEAT-001/FEAT-001.tasks.md").is_file())
        _, tasks = self.token("task")
        self.assertEqual(
            [r["parent"] for r in tasks["rows"]], ["acme/shop#42"] * len(tasks["rows"])
        )
        self.assertTrue(self.options()["levels"][-1]["available"])
