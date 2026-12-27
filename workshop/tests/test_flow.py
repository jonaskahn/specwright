"""The whole flow in both audiences, step by step, with the last step of each skill.

After every `finish.py` three things must hold: git has every file of the spec folder, no warning
is left that nobody can clear, and the next step never names finished work.
"""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests import test_e2e_projects as e2e
from tests.test_e2e_projects import ALL_CHECKS, CHECKS, js, run

SHARED = "sw-start/_shared/scripts/"
FORGE = "sw-forge/scripts/forge.py"
TESTS = "tests/test_refund.py"
PROOF = [arg for n in (1, 2) for arg in ("--proof", f"AC-001-{n}={TESTS}::test_criterion_{n}")]


class FlowTests(unittest.TestCase):
    def git(self, *args):
        done = subprocess.run(
            ["git", "-C", self.repo, *args], capture_output=True, text=True, check=True
        )
        return done.stdout

    def setup_project(self, audience):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name).resolve() / "shop"
        self.root = self.repo / ".specwright"
        (self.repo / "src").mkdir(parents=True)
        (self.repo / "tests").mkdir()
        for n in (1, 2):
            (self.repo / f"src/criterion_001_{n}.py").write_text("x = 1\n")
        (self.repo / TESTS).write_text(
            "def test_criterion_1():\n    pass\n\n\ndef test_criterion_2():\n    pass\n"
        )
        self.git("init", "-q")
        for key, value in (("user.name", "Lan"), ("user.email", "lan@example.test")):
            self.git("config", key, value)
        self.git("add", "-A")
        self.git("commit", "-qm", "Start")
        run(
            *("sw-start/scripts/workspace.py", "init", "--root", self.root, "--mode", "flat"),
            *("--scope", "REF", "--name", "Refunds"),
            *("--audience", audience, "--depth", "light"),
        )

    def finish(self, skill, *items, done=()):
        """End a skill; return the hand-off after checking the three rules."""
        named = [arg for item in items for arg in ("--item", item)]
        out = js(
            run(
                f"{skill}/_shared/scripts/finish.py",
                *("--skill", skill, "--subject", "Work", *named, "--cwd", self.repo),
            )
        )
        left = self.git("status", "--short", "--", ".specwright")
        self.assertEqual(
            left, "", f"{skill} left files out of git" + self.git("diff") + json.dumps(out)
        )
        check = run(SHARED + "graph.py", "check", "--cwd", self.root, ok=(0, 1))
        self.assertEqual(check.returncode, 0, check.stdout)
        self.assertNotIn("logged write", check.stdout)
        chain = run(SHARED + "chain.py", "status", "--cwd", self.root).stdout
        self.assertNotIn("to take in", chain)
        named = json.dumps([out["handoff"].get("ask"), out["handoff"].get("say")])
        for item in done:
            self.assertNotIn(f"{item} ", named.replace('"', " "), named)
        return out["handoff"]

    def flow(self, audience):
        self.setup_project(audience)
        self.finish("sw-start")

        e2e.brief(self.root, "refund")
        e2e.agree(self.root, "refund")
        run(
            *(SHARED + "record.py", "accept-split", "--by", "human", "--idea", "IDEA-refund"),
            *("--group", "refunds", "--item", "Request a refund", "--item", "Decide a refund"),
            *("--evidence-kind", "session", "--cwd", self.root),
        )
        e2e.objective(self.root, "REF")
        doc = e2e.write_feature(self.root, "refunds", "REF", "FEAT-001", "Request a refund")
        e2e.accept(self.root, "REF", "FEAT-001")
        e2e.tasks(self.root, "REF", "FEAT-001", self.root)
        ready = self.finish("sw-craft", "FEAT-001")
        self.assertIn("FEAT-001", json.dumps(ready), "the accepted feature is next for a plan")

        e2e.plan(self.root, "FEAT-001", "src/")
        run(FORGE, "plan", "--feat", "FEAT-001", "--cwd", self.root)
        run("sw-forge/scripts/task_prompts.py", "--feat", "FEAT-001", "--cwd", self.root)
        self.finish("sw-forge", "FEAT-001")

        proof = PROOF if audience == "agents" else []
        for n in (1, 2):
            task = f"TASK-001-{n}"
            run(FORGE, "status", task, "in-progress", "--cwd", self.root)
            run(
                *(FORGE, "status", task, "done", *CHECKS, *proof[2 * n - 2 : 2 * n]),
                *("--evidence", "make test -> ok", "--cwd", self.root),
            )
        built = self.finish("sw-forge", "FEAT-001")
        self.assertIn("FEAT-001", json.dumps(built), "a built feature waits for its verify")
        run(
            *(FORGE, "verify", "--feat", "FEAT-001", *ALL_CHECKS, *proof),
            *("--dod", "--evidence", "make check -> green", "--cwd", self.root),
        )
        self.assertEqual(e2e.status_of(doc), "done")
        self.finish("sw-forge", "FEAT-001", done=("FEAT-001",))

        run(
            *(SHARED + "record.py", "change", "--of", "FEAT-001", "--title", "Allow 21 days"),
            *("--why", "Law", "--cwd", self.root),
        )
        change = self.finish("sw-craft", "FEAT-001")
        self.assertIn("CR-001", json.dumps(change), "an open change is next")

    def test_fusion(self):
        self.flow("fusion")

    def test_agents(self):
        self.flow("agents")


if __name__ == "__main__":
    unittest.main()
