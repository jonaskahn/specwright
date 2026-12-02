"""The delivery chain: layers confirmed in order, hashes linking them, decisions flowing back."""

import importlib.util
import sys
from pathlib import Path

from kitlib import chain, frontmatter, hashing, task_validation
from tests import test_forge_scope as _forge
from tests.support import put
from tests.test_workflow import WorkflowTestCase

SKILLS = Path(__file__).resolve().parents[2] / "skills"
EPIC = (
    "---\nid: EPIC-001\ntype: epic\nscope: REF\ntitle: Refunds\nstatus: draft\n---\n\n"
    "## Outcome\n\nCustomers get money back.\n"
)


class ChainTests(WorkflowTestCase):
    signoff = "optional"
    tasks = _forge.ForgeScopeTests.tasks
    accepted = _forge.ForgeScopeTests.accepted
    plan = _forge.ForgeScopeTests.plan

    def setUp(self):
        super().setUp()
        self.epic = self.base / "epics/EPIC-001/EPIC-001--refunds.md"
        put(self.epic, EPIC)
        self.draft.write_text(frontmatter.update(self.draft.read_text(), {"epic": ["EPIC-001"]}))

    def accept_story(self):
        self.accepted()
        stamp = chain.story_stamp(
            self.base, "FEAT-001", frontmatter.parse(self.draft.read_text()).fm
        )
        self.draft.write_text(frontmatter.update(self.draft.read_text(), stamp))

    def dec(self, ident="DEC-009", affects="REF:FEAT-001"):
        put(
            self.base / f"records/{ident}.md",
            f"---\nid: {ident}\ntype: dec\nstatus: accepted\naffects: [{affects}]\n---\n\n"
            "Use cards only.\n",
        )

    def test_stories_wait_for_every_epic_to_be_confirmed(self):
        self.assertTrue(chain.gate(self.base, "stories"))
        chain.confirm_epic(self.base, "EPIC-001", "human")
        self.assertEqual(chain.gate(self.base, "stories"), [])
        self.epic.write_text(self.epic.read_text() + "\nA new scope line.\n")
        self.assertIn("stale", chain.gate(self.base, "stories")[0])

    def test_confirming_an_epic_approves_it_once(self):
        from kitlib import progress

        self.assertEqual(progress.status_of(self.epic), "draft")
        chain.confirm_epic(self.base, "EPIC-001")
        self.assertEqual(progress.status_of(self.epic), "approved")
        progress.set_status(self.epic, "in-progress")
        chain.confirm_epic(self.base, "EPIC-001")  # a later confirm never resets the status
        self.assertEqual(progress.status_of(self.epic), "in-progress")

    def test_editing_the_epic_makes_its_accepted_story_stale(self):
        chain.confirm_epic(self.base, "EPIC-001")
        self.accept_story()
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["story"]["state"], "confirmed")
        self.epic.write_text(self.epic.read_text() + "\nChanged.\n")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["story"]["state"], "stale-epic")

    def test_tasks_wait_for_stories_and_plans_wait_for_confirmed_tasks(self):
        chain.confirm_epic(self.base, "EPIC-001")
        self.assertTrue(chain.gate(self.base, "tasks"))
        self.accept_story()
        self.assertEqual(chain.gate(self.base, "tasks"), [])
        self.tasks()
        self.assertIn("unconfirmed", " ".join(chain.gate(self.base, "plans")))
        chain.confirm_tasks(self.base, "FEAT-001", "agent")
        self.assertEqual(chain.gate(self.base, "plans"), [])
        row = chain.feature_state(self.base, "FEAT-001")["tasks"]
        self.assertEqual((row["state"], row["by"]), ("confirmed", "agent"))

    def test_stale_tasks_cannot_be_confirmed(self):
        self.tasks()
        text = self.draft.read_text()
        self.draft.write_text(text.replace("\n---\n", "\n---\n\nA changed purpose.\n", 1))
        with self.assertRaisesRegex(ValueError, "stale against the story"):
            chain.confirm_tasks(self.base, "FEAT-001")

    def test_a_decision_flows_down_to_every_layer_until_taken_in(self):
        chain.confirm_epic(self.base, "EPIC-001")
        self.accept_story()
        self.tasks()
        chain.confirm_tasks(self.base, "FEAT-001")
        self.plan()
        self.dec(affects="REF:FEAT-001")
        row = chain.feature_state(self.base, "FEAT-001")
        self.assertEqual(row["story"]["pending"], ["DEC-009"])
        self.assertEqual(row["tasks"]["pending"], ["DEC-009"])
        self.assertEqual(row["plan"]["pending"], ["DEC-009"])
        self.assertTrue(any("DEC-009" in p for p in chain.gate(self.base, "plans")))
        chain.confirm_tasks(self.base, "FEAT-001")
        chain.apply(self.base, "DEC-009", "FEAT-001", "plan")
        row = chain.feature_state(self.base, "FEAT-001")
        self.assertEqual((row["tasks"]["pending"], row["plan"]["pending"]), ([], []))

    def test_an_epic_decision_reaches_the_epic_and_its_features(self):
        chain.confirm_epic(self.base, "EPIC-001")
        self.accept_story()
        self.dec(affects="REF:EPIC-001")
        self.assertEqual(chain.epic_state(self.base, "EPIC-001")["pending"], ["DEC-009"])
        self.assertEqual(
            chain.feature_state(self.base, "FEAT-001")["story"]["pending"], ["DEC-009"]
        )
        chain.confirm_epic(self.base, "EPIC-001")
        self.assertEqual(chain.epic_state(self.base, "EPIC-001")["pending"], [])

    def test_edited_tasks_make_the_plan_stale(self):
        self.tasks()
        self.plan()
        chain.stamp_plan(self.base, "FEAT-001")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["plan"]["state"], "present")
        path = self.base / "tasks/FEAT-001/FEAT-001.tasks.md"
        path.write_text(path.read_text() + "\nExtra note.\n")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["plan"]["state"], "stale-tasks")
        found = task_validation.plan_findings(self.base, "FEAT-001")
        self.assertTrue(any("plan is stale" in f for f in found))

    def test_forge_refuses_tasks_nobody_confirmed(self):
        sys.path.insert(0, str(SKILLS / "sw-forge/scripts"))
        spec = importlib.util.spec_from_file_location(
            "sw_forge_tasks_chain", SKILLS / "sw-forge/scripts/tasks.py"
        )
        tasks_cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tasks_cli)
        chain.confirm_epic(self.base, "EPIC-001")
        self.accept_story()
        self.tasks()
        self.assertEqual(tasks_cli.main(["--cwd", str(self.base), "--feat", "FEAT-001"]), 1)
        chain.confirm_tasks(self.base, "FEAT-001")
        self.assertNotEqual(hashing.draft_hash(self.draft.read_text()), "", "story hash available")

    def test_unknown_confirmer_is_refused(self):
        with self.assertRaisesRegex(ValueError, "human, agent or both"):
            chain.confirm_epic(self.base, "EPIC-001", "robot")


class PlanSizeTests(WorkflowTestCase):
    signoff = "optional"

    def write(self, *tasks):
        """Tasks with no plan yet: each Do step weighs one file until the plan names them."""
        body = "".join(
            f"### {tid} — [backend] Step\nStatus: not-started\nTraces to: AC-001-1\nDo:\n"
            + "".join(f"  {n + 1}. step {n + 1}\n" for n in range(len(files.split(","))))
            + "Done when: it works\n"
            for tid, files in tasks
        )
        put(self.base / "tasks/FEAT-001/FEAT-001.tasks.md", "---\nfeat: FEAT-001\n---\n" + body)

    def test_a_planned_task_weighs_its_plan_files_not_its_steps(self):
        self.write(("TASK-001-1", "one"))
        files = " · ".join(f"src/a{n}.py (new)" for n in range(9))
        put(
            self.base / "plans/FEAT-001/FEAT-001.plan.md",
            "---\nfeat: FEAT-001\n---\n### TASK-001-1 — [backend] Step\n"
            f"Files: {files}\nChange: x\nTests: y\n",
        )
        size = self.size()
        self.assertEqual((size["mode"], size["too_big"]), ("split", ["TASK-001-1"]))

    def size(self, budget=8):
        from kitlib import forge_scope

        return forge_scope.plan_size(self.base, "FEAT-001", budget)

    def test_a_small_story_is_planned_whole(self):
        self.write(("TASK-001-1", "a.py, b.py"), ("TASK-001-2", "c.py"))
        self.assertEqual(self.size()["mode"], "whole")

    def test_a_big_story_is_planned_task_by_task(self):
        self.write(
            ("TASK-001-1", ", ".join(f"a{n}.py" for n in range(5))),
            ("TASK-001-2", ", ".join(f"b{n}.py" for n in range(5))),
        )
        self.assertEqual(self.size()["mode"], "by-task")

    def test_a_task_bigger_than_a_session_must_be_split_first(self):
        self.write(("TASK-001-1", ", ".join(f"a{n}.py" for n in range(9))))
        size = self.size()
        self.assertEqual((size["mode"], size["too_big"]), ("split", ["TASK-001-1"]))
