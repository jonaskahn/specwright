"""The owner may put the foundation decision off until sw-forge plans the first coding feature."""

import importlib.util
import io
import json
from contextlib import redirect_stdout
from pathlib import Path

from kitlib import design, forge_scope, foundation, paths, recordops, skeleton, stack
from tests import test_forge_scope, test_workflow

ROOT = Path(__file__).resolve().parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


foundation_cli = _load("foundation_cli", "skills/_shared/scripts/foundation.py")
skeleton_cli = _load("skeleton_for_defer", "skills/_shared/scripts/skeleton.py")
record_cli = _load("record_for_defer", "skills/_shared/scripts/record.py")
start = _load("start_for_defer", "skills/sw-start/scripts/start.py")


class DeferTests(test_workflow.WorkflowTestCase):
    # Borrow the helpers only; inheriting ForgeScopeTests would rerun its tests here.
    tasks = test_forge_scope.ForgeScopeTests.tasks
    accepted = test_forge_scope.ForgeScopeTests.accepted
    lock_stack = test_forge_scope.ForgeScopeTests.lock_stack

    def setUp(self):
        super().setUp()
        self.lock_stack()
        self.ready()

    def ready(self, writes_code=True):
        """FEAT-001 accepted with confirmed tasks; `code: false` makes it documentation-only."""
        text = self.draft.read_text().replace("\ncode: false", "")
        if not writes_code:
            text = text.replace("\nstatus:", "\ncode: false\nstatus:", 1)
        text = __import__("re").sub(r"\nsignoffs:((\n *- .*)+| \[.*\])(?=\n)", "", text)
        self.draft.write_text(text)
        self.accepted()
        self.tasks()

    def cli(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            code = foundation_cli.main([*argv, "--cwd", str(self.root)])
        return code, json.loads(out.getvalue()) if code == 0 else None

    def tooling(self):
        return (stack.load(stack.path_for(self.root, "REF")) or {}).get("tooling")

    def test_defer_is_recorded_and_sw_start_stops_offering(self):
        self.assertEqual(self.cli("set", "--defer")[0], 0)
        self.assertEqual(foundation.decision(self.tooling()), "deferred")
        offer = start.foundation_state(self.root, "REF", {"registered": []})
        self.assertFalse(offer["suggest"])
        self.assertTrue(offer["deferred"])
        self.assertIn("sw-forge", offer["reason"])

    def test_forge_asks_before_planning_a_coding_feature(self):
        self.cli("set", "--defer")
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertEqual(answer["gate"], "foundation")
        self.assertEqual(answer["foundation"]["waiting"], ["FEAT-001"])
        self.assertEqual(
            [o["choice"] for o in answer["foundation"]["options"]],
            ["set up now", "decline", "not now"],
        )

    def test_not_now_plans_this_run_and_asks_again_next_time(self):
        self.cli("set", "--defer")
        once = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001", foundation_later=True)
        self.assertEqual(once["gate"], "proceed")
        self.assertEqual(once["foundation"]["decision"], "deferred")
        again = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertEqual(again["gate"], "foundation")

    def test_set_up_now_names_the_stack_and_the_skeleton_question(self):
        self.cli("set", "--defer")
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        then = answer["foundation"]["options"][0]["then"]
        self.assertIn("lock the stack first", then)
        self.assertIn("skeleton.py questions", then)
        self.assertLess(then.index("foundation.py questions"), then.index("skeleton.py questions"))
        self.assertLess(then.index("FEAT-000"), then.index("skeletons"))

    def run_cli(self, module, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            code = module.main([*argv, "--cwd", str(self.root)])
        text = out.getvalue().strip()
        return code, json.loads(text) if text.startswith("{") else text

    def test_the_real_order_after_a_deferral_reserves_foundation_then_skeletons(self):
        base = self.base
        self.cli("set", "--defer")
        self.assertEqual(
            forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")["gate"], "foundation"
        )
        self.assertEqual(self.cli("set", "--coverage", "80")[0], 0)
        code, out = self.run_cli(skeleton_cli, "questions")
        self.assertEqual(code, 0)
        self.assertEqual(self.run_cli(skeleton_cli, "set", "--yes")[0], 0)
        self.assertEqual(skeleton.decision(stack.load(stack.path_for(self.root, "REF"))), "yes")
        by = ["--by", "human", "--evidence-kind", "session"]
        code, out = self.run_cli(record_cli, "accept-split", "--foundation", *by)
        self.assertEqual(code, 0, out)
        self.assertEqual(paths.group_of(base, "FEAT-000"), "foundation")
        code, out = self.run_cli(skeleton_cli, "reserve")
        self.assertEqual(code, 0)
        self.assertEqual(len(out["reserve"]), 1)
        self.assertIn("--dry-run", out["run"])
        argv = ["accept-split", "--group", skeleton.GROUP, "--by", "human"]
        for item in out["reserve"]:
            argv += ["--item", item]
        self.assertEqual(self.run_cli(record_cli, *argv)[0], 0)
        # FEAT-001 is already a product feature: nothing is renumbered, the skeleton takes
        # the next free ID and lands in the foundation group.
        self.assertEqual(skeleton.reserved(base), {"backend": "FEAT-002"})
        self.assertEqual(paths.group_of(base, "FEAT-002"), "foundation")
        self.assertNotEqual(paths.group_of(base, "FEAT-001"), "foundation")

    def test_a_docs_only_feature_never_waits(self):
        self.cli("set", "--defer")
        self.ready(writes_code=False)
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertEqual(answer["gate"], "proceed")  # eligible, and nothing to ask
        self.assertEqual(answer["foundation"]["waiting"], [])

    def test_an_answer_or_a_decline_ends_the_deferral(self):
        self.cli("set", "--defer")
        code, data = self.cli("set", "--coverage", "80")
        self.assertEqual(code, 0)
        self.assertNotIn("deferred", data["tooling"])
        self.assertIn("layers", data["tooling"])  # started from the stack's defaults
        self.assertEqual(foundation.decision(self.tooling()), "chosen")
        self.cli("set", "--defer")
        self.assertEqual(self.tooling()["coverage"], 80)  # deferring keeps given answers
        self.cli("set", "--decline")
        self.assertEqual(foundation.decision(self.tooling()), "declined")
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertEqual(answer["gate"], "proceed")

    def test_decline_and_defer_together_are_refused(self):
        self.assertEqual(self.cli("set", "--decline", "--defer")[0], 2)

    def test_nothing_decided_does_not_stop_forge(self):
        self.assertEqual(foundation.decision(self.tooling()), "open")
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertEqual(answer["gate"], "proceed")


class DesignDecisionTests(test_workflow.WorkflowTestCase):
    """The design question depends on the stack, so a stack locked later asks it again."""

    def cli(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            code = foundation_cli.main([*argv, "--cwd", str(self.root)])
        return code, json.loads(out.getvalue()) if out.getvalue().strip() else None

    def tooling(self):
        return (stack.load(stack.path_for(self.root, "REF")) or {}).get("tooling")

    def setUp(self):
        super().setUp()
        ctx = recordops.Ctx(self.root, "REF", "sw-craft", today="2026-11-12")
        who = recordops.decision_fields(ctx, "PO", "Lan", "", "url", "https://e.test/split")
        plan = recordops.accept_split(ctx, [], [], "", who, foundation=True)
        recordops.execute(ctx, plan, "accept-split", ", ".join(plan.made))

    def ui_stack(self):
        path = stack.path_for(self.root, "REF")
        data = stack.load(path) or stack.empty()
        data["layers"] = {"frontend": {"language": "typescript", "framework": "react"}}
        stack.lock(data, stack.content_hash(data))
        stack.save(path, data)

    def test_without_a_ui_layer_the_design_question_is_not_asked(self):
        code, out = self.cli("questions")
        self.assertEqual(code, 0)
        self.assertNotIn("design", out)

    def test_a_ui_stack_without_mockups_still_asks_for_the_design_rules(self):
        self.ui_stack()
        code, out = self.cli("questions")
        self.assertEqual(out["design"]["undecided"], True)
        self.assertEqual(out["design"]["mockups"], 0)
        last = out["questions"][-1]["options"]
        self.assertIn("each screen written by its feature", last[0])
        self.assertEqual(self.cli("set", "--design", "foundation")[0], 2)
        self.assertEqual(self.cli("set", "--design", "per-feature")[0], 0)
        self.assertEqual(self.tooling()["design"], "per-feature")

    def test_the_design_skill_is_saved_and_shown(self):
        self.ui_stack()
        self.assertIsNone(self.cli("questions")[1]["design"]["skill"])
        self.assertEqual(self.cli("set", "--design-skill", "Not A Name")[0], 2)
        self.assertEqual(self.cli("set", "--design-skill", "design-engine")[0], 0)
        self.assertEqual(self.tooling()["design_skill"], "design-engine")
        self.assertTrue(design.external(self.tooling()))
        self.assertEqual(self.cli("questions")[1]["design"]["skill"], "design-engine")
        self.assertEqual(self.cli("set", "--design-skill", "self")[0], 0)
        self.assertFalse(design.external(self.tooling()))

    def test_who_draws_is_asked_until_someone_is_chosen(self):
        self.assertIsNone(design.drawer_question(stack.effective(self.root, "REF"), {}))
        self.ui_stack()
        ask = self.cli("questions")[1]["design"]["ask"][0]
        self.assertIn("reviews the built screens", ask["q"])
        self.assertIn("--design-skill <name>|self", ask["save"])
        self.assertEqual(self.cli("set", "--coverage", "80", "--design", "per-feature")[0], 0)
        self.assertEqual(self.cli("draft", "--feat", "FEAT-000")[0], 0)
        state = start.foundation_state(self.root, "REF", {"registered": []})
        self.assertEqual(state["design_skill"], "undecided")
        self.assertIn("--design-skill", state["action"])
        self.assertEqual(self.cli("set", "--design-skill", "self")[0], 0)
        self.assertNotIn("ask", self.cli("questions")[1]["design"])
        state = start.foundation_state(self.root, "REF", {"registered": []})
        self.assertNotIn("design_skill", state)

    def test_no_design_means_nobody_is_asked_to_draw(self):
        self.ui_stack()
        self.assertEqual(self.cli("set", "--design", "none")[0], 0)
        self.assertNotIn("ask", self.cli("questions")[1]["design"])

    def test_an_image_that_came_as_a_source_counts_as_a_mockup(self):
        self.ui_stack()
        raw = self.base / "inputs/sources/raw"
        raw.mkdir(parents=True, exist_ok=True)
        (raw / "Home Screen.PNG").write_bytes(b"png")
        code, out = self.cli("questions")
        self.assertEqual(out["design"]["mockups"], 1)
        self.assertIn("screens written now from the mockups", out["questions"][-1]["options"][0])
        self.assertEqual(self.cli("set", "--design", "foundation")[0], 0)

    def test_answers_given_before_the_ui_stack_leave_the_design_undecided(self):
        self.assertEqual(self.cli("set", "--coverage", "80")[0], 0)
        self.ui_stack()
        self.assertTrue(design.undecided(stack.effective(self.root, "REF"), self.tooling()))
        self.assertEqual(self.cli("draft", "--feat", "FEAT-000")[0], 2)
        code, out = self.cli("design-check", "--feat", "FEAT-000")
        self.assertEqual(code, 1)
        self.assertIn("no design decision", out["findings"][0])
        self.assertEqual(self.cli("set", "--design", "per-feature")[0], 0)
        code, out = self.cli("draft", "--feat", "FEAT-000")
        self.assertEqual(code, 0)
        # The foundation never writes the design: the project design set is the BA line's.
        self.assertFalse(any(f.endswith("DESIGN.md") for f in out["files"]), out)
        code, out = self.cli("design-check", "--feat", "FEAT-000")
        self.assertEqual(code, 1)
        self.assertTrue(any("not confirmed" in f for f in out["findings"]), out)
        state = start.foundation_state(self.root, "REF", {"registered": []})
        self.assertNotIn("design", state)

    def test_none_is_a_recorded_decision(self):
        self.assertEqual(self.cli("set", "--coverage", "80")[0], 0)
        self.ui_stack()
        self.assertEqual(self.cli("set", "--design", "none")[0], 0)
        self.assertFalse(design.undecided(stack.effective(self.root, "REF"), self.tooling()))
        code, out = self.cli("design-check", "--feat", "FEAT-000")
        self.assertEqual((code, out["design"]), (0, "none"))

    def test_sw_start_reports_a_drafted_foundation_with_no_design_decision(self):
        self.assertEqual(self.cli("set", "--coverage", "80")[0], 0)
        self.assertEqual(self.cli("draft", "--feat", "FEAT-000")[0], 0)
        self.ui_stack()
        state = start.foundation_state(self.root, "REF", {"registered": []})
        self.assertEqual(state["design"], "undecided")
        self.assertIn("--design", state["action"])
