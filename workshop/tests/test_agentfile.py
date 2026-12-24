"""AGENTS.md: one place for each rule, only the parts that apply, nothing said twice."""

import re
import tempfile
import unittest
from pathlib import Path

from kitlib import agentfile, convention, foundation, layout

SHOP = {
    "layers": {
        "backend": {"language": "python", "version": "3.13", "framework": "fastapi"},
        "frontend": {
            "language": "typescript",
            "version": "5.9",
            "framework": "next",
            "framework_version": "15",
        },
        "data": {"framework": "postgres"},
    }
}
WEB = {"layers": {"frontend": SHOP["layers"]["frontend"]}}
API = {"layers": {k: SHOP["layers"][k] for k in ("backend", "data")}}


def written(profile, **answers):
    tooling = {**foundation.default_tooling(profile), **answers}
    return foundation.agents_md(tooling, "Shop", profile, convention.targets(profile, tooling))


class OneProject(unittest.TestCase):
    def test_sections_stand_in_the_order_an_agent_needs_them(self):
        text = written(WEB, design="per-feature")
        self.assertEqual(
            re.findall(r"^## (.+)$", text, re.M),
            [
                "Stack",
                "Where things are",
                "Read before you write",
                "How to make a change",
                "Limits",
                "Stop and ask",
                "Commands",
                "Commits",
                "Replies",
            ],
        )

    def test_nothing_is_said_twice_in_any_language(self):
        for lang, entry in foundation.CATALOG.items():
            if "alias" in entry:
                continue
            with self.subTest(language=lang):
                profile = {"layers": {"backend": {"language": lang}}}
                tooling = foundation.default_tooling(profile)
                targets = convention.targets(profile, tooling)
                text = foundation.agents_md(tooling, "Demo", profile, targets)
                self.assertEqual(agentfile.repeats(text), [])
                for target in targets:
                    self.assertEqual(agentfile.repeats(text, convention.page(target)), [])

    def test_every_rule_is_an_order(self):
        text = written(WEB, design="per-feature").lower()
        for weak in (" should ", "try to", "if possible", "consider ", "prefer "):
            self.assertNotIn(weak, text)

    def test_the_stack_names_the_chosen_versions(self):
        text = written(WEB)
        self.assertIn("TypeScript 5.9, Next.js 15, pnpm, Vitest, Playwright, Prettier", text)
        self.assertIn("Write code for these versions, even when newer ones exist.", text)
        self.assertIn("PostgreSQL", written(API))
        unknown = written({"layers": {"backend": {"language": "go"}}})
        self.assertIn("\n\nGo, gofmt, goimports, golangci-lint. ", unknown)
        self.assertIn("Write code for the versions in the lockfile", unknown)

    def test_design_lines_only_with_a_design(self):
        with_design = written(WEB, design="per-feature")
        self.assertIn("| Anything a person can see | also `DESIGN.md`", with_design)
        self.assertIn("the design has no screen, component or token", with_design)
        plain = written(API)
        for word in ("DESIGN.md", "the design has no", "accessibility"):
            self.assertNotIn(word, plain)
        self.assertIn("accessibility", written(WEB))

    def test_end_to_end_lines_only_with_those_tests(self):
        self.assertIn("| `make e2e` |", written(WEB))
        self.assertNotIn("e2e", written(WEB, e2e="none"))

    def test_no_conventions_files_means_no_table_and_the_comment_rule_under_limits(self):
        text = written(API, conventions="none")
        self.assertNotIn("## Read before you write", text)
        self.assertNotIn("table above", text)
        limits = text.split("## Limits")[1].split("\n## ")[0]
        self.assertIn("Write no comment.", limits)


class SeveralProjects(unittest.TestCase):
    def child(self, layer, **spot):
        tooling = foundation.default_tooling(SHOP, "split")
        sub = foundation.sub_tooling(tooling, layer)
        files = convention.targets(SHOP, sub)
        here = {"parent": "../", "submodule": False, "scope_word": layer, **spot}
        return foundation.agents_md(sub, f"Shop: {layer}", SHOP, files, here)

    def test_the_owner_of_a_contract_changes_it_first(self):
        users = [{"name": "the frontend", "folder": "frontend"}]
        text = self.child("backend", users=users)
        self.assertIn("## Work with the frontend", text)
        self.assertIn("Change `../docs/integration.md` first, then the code here", text)
        self.assertIn("The scope is `backend`.", text)
        self.assertIn("http://localhost:8000", text)
        self.assertEqual(agentfile.repeats(text), [])

    def test_the_user_of_a_contract_asks_for_a_change(self):
        text = self.child("frontend", owners=[{"name": "the backend", "folder": "backend"}])
        self.assertIn("The backend owns the contract", text)
        self.assertIn("Read `../docs/integration.md` before you call it.", text)
        self.assertIn("http://localhost:3000", text)

    def test_a_submodule_points_to_nothing_outside(self):
        text = self.child(
            "frontend", submodule=True, owners=[{"name": "the backend", "folder": "backend"}]
        )
        self.assertNotIn("../", text)
        self.assertIn("Commit here first", text)


class KitWords(unittest.TestCase):
    OLD = (
        "# Shop — instructions for coding agents\n\nSource: https://example.test/rules.md\n\n"
        "## Stack (locked sha256:abcdef123456)\n\n- No new dependency outside the fixed stack.\n"
    )

    def test_what_an_earlier_version_left_is_named_once(self):
        found = agentfile.kit_phrases(self.OLD)
        self.assertEqual(len(found), 4)
        self.assertIn("## Stack (locked sha256:abcdef123456)", found)

    def test_a_team_may_use_the_same_words(self):
        text = "- Ask the code owner before you change a lock file.\n- The price is fixed.\n"
        self.assertEqual(agentfile.kit_phrases(text), [])

    def test_nothing_the_kit_writes_now_is_one_of_them(self):
        rows = [layout.entry("Backend", "backend", "Go", [], False)]
        texts = [written(WEB, design="per-feature"), written(API), layout.guide_md("Shop", rows)]
        texts += [layout.shared_doc_md(rel, "Shop") for rel, _, _ in layout.SHARED_DOCS]
        texts += [layout.architecture_md("Shop", "backend")]
        for text in texts:
            self.assertEqual(agentfile.kit_phrases(text), [])
            self.assertIsNone(foundation.TOOL_WORDS.search(text))
            for word in ("sha256", "locked", "confirmed scope", "acceptance criteri", "https://"):
                self.assertNotIn(word, text)

    def test_repo_check_names_the_old_line_and_an_outside_link(self):
        tooling = foundation.default_tooling(API)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "AGENTS.md").write_text(self.OLD)
            found = "\n".join(foundation.repo_findings(folder, tooling, []))
            warned = foundation.file_warnings(folder, tooling, API)
        self.assertIn("still holds '## Stack (locked sha256:abcdef123456)'", found)
        self.assertEqual(len(warned), 1)
        self.assertIn("links to https://example.test/rules.md", warned[0])


class Repeats(unittest.TestCase):
    def test_a_phrase_of_six_words_is_found_once_as_one_quote(self):
        text = (
            "- Always run the full check before you commit.\n\nSo run the full check before you go."
        )
        self.assertEqual(agentfile.repeats(text), ["run the full check before you"])

    def test_code_commands_and_tables_do_not_count(self):
        line = "`make check` runs every single test of this project here"
        for text in (f"| a | {line} |\n| b | {line} |", f"```sh\n{line}\n{line}\n```"):
            self.assertEqual(agentfile.repeats(text), [])
        self.assertEqual(agentfile.repeats("Run `one two three four five six`.\n" * 2), [])

    def test_two_files_are_compared(self):
        shared = "Never store a password in plain text here."
        self.assertEqual(
            agentfile.repeats(f"- {shared}\n", f"# Page\n\n- {shared}\n"),
            ["never store a password in plain text here"],
        )

    def test_repo_check_warns_for_each_project_on_its_own(self):
        tooling = foundation.default_tooling(SHOP, "split")
        rule = "- Ask the team before you change a price.\n"
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for at, text in (("backend", rule * 2), ("frontend", rule)):
                (folder / at).mkdir()
                (folder / at / "AGENTS.md").write_text(text)
            found = foundation.file_warnings(folder, tooling, SHOP)
        self.assertEqual(
            found, ['backend/AGENTS.md says twice: "ask the team before you change a price"']
        )


if __name__ == "__main__":
    unittest.main()
