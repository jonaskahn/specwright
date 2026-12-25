"""The paths a product file names, against what a fresh clone holds (kitlib/repopaths.py)."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from kitlib import foundation, repopaths
from tests.support import put


def git(folder, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(folder), *args],
        capture_output=True,
        check=True,
    )


class NamedTests(unittest.TestCase):
    def test_only_paths_are_read_from_a_text(self):
        text = (
            "| `src/shared/` | `DESIGN.md` | `docs/conventions/next.md` | `src/<name>/` |\n"
            "`*.test.ts`, `make check`, `// prettier-ignore`, `next/image`, `/api/orders`, "
            "`@scope/pkg`, `https://x.dev/a.md`, `n/a`, `<app>/`, `application/json`, `*`\n"
            "```text\n`src/sample/`\n```\n"
        )
        self.assertEqual(
            [(n.text, n.kind) for n in repopaths.named(text)],
            [
                ("src/shared/", "path"),
                ("DESIGN.md", "document"),
                ("docs/conventions/next.md", "document"),
                ("src/<name>/", "pattern"),
                ("*.test.ts", "pattern"),
            ],
        )

    def test_links_inside_the_repository_without_their_heading(self):
        text = "[a](docs/a.md#top) [b](https://x.dev) [c](#here) [d](../b.md)"
        self.assertEqual(repopaths.links(text), ["docs/a.md", "../b.md"])

    def test_a_real_folder_against_a_written_one(self):
        same = repopaths.overlap
        self.assertTrue(same("src/shop/domain/", "src/<package>/domain/"))
        self.assertTrue(same("src/shop/", "src/<package>/domain/"), "above it")
        self.assertTrue(same("src/shop/domain/orders/", "src/<package>/domain/"), "below it")
        self.assertFalse(same("src/shop/jobs/", "src/<package>/domain/"))
        java = "src/main/java/<group>/<app>/api/"
        self.assertTrue(same("src/main/java/com/acme/shop/api/", java))
        self.assertFalse(same("src/main/java/com/shop/jobs/", java))
        self.assertTrue(same("src/Shop.Api/", "src/<App>.Api/"))


class RepoTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve()
        git(self.repo, "init", "-q")

    def why(self, text, base=".", **kw):
        found = repopaths.problems(repopaths.Repo(self.repo), self.repo / base, text, **kw)
        return {p.text: (p.why, p.later) for p in found}

    def test_a_missing_document_is_wrong_now_and_a_folder_may_come_later(self):
        found = self.why("`DESIGN.md` `src/shared/` `src/<name>/api/`")
        self.assertEqual(found["DESIGN.md"], ("which does not exist", False))
        self.assertEqual(found["src/shared/"], ("which does not exist", True))
        self.assertTrue(found["src/<name>/api/"][1])

    def test_what_is_there_is_fine(self):
        put(self.repo / "src/main/java/com/shop/api/Orders.java", "x")
        put(self.repo / "src/a/b.test.ts", "x")
        text = "`src/main/java/<group>/<app>/api/` `*.test.ts` `src/a/` `src/a/b.test.ts` `./src/`"
        self.assertEqual(self.why(text), {})

    def test_the_letters_must_match(self):
        put(self.repo / "design.md", "x")
        self.assertIn("written design.md", self.why("`DESIGN.md`")["DESIGN.md"][0])

    def test_an_ignored_file_and_an_empty_folder_are_not_there(self):
        put(self.repo / ".gitignore", "local/\nNOTES.md\n")
        put(self.repo / "local/a.py", "x")
        put(self.repo / "NOTES.md", "x")
        (self.repo / "src").mkdir()
        found = self.why("`local/` `NOTES.md` `src/`")
        self.assertIn("git ignores", found["local/"][0])
        self.assertIn("git ignores", found["NOTES.md"][0])
        self.assertIn("does not exist", found["src/"][0])

    def test_the_way_to_the_parent_ends_at_the_repository(self):
        put(self.repo / "docs/integration.md", "x")
        put(self.repo / "api/main.go", "x")
        self.assertEqual(self.why("`../docs/integration.md`", "api"), {})
        git(self.repo / "api", "init", "-q")  # as a git submodule: a repository of its own
        inside = repopaths.problems(
            repopaths.Repo(self.repo / "api"), self.repo / "api", "`../docs/integration.md`"
        )
        self.assertIn("outside this repository", inside[0].why)
        git(self.repo, "add", "docs")
        self.assertEqual(self.why("`api/main.go` `api/`"), {}, "the parent sees into it")

    def test_a_folder_without_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            put(Path(tmp) / "src/a.py", "x")
            repo = repopaths.Repo(Path(tmp))
            found = repopaths.problems(repo, Path(tmp), "`src/` `lib/`")
        self.assertEqual([p.text for p in found], ["lib/"])


class FoundationTests(unittest.TestCase):
    """The same check over the agent files of a repository."""

    TOOLING = {
        "ai_workflow": "agents",
        "layers": {"backend": {"language": "python", "structure": "layers"}},
    }

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        put(self.repo / "AGENTS.md", "`src/app/api/` `DESIGN.md` `docs/architecture.md`\n")
        put(self.repo / "docs/architecture.md", "`src/app/domain/` [a](../AGENTS.md)\n")

    def test_new_code_is_planned_and_existing_code_is_not(self):
        out = foundation.path_findings(self.repo, self.TOOLING, None)
        self.assertEqual(out["findings"], ["AGENTS.md names DESIGN.md, which does not exist"])
        self.assertEqual(
            out["planned"],
            [
                "AGENTS.md: src/app/api/ (not built yet)",
                "docs/architecture.md: src/app/domain/ (not built yet)",
            ],
        )
        old = {**self.TOOLING, "layers": {"backend": {"language": "python"}}}
        out = foundation.path_findings(self.repo, old, None, ["DESIGN.md is missing"])
        self.assertEqual(len(out["findings"]), 2)
        self.assertEqual(out["planned"], [])

    def test_a_built_app_has_every_folder_and_names_every_folder(self):
        put(self.repo / "DESIGN.md", "x")
        put(self.repo / "src/app/api/orders.py", "x")
        put(self.repo / "src/app/jobs/mail.py", "x")
        put(self.repo / "tests/test_orders.py", "x")
        put(self.repo / "AGENTS.md", "`src/<package>/api/` `src/<package>/domain/` `tests/`\n")
        self.assertEqual(
            foundation.path_findings(self.repo, self.TOOLING, None)["findings"], [], "planned"
        )
        for built in ({"backend"}, {"*"}):
            out = foundation.path_findings(self.repo, self.TOOLING, None, [], built)
            self.assertEqual(out["planned"], [])
            found = "\n".join(out["findings"])
            self.assertIn("src/<package>/domain/, but nothing in the repository fits it", found)
        other = foundation.path_findings(self.repo, self.TOOLING, None, [], {"mobile"})
        self.assertTrue(other["planned"], "another app being built says nothing about this one")

    def test_a_folder_with_code_that_no_row_names(self):
        put(self.repo / "AGENTS.md", "`src/app/api/` `tests/`\n")
        put(self.repo / "docs/architecture.md", "x")
        for name in ("src/app/api/a.py", "src/app/jobs/b.py", "tests/test_a.py"):
            put(self.repo / name, "x")
        out = foundation.path_findings(self.repo, self.TOOLING, None, [], {"backend"})
        self.assertEqual(
            out["findings"], ["AGENTS.md does not name src/app/jobs/, which holds code"]
        )
        put(self.repo / "AGENTS.md", "`src/app/` `tests/`\n")
        out = foundation.path_findings(self.repo, self.TOOLING, None, [], {"backend"})
        self.assertEqual(out["findings"], [], "a row above it covers it")

    def test_a_conventions_file_may_name_example_paths(self):
        profile = {"layers": {"backend": {"language": "python"}}}
        put(self.repo / "DESIGN.md", "x")
        put(self.repo / "docs/conventions/fastapi.md", "x")
        text = "`src/app/orders/refund.py` `docs/no.md` and `fastapi.md`, beside this file\n"
        put(self.repo / "docs/conventions/python.md", text)
        out = foundation.path_findings(self.repo, {**self.TOOLING, "conventions": "yes"}, profile)
        self.assertEqual(
            out["findings"], ["docs/conventions/python.md names docs/no.md, which does not exist"]
        )

    def test_the_design_file_is_never_opened_or_made(self):
        foundation.path_findings(self.repo, self.TOOLING, None)
        self.assertFalse((self.repo / "DESIGN.md").exists())
        put(self.repo / "DESIGN.md", "not a design at all")
        self.assertEqual(foundation.path_findings(self.repo, self.TOOLING, None)["findings"], [])
        self.assertEqual((self.repo / "DESIGN.md").read_text(), "not a design at all")


if __name__ == "__main__":
    unittest.main()
