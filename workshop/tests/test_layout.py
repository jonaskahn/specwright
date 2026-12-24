"""One repository with several apps: a root guide, shared docs and per-app files
(kitlib/layout.py, foundation.py draft)."""

import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import foundation, layout, recordops, stack, workspace
from tests.support import put

CLI = Path(__file__).resolve().parents[2] / "skills/_shared/scripts/foundation.py"


class SplitLayoutTests(unittest.TestCase):
    """A backend and a frontend in one spec project, each its own sub-project."""

    def setUp(self):
        spec = importlib.util.spec_from_file_location("foundation_cli_layout", CLI)
        self.cli_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.cli_module)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "shop"
        put(self.repo / "api" / "go.mod", "module shop\n")
        put(self.repo / "web" / "package.json", "{}\n")
        self.root = self.repo / ".specwright"
        workspace.init(self.root, "flat", "REF", "Shop")
        path = stack.path_for(self.root, "REF")
        data = stack.load(path) or stack.empty()
        data["layers"] = {
            "backend": {"language": "go"},
            "frontend": {"language": "typescript", "framework": "react"},
        }
        stack.lock(data, stack.content_hash(data))
        stack.save(path, data)
        ctx = recordops.Ctx(self.root, "REF", "sw-craft", today="2026-12-17")
        who = recordops.decision_fields(ctx, "", "", "", "session", "")
        plan = recordops.accept_split(ctx, [], [], "", who, foundation=True)
        recordops.execute(ctx, plan, "accept-split", ", ".join(plan.made))
        self.cli("set", "--shape", "split", "--design", "per-feature")
        self.cli("set", "--layer", "backend", "--folder", "api")
        self.cli("set", "--layer", "frontend", "--folder", "web/")

    def cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = self.cli_module.main([*argv, "--cwd", str(self.root), "--scope", "REF"])
        text = out.getvalue().strip()
        return code, (json.loads(text) if text.startswith("{") else text), err.getvalue()

    def ref(self) -> Path:
        return workspace.scope_dir(self.root, "REF") / "work/foundation/FEAT-000/foundation"

    def draft(self) -> list[str]:
        code, out, err = self.cli("draft", "--feat", "FEAT-000")
        self.assertEqual(code, 0, err)
        return [f.split("FEAT-000/foundation/", 1)[1] for f in out["files"]]

    def test_folders_are_saved_per_layer(self):
        tooling = stack.load(stack.path_for(self.root, "REF"))["tooling"]
        self.assertEqual(tooling["folders"], {"backend": "api", "frontend": "web"})
        code, _, err = self.cli("set", "--folder", "x")
        self.assertEqual(code, 2)
        self.assertIn("--folder needs --layer", err)
        code, _, err = self.cli("set", "--layer", "backend", "--folder", "../out")
        self.assertEqual(code, 2)

    def test_the_guidelines_option_says_it_is_gone(self):
        code, _, err = self.cli("set", "--guidelines", "none")
        self.assertEqual(code, 2)
        self.assertIn("--guidelines is gone", err)

    def test_root_is_a_guide_and_each_app_has_its_own_files(self):
        names = self.draft()
        for rel in (
            "AGENTS.md",
            "Makefile",
            "docs/overview.md",
            "docs/architecture.md",
            "docs/integration.md",
            "docs/getting-started.md",
            "docs/deployment.md",
            "docs/glossary.md",
            "docs/decisions/README.md",
            "api/AGENTS.md",
            "api/Makefile",
            "api/docs/architecture.md",
            "api/docs/conventions/go.md",
            "web/AGENTS.md",
            "web/Makefile",
            "web/docs/architecture.md",
            "web/docs/conventions/typescript.md",
            "web/docs/conventions/react.md",
        ):
            self.assertIn(rel, names)
        self.assertNotIn("docs/conventions/go.md", names, "conventions live in each app")
        # The design is the BA line's project design set: the foundation drafts none of it.
        self.assertFalse([n for n in names if n.endswith("DESIGN.md")], names)
        ref = self.ref()
        guide = (ref / "AGENTS.md").read_text()
        self.assertIn(
            "| `api/` | UNKNOWN — what the backend does, in one or two sentences | Go |", guide
        )
        self.assertIn("This repository holds two projects.", guide)
        self.assertIn("`web/AGENTS.md`", guide)
        self.assertIn("`web/DESIGN.md`", guide)
        self.assertIn("`docs/integration.md`, then `api/`, then `web/`.", guide)
        for part in ("## Stack", "## How to make a change", "## Commits", "conventions"):
            self.assertNotIn(part, guide, "the index repeats no rule of a project")
        self.assertNotIn("api/DESIGN.md", guide)
        self.assertNotRegex(guide.lower(), r"specwright|feat-\d|\.specwright")
        api = (ref / "api/AGENTS.md").read_text()
        self.assertIn("# Shop: backend", api)
        self.assertIn("## Work with the frontend", api)
        self.assertIn("then `../web/`", api)
        self.assertNotIn("DESIGN.md", api)
        self.assertIn("`docs/conventions/go.md`", api)
        self.assertNotIn("typescript", api.lower())
        web = (ref / "web/AGENTS.md").read_text()
        self.assertIn("- The backend owns the contract", web)
        self.assertIn("also `DESIGN.md`", web)
        self.assertIn("$(MAKE) -C api fmt-check", (ref / "Makefile").read_text())
        self.assertNotIn("$(MAKE) -C", (ref / "web/Makefile").read_text())
        feature = (ref.parent / "FEAT-000.feature.md").read_text()
        self.assertIn("The root guide maps every sub-project", feature)
        self.assertIn("api/ (go", feature)

    def test_repo_check_reads_every_app(self):
        self.draft()
        code, out, _ = self.cli("repo-check", "--feat", "FEAT-000")
        self.assertEqual(code, 1)
        found = "\n".join(out["findings"])
        self.assertIn("docs/overview.md: ", found)
        self.assertIn("api/docs/conventions/go.md: ", found)
        self.assertIn("web/docs/conventions/react.md: ", found)
        self.assertNotIn("AGENTS.md does not point", found)
        self.assertIn("AGENTS.md: 2 place(s) still UNKNOWN", found)
        self.assertIn("api/AGENTS.md: 2 place(s) still UNKNOWN", found)
        code, out, _ = self.cli("design-check", "--feat", "FEAT-000")
        self.assertTrue(out["dir"].endswith("/design"), out)
        self.assertTrue(any("not confirmed" in f for f in out["findings"]), out)

    def test_an_app_at_the_root_keeps_its_rules_there_scoped(self):
        self.cli("set", "--layer", "backend", "--folder", ".")
        names = self.draft()
        self.assertIn("docs/conventions/go.md", names)
        self.assertNotIn("api/AGENTS.md", names)
        root = (self.ref() / "AGENTS.md").read_text()
        self.assertIn("## Other projects in this repository", root)
        self.assertLess(root.index("## Replies"), root.index("## Other projects"))
        self.assertIn("then the code here, then `web/`.", root)
        self.assertNotIn("also `DESIGN.md`", root, "the app at the root has no screens")
        self.assertIn("`web/`", root)
        self.assertIn("## Stack", root)
        self.assertNotIn("the backend does", root, "the root is not listed as another project")


class LayoutPieces(unittest.TestCase):
    def test_submodules_are_read_from_gitmodules(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            put(
                repo / ".gitmodules",
                '[submodule "api"]\n\tpath = services/api\n\turl = git@x:api.git\n',
            )
            self.assertEqual(layout.submodules(repo), ["services/api"])
            self.assertTrue(layout.is_submodule(repo, "services/api"))
            self.assertFalse(layout.is_submodule(repo, "web"))

    def test_a_submodule_is_an_app_even_without_a_build_file(self):
        from kitlib import coderoots

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            put(repo / "package.json", "{}\n")
            put(repo / "services" / "billing" / "README.md", "x\n")
            put(
                repo / ".gitmodules",
                '[submodule "billing"]\n\tpath = services/billing\n'
                '[submodule "bad"]\n\tpath = ../outside\n',
            )
            found = coderoots.apps(repo)
        self.assertEqual([a["folder"] for a in found], ["services/billing"])
        self.assertTrue(found[0]["submodule"])

    def test_a_submodule_app_says_it_stands_alone(self):
        tooling = foundation.default_tooling(
            {"layers": {"backend": {"language": "go"}, "frontend": {"language": "typescript"}}},
            "split",
        )
        spot = {"folder": "api", "parent": "../", "program": "Shop", "submodule": True}
        text = foundation.agents_md(
            foundation.sub_tooling(tooling, "backend"), "Shop api", program=spot
        )
        self.assertIn("git submodule", text)
        guide = layout.guide_md(
            "Shop", [layout.entry("Backend", "api", "go", [], False, submodule=True)]
        )
        self.assertIn("`api/` is a git submodule. Commit there first", guide)
        self.assertIn("git submodule update --init --recursive", guide)

    def test_a_contract_changes_from_its_owner_to_its_users(self):
        rows = [
            layout.entry("Web", "web", "", [], True, needs=["Shop API"]),
            layout.entry("Shop API", "api", "", [], False, needs=["Ledger"]),
            layout.entry("Ledger", "ledger", "", [], False),
            layout.entry("Tools", "tools", "", [], False),
        ]
        guide = layout.guide_md("Shop", rows, makefile=False)
        self.assertIn("`docs/integration.md`, then `ledger/`, then `api/`, then `web/`.", guide)
        self.assertNotIn("## Commands", guide, "the parent folder has no Makefile")
        found = layout.relations(rows, "Shop API")
        self.assertEqual(found["owners"], [{"name": "Ledger", "folder": "ledger"}])
        self.assertEqual(found["users"], [{"name": "Web", "folder": "web"}])

    def test_projects_that_call_each_other_keep_the_order_of_the_table(self):
        rows = [
            layout.entry("A", "a", "", [], False, needs=["B"]),
            layout.entry("B", "b", "", [], False, needs=["A"]),
        ]
        self.assertIn("then `a/`, then `b/`.", layout.guide_md("Shop", rows))

    def test_shared_docs_are_skeletons_to_fill(self):
        for rel, _, _ in layout.SHARED_DOCS:
            text = layout.shared_doc_md(rel, "Shop")
            if not rel.startswith("docs/decisions/"):
                self.assertIn("UNKNOWN", text, rel)
            self.assertNotRegex(text.lower(), r"specwright|feat-\d")


if __name__ == "__main__":
    unittest.main()
