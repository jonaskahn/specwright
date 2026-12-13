"""Hand-off decisions between stations (kitlib.handoff). Pure logic; no workspace needed."""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "_shared" / "scripts"))

from kitlib import handoff, workspace  # noqa: E402


def row(
    rid, station, condition, kind="feat", questions=None, blockers=None, split=False, concerns=None
):
    r = {"id": rid, "station": station, "condition": condition, "kind": kind}
    r["blockers"] = blockers or []
    if questions:
        r["questions"] = questions
    if split:
        r["split_accepted"] = True
    for text, role in concerns or []:
        r.setdefault("concerns", []).append(text)
        if role == "dev":
            r.setdefault("dev_concerns", []).append(text)
    return r


F1, F2 = "REF:FEAT-001", "REF:FEAT-002"


class AutoFlow(unittest.TestCase):
    def test_finished_spec_submits_and_continues_to_review(self):
        a = handoff.decide([row(F1, "spec", "in-progress")], done="sw-craft")
        self.assertEqual((a["mode"], a["next_skill"]), ("continue", "sw-craft"))
        self.assertEqual(a["transitions"], [{"item": F1, "action": "submit-review"}])

    def test_blocking_question_waits_and_siblings_go_on(self):
        rows = [
            row(F1, "spec", "in-progress"),
            row(F2, "spec", "in-progress", questions=["Q-001 x"]),
        ]
        a = handoff.decide(rows, done="sw-craft")
        self.assertEqual(a["items"], [F1])
        self.assertEqual([w["kind"] for w in a["waiting"]], ["input"])

    def test_review_is_a_human_gate(self):
        a = handoff.decide([row(F1, "review", "in-progress")], done="sw-craft")
        self.assertEqual(a["mode"], "stop")
        self.assertEqual(a["waiting"][0]["kind"], "decision")

    def test_named_resume_is_not_planning_permission(self):
        a = handoff.decide([row(F1, "plan", "blocked")], named=True)
        self.assertEqual((a["mode"], a["next_skill"]), ("stop", None))
        self.assertEqual(a["plan_next"], [F1])

    def test_ba_boundary_holds_in_every_flow_and_signoff_mode(self):
        for flow in ("auto", "guided", "step"):
            for signoff in ("optional", "required"):
                with self.subTest(flow=flow, signoff=signoff):
                    a = handoff.decide(
                        [row(F1, "plan", "blocked")],
                        done="sw-craft",
                        flow=flow,
                        signoff=signoff,
                    )
                    self.assertEqual((a["mode"], a["next_skill"]), ("done", None))

    def test_a_generic_continue_never_enters_forge(self):
        a = handoff.decide([row(F1, "plan", "blocked")])
        self.assertEqual(a["mode"], "stop")
        self.assertEqual(a["plan_next"], [F1])
        self.assertIn("forge", a["reason"])

    def test_ba_work_keeps_running_while_a_plan_row_waits(self):
        rows = [row(F1, "spec", "in-progress"), row(F2, "plan", "blocked")]
        a = handoff.decide(rows)
        self.assertEqual((a["mode"], a["next_skill"], a["items"]), ("continue", "sw-craft", [F1]))
        self.assertEqual(a["plan_next"], [F2])
        self.assertNotIn(F2, a["items"])

    def test_ba_work_continues_after_craft_while_a_plan_row_waits(self):
        rows = [row(F1, "plan", "blocked"), row(F2, "spec", "in-progress")]
        a = handoff.decide(rows, done="sw-craft")
        self.assertEqual((a["mode"], a["next_skill"], a["items"]), ("continue", "sw-craft", [F2]))
        self.assertEqual(a["plan_next"], [F1])
        self.assertEqual(a["transitions"], [{"item": F2, "action": "submit-review"}])
        self.assertNotIn(F1, a["items"])

    def test_finished_ba_line_hands_over_the_planned_items_by_name(self):
        rows = [row(F1, "plan", "blocked")]
        a = handoff.decide(rows, done="sw-craft")
        self.assertEqual(a["mode"], "done")
        self.assertEqual(a["plan_next"], [F1])
        self.assertIn("forge", a["say"])

    def test_an_empty_board_routed_to_plan_waits_for_the_word(self):
        a = handoff.decide([], done="sw-start", fallback="sw-forge")
        self.assertEqual(a["mode"], "stop")
        self.assertIn("forge", a["reason"])
        routed = handoff.decide([], done="sw-start", fallback="sw-craft")
        self.assertEqual((routed["mode"], routed["next_skill"]), ("continue", "sw-craft"))

    def test_ba_review_work_runs_while_a_plan_row_waits_for_forge(self):
        rows = [row(F1, "review", "in-progress"), row(F2, "plan", "blocked")]
        a = handoff.decide(rows)
        self.assertEqual((a["mode"], a["next_skill"]), ("continue", "sw-craft"))
        self.assertEqual(a["plan_next"], [F2])

    def test_complete_plan_is_done_and_never_offers_publication(self):
        a = handoff.decide([row(F1, "plan", "complete")], done="sw-forge")
        self.assertEqual(a["mode"], "done")
        self.assertNotIn("publish", a["reason"].lower())

    def test_publish_station_never_continues(self):
        self.assertEqual(handoff.decide([row(F1, "publish", "in-progress")])["mode"], "stop")

    def test_failing_plan_after_run_stops(self):
        a = handoff.decide([row(F1, "plan", "blocked", blockers=["AC uncovered"])], done="sw-forge")
        self.assertEqual(a["mode"], "stop")
        self.assertEqual([(w["item"], w["kind"]) for w in a["waiting"]], [(F1, "blocked")])

    def test_only_plan_rows_stop_with_a_menu_whose_forge_entry_is_recommended(self):
        a = handoff.decide([row(F1, "plan", "blocked")])
        self.assertEqual(a["mode"], "stop")
        self.assertIn("forge", a["reason"])
        self.assertEqual(a["menu"][0]["skill"], "sw-forge")
        self.assertTrue(a["menu"][0]["recommended"])

    def test_partial_plan_after_forge_is_done_with_a_continue_prompt(self):
        r = row(F1, "plan", "in-progress")
        r["planning"] = {
            "partial": True,
            "format": 2,
            "planned": ["TASK-001-1"],
            "pending": ["TASK-001-2"],
            "findings": [],
        }
        a = handoff.decide([r], done="sw-forge")
        self.assertEqual(a["mode"], "done")
        self.assertIn("TASK-001-2", a["say"])
        self.assertIn("forge", a["say"])

    def test_unknown_state_waits_without_blocking_siblings(self):
        rows = [row(F1, "spec", "unknown", blockers=["forked"]), row(F2, "spec", "not-started")]
        a = handoff.decide(rows)
        self.assertEqual((a["next_skill"], a["items"]), ("sw-craft", [F2]))
        self.assertEqual(a["waiting"][0]["kind"], "blocked")

    def test_shape_ends_at_split_acceptance(self):
        a = handoff.decide([row(F1, "shape", "in-progress")], done="sw-craft")
        self.assertEqual(a["mode"], "stop")

    def test_until_stops_after_the_named_station(self):
        # A finished draft submits to review, which is the station beyond the limit.
        submitted = row(F1, "spec", "in-progress")
        submitted["feature_written"] = True
        a = handoff.decide([submitted], done="sw-craft", until="spec")
        self.assertEqual(a["mode"], "stop")
        self.assertEqual(a["held_by_until"], [F1])

    def test_no_progress_is_a_stop(self):
        # The run wrote features and this one still has none: nothing moved, so it stops.
        written = row(F1, "spec", "not-started")
        written["feature_written"] = True
        a = handoff.decide([written], done="sw-craft")
        self.assertEqual(a["mode"], "stop")

    def test_empty_board_uses_routed_fallback(self):
        a = handoff.decide([], fallback="sw-craft")
        self.assertEqual((a["mode"], a["next_skill"]), ("continue", "sw-craft"))


class OtherFlows(unittest.TestCase):
    def test_guided_asks_once(self):
        a = handoff.decide([row(F1, "spec", "in-progress")], flow="guided", done="sw-craft")
        self.assertEqual(a["mode"], "confirm")
        self.assertIn("sw-craft", a["ask"])

    def test_step_stops_and_names_the_next_station(self):
        a = handoff.decide([row(F1, "spec", "in-progress")], flow="step", done="sw-craft")
        self.assertEqual((a["mode"], a["next_skill"]), ("stop", "sw-craft"))

    def test_required_signoff_waits_for_evidence(self):
        a = handoff.decide([row(F1, "review", "in-progress")], signoff="required", done="sw-craft")
        self.assertIn("evidence", a["waiting"][0]["why"])


DEV = ("TC-001 Rates read per row", "dev")
BA = ("TC-002 Which store fits", "ba")


class Concerns(unittest.TestCase):
    """A concern is discussed where it was raised: after sw-craft a Dev concern is only shown."""

    def test_a_dev_concern_never_stops_a_finished_ba_run(self):
        a = handoff.decide([row(F1, "plan", "blocked", concerns=[DEV])], done="sw-craft")
        self.assertEqual(a["mode"], "done")
        self.assertEqual(a["waiting"], [])
        self.assertEqual(a["concerns_waiting"], ["TC-001 Rates read per row (FEAT-001)"])
        self.assertEqual(a["plan_next"], [F1])
        self.assertIn("TC-001", a["say"])
        self.assertIn("sw-forge", a["say"])

    def test_a_ba_concern_can_stop_a_finished_ba_run(self):
        a = handoff.decide([row(F1, "plan", "blocked", concerns=[BA])], done="sw-craft")
        self.assertEqual(a["mode"], "stop")
        self.assertEqual([w["kind"] for w in a["waiting"]], ["input"])
        self.assertIn("TC-002", a["waiting"][0]["why"])
        self.assertEqual(a["concerns_waiting"], [])

    def test_one_ba_concern_among_dev_concerns_still_waits(self):
        a = handoff.decide([row(F1, "plan", "blocked", concerns=[DEV, BA])], done="sw-craft")
        self.assertEqual(a["mode"], "stop")
        self.assertEqual(a["waiting"][0]["kind"], "input")

    def test_ba_work_goes_on_and_the_dev_concern_rides_along(self):
        rows = [row(F1, "plan", "blocked", concerns=[DEV]), row(F2, "spec", "in-progress")]
        a = handoff.decide(rows, done="sw-craft")
        self.assertEqual((a["mode"], a["next_skill"], a["items"]), ("continue", "sw-craft", [F2]))
        self.assertEqual(a["concerns_waiting"], ["TC-001 Rates read per row (FEAT-001)"])
        self.assertEqual(a["plan_next"], [F1])

    def test_the_dev_concern_waits_where_it_was_raised(self):
        # Outside a finished BA run the plan row still waits for the decision, as before.
        for done in (None, "sw-forge"):
            with self.subTest(done=done):
                a = handoff.decide([row(F1, "plan", "blocked", concerns=[DEV])], done=done)
                self.assertEqual(a["mode"], "stop")
                self.assertEqual(a["concerns_waiting"], [])
                self.assertEqual(a["waiting"][0]["item"], F1)

    def test_no_concern_leaves_the_answer_as_it_was(self):
        a = handoff.decide([row(F1, "plan", "blocked")], done="sw-craft")
        self.assertEqual((a["mode"], a["concerns_waiting"]), ("done", []))
        self.assertNotIn("technical", a["say"])

    def test_who_raised_a_concern_decides_whose_it_is(self):
        self.assertEqual(handoff.concern_role("sw-forge"), "dev")
        for raised_by in ("sw-craft", "sw-start", "review", "owner", "", None):
            self.assertEqual(handoff.concern_role(raised_by), "ba", raised_by)


@unittest.skipUnless(shutil.which("git"), "a workspace needs git")
class AnnotateConcerns(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        repo = Path(temp.name) / "app"
        repo.mkdir()
        workspace.init(repo, "flat", "REF", "Refunds")
        self.root = repo / ".specwright"
        folder = self.root / "records/concerns"
        folder.mkdir(parents=True, exist_ok=True)
        for number, raised_by in ((1, "sw-forge"), (2, "sw-craft"), (3, "TASK-001-1")):
            (folder / f"TC-00{number}--x.md").write_text(
                f"---\nid: TC-00{number}\ntype: concern\nstatus: open\ntitle: Concern {number}\n"
                f"raised_by: {raised_by}\ntouches: [REF:FEAT-001]\n---\n\n## Concern\n"
            )

    def test_annotate_marks_the_concerns_a_dev_station_raised(self):
        rows = handoff.annotate(self.root, "REF", [{"id": "REF:FEAT-001"}])
        # A concern the builder raised on a task never holds the plan.
        self.assertEqual(rows[0]["concerns"], ["TC-001 Concern 1", "TC-002 Concern 2"])
        self.assertEqual(rows[0]["dev_concerns"], ["TC-001 Concern 1"])


if __name__ == "__main__":
    unittest.main()
