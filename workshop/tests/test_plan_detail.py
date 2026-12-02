"""Tasks say what must happen; the plan says which files change, once per fact."""

import tempfile
import unittest
from pathlib import Path

from kitlib import markdown, paths, plan_doc, task_validation

TASKS = """---
feat: FEAT-001
spec_hash: sha256:0
status: draft
---
## Tasks

### TASK-001-1 — [backend] Accept a request inside the window
Traces to: AC-001-1
Depends on: None
Do:
  1. Accept only a paid order.
  2. Count days from delivery (BR-001).
Done when: day 3 → one pending request.
Stop and ask if: two partial payments.

### TASK-001-2 — [backend] Refuse a duplicate
Traces to: AC-001-2
Depends on: None
Do:
  1. Refuse a second request for the same order.
Done when: a second request is refused.
"""

PLAN = """---
feat: FEAT-001
type: plan
status: draft
tasks: [TASK-001-1, TASK-001-2]
---

## Context

Approach: one refund module.
Read first: None — new module
Commands: test `make test` · gate `make check`

## Feature DoD

- Every criterion has a passing test.

## Open Dev questions

None

### TASK-001-1 — [backend] Accept a request inside the window

Files: src/refund.py (changed)
Change: request(order, now) -> Request.
Tests: day 3 → pending · day 15 → refused

### TASK-001-2 — [backend] Refuse a duplicate

Files: src/dupes.py (changed)
Change: refuse a second request.
Tests: second request → refused
"""


class PlanDetailTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        (self.base / paths.PLAN).mkdir()
        self.tasks = paths.tasks_file(self.base, "FEAT-001")
        self.plan = paths.plan_file(self.base, "FEAT-001")
        self.tasks.write_text(TASKS, encoding="utf-8")
        self.plan.write_text(PLAN, encoding="utf-8")

    def test_do_steps_are_one_field(self):
        block = markdown.task_blocks(TASKS)["TASK-001-1"]
        self.assertEqual(
            block.field_line("Do").splitlines(),
            ["1. Accept only a paid order.", "2. Count days from delivery (BR-001)."],
        )

    def test_a_complete_plan_passes(self):
        self.assertEqual(task_validation.plan_findings(self.base, "FEAT-001"), [])
        plan = plan_doc.load(self.base, "FEAT-001")
        self.assertEqual(plan.tasks["TASK-001-1"].files, [("src/refund.py", "changed")])

    def test_every_active_task_needs_a_section(self):
        self.plan.write_text(PLAN.split("### TASK-001-2")[0], encoding="utf-8")
        found = task_validation.plan_findings(self.base, "FEAT-001")
        self.assertIn("TASK-001-2: plan section is missing", found)

    def test_context_lines_are_required(self):
        self.plan.write_text(PLAN.replace("Commands:", "Notes:"), encoding="utf-8")
        found = task_validation.plan_findings(self.base, "FEAT-001")
        self.assertIn("FEAT-001: Context has no Commands: line", found)

    def test_two_tasks_on_one_file_must_depend(self):
        self.plan.write_text(PLAN.replace("src/dupes.py", "src/refund.py"), encoding="utf-8")
        found = task_validation.plan_findings(self.base, "FEAT-001")
        self.assertTrue(any("change the same file" in f for f in found), found)

    def test_a_gone_task_keeps_no_section(self):
        extra = "\n### TASK-001-9 — [backend] gone\n\nFiles: a (changed)\nChange: x\nTests: y\n"
        self.plan.write_text(PLAN + extra, encoding="utf-8")
        found = task_validation.plan_findings(self.base, "FEAT-001")
        self.assertIn("TASK-001-9: plan section names no active task", found)

    def test_retired_fields_and_code_files_are_caught(self):
        self.assertTrue(markdown.RETIRED_TASK_FIELDS.match("Touches: src/x.py"))
        self.assertTrue(markdown.RETIRED_TASK_FIELDS.match("Stack: java 21"))
        self.assertTrue(task_validation.CODE_FILE.search("update refund.py first"))
        self.assertIsNone(task_validation.CODE_FILE.search("count days from delivery"))


if __name__ == "__main__":
    unittest.main()
