import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from kitlib import dataformat, gitignore, graph, graph_query, schema, workspace
from tests.support import put

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "skills/_shared/scripts/data.py"
FIXTURE = ROOT / "workshop/fixtures/refund/after-spec"
OWNER_OF = {name: kind.owner for name, kind in dataformat.KINDS.items()}


def git(path, *args):
    return subprocess.run(
        ["git", "-C", str(path), *args], capture_output=True, text=True, check=True
    ).stdout


class DataTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / ".specwright"
        shutil.copytree(FIXTURE, self.root)
        graph.build(self.root, "REF")

    def export_all(self):
        for kind, owner in OWNER_OF.items():
            dataformat.write_kind(self.root, kind, owner, "REF")

    def cli(self, *args):
        done = subprocess.run(
            [sys.executable, str(DATA), *args, "--cwd", str(self.root)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        return done.returncode, done.stdout, done.stderr

    def test_every_kind_is_written_valid_and_indexed(self):
        self.export_all()
        folder = self.root / ".metadata/generated/data"
        index = json.loads((folder / "index.json").read_text())
        self.assertEqual(sorted(index["files"]), sorted(k.file for k in dataformat.KINDS.values()))
        for kind in dataformat.KINDS:
            doc = json.loads((folder / f"{kind}.json").read_text())
            self.assertEqual(dataformat.validate(doc, kind), [], kind)
        self.assertEqual(dataformat.check(self.root, "REF"), [])

    def test_rows_carry_qualified_keys_and_null_placeholders(self):
        self.export_all()
        folder = self.root / ".metadata/generated/data"
        features = json.loads((folder / "features.json").read_text())["rows"]
        self.assertEqual([r["id"] for r in features], ["REF:FEAT-001", "REF:FEAT-002"])
        first = features[0]
        self.assertIsNone(first["tracker"])
        self.assertEqual((first["acCount"], first["state"]), (2, "in-review"))
        self.assertEqual(
            [row["illustration"] for row in features],
            ["needs illustration", "no illustration"],
        )
        self.assertEqual(first["openQuestions"], ["REF:Q-001"])
        nodes = json.loads((folder / "graph.json").read_text())["nodes"]
        self.assertTrue(all(n["key"].startswith("REF:") for n in nodes))

    def test_output_is_byte_deterministic(self):
        self.export_all()
        folder = self.root / ".metadata/generated/data"
        first = {p.name: p.read_bytes() for p in folder.glob("*.json")}
        self.export_all()
        self.assertEqual(first, {p.name: p.read_bytes() for p in folder.glob("*.json")})

    def test_a_data_file_of_an_older_version_is_deleted(self):
        self.export_all()
        old = put(self.root / ".metadata/generated/data/proofs.json", "{}")
        self.export_all()
        self.assertFalse(old.exists())
        self.assertNotIn("proofs.json", (old.parent / "index.json").read_text())

    def test_a_project_with_manual_test_cases_keeps_working(self):
        """Files, setting and log lines of the sw-proof skill that earlier versions had."""

        def run(script, *args):
            done = subprocess.run(
                [sys.executable, str(DATA.with_name(script)), *args],
                capture_output=True,
                text=True,
                timeout=30,
                cwd=self.root,
            )
            return done.returncode, done.stdout.count("\n"), done.stderr

        checks = (
            ("sw_lint.py", "--root", str(self.root), "--gate", "draft"),
            ("status.py", "--cwd", str(self.root)),
            ("history.py", "show", "FEAT-001", "--cwd", str(self.root)),
        )
        clean = [run(*c) for c in checks]
        with (self.root / "project.yaml").open("a") as manifest:
            manifest.write("proof:\n  format: csv\n")
        tests = self.root / "work/general/FEAT-001/tests"
        line = '{"at": "2026-12-01T00:00:00Z", "action": "created", "after": "%s"}\n' % ("0" * 12)
        kept = {
            put(tests / "FEAT-001.proof.json", '{"cases": []}\n'): '{"cases": []}\n',
            put(tests / "FEAT-001.proof.csv", "id,title\n"): "id,title\n",
            put(tests / "FEAT-001.proof.history.jsonl", line): line,
        }
        graph.build(self.root, "REF")
        self.assertEqual([run(*c) for c in checks], clean)
        self.export_all()
        self.assertEqual(dataformat.check(self.root, "REF"), [])
        self.assertEqual({path: path.read_text() for path in kept}, kept)

    def test_a_skill_cannot_write_another_skills_kind(self):
        with self.assertRaises(dataformat.DataError):
            dataformat.write_kind(self.root, "tasks", "sw-craft", "REF")
        code, _, err = self.cli("export", "tasks", "--as", "sw-craft")
        self.assertEqual(code, 2)
        self.assertIn("owned by sw-forge", err)

    def test_export_all_writes_only_what_the_skill_may_write(self):
        code, out, _ = self.cli("export", "all", "--as", "sw-forge")
        self.assertEqual(code, 0, out)
        names = {p.name for p in (self.root / ".metadata/generated/data").glob("*.json")}
        self.assertEqual(names, {"index.json", "graph.json", "tasks.json", "rtm.json"})

    def test_every_relation_the_graph_emits_is_in_the_schema(self):
        """A relation outside schema.RELATIONS makes graph.json fail validation and go stale."""
        source = Path(graph.__file__).read_text()
        emitted = set(graph.FM_RELATIONS.values()) | set(
            re.findall(r'Edge\([^,()]+,\s*"(\w+)"', source)
        )
        self.assertIn("uses_asset", emitted)
        self.assertEqual(emitted - set(schema.RELATIONS), set())

    def test_validation_rejects_bad_rows(self):
        self.export_all()
        doc = json.loads((self.root / ".metadata/generated/data/graph.json").read_text())
        doc["edges"][0]["rel"] = "invented"
        doc["nodes"][0]["extra"] = 1
        doc["nodes"][1]["title"] = None
        errors = "\n".join(dataformat.validate(doc, "graph"))
        self.assertIn("edges[0].rel", errors)
        self.assertIn("nodes[0].extra: unknown field", errors)
        self.assertIn("nodes[1].title: must not be null", errors)

    def test_check_names_the_owner_of_a_missing_or_stale_file(self):
        self.export_all()
        (self.root / ".metadata/generated/data/tasks.json").unlink()
        put(
            self.root / "work/general/FEAT-002/FEAT-002.feature.md",
            (self.root / "work/general/FEAT-002/FEAT-002.feature.md").read_text() + "\nmore\n",
        )
        found = {f["kind"]: f for f in dataformat.check(self.root, "REF")}
        self.assertEqual(found["tasks"]["status"], "missing")
        self.assertEqual(found["tasks"]["owner"], "sw-forge")
        self.assertEqual(found["records"]["status"], "stale")
        code, out, _ = self.cli("check")
        self.assertEqual(code, 4)
        self.assertIn("sw-forge owns it", out)

    def test_graph_export_refuses_a_stale_graph(self):
        put(
            self.root / "work/general/FEAT-002/FEAT-002.feature.md",
            (self.root / "work/general/FEAT-002/FEAT-002.feature.md").read_text() + "\nmore\n",
        )
        with self.assertRaises(dataformat.DataError) as caught:
            dataformat.write_kind(self.root, "graph", "sw-start", "REF")
        self.assertIn("graph.py build", str(caught.exception))

    def test_graph_build_script_refreshes_graph_json(self):
        script = ROOT / "skills/_shared/scripts/graph.py"
        done = subprocess.run(
            [sys.executable, str(script), "build", "--cwd", str(self.root)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue((self.root / ".metadata/generated/data/graph.json").is_file())

    def test_no_body_text_leaves_the_project(self):
        feature_doc = self.root / "work/general/FEAT-001/FEAT-001.feature.md"
        feature_doc.write_text(feature_doc.read_text() + "\nPlain secret sentence for the body.\n")
        graph.build(self.root, "REF")
        self.export_all()
        blob = "".join(
            p.read_text() for p in (self.root / ".metadata/generated/data").glob("*.json")
        )
        self.assertNotIn("Plain secret sentence", blob)


class ConsoleFolderTests(unittest.TestCase):
    """The console folder sits beside the spec folders in both layouts and is never evidence."""

    def check(self, base, root, scope):
        before = graph.check(root, scope)
        (base / "console").mkdir()
        (base / "console/index.html").write_text("<p>FEAT-009</p>")
        (base / "console/notes.md").write_text("---\nid: FEAT-009\n---\nnot evidence\n")
        graph.build(root, scope)
        self.assertEqual(graph.check(root, scope), before)
        self.assertEqual(workspace.stray_folders(base), [])
        self.assertIsNone(graph_query.Store(root, scope).node(f"{scope}:FEAT-009"))

    def test_embedded_layout(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name) / ".specwright"
        shutil.copytree(FIXTURE, root)
        scope = "REF"
        graph.build(root, scope)
        self.assertEqual(workspace.layout_of(root), "embedded")
        self.check(root, root, scope)


class GitHygieneTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        git(self.repo, "init", "-q")
        self.root = self.repo / ".specwright"
        shutil.copytree(FIXTURE, self.root)
        graph.build(self.root, "REF")
        for kind, owner in OWNER_OF.items():
            dataformat.write_kind(self.root, kind, owner, "REF")

    def test_generated_folders_stay_out_of_git(self):
        git(self.repo, "add", "-A")
        staged = git(self.repo, "diff", "--cached", "--name-only")
        # Generated output never reaches git; the truth beside it does.
        self.assertNotIn(".metadata/generated/", staged)
        self.assertIn(".specwright/.metadata/id-registry.md", staged)
        self.assertEqual(
            git(self.repo, "status", "--porcelain", ".specwright/.metadata/generated/data"), ""
        )

    def test_the_repository_gitignore_is_not_touched(self):
        self.assertFalse((self.repo / ".gitignore").exists())
        self.assertEqual((self.root / ".metadata/generated/data/.gitignore").read_text(), "*\n")

    def test_an_existing_folder_keeps_its_own_gitignore(self):
        (self.root / ".metadata/generated/data/.gitignore").unlink()
        dataformat.write_kind(self.root, "tasks", "sw-forge", "REF")
        self.assertFalse((self.root / ".metadata/generated/data/.gitignore").exists())

    def test_check_warns_and_never_runs_git_changes(self):
        (self.root / ".metadata/generated/data/.gitignore").unlink()
        git(self.repo, "add", "-f", ".specwright/.metadata/generated/data")
        findings = gitignore.git_findings(self.root / ".metadata/generated/data", ["index.json"])
        self.assertTrue(any("git rm -r --cached" in f for f in findings))
        self.assertIn(".specwright/.metadata/generated/data/index.json", git(self.repo, "ls-files"))


if __name__ == "__main__":
    unittest.main()


class ConsoleFieldsTests(unittest.TestCase):
    """The fields the console's decision and trace screens read."""

    setUp = DataTests.setUp
    export_all = DataTests.export_all

    def rows(self, kind):
        self.export_all()
        folder = self.root / ".metadata/generated/data"
        return json.loads((folder / f"{kind}.json").read_text())

    def test_a_question_says_whether_it_blocks_but_keeps_its_options_home(self):
        question = next(self.root.rglob("Q-001.md"))
        question.write_text(
            question.read_text().replace(
                "updated: 2026-11-10\n", "updated: 2026-11-10\ncreated: 2026-11-01\n"
            )
        )
        graph.build(self.root, "REF")
        rows = self.rows("records")["rows"]
        row = next(r for r in rows if r["id"] == "REF:Q-001")
        self.assertEqual(
            (row["blocking"], row["stage"], row["created"]), (True, "spec", "2026-11-01")
        )
        self.assertNotIn("options", row)  # body text: the console server serves it on demand
        other = next(r for r in rows if r["kind"] != "q")
        self.assertEqual((other["blocking"], other["stage"]), (False, None))

    def test_scopes_list_every_group_in_work_order(self):
        doc = self.rows("scopes")
        self.assertEqual(doc["rows"][0]["codeRoots"], [])
        names = [(g["order"], g["name"]) for g in doc["groups"]]
        self.assertEqual(names, sorted(names))
        self.assertEqual(sum(g["current"] for g in doc["groups"]), 1)
        self.assertEqual(
            doc["rows"][0]["currentGroup"], next(g["name"] for g in doc["groups"] if g["current"])
        )

    def test_features_say_how_far_their_plans_are(self):
        for row in self.rows("features")["rows"]:
            self.assertIn(row["planStatus"], (None, "draft", "ready", "in-progress", "done"))
            self.assertIs(row["hasContract"], False)


class SuggestionTests(unittest.TestCase):
    def test_a_default_that_names_an_option_is_written_with_its_letter(self):
        from kitlib import questions

        options = ["14 days from delivery", "30 days from delivery"]
        line = questions.suggestion_line("30 days from delivery", "the shop terms say so", options)
        self.assertEqual(
            line,
            "Suggested answer (not applied): B) 30 days from delivery. Why: the shop terms say so.",
        )
        self.assertEqual(
            questions.suggestion_line("A", "", options),
            "Suggested answer (not applied): A) 14 days from delivery.",
        )
        self.assertEqual(questions.suggestion_line("", "why", options), "")
        body = "## Options\n\n- A) 14 days\n- B) 30 days\n\n" + line + "\n"
        self.assertEqual(
            questions.question_choices(body),
            {
                "options": ["A) 14 days", "B) 30 days"],
                "suggested": "B",
                "why": "the shop terms say so",
            },
        )

    def test_free_words_stay_a_suggestion_without_a_letter(self):
        from kitlib import questions

        body = "## Options\n\n- Not yet listed.\n\nSuggested answer (not applied): ask finance.\n"
        self.assertEqual(
            questions.question_choices(body),
            {"options": [], "suggested": "ask finance", "why": None},
        )


class ActivityTests(unittest.TestCase):
    """A script that changes spec files leaves one note; the console's activity list shows it."""

    setUp = DataTests.setUp
    export_all = DataTests.export_all

    def record(self, *args, env=None):
        import os

        return subprocess.run(
            [sys.executable, str(ROOT / "skills/_shared/scripts/record.py"), *args],
            capture_output=True,
            text=True,
            timeout=60,
            env={**os.environ, **(env or {})},
        )

    def test_a_write_is_noted_once_the_console_shows_the_project(self):
        self.record(
            "q",
            "new",
            "--title",
            "Before any data",
            "--affects",
            "FEAT-001",
            "--cwd",
            str(self.root),
            env={"SPECWRIGHT_AGENT": "Codex"},
        )
        self.assertFalse((self.root / ".metadata/activity.log").exists())  # nothing shown yet
        self.export_all()
        done = self.record(
            "q",
            "new",
            "--title",
            "Is shipping refunded",
            "--affects",
            "FEAT-001",
            "--status",
            "open",
            "--cwd",
            str(self.root),
            env={"SPECWRIGHT_AGENT": "Codex"},
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        notes = [
            json.loads(x) for x in (self.root / ".metadata/activity.log").read_text().splitlines()
        ]
        self.assertEqual(
            [(n["who"], n["skill"], n["verb"], n["item"], n["mark"]) for n in notes],
            [("codex", "sw-craft", "asked", "REF:FEAT-001", "change")],
        )
        # Shared through git: two people's logs merge by keeping both sides' lines.
        self.assertIn(
            "activity.log merge=union", (self.root / ".metadata/.gitattributes").read_text()
        )
        rows = json.loads((self.root / ".metadata/generated/data/activity.json").read_text())[
            "rows"
        ]
        self.assertEqual((rows[0]["who"], rows[0]["verb"]), ("codex", "asked"))
        self.assertNotIn("shipping", json.dumps(rows))  # no field value leaves the project

    def test_the_console_runs_are_the_person_and_a_read_leaves_no_note(self):
        self.export_all()
        self.record(
            "q",
            "new",
            "--title",
            "Is shipping refunded",
            "--affects",
            "FEAT-001",
            "--cwd",
            str(self.root),
            env={"SPECWRIGHT_ACTOR": "you"},
        )
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "skills/_shared/scripts/status.py"),
                "--cwd",
                str(self.root),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        notes = (self.root / ".metadata/activity.log").read_text().splitlines()
        self.assertEqual(len(notes), 1)
        self.assertEqual(json.loads(notes[0])["who"], "you")

    def agents(self, *args, name="codex"):
        import os

        env = {k: v for k, v in os.environ.items() if k not in ("SPECWRIGHT_ACTOR",)}
        return subprocess.run(
            [sys.executable, str(ROOT / "skills/_shared/scripts/agents.py"), *args],
            capture_output=True,
            text=True,
            timeout=60,
            env={**env, "SPECWRIGHT_AGENT": name},
        )

    def test_agents_report_what_they_work_on_and_others_see_it(self):
        self.export_all()
        done = self.agents(
            "working", "FEAT-001", "--skill", "sw-craft", "--doing", "writing the feature",
            "--cwd", str(self.root),
        )  # fmt: skip
        self.assertEqual(done.returncode, 0, done.stderr)
        mine = self.agents("now", "--cwd", str(self.root))
        self.assertIn("No other agent", mine.stdout)  # an agent never sees itself
        seen = self.agents("now", "--cwd", str(self.root), name="claude-code")
        self.assertIn("codex is working on REF:FEAT-001 (writing the feature)", seen.stdout)
        self.assertIn("Leave it alone unless the person says", seen.stdout)
        data = json.loads((self.root / ".metadata/generated/data/activity.json").read_text())
        self.assertEqual(
            [(a["who"], a["item"], a["doing"]) for a in data["agents"]],
            [("codex", "REF:FEAT-001", "writing the feature")],
        )  # the console shows it without any spec change
        self.agents("done", "FEAT-001", "--skill", "sw-craft", "--cwd", str(self.root))
        seen = self.agents("now", "--cwd", str(self.root), name="claude-code")
        self.assertIn("No other agent", seen.stdout)  # finished: no longer working
        data = json.loads((self.root / ".metadata/generated/data/activity.json").read_text())
        self.assertEqual(data["agents"], [])
        self.assertEqual(data["rows"][0]["mark"], "done")

    def test_credits_say_who_worked_on_each_step(self):
        from kitlib import activity, data_export

        base = self.root
        for at, who, verb, item in (
            ("2026-12-06T09:00:00Z", "claude-code", "wrote the feature of", "REF:FEAT-001"),
            ("2026-12-06T09:30:00Z", "you", "accepted the feature of", "REF:FEAT-001"),
            ("2026-12-06T10:00:00Z", "codex", "planned", "REF:TASK-001-1"),
            ("2026-12-06T10:05:00Z", "codex", "planned", "REF:TASK-001-1"),
        ):
            step = "plan" if verb == "planned" else "feature"
            activity.note(base, {"at": at, "who": who, "verb": verb, "item": item, "step": step})
        activity.note(
            base, {"at": "2026-12-06T10:06:00Z", "who": "x", "verb": "y", "step": "bogus"}
        )
        data = data_export.export_activity(base, ["REF"])
        self.assertEqual(
            [(c["item"], c["step"], c["who"], c["at"][11:16]) for c in data["credits"]],
            [
                ("REF:FEAT-001", "feature", "claude-code", "09:00"),
                ("REF:FEAT-001", "feature", "you", "09:30"),
                ("REF:TASK-001-1", "plan", "codex", "10:05"),
            ],
        )  # one line per item, step, person and verb; the newest time; an unknown step is dropped
        self.assertEqual(data["rows"][0]["mark"], "change")  # an old note without a mark


class AgentNoteTests(unittest.TestCase):
    """Who an agent is, when it went quiet, and who worked on each item: report only."""

    def setUp(self):
        import os
        import tempfile

        from kitlib import activity

        self.activity = activity
        self.base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.base, True)
        self.env = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(self.env)))
        for var in ("SPECWRIGHT_ACTOR", "SPECWRIGHT_AGENT", *(v for v, _ in activity.HOSTS)):
            os.environ.pop(var, None)

    def test_an_agent_names_itself_or_is_recognised_by_its_host(self):
        import os

        self.assertEqual(self.activity.who(), "agent")
        os.environ["CLAUDECODE"] = "1"
        self.assertEqual(self.activity.who(), "claude-code")
        os.environ["SPECWRIGHT_AGENT"] = "  My Agent!  "
        self.assertEqual(self.activity.who(), "my-agent")
        self.assertEqual(self.activity.who(None, ["agree", "--by", "human"]), "you")
        os.environ["SPECWRIGHT_ACTOR"] = "you"
        self.assertEqual(self.activity.who(), "you")

    def test_the_skill_and_step_come_from_the_script(self):
        script = Path("/kit/sw-forge/scripts/forge.py")
        self.assertEqual(self.activity.skill(script, ["plan", "FEAT-001"]), "sw-forge")
        self.assertEqual(self.activity.step(script, ["plan", "FEAT-001"]), "plan")
        self.assertEqual(
            self.activity.skill(Path("/x/record.py"), ["q", "--as", "sw-ship"]), "sw-ship"
        )
        self.assertEqual(self.activity.step(Path("/x/tasks.py"), ["--mark-ready"]), "plan")
        self.assertIsNone(self.activity.step(Path("/x/record.py"), ["q", "new"]))

    def test_working_quiet_and_finished(self):
        from datetime import datetime, timedelta, timezone

        now = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
        at = lambda minutes: (now - timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731

        def n(minutes, who, verb, item, mark="change", doing=None):
            return {"at": at(minutes), "who": who, "verb": verb, "item": item, "mark": mark,
                    "doing": doing}  # fmt: skip

        notes = [
            n(5, "codex", "planned", "R:TASK-001-1"),
            n(30, "codex", "is working on", "R:FEAT-001", "working", "planning"),
            n(200, "gemini-cli", "planned", "R:FEAT-002"),
            n(300, "claude-code", "finished", "R:FEAT-003", "done"),
            n(400, "claude-code", "is working on", "R:FEAT-003", "working"),
            n(10, "you", "answered", "R:Q-001"),
            n(60 * 72, "old", "planned", "R:FEAT-004"),
        ]
        notes.sort(key=lambda n: n["at"], reverse=True)
        rows = self.activity.agents(notes, now)
        self.assertEqual(
            [(r["who"], r["item"], r["doing"], r["active"]) for r in rows],
            [("codex", "R:FEAT-001", "planning", True), ("gemini-cli", "R:FEAT-002", None, False)],
        )  # the person, a finished agent and one quiet for days are left out
        self.assertEqual(rows[0]["lastItem"], "R:TASK-001-1")
        text = self.activity.describe(rows, "codex", now)
        self.assertEqual(len(text), 1)
        self.assertIn("gemini-cli went quiet on R:FEAT-002 3 h ago", text[0])
        self.assertIn("Ask the person before you carry it on", text[0])

    def test_finish_names_work_that_never_noted_its_start(self):
        import importlib.util

        script = ROOT / "skills/_shared/scripts/finish.py"
        spec = importlib.util.spec_from_file_location("finish_status_first", script)
        finish = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(finish)
        self.assertEqual(finish._not_started(self.base, "R", ["FEAT-001"]), ["FEAT-001"])
        self.activity.mark(self.base, "R", "working", ["FEAT-001"], "sw-craft", "writing")
        self.assertEqual(
            finish._not_started(self.base, "R", ["FEAT-001", "FEAT-002"]), ["FEAT-002"]
        )
        self.activity.mark(self.base, "R", "done", ["FEAT-001"], "sw-craft", "written")
        self.assertEqual(finish._not_started(self.base, "R", ["FEAT-001"]), ["FEAT-001"])

    def test_marks_are_shared(self):
        self.activity.mark(self.base, "R", "working", ["FEAT-001"], "sw-forge", "planning")
        notes = self.activity.read(self.base)
        self.assertEqual([n["verb"] for n in notes], ["is working on"])
        self.assertEqual(notes[0]["item"], "R:FEAT-001")
        with self.assertRaises(ValueError):
            self.activity.mark(self.base, "R", "claimed", [])
