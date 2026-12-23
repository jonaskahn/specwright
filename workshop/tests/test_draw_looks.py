"""Every style draws every type cleanly and says the same as Field says."""

import json
import re
import sys
import unittest

from tests.draw_full import SCRIPTS, SHELLS  # noqa: E402

sys.path.insert(0, str(SCRIPTS))
import draw_look  # noqa: E402
import render_diagram as DRAW  # noqa: E402
from draw_page import standalone  # noqa: E402
from draw_types import LEGACY, STRUCTURED  # noqa: E402

KINDS = [k for k in dict.fromkeys((*LEGACY, *STRUCTURED)) if SHELLS.fixture(k).is_file()]
OTHERS = [style for style in draw_look.STYLES if style != draw_look.DEFAULT]


def fixture(kind, **more):
    return {**json.loads(SHELLS.fixture(kind).read_text()), **more}


def words(svg):
    body = svg.partition('<g class="drawing')[2]
    joined = re.sub(r"<[^>]+>", " ", re.sub(r"</tspan>\s*<tspan[^>]*>", " ", body))
    return joined.split()


class Styles(unittest.TestCase):
    def test_no_style_leaves_a_fault_in_any_type(self):
        # The check reads text width, overlaps, arrowheads and contrast in both themes.
        for style in OTHERS:
            for kind in KINDS:
                with self.subTest(style=style, kind=kind):
                    self.assertEqual(DRAW.review(fixture(kind, style=style))[0], [])

    def test_a_style_leaves_no_source_id_out(self):
        for style in OTHERS:
            for kind in KINDS:
                spec = fixture(kind, style=style)
                drawn = " ".join(words(standalone(DRAW.render(spec)[0])))
                for node in spec["nodes"]:
                    for ref in node.get("spec_ids", []):
                        with self.subTest(style=style, kind=kind, ref=ref):
                            self.assertIn(ref, drawn)

    def test_nothing_is_drawn_past_the_edge(self):
        for style in ("rail", "objects"):
            for kind in KINDS:
                with self.subTest(style=style, kind=kind):
                    cv = DRAW.draw_engine.build(fixture(kind, style=style))
                    x0, y0, x1, y1 = cv.bounds
                    for x, y, w, h in cv.node_rects:
                        self.assertTrue(x0 <= x and y0 <= y and x + w <= x1 and y + h <= y1)

    def test_the_same_spec_gives_the_same_bytes(self):
        for style in draw_look.STYLES:
            spec = fixture("flowchart", style=style)
            with self.subTest(style=style):
                self.assertEqual(DRAW.render(spec), DRAW.render(spec))

    def test_no_style_named_is_field(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                self.assertEqual(
                    DRAW.render(fixture(kind)), DRAW.render(fixture(kind, style="field"))
                )

    def test_an_unknown_style_is_refused(self):
        with self.assertRaisesRegex(ValueError, "style must be one of field"):
            DRAW.render(fixture("flowchart", style="neon"))

    def test_ink_takes_the_colour_of_the_project(self):
        for ink in ("#0b7a4b", "#a81e3f", "#6b2fb3", "#1a1a1a", "#b45309"):
            for kind in KINDS:
                with self.subTest(ink=ink, kind=kind):
                    self.assertEqual(DRAW.review(fixture(kind, style="ink", ink=ink))[0], [])
        self.assertIn("#0b7a4b", DRAW.render(fixture("flowchart", style="ink", ink="#0b7a4b"))[0])

    def test_an_ink_that_cannot_be_read_is_refused(self):
        for ink, words in (("#ffd400", "too pale"), ("green", "such as #1f45e0")):
            with self.subTest(ink=ink), self.assertRaisesRegex(ValueError, words):
                DRAW.render(fixture("flowchart", style="ink", ink=ink))

    def test_bento_packs_a_simple_flow_into_one_board(self):
        packed = DRAW.render(fixture("flowchart", style="bento"))[0]
        self.assertNotIn(
            'class="edge', packed.partition('class="drawing')[2].partition("</svg>")[0]
        )

    def test_a_number_from_the_source_becomes_a_small_picture(self):
        for fact in ({"share": 50}, {"count": 2, "of": 5}, {"from": 8, "to": 14, "of": 30}):
            spec = fixture("flowchart", style="bento")
            plain = DRAW.render(spec)[0]
            spec["nodes"][-1]["fact"] = fact
            with self.subTest(fact=fact):
                self.assertNotEqual(DRAW.render(spec)[0], plain)
                self.assertEqual(DRAW.review(spec)[0], [])

    def test_a_number_that_cannot_be_true_is_refused(self):
        for fact in ({"share": 120}, {"count": 6, "of": 5}, {"from": 9, "to": 3, "of": 30}, {}, 5):
            spec = fixture("flowchart", style="bento")
            spec["nodes"][0]["fact"] = fact
            with self.subTest(fact=fact), self.assertRaises(ValueError):
                DRAW.render(spec)

    def test_an_object_can_be_named_and_an_unknown_one_is_refused(self):
        spec = fixture("flowchart", style="objects")
        first = DRAW.render(spec)[0]
        spec["nodes"][0]["object"] = "truck"
        self.assertNotEqual(DRAW.render(spec)[0], first)
        spec["nodes"][0]["object"] = "unicorn"
        with self.assertRaisesRegex(ValueError, "object must be one of"):
            DRAW.render(spec)


if __name__ == "__main__":
    unittest.main()
