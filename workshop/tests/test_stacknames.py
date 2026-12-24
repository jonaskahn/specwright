"""How a stack reads in the files of the product: real names, each with its version."""

import unittest

from kitlib import foundation, stacknames

NEXT = {
    "language": "typescript",
    "version": "5.9",
    "framework": "next",
    "framework_version": "15",
    "build": "pnpm",
}


class StackWords(unittest.TestCase):
    def words(self, layer, values, **more):
        profile = {"layers": {layer: values, **more}}
        return stacknames.stack_words(profile, foundation.default_tooling(profile))

    def test_names_and_versions(self):
        self.assertEqual(
            self.words("frontend", NEXT),
            "TypeScript 5.9, Next.js 15, pnpm, Vitest, Playwright, Prettier, ESLint",
        )

    def test_the_other_libraries_follow_the_main_framework(self):
        text = self.words("frontend", {**NEXT, "with": ["tailwind 4.1", "prisma 6", "my kit"]})
        self.assertIn("Next.js 15, Tailwind CSS 4.1, Prisma 6, my kit, pnpm", text)

    def test_the_database_belongs_to_the_app_that_queries_it(self):
        text = self.words("backend", {"language": "python"}, data={"framework": "postgres 17"})
        self.assertIn("Python, PostgreSQL 17, uv, pytest, Ruff, mypy", text)

    def test_a_node_version_is_named_as_node(self):
        text = self.words("backend", {"language": "javascript", "version": "22"})
        self.assertTrue(text.startswith("JavaScript, Node.js 22"), text)

    def test_commands_and_coverage_tools_are_left_out(self):
        self.assertEqual(
            self.words("backend", {"language": "go", "version": "1.25"}),
            "Go 1.25, gofmt, goimports, golangci-lint",
        )

    def test_one_version_belongs_to_the_first_framework_only(self):
        values = {"framework": "GPUI, gpui-kit", "framework_version": "0.2"}
        self.assertEqual(stacknames.frameworks(values), [("GPUI", "0.2"), ("gpui-kit", "")])
        self.assertEqual(stacknames.frameworks({"framework": "spring boot"}), [("spring boot", "")])

    def test_an_unknown_name_stays_as_written(self):
        self.assertEqual(stacknames.written("Leptos"), "Leptos")
        self.assertEqual(stacknames.changed("leptos"), "Code that uses leptos")


if __name__ == "__main__":
    unittest.main()
