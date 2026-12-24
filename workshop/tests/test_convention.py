"""Which conventions files a project gets, and who decides when it has many frameworks."""

import unittest

from kitlib import convention, foundation, principles, topics

NEXT = {
    "language": "typescript",
    "version": "5.9",
    "framework": "next",
    "framework_version": "15",
}


def project(**more):
    profile = {"layers": {"frontend": {**NEXT, **more}}}
    return profile, foundation.default_tooling(profile)


class Which(unittest.TestCase):
    def slugs(self, profile, tooling):
        return [t["slug"] for t in convention.targets(profile, tooling)]

    def test_one_framework_asks_nothing(self):
        profile, tooling = project()
        self.assertEqual(convention.questions(profile, tooling), [])
        self.assertEqual(self.slugs(profile, tooling), ["typescript", "next"])

    def test_small_libraries_ask_nothing_and_get_no_file(self):
        profile, tooling = project(**{"with": ["zod 3", "date-fns 4"]})
        self.assertEqual(convention.questions(profile, tooling), [])
        self.assertEqual(self.slugs(profile, tooling), ["typescript", "next"])

    def test_the_owner_picks_the_libraries_with_their_own_rules(self):
        profile, tooling = project(**{"with": ["tailwind 4", "prisma 6", "zod 3"]})
        (asked,) = convention.questions(profile, tooling)
        self.assertEqual(
            asked["q"],
            "I found Next.js 15, Prisma 6 and Tailwind CSS 4. Which ones get their own rules?",
        )
        self.assertEqual(
            asked["options"],
            ["Next.js and Prisma", "Next.js only", "Next.js, Prisma and Tailwind CSS"],
        )
        self.assertEqual(asked["save"][0], "set --rules-for prisma")
        entry = tooling["layers"]["frontend"]
        entry["rules_for"] = convention.pick(profile, entry, "frontend", "prisma")
        self.assertEqual(convention.questions(profile, tooling), [])
        files = convention.targets(profile, tooling)
        self.assertEqual([t["slug"] for t in files], ["typescript", "next", "prisma"])
        self.assertEqual([t["version"] for t in files], ["5.9", "15", "6"])
        text = foundation.agents_md(tooling, "Shop", profile, files)
        self.assertIn(
            "| A query or the database schema | also `docs/conventions/prisma.md` |", text
        )
        with self.assertRaises(ValueError):
            convention.pick(profile, entry, "frontend", "zod")

    def test_two_frameworks_for_one_job_need_a_main_one(self):
        profile, tooling = project(**{"with": ["vue 3.5"]})
        (asked,) = convention.questions(profile, tooling)
        self.assertEqual(asked["options"], ["Next.js 15", "Vue 3.5"])
        tooling["layers"]["frontend"]["main"] = "vue"
        self.assertEqual(convention.questions(profile, tooling), [])
        files = convention.targets(profile, tooling)
        self.assertEqual([t["slug"] for t in files], ["typescript", "vue"])
        text = foundation.agents_md(tooling, "Shop", profile, files)
        self.assertIn("Change Next.js code only where the request needs it.", text)
        self.assertIn("Write new code with Vue.", text)

    def test_several_projects_are_asked_one_by_one(self):
        profile = {
            "layers": {
                "backend": {"language": "python", "framework": "fastapi", "with": ["sqlalchemy 2"]},
                "frontend": {**NEXT, "with": ["tailwind 4"]},
            }
        }
        asked = convention.questions(profile, foundation.default_tooling(profile, "split"))
        self.assertEqual([q["key"] for q in asked], ["rules_for_backend", "rules_for_frontend"])
        self.assertEqual(asked[0]["options"], ["FastAPI and SQLAlchemy", "FastAPI only"])
        self.assertEqual(asked[1]["options"], ["Next.js only", "Next.js and Tailwind CSS"])
        self.assertIn("--layer frontend", asked[1]["save"][0])


class Topics(unittest.TestCase):
    API = {
        "layers": {
            "backend": {"language": "python", "framework": "fastapi", "with": ["sqlalchemy 2"]},
            "frontend": dict(NEXT),
        }
    }
    FACTS = {"cost": "money is lost", "data": "bank details", "life": "years, kept by a team"}

    def test_no_topic_without_a_fact(self):
        profile, tooling = project()
        self.assertEqual(topics.questions(profile, tooling), [])
        self.assertEqual([t["kind"] for t in convention.targets(profile, tooling)][2:], [])

    def test_each_topic_has_its_fact(self):
        tooling = {**foundation.default_tooling(self.API, "split"), "facts": self.FACTS}
        (backend, frontend) = topics.questions(self.API, tooling)
        self.assertEqual(
            backend["save"][0], "set --layer backend --topics api,database,security,logging"
        )
        self.assertIn("api: frontend calls it", backend["why"])
        self.assertIn("security: it holds bank details", backend["why"])
        self.assertNotIn("api", frontend["options"][0])
        client = {"layers": {"frontend": {"language": "typescript", "framework": "react"}}}
        alone = {**foundation.default_tooling(client), "facts": self.FACTS}
        self.assertEqual(topics.questions(client, alone), [])

    def test_a_picked_topic_gets_a_file_and_a_row(self):
        profile, tooling = project(**{"with": ["prisma 6"]})
        entry = tooling["layers"]["frontend"]
        entry["rules_for"] = []
        entry["topics"] = topics.pick("database, security")
        self.assertEqual(topics.questions(profile, tooling), [])
        files = convention.targets(profile, tooling)
        text = foundation.agents_md(tooling, "Shop", profile, files)
        self.assertIn("| A table or a migration | also `docs/conventions/database.md` |", text)
        page = convention.page(files[-1])
        self.assertTrue(page.startswith("# Security conventions"))
        self.assertIn("## Secrets", page)
        with self.assertRaises(ValueError):
            topics.pick("colours")


RULE = "- Name the unit.\n  - Good: `timeout_ms = 5`\n  - Bad: `timeout = 5`\n"


class Page(unittest.TestCase):
    def pages(self, **more):
        profile, tooling = project(**more)
        return [convention.page(t) for t in convention.targets(profile, tooling)]

    def test_the_page_opens_with_the_chosen_version(self):
        language, framework = self.pages()
        self.assertIn("How we write TypeScript 5.9 in this repository.", language)
        self.assertIn("How we use Next.js 15 in this repository (TypeScript).", framework)
        self.assertIn("for the version in the lockfile.", self.pages(version="")[0])
        node = {"name": "javascript", "version": "22"}
        self.assertEqual(convention.versioned(node), "JavaScript for Node.js 22")

    def test_the_page_tells_nothing_about_how_it_is_made(self):
        for text in self.pages():
            for word in ("source", "http", "[1]", "At most", "locked"):
                self.assertNotIn(word, text)

    def test_clean_code_and_principles_follow_the_language_and_the_framework(self):
        language, framework = self.pages()
        for text in (language, framework):
            self.assertIn("## Clean code", text)
            self.assertEqual(text.count(principles.LINE), 1)
        self.assertIn("substitution", language)
        self.assertIn("Functions first", language)
        self.assertIn("content passed in; small props; KISS; DRY; YAGNI", framework)
        self.assertNotIn("substitution", framework)
        self.assertEqual(principles.fitting("java", "language"), principles.ALL)
        for name in ("go", "rust", "c"):
            self.assertNotIn(principles.SUBSTITUTE, principles.fitting(name, "language"))
        self.assertNotIn("small props", principles.fitting("fastapi", "framework"))

    def test_a_library_page_has_no_design_principles(self):
        profile, tooling = project(**{"with": ["prisma 6"]})
        tooling["layers"]["frontend"]["rules_for"] = ["prisma"]
        library = convention.page(convention.targets(profile, tooling)[-1])
        self.assertIn("# Prisma conventions", library)
        self.assertNotIn(principles.HEADING, library)

    def test_principles_need_the_line_against_layers(self):
        rule = RULE.replace("Name the unit.", "**KISS:** name the unit.")
        section = f"## Design principles\n\n{rule}"
        self.assertIn(principles.LINE, convention.rule_findings(section)[0])
        self.assertEqual(convention.rule_findings(f"{section}\n{principles.LINE}\n"), [])

    def test_a_rule_needs_both_examples(self):
        self.assertEqual(convention.rule_findings(RULE), [])
        self.assertEqual(
            convention.rule_findings(RULE.replace("  - Bad: `timeout = 5`\n", "")),
            ["1 rule(s) without both a Good and a Bad example"],
        )
        block = "- Leave early.\n  - Good:\n    ```ts\n    if (!ok) return\n\n    run()\n    ```\n"
        self.assertEqual(convention.rule_findings(block + "  - Bad: `if (ok) { run() }`\n"), [])

    def test_a_source_or_an_outside_link_is_refused(self):
        self.assertIn("names its sources", convention.rule_findings(RULE + "\n## Sources\n")[0])
        tagged = RULE.replace("unit.", "unit. [1]")
        self.assertIn("names its sources", convention.rule_findings(tagged)[0])
        linked = RULE + "\nSee https://nextjs.org/docs.\n"
        self.assertIn("links outside", convention.rule_findings(linked)[0])
        shown = RULE.replace("`timeout = 5`", "`fetch('https://api.shop.test')`")
        self.assertEqual(convention.rule_findings(shown), [])


if __name__ == "__main__":
    unittest.main()
