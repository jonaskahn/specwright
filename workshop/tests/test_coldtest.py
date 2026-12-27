"""The cold test: the brief a new agent gets, and what its answers must fit."""

import contextlib
import importlib.util
import io
import json
import re
import tempfile
import unittest
from pathlib import Path

from kitlib import coldtest, foundation, stack, workspace
from tests.support import put

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "coldtest_cli", ROOT / "skills/_shared/scripts/foundation.py"
)
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)

LAYER = {"language": "python", "structure": "layers"}
AGENTS = """# Shop

People buy books here. A mistake costs money.

## Where things are

| Path | Holds |
| --- | --- |
| `src/<package>/api/` | Endpoints only |
| `src/<package>/domain/` | The business rules |
| `tests/` | Tests |

## Read before you write

| You change | Read first |
| --- | --- |
| Any code | `docs/conventions/python.md` |
| An endpoint | also `docs/conventions/fastapi.md` |

## Commands

| Command | Does |
| --- | --- |
| `make check` | Everything |
"""


class ColdTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve()
        self.root = self.repo / ".specwright"
        workspace.init(self.root, "flat", "SHOP", "Shop")
        self.base = workspace.scope_dir(self.root, "SHOP")
        put(self.repo / "AGENTS.md", AGENTS)
        self.tooling({"backend": dict(LAYER)})

    def tooling(self, layers, **more):
        data = stack.empty()
        data["tooling"] = {"ai_workflow": "agents", "layers": layers, **more}
        stack.save(stack.path_for(self.root, "SHOP"), data)

    def feature(self, feat="FEAT-001", title="FEAT-001 — Refund a paid order", front=""):
        put(
            self.base / f"work/general/{feat}/{feat}.feature.md",
            f"---\nid: {feat}\nstatus: draft\n{front}---\n\n# {title}\n",
        )

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(["cold-test", *args, "--cwd", str(self.root)])
        return code, json.loads(out.getvalue() or "{}"), err.getvalue()


class BriefTests(ColdTestCase):
    def test_the_brief_stands_alone(self):
        self.feature("FEAT-000", "FEAT-000 — Foundation")
        self.feature()
        code, out, err = self.run_cli("--dir", str(self.repo))
        self.assertEqual(code, 0, err)
        text = out["brief"]
        self.assertIn("You add this: Refund a paid order.", text)
        self.assertIn(str(self.repo), text)
        self.assertIn(coldtest.SILENT, text)
        self.assertIn("Change nothing", text)
        self.assertIsNone(foundation.TOOL_WORDS.search(text))
        self.assertIsNone(re.search(r"\bFEAT-\d|criteri|\bspec\b", text))
        form = json.loads(re.search(r"```json\n(.*?)```", text, re.S).group(1))
        self.assertEqual(list(form), ["purpose", "place", "read", "prove", "limits"])
        self.assertEqual(form["read"]["answer"], [])

    def test_a_change_in_plain_words(self):
        self.assertIn("--change", self.run_cli("--dir", str(self.repo))[2])
        out = self.run_cli("--dir", str(self.repo), "--change", "FEAT-004: send an invoice.")[1]
        self.assertIn("You add this: send an invoice. Which folder", out["brief"])
        self.assertEqual(self.run_cli("--change", "x")[0], 2, "it needs the repository")

    def test_several_apps_ask_which_project(self):
        self.feature()
        self.tooling({"backend": dict(LAYER), "mobile": {"language": "dart"}}, shape="split")
        put(self.repo / "backend/AGENTS.md", AGENTS)
        out = self.run_cli("--dir", str(self.repo))[1]
        self.assertIn("Which project does it belong to", out["brief"])

    def test_a_repository_without_the_file(self):
        self.feature()
        (self.repo / "AGENTS.md").unlink()
        code, _, err = self.run_cli("--dir", str(self.repo))
        self.assertEqual(code, 2)
        self.assertIn("no AGENTS.md", err)


GOOD = {
    "purpose": {"answer": "A book shop; a mistake costs money.", "from": "AGENTS.md:3"},
    "place": {"answer": "`src/shop/domain/`", "from": "AGENTS.md:10"},
    "read": {"answer": ["docs/conventions/python.md"], "from": "AGENTS.md:17"},
    "prove": {"answer": "Run `make check`.", "from": "AGENTS.md:24"},
    "limits": {"answer": "Never skip checks. Ask before a new dependency.", "from": "AGENTS.md:9"},
}


class AnswerTests(ColdTestCase):
    def setUp(self):
        super().setUp()
        self.feature()
        put(self.repo / "docs/conventions/python.md", "x")
        self.notes = put(
            self.base / "work/foundation/FEAT-000/foundation/notes.md", "# Notes\n\n## Facts\n"
        )

    def answer(self, *more, **changes):
        answers = {
            key: {**value, **({"right": True} if key in ("purpose", "limits") else {})}
            for key, value in GOOD.items()
        }
        for key, value in changes.items():
            answers[key] = {**answers[key], **value}
        path = put(self.root / "answers.json", json.dumps(answers))
        return self.run_cli("--dir", str(self.repo), "--answers", str(path), *more)

    def test_right_answers_are_kept_and_go_old_when_a_file_changes(self):
        code, out, err = self.answer()
        self.assertEqual((code, out["cold_test"], out["round"]), (0, "5 of 5 right", 1), err)
        self.assertEqual(len(out["show"]), 5, "fusion shows every answer")
        text = self.notes.read_text()
        self.assertTrue(text.startswith("# Notes"))
        self.assertEqual(text.count("## Cold test"), 1)
        self.answer()
        self.assertEqual(self.notes.read_text().count("## Cold test"), 1)
        now = coldtest.digest(self.repo, [])
        self.assertEqual(coldtest.state(text, now), "5 of 5 right")
        put(self.repo / "DESIGN.md", "another page")
        self.assertEqual(coldtest.digest(self.repo, []), now, "the design is no part of it")
        put(self.repo / "AGENTS.md", AGENTS + "\nMore.\n")
        self.assertIn("run it again", coldtest.state(text, coldtest.digest(self.repo, [])))
        self.assertEqual(coldtest.state("# Notes\n", now), "not run")

    def test_open_answers_wait_for_a_judge(self):
        path = put(self.root / "answers.json", json.dumps(GOOD))
        code, out, _ = self.run_cli("--dir", str(self.repo), "--answers", str(path))
        self.assertEqual((code, out["judge"]), (1, ["purpose", "limits"]))
        self.assertNotIn("Cold test", self.notes.read_text(), "nothing is kept yet")

    def test_wrong_answers(self):
        cases = {
            "place": ("src/shop/jobs/", "no row under 'Where things are'"),
            "read": (["docs/style.md"], "docs/style.md does not exist"),
            "prove": ("Open the page", "`make check`"),
            "purpose": (coldtest.SILENT + ".", "the files do not say it"),
        }
        for key, (said, why) in cases.items():
            with self.subTest(key):
                self.notes.write_text("# Notes\n")
                code, out, _ = self.answer(**{key: {"answer": said}})
                self.assertEqual((code, out["cold_test"]), (1, "4 of 5 right"))
                self.assertIn(why, out["wrong"][0]["why"])
        self.notes.write_text("# Notes\n")
        self.assertEqual(self.answer(place={"answer": "src/"})[0], 1, "src/ says too little")
        self.notes.write_text("# Notes\n")
        out = self.answer(read={"answer": ["AGENTS.md"]})[1]
        self.assertIn("leaves it out", out["wrong"][0]["why"])

    def test_the_third_round_goes_to_the_owner(self):
        bad = {"place": {"answer": "lib/"}}
        self.assertEqual(self.answer(**bad)[1]["round"], 1)
        self.assertEqual(self.answer(**bad)[1]["round"], 1, "the same files, the same round")
        put(self.repo / "AGENTS.md", AGENTS + "\nOne.\n")
        out = self.answer(**bad)[1]
        self.assertEqual((out["round"], out["next"]), (2, "show the owner what stays unclear"))
        put(self.repo / "AGENTS.md", AGENTS + "\nTwo.\n")
        code, _, err = self.answer(**bad)
        self.assertEqual(code, 2)
        self.assertIn("ask what the file should say", err)
        self.assertEqual(self.answer("--feat", "FEAT-001")[1]["round"], 1, "a later test")

    def test_agents_sees_the_wrong_ones_only(self):
        workspace.set_governance(self.root, "SHOP", "audience", "agents")
        out = self.answer(place={"answer": "lib/"})[1]
        self.assertNotIn("show", out)
        self.assertEqual([w["key"] for w in out["wrong"]], ["place"])

    def test_an_answer_for_one_of_several_apps(self):
        texts = {"backend": AGENTS, "mobile": AGENTS.replace("src/<package>/", "lib/")}
        self.assertTrue(coldtest._place("mobile/lib/api/", texts)[0])
        self.assertFalse(coldtest._place("mobile/src/shop/api/", texts)[0])
        self.assertFalse(coldtest._place("lib/api/", texts)[0], "it does not name the project")


if __name__ == "__main__":
    unittest.main()
