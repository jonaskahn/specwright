"""Every feature, task and plan has one status set; the late states follow the tasks."""

import importlib.util
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import graph, markdown, progress, schema, task_validation
from tests import test_lifecycle, test_workflow
from tests.support import FEATURE_CHECKS, PLAN, TASK_CHECKS, put, put_tasks, read_tasks

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("forge", ROOT / "skills/sw-forge/scripts/forge.py")
forge = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(forge)

FULL_PLAN = PLAN.replace("tasks: []", "tasks: [TASK-001-1, TASK-001-2]") + "".join(
    f"\n### TASK-001-{n} — [backend] Criterion\n\nFiles: src/criterion_{n}.py (changed)\n"
    f"Change: meet criterion {n}.\nTests: criterion {n} input → verified\n"
    for n in (1, 2)
)


class StatusFlowTests(test_workflow.WorkflowTestCase):
    # Borrow the helpers only; inheriting LifecycleTests would rerun its tests here.
    approve = test_lifecycle.LifecycleTests.approve
    plan = test_lifecycle.LifecycleTests.plan

    def setUp(self):
        super().setUp()
        text = self.draft.read_text()
        self.draft.write_text(text)
        self.approve()
        self.plan()
        self.plan_path = put(self.base / "work/general/FEAT-001/plans/FEAT-001.plan.md", FULL_PLAN)

    def forge(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            code = forge.main([*argv, "--cwd", str(self.root)])
        return code, (json.loads(out.getvalue()) if code == 0 else None)

    def test_the_three_kinds_each_have_a_status_set(self):
        for kind in ("feature", "task", "plan"):
            self.assertIn("done", schema.STATUSES[kind])
        self.assertEqual(tuple(schema.STATUSES["task"]), markdown.TASK_PROGRESS)

    def test_planning_every_task_readies_the_plan(self):
        self.assertEqual(progress.status_of(self.plan_path), "draft")
        self.assertEqual(self.forge("plan", "TASK-001-1")[0], 0)
        self.assertEqual(progress.status_of(self.plan_path), "draft")
        self.assertEqual(self.forge("plan", "TASK-001-2")[0], 0)
        self.assertEqual(progress.status_of(self.plan_path), "ready")

    def test_a_task_is_done_only_after_it_went_in_progress(self):
        self.forge("plan", "--feat", "FEAT-001")
        err = io.StringIO()
        with redirect_stderr(err):
            code, _ = self.forge(
                "status", "TASK-001-1", "done", *TASK_CHECKS, "--evidence", "make test -> ok"
            )
        self.assertEqual(code, 2)
        self.assertIn(
            "TASK-001-1 is planned; mark it in-progress as the first step", err.getvalue()
        )
        self.assertEqual(self.forge("status", "TASK-001-1", "in-progress")[0], 0)
        done, _ = self.forge(
            "status", "TASK-001-1", "done", *TASK_CHECKS, "--evidence", "make test -> ok"
        )
        self.assertEqual(done, 0)

    def test_tasks_move_plan_and_feature(self):
        self.forge("plan", "--feat", "FEAT-001")
        code, data = self.forge("status", "TASK-001-1", "in-progress")
        self.assertEqual(code, 0)
        self.assertEqual(progress.status_of(self.plan_path), "in-progress")
        self.assertEqual(progress.status_of(self.draft), "in-development")
        self.assertEqual(data["plans"][0]["status"], "in-progress")
        for tid in ("TASK-001-1", "TASK-001-2"):
            self.forge("status", tid, "in-progress")
            self.forge("status", tid, "done", *TASK_CHECKS, "--evidence", "make test -> ok")
        self.assertEqual(progress.status_of(self.plan_path), "done")
        self.assertEqual(progress.status_of(self.draft), "in-development", "the gate is not proven")
        code, data = self.forge(
            "verify",
            "--feat",
            "FEAT-001",
            *FEATURE_CHECKS,
            "--dod",
            "--evidence",
            "make check -> ok",
        )
        self.assertEqual(code, 0)
        self.assertEqual(progress.status_of(self.draft), "done")
        # Built: a task does not move again in place; a change is a nested CR.
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), __import__("contextlib").redirect_stderr(err):
            code = forge.main(["status", "TASK-001-2", "in-progress", "--cwd", str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("record.py change --of FEAT-001", err.getvalue())
        self.assertEqual(progress.status_of(self.plan_path), "done")
        self.assertEqual(progress.status_of(self.draft), "done")

    def test_a_task_starts_only_after_its_dependencies_are_done(self):
        path = self.base / "work/general/FEAT-001/FEAT-001.tasks.md"
        text = read_tasks(path)
        head, _, tail = text.partition("### TASK-001-2")
        put_tasks(
            path, head + "### TASK-001-2" + tail.replace("Do:", "Depends on: TASK-001-1\nDo:", 1)
        )
        self.forge("plan", "--feat", "FEAT-001")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), __import__("contextlib").redirect_stderr(err):
            code = forge.main(["status", "TASK-001-2", "in-progress", "--cwd", str(self.root)])
        self.assertEqual(code, 2)
        self.assertIn("waits for TASK-001-1 (planned) to be done", err.getvalue())
        self.forge("status", "TASK-001-1", "in-progress")
        self.forge("status", "TASK-001-1", "done", *TASK_CHECKS, "--evidence", "make test -> ok")
        self.assertEqual(self.forge("status", "TASK-001-2", "in-progress")[0], 0)

    def test_an_in_development_feature_still_plans(self):
        self.forge("plan", "--feat", "FEAT-001")
        self.forge("status", "TASK-001-1", "in-progress")
        self.assertEqual(task_validation.planning(self.base, "FEAT-001")["findings"], [])

    def test_status_refreshes_the_console_data_once_it_exists(self):
        data = self.root / ".metadata/generated/data/tasks.json"
        self.forge("plan", "--feat", "FEAT-001")
        self.assertFalse(data.exists(), "no data files are made for a project without them")
        from kitlib import live

        self.assertEqual(live.refresh(self.root, "REF"), [])
        self.forge("status", "TASK-001-1", "in-progress")
        self.forge("status", "TASK-001-1", "done", *TASK_CHECKS, "--evidence", "make test -> ok")
        rows = {t["id"]: t for t in json.loads(data.read_text())["rows"]}
        self.assertEqual(rows["REF:TASK-001-1"]["progress"], "done")
        digests = {
            json.loads(p.read_text()).get("inputsDigest")
            for p in data.parent.glob("*.json")
            if p.name != "index.json"
        }
        self.assertEqual(len(digests), 1, "every kind is rebuilt from the same inputs")

    def test_done_needs_every_task_check_at_exit_zero(self):
        self.forge("plan", "--feat", "FEAT-001")
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), __import__("contextlib").redirect_stderr(err):
            code = forge.main(
                [
                    "status",
                    "TASK-001-1",
                    "done",
                    "--check",
                    "format=0",
                    "--check",
                    "lint=1",
                    "--evidence",
                    "ok",
                    "--cwd",
                    str(self.root),
                ]
            )
        self.assertEqual(code, 2)
        self.assertIn("lint: exit 1", err.getvalue())
        self.assertIn("test: not reported (`make test`, --check test=0)", err.getvalue())
        self.forge("status", "TASK-001-1", "in-progress")
        self.assertEqual(
            self.forge("status", "TASK-001-1", "done", *TASK_CHECKS, "--evidence", "ok")[0], 0
        )
        block = read_tasks(self.base / "work/general/FEAT-001/FEAT-001.tasks.md")
        self.assertIn("Checks: format 0 · lint 0 · test 0", block)

    def test_verify_needs_every_task_done_the_whole_gate_and_the_dod(self):
        self.forge("plan", "--feat", "FEAT-001")
        self.forge("status", "TASK-001-1", "in-progress")
        self.forge("status", "TASK-001-1", "done", *TASK_CHECKS, "--evidence", "ok")

        def verify(*extra):
            err = io.StringIO()
            with redirect_stdout(io.StringIO()), __import__("contextlib").redirect_stderr(err):
                code = forge.main(
                    [
                        "verify",
                        "--feat",
                        "FEAT-001",
                        *extra,
                        "--evidence",
                        "ok",
                        "--cwd",
                        str(self.root),
                    ]
                )
            return code, err.getvalue()

        code, err = verify(*FEATURE_CHECKS, "--dod")
        self.assertEqual(code, 2)
        self.assertIn("tasks not done yet: TASK-001-2", err)
        self.forge("status", "TASK-001-2", "in-progress")
        self.forge("status", "TASK-001-2", "done", *TASK_CHECKS, "--evidence", "ok")
        code, err = verify(*TASK_CHECKS, "--check", "gate=0", "--dod")
        self.assertIn("coverage: not reported", err)
        code, err = verify(*FEATURE_CHECKS)
        self.assertIn("--dod", err)
        self.assertEqual(verify(*FEATURE_CHECKS, "--dod")[0], 0)
        self.assertEqual(progress.status_of(self.draft), "done")
        self.assertIn("verified:", self.plan_path.read_text())
        # The record holds: a built feature's tasks do not move again (a nested CR does).
        self.assertEqual(self.forge("status", "TASK-001-2", "in-progress")[0], 2)
        self.assertIn("verified:", self.plan_path.read_text())

    def session_file(self):
        put(
            self.base / "work/general/FEAT-001/plans/prompts/SESSION-1.md",
            "# Build FEAT-001, session 1: x\n\nspec_hash h · covers TASK-001-1, TASK-001-2\n",
        )

    def test_one_command_starts_a_session_and_one_ends_it(self):
        self.forge("plan", "--feat", "FEAT-001")
        self.session_file()
        code, data = self.forge("session", "start", "FEAT-001/1")
        self.assertEqual((code, data["started"]), (0, ["TASK-001-1", "TASK-001-2"]))
        self.assertEqual(progress.status_of(self.draft), "in-development")
        end = ("session", "end", "FEAT-001/1", "--evidence", "make test -> ok")
        code, data = self.forge(*end, *TASK_CHECKS)
        self.assertEqual((code, data["done"]), (0, ["TASK-001-1", "TASK-001-2"]))
        self.assertIn("--dod", " ".join(data["next"]), "says what the feature gate still needs")
        self.assertEqual(progress.status_of(self.draft), "in-development")
        code, data = self.forge(*end, *FEATURE_CHECKS, "--dod")
        self.assertEqual((code, data["feature"]), (0, "done"))
        self.assertIn("Do you want to see it now?", data["see_it"]["ask"])
        self.assertIn("none installed, say nothing", " ".join(data["next"]))

    def test_a_session_end_keeps_a_stuck_task_open(self):
        self.forge("plan", "--feat", "FEAT-001")
        self.session_file()
        self.forge("session", "start", "FEAT-001/1")
        end = ("session", "end", "FEAT-001/1", "--evidence", "ok", *TASK_CHECKS)
        with redirect_stderr(io.StringIO()):
            self.assertEqual(self.forge(*end, "--blocked", "TASK-001-2")[0], 2, "needs a reason")
            self.assertEqual(self.forge(*end, "--done", "TASK-009-1")[0], 2, "not in the session")
            self.assertEqual(self.forge("session", "end", "FEAT-001/1")[0], 2, "needs evidence")
        code, data = self.forge(*end, "--blocked", "TASK-001-2", "--reason", "no sandbox key")
        self.assertEqual((code, data["done"]), (0, ["TASK-001-1"]))
        self.assertEqual(data["blocked"], ["TASK-001-2"])
        self.assertNotIn("verified", data)
        self.assertEqual(progress.status_of(self.draft), "in-development")

    def test_a_session_does_not_start_on_a_task_that_waits(self):
        self.forge("plan", "--feat", "FEAT-001")
        put(
            self.base / "work/general/FEAT-001/plans/prompts/SESSION-1.md",
            "# x\n\nspec_hash h · covers TASK-001-2\n",
        )
        path = self.base / "work/general/FEAT-001/FEAT-001.tasks.md"
        head, _, tail = read_tasks(path).partition("### TASK-001-2")
        put_tasks(
            path,
            head
            + "### TASK-001-2"
            + tail.replace("Traces to:", "Depends on: TASK-001-1\nTraces to:", 1),
        )
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(self.forge("session", "start", "FEAT-001/1")[0], 2)
        self.assertIn("TASK-001-2 waits for TASK-001-1", err.getvalue())

    def test_views_show_each_status_and_its_progress(self):
        self.forge("plan", "--feat", "FEAT-001")
        self.forge("status", "TASK-001-1", "in-progress")
        self.forge("status", "TASK-001-1", "done", *TASK_CHECKS, "--evidence", "make test -> ok")
        graph.build(self.root, "REF")
        board = (self.root / "work/general/FEAT-001/INDEX.md").read_text()
        self.assertEqual(board.splitlines()[0], "# work/general/FEAT-001")
        self.assertRegex(board, r"\| 1 \| TASK-001-1 \| backend \| done \|[^\n]*make test -> ok \|")
        self.assertRegex(board, r"\| 1 \| TASK-001-2 \| backend \| planned \|")
        self.assertIn("Next: build TASK-001-2", board)
        plans = (self.root / "work/general/FEAT-001/plans/INDEX.md").read_text()
        self.assertRegex(plans, r"\| FEAT-001.plan.md \| all tasks \| fresh \|")
        group = (self.root / "work/general/INDEX.md").read_text()
        self.assertRegex(group, r"\| \[FEAT-001\]\(FEAT-001/INDEX.md\) \|[^\n]*\| 2/2 \| 1/2 \|")
        root = (self.root / "INDEX.md").read_text().splitlines()
        self.assertEqual(root[1], "Up: none (this is the root board)")
        self.assertTrue(root[5].startswith("Next: "))


class JiraStateTests(unittest.TestCase):
    """One feature-to-Jira mapping, keyed by the delivery state derived from the files."""

    def test_each_feature_status_has_one_delivery_state(self):
        cases = {
            ("draft", False): "spec",
            ("in-review", False): "review",
            ("accepted", False): "accepted",
            ("accepted", True): "planned",
            ("in-development", True): "in-development",
            ("done", True): "done",
            ("superseded", False): "withdrawn",
        }
        for (status, planned), want in cases.items():
            self.assertEqual(progress.delivery_state(status, planned=planned), want, status)
        self.assertEqual(progress.delivery_state("done", shipped=True), "shipped")

    def test_every_delivery_state_maps_and_the_manifest_overrides_one(self):
        from kitlib import tracker

        manifest = {"status_map": {"planned": "Selected"}}
        mapping = tracker.status_map(tracker.of(manifest), manifest)
        states = {"accepted", "planned", "in-development", "done", "shipped", "withdrawn"}
        self.assertEqual(set(mapping), states)
        self.assertEqual(mapping["in-development"], "In Progress")
        self.assertEqual(mapping["done"], "Done")
        self.assertEqual(mapping["planned"], "Selected")
