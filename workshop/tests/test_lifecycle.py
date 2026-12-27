"""Local lifecycle decisions must survive cache rebuilds without remote calls."""

import importlib.util
import json
import shutil
import subprocess
from unittest.mock import patch

from kitlib import (
    chain,
    frontmatter,
    graph,
    graph_query,
    hashing,
    lifecycle,
    publish,
    review,
    task_validation,
    taskdoc,
    workspace,
)
from tests.support import PLAN, put, put_tasks, read_tasks, task_block
from tests.test_workflow import DRAFT, WorkflowTestCase


class LifecycleTests(WorkflowTestCase):
    def apply(self, action):
        preview = lifecycle.transition(self.base, "REF:FEAT-001", action)
        return lifecycle.transition(self.base, "REF:FEAT-001", action, confirm=preview["confirm"])

    def approve(self, url="https://example.test/approval/1"):
        text = self.draft.read_text()
        evidence = review.Evidence(
            "comment", "712020:aa11", url, review.marker_for(text, "REF:FEAT-001")
        )
        self.draft.write_text(review.promote(self.draft, "REF:FEAT-001", self.manifest, evidence))

    def plan(self):
        text = self.draft.read_text()
        put(self.base / "work/general/FEAT-001/plans/FEAT-001.plan.md", PLAN)
        tasks = "\n".join(task_block(n, done="observable criterion verified") for n in (1, 2))
        put_tasks(
            self.base / "work/general/FEAT-001/FEAT-001.tasks.md",
            frontmatter.render(
                {"feat": "FEAT-001", "status": "ready", "spec_hash": hashing.draft_hash(text)},
                tasks,
            ),
        )
        # Confirmed tasks: the feature has left the BA's `tasks` station (only once every
        # feature of its group is accepted).
        if not chain.tasks_gate(self.base, "FEAT-001"):
            chain.confirm_tasks(self.base, "FEAT-001")

    def test_a_transition_makes_the_folder_of_its_record(self):
        """A new agents project has no empty folders (kitlib/audience.py, starter_files)."""
        shutil.rmtree(self.base / "records")
        self.approve()
        made = self.apply("return-spec")
        self.assertTrue(list((self.base / "records/decisions").glob(f"{made['record']}*.md")))

    def test_deferral_survives_restart_and_rebuild(self):
        self.approve()
        self.plan()
        self.assertTrue(task_validation.planning(self.base, "FEAT-001")["passing"])
        self.apply("request-publish")
        self.assertEqual(lifecycle.feature(self.base, "REF:FEAT-001")["station"], "publish")
        self.apply("defer-publish")
        graph.build(self.root, "REF")
        row = graph_query.board(graph_query.Store(self.root, "REF"))[0]
        self.assertEqual((row["station"], row["condition"]), ("plan", "complete"))
        self.assertEqual(len(lifecycle.decisions(self.base, "REF:FEAT-001")), 2)

    def test_rollback_invalidates_approval_without_faking_stale_hash(self):
        self.approve()
        self.plan()
        digest = hashing.draft_hash(self.draft.read_text())
        tasks = taskdoc.read(self.base, "FEAT-001")
        self.apply("return-spec")
        self.assertEqual(hashing.draft_hash(self.draft.read_text()), digest)
        self.assertEqual(taskdoc.read(self.base, "FEAT-001"), tasks)
        self.assertEqual(
            lifecycle.approval_state(self.base, "FEAT-001", self.draft.read_text()), "invalidated"
        )
        with self.assertRaises(review.ApprovalError):
            self.approve()
        self.approve("https://example.test/approval/2")
        self.assertEqual(
            lifecycle.approval_state(self.base, "FEAT-001", self.draft.read_text()), "fresh"
        )

    def test_confirmation_is_bound_to_current_inputs(self):
        preview = lifecycle.transition(self.base, "REF:FEAT-001", "return-spec")
        self.draft.write_text(self.draft.read_text().replace("traceable", "auditable"))
        with self.assertRaisesRegex(ValueError, "confirmation"):
            lifecycle.transition(
                self.base, "REF:FEAT-001", "return-spec", confirm=preview["confirm"]
            )
        self.assertEqual(lifecycle.decisions(self.base, "REF:FEAT-001"), [])

    def test_shape_reopen_and_accept_survive_rebuild(self):
        self.draft.write_text(frontmatter.update(DRAFT, {"status": "draft"}))
        self.apply("reopen-shape")
        graph.build(self.root, "REF")
        self.assertEqual(
            graph_query.board(graph_query.Store(self.root, "REF"))[0]["station"], "shape"
        )
        self.apply("accept-slice")
        self.assertEqual(lifecycle.feature(self.base, "REF:FEAT-001")["station"], "spec")

    def test_published_feature_rewind_is_refused(self):
        plan = {"scope_id": "REF:FEAT-001", "rows": [{"id": "REF:FEAT-001"}]}
        publish.record_levels(self.base, plan, {"REF:FEAT-001": "PROJ-14"}, "sha256:1")
        with self.assertRaisesRegex(ValueError, "amendment"):
            lifecycle.transition(self.base, "REF:FEAT-001", "return-spec")

    def test_pending_transaction_blocks_board(self):
        (self.base / ".metadata/run/lifecycle-pending.json").write_text("{}")
        self.assertEqual(lifecycle.feature(self.base, "REF:FEAT-001")["condition"], "unknown")

    def test_forked_records_are_not_ordered_by_filename(self):
        self.apply("return-spec")
        path = next((self.base / "records" / "decisions").glob("DEC-001*.md"))
        fm, body = frontmatter.split(path.read_text())
        fm["id"] = "DEC-002"
        (path.parent / "DEC-002.md").write_text(frontmatter.render(fm, body))
        self.assertEqual(lifecycle.feature(self.base, "REF:FEAT-001")["condition"], "unknown")

    def test_same_length_edits_invalidate_graph(self):
        graph.build(self.root, "REF")
        store = graph_query.Store(self.root, "REF")
        self.assertEqual(store.freshness(), "fresh")
        self.draft.write_text(self.draft.read_text().replace("traceable", "auditable"))
        self.assertEqual(store.freshness(), "stale")
        with self.assertRaises(graph_query.QueryError):
            graph_query.board(store)

    def test_reserved_registry_feature_is_visible(self):
        from kitlib import rtm

        rtm.registry_upsert(
            self.base / ".metadata/id-registry.md", "REF:FEAT-002", {"Kind": "feature"}, "sw-craft"
        )
        graph.build(self.root, "REF")
        rows = graph_query.board(graph_query.Store(self.root, "REF"))
        reserved = next(r for r in rows if r["id"] == "REF:FEAT-002")
        self.assertEqual((reserved["station"], reserved["condition"]), ("spec", "not-started"))

    def test_publication_needs_an_accepted_feature_but_not_a_plan(self):
        ctx = publish.context(self.root, "FEAT-001", "REF")
        self.assertTrue(publish.preconditions(ctx))
        with self.assertRaises(ValueError):
            lifecycle.transition(self.base, "REF:FEAT-001", "request-publish")
        self.approve()
        self.assertEqual(publish.preconditions(ctx), [])
        self.assertIn("request-publish", lifecycle.feature(self.base, "REF:FEAT-001")["available"])
        self.apply("request-publish")
        self.assertEqual(lifecycle.feature(self.base, "REF:FEAT-001")["station"], "publish")

    def test_graph_of_another_schema_is_stale(self):
        graph.build(self.root, "REF")
        path = self.base / ".metadata/generated/graph/manifest.json"
        data = json.loads(path.read_text())
        data["schema_version"] = 0
        path.write_text(json.dumps(data))
        self.assertEqual(graph_query.Store(self.root, "REF").freshness(), "stale")

    def test_git_reuses_parent_and_requires_repo_for_embedded(self):
        child = self.root / "docs"
        workspace.init(child, "flat", "DOC", "Docs")
        self.assertTrue((child / ".specwright/project.yaml").is_file())
        self.assertFalse((child / ".git").exists())
        result = subprocess.run(
            ["git", "-C", str(child), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), str(self.root.parent))
        with (
            patch("kitlib.workspace.shutil.which", return_value=None),
            self.assertRaises(workspace.WorkspaceError),
        ):
            workspace.init(self.root / "missing", "flat", "NEW", "Missing")
        self.assertFalse((self.root / "missing/.specwright/project.yaml").exists())

    def test_mixed_stations_and_explicit_resume_do_not_move_siblings(self):
        from pathlib import Path

        other = self.base / "work/general/FEAT-002/FEAT-002.feature.md"

        other.parent.mkdir(parents=True, exist_ok=True)
        other.write_text(frontmatter.update(DRAFT, {"id": "FEAT-002", "status": "draft"}))
        self.approve()
        self.plan()
        graph.build(self.root, "REF")
        script = Path(__file__).resolve().parents[2] / "skills/sw-start/scripts/start.py"
        spec = importlib.util.spec_from_file_location("board_start", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        report = module.report(self.root)
        found = report["scopes_state"][0]
        self.assertEqual(found["next"][0], "sw-craft", "the hand-off goes on by itself")
        self.assertEqual(found["handoff"]["items"], ["REF:FEAT-002"])
        before = other.read_bytes()
        report = module.report(self.root, "REF:FEAT-001")
        # Its tasks no longer wait for the sibling feature, so it goes on to forge.
        self.assertEqual(report["scopes_state"][0]["next"][0], "sw-forge")
        self.assertEqual(other.read_bytes(), before)
        self.assertEqual(
            module.report(self.root, "FEAT-002")["scopes_state"][0]["next"][0], "sw-craft"
        )

    def test_return_refuses_a_feature_building_touched(self):
        self.approve()
        self.plan()
        tasks = self.base / "work/general/FEAT-001/FEAT-001.tasks.md"
        text = read_tasks(tasks)
        for action in ("return-spec", "return-review"):
            with self.subTest(action=action, how="started task"):
                put_tasks(tasks, text.replace("Traces to:", "Status: in-progress\nTraces to:", 1))
                with self.assertRaisesRegex(ValueError, "touched.*record.py change"):
                    lifecycle.transition(self.base, "REF:FEAT-001", action)
        put_tasks(tasks, text)
        feature_doc = self.draft.read_text()
        self.draft.write_text(feature_doc.replace("status: accepted", "status: in-development"))
        for action in ("return-spec", "return-review"):
            with (
                self.subTest(action=action, how="in-development"),
                self.assertRaisesRegex(ValueError, "touched.*record.py change"),
            ):
                lifecycle.transition(self.base, "REF:FEAT-001", action)
        self.assertEqual(lifecycle.decisions(self.base, "REF:FEAT-001"), [])

    def test_return_still_allowed_while_nothing_was_built(self):
        self.approve()
        self.plan()
        self.assertTrue(self.apply("return-review")["applied"])

    def test_a_pending_transaction_invalidates_only_its_target(self):
        self.approve()
        pending = self.base / ".metadata/run/lifecycle-pending.json"
        pending.write_text(json.dumps({"target": "REF:FEAT-002", "action": "return-spec"}))
        text = self.draft.read_text()
        self.assertEqual(lifecycle.approval_state(self.base, "FEAT-001", text), "fresh")
        self.assertNotEqual(lifecycle.feature(self.base, "REF:FEAT-001")["condition"], "unknown")
        from kitlib import review

        self.assertIsNone(review._guard(self.base / "project.yaml", "REF:FEAT-001"))
        pending.write_text(json.dumps({"target": "REF:FEAT-001", "action": "return-spec"}))
        self.assertEqual(lifecycle.approval_state(self.base, "FEAT-001", text), "invalidated")
        self.assertEqual(lifecycle.feature(self.base, "REF:FEAT-001")["condition"], "unknown")

    def test_an_unreadable_pending_transaction_invalidates_every_feature(self):
        self.approve()
        pending = self.base / ".metadata/run/lifecycle-pending.json"
        for body in ("{", "{}", "[]", '{"target": ""}'):
            pending.write_text(body)
            self.assertEqual(
                lifecycle.approval_state(self.base, "FEAT-001", self.draft.read_text()),
                "invalidated",
            )

    def test_remote_uncertainty_refuses_local_rollback(self):
        from kitlib import writelog

        writelog.intent(
            self.base / ".metadata/write-log.md", "abcd", 1, "sw-ship", "create", "REF:FEAT-001"
        )
        with self.assertRaisesRegex(ValueError, "recovery"):
            lifecycle.transition(self.base, "REF:FEAT-001", "return-spec")

    def test_worktree_git_file_is_reused(self):
        worktree = self.root.parent / (self.root.name + "-worktree")
        subprocess.run(
            [
                "git",
                "-C",
                str(self.root),
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.test",
                "commit",
                "--allow-empty",
                "-m",
                "fixture",
            ],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["git", "-C", str(self.root), "worktree", "add", "--detach", str(worktree)],
            check=True,
            capture_output=True,
        )
        try:
            self.assertTrue((worktree / ".git").is_file())
            workspace.init(worktree, "flat", "WT", "Worktree")
            self.assertFalse((worktree / ".specwright/.git").exists())
        finally:
            subprocess.run(
                ["git", "-C", str(self.root), "worktree", "remove", "--force", str(worktree)],
                check=True,
                capture_output=True,
            )

    def test_draft_questions_recommend_spec(self):
        script = (
            __import__("pathlib").Path(__file__).resolve().parents[2]
            / "skills/_shared/scripts/status.py"
        )
        spec = importlib.util.spec_from_file_location("board_status", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        row = {"station": "spec", "condition": "in-progress", "status": "draft"}
        self.assertEqual(module.recommend(row, "clean", []), ("sw-craft", "BA"))
        done = {"station": "plan", "condition": "complete", "status": "done"}
        self.assertEqual(module.recommend(done, "clean", []), ("none", "nobody"))
        change = [{"stage": "build"}]
        self.assertEqual(module.recommend(done, "clean", change), ("sw-forge", "Dev"))
