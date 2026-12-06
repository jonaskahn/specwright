"""A built feature does not change in place; a change to it is an increment. Hand-off menus."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import (
    chain,
    console_act,
    frontmatter,
    handoff,
    hashing,
    increment,
    lifecycle,
    progress,
    recordops,
)
from tests import test_lifecycle, test_progress, test_workflow
from tests.support import FEATURE_CHECKS, TASK_CHECKS, put

ROOT = Path(__file__).resolve().parents[2]


class Base(test_workflow.WorkflowTestCase):
    """The same project as the status tests: FEAT-001 accepted, tasks written, plan written."""

    approve = test_lifecycle.LifecycleTests.approve
    plan = test_lifecycle.LifecycleTests.plan
    forge = test_progress.StatusFlowTests.forge

    def setUp(self):
        super().setUp()
        self.approve()
        self.plan()
        self.plan_path = put(
            self.base / "work/general/FEAT-001/plans/FEAT-001.plan.md", test_progress.FULL_PLAN
        )


class BuiltTests(Base):
    """FEAT-001 is built: planned, every task done with checks, verified."""

    def setUp(self):
        super().setUp()
        self.forge("plan", "--feat", "FEAT-001")
        for tid in ("TASK-001-1", "TASK-001-2"):
            self.forge("status", tid, "done", *TASK_CHECKS, "--evidence", "make test -> ok")
        code, _ = self.forge(
            "verify", "--feat", "FEAT-001", *FEATURE_CHECKS, "--dod", "--evidence", "ok"
        )
        self.assertEqual(code, 0)
        self.assertTrue(increment.built(self.base, "FEAT-001"))

    def test_nothing_changes_a_built_feature_in_place(self):
        with self.assertRaisesRegex(ValueError, "record.py increment --of FEAT-001"):
            lifecycle.transition(self.base, "REF:FEAT-001", "return-spec")
        with self.assertRaisesRegex(ValueError, "is built"):
            chain.confirm_tasks(self.base, "FEAT-001")
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            code = test_progress.forge.main(["plan", "--feat", "FEAT-001", "--cwd", str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("is built", err.getvalue())
        self.assertEqual(progress.status_of(self.draft), "done")

    def test_an_increment_reserves_a_new_feature_beside_the_built_one(self):
        ctx = recordops.Ctx(self.root, "REF", "sw-craft")
        plan = recordops.increment_of(
            ctx, "FEAT-001", "Refund shipping too", "customers asked", {"decided_by": "self"}
        )
        warnings = recordops.execute(ctx, plan, "increment", ", ".join(plan.made))
        self.assertEqual(warnings, [])
        new, cr = plan.made[0], plan.made[1]
        self.assertTrue(new.startswith("FEAT-") and new != "FEAT-001", plan.made)
        self.assertTrue((self.base / "work/general" / new).is_dir(), "same group as the built one")
        text = next((self.base / "records/changes").glob(f"{cr}--*.md")).read_text()
        for line in ("subtype: increment", "base: REF:FEAT-001", f"increment: REF:{new}"):
            self.assertIn(line, text)
        self.assertEqual(progress.status_of(self.draft), "done", "the built story stays")

    def test_an_increment_is_only_for_a_built_feature(self):
        ctx = recordops.Ctx(self.root, "REF", "sw-craft")
        self.draft.write_text(self.draft.read_text().replace("status: done", "status: draft"))
        with self.assertRaisesRegex(recordops.RecordError, "change its story in place"):
            recordops.increment_of(ctx, "FEAT-001", "x change", "", {})

    def test_the_console_offers_only_an_increment_for_a_built_feature(self):
        offered = console_act.options(self.root, "REF:FEAT-001")
        self.assertEqual([a["action"] for a in offered["actions"]], ["increment"])
        self.assertEqual(offered["actions"][0]["step"], "next")
        checked = console_act.check(
            self.root,
            {
                "action": "increment",
                "key": "REF:FEAT-001",
                "fields": {
                    "title": "Refund shipping too",
                    "role": "PO",
                    "name": "Lan",
                    "evidence_kind": "url",
                    "evidence": "https://example.test/decision/7",
                },
            },
        )
        self.assertTrue(checked["ok"], checked)
        self.assertTrue(any(c.startswith("new records/changes/CR-") for c in checked["changed"]))

    def test_lint_flags_a_built_story_edited_by_hand(self):
        from tests.test_lint_rules import lint  # the linter module the rule tests load

        self.draft.write_text(self.draft.read_text().replace("5 days ago", "6 days ago"))
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            lint.main(["--root", str(self.root), "--gate", "review", "--format", "json"])
        rules = {f["rule"] for f in json.loads(out.getvalue())["findings"]}
        self.assertIn("L-085", rules)


def row(item, station, condition="in-progress", status="draft", blockers=()):
    return {
        "id": item,
        "station": station,
        "condition": condition,
        "status": status,
        "blockers": list(blockers),
    }


class MenuTests(Base):
    """What the person is offered when the chain ends."""

    def test_after_forge_implement_now_or_later(self):
        prompts = self.base / "work/general/FEAT-001/plans/prompts"
        prompts.mkdir(parents=True, exist_ok=True)
        (prompts / "SESSION-001.md").write_text("# Session 1\n")
        rows = [
            row("REF:FEAT-001", "plan", "complete", "ready-for-dev"),
            row("REF:FEAT-002", "plan", "in-progress", "ready-to-publish"),
            row("REF:FEAT-003", "spec", "not-started"),
        ]
        answer = handoff.decide(rows, done="sw-forge")
        self.assertEqual(answer["mode"], "continue", "without the menu the chain would roll on")
        answer["plan_next"] = ["REF:FEAT-002"]
        menu = handoff.suggest(answer, rows, self.base)
        self.assertEqual(menu["mode"], "stop")
        kinds = [(m["kind"], m["skill"]) for m in menu["menu"]]
        self.assertEqual(kinds[0], ("implement", None))
        self.assertIn(("next", "sw-forge"), kinds)
        self.assertIn(("next", "sw-craft"), kinds)
        self.assertEqual(kinds[-1], ("later", None))
        self.assertIn("SESSION-001.md", menu["menu"][0]["prompt"])
        self.assertIn("Implement now, or later?", menu["ask"])

    def test_after_craft_plan_craft_or_later(self):
        rows = [
            row("REF:FEAT-001", "plan", "blocked", "ready-to-publish"),
            row("REF:FEAT-002", "spec", "not-started"),
        ]
        answer = {
            "mode": "done",
            "done": "sw-craft",
            "plan_next": ["REF:FEAT-001"],
            "waiting": [],
            "complete": [],
        }
        menu = handoff.suggest(answer, rows, self.base)
        self.assertEqual([m["skill"] for m in menu["menu"]], ["sw-forge", "sw-craft", None])
        self.assertTrue(menu["menu"][0]["recommended"])

    def test_a_problem_an_earlier_step_owns_is_handed_back(self):
        rows = [
            row(
                "REF:FEAT-002",
                "plan",
                "blocked",
                "ready-to-publish",
                ["TASK-002-1 traces AC-002-9, which the story lacks"],
            )
        ]
        answer = handoff.decide(rows, done="sw-forge")
        self.assertEqual(answer["mode"], "stop")
        menu = handoff.suggest(answer, rows, self.base)
        first = menu["menu"][0]
        self.assertEqual(
            (first["kind"], first["skill"], first["recommended"]), ("handback", "sw-craft", True)
        )
        self.assertIn("Fix it first, or carry on?", menu["ask"])
        self.assertEqual(
            handoff.fixer({"station": "plan"}, "plan section missing for TASK-1"), "sw-forge"
        )

    def test_a_moving_chain_gets_no_menu(self):
        answer = {"mode": "continue", "done": "sw-craft"}
        self.assertNotIn("menu", handoff.suggest(answer, [], self.base))


class LayoutTests(Base):
    def test_actions_come_in_working_order(self):
        entries = [
            {"action": a, "enabled": e}
            for a, e in (
                ("return-spec", True),
                ("plan-ready", False),
                ("tasks-confirm", True),
                ("q-withdraw", True),
                ("story-accept", True),
            )
        ]
        laid = console_act._arrange(entries)
        self.assertEqual(
            [(e["action"], e["step"]) for e in laid],
            [
                ("story-accept", "next"),
                ("tasks-confirm", "next"),
                ("return-spec", "back"),
                ("q-withdraw", "back"),
                ("plan-ready", "next"),
            ],
        )


class NoInPlaceChange(Base):
    """Every other path that could edit a built feature points to an increment."""

    def setUp(self):
        super().setUp()
        self.forge("plan", "--feat", "FEAT-001")
        for tid in ("TASK-001-1", "TASK-001-2"):
            self.forge("status", tid, "done", *TASK_CHECKS, "--evidence", "make test -> ok")
        self.forge("verify", "--feat", "FEAT-001", *FEATURE_CHECKS, "--dod", "--evidence", "ok")
        self.assertTrue(increment.built(self.base, "FEAT-001"))

    def test_an_answer_cannot_amend_a_built_story(self):
        ctx = recordops.Ctx(self.root, "REF", "sw-craft")
        with self.assertRaisesRegex(recordops.RecordError, "answer with --no-change FEAT-001"):
            recordops.amendment_new(ctx, "FEAT-001", "5 days ago", "6 days ago")

    def test_a_change_request_points_to_an_increment(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "cr_cli", ROOT / "skills/sw-craft/scripts/cr.py"
        )
        cr = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cr)

        err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            code = cr.main(
                ["open", "--affects", "FEAT-001", "--title", "x", "--cwd", str(self.root)]
            )
        self.assertNotEqual(code, 0)
        self.assertIn("record.py increment --of FEAT-001", err.getvalue())

    def test_the_board_sends_a_decision_on_a_built_feature_to_an_increment(self):
        from kitlib import boards

        row = {
            "story": {"state": "confirmed", "pending": ["DEC-004"]},
            "tasks": {"state": "confirmed", "pending": []},
            "plan": {"tasks": 2, "covered": 2},
            "plans": [],
            "built": True,
        }
        said = boards._feature_next(self.base, "REF", "FEAT-001", row, {}, "done")
        self.assertIn("record.py increment --of FEAT-001", said)
        self.assertIn(
            "take decision DEC-004",
            boards._feature_next(self.base, "REF", "FEAT-001", {**row, "built": False}, {}, "done"),
        )


class NextTaskTests(Base):
    """`Next:` names a task that can start, not one still waiting for the task it split from.

    `Base.plan` writes two tasks; this class rewrites them as three and adds a dependency,
    then re-confirms the tasks and stamps the plan against them.
    """

    def setUp(self):
        super().setUp()
        from tests.support import task_block

        blocks = "\n".join(
            [task_block(n, done="observable criterion verified") for n in (1, 2)]
            + [task_block(3, done="observable criterion verified") + "Depends on: TASK-001-1\n"]
        )
        put(
            self.base / "work/general/FEAT-001/FEAT-001.tasks.md",
            frontmatter.render(
                {
                    "feat": "FEAT-001",
                    "status": "ready",
                    "spec_hash": hashing.draft_hash(self.draft.read_text()),
                },
                blocks,
            ),
        )
        plan = self.plan_path.read_text()
        plan = plan.replace(
            "tasks: [TASK-001-1, TASK-001-2]", "tasks: [TASK-001-1, TASK-001-2, TASK-001-3]"
        )
        plan += (
            "\n### TASK-001-3 — [backend] Criterion\n\nFiles: src/criterion_3.py (new)\n"
            "Change: meet criterion 3.\nTests: criterion 3 input → verified\n"
        )
        self.plan_path.write_text(plan)
        chain.confirm_tasks(self.base, "FEAT-001")
        chain.stamp_plan(self.base, "FEAT-001", self.plan_path)

    def _next(self) -> str:
        from kitlib import boards, markdown

        path = self.base / "work/general/FEAT-001/FEAT-001.tasks.md"
        body = frontmatter.parse(path.read_text()).body
        states = {t: markdown.task_progress(b) for t, b in markdown.task_blocks(body).items()}
        row = {
            "story": {"state": "confirmed", "pending": []},
            "tasks": {"state": "confirmed", "pending": []},
            "plan": {"tasks": 3, "covered": 3},
            "plans": [],
            "built": False,
        }
        return boards._feature_next(self.base, "REF", "FEAT-001", row, states, "tasks")

    def test_a_task_waiting_for_its_dependency_is_not_named(self):
        self.forge("plan", "--feat", "FEAT-001")
        for tid in ("TASK-001-1", "TASK-001-2"):
            code, _ = self.forge(
                "status", tid, "done", *TASK_CHECKS, "--evidence", "make test -> ok"
            )
            self.assertEqual(code, 0)
        self.assertEqual(self._next(), "build TASK-001-3")

    def test_among_the_open_tasks_the_lowest_id_starts(self):
        self.forge("plan", "--feat", "FEAT-001")
        self.assertEqual(self._next(), "build TASK-001-1")

    def test_when_every_open_task_waits_the_lowest_is_named(self):
        self.forge("plan", "--feat", "FEAT-001")
        code, _ = self.forge(
            "status", "TASK-001-2", "done", *TASK_CHECKS, "--evidence", "make test -> ok"
        )
        self.assertEqual(code, 0)
        self.assertEqual(self._next(), "build TASK-001-1")


class ProgressLines(unittest.TestCase):
    """Progress lines are left out of the tasks hashes in every form the task parser reads."""

    TEXT = (
        "---\nfeat: FEAT-001\n---\n\n### TASK-001-1 — [backend] Do it\nTraces to: AC-001-1\n"
        "Do:\n  1. Do it.\nDone when: done\n{status}\n"
    )

    def test_every_form_is_a_progress_line(self):
        plain = chain.covered_hash(self.TEXT.format(status="Status: planned"))
        for form in ("- Status: done", "* Status: done", "  Status : done", "Checks: test=0"):
            self.assertEqual(chain.covered_hash(self.TEXT.format(status=form)), plain, form)

    def test_a_plan_sealed_under_the_older_rule_still_holds(self):
        text = self.TEXT.format(status="- Status: planned")
        old = chain.covered_hash(text, chain.ALL, chain._PROGRESS_OLD)
        self.assertNotEqual(old, chain.covered_hash(text))
        self.assertTrue(chain._covers(text, chain.ALL, old))
        changed = text.replace("1. Do it.", "1. Do something else.")
        self.assertFalse(chain._covers(changed, chain.ALL, old), "an edited task is still stale")
