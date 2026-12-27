"""A change request is built from its own brief, with one start and one end command."""

import contextlib
import importlib.util
import io
import json
import re
from pathlib import Path

from kitlib import changes, designflow, designreview, stack, workspace
from tests import test_changes
from tests.support import FEATURE_CHECKS, put


def _script(name):
    path = Path(__file__).resolve().parents[2] / "skills" / name
    spec = importlib.util.spec_from_file_location(path.stem + "_for_changes", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ChangeSessionTests(test_changes.Stories):
    def test_the_build_brief_says_the_change_once(self):
        cr = self.rename()
        self.accept(cr)
        changes.draft_tasks(self.base, "FEAT-001", cr)
        prompts = _script("sw-forge/scripts/task_prompts.py")
        forge = _script("sw-forge/scripts/forge.py")
        changes.confirm_tasks(self.base, "FEAT-001", cr)
        plan = changes.draft_plan(self.base, "FEAT-001", cr)
        plan.write_text(plan.read_text().replace("<files this task changes>", "src/a.py (changed)"))
        changes.stamp_plan(self.base, "FEAT-001", cr)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(prompts.main(["--cr", cr, "--cwd", str(self.root)]), 0)
        brief = (self.base / out.getvalue().strip()).read_text()
        self.assertIn("session start CR-001/1", brief)
        self.assertIn("| FEAT-001 | AC-001-1 | Pending approval | Waiting for finance |", brief)
        self.assertNotIn("FEAT-002 |", brief, "a story nobody built needs no code")

        def run(*argv):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                code = forge.main(["session", *argv, "--cwd", str(self.root)])
            return code, json.loads(out.getvalue() or "{}")

        self.assertEqual(run("start", "CR-001/1")[0], 0)
        end = ("end", "CR-001/1", "--evidence", "ok")
        self.assertEqual(run(*end)[0], 2, "the gate is not proven")
        code, data = run(*end, *FEATURE_CHECKS)
        self.assertEqual((code, data["change"]), (0, "applied"))
        self.assertNotIn("Pending approval", self.body("FEAT-001"))

    def test_a_change_of_a_screen_waits_for_its_design_review(self):
        cr = self.rename("FEAT-001")
        self.accept(cr)
        path = stack.path_for(self.root, "REF")
        data = stack.load(path) or stack.empty()
        data["tooling"] = {**(data.get("tooling") or {}), "design_skill": "design-engine"}
        stack.save(path, data)
        designflow.folder(self.base, "FEAT-001").mkdir(parents=True)
        tasks = changes.draft_tasks(self.base, "FEAT-001", cr)
        text = tasks.read_text()
        for layer, asked in (("[backend] ", False), ("[frontend] ", True), ("", True)):
            tasks.write_text(text.replace("— Call", f"— {layer}Call"))
            blocks = changes.task_blocks(self.base, "FEAT-001", cr)
            self.assertEqual(bool(changes._review_line(self.base, "FEAT-001", blocks)), asked)
        changes.confirm_tasks(self.base, "FEAT-001", cr)
        plan = changes.draft_plan(self.base, "FEAT-001", cr)
        self.assertIn(designreview.dod_line("design-engine"), plan.read_text())
        plan.write_text(plan.read_text().replace("<files this task changes>", "src/a.ts (changed)"))
        changes.stamp_plan(self.base, "FEAT-001", cr)
        prompts = _script("sw-forge/scripts/task_prompts.py")
        forge = _script("sw-forge/scripts/forge.py")
        handoff = _script("_shared/scripts/design_handoff.py")

        def run(module, *argv):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = module.main([*argv, "--cwd", str(self.root)])
            try:
                return code, json.loads(out.getvalue()), err.getvalue()
            except json.JSONDecodeError:
                return code, {}, err.getvalue()

        self.assertEqual(run(prompts, "--cr", cr)[0], 0)
        review = ("brief", "--mode", "review", "--cr", cr)
        self.assertEqual(run(handoff, *review)[0], 1, "nothing is built yet")
        run(forge, "session", "start", "CR-001/1")
        end = ("session", "end", "CR-001/1", "--evidence", "ok", *FEATURE_CHECKS)
        code, out, err = run(forge, *end)
        self.assertEqual(
            (code, set(out["left"].values())), (0, {"waits for the design review"}), err
        )
        self.assertIn("--feat FEAT-001 --cr CR-001", out["next"][0])
        self.assertNotEqual(out["change"], "applied")
        code, _, err = run(
            forge, "status", next(iter(out["left"])), "done", "--cr", cr, "--evidence", "ok"
        )
        self.assertEqual(code, 2)
        self.assertIn("is the last task of CR-001", err)
        code, data, err = run(handoff, *review)
        self.assertEqual((code, data["change"]["id"]), (0, cr), err)
        report = self.base / data["result"]["path"]
        report.parent.mkdir(parents=True, exist_ok=True)
        seen = [{"screen": "Refund form", "seen": "http://localhost:3000/refund, 390 px"}]
        body = {"status": "done", "skill": "design-engine", "mode": "review", "reviewed": seen}
        report.write_text(json.dumps(body))
        code, out, err = run(handoff, "result", "--cr", cr, "--file", str(report))
        self.assertEqual((code, out["next"]), (0, [designreview.CLOSED]), err)
        self.assertTrue(designreview.record_path(self.base, "FEAT-001", cr).is_file())
        code, out, err = run(forge, *end)
        self.assertEqual((code, out["change"]), (0, "applied"), err)


class ChangeProofTests(test_changes.Nested):
    def test_agents_names_the_test_of_each_criterion_the_change_touches(self):
        cr = self.open()
        self.run_to_plan(cr)
        workspace.set_governance(self.root, "REF", "audience", "agents")
        prompts = _script("sw-forge/scripts/task_prompts.py")
        forge = _script("sw-forge/scripts/forge.py")

        def run(module, *argv):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = module.main([*argv, "--cwd", str(self.root)])
            return code, out.getvalue(), err.getvalue()

        code, name, err = run(prompts, "--cr", cr)
        self.assertEqual(code, 0, err)
        asked = re.findall(r'--proof "(AC-001-\d)=', (self.base / name.strip()).read_text())
        self.assertEqual(asked, ["AC-001-1", "AC-001-3"])
        run(forge, "session", "start", "CR-001/1")
        end = ("session", "end", "CR-001/1", "--evidence", "ok", *FEATURE_CHECKS)
        code, _, err = run(forge, *end)
        self.assertEqual(code, 2)
        self.assertIn("AC-001-3: name the test", err)
        put(self.root.parent / "tests/refund.test.ts", "it('shows the amount')")
        proofs = [f"--proof={ac}=tests/refund.test.ts::shows the amount" for ac in asked]
        code, out, err = run(forge, *end, *proofs)
        self.assertEqual((code, json.loads(out or "{}").get("change")), (0, "applied"), err)
