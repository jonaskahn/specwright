"""The comment rule: only comments a tool reads, once per project, per language."""

import unittest

from kitlib import codenotes, convention, foundation


def project(language, **profile):
    data = {"layers": {"backend": {"language": language, **profile}}}
    tooling = foundation.default_tooling(data)
    return tooling, convention.targets(data, tooling)


class CommentRule(unittest.TestCase):
    def test_every_language_of_the_kit_has_its_list_and_examples(self):
        known = {name for name, entry in foundation.CATALOG.items() if "alias" not in entry}
        self.assertEqual(set(codenotes.READ_BY_A_TOOL), known)
        self.assertEqual(set(codenotes.EXAMPLES), known)

    def test_the_rule_is_complete_in_the_language_file_and_only_there(self):
        tooling, targets = project("python", framework="fastapi")
        page, framework = (convention.page(t) for t in targets)
        part = page.split("## Comments\n")[1].split("\n## ")[0]
        self.assertIn(codenotes.RULE, part)
        self.assertIn("`# noqa: <code>`", part)
        self.assertIn("`# type: ignore[<code>]`", part)
        self.assertNotIn("UNKNOWN", part)
        self.assertNotIn("license", part.lower())
        self.assertIn("The rules of `python.md` hold here too", framework)
        self.assertNotIn(codenotes.RULE, framework)
        self.assertNotIn(codenotes.RULE, foundation.agents_md(tooling, "Demo", {}, None, targets))

    def test_without_conventions_files_the_rule_stands_in_agents_md(self):
        tooling, _ = project("go")
        text = foundation.agents_md(tooling, "Demo", {}, None, [])
        self.assertIn("one that a tool reads, such as `//nolint:<linter> // <reason>`.", text)

    def test_only_the_tools_the_project_uses_are_listed(self):
        with_eslint = "; ".join(codenotes.allowed("typescript", "prettier eslint vitest"))
        self.assertIn("eslint-disable-next-line", with_eslint)
        self.assertNotIn("biome", with_eslint)
        with_biome = "; ".join(codenotes.allowed("typescript", "biome biome vitest"))
        self.assertIn("biome-ignore", with_biome)
        self.assertNotIn("eslint", with_biome)

    def test_a_language_with_no_such_comment_says_only_the_rule(self):
        self.assertEqual(codenotes.limit("csharp"), codenotes.RULE)
        text = "\n".join(codenotes.section({"language": "csharp"}))
        self.assertNotIn("Read by a tool here", text)


if __name__ == "__main__":
    unittest.main()
