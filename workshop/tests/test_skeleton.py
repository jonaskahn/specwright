"""The skeleton per app: kinds, questions, answers, screen map, feature, ordering."""

import tempfile
import unittest
from pathlib import Path

from kitlib import groups, paths, skeleton, workspace

PROFILE = {
    "layers": {
        "frontend": {"language": "typescript", "framework": "next"},
        "backend": {"language": "python", "framework": "fastapi"},
        "data": {"language": "sql", "framework": "postgres"},
    }
}


class KindTests(unittest.TestCase):
    def test_each_app_layer_gets_a_kind(self):
        self.assertEqual(skeleton.apps(PROFILE), {"frontend": "web", "backend": "api"})
        self.assertEqual(skeleton.kind_of("frontend", {"framework": "tauri"}), "desktop")
        self.assertEqual(skeleton.kind_of("mobile", {"framework": "flutter"}), "mobile")
        self.assertEqual(skeleton.kind_of("backend", {"framework": "typer"}), "cli")
        self.assertEqual(skeleton.kind_of("backend", {"framework": "celery"}), "worker")

    def test_questions_cover_every_app_in_batches_of_five(self):
        qs = skeleton.questions(PROFILE)
        self.assertEqual(qs[0]["key"], "skeleton")
        self.assertEqual(
            [q["key"] for q in qs[1:]],
            ["kind:frontend", "items:frontend", "kind:backend", "items:backend"],
        )
        for batch in {q["batch"] for q in qs}:
            self.assertLessEqual(sum(q["batch"] == batch for q in qs), 5)
        items = qs[2]
        self.assertTrue(items["multi"])
        self.assertIn(
            "layout: shared layout: header, main navigation, content area", items["options"]
        )

    def test_answers_are_checked_and_saved(self):
        data = {"layers": PROFILE["layers"]}
        block = skeleton.set_answers(data, data, "yes")
        self.assertEqual(block["apps"]["frontend"]["items"], skeleton.core_items("web"))
        skeleton.set_answers(data, data, app="backend", kind="cli")
        self.assertEqual(data["skeleton"]["apps"]["backend"]["items"], skeleton.core_items("cli"))
        skeleton.set_answers(data, data, app="frontend", items=["navigation", "layout"])
        self.assertEqual(data["skeleton"]["apps"]["frontend"]["items"], ["layout", "navigation"])
        with self.assertRaises(skeleton.SkeletonError):
            skeleton.set_answers(data, data, app="frontend", items=["teleport"])
        with self.assertRaises(skeleton.SkeletonError):
            skeleton.set_answers(data, data, app="data")
        self.assertEqual(
            skeleton.reserve_items(data),
            [
                "Web app skeleton (frontend)|skeleton-frontend",
                "Command-line skeleton (backend)|skeleton-backend",
            ],
        )
        skeleton.set_answers(data, data, app="frontend", feature="FEAT-001")
        self.assertEqual(len(skeleton.reserve_items(data)), 1)


class ScreenMapTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / skeleton.SCREEN_MAP

    def write(self, *rows):
        head = "| " + " | ".join(skeleton.SCREEN_COLUMNS) + " |\n"
        sep = "| " + " | ".join("---" for _ in skeleton.SCREEN_COLUMNS) + " |\n"
        self.path.write_text("# Screen map\n\n" + head + sep + "".join(rows))

    def test_the_template_is_not_done_yet(self):
        self.path.write_text(skeleton.screen_map_template("web"))
        self.assertIn(
            "<Home>: a <placeholder> is still in the row", skeleton.check_screen_map(self.path)
        )

    def test_every_screen_is_reachable_from_the_start(self):
        self.write(
            "| Home | / | start | m1 | no | FEAT-003 | none |\n",
            "| Cart | /cart | Home | m1 | no | FEAT-003 | none |\n",
            "| Pay | /pay | Cart | m2 | yes | FEAT-004 | ASSET-001 |\n",
        )
        self.assertEqual(skeleton.check_screen_map(self.path, ["m1", "m2"]), [])
        self.write(
            "| Home | / | start | m1 | no | | none |\n",
            "| Lost | /lost | Ghost | m1 | maybe | | none |\n",
            "| Twin | / | Home | m9 | no | | none |\n",
        )
        problems = skeleton.check_screen_map(self.path, ["m1"])
        for expected in (
            "Lost: Signed in is yes or no",
            "Lost: reached from Ghost, which is not in the map",
            "Lost: cannot be reached from the start screen",
            "Twin: route / is also Home's",
            "Twin: milestone m9 is not a project milestone",
        ):
            self.assertIn(expected, problems)


class FeatureTests(unittest.TestCase):
    def test_a_feature_per_app_with_testable_criteria(self):
        entry = {"kind": "web", "items": ["layout", "navigation", "auth-boundary"]}
        screens = [
            {
                "Screen": "Home",
                "Route": "/",
                "Reached from": "start",
                "Milestone": "m1",
                "Signed in": "no",
            }
        ]
        s = skeleton.feature_sections(
            "frontend", entry, "FEAT-001", screens, {"tool": "playwright"}, "FEAT-000"
        )
        acs = s["Acceptance criteria"]
        self.assertEqual(acs.count("### AC-001-"), 5, "3 items, the placeholders, the smoke test")
        self.assertIn("Every screen of the screen map exists as a placeholder", acs)
        self.assertIn("| Home | / | start | m1 | no |", s["UI/UX"])
        self.assertIn("Real sign-in — reason: a business feature", s["Out of scope"])
        self.assertIn("404 and error pages — reason: added by the first feature", s["Out of scope"])
        self.assertIn("Built on FEAT-000", s["Context"])
        api = skeleton.feature_sections("backend", {"kind": "api", "items": ["health"]}, "FEAT-002")
        self.assertNotIn("AGENTS.md", api["Acceptance criteria"])
        ruled = skeleton.feature_sections(
            "backend", {"kind": "api", "items": ["health"]}, "FEAT-002", agents=True
        )["Acceptance criteria"]
        self.assertIn("### AC-002-2 — `AGENTS.md` matches the code", ruled)
        self.assertIn("### AC-002-3 — The change map names every shared part", ruled)
        self.assertEqual(api["UI/UX"], "None — this app has no user interface.")
        self.assertNotIn("FEAT-000", api["Context"] + api["Dependencies and relations"])

    def test_the_change_map_fits_the_kind_of_app(self):
        for kind in skeleton.KINDS:
            with self.subTest(kind):
                text = skeleton.feature_sections(
                    "backend", {"kind": kind, "items": []}, "FEAT-002", agents=True
                )["Acceptance criteria"]
                self.assertEqual("The change map names" in text, kind != "library")

    def test_task_layers_name_the_skeletons_a_feature_waits_for(self):
        text = "### TASK-003-1 — [frontend] Cart page\n### TASK-003-2 — [backend] Cart API\n"
        self.assertEqual(skeleton.layers_of_tasks(text), {"frontend", "backend"})


class OrderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve() / ".specwright"
        workspace.init(self.base, "flat", "SHOP", "Shop")

    def test_the_foundation_group_always_comes_first(self):
        groups.ensure(self.base, "checkout")
        groups.ensure(self.base, paths.FOUNDATION_GROUP)
        groups.ensure(self.base, "admin")
        self.assertEqual(groups.names(self.base)[:2], ["foundation", "checkout"])
        self.assertEqual(groups.names(self.base)[-1], "admin")


class ReserveTests(unittest.TestCase):
    """The skeletons are reserved with the foundation: FEAT-001 … before any business feature."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve() / ".specwright"
        workspace.init(self.base, "flat", "SHOP", "Shop")

    def test_reserved_skeletons_are_found_by_their_alias(self):
        import io
        from contextlib import redirect_stdout

        from tests.test_generated_features import record_cli

        data = {"layers": PROFILE["layers"]}
        skeleton.set_answers(data, data, "yes")
        items = skeleton.reserve_items(data, self.base)
        self.assertEqual(len(items), 2)
        argv = ["accept-split", "--group", skeleton.GROUP, "--by", "human"]
        for item in items:
            argv += ["--item", item]
        with redirect_stdout(io.StringIO()):
            self.assertEqual(record_cli.main([*argv, "--cwd", str(self.base)]), 0)
        self.assertEqual(
            skeleton.reserved(self.base), {"frontend": "FEAT-001", "backend": "FEAT-002"}
        )
        self.assertEqual(skeleton.reserve_items(data, self.base), [])
        self.assertEqual(paths.group_of(self.base, "FEAT-001"), "foundation")
        # sw-craft asks whether to write them now or later; nothing waits for the answer.
        pending = skeleton.foundation_pending(self.base)
        self.assertEqual(
            [(p["feature"], p["state"]) for p in pending],
            [("FEAT-002", "reserved"), ("FEAT-001", "reserved")],
        )
        doc = paths.feature_doc(self.base, "FEAT-001")
        doc.parent.mkdir(parents=True, exist_ok=True)
        doc.write_text("---\nid: FEAT-001\nkind: skeleton\napp: frontend\nstatus: done\n---\n")
        self.assertEqual(
            [p["feature"] for p in skeleton.foundation_pending(self.base)], ["FEAT-002"]
        )


class BuiltTests(unittest.TestCase):
    """Whose code is there, so the folders `AGENTS.md` names must be too."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve() / ".specwright"
        workspace.init(self.base, "flat", "SHOP", "Shop")

    def feature(self, feat, front, tasks=""):
        doc = self.base / f"work/general/{feat}/{feat}.feature.md"
        doc.parent.mkdir(parents=True, exist_ok=True)
        doc.write_text(f"---\nid: {feat}\n{front}\n---\n\n# F\n\n## Tasks\n\n{tasks}\n")

    def test_the_checked_feature_and_the_done_ones(self):
        self.feature("FEAT-000", "status: done")
        self.assertEqual(skeleton.built_layers(self.base, "FEAT-000"), set())
        self.feature("FEAT-001", "kind: skeleton\napp: backend\nstatus: accepted")
        self.assertEqual(skeleton.built_layers(self.base), set())
        self.assertEqual(skeleton.built_layers(self.base, "FEAT-001"), {"backend"})
        self.feature("FEAT-001", "kind: skeleton\napp: backend\nstatus: done")
        self.assertEqual(skeleton.built_layers(self.base), {"backend"})

    def test_without_a_skeleton_the_first_business_feature_counts(self):
        self.feature("FEAT-002", "status: done", "### TASK-002-1 — [mobile] Cart\n")
        self.assertEqual(skeleton.built_layers(self.base), {"mobile"})
        self.feature("FEAT-003", "status: shipped")
        self.assertEqual(skeleton.built_layers(self.base), {"mobile", "*"})


class DesignTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    def test_no_design_keeps_the_thin_core(self):
        found = skeleton.design_of(self.base)
        self.assertFalse(found["has"])
        self.assertEqual(skeleton.core_items("web", found), skeleton.core_items("web"))
        self.assertNotIn("components", skeleton.core_items("web"))

    def test_component_files_make_theme_components_and_catalogue_core(self):
        out = paths.design_set_dir(self.base)
        (out / "docs/design/components").mkdir(parents=True)
        (out / "DESIGN.md").write_text("---\nname: Shop\n---\n# Shop\n")
        (out / "docs/design/components/button.md").write_text("# Button\n")
        found = skeleton.design_of(self.base)
        self.assertEqual((found["components"], found["tokens"]), (["button"], True))
        for kind in skeleton.UI_KINDS:
            self.assertTrue(set(skeleton.DESIGN_CORE) <= set(skeleton.core_items(kind, found)))
        self.assertEqual(skeleton.core_items("api", found), skeleton.core_items("api"))
        qs = skeleton.questions(PROFILE, None, found)
        self.assertIn("1 component file(s)", qs[2]["q"])

    def test_a_named_skill_with_or_without_library_files(self):
        tooling = {"design_skill": "design-engine"}
        out = paths.design_set_dir(self.base)
        out.mkdir(parents=True, exist_ok=True)
        (out / "DESIGN.md").write_text(
            "---\nname: Shop\ncolors:\n  primary: '#000'\n---\n\n## Components\n\n"
            "| component | file | source | status |\n|---|---|---|---|\n"
            "| button | — | none | designed |\n\n## Screens\n\n"
            "| screen | file | source | status |\n|---|---|---|---|\n| Home | — | / | designed |\n"
        )
        entry = {"kind": "web", "items": ["layout", "components"]}
        found = skeleton.design_of(self.base, tooling=tooling)
        self.assertEqual((found["components"], found["screens"]), (["button"], ["Home"]))
        self.assertTrue(found["has"])
        self.assertIsNone(found["library"])
        text = "\n".join(skeleton.feature_sections("web", entry, "FEAT-001", design=found).values())
        self.assertIn("1 components in `DESIGN.md` (button)", text)
        self.assertNotIn("docs/design", text)
        # The full edition: the files are read, and the feature names their real folder.
        (out / "docs/designs/components").mkdir(parents=True)
        (out / "docs/designs/components/card.md").write_text("# Card\n")
        found = skeleton.design_of(self.base, tooling=tooling)
        self.assertEqual((found["components"], found["library"]), (["card"], "docs/designs"))
        text = "\n".join(skeleton.feature_sections("web", entry, "FEAT-001", design=found).values())
        self.assertIn("`docs/designs/components/`", text)
        self.assertNotIn("docs/design/", text)

    def test_the_draft_adds_design_items_once_and_respects_the_owner(self):
        found = {"has": True}
        entry = {"kind": "web", "items": ["layout"]}
        self.assertEqual(skeleton.design_additions(entry, found), list(skeleton.DESIGN_CORE))
        entry["items"] = ["layout"]
        self.assertEqual(skeleton.design_additions(entry, found), [])
        data = {"layers": PROFILE["layers"]}
        skeleton.set_answers(data, data, app="frontend", items=["layout"])
        chosen = data["skeleton"]["apps"]["frontend"]
        self.assertEqual(skeleton.design_additions(chosen, found), [])
        self.assertEqual(chosen["items"], ["layout"])
