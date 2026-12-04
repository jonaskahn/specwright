"""The plan states each fact once: Context for the feature, Files/Change/Tests per planned task.

What a task must achieve (Do, Done when, Stop and ask if) lives in the tasks file; the plan
never repeats it, and the plan check holds the plan to that shape.
"""

from kitlib import frontmatter, plan_doc, task_validation
from tests.support import VERIFY, put
from tests.test_task_progress import TaskProgressTests

CONTEXT = (
    "## Context\n\nApproach: a refund module beside orders.\n"
    "Read first: src/orders/service.py:40 (service pattern)\n"
    "Commands: test `make test` · gate `make check`\n\n"
)
REST = (
    "## Feature DoD\n\n- AC-001-1 and AC-001-2 proven.\n\n"
    + VERIFY
    + "## Open Dev questions\n\nNone\n\n"
)


def task_section(tid, skip=None, files="src/refunds/{n}.py (new)"):
    lines = {
        "Files": files.format(n=tid[-1]),
        "Change": "RefundService.request(order, now) -> RefundRequest",
        "Tests": "day 3 → pending 500 · day 15 → refused",
    }
    body = "".join(f"{k}: {v}\n" for k, v in lines.items() if k != skip)
    return f"### {tid} — [backend] Do it\n{body}\n"


class PlanDetailTests(TaskProgressTests):
    def plan(
        self,
        tasks=("TASK-001-1", "TASK-001-2"),
        listed=None,
        skip=None,
        one="planned",
        two="planned",
        head=CONTEXT + REST,
        files="src/refunds/{n}.py (new)",
    ):
        self.tasks(one=one, two=two)
        (self.root.parent / "src/refunds").mkdir(parents=True, exist_ok=True)  # code root
        text = head + "".join(task_section(t, skip, files) for t in tasks)
        fm = {"feat": "FEAT-001", "type": "plan", "tasks": list(listed or tasks)}
        put(
            self.base / "work" / "general" / "FEAT-001" / "plans" / "FEAT-001.plan.md",
            frontmatter.render(fm, text),
        )
        return task_validation.plan_findings(self.base, "FEAT-001")

    def test_a_complete_plan_has_no_findings(self):
        self.assertEqual(self.plan(), [])

    def test_each_planned_task_needs_files_change_and_tests(self):
        for field in plan_doc.TASK_FIELDS:
            self.assertIn(f"TASK-001-1: plan section has no {field}: line", self.plan(skip=field))

    def test_the_old_fields_are_not_required(self):
        found = self.plan()
        for old in ("DoD", "Accepts", "Coverage", "Interfaces", "Existing code", "Steps"):
            self.assertFalse([f for f in found if old in f], old)

    def test_context_needs_approach_read_first_and_commands(self):
        found = self.plan(head="## Context\n\nApproach: x\n\n" + REST)
        self.assertIn("FEAT-001: Context has no Read first: line", found)
        self.assertIn("FEAT-001: Context has no Commands: line", found)

    def test_every_feature_section_is_required(self):
        found = self.plan(head=CONTEXT)
        self.assertIn("FEAT-001: plan section 'Feature DoD' is missing", found)
        self.assertIn("FEAT-001: plan section 'Open Dev questions' is missing", found)

    def test_the_front_matter_must_list_every_section(self):
        found = self.plan(listed=["TASK-001-1"])
        self.assertTrue(any("must list every section" in f for f in found), found)

    def test_a_partial_plan_covers_only_the_planned_tasks(self):
        found = self.plan(tasks=("TASK-001-1",), two="not-started")
        self.assertEqual(found, [])
        report = task_validation.planning(self.base, "FEAT-001")
        self.assertEqual((report["planned"], report["pending"]), (["TASK-001-1"], ["TASK-001-2"]))

    def test_a_section_for_a_not_started_task_is_refused(self):
        found = self.plan(tasks=("TASK-001-1",), one="not-started", two="not-started")
        self.assertIn(f"TASK-001-1: {task_validation.NOT_STARTED_SECTION}", found)

    def test_a_planned_task_without_a_section_is_refused(self):
        found = self.plan(tasks=("TASK-001-1",))
        self.assertIn("TASK-001-2: plan section is missing", found)

    def test_two_tasks_changing_one_file_must_depend_on_each_other(self):
        found = self.plan(files="src/refunds/shared.py (changed)")
        self.assertTrue(any("change the same file" in f for f in found), found)

    def test_a_new_file_needs_an_existing_parent_folder(self):
        found = self.plan(files="src/nowhere/{n}.py (new)")
        self.assertTrue(any("needs a registered code root" in f for f in found), found)

    def test_files_parse_marks_and_separators(self):
        self.assertEqual(
            plan_doc.parse_files("a/b.py (new) · c.py (changed) · `d.py` · UNKNOWN"),
            [("a/b.py", "new"), ("c.py", "changed"), ("d.py", "changed")],
        )

    def test_the_task_must_not_name_code_files(self):
        self.tasks()
        path = self.base / "work/general/FEAT-001/FEAT-001.tasks.md"
        path.write_text(
            path.read_text()
            .replace("  1. Record the request as pending.", "  1. Edit refunds/service.py.")
            .replace("Done when: a late request is refused", "Done when: refused\nTouches: x.py")
        )
        _, found, _ = task_validation.check(self.base, "FEAT-001")
        self.assertTrue(any("names the code file refunds/service.py" in f for f in found), found)
        self.assertTrue(any("Touches belongs in the plan" in f for f in found), found)
