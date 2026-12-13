"""A freshly drafted foundation or skeleton feature passes the review lint and the readiness check.

The only hand edit allowed is real content: here, the rows of the screen map.
"""

import importlib.util
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import foundation, paths, review, skeleton, stack, workspace
from tests.support import put
from tests.test_design import BUTTON, CHECKOUT, DESIGN

ROOT = Path(__file__).resolve().parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    # Registered before it runs: a dataclass looks its module up in sys.modules (Python 3.12+).
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


foundation_cli = _load("foundation_for_drafts", "skills/_shared/scripts/foundation.py")
skeleton_cli = _load("skeleton_for_drafts", "skills/_shared/scripts/skeleton.py")
record_cli = _load("record_for_drafts", "skills/_shared/scripts/record.py")
store_cli = _load("store_for_drafts", "skills/_shared/scripts/store.py")
sw_lint = _load("lint_for_drafts", "skills/_shared/scripts/sw_lint.py")

SCREENS = "| Home | /home | start | m1 | no | none | none |\n"


class GeneratedFeatureTests(unittest.TestCase):
    def project(self, layers):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / ".specwright"
        workspace.init(self.root, "flat", "APP", "App", governance={"signoff": "optional"})
        stack.save(stack.path_for(self.root, "APP"), {**stack.empty(), "layers": layers})

    def run_cli(self, module, *argv, cwd=True):
        out, err = io.StringIO(), io.StringIO()
        where = ["--cwd", str(self.root)] if cwd else ["--root", str(self.root)]
        with redirect_stdout(out), redirect_stderr(err):
            code = module.main([*argv, *where])
        self.assertEqual(code, 0, f"{argv}: {out.getvalue()}{err.getvalue()}")

    def draft_foundation(self, design):
        self.run_cli(foundation_cli, "set", "--defaults")
        if design:
            self.run_cli(foundation_cli, "set", "--design", design)
        self.run_cli(record_cli, "accept-split", "--foundation")
        self.run_cli(foundation_cli, "draft", "--feat", "FEAT-000")

    def draft_skeleton(self, layer, kind, items, group="foundation"):
        self.run_cli(skeleton_cli, "set", "--yes")
        self.run_cli(skeleton_cli, "set", "--app", layer, "--kind", kind)
        if items is not None:
            self.run_cli(skeleton_cli, "set", "--app", layer, "--items", ",".join(items))
        title = skeleton.KINDS[kind]["title"]
        self.run_cli(
            record_cli, "accept-split", "--group", group, "--item", f"{title}|skeleton-{layer}"
        )
        self.run_cli(skeleton_cli, "draft", "--app", layer, "--feat", "FEAT-001")
        if kind in skeleton.UI_KINDS:
            screen_map = paths.feature_doc(self.root, "FEAT-001").parent / skeleton.SCREEN_MAP
            head = screen_map.read_text(encoding="utf-8").split("| <Home>")[0]
            screen_map.write_text(head + SCREENS, encoding="utf-8")
            self.run_cli(skeleton_cli, "draft", "--app", layer, "--feat", "FEAT-001")

    def lint(self):
        _, data = sw_lint.run(self.root, "review")
        return [f for f in data["findings"] if f["sev"] == "error" and not f["waiver"]]

    def assert_ready(self, *feats):
        self.assertEqual(self.lint(), [])
        for feat in feats:
            feature_doc = paths.feature_doc(self.root, feat)
            review.accept(feature_doc, f"APP:{feat}", self.root / workspace.FLAT_MANIFEST)

    def test_desktop_foundation_and_skeleton_are_ready_as_drafted(self):
        self.project({"frontend": {"language": "rust", "framework": "gpui"}})
        self.draft_foundation("per-feature")
        # Real content: the design values the owner confirms.
        out = paths.foundation_dir(self.root, "FEAT-000")
        put(out / "DESIGN.md", DESIGN)
        put(out / "docs/design/components/button.md", BUTTON)
        put(out / "docs/design/screens/checkout.md", CHECKOUT)
        put(out / "docs/design/screens/images/asset-001.png", "png")
        self.draft_skeleton("frontend", "desktop", skeleton.core_items("desktop"))
        self.assert_ready("FEAT-000", "FEAT-001")

    def test_design_documents_are_not_read_as_specification_records(self):
        self.project({"frontend": {"language": "rust", "framework": "gpui"}})
        self.draft_foundation("per-feature")
        for kind, name in (("--component", "button"), ("--screen", "home")):
            self.run_cli(foundation_cli, "design-new", kind, name, "--feat", "FEAT-000")
        found = {(f["rule"], f["path"]) for f in self.lint()}
        # The unfilled values still block, as findings of the feature (L-084), not as records.
        self.assertEqual(found, {("L-084", "work/foundation/FEAT-000/FEAT-000.feature.md")})

    def test_a_foundation_without_design_documents_is_ready_as_drafted(self):
        self.project({"backend": {"language": "python", "framework": "fastapi"}})
        self.draft_foundation(None)
        self.assert_ready("FEAT-000")

    def test_every_skeleton_kind_is_ready_as_drafted(self):
        for kind, spec in skeleton.KINDS.items():
            every = [item[0] for item in spec["items"]]
            for items in (every, [i for i in every if i != "auth-boundary"][:2]):
                with self.subTest(kind=kind, items=items):
                    self.project({"backend": {"language": "python"}})
                    self.draft_skeleton("backend", kind, items)
                    self.assert_ready("FEAT-001")

    def test_a_desktop_skeleton_measures_start_up_without_a_health_check(self):
        for kind, health in (("desktop", False), ("api", True)):
            entry = {"kind": kind, "items": skeleton.core_items(kind)}
            nfr = skeleton.feature_sections("backend", entry, "FEAT-001")["Non-functional"]
            self.assertEqual("/health" in nfr, health, nfr)
            self.assertEqual("30 s" in nfr, health, nfr)

    def test_the_rust_gate_installs_its_coverage_tool_and_runs_the_tests_once(self):
        tooling = foundation.default_tooling({"layers": {"backend": {"language": "rust"}}})
        cmds = foundation.commands(tooling)["backend"]
        self.assertIn("cargo install cargo-llvm-cov --locked", cmds["setup"])
        self.assertIn("rustup component add llvm-tools-preview", cmds["setup"])
        self.assertIn("cargo llvm-cov --workspace --locked --fail-under-lines 80", cmds["test"])
        # The only plain `cargo test` left is the doctest run, which llvm-cov skips.
        self.assertEqual(cmds["test"].count("cargo test"), 1)
        self.assertIn("cargo test --workspace --locked --doc", cmds["test"])
        acs = foundation.feature_sections(tooling, None, "000")["Acceptance criteria"]
        self.assertIn("`cargo-llvm-cov` when it is missing", acs)

    def test_convention_rules_are_not_listed_as_things_to_avoid(self):
        text = foundation.convention_md(
            {"slug": "rust", "name": "rust", "kind": "language", "language": "rust"}
        )
        rules = text.split("## Rules\n")[1].split("\n## ")[0]
        avoid = text.split("## Do not\n")[1]
        for rule in foundation.clean_code("rust"):
            self.assertIn(rule, rules)
            self.assertNotIn(rule, avoid)
        self.assertIn("UNKNOWN", avoid)

    def test_review_does_not_ask_for_a_business_objective(self):
        self.project({"backend": {"language": "python"}})
        self.draft_skeleton("backend", "api", skeleton.core_items("api"))
        feature_doc = paths.feature_doc(self.root, "FEAT-001")
        feature_doc.write_text(
            feature_doc.read_text(encoding="utf-8").replace("kind: skeleton\n", "")
        )
        self.assertEqual(self.lint(), [])
        try:
            review.accept(feature_doc, "APP:FEAT-001", self.root / workspace.FLAT_MANIFEST)
        except review.ApprovalError as exc:
            self.assertNotIn("business objective", str(exc))

    def design_with_mockup(self):
        """The foundation's design set plus 1 mockup stored as an asset, as intake does."""
        out = paths.foundation_dir(self.root, "FEAT-000")
        put(out / "DESIGN.md", DESIGN)
        put(out / "docs/design/components/button.md", BUTTON)
        put(out / "docs/design/screens/checkout.md", CHECKOUT)
        put(out / "docs/design/screens/images/asset-001.png", "png")
        picture = self.root.parent / "home.png"
        picture.write_bytes(b"\x89PNG fake")
        self.run_cli(store_cli, "--kind", "mockup", "--source", str(picture), cwd=False)

    def test_a_ui_skeleton_is_built_close_to_the_design_and_its_mockups(self):
        self.project({"frontend": {"language": "typescript", "framework": "next"}})
        self.draft_foundation("per-feature")
        self.design_with_mockup()
        # The app's items were saved before the design arrived: the draft adds what it needs.
        self.run_cli(skeleton_cli, "set", "--yes")
        self.draft_skeleton("frontend", "web", None)
        feature_doc = paths.feature_doc(self.root, "FEAT-001").read_text(encoding="utf-8")
        for words in (
            "Shared components built from the design set",
            "the dev-only `catalogue` screen opens",
            "the shared layout that `DESIGN.md` describes and the mockups draw",
            "in the order its screen file in `docs/design/screens/` lists",
            "Each screen with a mockup matches it",
            "component files in `docs/design/components/` (button)",
            "- ASSET-001 — reference",
        ):
            self.assertIn(words, feature_doc)
        self.assertIn("assets: [ASSET-001]", feature_doc)
        self.assert_ready("FEAT-000", "FEAT-001")

    def test_an_owner_who_left_the_components_out_keeps_that_choice(self):
        self.project({"frontend": {"language": "typescript", "framework": "next"}})
        self.draft_foundation("per-feature")
        self.design_with_mockup()
        self.draft_skeleton("frontend", "web", ["layout", "navigation"])
        feature_doc = paths.feature_doc(self.root, "FEAT-001").read_text(encoding="utf-8")
        self.assertNotIn("dev-only `catalogue`", feature_doc)
        # The layout and the screens still follow the design; the mockup is still compared.
        self.assertIn("Each screen with a mockup matches it", feature_doc)
        self.assert_ready("FEAT-000", "FEAT-001")

    def test_a_skeleton_reserved_in_an_older_skeleton_group_still_drafts(self):
        # Workspaces from before the skeletons joined the foundation keep their own group.
        self.project({"backend": {"language": "python", "framework": "fastapi"}})
        self.draft_skeleton("backend", "api", skeleton.core_items("api"), group="skeleton")
        self.assertEqual(paths.group_of(self.root, "FEAT-001"), "skeleton")
        self.assert_ready("FEAT-001")


if __name__ == "__main__":
    unittest.main()
