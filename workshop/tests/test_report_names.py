"""Plan and publish reports show a feature's name and aliases next to its ID."""

import importlib.util
import io
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

from kitlib import frontmatter, publish, rtm, task_validation, workspace
from tests import test_workflow
from tests.test_workflow import WorkflowTestCase

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "skills/sw-forge/scripts/tasks.py"
PUBLISH = ROOT / "skills/sw-ship/scripts/publish.py"


class ReportNameTests(WorkflowTestCase):
    def setUp(self):
        super().setUp()
        text = self.draft.read_text()
        fields = {"title": "Request a refund", "aliases": ["LEG-100"], "status": "ready-to-publish"}
        self.draft.write_text(frontmatter.update(text, fields))
        rtm.registry_upsert(
            self.base / ".metadata/id-registry.md",
            "REF:FEAT-001",
            {"Kind": "feature", "Aliases": "LEG-100|refund-flow"},
            "sw-craft",
        )

    def test_label_joins_id_name_and_aliases(self):
        self.assertEqual(
            task_validation.label(self.base, "FEAT-001"), "FEAT-001 — Request a refund (LEG-100)"
        )
        self.assertEqual(task_validation.label(self.base, "FEAT-404"), "FEAT-404")

    def test_publish_names_merge_front_matter_and_registry_aliases_once(self):
        ctx = publish.context(self.root, "FEAT-001", "REF")
        name, aliases = publish.names(ctx, self.draft.read_text())
        self.assertEqual((name, aliases), ("Request a refund", ["LEG-100", "refund-flow"]))

    def test_the_rendered_plan_shows_names_but_the_hash_does_not_depend_on_them(self):
        workspace.set_tracker(self.root, "REF", "github", {"repo": "acme/shop"})
        ctx = publish.context(self.root, "FEAT-001", "REF")
        levels = publish.confirmed_levels(ctx, "feature")
        bare = publish.render_levels(levels)
        self.assertNotIn("Name:", bare)
        hash_before = levels["short_hash"]
        levels["name"], levels["aliases"] = "Request a refund", ["LEG-100"]
        named = publish.render_levels(levels)
        self.assertIn("Name: Request a refund", named)
        self.assertIn("Aliases: LEG-100", named)
        self.assertEqual(publish.confirmed_levels(ctx, "feature")["short_hash"], hash_before)

    def test_the_task_check_prints_the_label_first(self):
        result = subprocess.run(
            [sys.executable, str(PLAN), "--cwd", str(self.root), "--feat", "FEAT-001"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        first = result.stdout.splitlines()[0]
        self.assertEqual(first, "FEAT-001 — Request a refund (LEG-100)")

    def test_the_publish_plan_command_shows_the_name(self):
        test_workflow.PublishTests.promote(
            self
        )  # approval, plan and tasks, as the publish tests set them up
        workspace.set_tracker(self.root, "REF", "github", {"repo": "acme/shop"})
        spec = importlib.util.spec_from_file_location("ship_publish", PUBLISH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        out = io.StringIO()
        with redirect_stdout(out):
            code = module.main(["plan", "--root", str(self.root), "--feat", "FEAT-001"])
        self.assertEqual(code, 0)
        self.assertIn("Name: Request a refund", out.getvalue())
        self.assertIn("Aliases: LEG-100, refund-flow", out.getvalue())
