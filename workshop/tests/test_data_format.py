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
        self.root = Path(temp.name) / "docs"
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
            self.root / "work/general/FEAT-002/FEAT-002.story.md",
            (self.root / "work/general/FEAT-002/FEAT-002.story.md").read_text() + "\nmore\n",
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
            self.root / "work/general/FEAT-002/FEAT-002.story.md",
            (self.root / "work/general/FEAT-002/FEAT-002.story.md").read_text() + "\nmore\n",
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
        story = self.root / "work/general/FEAT-001/FEAT-001.story.md"
        story.write_text(story.read_text() + "\nPlain secret sentence for the body.\n")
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

    def test_docs_layout(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name) / "docs"
        shutil.copytree(FIXTURE, root)
        graph.build(root, "REF")
        self.check(root, root, "REF")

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
        self.root = self.repo / "docs"
        shutil.copytree(FIXTURE, self.root)
        graph.build(self.root, "REF")
        for kind, owner in OWNER_OF.items():
            dataformat.write_kind(self.root, kind, owner, "REF")

    def test_generated_folders_stay_out_of_git(self):
        git(self.repo, "add", "-A")
        staged = git(self.repo, "diff", "--cached", "--name-only")
        # Generated output never reaches git; the truth beside it does.
        self.assertNotIn(".metadata/generated/", staged)
        self.assertIn("docs/.metadata/id-registry.md", staged)
        self.assertEqual(
            git(self.repo, "status", "--porcelain", "docs/.metadata/generated/data"), ""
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
        git(self.repo, "add", "-f", "docs/.metadata/generated/data")
        findings = gitignore.git_findings(self.root / ".metadata/generated/data", ["index.json"])
        self.assertTrue(any("git rm -r --cached" in f for f in findings))
        self.assertIn("docs/.metadata/generated/data/index.json", git(self.repo, "ls-files"))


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
        )
        self.assertFalse((self.root / ".metadata/run/activity.log").exists())  # nothing shown yet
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
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        notes = [
            json.loads(x)
            for x in (self.root / ".metadata/run/activity.log").read_text().splitlines()
        ]
        self.assertEqual(
            [(n["who"], n["verb"], n["item"]) for n in notes],
            [("sw-craft", "asked", "REF:FEAT-001")],
        )
        rows = json.loads((self.root / ".metadata/generated/data/activity.json").read_text())[
            "rows"
        ]
        self.assertEqual((rows[0]["who"], rows[0]["verb"]), ("sw-craft", "asked"))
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
        notes = (self.root / ".metadata/run/activity.log").read_text().splitlines()
        self.assertEqual(len(notes), 1)
        self.assertEqual(json.loads(notes[0])["who"], "you")
