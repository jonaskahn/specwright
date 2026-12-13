"""The BA line never waits for the Dev role: tasks route to sw-craft from a generic continue."""

import unittest

from kitlib import chain, groups, handoff, lifecycle, paths
from tests.support import put
from tests.test_chain import ChainTests
from tests.test_workflow import WorkflowTestCase


def row(feat, station, condition, **extra):
    return {"id": f"REF:{feat}", "station": station, "condition": condition, **extra}


class HandoffTests(unittest.TestCase):
    def test_tasks_to_write_continue_into_sw_craft_while_a_feature_is_built(self):
        rows = [
            row("FEAT-001", "plan", "in-progress", status="in-development"),
            row("FEAT-002", "tasks", "not-started", tasks="missing"),
            row("FEAT-003", "tasks", "in-progress", tasks="stale-feature"),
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
        held = row("FEAT-002", "tasks", "blocked", blockers=["FEAT-003 feature not accepted"])
        self.assertEqual(handoff.fixer(held, "FEAT-003 feature not accepted"), "sw-craft")

    def test_until_review_holds_the_tasks_station(self):
        answer = handoff.decide([row("FEAT-002", "tasks", "not-started")], until="review")
        self.assertEqual(answer["held_by_until"], ["REF:FEAT-002"])


class LifecycleTasksStationTests(WorkflowTestCase):
    signoff = "optional"
    tasks = ChainTests.tasks
    accepted = ChainTests.accepted
    accept_feature = ChainTests.accept_feature

    def test_an_accepted_feature_sits_at_tasks_until_they_are_confirmed(self):
        self.accept_feature()
        self.assertEqual(lifecycle.feature(self.base, "REF:FEAT-001")["station"], "tasks")
        self.tasks()
        board = lifecycle.feature(self.base, "REF:FEAT-001")
        self.assertEqual((board["station"], board["tasks"]), ("tasks", "unconfirmed"))
        chain.confirm_tasks(self.base, "FEAT-001")
        self.assertEqual(lifecycle.feature(self.base, "REF:FEAT-001")["station"], "plan")


class IsolationCase(WorkflowTestCase):
    """The helpers of ChainTests, without running its tests again."""

    signoff = "optional"
    tasks = ChainTests.tasks
    accepted = ChainTests.accepted
    accept_feature = ChainTests.accept_feature
    accept = ChainTests.accept
    dec = ChainTests.dec
    feature_doc = ChainTests.feature_doc
    whole = ChainTests.whole

    def question(self, ident="Q-001", stage="dev", feat="FEAT-001", status="open"):
        put(
            self.base / f"records/questions/{ident}.md",
            f"---\nid: {ident}\ntype: q\nscope: REF\ntitle: Which queue\nstatus: {status}\n"
            f"stage: {stage}\nblocking: true\naffects: [REF:{feat}]\n---\n\nWhich queue?\n",
        )


class PendingDecisionIsolationTests(IsolationCase):
    def test_a_pending_decision_never_holds_ba_rounds_or_tasks(self):
        self.whole()
        self.feature_doc("FEAT-002")
        self.accept("FEAT-002")
        self.dec("DEC-009", "REF:FEAT-001")
        row = chain.feature_state(self.base, "FEAT-001")
        self.assertEqual(row["feature"]["pending"], ["DEC-009"])
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-001"), [])
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-002"), [])
        self.assertEqual(chain.gate(self.base, "tasks"), [])
        self.assertEqual(chain.group_state(self.base, "general")["round"], "tasks")

    def test_a_sibling_decision_does_not_stop_another_feature_confirming_tasks(self):
        self.accept_feature()
        self.feature_doc("FEAT-002")
        self.accept("FEAT-002")
        self.dec("DEC-009", "REF:FEAT-002")
        self.tasks()
        chain.confirm_tasks(self.base, "FEAT-001")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["tasks"]["state"], "confirmed")

    def test_only_the_affected_feature_plan_gate_waits(self):
        self.whole()
        self.feature_doc("FEAT-002")
        self.accept("FEAT-002")
        self.dec("DEC-009", "REF:FEAT-001")
        held = chain.plan_gate(self.base, "FEAT-001")
        self.assertIn("FEAT-001: feature has not taken in decision DEC-009", held)
        self.assertIn("FEAT-001: tasks have not taken in decision DEC-009", held)
        self.assertEqual(chain.plan_gate(self.base, "FEAT-002"), ["FEAT-002: tasks are missing"])

    def test_a_decision_taken_in_by_feature_and_tasks_frees_the_plan(self):
        self.whole()
        self.dec("DEC-009", "REF:FEAT-001")
        chain.apply(self.base, "DEC-009", "FEAT-001", "feature")
        chain.confirm_tasks(self.base, "FEAT-001")
        self.assertEqual(chain.plan_gate(self.base, "FEAT-001"), [])


class DevQuestionIsolationTests(IsolationCase):
    def test_a_dev_question_never_holds_ba_rounds_or_tasks(self):
        self.whole()
        self.feature_doc("FEAT-002")
        self.accept("FEAT-002")
        self.question(stage="dev", feat="FEAT-001")
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-001"), [])
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-002"), [])
        self.assertEqual(chain.gate(self.base, "tasks"), [])
        self.assertEqual(chain.group_state(self.base, "general")["round"], "tasks")

    def test_a_dev_question_holds_only_the_plan_of_the_feature_it_names(self):
        self.whole()
        self.feature_doc("FEAT-002")
        self.accept("FEAT-002")
        self.question(stage="dev", feat="FEAT-001")
        held = chain.plan_gate(self.base, "FEAT-001")
        self.assertEqual(len(held), 1)
        self.assertIn("Q-001", held[0])
        self.assertEqual(chain.plan_gate(self.base, "FEAT-002"), ["FEAT-002: tasks are missing"])

    def test_an_answered_dev_question_holds_nothing(self):
        self.whole()
        self.question(stage="dev", status="answered")
        self.assertEqual(chain.plan_gate(self.base, "FEAT-001"), [])

    def test_a_spec_question_still_stops_review(self):
        self.question(ident="Q-002", stage="spec")
        self.draft.write_text(self.draft.read_text().replace("status: in-review", "status: draft"))
        with self.assertRaisesRegex(ValueError, "open questions are unanswered: Q-002"):
            lifecycle.transition(self.base, "REF:FEAT-001", "submit-review")

    def test_a_dev_question_does_not_stop_review(self):
        self.question(ident="Q-002", stage="dev")
        self.draft.write_text(self.draft.read_text().replace("status: in-review", "status: draft"))
        preview = lifecycle.transition(self.base, "REF:FEAT-001", "submit-review")
        self.assertFalse(preview["applied"])


class GroupOrderIsolationTests(IsolationCase):
    def test_earlier_groups_never_hold_business_features_when_they_are_not_business(self):
        for i, name in enumerate((paths.FOUNDATION_GROUP, paths.SKELETON_GROUP, "technical")):
            self.feature_doc(f"FEAT-90{i}", name)
            groups.ensure(self.base, name)
        names = groups.names(self.base)
        self.assertLess(names.index("technical"), names.index("general"))
        self.assertEqual(chain.gate(self.base, "features", "general"), [])
        self.assertEqual(
            chain.gate(self.base, "tasks", "general"), ["FEAT-001: feature is unconfirmed"]
        )

    def test_an_earlier_business_group_still_holds_a_later_one(self):
        groups.order(self.base, ["general"])
        self.feature_doc("FEAT-003", "reports")
        groups.ensure(self.base, "reports")
        self.assertEqual(
            chain.gate(self.base, "features", "reports"),
            ["group general still has features to accept; finish them first"],
        )

    def test_current_group_prefers_business_over_a_late_foundation(self):
        self.feature_doc("FEAT-900", paths.FOUNDATION_GROUP)
        groups.ensure(self.base, paths.FOUNDATION_GROUP)
        self.assertEqual(groups.names(self.base)[0], paths.FOUNDATION_GROUP)
        self.assertEqual(chain.current_group(self.base), "general")
        self.assertEqual(chain.status(self.base)["current"], "general")

    def test_current_group_prefers_business_tasks_over_foundation_features(self):
        self.feature_doc("FEAT-900", paths.FOUNDATION_GROUP)
        groups.ensure(self.base, paths.FOUNDATION_GROUP)
        self.accept_feature()
        self.assertEqual(chain.group_state(self.base, "general")["round"], "tasks")
        self.assertEqual(chain.current_group(self.base), "general")

    def test_current_group_falls_back_to_foundation_when_business_is_done(self):
        self.whole()
        self.feature_doc("FEAT-900", paths.FOUNDATION_GROUP)
        groups.ensure(self.base, paths.FOUNDATION_GROUP)
        self.assertEqual(chain.group_state(self.base, "general")["round"], "done")
        self.assertEqual(chain.current_group(self.base), paths.FOUNDATION_GROUP)

    def test_sibling_approval_and_dependency_waits_are_kept(self):
        self.accept_feature()
        self.feature_doc("FEAT-002", extra="depends_on: [FEAT-001]\n")
        held = chain.tasks_gate(self.base, "FEAT-001")
        self.assertEqual(len(held), 1)
        self.assertIn("FEAT-002 (group general): feature is not accepted yet", held[0])
        self.accept("FEAT-002")
        self.assertEqual(
            chain.tasks_gate(self.base, "FEAT-002"),
            ["FEAT-002: waits for FEAT-001, whose tasks are not written yet"],
        )


if __name__ == "__main__":
    unittest.main()
