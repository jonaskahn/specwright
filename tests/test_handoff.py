"""Hand-off decisions between stations (kitlib.handoff). Pure logic; no workspace needed."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "_shared" / "scripts"))

from kitlib import handoff  # noqa: E402


def row(rid, station, condition, kind="feat", questions=None, blockers=None, split=False):
    r = {"id": rid, "station": station, "condition": condition, "kind": kind}
    r["blockers"] = blockers or []
    if questions:
        r["questions"] = questions
    if split:
        r["split_accepted"] = True
    return r


F1, F2, E1 = "REF:FEAT-001", "REF:FEAT-002", "REF:EPIC-001"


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
        rows = [
            row(E1, "shape", "in-progress", kind="epic", split=True),
            row(F1, "plan", "blocked"),
        ]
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
        a = handoff.decide([row(E1, "shape", "in-progress", kind="epic")], done="sw-craft")
        self.assertEqual(a["mode"], "stop")

    def test_accepted_split_epic_does_not_rerun_shape(self):
        rows = [row(E1, "shape", "in-progress", kind="epic", split=True)]
        rows.append(row(F1, "spec", "not-started"))
        # No story was written in this run, so the reserved feature is work, not a failure.
        a = handoff.decide(rows, done="sw-craft")
        self.assertEqual(
            (a["mode"], a["next_skill"], a["complete"]), ("continue", "sw-craft", [E1])
        )

    def test_until_stops_after_the_named_station(self):
        # A finished draft submits to review, which is the station beyond the limit.
        submitted = row(F1, "spec", "in-progress")
        submitted["story_written"] = True
        a = handoff.decide([submitted], done="sw-craft", until="spec")
        self.assertEqual(a["mode"], "stop")
        self.assertEqual(a["held_by_until"], [F1])

    def test_no_progress_is_a_stop(self):
        # The run wrote stories and this one still has none: nothing moved, so it stops.
        written = row(F1, "spec", "not-started")
        written["story_written"] = True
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


if __name__ == "__main__":
    unittest.main()
