"""An existing codebase is adopted: what it has is kept or migrated, only the rest is created."""

import re
import tempfile
import unittest
from pathlib import Path

from kitlib import adopt, convention, foundation, stack

OLD_AGENTS = (
    "# Demo — instructions for coding agents\n\n## 1. Think before coding\n\nState it.\n\n"
    "Principles adapted from somewhere.\n\n## Stack (locked sha256:abc)\n\n- rust\n\n"
    "## Definition of done\n\n- Read `.spec" + "wright/GUIDE.md`.\n"
)
OLD_BUTTON = "# Button\n\n## Purpose\n\nMain action.\n\n## Usage\n\nOne per screen.\n"
OLD_DESIGN = (
    '---\nversion: alpha\nname: Demo\ncolors:\n  primary: "#3A80F5"\n---\n\n## Overview\n\n'
    "Calm.\n\n## Map\n\n| File | What |\n|---|---|\n| components/button.md | Button |\n"
)


def filled(text):
    """The generated file once an agent wrote the opening lines."""
    return re.sub(r"UNKNOWN — .*", "Shop staff pay refunds.", text)


class AdoptTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.code = Path(tmp.name)

    def put(self, rel, text="x\n"):
        target = self.code / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)

    def rust_app(self):
        self.put("Cargo.toml", '[package]\nname = "demo"\n[dependencies]\ngpui = "0.2"\n')
        self.put("rust-toolchain.toml", '[toolchain]\nchannel = "1.83"\n')
        self.put("src/main.rs", "fn main() {}\n")

    def test_an_empty_folder_is_new_and_everything_is_created(self):
        found = adopt.scan(self.code, None, None)
        self.assertEqual(found["mode"], "new")
        self.assertEqual(found["agents"]["state"], "create")
        self.assertEqual(found["stack"]["state"], "current")
        self.assertFalse(found["complete"])

    def test_the_stack_is_read_from_a_rust_project_and_its_pin(self):
        self.rust_app()
        layers = stack.detect(self.code)
        self.assertEqual(layers["frontend"]["language"], "rust")
        self.assertEqual(layers["frontend"]["framework"], "gpui")
        self.assertEqual(layers["frontend"]["version"], "1.83")
        found = adopt.scan(self.code, None, None)
        self.assertEqual(found["mode"], "adopt")
        self.assertEqual(found["stack"]["state"], "create")
        self.assertEqual(found["stack"]["pins"], ["rust-toolchain.toml"])
        self.assertTrue(any("detect --write" in a for a in found["stack"]["actions"]))
        self.assertEqual(
            found["conventions"]["missing"],
            ["docs/conventions/rust.md", "docs/conventions/gpui.md"],
        )

    def test_a_recorded_stack_that_differs_from_the_code_goes_to_the_owner(self):
        self.rust_app()
        profile = {"layers": {"frontend": {"language": "rust", "framework": "egui"}}}
        found = adopt.scan(self.code, profile, None)["stack"]
        self.assertEqual(found["state"], "migrate")
        self.assertIn("frontend.framework: code says gpui, the stack says egui", found["differs"])
        locked = {**profile, "locked": {"hash": "sha256:x"}}
        locked["layers"]["frontend"]["framework"] = "gpui"
        self.assertEqual(adopt.scan(self.code, locked, None)["stack"]["state"], "current")

    def test_an_old_agents_file_is_migrated_action_by_action(self):
        self.rust_app()
        self.put("AGENTS.md", OLD_AGENTS)
        self.put("CLAUDE.md")
        found = adopt.scan(self.code, None, None)["agents"]
        self.assertEqual(found["state"], "migrate")
        text = "\n".join(found["actions"])
        for part in (
            "each rule in one place",
            "'Principles adapted from somewhere.'",
            "'## Stack (locked sha256:abc)'",
            "specification tool",
            "docs/conventions/rust.md",
            "CLAUDE.md",
        ):
            self.assertIn(part, text)

    def test_rules_in_another_tools_file_are_merged_into_a_new_agents_file(self):
        self.put("CLAUDE.md")
        found = adopt.scan(self.code, None, None)["agents"]
        self.assertEqual(found["state"], "merge")
        self.assertIn("carry over the rules of CLAUDE.md", found["actions"][0])

    def test_a_current_agents_file_needs_nothing(self):
        tooling = foundation.default_tooling(None)
        self.put("AGENTS.md", filled(foundation.agents_md(tooling, "Demo")))
        self.assertEqual(adopt.scan(self.code, None, None)["agents"]["state"], "current")

    def test_an_old_design_set_is_migrated_and_a_missing_one_reads_the_code(self):
        self.rust_app()
        self.put("tailwind.config.js")
        found = adopt.scan(self.code, None, None)["design"]
        self.assertEqual(found["state"], "create")
        self.assertIn("tailwind.config.js", found["actions"][0])
        self.put("DESIGN.md", OLD_DESIGN)
        self.put("docs/design/components/button.md", OLD_BUTTON)
        found = adopt.scan(self.code, None, None)["design"]
        self.assertEqual((found["state"], found["components"]), ("migrate", 1))
        self.assertGreater(found["findings"], 0)
        self.assertIn("keep every token", found["actions"][0])

    def test_a_codebase_with_no_user_interface_has_no_design_concern(self):
        self.put("go.mod", "module demo\n\ngo 1.22\n")
        self.assertEqual(adopt.scan(self.code, None, None)["design"]["state"], "none")

    def test_existing_rule_documents_are_carried_over_first(self):
        self.rust_app()
        self.put("CONTRIBUTING.md")
        found = adopt.scan(self.code, None, None)["conventions"]
        self.assertEqual(found["other"], ["CONTRIBUTING.md"])
        self.assertTrue(any("keep the rules already written" in a for a in found["actions"]))

    def test_the_record_takes_the_state_that_needs_the_most_work(self):
        self.rust_app()
        self.put("AGENTS.md", OLD_AGENTS)
        first = adopt.scan(self.code, None, None)
        second = adopt.scan(self.code / "src", None, None)
        kept = adopt.record([first, second], "2026-12-04")
        self.assertEqual((kept["mode"], kept["scanned"]), ("adopt", "2026-12-04"))
        self.assertEqual(kept["agents"], "migrate")

    def test_the_feature_adopts_instead_of_replacing(self):
        self.rust_app()
        self.put("AGENTS.md", OLD_AGENTS)
        self.put("Makefile", "check:\n\tcargo test\n")
        self.put("CONTRIBUTING.md")
        self.put("DESIGN.md", OLD_DESIGN)
        self.put("docs/design/components/button.md", OLD_BUTTON)
        profile = {"layers": stack.detect(self.code)}
        tooling = {**foundation.default_tooling(profile), "design": "per-feature"}
        found = adopt.summary([adopt.scan(self.code, profile, tooling, ui=True)])
        targets = convention.targets(profile, tooling)
        feature_doc = foundation.feature_sections(tooling, None, "000", targets, existing=found)
        self.assertIn(
            "This is an existing codebase: nothing that works is replaced", feature_doc["Context"]
        )
        self.assertIn("the ones the code already pins", feature_doc["Context"])
        for title in (
            "What already works keeps working",
            "The stack is the one the code already uses",
            "The existing agent rules are brought up to date",
            "The existing design documents give way to the confirmed design set",
            "Existing coding rules are carried over first",
        ):
            self.assertIn(title, feature_doc["Acceptance criteria"])
        plain = foundation.feature_sections(tooling, None, "000", targets)
        self.assertNotIn("keeps working", plain["Acceptance criteria"])
        self.assertNotIn("rust.md", plain["Context"].split("Coverage")[0])


if __name__ == "__main__":
    unittest.main()
