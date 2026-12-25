"""The folders of an app, as its language and framework write them."""

import tempfile
import unittest
from pathlib import Path

from kitlib import foundation, layout, structures
from tests.support import put


class Folders(unittest.TestCase):
    def paths(self, *args, **more):
        return [path for path, _ in structures.rows(*args, **more)]

    def test_every_language_has_a_home_and_a_place_for_tests(self):
        for lang, entry in foundation.CATALOG.items():
            if "alias" in entry:
                continue
            with self.subTest(language=lang):
                self.assertGreaterEqual(len(structures.rows(lang)), 2)
                found = structures.rows(lang, structure="layers")
                self.assertGreaterEqual(len(found), 4)
                self.assertTrue(any("ests" in holds for _, holds in found))

    def test_folder_names_follow_the_language(self):
        self.assertEqual(structures.folder_name("use_cases", "pascal"), "UseCases")
        self.assertEqual(structures.folder_name("use_cases", "kebab"), "use-cases")
        self.assertEqual(structures.folder_name("use_cases", "lower"), "usecases")
        self.assertEqual(structures.folder_name("features/<name>", "pascal"), "Features/<name>")
        self.assertIn("`src/<App>.Domain/`", self.paths("csharp", structure="layers"))
        self.assertIn("`src/<App>/`", self.paths("csharp", structure="flat"))
        self.assertIn("`src/use-cases/`", self.paths("typescript", structure="clean"))

    def test_a_framework_that_decides_its_folders_wins(self):
        self.assertIn("`app/models/`", self.paths("ruby", "rails"))
        self.assertIn("`src/app/`", self.paths("typescript", "next", screens=True))

    def test_an_app_with_screens_goes_by_feature(self):
        self.assertIn("`lib/features/<name>/`", self.paths("dart", "flutter", screens=True))
        self.assertIn("`src/domain/`", self.paths("typescript", "nestjs"))

    def test_end_to_end_tests_stand_where_their_command_looks(self):
        for command, folder in (
            ("uv run pytest tests/e2e", "`tests/e2e/`"),
            ("flutter test integration_test", "`integration_test/`"),
            ("pnpm exec playwright test", "`e2e/`"),
        ):
            self.assertEqual(self.paths("python", e2e={"command": command})[-1], folder)


SERIOUS = {"cost": "someone loses money", "life": "years, kept by a team"}


class Suggestion(unittest.TestCase):
    def test_each_structure_is_picked_from_its_facts(self):
        for framework, screens, facts, pick in (
            ("rails", True, SERIOUS, "framework"),
            ("next", True, {}, "framework"),
            ("fastapi", False, SERIOUS, "clean"),
            ("fastapi", False, {}, "layers"),
            ("fastapi", False, {"cost": "money is lost"}, "layers"),
            ("fastapi", False, {**SERIOUS, "life": "weeks: a prototype"}, "flat"),
            ("react", True, SERIOUS, "features"),
            ("", False, {}, "flat"),
            ("", False, {"kind": "a command-line tool", **SERIOUS}, "flat"),
            ("", False, {"kind": "service"}, "layers"),
        ):
            with self.subTest(framework=framework, facts=facts):
                self.assertEqual(structures.suggest(framework, screens, facts)[0], pick)

    def asked(self, facts=None, framework="fastapi", code=None):
        profile = {"layers": {"backend": {"language": "python", "framework": framework}}}
        tooling = {**foundation.default_tooling(profile), "facts": facts or {}}
        return tooling, foundation.structure_questions(profile, tooling, code or {})

    def test_the_owner_sees_two_trees_and_the_reason(self):
        _, (item,) = self.asked(SERIOUS)
        self.assertEqual(item["options"], ["clean architecture", "three layers"])
        self.assertIn("src/<package>/use_cases/", item["trees"][0])
        self.assertEqual(item["save"][0], "set --structure clean")
        self.assertIn("import-linter", item["offer"]["q"])
        self.assertIn("several business areas", item["others"]["modules"])

    def test_nothing_is_asked_when_the_framework_the_code_or_the_owner_decides(self):
        self.assertEqual(self.asked(framework="django")[1], [])
        self.assertEqual(self.asked(code={"backend": ["app/api/"]})[1], [])
        profile = {"layers": {"backend": {"language": "python", "framework": "fastapi"}}}
        tooling = foundation.default_tooling(profile)
        tooling["layers"]["backend"]["structure"] = "layers"
        self.assertEqual(foundation.structure_questions(profile, tooling, {}), [])

    def test_a_framework_that_needs_one_folder_leaves_the_rest_to_the_owner(self):
        profile = {"layers": {"frontend": {"language": "typescript", "framework": "next"}}}
        tooling = foundation.default_tooling(profile)
        (item,) = foundation.structure_questions(profile, tooling, {})
        self.assertEqual(item["options"], ["the usual folders of Next.js", "one flat folder"])
        self.assertEqual(item["needed"], ["src/app/"])
        for shown in item["trees"]:
            self.assertIn("src/app/", shown, "every option keeps what the framework needs")
        self.assertEqual(foundation.structure_questions(profile, tooling, {"frontend": ["x/"]}), [])
        layer = tooling["layers"]["frontend"]
        for structure in ("framework", "features", "modules", "flat"):
            layer["structure"] = structure
            text = foundation.agents_md(tooling, "Shop", profile)
            self.assertEqual(text.count("| `src/app/` |"), 1, structure)

    def test_only_what_the_framework_needs_is_called_so(self):
        page = "\n".join(structures.architecture("typescript", "next", "framework", True))
        self.assertIn("Next.js needs `src/app/`. The other folders are this team's choice.", page)
        self.assertIn("| `src/features/<name>/` | `src/shared/` |", page)
        self.assertIn("One feature never imports another.", page)
        page = "\n".join(structures.architecture("typescript", "angular", "framework", True))
        self.assertIn("Angular needs no folder here.", page)
        page = "\n".join(structures.architecture("ruby", "rails", "framework", True))
        self.assertIn("The framework decides where things go", page)

    def test_the_rules_and_the_architecture_name_the_same_folders(self):
        profile = {"layers": {"backend": {"language": "python", "framework": "fastapi"}}}
        tooling = foundation.default_tooling(profile)
        for structure in ("clean", "layers", "modules", "features"):
            tooling["layers"]["backend"]["structure"] = structure
            text = foundation.agents_md(tooling, "Refund Desk", profile)
            body = structures.architecture("python", "fastapi", structure, False)
            for line in body:
                if line.startswith("| `"):
                    self.assertIn(f"{line.split(' | ')[0]} |", text)
        self.assertIn("`docs/architecture.md` |", text)

    def test_each_folder_says_what_it_may_import(self):
        body = "\n".join(
            structures.architecture("python", "", "clean", False, check="import-linter")
        )
        self.assertIn("| `src/<package>/domain/` | none of the others |", body)
        self.assertIn(
            "| `src/<package>/adapters/` | `src/<package>/use_cases/`, `src/<package>/domain/` |",
            body,
        )
        self.assertIn("import-linter refuses any other import", body)
        page = layout.architecture_md("Shop", "backend", [body], several=False)
        self.assertNotIn("parent", page)
        self.assertLess(page.index("## Structure"), page.index("## Data"))


class CodeThatExists(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)

    def test_the_folders_are_listed_as_they_are(self):
        for path in ("app/routers/a.py", "app/services/b.py", "app/models/c.py", "tests/t.py"):
            put(self.repo / path, "x = 1\n")
        put(self.repo / "node_modules/x/y.py", "x = 1\n")
        found = structures.found(self.repo, "python", "fastapi")
        self.assertEqual(found, ["app/models/", "app/routers/", "app/services/", "tests/"])
        self.assertEqual(structures.closest(found), "layers")
        rows = structures.described(found, "python", "fastapi")
        self.assertEqual(rows[-1], ("`tests/`", "Tests"))
        self.assertIn("UNKNOWN", rows[0][1])

    def test_a_long_way_to_the_code_is_followed(self):
        for part in ("web", "domain"):
            put(self.repo / f"src/main/java/com/shop/{part}/A.java", "class A {}\n")
        put(self.repo / "src/test/java/com/shop/ATest.java", "class ATest {}\n")
        self.assertEqual(
            structures.found(self.repo, "java"),
            ["src/main/java/com/shop/domain/", "src/main/java/com/shop/web/"],
        )

    def test_a_framework_folder_keeps_its_meaning(self):
        put(self.repo / "src/app/page.tsx", "")
        put(self.repo / "src/app/orders/page.tsx", "")
        put(self.repo / "src/features/orders/list.tsx", "")
        put(self.repo / "next.config.ts", "")
        found = structures.found(self.repo, "typescript", "next")
        self.assertEqual(found, ["src/app/", "src/features/"])
        rows = structures.described(found, "typescript", "next")
        self.assertEqual(rows[0], ("`src/app/`", "Routes only"))
        self.assertEqual(rows[1], ("`src/features/<name>/`", "The code of one feature"))
        self.assertEqual(structures.closest(found, "next"), "framework")

    def test_a_team_with_folders_of_its_own_is_not_told_otherwise(self):
        found = ["src/app/", "src/components/", "src/lib/", "src/server/", "e2e/"]
        self.assertEqual(structures.closest(found, "next"), "own")
        body = "\n".join(structures.architecture("typescript", "next", "own", True, found))
        self.assertIn("The folders are the team's own.", body)
        self.assertNotIn("Next.js needs", body)
        self.assertEqual(structures.closest(["src/app/", "src/modules/"], "next"), "modules")
        self.assertEqual(structures.closest(["app/models/", "lib/x/"], "rails"), "framework")
        self.assertEqual(structures.closest(["tool/"]), "flat")

    def test_a_new_repository_has_no_folders(self):
        put(self.repo / "package.json", "{}")
        put(self.repo / "vite.config.ts", "")
        self.assertEqual(structures.found(self.repo, "typescript"), [])


if __name__ == "__main__":
    unittest.main()
