"""design_handoff.py: a brief out, a checked result back, the owner confirms or asks again."""

import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import designflow, hashing, schema, stack, workspace

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "design_handoff", ROOT / "skills/_shared/scripts/design_handoff.py"
)
handoff = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(handoff)

FIXTURE = ROOT / "workshop/fixtures/refund/after-spec"
SCREEN_MAP = """# Screen map

| Screen | Route | Reached from | Milestone | Signed in | Features | Mockup |
| --- | --- | --- | --- | --- | --- | --- |
| Home | / | start | m1 | no | FEAT-002 | none |
| Refund form | /refund | Home | m1 | yes | FEAT-001 | none |
"""


class HandoffTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / ".specwright"
        shutil.copytree(FIXTURE, self.root)
        (self.root / "work/general/FEAT-002/screen-map.md").write_text(SCREEN_MAP)
        self.doc = self.root / "work/general/FEAT-001/FEAT-001.feature.md"
        cols = schema.ASSET_REGISTRY_COLUMNS
        (self.root / ".metadata/asset-registry.md").write_text(
            "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
        )

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = handoff.main([*argv, "--cwd", str(self.root)])
        data = json.loads(out.getvalue()) if out.getvalue().strip() else None
        return code, data, err.getvalue()

    def choose(self, skill):
        home = workspace.find_root(self.root)
        path = stack.path_for(home, "REF")
        data = stack.load(path) or {}
        data.setdefault("tooling", {})["design_skill"] = skill
        stack.save(path, data)

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def test_no_brief_until_someone_is_chosen_to_draw(self):
        code, _, err = self.run_cli("brief", "--mode", "screens", "--feat", "FEAT-001")
        self.assertEqual(code, 1)
        self.assertIn("--design-skill", err)

    def test_the_brief_names_the_scope_paths_and_the_skill_mode(self):
        self.choose("design-engine")
        code, data, _ = self.run_cli("brief", "--mode", "screens", "--feat", "FEAT-001")
        self.assertEqual(code, 0)
        self.assertEqual(data["scope"], ["Refund form"])
        self.assertEqual(data["skill_mode"], "continue")
        self.assertIn("work/general/FEAT-001/design/**", data["allowed"])
        self.assertIn("work/general/FEAT-002/screen-map.md", data["context"])
        code, _, err = self.run_cli("brief", "--mode", "shell", "--feat", "FEAT-001")
        self.assertEqual(code, 1)
        code, data, _ = self.run_cli("brief", "--mode", "shell", "--feat", "FEAT-002")
        self.assertEqual(data["scope"], ["Home", "Refund form"])
        self.choose("self")
        code, data, _ = self.run_cli("brief", "--mode", "screens", "--feat", "FEAT-001")
        self.assertIsNone(data["skill_mode"])

    def test_a_good_result_registers_the_pictures_and_keeps_the_accept_fresh(self):
        self.choose("self")
        before = hashing.draft_hash(self.doc.read_text())
        self.assertEqual(self.run_cli("gate", "--feat", "FEAT-001", "--set", "plan")[0], 0)
        self.assertEqual(designflow.state(self.root, "FEAT-001")["design"], "pending")
        self.write("work/general/FEAT-001/design/refund-form.png", "png")
        self.write(
            "res.json",
            json.dumps(
                {
                    "status": "done",
                    "skill": "self",
                    "feature": "FEAT-001",
                    "pictures": [
                        {
                            "screen": "Refund form",
                            "path": "work/general/FEAT-001/design/refund-form.png",
                        }
                    ],
                    "questions": [],
                }
            ),
        )
        code, data, _ = self.run_cli(
            "result", "--feat", "FEAT-001", "--file", str(self.root / "res.json")
        )
        self.assertEqual(code, 0, data)
        self.assertEqual(len(data["mockups"]), 1)
        row = designflow.state(self.root, "FEAT-001")
        self.assertEqual((row["design"], row["mockups"]), ("drawn", data["mockups"]))
        self.assertEqual(hashing.draft_hash(self.doc.read_text()), before)
        self.assertEqual(self.run_cli("confirm", "--feat", "FEAT-001")[0], 0)
        self.assertEqual(designflow.state(self.root, "FEAT-001")["design"], "confirmed")

    def test_a_result_outside_its_paths_or_missing_a_screen_is_refused(self):
        self.write("work/general/FEAT-002/design/home.png", "png")
        self.write(
            "res.json",
            json.dumps(
                {
                    "status": "done",
                    "pictures": [
                        {"screen": "Home", "path": "work/general/FEAT-002/design/home.png"}
                    ],
                }
            ),
        )
        code, data, _ = self.run_cli(
            "result", "--feat", "FEAT-001", "--file", str(self.root / "res.json")
        )
        self.assertEqual(code, 1)
        self.assertTrue(any("outside the allowed" in f for f in data["findings"]), data)
        self.assertTrue(any("Refund form" in f for f in data["findings"]), data)
        self.assertIsNone(designflow.state(self.root, "FEAT-001")["design"])

    def test_a_result_the_named_skill_did_not_make_is_refused(self):
        self.choose("design-engine")
        self.write("work/general/FEAT-001/design/refund-form.png", "png")
        picture = {"screen": "Refund form", "path": "work/general/FEAT-001/design/refund-form.png"}
        for skill in (None, "self"):
            body = {"status": "done", "feature": "FEAT-001", "pictures": [picture]}
            if skill:
                body["skill"] = skill
            self.write("res.json", json.dumps(body))
            code, data, _ = self.run_cli(
                "result", "--feat", "FEAT-001", "--file", str(self.root / "res.json")
            )
            self.assertEqual(code, 1)
            self.assertTrue(any("design-engine must draw" in f for f in data["findings"]), data)
        self.assertIsNone(designflow.state(self.root, "FEAT-001")["design"])

    def test_a_named_skill_writes_its_library_and_builds_on_its_own_system(self):
        self.choose("design-engine")
        found = self.root / "work/foundation/FEAT-000/foundation"
        self.write(
            "work/foundation/FEAT-000/FEAT-000.feature.md",
            "---\nid: FEAT-000\ntype: feature\nscope: REF\ntitle: Foundation\n---\n# F\n",
        )
        # A hand-written DESIGN.md (no settings block) is no base for screens.
        self.write(
            "work/foundation/FEAT-000/foundation/DESIGN.md",
            "---\nname: Shop\ncolors:\n  primary: '#000'\n---\n## Overview\n",
        )
        code, _, err = self.run_cli("brief", "--mode", "shell", "--feat", "FEAT-002")
        self.assertEqual(code, 1)
        self.assertIn("--mode system --feat FEAT-000", err)
        # The skill's own set: the brief opens its library and DESIGN.md to the run.
        (found / "DESIGN.md").write_text(
            "---\nname: Shop\ncolors:\n  primary: '#000'\nsettings:\n"
            "  status: confirmed 2026-12-20\n  library: docs/designs/\n---\n## Overview\n"
        )
        (found / "docs/designs/screens").mkdir(parents=True)
        code, data, _ = self.run_cli("brief", "--mode", "shell", "--feat", "FEAT-002")
        self.assertEqual(code, 0)
        rel = "work/foundation/FEAT-000/foundation"
        self.assertIn(f"{rel}/DESIGN.md", data["allowed"])
        self.assertIn(f"{rel}/docs/designs/**", data["allowed"])
        self.assertEqual(data["design_set"]["root"], rel)
        self.assertIn("design-engine", data["rules"][0])
        self.assertIn("say_without_subagent", data)
        self.assertEqual(data["result"]["shape"]["skill"], "design-engine")

    def test_design_new_refuses_when_a_skill_draws(self):
        spec = importlib.util.spec_from_file_location(
            "foundation_cli", ROOT / "skills/_shared/scripts/foundation.py"
        )
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        self.choose("design-engine")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(
                [
                    "design-new",
                    "--component",
                    "button",
                    "--dir",
                    str(self.root / "x"),
                    "--cwd",
                    str(self.root),
                ]
            )
        self.assertEqual(code, 1, err.getvalue())
        self.assertIn("design_handoff.py brief", json.loads(out.getvalue())["next"])
        self.assertFalse((self.root / "x").exists())

    def test_a_redesign_keeps_the_owner_words_for_the_next_brief(self):
        self.choose("design-engine")
        self.assertEqual(self.run_cli("confirm", "--feat", "FEAT-001")[0], 1)
        self.assertEqual(
            self.run_cli("redesign", "--feat", "FEAT-001", "--notes", "Bigger total")[0], 0
        )
        code, data, _ = self.run_cli("brief", "--mode", "redesign", "--feat", "FEAT-001")
        self.assertEqual(code, 0)
        self.assertEqual((data["notes"], data["skill_mode"]), ("Bigger total", "tune"))
        _, data, _ = self.run_cli("status")
        self.assertEqual(data["features"][0]["design"], "redesign")


if __name__ == "__main__":
    unittest.main()
