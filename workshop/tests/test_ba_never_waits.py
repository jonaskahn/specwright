"""The BA line never waits for the Dev role: tasks route to sw-craft from a generic continue."""

import unittest

from kitlib import chain, handoff, lifecycle
from tests.test_chain import ChainTests
from tests.test_workflow import WorkflowTestCase


def row(feat, station, condition, **extra):
    return {"id": f"REF:{feat}", "station": station, "condition": condition, **extra}


class HandoffTests(unittest.TestCase):
    def test_tasks_to_write_continue_into_sw_craft_while_a_feature_is_built(self):
        rows = [
            row("FEAT-001", "plan", "in-progress", status="in-development"),
            row("FEAT-002", "tasks", "not-started", tasks="missing"),
            row("FEAT-003", "tasks", "in-progress", tasks="stale-story"),
        ]
        answer = handoff.decide(rows)
        self.assertEqual(answer["mode"], "continue")
        self.assertEqual(answer["next_skill"], "sw-craft")
        self.assertEqual(answer["items"], ["REF:FEAT-002", "REF:FEAT-003"])
        self.assertEqual(answer["building"], ["REF:FEAT-001"])
        self.assertEqual(answer["plan_next"], [])

    def test_a_feature_being_built_is_not_offered_as_to_plan(self):
        answer = handoff.decide([row("FEAT-001", "plan", "in-progress", status="in-development")])
        self.assertEqual(answer["mode"], "stop")
        self.assertIn("being built", answer["reason"])
        self.assertEqual(answer["menu"][0]["skill"], "sw-craft")

    def test_written_tasks_wait_for_the_owner_after_sw_craft(self):
        rows = [row("FEAT-002", "tasks", "in-progress", tasks="unconfirmed")]
        answer = handoff.decide(rows, done="sw-craft")
        self.assertEqual(answer["mode"], "stop")
        self.assertEqual(answer["waiting"][0]["kind"], "decision")

    def test_held_tasks_go_back_to_sw_craft(self):
        held = row("FEAT-002", "tasks", "blocked", blockers=["FEAT-003 story not accepted"])
        self.assertEqual(handoff.fixer(held, "FEAT-003 story not accepted"), "sw-craft")

    def test_until_review_holds_the_tasks_station(self):
        answer = handoff.decide([row("FEAT-002", "tasks", "not-started")], until="review")
        self.assertEqual(answer["held_by_until"], ["REF:FEAT-002"])


class LifecycleTasksStationTests(WorkflowTestCase):
    signoff = "optional"
    tasks = ChainTests.tasks
    accepted = ChainTests.accepted
    accept_story = ChainTests.accept_story

    def test_an_accepted_story_sits_at_tasks_until_they_are_confirmed(self):
        self.accept_story()
        self.assertEqual(lifecycle.feature(self.base, "REF:FEAT-001")["station"], "tasks")
        self.tasks()
        board = lifecycle.feature(self.base, "REF:FEAT-001")
        self.assertEqual((board["station"], board["tasks"]), ("tasks", "unconfirmed"))
        chain.confirm_tasks(self.base, "FEAT-001")
        self.assertEqual(lifecycle.feature(self.base, "REF:FEAT-001")["station"], "plan")


if __name__ == "__main__":
    unittest.main()
