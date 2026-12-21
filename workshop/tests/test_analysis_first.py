"""Analysis-first rules: discovery questions on an idea, the split gate, light depth, sessions."""

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

from kitlib import purpose, recordops, schema, workspace
from tests.test_workflow import WorkflowTestCase

SKILLS = Path(__file__).resolve().parents[2] / "skills"

BRIEF = """---
id: IDEA-preorder
type: idea
title: Pre-order coffee
---

## Purpose card

Busy office workers in Hanoi get their morning coffee without queuing, so pilot shops sell more.

- Direction: test first — reason: three shop owners will try it.
- Appetite: light; first release a four-week pilot.
- Value: {value}

## Riskiest assumptions

- Shops can confirm an order within two minutes at peak — 90% — {who} (Q-002).

## Mockup map

{mockups}
"""


def write_brief(base, value="Shops pay a small monthly fee.", who="owner-stated", mockups=None):
    ideas = base / "analysis/ideas"
    ideas.mkdir(parents=True, exist_ok=True)
    mockups = mockups or "- Shop list → finding an open shop → Order and pick up"
    path = ideas / "IDEA-preorder.md"
    path.write_text(BRIEF.format(value=value, who=who, mockups=mockups))
    return path


def _load(path: Path, name: str):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DiscoveryQuestionTests(WorkflowTestCase):
    approvers = ()

    def setUp(self):
        super().setUp()
        self.ctx = recordops.Ctx(self.root, "REF", "sw-craft", today="2026-11-30")
        self.brief = write_brief(self.base)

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
            self.ctx, ["Order and pick up"], [], "Pre-order", who, ideas=["IDEA-preorder"]
        )

    def test_a_question_can_name_an_idea_brief_before_any_feature_exists(self):
        self.assertTrue(self.ask().startswith("Q-"))

    def test_an_idea_without_a_brief_is_refused(self):
        with self.assertRaisesRegex(recordops.RecordError, "no brief"):
            recordops.question_new(self.ctx, "Who pays?", ["IDEA-missing"], "owner")

    def test_the_split_waits_for_a_blocking_discovery_question(self):
        qid = self.ask()
        self.agree()
        with self.assertRaisesRegex(recordops.RecordError, qid):
            self.split()

    def agree(self):
        shown = purpose.purpose_hash(self.brief.read_text())
        purpose.agree(self.base, "IDEA-preorder", shown)

    def test_a_non_blocking_question_does_not_hold_the_split(self):
        self.ask(blocking=False)
        self.agree()
        self.assertIn("DEC-001", self.split().made)

    def test_the_split_needs_the_owners_agreement_to_the_purpose_card(self):
        with self.assertRaisesRegex(recordops.RecordError, "agreement .* is none"):
            self.split()

    def test_editing_the_brief_after_agreement_makes_it_stale(self):
        self.agree()
        self.brief.write_text(self.brief.read_text() + "\nA new thought.\n")
        with self.assertRaisesRegex(recordops.RecordError, "is stale"):
            self.split()


class PurposeCardTests(WorkflowTestCase):
    approvers = ()

    def test_a_complete_card_passes(self):
        write_brief(self.base)
        self.assertEqual(purpose.check(self.base, "IDEA-preorder"), ([], []))

    def test_unknown_value_blocks_at_full_depth_and_warns_at_light(self):
        write_brief(self.base, value="Unknown — Q-004")
        errors, _ = purpose.check(self.base, "IDEA-preorder", "full")
        self.assertTrue(any("Value" in e for e in errors))
        errors, warnings = purpose.check(self.base, "IDEA-preorder", "light")
        self.assertEqual(errors, [])
        self.assertTrue(any("Value" in w for w in warnings))

    def test_an_analyst_recommended_assumption_is_raised_for_discussion(self):
        write_brief(self.base, who="analyst-recommended, accepted by the owner")
        errors, warnings = purpose.check(self.base, "IDEA-preorder")
        self.assertEqual(errors, [])
        self.assertTrue(any("discuss" in w for w in warnings))

    def test_an_unmapped_screen_blocks(self):
        write_brief(self.base, mockups="- Order status screen")
        errors, _ = purpose.check(self.base, "IDEA-preorder")
        self.assertTrue(any("Mockup map" in e for e in errors))

    def test_agreement_needs_the_hash_the_owner_saw(self):
        write_brief(self.base)
        with self.assertRaisesRegex(ValueError, "the brief changed"):
            purpose.agree(self.base, "IDEA-preorder", "sha256:000000000000")
        self.assertEqual(purpose.status(self.base, "IDEA-preorder"), "none")


class LightDepthTests(WorkflowTestCase):
    approvers = ()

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
    def block(title, files):
        # Session weight is the number of files the task's plan section names.
        return SimpleNamespace(title=title, files=[f.strip() for f in files.split(",")])

    def pack(self, blocks, budget):
        written = [Path(f"{tid}.md") for tid in blocks]
        weights = {tid: len(b.files) for tid, b in blocks.items()}
        return self.tp._sessions(list(blocks), blocks, written, budget, weights)

    def test_every_session_ends_by_writing_the_status_back(self):
        tids = ["TASK-001-1", "TASK-001-2"]
        last = "\n".join(self.tp._last_step(self.base, "REF", "FEAT-001", tids))
        self.assertIn("## Last step: write the status back", last)
        for tid in tids:
            self.assertRegex(last, rf"forge\.py status {tid} done --scope REF --evidence")
        self.assertRegex(last, r"graph\.py build --scope REF")
        self.assertIn(".specwright/work/general/FEAT-001/INDEX.md`", last)
        self.assertIn("status of the plan and of the feature", last)
        folder = self.base / "work/general/FEAT-001/plans/prompts"
        folder.mkdir(parents=True, exist_ok=True)
        task = folder / "TASK-001-1.md"
        task.write_text("# TASK-001-1 — x\n\n## Goal\nx\n")
        sessions = [{"tasks": [("TASK-001-1", task)], "oversized": False, "weight": 1}]
        parts = {
            "context": "c",
            "dod": "d",
            "close": lambda ids, last: self.tp._last_step(self.base, "REF", "FEAT-001", ids),
        }
        (written,) = self.tp._write_sessions(folder, "FEAT-001", "s", "h", sessions, parts)
        text = written.read_text()
        self.assertLess(text.index("## Task TASK-001-1"), text.index("## Last step"))
        self.assertLess(text.index("the criteria met."), text.index("4. Last check (optional"))
        self.assertTrue(text.rstrip().endswith("not a silent change."))

    def test_a_session_is_not_the_last_while_tasks_wait_to_be_planned(self):
        """Plans come one session at a time, so the DoD waits for the feature's real end."""
        folder = self.base / "work/general/FEAT-001/plans/prompts"
        folder.mkdir(parents=True, exist_ok=True)
        task = folder / "TASK-001-1.md"
        task.write_text("# TASK-001-1 — x\n\n## Goal\nx\n")
        sessions = [{"tasks": [("TASK-001-1", task)], "oversized": False, "weight": 1}]
        seen = []
        parts = {
            "context": "c",
            "dod": "the feature is done",
            "final": False,
            "close": lambda ids, last: seen.append(last) or ["## Last step"],
        }
        (written,) = self.tp._write_sessions(folder, "FEAT-001", "s", "h", sessions, parts)
        self.assertNotIn("Feature DoD", written.read_text())
        self.assertEqual(seen, [False])
        parts["final"] = True
        (written,) = self.tp._write_sessions(folder, "FEAT-001", "s", "h", sessions, parts)
        self.assertIn("## Feature DoD (this is the last session", written.read_text())
        self.assertEqual(seen, [False, True])

    def test_every_session_writes_its_status_first_and_last(self):
        tids = ["TASK-001-1", "TASK-001-2"]
        first = "\n".join(self.tp._first_step(self.base, "REF", tids))
        self.assertIn("## First step: write the status", first)
        self.assertRegex(first, r"agents\.py working TASK-001-1 TASK-001-2 --scope REF")
        for tid in tids:
            self.assertRegex(first, rf"forge\.py status {tid} in-progress --scope REF")
        last = "\n".join(self.tp._last_step(self.base, "REF", "FEAT-001", tids))
        self.assertRegex(last, r"agents\.py done TASK-001-1 TASK-001-2 --scope REF")
        folder = self.base / "work/general/FEAT-001/plans/prompts"
        folder.mkdir(parents=True, exist_ok=True)
        task = folder / "TASK-001-1.md"
        task.write_text("# TASK-001-1 — x\n\n## Goal\nx\n")
        sessions = [{"tasks": [("TASK-001-1", task)], "oversized": False, "weight": 1}]
        parts = {
            "context": "c",
            "dod": "d",
            "open": lambda ids: self.tp._first_step(self.base, "REF", ids),
            "close": lambda ids, last: self.tp._last_step(self.base, "REF", "FEAT-001", ids),
        }
        (written,) = self.tp._write_sessions(folder, "FEAT-001", "s", "h", sessions, parts)
        text = written.read_text()
        self.assertLess(text.index("## First step"), text.index("## Context"))
        self.assertLess(text.index("## Task TASK-001-1"), text.index("## Last step"))

    def test_every_session_offers_a_review_last_and_only_when_a_reviewer_exists(self):
        tids = ["TASK-001-1"]
        middle = "\n".join(self.tp._last_step(self.base, "REF", "FEAT-001", tids))
        self.assertIn("4. Last check (optional)", middle)
        self.assertNotIn("reviewers.py", middle, "the agent checks its own; nothing is scanned")
        self.assertIn("look at the skills, agents and commands you have installed", middle)
        self.assertIn("I can review this session's changes", middle)
        self.assertIn("None installed: skip this step and say nothing", middle)
        self.assertNotIn("the verify command", middle)

    def test_a_plan_with_verify_makes_the_last_session_prove_the_gate(self):
        from kitlib import plan_doc
        from tests.support import PLAN, put

        path = put(self.base / "work/general/FEAT-001/plans/FEAT-001.plan.md", PLAN)
        plan = plan_doc.parse(path)
        tids = ["TASK-001-1"]
        middle = "\n".join(self.tp._last_step(self.base, "REF", "FEAT-001", tids, plan, False))
        self.assertRegex(
            middle,
            r"status TASK-001-1 done --scope REF --check format=<exit> --check lint=<exit> "
            r"--check test=<exit> --evidence",
        )
        self.assertIn("lint: `make lint`", middle)
        self.assertNotIn("verify --feat", middle, "only the last session verifies the feature")
        last = "\n".join(self.tp._last_step(self.base, "REF", "FEAT-001", tids, plan, True))
        self.assertRegex(
            last, r"verify --feat FEAT-001 --scope REF .*--check gate=<exit> --dod --evidence"
        )
        self.assertIn("coverage: `make coverage` · floor 80%", last)
        # The review comes after the gate and the offer to see it, as the very last check.
        self.assertIn("6. Last check (optional", last)
        self.assertLess(last.index("see it now"), last.index("6. Last check"))
        self.assertIn("I can review the whole feature's changes", last)
        self.assertIn("run the tests and the verify command again", last)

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


class LoopholeTests(WorkflowTestCase):
    approvers = ()

    def test_a_vague_value_still_blocks_at_full_depth(self):
        write_brief(self.base, value="TBD after the pilot.")
        errors, _ = purpose.check(self.base, "IDEA-preorder", "full")
        self.assertTrue(any("Value" in e for e in errors))

    def test_the_procedure_wording_is_also_raised_for_discussion(self):
        write_brief(self.base, who="recommended by the analyst, accepted by the owner")
        _, warnings = purpose.check(self.base, "IDEA-preorder")
        self.assertTrue(warnings)

    def test_a_recommended_direction_is_raised_for_discussion(self):
        path = write_brief(self.base)
        path.write_text(
            path.read_text().replace(
                "test first — reason", "test first (analyst-recommended) — reason"
            )
        )
        _, warnings = purpose.check(self.base, "IDEA-preorder")
        self.assertTrue(any("Purpose card" in w for w in warnings))

    def test_not_decided_does_not_answer_a_question(self):
        write_brief(self.base)
        ctx = recordops.Ctx(self.root, "REF", "sw-craft", today="2026-11-30")
        plan = recordops.question_new(ctx, "How will it make money?", ["IDEA-preorder"], "owner")
        recordops.execute(ctx, plan, "q-new", plan.made[0])
        who = recordops.decision_fields(ctx, "", "", "", "session", "")
        with self.assertRaisesRegex(recordops.RecordError, "does not answer"):
            recordops.question_answer(ctx, plan.made[0], "Not decided", who)


class ConfirmedByTests(WorkflowTestCase):
    approvers = ()

    def test_the_agreement_records_who_confirmed_it(self):
        path = write_brief(self.base)
        purpose.agree(
            self.base, "IDEA-preorder", purpose.purpose_hash(path.read_text()), by="agent"
        )
        self.assertEqual(purpose.confirmed_by(self.base, "IDEA-preorder"), "agent")
        self.assertEqual(purpose.status(self.base, "IDEA-preorder"), "fresh")

    def test_an_unknown_confirmer_is_refused(self):
        path = write_brief(self.base)
        with self.assertRaisesRegex(ValueError, "human, agent or both"):
            purpose.agree(
                self.base, "IDEA-preorder", purpose.purpose_hash(path.read_text()), by="x"
            )


class AcceptWithOpenQuestionTests(WorkflowTestCase):
    approvers = ()

    def test_a_feature_with_an_open_blocking_question_cannot_be_accepted(self):
        review = _load(SKILLS / "sw-craft/scripts/review.py", "sw_review_open_q")
        draft = self.base / "work/general/FEAT-001/FEAT-001.feature.md"
        found = [("Q-009", "Who confirms?")]
        args = SimpleNamespace(draft=draft, scope_id="REF")
        original = review.blockers.blocking_questions
        review.blockers.blocking_questions = lambda *a: found
        try:
            with self.assertRaisesRegex(review.review.ApprovalError, "Q-009"):
                review._require_no_open_questions(args)
            found.clear()
            review._require_no_open_questions(args)
        finally:
            review.blockers.blocking_questions = original

    def test_an_accept_gate_waits_for_the_confirmed_design(self):
        review = _load(SKILLS / "sw-craft/scripts/review.py", "sw_review_design_gate")
        draft = self.base / "work/general/FEAT-001/FEAT-001.feature.md"
        args = SimpleNamespace(draft=draft, scope_id="REF")
        review.designflow.update(
            self.base, "FEAT-001", {"design_gate": "accept", "design": "drawn"}
        )
        with self.assertRaisesRegex(review.review.ApprovalError, "design for FEAT-001"):
            review._require_no_open_questions(args)
        review.designflow.update(self.base, "FEAT-001", {"design_gate": "plan"})
        review._require_no_open_questions(args)


class FoundationSplitTests(WorkflowTestCase):
    approvers = ()

    def test_the_foundation_split_creates_feature_zero_in_its_own_group(self):
        record = _load(SKILLS / "_shared/scripts/record.py", "sw_record_foundation")
        code = record.main(
            ["accept-split", "--foundation", "--by", "human", "--cwd", str(self.base)]
        )
        self.assertEqual(code, 0)
        self.assertTrue((self.base / "work/foundation/FEAT-000/FEAT-000.feature.md").is_file())
        manifest = (self.base / "project.yaml").read_text()
        self.assertIn("name: foundation", manifest)


class FoundationShapeTests(WorkflowTestCase):
    NEXT = {
        "layers": {
            "backend": {"language": "typescript", "framework": "node"},
            "frontend": {"language": "typescript", "framework": "next", "build": "npm"},
        }
    }
    SPLIT = {
        "layers": {
            "backend": {"language": "go"},
            "frontend": {"language": "typescript", "framework": "react"},
        }
    }

    def test_one_full_stack_app_is_not_split_into_frontend_and_backend(self):
        from kitlib import foundation

        tooling = foundation.default_tooling(self.NEXT)
        self.assertEqual(tooling["shape"], "single")
        self.assertEqual(list(tooling["layers"]), ["frontend"])
        make = foundation.makefile(tooling, "Shop")
        self.assertNotIn("cd ", make)
        feature_doc = foundation.feature_sections(tooling, None, "000")["Context"]
        self.assertIn("one app at the repo root", feature_doc)
        self.assertNotIn("backend", feature_doc)

    def test_different_languages_suggest_separate_apps_and_ask_first(self):
        from kitlib import foundation

        self.assertEqual(foundation.suggested_shape(self.SPLIT), "split")
        first = foundation.questions(self.SPLIT)[0]
        self.assertEqual(first["key"], "shape")
        self.assertIn("separate apps", first["options"][0])
        tooling = foundation.default_tooling(self.SPLIT)
        self.assertIn("$(MAKE) -C backend ", foundation.makefile(tooling, "Shop"))

    def test_the_owner_can_choose_one_app_for_any_stack(self):
        from kitlib import foundation

        tooling = foundation.default_tooling(self.SPLIT, "single")
        self.assertEqual(len(tooling["layers"]), 1)
        self.assertNotIn("cd ", foundation.makefile(tooling, "Shop"))

    def test_a_single_layer_asks_no_shape_question(self):
        from kitlib import foundation

        profile = {"layers": {"mobile": {"framework": "flutter"}}}
        keys = [q["key"] for q in foundation.questions(profile)]
        self.assertNotIn("shape", keys)
        self.assertIn("The app", foundation.questions(profile)[0]["q"])


class MaterialQuestionTests(WorkflowTestCase):
    def test_the_first_run_always_asks_for_material_with_several_picks(self):
        start = _load(SKILLS / "sw-start/scripts/start.py", "sw_start_material")
        for surface in ({"empty": True}, {"readme": True, "docs": ["docs"]}):
            asked = start.intake_questions({}, surface)
            material = [q for q in asked if q["q"].startswith("What material")]
            self.assertEqual(len(material), 1)
            self.assertTrue(material[0]["multi"])
            self.assertIn("nothing yet, just the idea", material[0]["options"])
