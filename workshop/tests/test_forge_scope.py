"""sw-forge scope detection: state detection, gates, waves, frozen work."""

from kitlib import designflow, forge_scope, frontmatter, hashing, taskdoc
from tests.support import VERIFY, put, put_tasks, read_tasks
from tests.test_workflow import WorkflowTestCase

TASKS = (
    "### TASK-001-1 — [backend] Record a refund\n"
    "Status: {one}\n"
    "Traces to: AC-001-1\n"
    "Do:\n"
    "  1. Record the request as pending.\n"
    "Done when: one pending request exists\n"
    "{evidence_one}\n"
    "### TASK-001-2 — [backend] Refuse a late refund\n"
    "Status: {two}\n"
    "Traces to: AC-001-2\n"
    "Do:\n"
    "  1. Refuse a request after the window.\n"
    "Done when: a late request is refused\n"
    "{evidence_two}\n"
)


class ForgeScopeTests(WorkflowTestCase):
    """An accepted feature with current approval, plus an empty FEAT-002 folder."""

    def setUp(self):
        super().setUp()
        self.lock_stack()

    def lock_stack(self):
        """A locked stack, so the stack gate stays out of the way of the other rules."""
        from kitlib import stack

        path = stack.path_for(self.root, "REF")
        data = stack.load(path) or stack.empty()
        data["layers"] = {"backend": {"language": "python", "version": "3.12"}}
        stack.lock(data, stack.content_hash(data))
        stack.save(path, data)

    def tasks(self, feat="FEAT-001", one="not-started", two="not-started", evidence_one=""):
        body = TASKS.format(one=one, two=two, evidence_one=evidence_one, evidence_two="")
        text = frontmatter.render(
            {
                "feat": feat,
                "status": "ready",
                "spec_hash": hashing.draft_hash(self.draft.read_text()),
            },
            body,
        )
        return taskdoc.write(self.base, feat, text)

    def accepted(self, status="ready-to-publish"):
        text = self.draft.read_text()
        head, sep, body = text.partition("\n---\n")
        head = __import__("re").sub(r"^status:.*$", f"status: {status}", head, count=1, flags=8)
        digest = hashing.short(hashing.draft_hash(text))
        head = (
            head.rstrip("\n") + f"\nsignoffs:\n  - self | accept | sha256:{digest} | 2026-01-01\n"
        )
        self.draft.write_text(head + sep + body)

    def plan(self, feat="FEAT-001", tasks=None, files="src/refunds/request.py (new)"):
        sections = "".join(
            f"### {t} — [backend] x\n\nFiles: {files}\nChange: c\nTests: t\n\n"
            for t in (tasks or [])
        )
        put(
            self.base / "work" / "general" / feat / "plans" / f"{feat}.plan.md",
            frontmatter.render(
                {
                    "feat": feat,
                    "type": "plan",
                    "status": "draft",
                    "tasks": list(tasks or []),
                },
                "## Context\n\nApproach: x\nRead first: None — new module\nCommands: make test\n\n"
                "## Feature DoD\n\n- done\n\n"
                + VERIFY
                + "## Open Dev questions\n\nNone\n\n"
                + sections,
            ),
        )

    def test_bare_scope_shows_the_menu_and_next_wave(self):
        self.accepted()
        self.tasks()
        answer = forge_scope.detect_scope(self.root, "REF")
        self.assertEqual(answer["gate"], "menu")
        self.assertEqual(answer["suggestion"], ["FEAT-001"])
        self.assertEqual(answer["menu"][0]["id"], "next-wave")
        self.assertTrue(answer["menu"][0]["recommended"])
        self.assertEqual(
            {m["id"] for m in answer["menu"]},
            {"next-wave", "one-feature", "one-task", "whole-group"},
        )

    def test_no_scope_named_suggests_only_the_ready_frontier(self):
        self.accepted()
        self.tasks()
        answer = forge_scope.detect_scope(self.root, "REF", all_items=True)
        self.assertEqual(answer["gate"], "proceed")
        self.assertEqual(answer["suggestion"], ["FEAT-001"])
        self.assertEqual(answer["suggestion_detail"]["task_count"], 2)
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertEqual(answer["items"][0]["wave"], 1)

    def test_named_clean_feature_proceeds(self):
        self.accepted()
        self.tasks()
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertEqual(answer["gate"], "proceed")
        self.assertEqual(answer["items"][0]["wave"], 1)

    def test_in_flight_work_forces_confirm_even_when_named(self):
        self.accepted()
        self.tasks(one="in-progress")
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertEqual(answer["gate"], "confirm")
        self.assertEqual(answer["items"][0]["in_flight"]["in_progress_or_done"], ["TASK-001-1"])

    def test_done_task_is_frozen_never_rewritten(self):
        self.accepted()
        self.tasks(one="done", evidence_one="Evidence: make test -> 42")
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertEqual(answer["items"][0]["in_flight"]["in_progress_or_done"], ["TASK-001-1"])

    def test_existing_plan_forces_confirm(self):
        self.accepted()
        self.tasks()
        self.plan()
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertEqual(answer["gate"], "confirm")
        self.assertTrue(answer["items"][0]["plan"]["exists"])

    def test_unaccepted_feature_is_ineligible_with_a_reason(self):
        self.tasks()
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertFalse(answer["items"][0]["eligible"])
        self.assertTrue(answer["items"][0]["why_not"])

    def test_stale_tasks_are_ineligible(self):
        self.accepted()
        put_tasks(
            self.base / "work" / "general" / "FEAT-001" / "FEAT-001.tasks.md",
            frontmatter.render(
                {"feat": "FEAT-001", "status": "ready", "spec_hash": "deadbeef"},
                TASKS.format(
                    one="not-started", two="not-started", evidence_one="", evidence_two=""
                ),
            ),
        )
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertFalse(answer["items"][0]["eligible"])
        self.assertTrue(any("stale" in w for w in answer["items"][0]["why_not"]))

    def test_open_blocking_question_means_ineligible(self):
        self.accepted()
        self.tasks()
        put(
            self.base / "records" / "questions" / "Q-001--window.md",
            frontmatter.render(
                {
                    "id": "Q-001",
                    "type": "q",
                    "scope": "REF",
                    "title": "Which window?",
                    "status": "open",
                    "blocking": True,
                    "affects": ["REF:FEAT-001"],
                },
                "## Question\n\nWhich window applies?\n",
            ),
        )
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertFalse(answer["items"][0]["eligible"])
        self.assertTrue(any("blocking" in w.lower() for w in answer["items"][0]["why_not"]))

    def test_a_plan_gate_waits_for_the_confirmed_design(self):
        self.accepted()
        self.tasks()
        designflow.update(self.base, "FEAT-001", {"design_gate": "plan", "design": "drawn"})
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertFalse(answer["items"][0]["eligible"])
        self.assertTrue(any("design" in w for w in answer["items"][0]["why_not"]))
        designflow.update(self.base, "FEAT-001", {"design": "confirmed"})
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertTrue(any("design set" in w for w in answer["items"][0]["why_not"]))
        designflow.update(self.base, None, {"design": "confirmed"})
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertTrue(answer["items"][0]["eligible"], answer["items"][0]["why_not"])

    def test_legacy_id_is_not_an_alias(self):
        self.accepted()
        self.tasks()
        answer = forge_scope.detect_scope(self.root, "REF", feat="STORY-001")
        self.assertNotEqual(answer["gate"], "proceed")

    def test_partial_plan_carries_planned_and_pending(self):
        self.accepted()
        self.tasks()
        self.plan()
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        state = answer["items"][0]["plan"]
        self.assertTrue(state["exists"])
        self.assertEqual((state["planned"], state["partial"]), ([], False))

    def test_stale_approval_means_ineligible(self):
        self.accepted()
        self.tasks()
        self.draft.write_text(self.draft.read_text().replace("traceable", "auditable"))
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertFalse(answer["items"][0]["eligible"])
        self.assertTrue(any("approval is stale" in w for w in answer["items"][0]["why_not"]))

    def add_feature(self, feat, **extra):
        text = self.draft.read_text()
        text = text.replace("FEAT-001", feat).replace("AC-001-", f"AC-{feat[-3:]}-")
        head, sep, body = text.partition("\n---\n")
        for key, value in extra.items():
            if isinstance(value, list):
                lines = "\n".join(f"  - {item}" for item in value)
                head += f"\n{key}:\n{lines}"
            else:
                head += f"\n{key}: {value}"
        path = self.base / "work" / "general" / feat / f"{feat}.feature.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(head + sep + body)
        # Bind the copied sign-off to this feature's own body, not FEAT-001's digest.
        head, sep, body = path.read_text().partition("\n---\n")
        import re

        digest = hashing.short(hashing.draft_hash(head + sep + body))
        head = re.sub(r"sha256:[0-9a-f]{12}", f"sha256:{digest}", head)
        path.write_text(head + sep + body)
        tasks = TASKS.format(one="not-started", two="not-started", evidence_one="", evidence_two="")
        tasks = tasks.replace("TASK-001-", f"TASK-{feat[-3:]}-")
        tasks = tasks.replace("AC-001-", f"AC-{feat[-3:]}-")
        tasks_path = self.base / "work" / "general" / feat / f"{feat}.tasks.md"
        tasks_path.parent.mkdir(parents=True, exist_ok=True)
        put_tasks(
            tasks_path,
            frontmatter.render(
                {
                    "feat": feat,
                    "status": "ready",
                    "spec_hash": hashing.draft_hash(head + sep + body),
                },
                tasks,
            ),
        )
        return path

    def test_feature_dependencies_form_ordered_waves(self):
        self.accepted()
        self.tasks()
        self.add_feature("FEAT-002", depends_on=["FEAT-001"])
        answer = forge_scope.detect_scope(self.root, "REF")
        self.assertEqual(
            [(i["feature"], i["wave"]) for i in answer["items"]], [("FEAT-001", 1), ("FEAT-002", 2)]
        )
        self.assertEqual(answer["suggestion"], ["FEAT-001"])
        waiting = next(i for i in answer["items"] if i["feature"] == "FEAT-002")
        self.assertFalse(waiting["eligible"])

    def test_a_feature_waits_until_its_dependency_is_done(self):
        """Depends on means complete first: FEAT-002 is not planned while FEAT-001 is open."""
        self.accepted()
        self.tasks()
        self.add_feature("FEAT-002", depends_on=["FEAT-001"])
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-002")
        self.assertEqual(answer["gate"], "stop")
        self.assertIn("waits for FEAT-001 to be done (Depends on)", answer["items"][0]["why_not"])

    MINH = "planned\nStatus by: minh via codex, 2026-12-18T01:00:00Z"

    def test_plans_run_in_parallel(self):
        """Another person's open plan holds only its own tasks: other features may be planned."""
        self.accepted()
        self.tasks(one=self.MINH)
        self.plan(tasks=["TASK-001-1"])
        self.add_feature("FEAT-002")
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-002")
        self.assertEqual(answer["gate"], "proceed")
        self.assertEqual(sorted(answer["open_plans"]), ["FEAT-001"])
        self.assertEqual(answer["ready"], ["FEAT-002"])
        # The free task of the held feature may be planned next to it, and the card says who
        # holds the other one.
        again = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        item = again["items"][0]
        self.assertTrue(item["eligible"], item.get("why_not"))
        self.assertEqual(item["taken"], {"TASK-001-1": "minh via codex since 2026-12-18T01:00:00Z"})
        self.assertEqual(item["plan_size"]["next"]["covers"], ["TASK-001-2"])

    def test_a_task_waiting_for_an_open_task_is_not_free(self):
        """A task that builds on a planned task waits: nothing else is free, so it stops."""
        self.accepted()
        self.tasks(one=self.MINH, two="not-started\nDepends on: TASK-001-1")
        self.plan(tasks=["TASK-001-1"])
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        item = answer["items"][0]
        self.assertEqual(item["plan_size"]["mode"], "wait")
        self.assertEqual(item["plan_size"]["waiting"], {"TASK-001-2": ["TASK-001-1 (planned)"]})
        self.assertFalse(item["eligible"])
        self.assertIn("taken (TASK-001-1 by minh via codex", item["why_not"][0])
        self.assertIn("forge.py takeover FEAT-001", item["why_not"][0])
        self.assertEqual(answer["gate"], "stop")
        stop = answer["nothing_ready"]
        self.assertEqual(stop["building"][0]["user"], "minh")
        self.assertIn("nothing is ready to plan or code now", stop["why"])

    def test_my_own_open_plan_asks_before_planning_more(self):
        """My own planned task: the free ones may be planned next to it, after a confirm."""
        self.accepted()
        self.tasks(one="planned")
        self.plan(tasks=["TASK-001-1"])
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertEqual(answer["gate"], "confirm")
        self.assertEqual(answer["confirm"]["kind"], "open-plan")
        self.assertEqual(answer["confirm"]["options"][0]["id"], "remaining")

    def settle(self, feat="FEAT-001", one="done", two="blocked"):
        """FEAT's two tasks: one done with evidence, the other as given."""
        path = self.base / "work" / "general" / feat / f"{feat}.tasks.md"
        text = read_tasks(path)
        num = feat[-3:]
        for tid, word in ((f"TASK-{num}-1", one), (f"TASK-{num}-2", two)):
            head, sep, rest = text.partition(f"### {tid}")
            rest = rest.replace("Status: not-started", f"Status: {word}", 1)
            if word == "done":
                rest = rest.replace("Done when:", "Evidence: make test -> 4 passed\nDone when:", 1)
            if word == "blocked":
                rest = rest.replace("Done when:", "Blocked: no GitHub remote yet\nDone when:", 1)
            text = head + sep + rest
        put_tasks(path, text)

    def test_a_blocked_task_does_not_hold_the_plan_slot(self):
        """Nobody can work on a blocked task: the next feature may be planned."""
        self.accepted()
        self.tasks(one="done", two="blocked", evidence_one="Evidence: make test -> 4 passed")
        self.plan()
        self.add_feature("FEAT-002")
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-002")
        self.assertEqual(answer["open_plans"], {})
        self.assertEqual(answer["blocked_tasks"], {"FEAT-001": ["TASK-001-2"]})
        self.assertTrue(answer["items"][0]["eligible"], answer["items"][0].get("why_not"))

    def test_an_unplanned_task_does_not_hold_the_plan_slot(self):
        """After a partial plan, a not-started task nobody planned holds nothing."""
        self.accepted()
        self.tasks(one="done", evidence_one="Evidence: make test -> 4 passed")
        self.plan(tasks=["TASK-001-1"])
        self.add_feature("FEAT-002")
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-002")
        self.assertEqual(answer["open_plans"], {})
        self.assertTrue(answer["items"][0]["eligible"], answer["items"][0].get("why_not"))

    def test_an_in_progress_task_holds_only_itself(self):
        self.accepted()
        self.tasks(one="in-progress")
        self.plan(tasks=["TASK-001-1"])
        self.add_feature("FEAT-002")
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-002")
        self.assertEqual(answer["open_plans"], {"FEAT-001": ["TASK-001-1"]})
        self.assertTrue(answer["items"][0]["eligible"], answer["items"][0].get("why_not"))

    def test_a_feature_builds_on_a_settled_dependency_with_a_note(self):
        """Done except blocked tasks is enough to build on, and the plan is told what is held."""
        self.accepted()
        self.tasks(one="done", two="blocked", evidence_one="Evidence: make test -> 4 passed")
        self.add_feature("FEAT-002", depends_on=["FEAT-001"])
        item = forge_scope.detect_scope(self.root, "REF", feat="FEAT-002")["items"][0]
        self.assertTrue(item["eligible"], item.get("why_not"))
        self.assertEqual(
            item["notes"],
            ["FEAT-001 still has blocked TASK-001-2: check this feature does not need it"],
        )

    def test_a_feature_with_nothing_done_is_not_settled(self):
        self.accepted()
        self.tasks(one="blocked", two="blocked")
        self.add_feature("FEAT-002", depends_on=["FEAT-001"])
        item = forge_scope.detect_scope(self.root, "REF", feat="FEAT-002")["items"][0]
        self.assertIn("waits for FEAT-001 to be done (Depends on)", item["why_not"])

    def test_a_settled_foundation_lets_code_features_plan(self):
        """A foundation task blocked from outside (CI without a remote) freezes nothing."""
        self.accepted()
        self.tasks()
        self.add_feature("FEAT-002", kind="foundation")
        self.settle("FEAT-002")
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        item = answer["items"][0]
        self.assertTrue(item["eligible"], item.get("why_not"))
        self.assertIn("FEAT-002 still has blocked TASK-002-2", item["notes"][0])

    def test_several_eligible_features_are_all_ready(self):
        self.accepted()
        self.tasks()
        self.add_feature("FEAT-003", code="false")
        answer = forge_scope.detect_scope(self.root, "REF", all_items=True)
        self.assertEqual(answer["gate"], "menu")
        self.assertEqual(answer["suggestion"], ["FEAT-001"])
        self.assertIn("FEAT-001", answer["ready"])
        self.assertNotIn("workers", answer)

    def test_an_unlocked_stack_stops_the_first_code_plan(self):
        from kitlib import stack

        path = stack.path_for(self.root, "REF")
        path.unlink()
        self.accepted()
        self.tasks()
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        self.assertEqual(answer["gate"], "stack")
        self.assertEqual(answer["stack"]["decision"], "open")
        self.assertEqual(answer["stack"]["options"][0]["choice"], "choose now")

    def test_unfinished_foundation_defers_code_but_not_docs(self):
        self.accepted()
        self.tasks()
        self.add_feature("FEAT-002", kind="foundation")
        self.add_feature("FEAT-003", code="false")
        answer = forge_scope.detect_scope(self.root, "REF")
        waves = {i["feature"]: i["wave"] for i in answer["items"]}
        self.assertEqual(waves, {"FEAT-001": 2, "FEAT-002": 1, "FEAT-003": 1})
        eligible = {i["feature"] for i in answer["items"] if i["eligible"]}
        self.assertEqual(eligible, {"FEAT-002", "FEAT-003"})  # coding FEAT-001 waits
        self.assertEqual(answer["suggestion"], ["FEAT-002"])

    def test_one_task_selection_does_not_expand_to_the_feature(self):
        self.accepted()
        self.tasks()
        answer = forge_scope.detect_scope(self.root, "REF", task_id="TASK-001-2")
        self.assertEqual(answer["gate"], "proceed")
        self.assertEqual([t["id"] for t in answer["items"][0]["tasks"]], ["TASK-001-2"])
        self.assertEqual(answer["suggestion_detail"]["task_count"], 1)

    def test_task_prerequisite_is_reported_before_planning(self):
        self.accepted()
        path = self.tasks()
        first, second = path.read_text().split("### TASK-001-2", 1)
        path.write_text(
            first
            + "### TASK-001-2"
            + second.replace(
                "Traces to: AC-001-2", "Depends on: TASK-001-1\nTraces to: AC-001-2", 1
            )
        )
        answer = forge_scope.detect_scope(self.root, "REF", task_id="TASK-001-2")
        prerequisites = answer["items"][0]["selection"]["prerequisites"]
        self.assertEqual([p["id"] for p in prerequisites], ["TASK-001-1"])

    def test_code_root_touches_reports_existing_and_new_paths(self):
        self.accepted()
        (self.base / "src").mkdir()
        (self.base / "src" / "existing.py").write_text("x = 1\n")
        self.tasks()
        # Files come from the plan's task section; a task's own text names none.
        self.plan(tasks=["TASK-001-1"], files="src/existing.py (changed) · src/new.py (new)")
        answer = forge_scope.detect_scope(self.root, "REF", feat="FEAT-001")
        states = {t["path"]: t["state"] for t in answer["items"][0]["tasks"][0]["touches"]}
        self.assertEqual(states, {"src/existing.py": "exists", "new:src/new.py": "new-ok"})
        self.assertTrue(answer["code_roots"])
