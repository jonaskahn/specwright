"""The delivery chain: feature, tasks, plans; one group at a time; hashes link the layers."""

import importlib.util
import sys
from pathlib import Path

from kitlib import chain, designflow, frontmatter, groups, hashing, identity, paths, taskdoc, waves
from tests import test_forge_scope as _forge
from tests.support import put, put_tasks
from tests.test_workflow import WorkflowTestCase

SKILLS = Path(__file__).resolve().parents[2] / "skills"
FEATURE = (
    "---\nid: {feat}\ntype: feature\nscope: REF\nstatus: draft\n{extra}---\n"
    "## Goal\nNot written yet.\n"
)


class ChainTests(WorkflowTestCase):
    tasks = _forge.ForgeScopeTests.tasks
    accepted = _forge.ForgeScopeTests.accepted
    plan = _forge.ForgeScopeTests.plan

    def accept_feature(self):
        self.accepted()
        stamp = chain.feature_stamp(self.base, "FEAT-001")
        self.draft.write_text(frontmatter.update(self.draft.read_text(), stamp))

    def dec(self, ident="DEC-009", affects="REF:FEAT-001"):
        put(
            self.base / f"records/decisions/{ident}.md",
            f"---\nid: {ident}\ntype: dec\nstatus: accepted\naffects: [{affects}]\n---\n\n"
            "Use cards only.\n",
        )

    def feature_doc(self, feat, group="general", extra=""):
        return put(
            self.base / f"work/{group}/{feat}/{feat}.feature.md",
            FEATURE.format(feat=feat, extra=extra),
        )

    def edit_tasks(self, old, new):
        text = taskdoc.read(self.base, "FEAT-001")
        taskdoc.write(self.base, "FEAT-001", text.replace(old, new))

    def whole(self):
        self.accept_feature()
        self.tasks()
        chain.confirm_tasks(self.base, "FEAT-001")

    def test_a_group_runs_its_features_round_then_its_tasks_round(self):
        self.assertEqual(chain.group_state(self.base, "general")["round"], "features")
        self.assertEqual(chain.gate(self.base, "features"), [])
        self.assertIn("FEAT-001: feature is unconfirmed", chain.gate(self.base, "tasks"))
        self.accept_feature()
        self.assertEqual(chain.gate(self.base, "tasks"), [])
        self.assertEqual(chain.group_state(self.base, "general")["round"], "tasks")
        self.assertEqual(chain.plan_gate(self.base, "FEAT-001"), ["FEAT-001: tasks are missing"])
        self.tasks()
        self.assertEqual(
            chain.plan_gate(self.base, "FEAT-001"), ["FEAT-001: tasks are unconfirmed"]
        )
        chain.confirm_tasks(self.base, "FEAT-001", "both")
        self.assertEqual(chain.plan_gate(self.base, "FEAT-001"), [])
        self.assertEqual(chain.group_state(self.base, "general")["round"], "done")
        by = chain.feature_state(self.base, "FEAT-001")["tasks"]["by"]
        self.assertEqual(identity.mode_of(by), "both")
        self.assertEqual((by["user"], by["name"]), ("tester", "Test Person"))

    def test_the_split_a_feature_came_from_is_no_decision_to_take_in(self):
        self.whole()
        self.dec()
        path = self.base / "records/decisions/DEC-009.md"
        self.assertEqual(chain.applicable(self.base, "FEAT-001"), ["DEC-009"])
        path.write_text(path.read_text().replace("type: dec", "type: dec\nsubtype: accepted-split"))
        self.assertEqual(chain.applicable(self.base, "FEAT-001"), [])

    def test_a_new_plan_takes_the_decisions_of_its_tasks(self):
        self.dec()
        self.whole()
        self.plan()
        chain.stamp_plan(self.base, "FEAT-001")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["plan"]["pending"], [])
        self.dec("DEC-010")
        pending = chain.feature_state(self.base, "FEAT-001")["plan"]["pending"]
        self.assertEqual(pending, ["DEC-010"], "a later one still waits")

    def accept(self, feat, group="general"):
        path = self.base / f"work/{group}/{feat}/{feat}.feature.md"
        text = path.read_text().replace("status: draft", "status: accepted", 1)
        head, sep, body = text.partition("\n---\n")
        digest = hashing.short(hashing.draft_hash(text))
        head += f"\nsignoffs:\n  - self | accept | sha256:{digest} | 2026-01-01"
        path.write_text(head + sep + body)

    def test_tasks_are_written_with_their_feature_and_confirmed_with_its_accept(self):
        """One layer before code: the tasks wait for neither the review nor a sibling."""
        self.feature_doc("FEAT-002")
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-001"), [])
        self.tasks()
        self.accept_feature()
        self.assertEqual(chain.tasks_freshness(self.base, "FEAT-001"), "fresh")
        chain.confirm_tasks(self.base, "FEAT-001")
        self.assertEqual(chain.plan_gate(self.base, "FEAT-001"), [])
        self.assertEqual(chain.gate(self.base, "tasks"), ["FEAT-002: feature is unconfirmed"])

    def test_a_feature_is_planned_as_soon_as_its_own_tasks_are_confirmed(self):
        self.accept_feature()
        self.feature_doc("FEAT-002")
        self.accept("FEAT-002")
        self.tasks()
        chain.confirm_tasks(self.base, "FEAT-001")
        # FEAT-002 has no tasks yet; FEAT-001 does not wait for it.
        self.assertEqual(chain.plan_gate(self.base, "FEAT-001"), [])
        self.assertEqual(chain.plan_gate(self.base, "FEAT-002"), ["FEAT-002: tasks are missing"])
        self.assertEqual(chain.group_state(self.base, "general")["round"], "tasks")
        self.assertIn("FEAT-002: tasks are missing", chain.gate(self.base, "plans"))

    def test_an_open_sibling_feature_never_holds_a_plan(self):
        """A new increment drafted in the group holds neither sibling tasks nor sibling plans."""
        self.whole()
        self.feature_doc("FEAT-002")
        self.assertEqual(chain.plan_gate(self.base, "FEAT-001"), [])
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-001"), [])

    def test_tasks_follow_the_order_of_depends_on(self):
        self.accept_feature()
        self.feature_doc("FEAT-002", extra="depends_on: [FEAT-001]\n")
        self.accept("FEAT-002")
        self.assertEqual(
            chain.tasks_gate(self.base, "FEAT-002"),
            ["FEAT-002: waits for FEAT-001, whose tasks are not written yet"],
        )
        self.tasks()
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-002"), [])

    def test_the_next_group_waits_only_for_the_features_of_the_group_before_it(self):
        groups.order(self.base, ["general"])
        self.feature_doc("FEAT-003", "reports")
        groups.ensure(self.base, "reports")
        self.assertEqual(groups.names(self.base), ["general", "reports"])
        self.assertEqual(chain.current_group(self.base), "general")
        held = chain.gate(self.base, "features", "reports")
        self.assertEqual(held, ["group general still has features to accept; finish them first"])
        self.accept_feature()
        # general has no tasks yet, and reports may already write its features.
        self.assertEqual(chain.group_state(self.base, "general")["round"], "tasks")
        self.assertEqual(chain.gate(self.base, "features", "reports"), [])
        self.assertEqual(chain.current_group(self.base), "reports")
        self.accept("FEAT-003", "reports")
        self.assertEqual(chain.current_group(self.base), "general")
        with self.assertRaisesRegex(ValueError, "unknown group"):
            chain.gate(self.base, "tasks", "nowhere")

    def test_an_in_place_change_keeps_the_round_and_holds_no_later_group(self):
        self.whole()
        groups.order(self.base, ["general"])
        self.feature_doc("FEAT-003", "reports")
        groups.ensure(self.base, "reports")
        self.assertEqual(chain.group_state(self.base, "general")["round"], "done")
        self.draft.write_text(self.draft.read_text().replace("traceable", "auditable"))
        row = chain.feature_state(self.base, "FEAT-001")
        self.assertEqual(row["feature"]["state"], "stale")
        self.assertEqual(chain.group_state(self.base, "general")["round"], "done")
        self.assertEqual(chain.gate(self.base, "features", "reports"), [])
        self.assertIn("FEAT-001: feature is stale", chain.plan_gate(self.base, "FEAT-001"))

    def test_a_plan_waits_for_the_foundation_its_skeletons_and_its_design(self):
        self.whole()
        self.feature_doc("FEAT-000", "foundation", "kind: foundation\n")
        self.feature_doc("FEAT-005", "foundation", "kind: skeleton\napp: backend\n")
        self.feature_doc("FEAT-006", "foundation", "kind: skeleton\napp: frontend\n")
        designflow.update(self.base, "FEAT-001", {"design_gate": "plan", "design": "drawn"})
        held = chain.plan_gate(self.base, "FEAT-001")
        self.assertIn("FEAT-001: waits for the foundation FEAT-000 to be built", held)
        self.assertIn("FEAT-001: waits for the skeleton FEAT-005 to be built", held)
        self.assertNotIn("FEAT-001: waits for the skeleton FEAT-006 to be built", held)
        self.assertTrue(any("design for FEAT-001" in p for p in held), held)
        self.assertEqual(chain.gate(self.base, "plans", "general"), held)
        frame_held = chain.plan_gate(self.base, "FEAT-005")
        self.assertIn("FEAT-005: waits for the foundation FEAT-000 to be built", frame_held)
        self.assertFalse(any("skeleton" in p for p in frame_held), frame_held)
        taskdoc.write(
            self.base,
            "FEAT-000",
            "---\nfeat: FEAT-000\n---\n### TASK-000-1 — [backend] Set up\nStatus: done\n",
        )
        frame = self.base / "work/foundation/FEAT-005/FEAT-005.feature.md"
        frame.write_text(frame.read_text().replace("status: draft", "status: done"))
        designflow.update(self.base, "FEAT-001", {"design": "confirmed"})
        self.assertTrue(any("design set" in p for p in chain.plan_gate(self.base, "FEAT-001")))
        design_set = paths.design_set_dir(self.base) / "DESIGN.md"
        design_set.parent.mkdir(parents=True, exist_ok=True)
        design_set.write_text("---\nsettings:\n  status: confirmed 2026-12-21\n---\n")
        self.assertEqual(chain.plan_gate(self.base, "FEAT-001"), [])

    def test_foundation_and_technical_features_do_not_hold_business_features(self):
        for number, name in enumerate(("foundation", "technical"), start=7):
            self.feature_doc(f"FEAT-00{number}", name)
            groups.ensure(self.base, name)
        self.assertEqual(chain.gate(self.base, "features", "general"), [])

    def test_the_foundation_group_always_leads(self):
        groups.ensure(self.base, "general")
        groups.ensure(self.base, "Foundation")
        self.assertEqual(groups.names(self.base), ["foundation", "general"])

    def test_waves_keep_the_order_parallel_writers_must_respect(self):
        self.feature_doc("FEAT-002", extra="depends_on: [FEAT-001]\n")
        self.feature_doc("FEAT-003", extra="depends_on: [REF:FEAT-002]\n")
        self.assertEqual(
            waves.feature_docs(self.base, "general"), {"FEAT-001": 1, "FEAT-002": 2, "FEAT-003": 3}
        )
        self.assertEqual(waves.order_problems(self.base), [])
        body = (
            "### TASK-001-1 — [backend] A\nStatus: not-started\n\n"
            "### TASK-001-2 — [backend] B\nStatus: not-started\nDepends on: TASK-001-1\n\n"
            "### TASK-001-3 — [qa] C\nStatus: not-started\n"
        )
        self.assertEqual(waves.tasks(body), {"TASK-001-1": 1, "TASK-001-2": 2, "TASK-001-3": 1})

    def test_a_dependency_on_a_later_group_or_a_cycle_is_reported(self):
        groups.order(self.base, ["general"])
        self.feature_doc("FEAT-004", "reports")
        groups.ensure(self.base, "reports")
        self.feature_doc("FEAT-002", extra="depends_on: [FEAT-004, FEAT-009]\n")
        found = waves.order_problems(self.base)
        self.assertTrue(any("FEAT-004 in group reports, which is worked after" in f for f in found))
        self.assertTrue(any("FEAT-009, which has no folder" in f for f in found))
        self.feature_doc("FEAT-005", extra="depends_on: [FEAT-006]\n")
        self.feature_doc("FEAT-006", extra="depends_on: [FEAT-005]\n")
        self.assertTrue(any("cycle" in f for f in waves.order_problems(self.base)))

    def test_stale_tasks_cannot_be_confirmed(self):
        self.accept_feature()
        self.tasks()
        self.draft.write_text(self.draft.read_text().replace("I want a refund", "I want money"))
        with self.assertRaisesRegex(ValueError, "stale against the feature"):
            chain.confirm_tasks(self.base, "FEAT-001")

    def test_a_decision_flows_down_to_every_layer_until_taken_in(self):
        self.whole()
        self.plan()
        chain.stamp_plan(self.base, "FEAT-001")
        self.dec()
        row = chain.feature_state(self.base, "FEAT-001")
        self.assertEqual(row["feature"]["pending"], ["DEC-009"])
        self.assertEqual(row["tasks"]["pending"], ["DEC-009"])
        self.assertEqual(row["plan"]["pending"], ["DEC-009"])
        self.assertTrue(chain.plan_gate(self.base, "FEAT-001"))
        # a pending decision holds this feature's plan, never the BA round
        self.assertEqual(chain.group_state(self.base, "general")["round"], "done")
        self.assertEqual(chain.tasks_gate(self.base, "FEAT-001"), [])
        chain.apply(self.base, "DEC-009", "FEAT-001", "feature")
        chain.confirm_tasks(self.base, "FEAT-001")
        chain.apply(self.base, "DEC-009", "FEAT-001", "plan")
        row = chain.feature_state(self.base, "FEAT-001")
        self.assertEqual([row[k]["pending"] for k in ("feature", "tasks", "plan")], [[], [], []])

    def test_a_feature_can_have_several_plans_each_covering_its_own_tasks(self):
        self.whole()
        folder = self.base / "work/general/FEAT-001/plans"
        one = put(
            folder / "TASK-001-1.plan.md",
            "---\nfeat: FEAT-001\ntype: plan\nstatus: draft\ncovers: [TASK-001-1]\n---\n"
            "### TASK-001-1 — [backend] x\n\nFiles: a.py (new)\nChange: c\nTests: t\n",
        )
        row = chain.feature_state(self.base, "FEAT-001")
        self.assertEqual((row["plan"]["covered"], row["plan"]["tasks"]), (1, 2))
        self.assertEqual(chain.plan_of_task(self.base, "FEAT-001", "TASK-001-1"), one)
        self.assertIsNone(chain.plan_of_task(self.base, "FEAT-001", "TASK-001-2"))
        two = put(
            folder / "FEAT-001--rest.plan.md",
            "---\nfeat: FEAT-001\ntype: plan\nstatus: draft\ncovers: [TASK-001-2]\n---\n"
            "### TASK-001-2 — [backend] y\n\nFiles: b.py (new)\nChange: c\nTests: t\n",
        )
        chain.stamp_plan(self.base, "FEAT-001")
        row = chain.feature_state(self.base, "FEAT-001")
        self.assertEqual((row["plan"]["covered"], row["plan"]["state"]), (2, "present"))
        self.assertEqual(chain.coverage_problems(self.base, "FEAT-001"), [])
        # only the plan whose own tasks changed goes stale
        self.edit_tasks("Refuse a request after", "Reject after")
        states = {
            p["file"]: p["state"] for p in chain.feature_state(self.base, "FEAT-001")["plans"]
        }
        self.assertEqual(states, {one.name: "present", two.name: "stale-tasks"})
        # a task named by two plans is a finding
        two.write_text(
            two.read_text().replace("[TASK-001-2]", "[TASK-001-1, TASK-001-2, TASK-001-9]")
        )
        found = chain.coverage_problems(self.base, "FEAT-001")
        self.assertTrue(any("TASK-001-1: covered by" in f for f in found))
        self.assertTrue(any("TASK-001-9, which is not an active task" in f for f in found))

    def test_progress_lines_do_not_make_a_plan_stale(self):
        self.whole()
        self.plan()
        chain.stamp_plan(self.base, "FEAT-001")
        self.edit_tasks("Status: not-started", "Status: planned")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["plan"]["state"], "present")
        self.edit_tasks("one pending request exists", "two exist")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["plan"]["state"], "stale-tasks")

    def test_forge_refuses_tasks_nobody_confirmed(self):
        sys.path.insert(0, str(SKILLS / "sw-forge/scripts"))
        spec = importlib.util.spec_from_file_location(
            "sw_forge_tasks_chain", SKILLS / "sw-forge/scripts/tasks.py"
        )
        tasks_cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tasks_cli)
        self.accept_feature()
        self.tasks()
        self.assertEqual(tasks_cli.main(["--cwd", str(self.base), "--feat", "FEAT-001"]), 1)
        chain.confirm_tasks(self.base, "FEAT-001")
        self.assertNotEqual(
            hashing.draft_hash(self.draft.read_text()), "", "feature hash available"
        )

    def test_unknown_confirmer_is_refused(self):
        with self.assertRaisesRegex(ValueError, "human, agent or both"):
            chain.confirm_tasks(self.base, "FEAT-001", "robot")

    def test_forge_status_writes_do_not_make_confirmed_tasks_stale(self):
        """`forge.py status` writes Status/Evidence/Checks lines; they are progress, not content.

        A feature is built only after every task reports done, so the tasks file always carries
        those lines by then. Hashing them into `confirmed_hash` made every built feature report
        `tasks stale`, and `confirm` then refused to confirm a built feature (increment guard):
        no status of a correctly built feature could ever read as confirmed.
        """
        self.whole()
        before = chain.feature_state(self.base, "FEAT-001")["tasks"]["state"]
        self.assertEqual(before, "confirmed")

        # Exactly what `forge.py status TASK-001-1 done --evidence ...` writes into the body.
        text = taskdoc.read(self.base, "FEAT-001").replace(
            "Status: not-started",
            "Status: done\nEvidence: make test -> 7 passed\nChecks: format 0 · lint 0 · test 0",
            1,
        )
        taskdoc.write(self.base, "FEAT-001", text)
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["tasks"]["state"], "confirmed")

        # A real content change still reads stale, so the progress exemption is not a hole.
        self.edit_tasks("one pending request exists", "two exist")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["tasks"]["state"], "stale")


class PlanSizeTests(WorkflowTestCase):
    def write(self, *tasks):
        """Tasks with no plan yet: each Do step weighs one file until the plan names them."""
        body = "".join(
            f"### {tid} — [backend] Step\nStatus: not-started\nTraces to: AC-001-1\nDo:\n"
            + "".join(f"  {n + 1}. step {n + 1}\n" for n in range(len(files.split(","))))
            + "Done when: it works\n"
            for tid, files in tasks
        )
        put_tasks(
            self.base / "work/general/FEAT-001/FEAT-001.tasks.md",
            "---\nfeat: FEAT-001\n---\n" + body,
        )

    def test_a_planned_task_weighs_its_plan_files_not_its_steps(self):
        self.write(("TASK-001-1", "one"))
        files = " · ".join(f"src/a{n}.py (new)" for n in range(9))
        put(
            self.base / "work/general/FEAT-001/plans/FEAT-001.plan.md",
            "---\nfeat: FEAT-001\n---\n### TASK-001-1 — [backend] Step\n"
            f"Files: {files}\nChange: x\nTests: y\n",
        )
        size = self.size()
        self.assertEqual((size["mode"], size["too_big"]), ("split", ["TASK-001-1"]))

    def size(self, budget=8):
        from kitlib import forge_scope

        return forge_scope.plan_size(self.base, "FEAT-001", budget)

    def test_a_small_feature_is_planned_whole(self):
        self.write(("TASK-001-1", "a.py, b.py"), ("TASK-001-2", "c.py"))
        self.assertEqual(self.size()["mode"], "whole")

    def test_a_big_feature_is_planned_one_session_at_a_time(self):
        self.write(
            ("TASK-001-1", ", ".join(f"a{n}.py" for n in range(5))),
            ("TASK-001-2", ", ".join(f"b{n}.py" for n in range(5))),
        )
        size = self.size()
        self.assertEqual(size["mode"], "session")
        self.assertEqual(size["next"]["covers"], ["TASK-001-1"])

    def test_tasks_too_many_for_one_session_are_bundled_into_plans(self):
        self.write(
            ("TASK-001-1", "a.py, b.py, c.py"),
            ("TASK-001-2", "d.py, e.py, f.py"),
            ("TASK-001-3", "g.py, h.py, i.py"),
        )
        size = self.size()
        self.assertEqual(size["mode"], "session")
        self.assertEqual(
            [(p["file"], p["covers"]) for p in size["plans"]],
            [
                ("FEAT-001--session-1.plan.md", ["TASK-001-1", "TASK-001-2"]),
                ("FEAT-001--session-2.plan.md", ["TASK-001-3"]),
            ],
        )
        self.assertEqual(size["next"], size["plans"][0])
        whole = self.size(budget=20)
        self.assertEqual(whole["plans"][0]["file"], "FEAT-001.plan.md")
        self.assertEqual(whole["plans"][0]["covers"], "all")

    def test_a_task_bigger_than_a_session_must_be_split_first(self):
        self.write(("TASK-001-1", ", ".join(f"a{n}.py" for n in range(9))))
        size = self.size()
        self.assertEqual((size["mode"], size["too_big"]), ("split", ["TASK-001-1"]))
