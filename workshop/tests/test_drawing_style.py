"""The style of a project's pictures: advice, the saved choice, the preview and the redraw."""

import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import frontmatter, hashing, miniyaml
from tests.draw_full import SCRIPTS, SHELLS  # noqa: E402

sys.path.insert(0, str(SCRIPTS))
import draw_choice  # noqa: E402
import draw_look  # noqa: E402
import draw_preview  # noqa: E402
import drawing_style as STYLE  # noqa: E402
import render_diagram as DRAW  # noqa: E402
from check_offline import check_text  # noqa: E402

TEXTS = {
    "manifest": "The auditor reads the ledger. Each invoice and refund stays for compliance.",
    "draft": "The endpoint puts a job on the queue; the cluster runs a container per webhook.",
    "rail": "A courier takes the parcel along the route; the shipment has tracking until delivery.",
    "bento": "Each plan has a quota and a limit; usage over the threshold costs one credit.",
    "objects": "A parent picks a recipe with the kids at home and plays a game with a friend.",
    "sketch": "A prototype for one hypothesis; the pilot is a spike and the rest is an assumption.",
    "overprint": "A community of maintainers ships an open-source theme and a plugin per artist.",
}


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.base = self.root / ".specwright"
        self.diagrams = self.base / "work/general/FEAT-001/diagrams"
        self.diagrams.mkdir(parents=True)
        self.manifest({})
        self.feature("The clerk checks it.")

    def manifest(self, more):
        self.base.joinpath("project.yaml").write_text(
            miniyaml.dumps({"scope": "SHOP", "name": "Shop", "output": {"default": "ask"}, **more})
        )

    def saved(self):
        return miniyaml.loads((self.base / "project.yaml").read_text())

    def feature(self, text, status="draft"):
        body = f"---\nid: FEAT-001\nstatus: {status}\n---\n\n# Feature\n\n## Goal\n\n{text}\n"
        path = self.base / "work/general/FEAT-001/FEAT-001.feature.md"
        path.write_text(hashing.stamp(body))
        return path

    def spec(self, **more):
        spec = {**json.loads(SHELLS.fixture("flowchart").read_text()), **more}
        path = self.diagrams / "FEAT-001.flowchart.json"
        path.write_text(json.dumps(spec))
        return path

    def run_main(self, main, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main([str(a) for a in args])
        return code, out.getvalue(), err.getvalue()

    def style(self, command, *args):
        return self.run_main(STYLE.main, command, *args, "--scope-root", self.base)

    def draw(self, *args, **more):
        path = self.spec(**more)
        svg = path.with_suffix(".svg")
        code, _, err = self.run_main(DRAW.main, path, svg, *args)
        self.assertEqual(code, 0, err)
        return svg.read_text(), err

    def expected(self, style, **more):
        spec = {**json.loads(SHELLS.fixture("flowchart").read_text()), "style": style, **more}
        return DRAW.standalone(DRAW.render(spec)[0])


class SavedChoice(Case):
    def test_a_project_without_a_choice_draws_field_and_says_so(self):
        svg, err = self.draw()
        self.assertEqual(svg, self.expected("field"))
        self.assertIn("no style chosen", err)

    def test_the_saved_style_draws_every_picture(self):
        self.assertEqual(self.style("set", "ticket")[0], 0)
        self.assertEqual(self.saved()["diagrams"], {"style": "ticket"})
        self.assertEqual(self.saved()["output"], {"default": "ask"})
        svg, err = self.draw()
        self.assertEqual(svg, self.expected("ticket"))
        self.assertNotIn("no style chosen", err)

    def test_one_drawing_can_keep_its_own_style(self):
        self.style("set", "ticket")
        self.assertEqual(self.draw(style="draft")[0], self.expected("draft"))

    def test_a_style_can_be_tried_once(self):
        self.style("set", "ticket")
        self.assertEqual(self.draw("--style", "rail")[0], self.expected("rail"))
        self.assertEqual(self.saved()["diagrams"]["style"], "ticket")

    def test_a_choice_is_never_a_lock(self):
        for style in draw_look.STYLES:
            self.assertEqual(self.style("set", style)[0], 0)
            self.assertIn(style, self.style("show")[1])
        self.assertEqual(self.style("clear")[0], 0)
        self.assertNotIn("diagrams", self.saved())

    def test_an_automatic_pick_is_marked_and_a_person_takes_the_mark_away(self):
        self.style("set", "ticket", "--auto")
        self.assertIn("automatic", self.style("show")[1])
        self.style("set", "ticket")
        self.assertNotIn("automatic", self.style("show")[1])

    def test_a_wrong_value_written_by_hand_is_named(self):
        self.manifest({"diagrams": {"style": "neon"}})
        path = self.spec()
        code, _, err = self.run_main(DRAW.main, path, path.with_suffix(".svg"))
        self.assertEqual(code, 2)
        self.assertIn("diagrams.style must be one of field", err)

    def test_ink_takes_the_primary_colour_of_the_design_file(self):
        design = self.root / "DESIGN.md"
        design.write_text('---\nname: Shop\ncolors:\n  primary: "#0B7A4B"\n---\n')
        self.style("set", "ink")
        self.assertEqual(self.saved()["diagrams"], {"style": "ink", "ink": "#0b7a4b"})
        self.assertEqual(self.draw()[0], self.expected("ink", ink="#0b7a4b"))
        design.write_text('---\nname: Shop\ncolors:\n  primary: "#ffe066"\n---\n')
        self.style("set", "ink")
        self.assertEqual(self.saved()["diagrams"], {"style": "ink"})
        self.assertEqual(self.style("set", "ink", "--ink", "#ffe066")[0], 2)


class Advice(Case):
    def advice(self):
        return json.loads(self.style("recommend", "--json")[1])

    def test_the_words_of_the_project_decide_and_are_named(self):
        for style, text in TEXTS.items():
            with self.subTest(style=style):
                self.feature(text)
                first = self.advice()["picks"][0]
                self.assertEqual(first["style"], style)
                self.assertIn("speaks of", first["reason"])

    def test_several_roles_point_to_ticket(self):
        self.feature("The customer asks, the clerk checks, the manager decides.")
        first = self.advice()["picks"][0]
        self.assertEqual(first["style"], "ticket")
        self.assertIn("clerk, customer and manager", first["reason"])

    def test_always_three_picks_and_the_whole_list(self):
        self.feature("Nothing to go by.")
        found = self.advice()
        self.assertEqual(len({p["style"] for p in found["picks"]}), 3)
        self.assertFalse(found["sure"])
        self.assertEqual(list(found["styles"]), list(draw_look.STYLES))

    def test_headings_of_the_template_are_no_sign(self):
        path = self.feature("Nothing to go by.")
        path.write_text(path.read_text() + "\n## Audit ledger invoice\n\n<!-- payroll tax -->\n")
        self.assertFalse(self.advice()["sure"])

    def test_an_automatic_run_takes_the_first_pick_but_keeps_drawn_pictures_alike(self):
        self.feature(TEXTS["rail"])
        self.assertEqual(self.advice()["auto"], "rail")
        self.draw()
        self.assertEqual(self.advice()["auto"], "field")
        self.style("set", "draft")
        self.assertEqual(self.advice()["auto"], "draft")


class Redraw(Case):
    def test_every_picture_changes_and_no_accepted_text_does(self):
        self.draw()
        path = self.feature("The clerk checks it.", status="accepted")
        before = path.read_bytes()
        code, out, _ = self.style("set", "manifest", "--redraw")
        self.assertEqual(code, 0)
        self.assertIn("redrew 1 picture", out)
        svg = self.diagrams / "FEAT-001.flowchart.svg"
        self.assertEqual(svg.read_text(), self.expected("manifest"))
        self.assertEqual(path.read_bytes(), before)
        fm = frontmatter.parse(path.read_text()).fm
        self.assertEqual(fm["draft_hash"], hashing.draft_hash(path.read_text()))
        self.assertIn("redrew 0", self.style("redraw")[1])

    def test_a_dry_run_writes_nothing(self):
        before = self.draw()[0]
        self.style("set", "bento")
        self.assertIn("would redraw 1", self.style("redraw", "--dry-run")[1])
        self.assertEqual((self.diagrams / "FEAT-001.flowchart.svg").read_text(), before)

    def test_a_page_beside_the_picture_follows_and_none_is_added(self):
        self.draw()
        self.style("set", "sketch", "--redraw")
        self.assertFalse((self.diagrams / "FEAT-001.flowchart.html").exists())
        page = self.diagrams / "FEAT-001.flowchart.html"
        page.write_text("old")
        self.style("redraw")
        self.assertIn("own-1", page.read_text())

    def test_a_picture_that_cannot_be_drawn_stays(self):
        before = self.draw()[0]
        path = self.diagrams / "FEAT-001.flowchart.json"
        path.write_text('{"type": "flowchart"}')
        code, _, err = self.style("set", "ticket", "--redraw")
        self.assertEqual(code, 4)
        self.assertIn("kept as it was", err)
        self.assertEqual(path.with_suffix(".svg").read_text(), before)


class Preview(Case):
    def page(self):
        self.draw()
        code, out, err = self.style("preview")
        self.assertEqual(code, 0, err)
        return Path(out.strip()).read_text()

    def test_one_offline_page_shows_every_style_with_the_advice_first(self):
        page = self.page()
        self.assertEqual(page.count("<svg"), len(draw_look.STYLES))
        self.assertEqual(check_text(page), [])
        names = re.findall(r"<h2>(\w+)</h2>", page)
        picks = [p.style for p in draw_choice.recommend(self.base)]
        self.assertEqual([n.lower() for n in names[:3]], picks)
        self.assertEqual(sorted(n.lower() for n in names), sorted(draw_look.STYLES))

    def test_no_drawing_changes_another_on_the_page(self):
        page = self.page()
        ids = re.findall(r'\bid="([^"]+)"', page)
        self.assertEqual(len(ids), len(set(ids)))
        for ref in re.findall(r"url\(#([^)]+)\)", page):
            self.assertIn(ref, ids)
        for style in draw_look.STYLES:
            sheet = page.partition(f'<div class="sheet" id="{style}-1">')[2]
            css = re.search(r"<style>(.*?)</style>", sheet, re.S)[1]
            for selector, body in draw_preview._rules(css):
                inner = draw_preview._rules(body) if selector.startswith("@media") else []
                for one in [s for s, _ in inner] or [selector]:
                    if not one.startswith("@"):
                        for part in one.split(","):
                            self.assertIn(f"#{style}-1", part)

    def test_a_first_drawing_can_be_shown_before_it_is_rendered(self):
        code, _, err = self.style("preview", self.spec())
        self.assertEqual(code, 0, err)
        self.assertFalse((self.diagrams / "FEAT-001.flowchart.svg").exists())


if __name__ == "__main__":
    unittest.main()
