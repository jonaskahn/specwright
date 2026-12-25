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


if __name__ == "__main__":
    unittest.main()
