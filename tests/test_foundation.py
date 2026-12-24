"""Foundation feature catalog: questions, Makefile, AGENTS.md and feature sections."""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "_shared" / "scripts"))

from kitlib import foundation  # noqa: E402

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

    def test_makefile_has_gate_and_tabs(self):
        mk = foundation.makefile(foundation.default_tooling(PROFILE), "Demo")
        self.assertIn("check: fmt-check lint typecheck test", mk)
        self.assertIn("\t$(MAKE) -C backend fmt-check", mk)
        sub = foundation.sub_tooling(foundation.default_tooling(PROFILE), "backend")
        self.assertIn("\t./gradlew --quiet spotlessCheck", foundation.makefile(sub, "Demo api"))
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

    def test_feature_sections(self):
        t = foundation.default_tooling(PROFILE)
        t["coverage"] = 85
        s = foundation.feature_sections(t, "BO-001", "007")
        self.assertIn("BO-001", s["Goal"])
        acs = re.findall(r"### (AC-007-\d+)", s["Acceptance criteria"])
        # 10 base criteria, plus `make dev` and the chosen end-to-end tests, plus three for
        # the two apps: the root guide, each app on its own and the shared docs.
        self.assertEqual(len(acs), 15)
        self.assertIn("Example: 84.9% fails, 85.0% passes", s["Business rules"])
        t["ci"], t["ai_workflow"], t["e2e"] = "none", "none", "none"
        acs = re.findall(
            r"### AC-", foundation.feature_sections(t, "BO-001", "007")["Acceptance criteria"]
        )
        self.assertEqual(len(acs), 8, "make dev and each app on its own stay; no e2e criterion")


if __name__ == "__main__":
    unittest.main()
