"""Which conventions files a project gets, and who decides when it has many frameworks."""

import unittest

from kitlib import convention, foundation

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


if __name__ == "__main__":
    unittest.main()
