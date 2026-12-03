"""The owner may put the foundation decision off until sw-forge plans the first coding feature."""

import importlib.util
import io
import json
from contextlib import redirect_stdout
from pathlib import Path

from kitlib import forge_scope, foundation, stack
from tests import test_forge_scope, test_workflow

ROOT = Path(__file__).resolve().parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


foundation_cli = _load("foundation_cli", "skills/_shared/scripts/foundation.py")
start = _load("start_for_defer", "skills/sw-start/scripts/start.py")


class DeferTests(test_workflow.WorkflowTestCase):
    # Borrow the helpers only; inheriting ForgeScopeTests would rerun its tests here.
    signoff = "optional"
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
        text = __import__("re").sub(r"\nsignoffs:\n(  - .*\n)+", "\n", text)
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
