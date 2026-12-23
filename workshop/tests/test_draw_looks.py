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


if __name__ == "__main__":
    unittest.main()
