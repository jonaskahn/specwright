"""The Field look: owner colours, the canvas rule, the side lane and the finished-drawing check."""

import copy
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from tests.draw_full import SCRIPTS, SHELLS  # noqa: E402

sys.path.insert(0, str(SCRIPTS))
import draw_check  # noqa: E402
import draw_engine  # noqa: E402
import draw_flow  # noqa: E402
import draw_ground  # noqa: E402
import render_diagram as DRAW  # noqa: E402
from draw_layout import Canvas  # noqa: E402
from draw_types import CORE, EXTENDED  # noqa: E402


def fixture(kind):
    return json.loads(SHELLS.fixture(kind).read_text())


def one_owner(kind):
    spec = fixture(kind)
    spec["actors"] = ["Reader"]
    for node in spec["nodes"]:
        node.pop("actor", None)
    return spec


class FinishedDrawing(unittest.TestCase):
    """Each defect is drawn on purpose and must be found."""

    def canvas(self):
        cv = Canvas()
        cv.area(-40, -40, 600, 400, "zone-2")
        return cv

    def box(self, cv, x, y, name="Pay", w=140, h=50):
        svg = cv.piece("step", x, y, w, h) + cv.ttext(x + 14, y + 28, name, "node-name", bold=True)
        cv.node({"id": f"n{len(cv.node_rects)}"}, svg, (x, y, w, h))

    def route(self, cv, *points):
        cv.routes.append(list(points))
        cv.ends.append(list(points))

    def assertFault(self, cv, words):
        found = draw_check.faults(cv)
        self.assertTrue(any(words in row for row in found), found)

    def test_a_clean_drawing_has_no_fault(self):
        cv = self.canvas()
        self.box(cv, 0, 0)
        self.box(cv, 0, 150)
        self.route(cv, (70, 50), (70, 148))
        cv.text(80, 104, "approved", "link", size=13, role="label")
        self.assertEqual(draw_check.faults(cv), [])
        self.assertEqual(draw_check.crossings(cv), [])

    def test_text_wider_than_its_box(self):
        cv = self.canvas()
        self.box(cv, 0, 0, "A name that is far too long for it")
        self.assertFault(cv, "does not fit its box")

    def test_boxes_that_overlap(self):
        cv = self.canvas()
        self.box(cv, 0, 0)
        self.box(cv, 100, 20)
        self.assertFault(cv, "two boxes overlap")

    def test_a_line_through_a_box_and_through_a_label(self):
        cv = self.canvas()
        self.box(cv, 0, 100)
        self.route(cv, (70, 0), (70, 300))
        cv.text(50, 60, "approved", "link", size=13, role="label")
        self.assertFault(cv, "a line runs through a box")
        self.assertFault(cv, "a line runs through 'approved'")

    def test_labels_over_boxes_titles_and_each_other(self):
        cv = self.canvas()
        self.box(cv, 0, 0)
        cv.text(120, 20, "approved", "link", size=13, role="label")
        self.assertFault(cv, "'approved' runs over a box")
        cv = self.canvas()
        cv.text(0, 20, "Shop", "micro", size=13, role="title")
        cv.text(10, 22, "approved", "link", size=13, role="label")
        self.assertFault(cv, "overlap")

    def test_arrowheads_need_room(self):
        cv = self.canvas()
        self.route(cv, (0, 0), (0, 60), (6, 60))
        self.assertFault(cv, "no room")

    def test_contrast_is_judged_against_what_lies_under_the_text(self):
        cv = self.canvas()
        cv.rect(0, 0, 200, 60, "solid", layer="under")
        cv.text(10, 30, "approved", "link", size=13, role="label")
        self.assertFault(cv, "hard to read")

    def test_a_white_box_off_every_area_is_reported(self):
        cv = self.canvas()
        self.box(cv, 900, 0)
        self.assertFault(cv, "does not show against the page")

    def test_crossing_lines_are_counted_once(self):
        cv = self.canvas()
        self.route(cv, (0, 50), (200, 50))
        self.route(cv, (100, 0), (100, 200))
        self.assertEqual(draw_check.crossings(cv), [(100, 50)])

    def test_the_cheapest_of_several_layouts_wins(self):
        def drawing(faulty):
            cv = self.canvas()
            self.box(cv, 0, 0)
            self.box(cv, 60 if faulty else 200, 0)
            return cv

        good = drawing(False)
        chosen = draw_flow.best([lambda: drawing(True), lambda: good, lambda: drawing(True)])
        self.assertIs(chosen, good)

    def test_every_shipped_example_is_clean(self):
        for kind in CORE + EXTENDED:
            with self.subTest(kind=kind):
                self.assertEqual(DRAW.review(fixture(kind)), ([], []))

    def test_parked_types_have_no_fault_either(self):
        for kind in set(DRAW.STRUCTURED) - set(CORE + EXTENDED):
            with self.subTest(kind=kind):
                self.assertEqual(DRAW.review(fixture(kind))[0], [])


class References(unittest.TestCase):
    def test_each_type_reference_shows_the_input_of_its_example_page(self):
        for kind in CORE + EXTENDED:
            text = (SCRIPTS.parent / f"references/type-{kind}.md").read_text(encoding="utf-8")
            shown = json.loads(text.split("```json")[1].split("```")[0])
            spec = fixture(kind)
            with self.subTest(kind=kind):
                self.assertEqual(shown.pop("edges", []), spec.pop("edges", []))
                self.assertEqual(shown, spec)


class CommandLine(unittest.TestCase):
    def run_main(self, faults, crossings):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"
            source.write_text(json.dumps(fixture("process")))
            output = Path(directory) / "out.svg"
            out, err = io.StringIO(), io.StringIO()
            with (
                mock.patch.object(DRAW.draw_check, "faults", lambda cv: faults),
                mock.patch.object(DRAW.draw_check, "crossings", lambda cv: crossings),
                redirect_stdout(out),
                redirect_stderr(err),
            ):
                code = DRAW.main([str(source), str(output)])
            return code, err.getvalue(), output.is_file()

    def test_a_faulty_drawing_is_written_and_said_out_loud(self):
        code, err, written = self.run_main(["two boxes overlap"], [])
        self.assertEqual((code, written), (4, True))
        self.assertIn("fault: two boxes overlap", err)
        self.assertIn("split it", err)

    def test_crossings_alone_are_a_note(self):
        code, err, written = self.run_main([], [(1, 1), (2, 2)])
        self.assertEqual((code, written), (0, True))
        self.assertIn("note: lines cross in 2 places", err)
        self.assertEqual(self.run_main([], [])[:2], (0, ""))


class CanvasRule(unittest.TestCase):
    def test_a_canvas_lies_under_a_drawing_without_owner_areas(self):
        for kind in ("process", "dependency"):
            cv = draw_engine.build(one_owner(kind))
            self.assertTrue(cv.grounded, kind)
            x0, y0, x1, y1 = cv.bounds
            ground = next(rect for _, _, rect, cls in cv.fills if cls == "canvas")
            for x, y, w, h in cv.node_rects:
                self.assertTrue(ground[0] < x and x + w < ground[0] + ground[2], kind)
                self.assertTrue(ground[1] < y and y + h < ground[1] + ground[3], kind)
            self.assertAlmostEqual(ground[2], x1 - x0)
            self.assertAlmostEqual(ground[3], y1 - y0)

    def test_owner_areas_are_the_ground_themselves(self):
        for kind in ("swimlane", "flowchart", "architecture", "kanban", "sequence"):
            self.assertFalse(draw_engine.build(fixture(kind)).grounded, kind)

    def test_json_overrides_the_rule(self):
        spec = fixture("swimlane")
        spec["canvas"] = "on"
        self.assertTrue(draw_engine.build(spec).grounded)
        spec = one_owner("process")
        spec["canvas"] = "off"
        self.assertFalse(draw_engine.build(spec).grounded)
        self.assertIn(" no-ground", DRAW.render(spec)[0])
        for kind in ("process", "state"):
            spec = fixture(kind)
            spec["canvas"] = "dots"
            with self.assertRaisesRegex(ValueError, "canvas"):
                DRAW.render(spec)

    def test_charts_keep_their_own_frame(self):
        self.assertFalse(draw_engine.build(fixture("bar")).grounded)


class OwnerColours(unittest.TestCase):
    def test_the_same_owner_keeps_its_colour_from_picture_to_picture(self):
        one = draw_ground.colours(["Customer", "Shop", "Finance"])
        other = draw_ground.colours(["Finance", "Warehouse data", "Customer"])
        self.assertEqual(one["Customer"], other["Customer"])
        self.assertEqual(one["Finance"], other["Finance"])

    def test_owners_in_one_picture_never_share_a_colour(self):
        names = ["Reviewer", "Finance clerk", "Manager", "Alpha", "Beta", "Gamma"]
        self.assertEqual(len(set(draw_ground.colours(names).values())), 6)

    def test_areas_carry_the_colour_of_their_owner(self):
        cv = draw_engine.build(fixture("swimlane"))
        zones = draw_ground.colours(["Customer", "Shop", "Finance"])
        used = {cls for _, _, _, cls in cv.fills if cls.startswith("zone-")}
        self.assertEqual(used, set(zones.values()))


class Refusals(unittest.TestCase):
    def test_refusals_stand_beside_the_question_that_refuses(self):
        spec = fixture("flowchart")
        spec["direction"] = "down"
        cv = draw_engine.build(spec)
        by = cv.boxes
        main = [by[i] for i in ("ask", "earlier", "day", "full", "half")]
        for question, refusal in (("earlier", "open"), ("day", "late")):
            x, y, _, h = by[refusal]
            self.assertGreater(x, max(b[0] + b[2] for b in main))
            asked = by[question]
            self.assertTrue(y < asked[1] + asked[3] / 2 < y + h)
        tops = [by[i][1] for i in ("ask", "earlier", "day", "full")]
        self.assertEqual(tops, sorted(tops))

    def test_a_refusal_is_hatched_by_its_name_or_by_the_field(self):
        self.assertTrue(draw_ground.refused({"label": "Refused: too late"}, "flowchart"))
        self.assertFalse(draw_ground.refused({"label": "Reject list"}, "architecture"))
        self.assertTrue(draw_ground.refused({"label": "No refund"}, "flowchart"))
        self.assertFalse(draw_ground.refused({"label": "No request"}, "state"), "not one yet")
        spec = fixture("flowchart")
        for node in spec["nodes"]:
            node["refused"] = False
        self.assertNotIn('class="hatch"', DRAW.render(spec)[0].split("</style>")[-1])
        spec["nodes"][0]["refused"] = "yes"
        with self.assertRaisesRegex(ValueError, "refused"):
            DRAW.render(spec)

    def test_direction_can_be_fixed(self):
        spec = one_owner("process")
        for direction, axis in (("down", 1), ("right", 0)):
            spec["direction"] = direction
            boxes = list(draw_engine.build(copy.deepcopy(spec)).boxes.values())
            spots = [b[axis] for b in boxes]
            self.assertEqual(spots, sorted(spots))
            self.assertEqual(len(set(spots)), len(boxes))
        spec["direction"] = "up"
        with self.assertRaisesRegex(ValueError, "direction"):
            DRAW.render(spec)


class SourceIds(unittest.TestCase):
    def test_ids_sit_inside_their_box(self):
        for kind in ("flowchart", "swimlane", "state", "architecture", "kanban"):
            cv = draw_engine.build(fixture(kind))
            for rect, value, cls, _ in cv.texts:
                if cls != "ids":
                    continue
                inside = [
                    b
                    for b in cv.node_rects
                    if b[0] < rect[0]
                    and rect[0] + rect[2] < b[0] + b[2]
                    and b[1] < rect[1]
                    and rect[1] + rect[3] < b[1] + b[3]
                ]
                self.assertEqual(len(inside), 1, (kind, value))


if __name__ == "__main__":
    unittest.main()
