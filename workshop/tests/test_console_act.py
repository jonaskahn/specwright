"""The console writes only through the kit's scripts: same rules, a dry run first, guarded."""

import http.client
import json
import shutil
import tempfile
import threading
import unittest
from pathlib import Path

from kitlib import console_act as act
from kitlib import dataformat, live, view_server
from tests import test_e2e_projects as e2e
from tests.support import put_tasks

ROOT = Path(__file__).resolve().parents[2]
SKIP = {"skip_review": "light project, the owner read it"}


def tree(root: Path) -> dict:
    return act._tree(root)


class ConsoleFlow(unittest.TestCase):
    """One project, light depth, two drafted features: the person works from the console."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        e2e.HERE = Path(cls.tmp.name)
        repo = e2e.HERE / "app"
        (repo / "src").mkdir(parents=True)
        for k in (1, 2):
            (repo / f"src/criterion_001_{k}.py").write_text("x = 1\n")
        cls.root = root = repo / ".specwright"
        e2e.run(
            "sw-start/scripts/workspace.py",
            "init",
            "--root",
            root,
            "--mode",
            "flat",
            "--scope",
            "REF",
            "--name",
            "Refunds",
        )
        e2e.run(
            "sw-start/scripts/workspace.py", "governance", "set", "depth", "light", "--cwd", root
        )
        e2e.brief(root, "refund")
        e2e.agree(root, "refund")
        e2e.run(
            "sw-start/_shared/scripts/record.py",
            "accept-split",
            "--by",
            "human",
            "--idea",
            "IDEA-refund",
            "--group",
            "refunds",
            "--item",
            "Request a refund",
            "--item",
            "Decide a refund",
            "--evidence-kind",
            "session",
            "--cwd",
            root,
        )
        e2e.objective(root, "REF")
        e2e.write_feature(root, "refunds", "REF", "FEAT-001", "Request a refund")
        e2e.write_feature(root, "refunds", "REF", "FEAT-002", "Decide a refund")
        e2e.run(
            "sw-start/_shared/scripts/sw_lint.py", "--root", root, "--gate", "review", ok=(0, 10)
        )
        live.sync(root, create=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def act(self, action, key, fields=None):
        body = {"action": action, "key": key, "fields": fields or {}}
        checked = act.check(self.root, body)
        if not checked["ok"]:
            return checked, None
        return checked, act.do(self.root, {**body, "seen": checked["seen"]})

    def enabled(self, key):
        return {
            a["action"]: (a["enabled"], a["why"]) for a in act.options(self.root, key)["actions"]
        }

    def feature(self, key):
        rows = json.loads((dataformat.data_dir(self.root, None) / "features.json").read_text())
        return next(r for r in rows["rows"] if r["id"] == key)

    def test_1_a_question_is_answered_after_a_dry_run(self):
        e2e.run(
            "sw-start/_shared/scripts/record.py",
            "q",
            "new",
            "--title",
            "Does a refund include shipping",
            "--affects",
            "FEAT-001",
            "--option",
            "Include shipping",
            "--option",
            "Exclude shipping",
            "--default",
            "B",
            "--default-why",
            "Shipping was a service the buyer used",
            "--status",
            "open",
            "--cwd",
            self.root,
        )
        offered = act.options(self.root, "REF:Q-001")
        self.assertEqual(offered["question"]["options"], ["Include shipping", "Exclude shipping"])
        self.assertEqual(offered["question"]["suggested"], "B")
        self.assertEqual(
            offered["question"]["suggestedWhy"], "Shipping was a service the buyer used"
        )
        self.assertTrue(offered["question"]["blocking"])
        self.assertTrue(self.enabled("REF:Q-001")["q-answer"][0])
        body = {
            "action": "q-answer",
            "key": "REF:Q-001",
            "fields": {
                "answer": "Include shipping",
                "effects": [{"feature": "REF:FEAT-001", "change": "none"}],
            },
        }
        before = tree(self.root)
        checked = act.check(self.root, body)
        self.assertTrue(checked["ok"], checked)
        self.assertEqual(act._changed(before, tree(self.root)), [], "a check writes nothing")
        self.assertTrue(any(c.startswith("new records/decisions/DEC-") for c in checked["changed"]))
        done = act.do(self.root, {**body, "seen": checked["seen"]})
        self.assertTrue(done["ok"], done)
        self.assertIn("status: answered", next(self.root.rglob("Q-001*.md")).read_text())
        self.assertFalse(self.enabled("REF:Q-001")["q-answer"][0])
        made = act.changes_since(self.root)
        self.assertEqual(act.words(made[-1]), "Answer REF:Q-001: Include shipping")

    def test_2_a_feature_is_accepted_and_the_board_follows(self):
        self.assertEqual(self.enabled("REF:FEAT-001")["feature-accept"], (True, ""))
        # depth: light with optional sign-off: one critic reviews, then the owner accepts.
        checked, done = self.act("feature-accept", "REF:FEAT-001")
        self.assertFalse(checked["ok"] and done["ok"], "no feature skips review")
        for step in ("start", "seal"):
            e2e.run("sw-craft/scripts/debate.py", step, "--feat", "FEAT-001", "--cwd", self.root)
        checked, done = self.act("feature-accept", "REF:FEAT-001")
        self.assertTrue(checked["ok"] and done["ok"], (checked, done))
        self.assertEqual(self.feature("REF:FEAT-001")["featureState"], "confirmed")
        self.assertEqual(
            self.enabled("REF:FEAT-001")["feature-accept"], (False, "already accepted")
        )
        self.assertIn("no tasks yet", self.enabled("REF:FEAT-001")["tasks-confirm"][1])

    def test_3_tasks_are_confirmed_once_the_group_is_accepted(self):
        self.act("feature-accept", "REF:FEAT-002", SKIP)
        from kitlib import frontmatter, hashing

        draft = next(self.root.rglob("FEAT-001.feature.md"))
        blocks = "".join(
            f"\n### TASK-001-{k} — [backend] Criterion {k}\nTraces to: AC-001-{k}\n"
            "Do:\n  1. Meet the criterion.\nDone when: observable criterion verified\n"
            for k in (1, 2)
        )
        put_tasks(
            draft.parent / "FEAT-001.tasks.md",
            frontmatter.render(
                {
                    "feat": "FEAT-001",
                    "status": "ready",
                    "spec_hash": hashing.draft_hash(draft.read_text()),
                },
                blocks,
            ),
        )
        self.assertTrue(self.enabled("REF:FEAT-001")["tasks-confirm"][0])
        checked, done = self.act("tasks-confirm", "REF:FEAT-001")
        self.assertTrue(done and done["ok"], (checked, done))
        self.assertEqual(self.feature("REF:FEAT-001")["tasksState"], "confirmed")

    def test_4_a_task_is_blocked_and_unblocked_but_never_done(self):
        e2e.plan(self.root, "FEAT-001", "src/")
        e2e.run("sw-forge/scripts/forge.py", "plan", "--feat", "FEAT-001", "--cwd", self.root)
        with self.assertRaisesRegex(act.Refused, "reason is needed"):
            act.check(
                self.root,
                {"action": "task-status", "key": "REF:TASK-001-1", "fields": {"state": "blocked"}},
            )
        with self.assertRaisesRegex(act.Refused, "state must be one of"):
            act.check(
                self.root,
                {"action": "task-status", "key": "REF:TASK-001-1", "fields": {"state": "done"}},
            )
        _, done = self.act(
            "task-status", "REF:TASK-001-1", {"state": "blocked", "reason": "BR-001 is unclear"}
        )
        self.assertTrue(done["ok"], done)
        tasks = json.loads((dataformat.data_dir(self.root, None) / "tasks.json").read_text())[
            "rows"
        ]
        self.assertEqual(
            next(t for t in tasks if t["id"].endswith("TASK-001-1"))["progress"], "blocked"
        )
        _, done = self.act("task-status", "REF:TASK-001-1", {"state": "planned"})
        self.assertTrue(done["ok"], done)

    def test_5_a_refusal_is_the_scripts_own_words(self):
        # Q-001 is answered: record.py, not the console, refuses a second answer.
        checked = act.check(
            self.root,
            {
                "action": "q-answer",
                "key": "REF:Q-001",
                "fields": {
                    "answer": "Exclude shipping",
                    "effects": [{"feature": "REF:FEAT-001", "change": "none"}],
                },
            },
        )
        self.assertFalse(checked["ok"])
        self.assertTrue(checked["said"], checked)

    def test_7_a_lifecycle_move_uses_the_scripts_own_preview(self):
        offered = self.enabled("REF:FEAT-002")
        self.assertIn("return-spec", offered, offered)
        before = tree(self.root)
        checked = act.check(self.root, {"action": "return-spec", "key": "REF:FEAT-002"})
        self.assertTrue(checked["ok"], checked)
        self.assertTrue(
            any("TRANSITION REF:FEAT-002 return-spec" in line for line in checked["said"])
        )
        self.assertEqual(act._changed(before, tree(self.root)), [], "the preview writes nothing")
        done = act.do(
            self.root, {"action": "return-spec", "key": "REF:FEAT-002", "seen": checked["seen"]}
        )
        self.assertTrue(done["ok"], done)
        self.assertIn("status: draft", next(self.root.rglob("FEAT-002.feature.md")).read_text())
        self.assertIn("submit-review", self.enabled("REF:FEAT-002"))

    def test_8_the_next_session_hears_what_was_done(self):
        out = e2e.run("sw-start/scripts/start.py", "--brief", "--cwd", self.root).stdout
        self.assertIn("Done in the console since last session (REF): Answer REF:Q-001", out)
        again = e2e.run("sw-start/scripts/start.py", "--brief", "--cwd", self.root).stdout
        self.assertNotIn("Done in the console", again, "said once, then marked as seen")

    def test_6_guards(self):
        body = {"action": "q-withdraw", "key": "REF:Q-001", "fields": {"reason": "x"}}
        for bad, words in (
            ({**body, "action": "rm"}, "unknown action"),
            ({**body, "key": "REF:FEAT-001"}, "does not apply"),
            ({**body, "key": "REF:../x"}, "not an item id"),
            ({**body, "key": "NOPE:Q-001"}, "no project"),
            ({**body, "fields": {"reason": "a\x00b"}}, "control characters"),
            ({**body, "fields": {"reason": "x" * 3000}}, "longer than"),
        ):
            with self.assertRaisesRegex(act.Refused, words):
                act.check(self.root, bad)
        with self.assertRaisesRegex(act.Refused, "run the check first"):
            act.do(self.root, body)
        with self.assertRaisesRegex(act.Refused, "read-only"):
            act.check(self.root, body, edit=False)
        feature_doc = next(self.root.rglob("FEAT-002.feature.md"))
        seen = act.options(self.root, "REF:FEAT-002")["seen"]
        feature_doc.write_text(feature_doc.read_text() + "\nEdited meanwhile.\n")
        with self.assertRaisesRegex(act.Refused, "changed since you opened it"):
            act.do(
                self.root,
                {"action": "feature-accept", "key": "REF:FEAT-002", "fields": {}, "seen": seen},
            )
        run = live.progress_dir(self.root) / live.RUN_FILE
        live.write_json(run, {"round": "features"})
        try:
            with self.assertRaisesRegex(act.Refused, "parallel run is open"):
                act.check(self.root, body)
            self.assertIn("parallel run", self.enabled("REF:FEAT-002")["feature-accept"][1])
        finally:
            run.unlink()


class InstalledSkills(unittest.TestCase):
    """The scripts are found beside sw-view; a missing skill is named, `_shared` never is."""

    def layout(self, *skills):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name) / "skills"
        for name in ("sw-view", *skills):
            shutil.copytree(
                ROOT / "skills" / name,
                home / name,
                ignore=shutil.ignore_patterns("__pycache__"),
            )
        # The generated copies lag the source until bundle.py runs: use the source, as it will be.
        shutil.copytree(
            ROOT / "skills/_shared",
            home / "sw-view/_shared",
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        return home

    def run_in(self, home, code):
        import subprocess
        import sys

        scripts = home / "sw-view/_shared/scripts"
        full = (
            f"import sys; sys.path.insert(0, {str(scripts)!r}); "
            f"from kitlib import console_act as a; {code}"
        )
        out = subprocess.run(
            [sys.executable, "-c", full], capture_output=True, text=True, check=True
        )
        return out.stdout.strip()

    def test_sw_view_alone(self):
        home = self.layout()
        self.assertEqual(
            self.run_in(home, "print(a.skills_root())"),
            str(home.resolve()),
        )
        self.assertEqual(self.run_in(home, "print(a.locate(a.ACTIONS['feature-accept']))"), "None")
        self.assertIn(
            "install sw-craft next to sw-view",
            self.run_in(home, "print(a.install_hint(a.ACTIONS['q-answer']))"),
        )

    def test_sw_view_with_sw_craft(self):
        home = self.layout("sw-craft")
        self.assertTrue(
            self.run_in(home, "print(a.locate(a.ACTIONS['feature-accept']))").endswith(
                "sw-craft/scripts/review.py"
            )
        )
        self.assertTrue(
            self.run_in(home, "print(a.locate(a.ACTIONS['q-answer']))").endswith("record.py")
        )
        self.assertEqual(self.run_in(home, "print(a.locate(a.ACTIONS['task-status']))"), "None")
        self.assertIn(
            "install sw-forge next to sw-view",
            self.run_in(home, "print(a.install_hint(a.ACTIONS['task-status']))"),
        )

    def test_all_skills_and_source_tree(self):
        home = self.layout("sw-craft", "sw-forge", "sw-start")
        for name in ("feature-accept", "task-status", "submit-review", "tasks-confirm"):
            found = self.run_in(home, f"print(a.locate(a.ACTIONS[{name!r}]))")
            self.assertNotEqual(found, "None", name)
        self.assertEqual(act.skills_root(), ROOT / "skills")
        for action in act.ACTIONS.values():
            self.assertIsNotNone(act.locate(action), action.name)
            self.assertNotIn("_shared", act.install_hint(action))


class ServerApi(unittest.TestCase):
    """The page writes only with its session token, from its own origin, as JSON."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = base / ".specwright"
        shutil.copytree(ROOT / "workshop/fixtures/refund/after-spec", self.root)
        (base / "dist").mkdir()

    def serve(self, edit=True):
        server = view_server.make_server(
            self.root.parent / "dist",
            dataformat.data_dir(self.root, None),
            47700,
            root=self.root,
            edit=edit,
        )
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server.server_address[1]

    def call(self, port, method, path, body=None, **headers):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
        heads = {"Host": f"127.0.0.1:{port}", **headers}
        data = json.dumps(body).encode() if body is not None else None
        if data is not None:
            heads.setdefault("Content-Type", "application/json")
        conn.request(method, path, body=data, headers=heads)
        res = conn.getresponse()
        raw = res.read()
        conn.close()
        try:
            return res.status, json.loads(raw)
        except ValueError:
            return res.status, raw.decode()

    def test_a_write_needs_token_origin_and_json(self):
        port = self.serve()
        status, session = self.call(port, "GET", "/api/session")
        self.assertEqual((status, session["edit"]), (200, True))
        token = session["token"]
        body = {
            "action": "q-stage",
            "key": "REF:Q-001",
            "step": "check",
            "fields": {"to": "dev", "reason": "only a developer knows"},
        }
        self.assertEqual(self.call(port, "POST", "/api/act", body)[0], 403)
        self.assertEqual(
            self.call(port, "POST", "/api/act", body, **{"X-Specwright-Token": "nope"})[0], 403
        )
        evil = {"X-Specwright-Token": token, "Origin": "http://evil.test"}
        self.assertEqual(self.call(port, "POST", "/api/act", body, **evil)[0], 403)
        plain = {"X-Specwright-Token": token, "Content-Type": "text/plain"}
        self.assertEqual(self.call(port, "POST", "/api/act", body, **plain)[0], 415)
        good = {"X-Specwright-Token": token, "Origin": f"http://127.0.0.1:{port}"}
        status, checked = self.call(port, "POST", "/api/act", body, **good)
        self.assertEqual(status, 200, checked)
        self.assertTrue(checked["ok"], checked)
        status, done = self.call(
            port, "POST", "/api/act", {**body, "step": "do", "seen": checked["seen"]}, **good
        )
        self.assertTrue(done["ok"], done)
        self.assertIn("stage: dev", next(self.root.rglob("Q-001*.md")).read_text())
        status, refused = self.call(port, "POST", "/api/act", {**body, "action": "rm"}, **good)
        self.assertEqual(status, 409)
        self.assertIn("unknown action", refused["said"][0])
        self.assertEqual(self.call(port, "PUT", "/api/act", body, **good)[0], 405)

    def test_options_answer_with_the_reasons(self):
        port = self.serve()
        status, offered = self.call(port, "GET", "/api/options?key=REF:FEAT-001")
        self.assertEqual(status, 200)
        names = {a["action"]: a for a in offered["actions"]}
        self.assertTrue(names["feature-accept"]["enabled"])
        self.assertIn("no tasks yet", names["tasks-confirm"]["why"])

    def test_a_read_only_console_cannot_write(self):
        port = self.serve(edit=False)
        status, session = self.call(port, "GET", "/api/session")
        self.assertEqual(session, {"edit": False, "token": ""})
        body = {
            "action": "q-withdraw",
            "key": "REF:Q-001",
            "step": "check",
            "fields": {"reason": "x"},
        }
        self.assertEqual(self.call(port, "POST", "/api/act", body)[0], 403)
        _, offered = self.call(port, "GET", "/api/options?key=REF:Q-001")
        self.assertTrue(all("read-only" in a["why"] for a in offered["actions"]))


if __name__ == "__main__":
    unittest.main()


class PurposeFromConsole(unittest.TestCase):
    """The first stop on the rail: the person reads the Purpose card and agrees in the console."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        e2e.HERE = Path(tmp.name)
        self.root = root = e2e.HERE / "app" / ".specwright"
        root.mkdir(parents=True)
        e2e.run(
            "sw-start/scripts/workspace.py",
            "init",
            "--root",
            root,
            "--mode",
            "flat",
            "--scope",
            "REF",
            "--name",
            "Pilot",
        )
        e2e.brief(root, "pilot")
        live.sync(root, create=True)

    def test_the_person_agrees_the_brief_they_read(self):
        from kitlib import purpose

        offered = act.options(self.root, "REF:IDEA-pilot")
        self.assertEqual(offered["kind"], "idea")
        self.assertTrue(offered["idea"]["card"][0].startswith("Busy office workers"))
        (agree,) = offered["actions"]
        self.assertEqual((agree["action"], agree["enabled"]), ("purpose-agree", True))
        ideas = json.loads((self.root / ".metadata/generated/data/features.json").read_text())
        self.assertEqual(ideas["ideas"][0]["agreement"], "none")
        body = {"action": "purpose-agree", "key": "REF:IDEA-pilot"}
        stale = act.check(self.root, {**body, "fields": {"hash": "000000000000"}})
        self.assertFalse(stale["ok"])
        fields = {"hash": offered["idea"]["hash"]}
        checked = act.check(self.root, {**body, "fields": fields})
        self.assertTrue(checked["ok"], checked["said"])
        done = act.do(self.root, {**body, "fields": fields, "seen": checked["seen"]})
        self.assertTrue(done["ok"], done["said"])
        self.assertEqual(purpose.status(self.root, "IDEA-pilot"), "fresh")
        self.assertEqual(purpose.confirmed_by(self.root, "IDEA-pilot"), "human")
        self.assertFalse(act.options(self.root, "REF:IDEA-pilot")["actions"][0]["enabled"])
        data = self.root / ".metadata/generated/data"
        self.assertEqual(
            json.loads((data / "features.json").read_text())["ideas"][0]["agreement"], "fresh"
        )
        rows = json.loads((data / "activity.json").read_text())["rows"]
        self.assertEqual(
            (rows[0]["who"], rows[0]["verb"], rows[0]["item"]),
            ("you", "agreed the purpose of", "REF:IDEA-pilot"),
        )
