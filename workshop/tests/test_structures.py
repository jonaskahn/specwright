"""The folders of an app, as its language and framework write them."""

import unittest

from kitlib import foundation, structures


class Folders(unittest.TestCase):
    def paths(self, *args, **more):
        return [path for path, _ in structures.rows(*args, **more)]

    def test_every_language_has_a_home_and_a_place_for_tests(self):
        for lang, entry in foundation.CATALOG.items():
            if "alias" in entry:
                continue
            with self.subTest(language=lang):
                found = structures.rows(lang)
                self.assertGreaterEqual(len(found), 4)
                self.assertTrue(any("ests" in holds for _, holds in found))

    def test_folder_names_follow_the_language(self):
        self.assertEqual(structures.folder_name("use_cases", "pascal"), "UseCases")
        self.assertEqual(structures.folder_name("use_cases", "kebab"), "use-cases")
        self.assertEqual(structures.folder_name("use_cases", "lower"), "usecases")
        self.assertEqual(structures.folder_name("features/<name>", "pascal"), "Features/<name>")
        self.assertIn("`src/<App>.Domain/`", self.paths("csharp"))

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


if __name__ == "__main__":
    unittest.main()
