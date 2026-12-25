"""Folders of a framework specwright does not know: they are looked up, never guessed."""

import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import foundation, recordops, research, stack, workspace
from tests.support import put

CLI = Path(__file__).resolve().parents[2] / "skills/_shared/scripts/foundation.py"


def app(language, framework="", version="", layer="backend"):
    values = {"language": language, "framework": framework, "framework_version": version}
    return {"layers": {layer: {k: v for k, v in values.items() if v}}}


class WhenToSearch(unittest.TestCase):
    def why(self, *args, **kwargs):
        profile = app(*args, **kwargs)
        found = research.needed(profile, foundation.default_tooling(profile))
        return [item["why"] for item in found]

    def test_a_framework_without_folders_is_looked_up(self):
        self.assertEqual(self.why("go", "gin", "1.11"), ["specwright has no folders for Gin"])
        self.assertEqual(self.why("rust", "axum", "0.8"), ["specwright has no folders for axum"])

    def test_a_language_without_folders_is_looked_up(self):
        self.assertIn("Phoenix", self.why("elixir", "phoenix", "1.8")[0])
        self.assertIn("elixir", self.why("elixir")[0].lower())

    def test_a_version_with_other_folders_is_looked_up(self):
        for name, old, new in (("next", "12.3", "16.2"), ("nuxt", "3.19", "4.2")):
            with self.subTest(framework=name):
                (why,) = self.why("typescript", name, old, layer="frontend")
                self.assertIn("and newer", why)
                self.assertEqual(self.why("typescript", name, new, layer="frontend"), [])

    def test_nothing_is_looked_up_when_the_folders_are_known_or_free(self):
        for language, framework in (
            ("java", "spring-boot"),
            ("ruby", "rails"),
            ("python", "fastapi"),
            ("typescript", "react"),
            ("typescript", "node"),
            ("go", ""),
        ):
            with self.subTest(framework=framework):
                self.assertEqual(self.why(language, framework, "3.1"), [])

    def test_only_the_unknown_one_of_several_apps(self):
        profile = app("go", "gin", "1.11")
        profile["layers"].update(app("dart", "flutter", layer="mobile")["layers"])
        found = research.needed(profile, foundation.default_tooling(profile, "split"))
        self.assertEqual([item["layer"] for item in found], ["backend"])

    def test_the_search_runs_once_for_a_main_version(self):
        profile = app("go", "gin", "1.11")
        tooling = foundation.default_tooling(profile)
        tooling["research"] = research.record(profile, tooling, None, "open")
        self.assertEqual(research.needed(profile, tooling), [])
        self.assertEqual(research.needed(app("go", "gin", "1.12"), tooling), [])
        self.assertEqual(len(research.needed(app("go", "gin", "2.0"), tooling)), 1)
        self.assertEqual(len(research.needed(app("go", "echo", "1.11"), tooling)), 1)
        self.assertEqual((research.line("0.8.1"), research.line("16.2")), ("0.8", "16"))


class InAWorkspace(unittest.TestCase):
    def workspace(self, profile, code=()):
        spec = importlib.util.spec_from_file_location("foundation_cli_research", CLI)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "shop"
        for path in code:
            put(self.repo / path, "x\n")
        self.root = self.repo / ".specwright"
        workspace.init(self.root, "flat", "REF", "Shop")
        stack.save(stack.path_for(self.root, "REF"), {**stack.empty(), **profile})
        ctx = recordops.Ctx(self.root, "REF", "sw-craft", today="2026-12-25")
        who = recordops.decision_fields(ctx, "", "", "", "session", "")
        plan = recordops.accept_split(ctx, [], [], "", who, foundation=True)
        recordops.execute(ctx, plan, "accept-split", ", ".join(plan.made))

    def cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = self.module.main([*argv, "--cwd", str(self.root), "--scope", "REF"])
        text = out.getvalue().strip()
        return code, (json.loads(text) if text.startswith("{") else text), err.getvalue()

    def drafted(self, name="AGENTS.md"):
        folder = workspace.scope_dir(self.root, "REF") / "work/foundation/FEAT-000/foundation"
        return (folder / name).read_text(encoding="utf-8")

    def unread(self):
        found = self.cli("repo-check", "--feat", "FEAT-000")[1]["findings"]
        return [f for f in found if "about its folders" in f]


class Search(InAWorkspace):
    def test_the_search_comes_before_the_suggestion(self):
        self.workspace(app("go", "gin", "1.11"))
        out = self.cli("questions")[1]
        (item,) = out["research"]["read"]
        self.assertEqual((item["shown"], item["existing"]), ("Gin 1.11", False))
        self.assertFalse([q for q in out["structure"]["ask"] if "trees" in q])
        self.assertEqual(self.cli("set", "--folders", "open")[0], 0)
        out = self.cli("questions")[1]
        self.assertNotIn("research", out)
        self.assertTrue([q for q in out["structure"]["ask"] if "trees" in q])

    def test_a_draft_names_it_and_the_check_waits_for_it(self):
        self.workspace(app("go", "gin", "1.11"))
        code, out, err = self.cli("draft", "--feat", "FEAT-000")
        self.assertEqual(code, 0, err)
        self.assertEqual(out["research"], ["backend: specwright has no folders for Gin"])
        self.assertEqual(len(self.unread()), 1)
        self.cli("set", "--folders", "unchecked")
        self.assertEqual(self.unread(), [])

    def test_code_that_exists_keeps_its_folders(self):
        for language, framework, files in (
            ("go", "gin", ["go.mod", "handlers/a.go", "store/b.go", "main.go"]),
            ("elixir", "phoenix", ["mix.exs", "lib/shop/a.ex", "lib/shop_web/b.ex"]),
        ):
            with self.subTest(framework=framework):
                self.workspace(app(language, framework, "1.8"), files)
                self.assertTrue(self.cli("questions")[1]["research"]["read"][0]["existing"])
                code, out, err = self.cli("draft", "--feat", "FEAT-000")
                self.assertEqual(code, 0, err)
                self.assertNotIn("research", out)
                self.assertNotIn("assumed", out)
                self.assertEqual(self.unread(), [])
                folder = Path(files[-2 if framework == "gin" else -1]).parent.as_posix()
                self.assertIn(f"| `{folder}/` |", self.drafted())
                self.assertIn("read from the code", self.drafted("docs/architecture.md"))

    def test_a_known_framework_has_nothing_to_look_up(self):
        self.workspace(app("ruby", "rails", "8.1"))
        self.assertNotIn("research", self.cli("questions")[1])
        code, _, err = self.cli("set", "--folders", "open")
        self.assertEqual(code, 2)
        self.assertIn("nothing to look up", err)

    def test_both_audiences_search_the_same(self):
        found = []
        for audience in ("fusion", "agents"):
            self.workspace(app("go", "gin", "1.11"))
            workspace.set_governance(self.root, "REF", "audience", audience)
            found.append(self.cli("questions")[1]["research"]["read"])
        self.assertEqual(found[0], found[1])


if __name__ == "__main__":
    unittest.main()
