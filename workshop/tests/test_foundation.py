"""Foundation feature catalog: questions, Makefile, AGENTS.md and feature sections."""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "_shared" / "scripts"))

from kitlib import convention, foundation  # noqa: E402
from tests.test_workflow import WorkflowTestCase  # noqa: E402

PROFILE = {
    "layers": {
        "backend": {"language": "java", "framework": "spring-boot", "build": "gradle"},
        "frontend": {"language": "typescript", "framework": "react"},
        "data": {"framework": "postgres"},
    }
}


def app(profile, layer):
    """The tooling of one project out of a stack with several."""
    return foundation.sub_tooling(foundation.default_tooling(profile, "split"), layer)


def filled(text):
    """The generated file once an agent wrote the opening lines."""
    return re.sub(r"UNKNOWN — .*", "Shop staff pay refunds.", text)


class Foundation(unittest.TestCase):
    def test_rust_tooling_and_coverage_gate(self):
        profile = {"layers": {"backend": {"language": "Rust"}}}
        self.assertEqual(foundation.language_of(profile, "backend"), "rust")
        self.assertIn("cargo", foundation.questions(profile)[0]["options"][0])
        tooling = foundation.default_tooling(profile)
        self.assertEqual(tooling["layers"]["backend"]["build"], "cargo")
        self.assertEqual(tooling["layers"]["backend"]["format"], "rustfmt")
        self.assertEqual(tooling["layers"]["backend"]["lint"], "clippy")
        tooling["coverage"] = 85
        cmds = foundation.commands(tooling)["backend"]
        self.assertIn("cargo test --workspace --locked", cmds["test"])
        self.assertIn("--fail-under-lines 85", cmds["test"])
        self.assertNotIn("{coverage}", cmds["test"])
        mk = foundation.makefile(tooling, "Desktop")
        self.assertIn("cargo fmt --all -- --check", mk)
        self.assertIn("cargo clippy", mk)
        self.assertIn("cargo check", mk)
        self.assertIn("--fail-under-lines 85", mk)
        self.assertIn("below 85% line coverage", foundation.agents_md(tooling, "Desktop", profile))

    def test_popular_language_presets_and_aliases(self):
        cases = {
            "C": ("c", "cmake"),
            "C++": ("c", "cmake"),
            "PHP": ("php", "composer"),
            "Ruby": ("ruby", "bundler"),
            "Swift": ("swift", "swiftpm"),
            "Kotlin": ("kotlin", "gradle"),
            "JS": ("javascript", "npm"),
            "TS": ("typescript", "pnpm"),
            "C#": ("csharp", "dotnet"),
            "golang": ("go", "go"),
        }
        for language, (canonical, build) in cases.items():
            with self.subTest(language=language):
                profile = {"layers": {"backend": {"language": language}}}
                self.assertEqual(foundation.language_of(profile, "backend"), canonical)
                tooling = foundation.default_tooling(profile)
                self.assertEqual(tooling["layers"]["backend"]["build"], build)
                self.assertLessEqual(len(foundation.questions(profile)), 5)
                cmds = foundation.commands(tooling)["backend"]
                for target in ("setup", "fmt", "fmt-check", "lint", "test", "build"):
                    self.assertTrue(cmds[target])
                self.assertNotIn("{coverage}", foundation.makefile(tooling, "Demo"))

    def test_javascript_does_not_require_typescript(self):
        for build in ("npm", "pnpm"):
            profile = {"layers": {"frontend": {"language": "javascript", "build": build}}}
            cmds = foundation.commands(foundation.default_tooling(profile))["frontend"]
            self.assertNotIn("typecheck", cmds)
            self.assertNotIn("tsc", " ".join(cmds.values()))

    def test_swift_coverage_fails_closed_until_configured(self):
        profile = {"layers": {"mobile": {"language": "swift"}}}
        mk = foundation.makefile(foundation.default_tooling(profile), "Demo")
        self.assertIn("coverage-check:", mk)
        self.assertIn("\t@exit 1", mk)

    def test_c_coverage_uses_selected_floor(self):
        tooling = foundation.default_tooling({"layers": {"backend": {"language": "C++"}}})
        tooling["coverage"] = 90
        test = foundation.commands(tooling)["backend"]["test"]
        self.assertIn("--fail-under-line 90", test)
        self.assertIn("cmake --preset coverage", test)

    def test_questions_prefilled_and_capped(self):
        qs = foundation.questions(PROFILE)
        # Asked in batches of at most five; nothing is dropped.
        for batch in {q["batch"] for q in qs}:
            self.assertLessEqual(sum(q["batch"] == batch for q in qs), 5)
        self.assertEqual(qs[-1]["key"], "ai_workflow")
        self.assertIn("e2e", [q["key"] for q in qs])
        # Java + TypeScript without a full-stack framework: ask the app shape first.
        self.assertEqual(qs[0]["key"], "shape")
        self.assertIn("separate apps", qs[0]["options"][0])
        self.assertTrue(qs[1]["options"][0].startswith("gradle"))
        self.assertIn("pnpm", qs[2]["options"][0])

    def test_dev_and_e2e_targets(self):
        profile = {"layers": {"frontend": {"language": "typescript", "framework": "next"}}}
        tooling = foundation.default_tooling(profile)
        self.assertEqual(tooling["run"], {"dev": "pnpm dev", "url": "http://localhost:3000"})
        mk = foundation.makefile(tooling, "Demo")
        self.assertIn("dev:  ## start the app in the dev environment and open", mk)
        self.assertIn("\tpnpm exec playwright test", mk)
        self.assertNotIn("e2e", mk.split("check:")[1].split("\n")[0], "e2e stays out of check")
        tooling["e2e"] = "none"
        self.assertNotIn("e2e:", foundation.makefile(tooling, "Demo"))
        unknown = foundation.default_tooling({"layers": {"backend": {"language": "python"}}})
        self.assertIn("exit 1", foundation.makefile(unknown, "Demo").split("dev:")[1])

    def test_makefile_has_gate_and_tabs(self):
        mk = foundation.makefile(foundation.default_tooling(PROFILE), "Demo")
        self.assertIn("check: fmt-check lint typecheck test", mk)
        self.assertIn("\t$(MAKE) -C backend fmt-check", mk)
        sub = foundation.makefile(
            foundation.sub_tooling(foundation.default_tooling(PROFILE), "backend"), "Demo backend"
        )
        self.assertIn("\t./gradlew --quiet spotlessCheck", sub)
        self.assertNotIn("$(MAKE) -C", sub)
        self.assertFalse(re.search(r"^ {2,}\S", mk, re.M), "recipes must use tabs")

    def test_agents_md_stands_alone(self):
        text = foundation.agents_md(app(PROFILE, "backend"), "Demo", PROFILE)
        self.assertNotIn("https://", text)
        self.assertNotIn("sha256", text)
        for word in ("not fixed", "(fixed", "proposed", "Source:", "acceptance criteri", "owner"):
            self.assertNotIn(word, text)
        self.assertIsNone(foundation.TOOL_WORDS.search(text))
        self.assertEqual(
            re.findall(r"^## (.+)$", text, re.M),
            [
                "Stack",
                "Where things are",
                "How to make a change",
                "Limits",
                "Stop and ask",
                "Commands",
                "Commits",
                "Replies",
            ],
        )

    def test_a_guidelines_address_saved_by_an_older_kit_is_ignored(self):
        t = foundation.default_tooling(PROFILE)
        old = {**t, "guidelines": "https://e.test/rules.md"}
        self.assertEqual(foundation.agents_md(old, "Demo"), foundation.agents_md(t, "Demo"))
        acs = foundation.feature_sections(old, None, "000")["Acceptance criteria"]
        self.assertNotIn("e.test", acs)
        self.assertIn("An existing AGENTS.md is merged, not replaced", acs)

    def test_one_conventions_file_per_language_and_framework(self):
        profile = {
            "layers": {
                "backend": {"language": "python", "framework": "FastAPI"},
                "frontend": {"language": "typescript", "framework": "react"},
            }
        }
        t = foundation.default_tooling(profile, "split")
        targets = convention.targets(profile, t)
        self.assertEqual([x["slug"] for x in targets], ["python", "fastapi", "typescript", "react"])
        backend = foundation.sub_tooling(t, "backend")
        files = convention.targets(profile, backend)
        root = foundation.agents_md(backend, "Demo", profile, files)
        self.assertIn("| Any code | `docs/conventions/python.md` |", root)
        self.assertIn("| An endpoint or a dependency | also `docs/conventions/fastapi.md` |", root)
        self.assertLess(root.index("## Read before you write"), root.index("## How to make"))
        self.assertNotIn("Write no comment", root, "the rule stands in the conventions file")
        self.assertNotIn("unless a comment proves", "\n".join(convention.clean_code("rust")))
        several = {"layers": {"desktop": {"language": "rust", "framework": "GPUI, gpui-kit"}}}
        self.assertEqual(
            [
                x["slug"]
                for x in convention.targets(several, {"layers": {"desktop": {"language": "rust"}}})
            ],
            ["rust", "gpui", "gpui-kit"],
        )
        skeleton = convention.page(targets[0])
        for part in ("## Sources", "## Naming", "## Idioms", "Tooling: UNKNOWN", "source tag"):
            self.assertIn(part, skeleton)
        self.assertNotIn("Principles in", skeleton)
        self.assertNotIn("SOLID", skeleton)
        self.assertLess(skeleton.index("## Idioms"), skeleton.index("## Sources"))
        self.assertIn("## Idioms", convention.page(targets[1]))
        feature_doc = foundation.feature_sections(t, None, "000", targets)
        self.assertIn("Conventions per language and framework", feature_doc["Acceptance criteria"])
        self.assertIn("at most three trusted pages", feature_doc["Acceptance criteria"])
        self.assertIn("a project rule wins over a guide", feature_doc["Acceptance criteria"])
        self.assertNotIn("SOLID", feature_doc["Acceptance criteria"])
        self.assertNotIn("https://", feature_doc["Acceptance criteria"])
        self.assertEqual(convention.targets(profile, {**t, "conventions": "none"}), [])

    def test_repo_check_wants_sources_no_unknowns_and_no_tool_names(self):
        import tempfile
        from pathlib import Path

        profile = {"layers": {"backend": {"language": "python"}}}
        t = foundation.default_tooling(profile)
        targets = convention.targets(profile, t)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            found = foundation.repo_findings(folder, t, targets)
            self.assertEqual(
                found, ["AGENTS.md is missing", "docs/conventions/python.md is missing"]
            )
            (folder / "AGENTS.md").write_text("# Rules\n")
            found = foundation.repo_findings(folder, t, targets)
            self.assertIn("AGENTS.md has no 'How to make a change' section", found)
            self.assertIn(
                "AGENTS.md does not tell the agent to read docs/conventions/python.md", found
            )
            text = foundation.agents_md(t, "Demo", profile, targets)
            (folder / "AGENTS.md").write_text(text)
            found = foundation.repo_findings(folder, t, targets)
            self.assertIn("AGENTS.md: 1 place(s) still UNKNOWN", found)
            (folder / "AGENTS.md").write_text(filled(text))
            (folder / "docs/conventions").mkdir(parents=True)
            page = folder / "docs/conventions/python.md"
            page.write_text(convention.page(targets[0]))
            found = foundation.repo_findings(folder, t, targets)
            self.assertTrue(any("Sources lists no address" in x for x in found), found)
            self.assertTrue(any("still UNKNOWN" in x for x in found), found)
            page.write_text(
                "# python\n\nTooling: ruff\n\n## Errors\n\n"
                "- Raise a specific exception; never a bare except. [1]\n"
                "  - Good: `except KeyError:`\n  - Bad: `except:`\n\n"
                "## Sources\n\n1. PEP 8, https://peps.python.org/pep-0008/, read 2026-12-21\n"
            )
            self.assertEqual(foundation.repo_findings(folder, t, targets), [])
            good = page.read_text()
            page.write_text(good.replace("## Sources", "- Keep modules small.\n\n## Sources"))
            self.assertEqual(
                foundation.repo_findings(folder, t, targets),
                [
                    "docs/conventions/python.md: 1 rule(s) with neither a source tag nor a "
                    "Good/Bad example"
                ],
            )
            many = "".join(f"- Rule {n}. [1]\n" for n in range(20))
            page.write_text(good.replace("## Sources", many + "\n## Sources"))
            found = foundation.repo_findings(folder, t, targets)
            self.assertTrue(any("21 rules, over 20" in x for x in found), found)
            page.write_text(good + "\n" * 120)
            found = foundation.repo_findings(folder, t, targets)
            self.assertTrue(any("lines, over 120" in x for x in found), found)
            page.write_text(good)
            hidden = ".spec" + "wright/GUIDE.md"
            (folder / "AGENTS.md").write_text(
                (folder / "AGENTS.md").read_text() + f"\nRead {hidden}\n"
            )
            found = foundation.repo_findings(folder, t, targets)
            self.assertEqual(len(found), 1)
            self.assertIn("names the specification tool", found[0])

    def test_every_language_has_seed_rules_for_its_conventions(self):
        for lang in foundation.CATALOG:
            if "alias" not in foundation.CATALOG[lang]:
                self.assertTrue(convention.clean_code(lang), lang)

    def test_existing_setup_names_what_the_folder_has(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "Makefile").write_text("all:\n")
            (folder / "tests").mkdir()
            found = foundation.existing_setup(folder)
        self.assertEqual(found["gate"], ["Makefile"])
        self.assertEqual(found["tests"], ["tests"])
        self.assertEqual(found["lint"], [])

    def test_setup_report_is_complete_only_when_every_folder_has_every_concern(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            partial = foundation.setup_report([folder])
            self.assertFalse(partial["complete"])
            self.assertEqual(
                partial["missing"][str(folder)],
                ["gate", "format", "lint", "tests", "ci", "agents", "hooks", "ignore", "readme"],
            )
            for name in ("Makefile", ".prettierrc", "eslint.config.js", "AGENTS.md", ".gitignore"):
                (folder / name).write_text("x\n")
            (folder / "README.md").write_text("x\n")
            for name in ("tests", ".github/workflows", ".githooks"):
                (folder / name).mkdir(parents=True)
            full = foundation.setup_report([folder])
        self.assertTrue(full["complete"])
        self.assertEqual(full["missing"][str(folder)], [])
        self.assertFalse(foundation.setup_report([])["complete"])

    def test_feature_sections(self):
        t = foundation.default_tooling(PROFILE)
        t["coverage"] = 85
        s = foundation.feature_sections(t, "BO-001", "007")
        self.assertIn("BO-001", s["Goal"])
        acs = re.findall(r"### (AC-007-\d+)", s["Acceptance criteria"])
        # 10 base criteria, plus `make dev` and the chosen end-to-end tests, plus three for
        # the two apps: the root guide, each app on its own and the shared docs.
        self.assertEqual(len(acs), 15)
        self.assertIn("The root guide maps every sub-project", s["Acceptance criteria"])
        self.assertIn("`make dev`", s["Acceptance criteria"])
        self.assertIn("End-to-end tests walk the business flows", s["Acceptance criteria"])
        self.assertIn("Example: 84.9% fails, 85.0% passes", s["Business rules"])
        t["ci"], t["ai_workflow"], t["e2e"] = "none", "none", "none"
        s = foundation.feature_sections(t, "BO-001", "007")
        acs = re.findall(r"### AC-", s["Acceptance criteria"])
        self.assertEqual(len(acs), 8, "make dev and each app on its own stay; no e2e criterion")
        self.assertIn("End-to-end tests — reason: the owner chose", s["Out of scope"])


class FoundationOffer(WorkflowTestCase):
    def state(self, code=None):
        import importlib.util

        script = Path(__file__).resolve().parents[2] / "skills/sw-start/scripts/start.py"
        spec = importlib.util.spec_from_file_location("start_for_foundation", script)
        start = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(start)
        return start.foundation_state(self.root, "REF", code or {"registered": []})

    def test_an_empty_repository_is_offered_the_foundation(self):
        offer = self.state()
        self.assertTrue(offer["suggest"])
        self.assertIn("gate", offer["missing"])

    def test_a_repository_with_every_piece_is_not_offered_feature_zero(self):
        repo = self.root.parent
        for name in ("Makefile", ".prettierrc", "eslint.config.js", ".gitignore"):
            (repo / name).write_text("x\n")
        text = foundation.agents_md(foundation.default_tooling(None), "Demo")
        (repo / "AGENTS.md").write_text(filled(text))
        (repo / "README.md").write_text("x\n")
        for name in ("tests", ".github/workflows", ".githooks"):
            (repo / name).mkdir(parents=True)
        offer = self.state()
        self.assertFalse(offer["suggest"])
        self.assertIn("already has", offer["reason"])

    def test_an_old_agents_file_makes_an_existing_repository_an_adoption(self):
        repo = self.root.parent
        for name in ("Makefile", ".prettierrc", "eslint.config.js", ".gitignore", "README.md"):
            (repo / name).write_text("x\n")
        for name in ("tests", ".github/workflows", ".githooks"):
            (repo / name).mkdir(parents=True)
        (repo / "AGENTS.md").write_text(
            "# Rules\n\nPrinciples adapted from somewhere.\n\n## Stack (locked sha256:abc)\n"
        )
        offer = self.state()
        self.assertTrue(offer["suggest"])
        self.assertEqual(offer["mode"], "adopt")
        self.assertIn("agents", offer["missing"])
        self.assertTrue(any("(locked sha256:abc)" in line for line in offer["work"]))
        self.assertIn("scan --write", offer["action"])

    def test_a_partial_repository_is_offered_only_what_is_missing(self):
        (self.root.parent / "Makefile").write_text("all:\n")
        offer = self.state({"registered": ["app"]})
        self.assertTrue(offer["suggest"])
        self.assertNotIn("gate", offer["missing"])
        self.assertIn("ci", offer["missing"])


if __name__ == "__main__":
    unittest.main()


class RunAppTests(unittest.TestCase):
    """How the app starts for a look after a feature is built (kitlib/runapp.py)."""

    def test_detect_reads_what_the_repository_says(self):
        import json as _json
        import tempfile

        from kitlib import runapp

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            self.assertIsNone(runapp.detect([repo])["command"])
            (repo / "package.json").write_text(_json.dumps({"scripts": {"dev": "vite"}}))
            self.assertEqual(runapp.detect([repo])["command"], "npm run dev")
            (repo / "Makefile").write_text("check:\n\ttrue\ndev:\n\tvite\n")
            self.assertEqual(runapp.detect([repo])["command"], "make dev")
            owner = {
                "run": {"dev": "docker compose up", "url": "http://localhost:8080", "by": "owner"}
            }
            found = runapp.detect([repo], owner)
            self.assertEqual(
                (found["command"], found["url"]), ("docker compose up", "http://localhost:8080")
            )
