"""Analysis-first rules: discovery questions on an idea, the split gate, light depth, sessions."""

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

from kitlib import recordops, schema, workspace
from tests.test_workflow import WorkflowTestCase

SKILLS = Path(__file__).resolve().parents[2] / "skills"


def _load(path: Path, name: str):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DiscoveryQuestionTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def setUp(self):
        super().setUp()
        self.ctx = recordops.Ctx(self.root, "REF", "sw-craft", today="2026-11-30")
        ideas = self.base / "analysis/ideas"
        ideas.mkdir(parents=True, exist_ok=True)
        (ideas / "IDEA-preorder.md").write_text("---\nid: IDEA-preorder\ntype: idea\n---\n")

    def ask(self, blocking=True):
        plan = recordops.question_new(
            self.ctx,
            "Pay in the app or at the counter?",
            ["IDEA-preorder"],
            "owner",
            blocking=blocking,
        )
        recordops.execute(self.ctx, plan, "q-new", ", ".join(plan.made))
        return plan.made[0]

    def split(self):
        who = recordops.decision_fields(self.ctx, "", "", "", "session", "")
        return recordops.accept_split(
            self.ctx, ["Order and pick up"], [], [], "Pre-order", who, ideas=["IDEA-preorder"]
        )

    def test_a_question_can_name_an_idea_brief_before_any_feature_exists(self):
        self.assertTrue(self.ask().startswith("Q-"))

    def test_an_idea_without_a_brief_is_refused(self):
        with self.assertRaisesRegex(recordops.RecordError, "no brief"):
            recordops.question_new(self.ctx, "Who pays?", ["IDEA-missing"], "owner")

    def test_the_split_waits_for_a_blocking_discovery_question(self):
        qid = self.ask()
        with self.assertRaisesRegex(recordops.RecordError, qid):
            self.split()

    def test_a_non_blocking_question_does_not_hold_the_split(self):
        self.ask(blocking=False)
        self.assertIn("DEC-001", self.split().made)


class LightDepthTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def test_light_depth_with_optional_signoff_needs_no_debate(self):
        review = _load(SKILLS / "sw-craft/scripts/review.py", "sw_review_light")
        self.assertFalse(review._light(self.base))
        workspace.set_governance(self.root, "REF", "depth", "light")
        self.assertTrue(review._light(self.base))

    def test_depth_and_session_are_governance_settings(self):
        gov = workspace.governance(self.root, "REF")
        self.assertEqual((gov["depth"], gov["session"]), ("full", "medium"))
        workspace.set_governance(self.root, "REF", "session", "small")
        self.assertEqual(workspace.governance(self.root, "REF")["session"], "small")


class SessionPackingTests(WorkflowTestCase):
    def setUp(self):
        super().setUp()
        self.tp = _load(SKILLS / "sw-forge/scripts/task_prompts.py", "sw_task_prompts")

    @staticmethod
    def block(title, touches):
        return SimpleNamespace(
            title=title, field_line=lambda name: touches if name == "Touches" else ""
        )

    def pack(self, blocks, budget):
        written = [Path(f"{tid}.md") for tid in blocks]
        return self.tp._sessions(list(blocks), blocks, written, budget)

    def test_a_small_feature_becomes_one_session(self):
        blocks = {
            "TASK-001-1": self.block("[backend] Store order", "a.py"),
            "TASK-001-2": self.block("[backend] Accept order", "b.py, c.py"),
            "TASK-001-3": self.block("[frontend] Show status", "d.tsx"),
        }
        sessions = self.pack(blocks, schema.SESSION_BUDGET["medium"])
        self.assertEqual(len(sessions), 1)
        self.assertEqual(sessions[0]["weight"], 4)

    def test_a_task_over_the_budget_gets_its_own_flagged_session(self):
        big = ", ".join(f"f{n}.py" for n in range(6))
        blocks = {
            "TASK-001-1": self.block("[backend] Small", "a.py"),
            "TASK-001-2": self.block("[backend] Huge", big),
        }
        sessions = self.pack(blocks, schema.SESSION_BUDGET["small"])
        self.assertEqual(len(sessions), 2)
        self.assertFalse(sessions[0]["oversized"])
        self.assertTrue(sessions[1]["oversized"])

    def test_a_third_layer_starts_a_new_session(self):
        blocks = {
            "TASK-001-1": self.block("[data] Table", "m.sql"),
            "TASK-001-2": self.block("[backend] API", "a.py"),
            "TASK-001-3": self.block("[frontend] Screen", "s.tsx"),
        }
        self.assertEqual(len(self.pack(blocks, 15)), 2)
