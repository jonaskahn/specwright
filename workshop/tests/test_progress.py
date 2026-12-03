"""Every epic, story, task and plan has one status set; the late states follow the tasks."""

import importlib.util
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from kitlib import graph, markdown, progress, schema, task_validation
from tests import test_lifecycle, test_workflow
from tests.support import PLAN, put

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("forge", ROOT / "skills/sw-forge/scripts/forge.py")
forge = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(forge)

EPIC = """---
id: EPIC-001
type: epic
scope: REF
title: Refunds
status: approved
bo: [BO-001]
scopes: [REF]
---

## Outcome

Customers get money back.
"""

FULL_PLAN = PLAN.replace("tasks: []", "tasks: [TASK-001-1, TASK-001-2]") + "".join(
    f"\n### TASK-001-{n} — [backend] Criterion\n\nFiles: src/criterion_{n}.py (changed)\n"
    f"Change: meet criterion {n}.\nTests: criterion {n} input → verified\n"
    for n in (1, 2)
)


class StatusFlowTests(test_workflow.WorkflowTestCase):
    # Borrow the helpers only; inheriting LifecycleTests would rerun its tests here.
    approve = test_lifecycle.LifecycleTests.approve
    plan = test_lifecycle.LifecycleTests.plan

    def setUp(self):
        super().setUp()
        text = self.draft.read_text().replace("bo: [BO-001]\n", "bo: [BO-001]\nepic: [EPIC-001]\n")
        self.draft.write_text(text)
        self.epic = put(self.root / "epics/EPIC-001/EPIC-001.md", EPIC)
        self.approve()
        self.plan()
        self.plan_path = put(self.base / "plans/FEAT-001/FEAT-001.plan.md", FULL_PLAN)

    def forge(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            code = forge.main([*argv, "--cwd", str(self.root)])
        return code, (json.loads(out.getvalue()) if code == 0 else None)

    def test_the_four_kinds_each_have_a_status_set(self):
        for kind in ("epic", "feature", "task", "plan"):
            self.assertIn("done", schema.STATUSES[kind])
        self.assertEqual(tuple(schema.STATUSES["task"]), markdown.TASK_PROGRESS)

    def test_planning_every_task_readies_the_plan(self):
        self.assertEqual(progress.status_of(self.plan_path), "draft")
        self.assertEqual(self.forge("plan", "TASK-001-1")[0], 0)
        self.assertEqual(progress.status_of(self.plan_path), "draft")
        self.assertEqual(self.forge("plan", "TASK-001-2")[0], 0)
        self.assertEqual(progress.status_of(self.plan_path), "ready")

    def test_tasks_move_plan_story_and_epic(self):
        self.forge("plan", "--feat", "FEAT-001")
        code, data = self.forge("status", "TASK-001-1", "in-progress")
        self.assertEqual(code, 0)
        self.assertEqual(progress.status_of(self.plan_path), "in-progress")
        self.assertEqual(progress.status_of(self.draft), "in-development")
        self.assertEqual(progress.status_of(self.epic), "in-progress")
        self.assertEqual(data["epics"][0]["status"], "in-progress")
        for tid in ("TASK-001-1", "TASK-001-2"):
            self.forge("status", tid, "done", "--evidence", "make test -> ok")
        self.assertEqual(progress.status_of(self.plan_path), "done")
        self.assertEqual(progress.status_of(self.draft), "done")
        self.assertEqual(progress.status_of(self.epic), "done")
        self.forge("status", "TASK-001-2", "in-progress")
        self.assertEqual(progress.status_of(self.plan_path), "in-progress")
        self.assertEqual(progress.status_of(self.draft), "in-development")
        self.assertEqual(progress.status_of(self.epic), "in-progress")

    def test_a_task_starts_only_after_its_dependencies_are_done(self):
        path = self.base / "tasks/FEAT-001/FEAT-001.tasks.md"
        text = path.read_text()
        head, _, tail = text.partition("### TASK-001-2")
        path.write_text(
            head + "### TASK-001-2" + tail.replace("Do:", "Depends on: TASK-001-1\nDo:", 1)
        )
        self.forge("plan", "--feat", "FEAT-001")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), __import__("contextlib").redirect_stderr(err):
            code = forge.main(["status", "TASK-001-2", "in-progress", "--cwd", str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("waits for TASK-001-1 (planned) to be done", err.getvalue())
        self.forge("status", "TASK-001-1", "done", "--evidence", "make test -> ok")
        self.assertEqual(self.forge("status", "TASK-001-2", "in-progress")[0], 0)

    def test_an_in_development_story_still_plans(self):
        self.forge("plan", "--feat", "FEAT-001")
        self.forge("status", "TASK-001-1", "in-progress")
        self.assertEqual(task_validation.planning(self.base, "FEAT-001")["findings"], [])

    def test_views_show_each_status_and_its_progress(self):
        self.forge("plan", "--feat", "FEAT-001")
        self.forge("status", "TASK-001-1", "done", "--evidence", "make test -> ok")
        graph.build(self.root, "REF")
        tasks = (self.root / "tasks/index.md").read_text()
        self.assertRegex(tasks, r"\| TASK-001-1 \|[^\n]*\| task \| done \|")
        self.assertRegex(tasks, r"\| TASK-001-2 \|[^\n]*\| task \| planned \|")
        self.assertIn("- Status of task: not-started · planned · in-progress · done", tasks)
        plans = (self.root / "plans/index.md").read_text()
        self.assertRegex(plans, r"\| plan \| in-progress · 1/2 done \|")
        self.assertIn("- Status of plan: draft · ready · in-progress · done", plans)
        features = (self.root / "features/index.md").read_text()
        self.assertRegex(features, r"\| feat \| in-development · 1/2 done \|")
        epics = (self.root / "epics/index.md").read_text()
        self.assertRegex(epics, r"\| epic \| in-progress · 0/1 features done \|")


class JiraStateTests(unittest.TestCase):
    """One story-to-Jira mapping, keyed by the delivery state derived from the files."""

    def test_each_story_status_has_one_delivery_state(self):
        cases = {
            ("draft", False): "spec",
            ("in-review", False): "review",
            ("ready-to-publish", False): "accepted",
            ("published", True): "planned",
            ("in-development", True): "in-development",
            ("done", True): "done",
            ("superseded", False): "withdrawn",
        }
        for (status, planned), want in cases.items():
            self.assertEqual(progress.delivery_state(status, planned=planned), want, status)
        self.assertEqual(progress.delivery_state("published", shipped=True), "shipped")

    def test_every_delivery_state_maps_and_the_manifest_overrides_one(self):
        from kitlib import tracker

        manifest = {"status_map": {"planned": "Selected"}}
        mapping = tracker.status_map(tracker.of(manifest), manifest)
        self.assertEqual(set(mapping), set(schema.DELIVERY_STATES))
        self.assertEqual(mapping["in-development"], "In Progress")
        self.assertEqual(mapping["done"], "Done")
        self.assertEqual(mapping["planned"], "Selected")
