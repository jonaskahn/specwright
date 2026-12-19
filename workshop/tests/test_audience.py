"""The audience setting: fusion stays as it was, agents presents less for people, same gates."""

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kitlib import audience, miniyaml, schema, workspace
from tests.support import put

ROOT = Path(__file__).resolve().parents[2]


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


debate = _load("audience_debate", "skills/sw-craft/scripts/debate.py")
lint = _load("audience_lint", "skills/_shared/scripts/sw_lint.py")
start = _load("audience_start", "skills/sw-start/scripts/start.py")

FEATURE = (ROOT / "workshop/fixtures/lint/illustration-draw.md").read_text()
IDEA = (
    "---\nid: IDEA-ward\ntype: idea\nscope: REF\ntitle: Ward rounds\naliases: []\n"
    "status: draft\n---\n## People\n\n- Ward nurse: checks every bed twice a shift\n"
)


def set_audience(base: Path, name: str) -> None:
    path = base / workspace.FLAT_MANIFEST
    data = miniyaml.loads(path.read_text()) if path.exists() else {"scope": "REF"}
    data.setdefault("governance", {})["audience"] = name
    path.write_text(miniyaml.dumps(data))


class ProfileTests(unittest.TestCase):
    def test_every_key_has_a_value_for_both_audiences(self):
        self.assertEqual(tuple(audience.PROFILES), schema.AUDIENCES)
        keys = {name: set(row) for name, row in audience.PROFILES.items()}
        self.assertEqual(keys["fusion"], keys["agents"])

    def test_fusion_is_the_default_and_turns_nothing_off(self):
        self.assertEqual(audience.DEFAULT, "fusion")
        self.assertEqual(audience.name_of({}), "fusion")
        self.assertEqual(audience.name_of({"governance": {"audience": "bogus"}}), "fusion")
        fusion = audience.profile_of("fusion")
        self.assertTrue(fusion["personas"])
        self.assertTrue(fusion["illustration_warning"])
        self.assertTrue(fusion["proof_offer"])
        self.assertEqual(fusion["lenses_not_suggested"], ())

    def test_a_folder_without_a_manifest_reads_as_fusion(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(audience.of(Path(tmp)), "fusion")


class SettingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / ".specwright"

    def test_a_new_workspace_is_fusion(self):
        workspace.init(self.root, "flat", "REF", "Refunds")
        self.assertEqual(workspace.governance(self.root, "REF")["audience"], "fusion")
        self.assertEqual(audience.of(workspace.scope_dir(self.root, "REF")), "fusion")

    def test_init_and_set_choose_agents_and_back(self):
        workspace.init(self.root, "flat", "REF", "Refunds", governance={"audience": "agents"})
        base = workspace.scope_dir(self.root, "REF")
        self.assertEqual(audience.profile(base)["audience"], "agents")
        workspace.set_governance(self.root, "REF", "audience", "fusion")
        self.assertEqual(audience.of(base), "fusion")
        with self.assertRaises(workspace.WorkspaceError):
            workspace.set_governance(self.root, "REF", "audience", "humans")

    def test_the_cli_sets_the_audience(self):
        workspace.init(self.root, "flat", "REF", "Refunds")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = workspace.main(
                ["governance", "set", "audience", "agents", "--cwd", str(self.root)]
            )
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())["audience"], "agents")

    def test_init_flag(self):
        with contextlib.redirect_stdout(io.StringIO()):
            code = workspace.main(
                [
                    "init",
                    "--root",
                    str(self.root),
                    "--mode",
                    "flat",
                    "--scope",
                    "REF",
                    "--name",
                    "Refunds",
                    "--audience",
                    "agents",
                ]
            )
        self.assertEqual(code, 0)
        self.assertEqual(workspace.governance(self.root, "REF")["audience"], "agents")

    def test_a_change_keeps_a_key_this_kit_does_not_know(self):
        workspace.init(self.root, "flat", "REF", "Refunds")
        path = workspace.scope_dir(self.root, "REF") / workspace.FLAT_MANIFEST
        data = miniyaml.loads(path.read_text())
        data["governance"]["later_setting"] = "on"
        path.write_text(miniyaml.dumps(data))
        workspace.set_governance(self.root, "REF", "depth", "light")
        stored = miniyaml.loads(path.read_text())["governance"]
        self.assertEqual(stored["later_setting"], "on")
        self.assertEqual(stored["depth"], "light")
        self.assertNotIn("later_setting", workspace.governance(self.root, "REF"))


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        put(self.base / "analysis/ideas/IDEA-ward.md", IDEA)
        fresh = mock.patch.object(debate.purpose, "status", return_value="fresh")
        fresh.start()
        self.addCleanup(fresh.stop)

    def test_fusion_offers_personas_from_the_agreed_brief(self):
        persons = debate.people(self.base, {"idea": "IDEA-ward"})
        self.assertIn("persona:ward-nurse", persons)

    def test_agents_reviews_without_personas(self):
        set_audience(self.base, "agents")
        self.assertEqual(debate.people(self.base, {"idea": "IDEA-ward"}), {})
        with self.assertRaisesRegex(ValueError, "agents audience"):
            debate.check_lenses(["persona:ward-nurse"], {})
        self.assertEqual(debate.check_lenses(["experience"], {}), ["experience"])

    def test_agents_does_not_suggest_the_experience_lens(self):
        feature = FEATURE + "\nThe form shows an empty state on the mobile screen.\n"
        put(self.base / "work/general/FEAT-001/FEAT-001.feature.md", feature)
        fusion = [row["lens"] for row in debate.lenses(self.base, "FEAT-001")["suggested"]]
        self.assertIn("experience", fusion)
        set_audience(self.base, "agents")
        agents = debate.lenses(self.base, "FEAT-001")
        self.assertNotIn("experience", [row["lens"] for row in agents["suggested"]])
        self.assertNotIn("experience", [row["lens"] for row in agents["also_seen"]])
        self.assertIn("experience", agents["available"])


class LintTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name) / ".specwright"
        self.base.mkdir()

    def rules(self):
        document = lint.Doc.from_text("work/general/FEAT-001/FEAT-001.feature.md", FEATURE)
        ctx = lint.Context(self.base, docs=[document], gate="review")
        return {f.rule for f in lint.lint_document(document, ctx)}

    def test_the_illustration_warning_is_fusion_only(self):
        self.assertIn("L-064", self.rules())
        set_audience(self.base, "agents")
        self.assertNotIn("L-064", self.rules())


class StartTests(unittest.TestCase):
    def test_intake_asks_the_audience(self):
        source = (ROOT / "skills/sw-start/scripts/start.py").read_text()
        self.assertIn("Who is the spec presented for?", source)
        self.assertIn("workspace.py governance set audience fusion|agents", source)

    def test_the_capability_card_drops_proof_only_when_every_project_is_agents(self):
        data = {"kit_version": "x", "scopes_state": []}
        base = {"scope": "REF", "feats": {}, "work": {}}
        fusion = start.brief({**data, "scopes_state": [{**base, "audience": "fusion"}]})
        agents = start.brief({**data, "scopes_state": [{**base, "audience": "agents"}]})
        mixed = start.brief(
            {**data, "scopes_state": [{**base, "audience": "agents"}, {**base, "scope": "API"}]}
        )
        self.assertTrue(any(line.startswith("- proof:") for line in fusion))
        self.assertFalse(any(line.startswith("- proof:") for line in agents))
        self.assertTrue(any(line.startswith("- proof:") for line in mixed))


if __name__ == "__main__":
    unittest.main()
