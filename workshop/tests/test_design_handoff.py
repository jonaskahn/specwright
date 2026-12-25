"""design_handoff.py: a brief out, a checked result back, the owner confirms or asks again."""

import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import designflow, hashing, schema, stack, workspace

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "design_handoff", ROOT / "skills/_shared/scripts/design_handoff.py"
)
handoff = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(handoff)

FIXTURE = ROOT / "workshop/fixtures/refund/after-spec"
SCREEN_MAP = """# Screen map

| Screen | Route | Reached from | Milestone | Signed in | Features | Mockup |
| --- | --- | --- | --- | --- | --- | --- |
| Home | / | start | m1 | no | FEAT-002 | none |
| Refund form | /refund | Home | m1 | yes | FEAT-001 | none |
"""


class HandoffTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / ".specwright"
        shutil.copytree(FIXTURE, self.root)
        (self.root / "work/general/FEAT-002/screen-map.md").write_text(SCREEN_MAP)
        self.doc = self.root / "work/general/FEAT-001/FEAT-001.feature.md"
        cols = schema.ASSET_REGISTRY_COLUMNS
        (self.root / ".metadata/asset-registry.md").write_text(
            "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
        )
        # The stack is not locked: the platform from the idea is all a brief needs.
        designflow.update(self.root, None, {"platforms": ["web"]})

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = handoff.main([*argv, "--cwd", str(self.root)])
        data = json.loads(out.getvalue()) if out.getvalue().strip() else None
        return code, data, err.getvalue()

    def choose(self, skill):
        home = workspace.find_root(self.root)
        path = stack.path_for(home, "REF")
        data = stack.load(path) or {}
        data.setdefault("tooling", {})["design_skill"] = skill
        stack.save(path, data)

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def test_no_brief_until_someone_is_chosen_to_draw(self):
        code, _, err = self.run_cli("brief", "--mode", "screens", "--feat", "FEAT-001")
        self.assertEqual(code, 1)
        self.assertIn("--design-skill", err)

    def test_the_brief_names_the_scope_paths_and_the_skill_mode(self):
        self.choose("design-engine")
        self.design_set()
        code, data, _ = self.run_cli("brief", "--mode", "screens", "--feat", "FEAT-001")
        self.assertEqual(code, 0)
        self.assertEqual(data["scope"], ["Refund form"])
        self.assertEqual(data["skill_mode"], "continue")
        self.assertIn("work/general/FEAT-001/design/**", data["allowed"])
        self.assertIn("work/general/FEAT-002/screen-map.md", data["context"])
        code, _, err = self.run_cli("brief", "--mode", "shell", "--feat", "FEAT-001")
        self.assertEqual(code, 1)
        code, data, _ = self.run_cli("brief", "--mode", "shell", "--feat", "FEAT-002")
        self.assertEqual(data["scope"], ["Home", "Refund form"])
        self.choose("self")
        code, data, _ = self.run_cli("brief", "--mode", "screens", "--feat", "FEAT-001")
        self.assertIsNone(data["skill_mode"])

    def test_a_good_result_registers_the_pictures_and_keeps_the_accept_fresh(self):
        self.choose("self")
        before = hashing.draft_hash(self.doc.read_text())
        self.assertEqual(self.run_cli("gate", "--feat", "FEAT-001", "--set", "plan")[0], 0)
        self.assertEqual(designflow.state(self.root, "FEAT-001")["design"], "pending")
        self.write("work/general/FEAT-001/design/refund-form.png", "png")
        self.write(
            "res.json",
            json.dumps(
                {
                    "status": "done",
                    "skill": "self",
                    "feature": "FEAT-001",
                    "pictures": [
                        {
                            "screen": "Refund form",
                            "path": "work/general/FEAT-001/design/refund-form.png",
                        }
                    ],
                    "questions": [],
                }
            ),
        )
        code, data, _ = self.run_cli(
            "result", "--feat", "FEAT-001", "--file", str(self.root / "res.json")
        )
        self.assertEqual(code, 0, data)
        self.assertEqual(len(data["mockups"]), 1)
        row = designflow.state(self.root, "FEAT-001")
        self.assertEqual((row["design"], row["mockups"]), ("drawn", data["mockups"]))
        self.assertEqual(hashing.draft_hash(self.doc.read_text()), before)
        self.assertEqual(self.run_cli("confirm", "--feat", "FEAT-001")[0], 0)
        self.assertEqual(designflow.state(self.root, "FEAT-001")["design"], "confirmed")

    def test_a_result_outside_its_paths_or_missing_a_screen_is_refused(self):
        self.write("work/general/FEAT-002/design/home.png", "png")
        self.write(
            "res.json",
            json.dumps(
                {
                    "status": "done",
                    "pictures": [
                        {"screen": "Home", "path": "work/general/FEAT-002/design/home.png"}
                    ],
                }
            ),
        )
        code, data, _ = self.run_cli(
            "result", "--feat", "FEAT-001", "--file", str(self.root / "res.json")
        )
        self.assertEqual(code, 1)
        self.assertTrue(any("outside the allowed" in f for f in data["findings"]), data)
        self.assertTrue(any("Refund form" in f for f in data["findings"]), data)
        self.assertIsNone(designflow.state(self.root, "FEAT-001")["design"])

    def test_a_result_the_named_skill_did_not_make_is_refused(self):
        self.choose("design-engine")
        self.write("work/general/FEAT-001/design/refund-form.png", "png")
        picture = {"screen": "Refund form", "path": "work/general/FEAT-001/design/refund-form.png"}
        for skill in (None, "self"):
            body = {"status": "done", "feature": "FEAT-001", "pictures": [picture]}
            if skill:
                body["skill"] = skill
            self.write("res.json", json.dumps(body))
            code, data, _ = self.run_cli(
                "result", "--feat", "FEAT-001", "--file", str(self.root / "res.json")
            )
            self.assertEqual(code, 1)
            self.assertTrue(any("design-engine must draw" in f for f in data["findings"]), data)
        self.assertIsNone(designflow.state(self.root, "FEAT-001")["design"])

    def test_a_named_skill_writes_its_library_and_builds_on_its_own_system(self):
        self.choose("design-engine")
        found = self.root / "design"
        # A hand-written DESIGN.md (no settings block) is no base for screens.
        self.write(
            "design/DESIGN.md", "---\nname: Shop\ncolors:\n  primary: '#000'\n---\n## Overview\n"
        )
        code, _, err = self.run_cli("brief", "--mode", "shell", "--feat", "FEAT-002")
        self.assertEqual(code, 1)
        self.assertIn("brief --mode system first", err)
        # The skill's own set: the brief opens its library and DESIGN.md to the run.
        (found / "DESIGN.md").write_text(
            "---\nname: Shop\ncolors:\n  primary: '#000'\nsettings:\n"
            "  status: confirmed 2026-12-20\n  library: docs/designs/\n---\n## Overview\n"
        )
        (found / "docs/designs/screens").mkdir(parents=True)
        code, data, _ = self.run_cli("brief", "--mode", "shell", "--feat", "FEAT-002")
        self.assertEqual(code, 0)
        rel = "design"
        self.assertIn(f"{rel}/DESIGN.md", data["allowed"])
        self.assertIn(f"{rel}/docs/designs/**", data["allowed"])
        self.assertEqual(data["design_set"]["root"], rel)
        self.assertIn("design-engine", data["rules"][0])
        self.assertIn("say_without_subagent", data)
        self.assertEqual(data["result"]["shape"]["skill"], "design-engine")

    def test_design_new_refuses_when_a_skill_draws(self):
        spec = importlib.util.spec_from_file_location(
            "foundation_cli", ROOT / "skills/_shared/scripts/foundation.py"
        )
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        self.choose("design-engine")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(
                [
                    "design-new",
                    "--component",
                    "button",
                    "--dir",
                    str(self.root / "x"),
                    "--cwd",
                    str(self.root),
                ]
            )
        self.assertEqual(code, 1, err.getvalue())
        self.assertIn("design_handoff.py brief", json.loads(out.getvalue())["next"])
        self.assertFalse((self.root / "x").exists())

    def test_a_redesign_keeps_the_owner_words_for_the_next_brief(self):
        self.choose("design-engine")
        self.design_set()
        self.assertEqual(self.run_cli("confirm", "--feat", "FEAT-001")[0], 1)
        code, data, _ = self.run_cli("redesign", "--feat", "FEAT-001", "--notes", "Bigger total")
        self.assertEqual(code, 0)
        self.assertIn("--depth", data["next"])
        # A small change or a new look: never guessed, so design-engine gets no brief yet.
        code, _, err = self.run_cli("brief", "--mode", "redesign", "--feat", "FEAT-001")
        self.assertEqual(code, 1)
        self.assertIn("--depth: keep", err)
        code, data, _ = self.run_cli(
            "redesign", "--feat", "FEAT-001", "--notes", "Bigger total", "--depth", "keep"
        )
        self.assertNotIn("next", data)
        code, data, _ = self.run_cli("brief", "--mode", "redesign", "--feat", "FEAT-001")
        self.assertEqual(code, 0)
        self.assertEqual((data["notes"], data["skill_mode"]), ("Bigger total", "tune"))
        _, data, _ = self.run_cli("status")
        self.assertEqual(data["features"][-1]["design"], "redesign")

    def design_set(self, status="confirmed 2026-12-20"):
        """The project design set, as design-engine writes it; no FEAT-000 anywhere."""
        self.write(
            "design/DESIGN.md",
            "---\nname: Shop\ncolors:\n  primary: '#000'\nsettings:\n"
            f"  status: {status}\n  library: docs/designs/\n---\n## Overview\n\n"
            "## Screens\n\n| Screen | Status |\n| --- | --- |\n| refund-form | designed |\n",
        )
        (self.root / "design/docs/designs/screens").mkdir(parents=True, exist_ok=True)
        return "design/docs/designs"

    CORE = """---
version: alpha
name: Shop
colors:
  primary: "#000000"
settings:
  status: {status}
  library: docs/designs/
---

## Overview
Direction: Quiet counter

Details: inline

## Components
| component | file | source | status |
|---|---|---|---|
| button | — | none | designed |
| old-toast | — | none | removed |

## Screens
| screen | file | source | status |
|---|---|---|---|
| Home | — | / | designed |
| Refund form | — | /refund | designed |
"""

    def core_set(self, status="confirmed 2026-12-20"):
        """The set as design-engine's core edition leaves it: DESIGN.md alone, no library."""
        self.write("design/DESIGN.md", self.CORE.format(status=status))

    def drawn(self, skill="design-engine", folder="work/general/FEAT-001/design"):
        """A done result for FEAT-001, with its picture and the handoff on disk."""
        self.write(f"{folder}/refund-form.html", "<html></html>")
        rel = "work/general/FEAT-001/design/handoff.md"
        self.write(rel, "# Handoff\n\n## 2. Final Prompt\n\nBuild the form.\n")
        picture = {"screen": "Refund form", "path": f"{folder}/refund-form.html"}
        return {
            "status": "done",
            "skill": skill,
            "mode": "screens",
            "feature": "FEAT-001",
            "pictures": [picture],
            "handoff": rel,
        }

    def check_result(self, body, *feat):
        self.write("res.json", json.dumps(body))
        code, out, _ = self.run_cli("result", *feat, "--file", str(self.root / "res.json"))
        return code, out

    def agents(self):
        workspace.set_governance(workspace.find_root(self.root), "REF", "audience", "agents")

    def test_the_brief_hands_the_skill_what_the_spec_already_decided(self):
        self.choose("design-engine")
        self.design_set()
        code, data, _ = self.run_cli("brief", "--mode", "screens", "--feat", "FEAT-001")
        self.assertEqual(code, 0)
        self.assertEqual(data["audience"], "fusion")
        self.assertIn("Refund form", data["request"])
        intent = data["intent"]
        self.assertEqual([c["id"] for c in intent["criteria"]], ["AC-001-1", "AC-001-2"])
        self.assertIn("Given order R100", intent["criteria"][0]["text"])
        self.assertEqual(intent["screens"][0]["route"], "/refund")
        self.assertEqual(intent["targets"], [{"platform": "web"}])
        self.assertIn("Out of scope", intent["sections"])
        self.assertNotIn("Non-functional", intent["sections"])  # it says None
        # A design-only run writes nothing unless asked: the brief asks, and names the handoff.
        self.assertIn("write every file", data["save"])
        self.assertEqual(
            data["result"]["shape"]["handoff"], "work/general/FEAT-001/design/handoff.md"
        )
        self.assertTrue(any("needs_input" in r for r in data["rules"]))
        self.assertIn("No spec IDs, story numbers or source paths in design files.", data["rules"])
        self.assertTrue(any("Keep the library by design-engine" in r for r in data["rules"]))

    def test_agents_screen_files_name_what_they_serve(self):
        self.choose("design-engine")
        library = self.design_set()
        self.agents()
        code, data, _ = self.run_cli("brief", "--mode", "screens", "--feat", "FEAT-001")
        self.assertEqual((code, data["audience"]), (0, "agents"))
        self.assertNotIn(
            "No spec IDs, story numbers or source paths in design files.", data["rules"]
        )
        self.assertTrue(any("Each screen file lists" in r for r in data["rules"]))
        self.write(f"{library}/screens/refund-form.md", "# Refund form\n\nServes AC-001-1.\n")
        body = self.drawn()
        self.write("res.json", json.dumps(body))
        code, out, _ = self.run_cli(
            "result", "--feat", "FEAT-001", "--file", str(self.root / "res.json")
        )
        self.assertEqual(code, 0, out)
        # Fusion keeps design files free of IDs, screen files included.
        workspace.set_governance(workspace.find_root(self.root), "REF", "audience", "fusion")
        designflow.update(self.root, "FEAT-001", {"design": "pending"})
        code, out, _ = self.run_cli(
            "result", "--feat", "FEAT-001", "--file", str(self.root / "res.json")
        )
        self.assertEqual(code, 1)
        self.assertTrue(any("specification item" in f for f in out["findings"]), out)

    def test_the_skill_turn_goes_to_the_owner_and_one_confirmation_is_enough(self):
        self.choose("design-engine")
        library = self.design_set(status="draft")
        _, data, _ = self.run_cli("brief", "--mode", "system")
        self.assertIsNone(data["feature"])
        self.assertIn("design/system/**", data["allowed"])
        self.assertEqual(data["skill_mode"], "continue (resume at the open turn)")
        # The skill stops at its pilot confirmation and hands the turn up.
        self.write(f"{library}/previews/refund-form.html", "<html></html>")
        preview = {"screen": "Refund form", "path": f"{library}/previews/refund-form.html"}
        ask = {
            "status": "needs_input",
            "skill": "design-engine",
            "mode": "system",
            "pictures": [preview],
            "questions": ["Confirm the pilot? Recommended: yes"],
        }
        self.write("res.json", json.dumps(ask))
        code, out, _ = self.run_cli("result", "--file", str(self.root / "res.json"))
        self.assertEqual(code, 0, out)
        self.assertEqual(out["previews"], [preview["path"]])
        self.assertIn("design_handoff.py answer", out["next"])
        code, out, _ = self.run_cli("answer", "--text", "Yes, keep the warm palette", "--confirms")
        self.assertEqual(code, 0)
        _, data, _ = self.run_cli("brief", "--mode", "system")
        self.assertEqual(data["answers"][0]["text"], "Yes, keep the warm palette")
        self.assertTrue(data["answers"][0]["confirms"])
        # The skill locks its set; the result needs no second confirmation.
        self.design_set()
        self.write("design/system/handoff.md", "# Handoff\n")
        done = {
            "status": "done",
            "skill": "design-engine",
            "mode": "system",
            "pictures": [preview],
            "handoff": "design/system/handoff.md",
            "checks": "gate 92/100, no open findings",
        }
        self.write("res.json", json.dumps(done))
        code, out, _ = self.run_cli("result", "--file", str(self.root / "res.json"))
        self.assertEqual(code, 0, out)
        self.assertEqual(out["design"], "confirmed")
        self.assertEqual(out["checks"], "gate 92/100, no open findings")
        self.assertEqual(designflow.state(self.root, None)["design"], "confirmed")
        self.assertEqual(designflow.answers(self.root, None), [])
        self.assertFalse((self.root / "work/foundation").exists())
        log = self.root / "design/system/answers-log.md"
        self.assertIn("warm palette", log.read_text())

    def test_without_a_confirming_answer_the_owner_still_confirms(self):
        self.choose("design-engine")
        self.design_set()
        self.run_cli("answer", "--feat", "FEAT-001", "--text", "Cards, not a table")
        self.write("res.json", json.dumps(self.drawn()))
        code, out, _ = self.run_cli(
            "result", "--feat", "FEAT-001", "--file", str(self.root / "res.json")
        )
        self.assertEqual((code, out["design"]), (0, "drawn"), out)

    def test_a_review_needs_no_pictures_and_changes_no_state(self):
        self.choose("design-engine")
        self.design_set()
        designflow.update(self.root, "FEAT-001", {"design": "confirmed"})
        body = {"status": "done", "skill": "design-engine", "mode": "review", "checks": "88/100"}
        self.write("res.json", json.dumps(body))
        code, out, _ = self.run_cli(
            "result", "--feat", "FEAT-001", "--file", str(self.root / "res.json")
        )
        self.assertEqual(code, 0, out)
        self.assertIn("a look at the drawing", out["next"])
        self.assertEqual(designflow.state(self.root, "FEAT-001")["design"], "confirmed")

    def test_a_gate_that_waits_says_to_draw_now(self):
        self.choose("design-engine")
        _, out, _ = self.run_cli("gate", "--feat", "FEAT-001", "--set", "plan")
        self.assertEqual(
            out["next"],
            "design_handoff.py brief --mode system first, then "
            "design_handoff.py brief --mode screens --feat FEAT-001",
        )
        self.design_set()
        designflow.update(self.root, "FEAT-001", {"design": "pending"})
        _, out, _ = self.run_cli("gate", "--feat", "FEAT-001", "--set", "plan")
        self.assertEqual(out["next"], "design_handoff.py brief --mode screens --feat FEAT-001")

    def test_the_design_set_needs_no_foundation_and_only_the_platform(self):
        self.choose("design-engine")
        code, _, err = self.run_cli("brief", "--mode", "system", "--feat", "FEAT-001")
        self.assertEqual(code, 1)
        self.assertIn("takes no --feat", err)
        designflow.update(self.root, None, {"platforms": []})
        code, _, err = self.run_cli("brief", "--mode", "system")
        self.assertEqual(code, 1)
        self.assertIn("--platform", err)
        code, data, _ = self.run_cli("brief", "--mode", "system", "--platform", "mobile")
        self.assertEqual(code, 0)
        self.assertEqual(data["intent"]["targets"], [{"platform": "mobile"}])
        self.assertEqual(data["design_set"]["root"], "design")
        self.assertEqual(data["result"]["path"], ".metadata/run/work/design-system.json")
        self.assertFalse((self.root / "work/foundation").exists())
        # Screens wait for the set, drawn and confirmed; a draft set is not enough.
        self.design_set(status="draft")
        code, _, err = self.run_cli("brief", "--mode", "screens", "--feat", "FEAT-001")
        self.assertEqual(code, 1)
        self.assertIn("not confirmed", err)

    def test_self_starts_the_set_from_a_skeleton(self):
        self.choose("self")
        code, data, _ = self.run_cli("brief", "--mode", "system")
        self.assertEqual(code, 0)
        self.assertIn("design/DESIGN.md", data["prepared"])
        self.assertIn("design/docs/design/**", data["allowed"])
        self.assertTrue((self.root / "design/DESIGN.md").is_file())

    def test_the_foundation_plan_waits_for_the_set_and_a_business_plan_does_not(self):
        self.write(
            "work/foundation/FEAT-000/FEAT-000.feature.md",
            "---\nid: FEAT-000\ntype: feature\nkind: foundation\ntitle: Foundation\n---\n# F\n",
        )
        tooling = {"design_skill": "design-engine"}
        self.assertIn("design set", designflow.build_waits(self.root, "FEAT-000", tooling))
        self.assertIsNone(designflow.build_waits(self.root, "FEAT-001", tooling))
        self.assertIsNone(designflow.build_waits(self.root, "FEAT-000", {"design": "none"}))
        designflow.update(self.root, None, {"design": "confirmed"})
        self.assertIsNone(designflow.build_waits(self.root, "FEAT-000", tooling))

    def test_an_accept_waits_for_the_set_and_never_for_the_foundation(self):
        designflow.update(self.root, "FEAT-001", {"design_gate": "accept", "design": "confirmed"})
        self.assertIn("design set", designflow.waits(self.root, "FEAT-001", "accept"))
        designflow.update(self.root, None, {"design": "confirmed"})
        self.assertIsNone(designflow.waits(self.root, "FEAT-001", "accept"))
        self.assertFalse((self.root / "work/foundation").exists())

    # ---- design-engine, core and full editions ------------------------------------------

    def test_a_core_set_carries_a_feature_from_brief_to_confirmed(self):
        self.choose("design-engine")
        self.core_set()
        feat = ("--feat", "FEAT-001")
        code, data, err = self.run_cli("brief", "--mode", "screens", *feat)
        self.assertEqual(code, 0, err)
        previews = f"{data['design_set']['library']}/previews"
        self.assertEqual(previews, "design/docs/designs/previews")
        code, out = self.check_result(self.drawn(folder=previews), *feat)
        self.assertEqual((code, out["findings"]), (0, []))
        self.assertEqual(self.run_cli("confirm", *feat)[0], 0)
        # Core may also put its previews beside DESIGN.md.
        code, out = self.check_result(self.drawn(folder="design/previews"), *feat)
        self.assertEqual((code, out["findings"]), (0, []))

    def test_a_full_set_passes_the_same_way(self):
        self.choose("design-engine")
        library = self.design_set()
        self.write(f"{library}/components/button.md", "# Button\n")
        self.write(f"{library}/screens/refund-form.md", "# Refund form\n")
        body = self.drawn(folder=f"{library}/previews")
        body["library"] = [{"path": f"{library}/screens/refund-form.md", "status": "designed"}]
        code, out = self.check_result(body, "--feat", "FEAT-001")
        self.assertEqual((code, out["findings"]), (0, []))

    def test_the_brief_names_the_outputs_and_where_they_go(self):
        self.choose("design-engine")
        self.core_set()
        feat = ("--feat", "FEAT-001")
        _, data, _ = self.run_cli("brief", "--mode", "screens", *feat)
        self.assertEqual(data["outputs"]["want"], ["mockup", "prompt", "docs"])
        self.assertIn("work/general/FEAT-001/design/handoff.md", data["outputs"]["prompt"])
        self.assertIn("design/DESIGN.md", data["outputs"]["docs"])
        self.assertIn("full edition", data["outputs"]["library"])
        _, data, _ = self.run_cli("brief", "--mode", "system")
        self.assertEqual(data["outputs"]["want"], ["mockup", "docs"])
        _, data, _ = self.run_cli("brief", "--mode", "review", *feat)
        self.assertEqual(data["outputs"], {"want": ["report"]})
        self.assertIn("Report only", data["save"])
        self.choose("another-skill")
        self.design_set()
        _, data, _ = self.run_cli("brief", "--mode", "screens", *feat)
        self.assertIsNone(data["outputs"])
        self.assertIn("write every file", data["save"])

    def test_a_feature_without_the_final_prompt_goes_back(self):
        self.choose("design-engine")
        self.core_set()
        body = self.drawn()
        self.write(body["handoff"], "# Handoff\n\n## Build Notes\n\nNone.\n")
        code, out = self.check_result(body, "--feat", "FEAT-001")
        self.assertEqual(code, 1)
        self.assertTrue(any("`Final Prompt`" in f for f in out["findings"]), out)
        body.pop("handoff")
        code, out = self.check_result(body, "--feat", "FEAT-001")
        self.assertEqual(code, 1)
        self.assertTrue(any("no handoff" in f for f in out["findings"]), out)

    def test_a_confirmed_answer_must_confirm_the_set(self):
        self.choose("design-engine")
        _, data, _ = self.run_cli("brief", "--mode", "system")
        owner = next(r for r in data["rules"] if "not an unattended run" in r)
        self.assertIn("confirms: true", owner)
        self.assertTrue(any(".design-engine/" in r for r in data["rules"]))
        self.core_set(status="draft")
        self.run_cli("answer", "--text", "Yes, this one", "--confirms")
        self.write("design/previews/home.html", "<html></html>")
        body = {
            "status": "done",
            "skill": "design-engine",
            "mode": "system",
            "pictures": [{"screen": "Home", "path": "design/previews/home.html"}],
        }
        code, out = self.check_result(body)
        self.assertEqual(code, 1)
        finding = next(f for f in out["findings"] if "settings.status is draft" in f)
        self.assertIn('"Yes, this one"', finding)
        self.assertIn("set it to confirmed 20", finding)
        self.core_set()
        code, out = self.check_result(body)
        self.assertEqual((code, out["design"]), (0, "confirmed"))

    def test_the_depth_picks_the_engines_mode(self):
        self.choose("design-engine")
        self.core_set()
        feat = ("--feat", "FEAT-001")
        notes = ("--notes", "A completely new look")
        self.run_cli("redesign", *feat, *notes, "--depth", "screen")
        _, data, _ = self.run_cli("brief", "--mode", "redesign", *feat)
        self.assertEqual((data["skill_mode"], data["depth"]), ("reshape · screen", "screen"))
        self.assertEqual(data["notes"], "A completely new look")
        self.assertIn("new look", data["request"])
        self.run_cli("answer", *feat, "--text", "The second one")
        _, data, _ = self.run_cli("brief", "--mode", "redesign", *feat)
        self.assertEqual(data["skill_mode"], "reshape · screen (resume at the open turn)")
        # The whole product is the set's redesign, never one feature's.
        code, _, err = self.run_cli("redesign", *feat, *notes, "--depth", "product")
        self.assertEqual(code, 1)
        self.assertIn("without --feat", err)
        self.assertEqual(self.run_cli("redesign", *notes, "--depth", "screen")[0], 1)
        self.assertEqual(self.run_cli("redesign", *notes, "--depth", "product")[0], 0)
        _, data, _ = self.run_cli("brief", "--mode", "redesign")
        self.assertEqual(data["skill_mode"], "reshape")
        self.assertEqual(data["outputs"]["want"], ["mockup", "docs"])
        self.assertTrue(any("settings are its to change" in r for r in data["rules"]))

    def test_a_new_product_look_names_the_features_that_follow(self):
        self.choose("design-engine")
        self.core_set()
        designflow.update(self.root, "FEAT-001", {"design": "confirmed"})
        self.run_cli("redesign", "--notes", "New look", "--depth", "product")
        self.write("design/previews/home.html", "<html></html>")
        body = {
            "status": "done",
            "skill": "design-engine",
            "mode": "redesign",
            "pictures": [{"screen": "Home", "path": "design/previews/home.html"}],
        }
        code, out = self.check_result(body)
        self.assertEqual((code, out["follow"]), (0, ["FEAT-001"]), out)

    def test_another_skill_needs_no_depth(self):
        self.choose("another-skill")
        self.design_set()
        self.run_cli("redesign", "--feat", "FEAT-001", "--notes", "Bigger total")
        code, data, err = self.run_cli("brief", "--mode", "redesign", "--feat", "FEAT-001")
        self.assertEqual(code, 0, err)
        self.assertEqual((data["skill_mode"], data["depth"]), (None, None))

    def test_a_plugin_install_is_the_same_skill(self):
        self.choose("design-engine:design-engine")
        self.core_set()
        code, data, err = self.run_cli("brief", "--mode", "screens", "--feat", "FEAT-001")
        self.assertEqual(code, 0, err)
        self.assertEqual(data["skill_mode"], "continue")
        self.assertIn("Load the skill design-engine:design-engine", data["rules"][0])
        self.assertTrue(data["outputs"])
        for name in ("design-engine", "design-engine:design-engine"):
            code, out = self.check_result(self.drawn(skill=name), "--feat", "FEAT-001")
            self.assertEqual((code, out["findings"]), (0, []))


if __name__ == "__main__":
    unittest.main()
