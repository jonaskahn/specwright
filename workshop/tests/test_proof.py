"""In the agents audience a criterion is built only with the named test that proves it."""

import contextlib
import importlib.util
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

from kitlib import progress, proof, workspace
from tests import test_e2e_projects as flow

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "proof_forge", ROOT / "skills/sw-forge/scripts/forge.py"
)
forge = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = forge
_spec.loader.exec_module(forge)

SAID = ["--evidence", "make test: 2 passed"]
CHECKS = [*flow.ALL_CHECKS, "--dod", *SAID]
PROOF = [f"--proof=AC-001-{n}=tests/test_refund.py::test_{n}" for n in (1, 2)]


class ProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """One planned feature with its session prompt, made once through the scripts."""
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        repo = Path(cls.tmp.name).resolve() / "repo"
        for name in ("src/criterion_001_1.py", "src/criterion_001_2.py"):
            (repo / name).parent.mkdir(parents=True, exist_ok=True)
            (repo / name).write_text("x = 1\n")
        cls.root = root = repo / ".specwright"
        workspace.init(root, "flat", "REF", "Refunds", governance={"audience": "agents"})
        workspace.set_governance(root, "REF", "depth", "light")
        flow.brief(root, "refund")
        flow.agree(root, "refund")
        who = ["--by", "human", "--evidence-kind", "session"]
        split = ["--idea", "IDEA-refund", "--group", "refunds", "--item", "Request a refund"]
        flow.run("sw-start/_shared/scripts/record.py", "accept-split", *who, *split, "--cwd", root)
        flow.objective(root, "REF")
        flow.write_feature(root, "refunds", "REF", "FEAT-001", "Request a refund")
        flow.accept(root, "REF", "FEAT-001")
        flow.TASKS_IN_FEATURE, before = True, flow.TASKS_IN_FEATURE
        flow.tasks(root, "REF", "FEAT-001", root)
        flow.TASKS_IN_FEATURE = before
        flow.plan(root, "FEAT-001", "src/")
        flow.run("sw-forge/scripts/forge.py", "plan", "--feat", "FEAT-001", "--cwd", root)
        flow.run("sw-forge/scripts/task_prompts.py", "--feat", "FEAT-001", "--cwd", root)
        cls.files = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}

    def setUp(self):
        for path in [p for p in self.root.parent.rglob("*") if p.is_file()]:
            if path not in self.files:
                path.unlink()
        for path, data in self.files.items():
            path.write_bytes(data)
        tests = self.root.parent / "tests/test_refund.py"
        tests.parent.mkdir(exist_ok=True)
        tests.write_text("def test_1():\n    pass\n\n\ndef test_2():\n    pass\n")

    def forge(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = forge.main([*argv, "--cwd", str(self.root)])
        return code, json.loads(out.getvalue() or "{}"), err.getvalue()

    def end(self, *proofs):
        self.forge("session", "start", "FEAT-001/1")
        return self.forge("session", "end", "FEAT-001/1", *CHECKS, *proofs)

    def states(self):
        return set(progress.sync(self.root, "REF", "FEAT-001")["tasks"].values())

    def test_the_end_command_names_each_criterion(self):
        text = next(self.root.rglob("SESSION-1.md")).read_text()
        self.assertEqual(re.findall(r'--proof "(AC-001-\d)=', text), ["AC-001-1", "AC-001-2"])

    def test_the_named_tests_are_kept_with_the_evidence(self):
        code, out, err = self.end(*PROOF)
        self.assertEqual((code, out["feature"]), (0, "done"), err)
        blocks = progress.task_blocks(self.root, "FEAT-001")
        self.assertEqual(proof.recorded(blocks)["AC-001-2"], "tests/test_refund.py::test_2")
        said = blocks["TASK-001-1"].field_line("Evidence")
        self.assertEqual(said, "make test: 2 passed · proof: AC-001-1=tests/test_refund.py::test_1")

    def test_a_missing_or_made_up_test_is_refused_and_nothing_is_written(self):
        for proofs, why in (
            (PROOF[:1], "AC-001-2: name the test"),
            ([PROOF[0], "--proof=AC-001-2=tests/none.py::test_2"], "no file tests/none.py"),
            ([PROOF[0], "--proof=AC-001-2=tests/test_refund.py::test_9"], "no test named test_9"),
            (["--proof=AC-001-1=make test"], "--proof takes"),
        ):
            code, _, err = self.end(*proofs)
            self.assertEqual(code, 2)
            self.assertIn(why, err)
            self.assertEqual(self.states(), {"in-progress"})

    def test_one_task_needs_the_test_of_its_own_criterion_only(self):
        self.forge("session", "start", "FEAT-001/1")
        done = ("status", "TASK-001-1", "done", *flow.CHECKS, "--evidence", "ok")
        self.assertIn("AC-001-1: name the test", self.forge(*done)[2])
        self.assertEqual(self.forge(*done, PROOF[0])[0], 0)

    def test_fusion_asks_for_none_and_a_switch_asks_at_verify(self):
        workspace.set_governance(self.root, "REF", "audience", "fusion")
        self.forge("session", "start", "FEAT-001/1")
        code, _, err = self.forge("session", "end", "FEAT-001/1", *flow.CHECKS, *SAID)
        self.assertEqual((code, self.states()), (0, {"done"}), err)
        workspace.set_governance(self.root, "REF", "audience", "agents")
        code, _, err = self.forge("verify", "--feat", "FEAT-001", *CHECKS)
        self.assertIn("AC-001-1: name the test", err)
        code, out, err = self.forge("verify", "--feat", "FEAT-001", *CHECKS, *PROOF)
        self.assertEqual((code, out.get("feature")), (0, "done"), err)
        plan = next(self.root.rglob("FEAT-001.plan.md")).read_text()
        self.assertIn("proof: AC-001-1=tests/test_refund.py::test_1", plan)

    def test_a_built_feature_stays_done_after_a_switch(self):
        workspace.set_governance(self.root, "REF", "audience", "fusion")
        self.assertEqual(self.end()[1]["feature"], "done")
        workspace.set_governance(self.root, "REF", "audience", "agents")
        self.assertEqual(progress.sync(self.root, "REF", "FEAT-001")["feature"], "done")


if __name__ == "__main__":
    unittest.main()
