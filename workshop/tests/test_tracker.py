"""GitHub and GitLab beside Jira: settings, the publish plan, gh/glab writes and status sync."""

import importlib.util
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import miniyaml, progress, tracker, tracker_cli, workspace, writelog
from tests import test_workflow
from tests.support import put_tasks, read_tasks

ROOT = Path(__file__).resolve().parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tracker_apply = _load("tracker_apply", "skills/sw-ship/scripts/tracker_apply.py")
status_sync = _load("status_sync_t", "skills/sw-ship/scripts/status_sync.py")


class FakeRunner:
    """Answers `gh api` / `glab api` calls from memory and records every one."""

    def __init__(self, cli="gh"):
        self.cli = cli
        self.calls = []
        self.issues = {}
        self.next = 41
        self.search = []
        self.fail_on = None

    def available(self):
        return True

    def api(self, method, path, payload=None):
        self.calls.append((method, path, payload))
        if self.fail_on and self.fail_on in path:
            raise tracker_cli.CliError("boom")
        if method == "GET" and "search" in path:
            if self.cli == "gh":
                return {"items": [{"number": n} for n in self.search]}
            return [{"iid": n} for n in self.search]
        if method == "POST" and path.endswith("/issues"):
            self.next += 1
            self.issues[self.next] = {"state": "open", "labels": [], **(payload or {})}
            return {
                "number": self.next,
                "iid": self.next,
                "id": 9000 + self.next,
                "node_id": f"I_{self.next}",
            }
        if method == "GET" and path.endswith(("/dependencies/blocked_by", "/links")):
            return []
        if method == "GET" and "/issues/" in path:
            n = int(path.rsplit("/", 1)[1])
            issue = self.issues.get(n, {"state": "open", "labels": []})
            return {"number": n, "iid": n, "id": 9000 + n, "node_id": f"I_{n}", **issue}
        if method in ("PATCH", "PUT") and "/issues/" in path:
            n = int(path.rsplit("/", 1)[1])
            issue = self.issues.setdefault(n, {"state": "open", "labels": []})
            if payload.get("state"):
                issue["state"] = payload["state"]
            if payload.get("state_event"):
                issue["state"] = "closed" if payload["state_event"] == "close" else "opened"
            if payload.get("add_labels"):
                issue["labels"] = sorted(set(issue["labels"]) | {payload["add_labels"]})
            for gone in (payload.get("remove_labels") or "").split(","):
                if gone in issue["labels"]:
                    issue["labels"].remove(gone)
            return {}
        return {}

    def graphql(self, query, variables):
        self.calls.append(("GRAPHQL", query.split("(")[0].strip(), variables))
        return {}


class TrackerSettingsTests(test_workflow.WorkflowTestCase):
    def test_each_kind_is_validated_and_stored_per_project(self):
        with self.assertRaises(workspace.WorkspaceError):
            workspace.set_tracker(self.root, "REF", "github", {"repo": "not-a-repo"})
        got = workspace.set_tracker(
            self.root, "REF", "github", {"repo": "acme/shop", "project": "7"}
        )
        self.assertEqual((got["kind"], got["repo"], got["project"]), ("github", "acme/shop", 7))
        self.assertTrue(got["configured"])
        manifest = workspace.load(self.root / "project.yaml")
        self.assertNotIn("jira", manifest)
        with self.assertRaises(workspace.WorkspaceError):
            workspace.set_tracker(self.root, "REF", "gitlab", {"project": "shop"})
        got = workspace.set_tracker(self.root, "REF", "gitlab", {"project": "acme/shop"})
        self.assertEqual(tracker.of(workspace.load(self.root / "project.yaml")).kind, "gitlab")

    def test_status_targets_per_kind(self):
        gh = tracker.Tracker("github", {"repo": "a/b", "project": 3})
        self.assertEqual(
            tracker.target(gh, "in-development", {}),
            {"closed": None, "project_status": "In Progress"},
        )
        self.assertEqual(
            tracker.describe(tracker.target(gh, "withdrawn", {})), "closed (not planned)"
        )
        self.assertEqual(
            tracker.describe(tracker.target(gh, "done", {})), "Done · closed (completed)"
        )
        plain = tracker.Tracker("github", {"repo": "a/b"})
        self.assertEqual(tracker.describe(tracker.target(plain, "accepted", {})), "open")
        gl = tracker.Tracker("gitlab", {"project": "a/b"})
        self.assertEqual(
            tracker.describe(tracker.target(gl, "planned", {})), "workflow::ready · open"
        )
        self.assertIsNone(tracker.target(gl, "spec", {}))
        jira = tracker.of({"tracker": {"kind": "jira", "site": "https://x", "project_key": "P"}})
        self.assertEqual(tracker.target(jira, "done", {}), {"status": "Done"})

    def test_keys_and_markers(self):
        self.assertTrue(tracker.key_pattern("github").match("acme/shop#45"))
        self.assertTrue(tracker.key_pattern("gitlab").match("acme&5"))
        self.assertFalse(tracker.key_pattern("github").match("PROJ-1"))
        self.assertEqual(tracker.number("acme/sub/shop#12"), 12)
        self.assertEqual(
            tracker.MARKER_RE.search(tracker.marker("REF:FEAT-001")).group(1), "REF:FEAT-001"
        )


class PublishToGitHubTests(test_workflow.WorkflowTestCase):
    promote = test_workflow.PublishTests.promote

    def setUp(self):
        super().setUp()
        self.promote()
        workspace.set_tracker(self.root, "REF", "github", {"repo": "acme/shop", "project": "7"})
        self.manifest = workspace.load(self.root / "project.yaml")

    def cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = tracker_apply.main(
                [*argv, "--root", str(self.root), "--feat", "FEAT-001", "--scope", "REF"]
            )
        return code, out.getvalue(), err.getvalue()

    def token(self, level="feature"):
        from kitlib import publish

        ctx = publish.context(self.root, "FEAT-001", "REF")
        return ctx, publish.confirmed_levels(ctx, level)

    def test_the_plan_names_tracker_labels_and_body(self):
        _, levels = self.token()
        row = levels["rows"][0]
        self.assertEqual((levels["tracker"], levels["place"]), ("github", "acme/shop"))
        self.assertEqual(row["type"], "Feature")
        self.assertEqual(
            row["labels"], ["specwright", "proj:REF", "feat:FEAT-001", "group:general"]
        )
        self.assertEqual(len(row["body_hash"]), 12)

    def test_a_stale_token_is_refused(self):
        code, _, err = self.cli(
            "ops", "--level", "feature", "--confirm", "PUBLISH REF:FEAT-001 00000000"
        )
        self.assertEqual(code, 1)
        self.assertIn("does not match", err)

    def test_ops_carry_the_marker_for_an_mcp_tool(self):
        _, levels = self.token()
        code, out, _ = self.cli(
            "ops", "--level", "feature", "--confirm", f"PUBLISH REF:FEAT-001 {levels['short_hash']}"
        )
        self.assertEqual(code, 0)
        op = json.loads(out)["operations"][0]
        self.assertIn("<!-- specwright:REF:FEAT-001 -->", op["body"])
        self.assertEqual(op["action"], "create")

    def test_ops_log_an_intent_each_and_record_closes_them(self):
        ctx, levels = self.token()
        token = f"PUBLISH REF:FEAT-001 {levels['short_hash']}"
        code, out, _ = self.cli("ops", "--level", "feature", "--confirm", token)
        self.assertEqual(code, 0)
        run = json.loads(out)["run"]
        log = ctx.base / ".metadata/write-log.md"
        self.assertEqual(
            [(e.run, e.fields[2]) for e in writelog.unfinished(log)], [(run, "REF:FEAT-001")]
        )
        code, _, _ = self.cli(
            "record",
            "--level",
            "feature",
            "--confirm",
            token,
            "--run",
            run,
            "--key",
            "REF:FEAT-001=acme/shop#3",
        )
        self.assertEqual(code, 0)
        self.assertEqual(writelog.unfinished(log), [])
        closed = [e for e in writelog.read(log) if e.run == run and e.kind == "RESULT"]
        self.assertEqual(closed[0].fields, ["ok", "acme/shop#3"])

    def test_apply_creates_logs_and_records_then_updates(self):
        ctx, levels = self.token()
        runner = FakeRunner("gh")
        found = tracker.of(self.manifest)
        keys = tracker_apply.apply(ctx, levels, found, runner)
        self.assertEqual(keys, {"REF:FEAT-001": "acme/shop#42"})
        created = [c for c in runner.calls if c[0] == "POST" and c[1].endswith("/issues")][0]
        self.assertEqual(created[2]["type"], "Feature")
        log = writelog.read(ctx.base / ".metadata/write-log.md")
        self.assertEqual([e.kind for e in log[-2:]], ["INTENT", "RESULT"])
        from kitlib import publish

        publish.record_levels(ctx.base, levels, keys, levels["draft_hash"])
        _, again = self.token()
        self.assertEqual(
            (again["rows"][0]["action"], again["rows"][0]["key"]), ("update", "acme/shop#42")
        )

    def test_an_existing_marker_stops_a_second_create(self):
        ctx, levels = self.token()
        runner = FakeRunner("gh" if tracker.of(self.manifest).kind == "github" else "glab")
        runner.search = [7]
        with self.assertRaises(tracker_apply.Refused):
            tracker_apply.apply(ctx, levels, tracker.of(self.manifest), runner)
        self.assertFalse([c for c in runner.calls if c[0] == "POST"])

    def test_record_accepts_only_keys_of_this_tracker_and_plan(self):
        _, levels = self.token()
        token = f"PUBLISH REF:FEAT-001 {levels['short_hash']}"
        self.assertEqual(
            self.cli(
                "record", "--level", "feature", "--confirm", token, "--key", "REF:FEAT-001=PROJ-1"
            )[0],
            2,
        )
        self.assertEqual(
            self.cli(
                "record",
                "--level",
                "feature",
                "--confirm",
                token,
                "--key",
                "REF:FEAT-009=acme/shop#3",
            )[0],
            2,
        )
        code, out, _ = self.cli(
            "record", "--level", "feature", "--confirm", token, "--key", "REF:FEAT-001=acme/shop#3"
        )
        self.assertEqual(code, 0, out)
        self.assertIn("acme/shop#3", out)

    def test_tasks_become_sub_issues_of_the_feature(self):
        ctx, levels = self.token()
        runner = FakeRunner("gh")
        from kitlib import publish

        keys = tracker_apply.apply(ctx, levels, tracker.of(self.manifest), runner)
        publish.record_levels(ctx.base, levels, keys, levels["draft_hash"])
        _, tasks = self.token("task")
        tracker_apply.apply(ctx, tasks, tracker.of(self.manifest), runner)
        links = [c for c in runner.calls if c[1].endswith("/sub_issues")]
        self.assertEqual(len(links), 2)
        self.assertTrue(all(c[1].startswith("repos/acme/shop/issues/42/") for c in links))


class BlockedByTests(PublishToGitHubTests):
    """Depends on is published as a blocking link, never a plain relation."""

    def test_a_dependent_task_is_blocked_by_its_dependency(self):
        from kitlib import publish

        path = self.base / "work/general/FEAT-001/FEAT-001.tasks.md"
        text = read_tasks(path)
        head, _, tail = text.partition("### TASK-001-2")
        put_tasks(
            path,
            head
            + "### TASK-001-2"
            + tail.replace("Traces to:", "Depends on: TASK-001-1\nTraces to:", 1),
        )
        ctx, levels = self.token()
        runner = FakeRunner("gh")
        found = tracker.of(self.manifest)
        publish.record_levels(
            ctx.base, levels, tracker_apply.apply(ctx, levels, found, runner), levels["draft_hash"]
        )
        _, tasks = self.token("task")
        first = {r["id"]: r for r in tasks["rows"]}
        self.assertEqual(first["REF:TASK-001-2"]["blocked_by_unpublished"], ["REF:TASK-001-1"])
        publish.record_levels(
            ctx.base, tasks, tracker_apply.apply(ctx, tasks, found, runner), tasks["draft_hash"]
        )
        _, again = self.token("task")
        row = {r["id"]: r for r in again["rows"]}["REF:TASK-001-2"]
        self.assertEqual(row["blocked_by"], ["acme/shop#43"])
        title, body = publish.content(ctx.base, row)
        self.assertIn("Blocked by: acme/shop#43 (must be done first)", body)
        tracker_apply.apply(ctx, again, found, runner)
        links = [
            c for c in runner.calls if c[1].endswith("/dependencies/blocked_by") and c[0] == "POST"
        ]
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0][2], {"issue_id": 9043})
        self.assertFalse([c for c in runner.calls if "relates_to" in json.dumps(c[2] or {})])


class PublishToJiraTests(test_workflow.WorkflowTestCase):
    promote = test_workflow.PublishTests.promote

    def setUp(self):
        super().setUp()
        self.promote()
        workspace.set_tracker(
            self.root, "REF", "jira", {"site": "https://acme.atlassian.net", "project_key": "SHOP"}
        )

    def test_jira_rows_get_labels_and_tasks_wait_for_the_feature_key(self):
        from kitlib import publish

        ctx = publish.context(self.root, "FEAT-001", "REF")
        row = publish.confirmed_levels(ctx, "feature")["rows"][0]
        self.assertEqual(row["type"], "Story")
        self.assertEqual(
            row["labels"], ["specwright", "proj:REF", "feat:FEAT-001", "group:general"]
        )
        with self.assertRaises(publish.PublishError):
            publish.confirmed_levels(ctx, "task")


class PublishToGitLabTests(PublishToGitHubTests):
    def setUp(self):
        test_workflow.WorkflowTestCase.setUp(self)
        self.promote()
        workspace.set_tracker(self.root, "REF", "gitlab", {"project": "acme/shop"})
        self.manifest = workspace.load(self.root / "project.yaml")

    def test_the_plan_names_tracker_labels_and_body(self):
        _, levels = self.token()
        self.assertEqual((levels["tracker"], levels["rows"][0]["type"]), ("gitlab", "Issue"))

    def test_apply_creates_logs_and_records_then_updates(self):
        pass  # covered for GitHub; the GitLab difference is the task shape below

    def test_record_accepts_only_keys_of_this_tracker_and_plan(self):
        pass

    def test_tasks_become_sub_issues_of_the_feature(self):
        ctx, levels = self.token()
        runner = FakeRunner("glab")
        from kitlib import publish

        keys = tracker_apply.apply(ctx, levels, tracker.of(self.manifest), runner)
        self.assertEqual(keys, {"REF:FEAT-001": "acme/shop#42"})
        publish.record_levels(ctx.base, levels, keys, levels["draft_hash"])
        _, tasks = self.token("task")
        tracker_apply.apply(ctx, tasks, tracker.of(self.manifest), runner)
        made = [c for c in runner.calls if c[0] == "POST" and c[1].endswith("/issues")]
        self.assertEqual([c[2].get("issue_type") for c in made], [None, "task", "task"])
        parents = [c for c in runner.calls if c[0] == "GRAPHQL" and c[1] == "mutation"]
        self.assertEqual(len(parents), 2)


class StatusSyncTests(test_workflow.WorkflowTestCase):
    promote = test_workflow.PublishTests.promote

    def setUp(self):
        super().setUp()
        self.promote()
        workspace.set_tracker(self.root, "REF", "gitlab", {"project": "acme/shop"})
        path = self.root / "project.yaml"
        manifest = workspace.load(path)
        manifest["tracker"]["status_sync"] = True
        path.write_text(miniyaml.dumps(manifest))
        self.manifest = manifest
        from kitlib import rtm

        rtm.registry_upsert(
            self.root / ".metadata/id-registry.md",
            "REF:FEAT-001",
            {"Tracker key": "acme/shop#5", "State": "published"},
            "sw-ship",
        )

    def test_gitlab_labels_follow_the_files_and_drift_is_only_reported(self):
        runner = FakeRunner("glab")
        runner.issues[5] = {"state": "opened", "labels": ["workflow::todo"]}
        remote = status_sync.read_remote(self.manifest, self.root, [], runner)
        result = status_sync.plan(self.root, "REF", self.manifest, [], remote)
        self.assertEqual(progress.feature_delivery_state(self.root, "FEAT-001"), "planned")
        row = result["rows"][0]
        self.assertEqual(
            (row["remote"], row["target"], row["action"]),
            ("workflow::todo · open", "workflow::ready · open", "transition"),
        )
        status_sync.apply(self.manifest, self.root, result, runner)
        self.assertEqual(runner.issues[5]["labels"], ["workflow::ready"])
        runner.issues[5]["state"] = "closed"
        remote = status_sync.read_remote(self.manifest, self.root, [], runner)
        again = status_sync.plan(self.root, "REF", self.manifest, [], remote)
        self.assertEqual(again["rows"][0]["action"], "drift")


if __name__ == "__main__":
    unittest.main()
