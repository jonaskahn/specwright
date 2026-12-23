"""A change request is built from its own brief, with one start and one end command."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path

from kitlib import changes
from tests import test_changes
from tests.support import FEATURE_CHECKS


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
