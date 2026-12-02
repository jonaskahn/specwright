"""Every epic, story, task and plan has one status set; the late states follow the tasks."""

import importlib.util
import io
import json
from contextlib import redirect_stdout
from pathlib import Path

from kitlib import frontmatter, graph, hashing, markdown, progress, schema, task_validation
from tests import test_lifecycle, test_workflow
from tests.support import PLAN, task_block

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "task_status", ROOT / "skills/sw-plan/scripts/task_status.py"
)
task_status = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(task_status)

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


class _Flow(test_workflow.WorkflowTestCase):
    # Borrow the helpers only; inheriting LifecycleTests would rerun its tests here.
    approve = test_lifecycle.LifecycleTests.approve
    plan = test_lifecycle.LifecycleTests.plan


class StatusFlowTests(_Flow):
    def setUp(self):
        super().setUp()
        text = self.draft.read_text().replace("bo: [BO-001]\n", "bo: [BO-001]\nepic: [EPIC-001]\n")
        self.draft.write_text(text)
        self.epic = self.root / "01-analysis/epics/EPIC-001.md"
        self.epic.parent.mkdir(parents=True, exist_ok=True)
        self.epic.write_text(EPIC)
        self.approve()
        self.plan()
        plan = self.base / "03-plan/FEAT-001.plan.md"
        plan.write_text(plan.read_text().replace("status: draft", "status: ready"))
        self.plan_path = plan

    def run_status(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            code = task_status.main([*argv, "--cwd", str(self.root)])
        return code, (json.loads(out.getvalue()) if code == 0 else None)

    def status(self, path):
        return progress.status_of(path)

    def test_the_four_kinds_each_have_a_status_set(self):
        for kind in ("epic", "feature", "task", "plan"):
            self.assertIn("done", schema.STATUSES[kind])
        self.assertEqual(schema.STATUSES["task"][0], markdown.DEFAULT_PROGRESS)

    def test_tasks_move_plan_story_and_epic(self):
        code, data = self.run_status("set", "TASK-001-1", "in-progress")
        self.assertEqual(code, 0)
        self.assertEqual(self.status(self.plan_path), "in-progress")
        self.assertEqual(self.status(self.draft), "in-development")
        self.assertEqual(self.status(self.epic), "in-progress")
        self.assertEqual(data["epics"][0]["status"], "in-progress")
        for tid in ("TASK-001-1", "TASK-001-2"):
            self.assertEqual(
                self.run_status("set", tid, "done", "--evidence", "make test -> ok")[0], 0
            )
        self.assertEqual(self.status(self.plan_path), "done")
        self.assertEqual(self.status(self.draft), "done")
        self.assertEqual(self.status(self.epic), "done")
        # Reopening a task puts the work back in progress everywhere.
        self.run_status("set", "TASK-001-2", "in-progress")
        self.assertEqual(self.status(self.plan_path), "in-progress")
        self.assertEqual(self.status(self.draft), "in-development")
        self.assertEqual(self.status(self.epic), "in-progress")
        # Back to nothing started: the plan is ready again. The story keeps in-development,
        # because the accepted state it came from is not stored; its epic follows it.
        self.run_status("set", "TASK-001-1", "not-started")
        self.run_status("set", "TASK-001-2", "not-started")
        self.assertEqual(self.status(self.plan_path), "ready")
        self.assertEqual(self.status(self.draft), "in-development")
        self.assertEqual(self.status(self.epic), "in-progress")

    def test_done_needs_evidence_and_blocked_a_reason(self):
        self.assertEqual(self.run_status("set", "TASK-001-1", "done")[0], 2)
        self.assertEqual(self.run_status("set", "TASK-001-1", "blocked")[0], 2)
        code, _ = self.run_status("set", "TASK-001-1", "blocked", "--reason", "BR-001 unclear")
        self.assertEqual(code, 0)
        tasks = (self.base / "03-plan/FEAT-001.tasks.md").read_text()
        self.assertIn("Status: blocked\nBlocked because: BR-001 unclear", tasks)
        self.assertEqual(self.status(self.plan_path), "in-progress")

    def test_unknown_task_status_is_a_finding(self):
        path = self.base / "03-plan/FEAT-001.tasks.md"
        path.write_text(path.read_text().replace("Done when:", "Status: almost\nDone when:", 1))
        found = task_validation.check(self.base, "FEAT-001")[1]
        self.assertTrue(any("Status almost is not one of" in f for f in found), found)

    def test_an_in_development_story_still_plans(self):
        self.run_status("set", "TASK-001-1", "in-progress")
        self.assertTrue(task_validation.planning(self.base, "FEAT-001")["passing"])

    def test_views_show_each_status_and_its_progress(self):
        self.run_status("set", "TASK-001-1", "done", "--evidence", "make test -> ok")
        graph.build(self.root, "REF")
        views = {
            folder: (self.root / folder / "index.md").read_text()
            for folder in ("01-analysis", "02-drafts", "03-plan")
        }
        plan_view = views["03-plan"]
        self.assertIn("| TASK-001-1 |", plan_view)
        self.assertRegex(plan_view, r"\| TASK-001-1 \|[^\n]*\| task \| done \|")
        self.assertRegex(plan_view, r"\| TASK-001-2 \|[^\n]*\| task \| not-started \|")
        self.assertRegex(plan_view, r"\| plan \| in-progress · 1/2 done \|")
        self.assertIn("- Status of task: not-started · in-progress · done", plan_view)
        self.assertIn("- Status of plan: draft · ready · in-progress · done", plan_view)
        self.assertRegex(views["02-drafts"], r"\| feat \| in-development · 1/2 done \|")
        self.assertRegex(views["01-analysis"], r"\| epic \| in-progress · 0/1 features done \|")


class ReadyTests(_Flow):
    def test_mark_ready_also_readies_a_passing_plan(self):
        self.approve()
        self.plan()
        path = self.base / "03-plan/FEAT-001.tasks.md"
        fm = {
            "feat": "FEAT-001",
            "status": "draft",
            "spec_hash": hashing.draft_hash(self.draft.read_text()),
        }
        tasks = "\n".join(task_block(n) for n in (1, 2))
        path.write_text(frontmatter.render(fm, tasks))
        (self.base / "03-plan/FEAT-001.plan.md").write_text(PLAN)
        spec = importlib.util.spec_from_file_location(
            "check_tasks", ROOT / "skills/sw-plan/scripts/check_tasks.py"
        )
        check_tasks = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(check_tasks)
        with redirect_stdout(io.StringIO()):
            code = check_tasks.main(["--feat", "FEAT-001", "--mark-ready", "--cwd", str(self.root)])
        self.assertEqual(code, 0)
        self.assertEqual(progress.status_of(self.base / "03-plan/FEAT-001.plan.md"), "ready")
