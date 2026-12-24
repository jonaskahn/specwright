"""The file structure is settled from facts, or asked before anything is written."""

import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import filetree, recordops, stack, workspace
from tests.support import put

CLI = Path(__file__).resolve().parents[2] / "skills/_shared/scripts/foundation.py"
API = "[project]\nrequires-python = '>=3.13'\ndependencies = ['fastapi']\n"
WEB = '{"dependencies": {"react": "19.0.0", "typescript": "5.9.3"}}\n'
KIT = '{"dependencies": {"react": "19.0.0"}}\n'


class Look(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)

    def look(self, tooling=None, layers=None):
        self.profile = {"layers": layers or stack.detect(self.repo)}
        return filetree.look(self.repo, self.profile, tooling)

    def test_one_app_at_the_root_is_one_project(self):
        put(self.repo / "package.json", WEB)
        found = self.look()
        self.assertEqual((found["shape"], found["open"]), ("single", False))

    def test_apps_in_their_own_folders_are_several_projects(self):
        put(self.repo / "backend/pyproject.toml", API)
        put(self.repo / "frontend/package.json", WEB)
        found = self.look()
        self.assertEqual((found["shape"], found["open"]), ("split", False))
        self.assertEqual(found["folders"], {"backend": "backend", "frontend": "frontend"})

    def test_two_parts_of_one_app_at_the_root_stay_one_project(self):
        put(self.repo / "pyproject.toml", API)
        put(self.repo / "package.json", WEB)
        found = self.look()
        self.assertEqual((found["shape"], found["open"]), ("single", False))

    def test_a_stack_without_folders_asks_and_shows_the_files(self):
        layers = {"backend": {"language": "python"}, "frontend": {"language": "typescript"}}
        found = self.look(layers=layers)
        self.assertTrue(found["open"])
        asked = filetree.questions(self.profile, found, design=True)
        self.assertEqual([q["key"] for q in asked], ["shape"])
        split, single = asked[0]["trees"]
        self.assertIn("backend/AGENTS.md    complete rules, docs/conventions/\n", split)
        self.assertIn("frontend/AGENTS.md   complete rules, docs/conventions/, DESIGN.md", split)
        self.assertNotIn("index", single)
        self.assertEqual(asked[0]["save"], ["set --shape split", "set --shape single"])

    def test_a_folder_the_stack_does_not_name_is_asked_about(self):
        put(self.repo / "backend/pyproject.toml", API)
        put(self.repo / "frontend/package.json", WEB)
        put(self.repo / "admin/package.json", WEB)
        put(self.repo / "packages/ui/package.json", KIT)
        layers = {
            "backend": {"language": "python", "evidence": ["backend/pyproject.toml:1"]},
            "frontend": {"language": "typescript", "evidence": ["frontend/package.json:1"]},
        }
        found = self.look(layers=layers)
        self.assertEqual(found["unnamed"], ["admin", "packages/ui"])
        asked = filetree.questions(self.profile, found)
        self.assertEqual([q["key"] for q in asked], ["parts"])
        self.assertIn("`packages/ui/` holds shared code", asked[0]["why"])

    def test_an_agents_file_in_a_place_the_structure_would_not_use_is_asked_about(self):
        put(self.repo / "backend/pyproject.toml", API)
        put(self.repo / "backend/AGENTS.md", "# Rules\n")
        found = self.look()
        self.assertEqual(found["stray"], ["backend"])
        self.assertTrue(filetree.questions(self.profile, found))

    def test_an_answer_holds_until_a_new_folder_appears(self):
        put(self.repo / "backend/pyproject.toml", API)
        put(self.repo / "tools/seed/package.json", KIT)
        layers = {"backend": {"language": "python"}, "frontend": {"language": "typescript"}}
        answer = {"shape": "single", "tree": {"seen": ["backend"]}}
        self.assertFalse(self.look(answer, layers)["open"])
        self.assertEqual(self.look(answer, layers)["shape"], "single")
        put(self.repo / "mobile/pubspec.yaml", "name: shop\n")
        again = self.look(answer, layers)
        self.assertTrue(again["open"])


class NothingIsWrittenWhileItIsOpen(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("foundation_cli_filetree", CLI)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "shop"
        put(self.repo / "package.json", WEB)
        put(self.repo / "packages/ui/package.json", KIT)
        self.root = self.repo / ".specwright"
        workspace.init(self.root, "flat", "REF", "Shop")
        data = stack.empty()
        found = stack.detect(self.repo)
        data["layers"] = {"frontend": found["frontend"]}
        data["layers"]["frontend"]["evidence"] = ["package.json:1"]
        stack.save(stack.path_for(self.root, "REF"), data)
        ctx = recordops.Ctx(self.root, "REF", "sw-craft", today="2026-12-24")
        who = recordops.decision_fields(ctx, "", "", "", "session", "")
        plan = recordops.accept_split(ctx, [], [], "", who, foundation=True)
        recordops.execute(ctx, plan, "accept-split", ", ".join(plan.made))

    def cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = self.module.main([*argv, "--cwd", str(self.root), "--scope", "REF"])
        text = out.getvalue().strip()
        return code, (json.loads(text) if text.startswith("{") else text), err.getvalue()

    def files(self):
        folder = workspace.scope_dir(self.root, "REF") / "work/foundation/FEAT-000/foundation"
        return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("AGENTS.md"))

    def test_the_draft_waits_for_the_answer(self):
        self.cli("set", "--design", "none")
        code, _, err = self.cli("draft", "--feat", "FEAT-000")
        self.assertEqual(code, 2)
        self.assertIn("the file structure is not clear", err)
        self.assertEqual(self.files(), [])
        keys = [q["key"] for q in self.cli("questions")[1]["questions"]]
        self.assertEqual(keys[0], "parts")
        self.cli("set", "--part", "packages/ui=part")
        self.assertEqual(self.cli("draft", "--feat", "FEAT-000")[0], 0)
        self.assertEqual(self.files(), ["AGENTS.md"])
        keys = [q["key"] for q in self.cli("questions")[1]["questions"]]
        self.assertNotIn("parts", keys)

    def test_a_folder_can_become_a_project_of_its_own(self):
        self.assertEqual(self.cli("set", "--design", "none", "--part", "packages/ui=own")[0], 0)
        code, _, err = self.cli("draft", "--feat", "FEAT-000")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.files(), ["AGENTS.md", "packages/ui/AGENTS.md"])

    def test_the_notes_stay_in_the_kit_and_survive_a_second_draft(self):
        self.cli("set", "--design", "none", "--part", "packages/ui=part")
        self.cli("set", "--fact", "cost=an order is paid twice")
        self.assertEqual(self.cli("set", "--fact", "mood=good")[0], 2)
        code, out, _ = self.cli("draft", "--feat", "FEAT-000")
        notes = workspace.scope_dir(self.root, "REF") / next(
            f for f in out["files"] if f.endswith("notes.md")
        )
        self.assertIn("an order is paid twice", notes.read_text())
        notes.write_text(notes.read_text().replace("UNKNOWN", "not known"))
        self.cli("draft", "--feat", "FEAT-000")
        self.assertNotIn("UNKNOWN", notes.read_text())
        code, out, _ = self.cli("repo-check", "--feat", "FEAT-000", "--dir", str(self.repo))
        self.assertEqual(out["dir"], str(self.repo.resolve()))
        self.assertFalse([f for f in out["findings"] if "has no answer" in f])

    def test_both_audiences_get_the_same_files_and_the_same_questions(self):
        seen = {}
        for name in ("fusion", "agents"):
            workspace.set_governance(self.root, "REF", "audience", name)
            asked = self.cli("questions")[1]["questions"]
            self.assertEqual("why" in asked[0], name == "fusion")
            self.cli("set", "--design", "none", "--part", "packages/ui=part")
            code, out, err = self.cli("draft", "--feat", "FEAT-000")
            self.assertEqual(code, 0, err)
            base = workspace.scope_dir(self.root, "REF")
            files = {f: (base / f).read_bytes() for f in out["files"]}
            checked = self.cli("repo-check", "--feat", "FEAT-000")[1]
            self.assertEqual(checked["show_rules"], name == "fusion")
            self.assertEqual(checked["rules"], {})
            path = stack.path_for(self.root, "REF")
            data = stack.load(path)
            data.pop("tooling")
            stack.save(path, data)
            seen[name] = ([q["key"] for q in asked], files)
        self.assertEqual(seen["fusion"], seen["agents"])

    def test_a_structure_nobody_chose_is_named_and_kept(self):
        self.cli("set", "--design", "none", "--part", "packages/ui=part")
        (asked,) = self.cli("questions")[1]["structure"]["ask"]
        self.assertEqual(asked["save"], ["set --structure features", "set --structure flat"])
        out = self.cli("draft", "--feat", "FEAT-000")[1]
        self.assertIn("one folder for each feature", out["assumed"][0])
        base = workspace.scope_dir(self.root, "REF")
        self.assertTrue([f for f in out["files"] if f.endswith("docs/architecture.md")])
        self.assertEqual(self.cli("questions")[1]["structure"]["ask"], [])
        self.assertNotIn("assumed", self.cli("draft", "--feat", "FEAT-000")[1])
        self.cli("set", "--structure", "flat", "--import-check", "yes")
        rules = base / next(f for f in out["files"] if f.endswith("AGENTS.md"))
        self.cli("draft", "--feat", "FEAT-000")
        self.assertIn("| `src/` | All the code, one file for each job |", rules.read_text())

    def test_code_that_exists_is_described_and_never_asked_about(self):
        put(self.repo / "src/pages/home.tsx", "")
        put(self.repo / "src/widgets/card.tsx", "")
        self.cli("set", "--design", "none", "--part", "packages/ui=part")
        self.assertEqual(self.cli("questions")[1]["structure"]["ask"], [])
        out = self.cli("draft", "--feat", "FEAT-000")[1]
        self.assertNotIn("assumed", out)
        rules = next(f for f in out["files"] if f.endswith("AGENTS.md"))
        text = (workspace.scope_dir(self.root, "REF") / rules).read_text()
        self.assertIn("| `src/widgets/` | UNKNOWN", text)
        self.assertNotIn("features", text)

    def test_the_draft_waits_for_the_pick_of_frameworks(self):
        path = stack.path_for(self.root, "REF")
        data = stack.load(path)
        data["layers"]["frontend"]["with"] = ["tailwind 4"]
        stack.save(path, data)
        self.cli("set", "--design", "none", "--part", "packages/ui=part")
        code, _, err = self.cli("draft", "--feat", "FEAT-000")
        self.assertEqual(code, 2)
        self.assertIn("I found React 19.0 and Tailwind CSS 4", err)
        self.assertEqual(self.files(), [])
        self.assertEqual(self.cli("set", "--rules-for", "vue")[0], 2)
        self.assertEqual(self.cli("set", "--rules-for", "none")[0], 0)
        self.assertEqual(self.cli("draft", "--feat", "FEAT-000")[0], 0)
        keys = [q["key"] for q in self.cli("questions")[1]["questions"]]
        self.assertNotIn("rules_for_frontend", keys)

    def test_a_folder_that_holds_nothing_is_refused(self):
        code, _, err = self.cli("set", "--part", "nowhere=own")
        self.assertEqual(code, 2)
        self.assertIn("packages/ui", err)


if __name__ == "__main__":
    unittest.main()
