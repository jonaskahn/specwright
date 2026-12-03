"""Stack advisor: ask about the app first, then two or three complete options to choose from."""

import importlib.util
import io
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import stack, stack_advisor
from tests import test_workflow

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "stack_cli", ROOT / "skills/_shared/scripts/stack.py"
)
stack_cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stack_cli)
_spec = importlib.util.spec_from_file_location(
    "start_adv", ROOT / "skills/sw-start/scripts/start.py"
)
start = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(start)


def option(oid, name, layers):
    return {
        "id": oid,
        "name": name,
        "summary": "One app for browser and phone.",
        "layers": layers,
        "hosting": "a managed host, about 20 USD a month",
        "good_for": "launching fast",
        "tradeoffs": {t: f"{t} is fine" for t in stack_advisor.TRADEOFFS},
        "why": "customers on phones and the web; agents will build it",
        "sources": ["https://example.org/releases"],
    }


A = option(
    "A",
    "One web app",
    {"frontend": {"language": "typescript", "framework": "next", "framework_version": "16"}},
)
B = option(
    "B",
    "Python service",
    {
        "backend": {
            "language": "python",
            "version": "3.13",
            "framework": "django",
            "framework_version": "6.0",
        }
    },
)


class AdvisorTests(test_workflow.WorkflowTestCase):
    def cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = stack_cli.main([*argv, "--cwd", str(self.root)])
        return code, out.getvalue(), err.getvalue()

    def test_questions_are_about_the_app_not_technology(self):
        code, out, _ = self.cli("advise", "questions")
        self.assertEqual(code, 0)
        # What the owner sees: the question, its choices and any follow-up (not `settles`,
        # which is the agent's note).
        seen = [
            [q["q"], q["options"], q.get("follow_up", "")] for q in json.loads(out)["questions"]
        ]
        text = json.dumps(seen).lower()
        for word in ("framework", "database", "react", "python", "kubernetes"):
            self.assertNotIn(word, text)

    def test_options_need_answers_and_complete_tradeoffs(self):
        options = self.root / "options.json"
        options.write_text(json.dumps([A, B]))
        code, _, err = self.cli("advise", "options", "--file", str(options))
        self.assertEqual(code, 2)
        self.assertIn("ask about the app first", err)
        self.cli(
            "advise",
            "answer",
            "users=our customers",
            "devices=web, phone",
            "data=simple lists",
            "people=AI agents, with me checking",
        )
        broken = dict(B, tradeoffs={"cost": "low"}, sources=[])
        options.write_text(json.dumps([A, broken]))
        code, _, err = self.cli("advise", "options", "--file", str(options))
        self.assertEqual(code, 2)
        self.assertIn("tradeoff hiring is missing", err)
        self.assertIn("sources must list", err)
        options.write_text(json.dumps([A]))
        self.assertIn("two or three", self.cli("advise", "options", "--file", str(options))[2])
        options.write_text(json.dumps([A, B]))
        self.assertEqual(self.cli("advise", "options", "--file", str(options))[0], 0)

    def test_choosing_proposes_and_locking_still_needs_a_yes(self):
        self.cli("advise", "answer", "users=me", "devices=web", "data=lists", "people=agents")
        options = self.root / "options.json"
        options.write_text(json.dumps([A, B]))
        self.cli("advise", "options", "--file", str(options))
        code, out, _ = self.cli("advise", "choose", "B")
        self.assertEqual((code, json.loads(out)["decision"]), (0, "proposed"))
        data = stack.load(stack.path_for(self.root, "REF"))
        self.assertEqual(data["layers"]["backend"]["framework"], "django")
        self.assertEqual(data["advisor"]["chosen"], "B")
        self.assertIn("chose option B", data["history"][-1]["change"])
        self.assertNotEqual(data["status"], "locked")

    def test_sw_start_offers_the_advisor_or_respects_decide_later(self):
        self.assertTrue(start.stack_state(self.root, "REF")["advise"])
        self.cli("advise", "defer")
        state = start.stack_state(self.root, "REF")
        self.assertEqual((state["status"], state["advise"]), ("deferred", False))
