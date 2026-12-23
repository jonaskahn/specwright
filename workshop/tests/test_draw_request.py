"""A picture the person asked for: found, drawn in the working folder, then saved where they say."""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

from kitlib import frontmatter, illustration

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "skills/sw-craft/scripts"
spec = importlib.util.spec_from_file_location("draw_request", SCRIPTS / "draw_request.py")
draw = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = draw
spec.loader.exec_module(draw)

DRAW = (ROOT / "workshop/fixtures/lint/illustration-draw.md").read_text()
SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><title>Pay</title></svg>\n'
ALT = "Payment flow from cashier to seller (AC-009-1, AC-009-2)"


class DrawRequestTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.folder = self.base / "work/general/FEAT-009"
        self.folder.mkdir(parents=True)
        self.feature_doc = self.folder / "FEAT-009.feature.md"
        self.feature_doc.write_text(DRAW)

    def audience(self, name):
        (self.base / "project.yaml").write_text(f"scope: REF\ngovernance:\n  audience: {name}\n")

    def drawn(self, stem="FEAT-009.flow"):
        work = draw.working_dir(self.base)
        work.mkdir(parents=True, exist_ok=True)
        (work / f"{stem}.svg").write_text(SVG)
        (work / f"{stem}.json").write_text(
            json.dumps({"title": "Pay", "spec_ids": ["AC-009-1", "AC-009-2"]})
        )
        return f"{stem}.svg"

    def test_a_criterion_leads_to_its_feature_and_fusion_embeds(self):
        found = draw.target(self.base, "draw AC-009-2")
        self.assertEqual(found["feature"], "FEAT-009")
        self.assertEqual((found["save"], found["embed"]), ("embed", True))
        self.assertEqual(found["folder"], "work/general/FEAT-009/diagrams/")

    def test_agents_asks_where_to_save(self):
        self.audience("agents")
        self.assertEqual(draw.target(self.base, "FEAT-009")["save"], "ask")

    def test_words_without_a_reference_are_a_project_picture(self):
        found = draw.target(self.base, "the architecture")
        self.assertEqual((found["kind"], found["folder"]), ("project", "analysis/diagrams/"))

    def test_a_missing_feature_is_named(self):
        with self.assertRaises(ValueError):
            draw.target(self.base, "FEAT-404")

    def test_save_moves_the_picture_with_its_spec_and_embeds_it(self):
        name = self.drawn()
        self.assertEqual(
            draw.main(
                [
                    "save",
                    name,
                    "--to",
                    "feature",
                    "--feat",
                    "FEAT-009",
                    "--embed",
                    "--alt",
                    ALT,
                    "--scope-root",
                    str(self.base),
                ]
            ),
            0,
        )
        self.assertTrue((self.folder / "diagrams/FEAT-009.flow.json").is_file())
        self.assertFalse((draw.working_dir(self.base) / name).exists())
        self.assertIn("![", self.feature_doc.read_text())
        self.assertEqual(
            illustration.state(self.base, "FEAT-009")["chip"], illustration.ILLUSTRATED
        )

    def test_an_accepted_feature_keeps_the_picture_and_refuses_the_embed(self):
        self.feature_doc.write_text(frontmatter.update(DRAW, {"status": "accepted"}))
        name = self.drawn()
        code = draw.main(
            [
                "save",
                name,
                "--to",
                "feature",
                "--feat",
                "FEAT-009",
                "--embed",
                "--alt",
                ALT,
                "--scope-root",
                str(self.base),
            ]
        )
        self.assertEqual(code, 3)
        self.assertTrue((self.folder / "diagrams/FEAT-009.flow.svg").is_file())
        self.assertNotIn("![", self.feature_doc.read_text())

    def test_a_project_picture_goes_to_the_shared_folder(self):
        name = self.drawn("refunds.architecture")
        draw.save(self.base, name, "project")
        self.assertTrue((self.base / "analysis/diagrams/refunds.architecture.svg").is_file())

    def test_a_path_may_not_leave_the_repository(self):
        name = self.drawn("refunds.architecture")
        with self.assertRaises(draw.workspace.WorkspaceError):
            draw.save(self.base, name, "../outside")

    def test_a_feature_picture_carries_the_feature_name(self):
        name = self.drawn("refunds.flow")
        with self.assertRaises(ValueError):
            draw.save(self.base, name, "feature", "FEAT-009")


if __name__ == "__main__":
    unittest.main()
