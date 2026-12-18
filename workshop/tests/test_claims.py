"""Plans run in parallel: a planned task is its person's claim, taken over only on their yes."""

import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
from unittest import mock

from kitlib import activity, claims, frontmatter, hashing, identity, markdown, taskdoc
from tests.support import put_tasks
from tests.test_task_progress import TASKS
from tests.test_workflow import WorkflowTestCase

FORGE = Path(__file__).resolve().parents[2] / "skills/sw-forge/scripts/forge.py"
spec = importlib.util.spec_from_file_location("forge_for_claims", FORGE)
forge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(forge)

PLAN = "".join(
    f"### {t} — [backend] x\nFiles: src/refunds/{t[-1]}.py (new)\nChange: c\nTests: t\n\n"
    for t in ("TASK-001-1", "TASK-001-2")
)


class ClaimTests(WorkflowTestCase):
    def setUp(self):
        super().setUp()
        self.as_user("lan")
        self.put(one="not-started", two="not-started")
        plan = self.base / "work/general/FEAT-001/plans/FEAT-001.plan.md"
        plan.write_text("---\nfeat: FEAT-001\ntype: plan\n---\n" + PLAN)

    def as_user(self, name):
        patcher = mock.patch.dict(os.environ, {identity.USER_ENV: name})
        patcher.start()
        self.addCleanup(patcher.stop)
        identity.current.cache_clear()
        self.addCleanup(identity.current.cache_clear)

    def put(self, one, two):
        body = TASKS.format(one=one, two=two, evidence_one="", evidence_two="")
        put_tasks(
            self.base / "work" / "general" / "FEAT-001" / "FEAT-001.tasks.md",
            frontmatter.render(
                {
                    "feat": "FEAT-001",
                    "status": "ready",
                    "spec_hash": hashing.draft_hash(self.draft.read_text()),
                },
                body,
            ),
        )

    def forge(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = forge.main([*argv, "--cwd", str(self.root)])
        return code, (json.loads(out.getvalue()) if out.getvalue().strip() else {}), err.getvalue()

    def block(self, tid):
        text = taskdoc.text(self.base, "FEAT-001")
        return markdown.task_blocks(frontmatter.parse(text).body)[tid]

    def test_status_by_reads_as_a_claim(self):
        self.assertEqual(
            claims.parse("minh via codex, 2026-12-18T01:00:00Z"),
            {"user": "minh", "via": "codex", "at": "2026-12-18T01:00:00Z"},
        )
        self.assertEqual(claims.parse("minh"), {"user": "minh"})
        self.assertEqual(claims.parse(""), {})

    def test_planning_claims_the_task_for_the_person_and_agent(self):
        code, data, _ = self.forge("plan", "TASK-001-1")
        self.assertEqual(code, 0)
        self.assertEqual(data["planned"], ["TASK-001-1"])
        claim = claims.of_block(self.block("TASK-001-1"))
        self.assertEqual(claim["user"], "lan")
        self.assertIn("TASK-001-1", claims.held(self.base, "FEAT-001"))

    def test_another_person_plans_the_free_task_but_not_the_taken_one(self):
        self.forge("plan", "TASK-001-1")
        self.as_user("minh")
        code, _, err = self.forge("plan", "TASK-001-1")
        self.assertEqual(code, 2)
        self.assertIn("taken: TASK-001-1 by lan via", err)
        self.assertIn("forge.py takeover TASK-001-1", err)
        code, data, _ = self.forge("plan", "TASK-001-2")
        self.assertEqual((code, data["planned"]), (0, ["TASK-001-2"]))
        code, _, err = self.forge("status", "TASK-001-1", "in-progress")
        self.assertEqual(code, 2)
        self.assertIn("TASK-001-1 is taken by lan", err)

    def test_takeover_asks_first_then_moves_the_claim_and_logs_it(self):
        self.forge("plan", "TASK-001-1")
        self.as_user("minh")
        code, _, err = self.forge("takeover", "TASK-001-1")
        self.assertEqual(code, 2)
        self.assertIn("needs --reason", err)
        code, data, _ = self.forge("takeover", "TASK-001-1", "--reason", "Lan is away, said yes")
        self.assertEqual(code, 0)
        self.assertEqual(data["would_take"][0]["task"], "TASK-001-1")
        self.assertEqual(claims.of_block(self.block("TASK-001-1"))["user"], "lan", "only a preview")
        code, data, _ = self.forge(
            "takeover", "TASK-001-1", "--reason", "Lan is away, said yes", "--confirm"
        )
        self.assertEqual(code, 0)
        self.assertEqual(data["to"], "minh")
        self.assertEqual(claims.of_block(self.block("TASK-001-1"))["user"], "minh")
        self.assertEqual(markdown.task_progress(self.block("TASK-001-1")), "planned")
        notes = [n for n in activity.read(self.base) if n.get("mark") == "takeover"]
        self.assertEqual(len(notes), 1)
        self.assertIn("took over from lan", notes[0]["verb"])
        self.assertIn("Lan is away, said yes", notes[0]["verb"])
        self.assertEqual(self.forge("status", "TASK-001-1", "in-progress")[0], 0)

    def test_nothing_to_take_over_from_myself(self):
        self.forge("plan", "TASK-001-1")
        code, _, err = self.forge("takeover", "FEAT-001", "--reason", "x", "--confirm")
        self.assertEqual(code, 2)
        self.assertIn("no open task held by someone else", err)

    def test_a_dependency_still_open_is_only_a_warning(self):
        self.put(one="not-started", two="not-started\nDepends on: TASK-001-1")
        self.forge("plan", "TASK-001-1")
        self.as_user("minh")
        code, data, _ = self.forge("plan", "TASK-001-2")
        self.assertEqual(code, 0)
        self.assertIn("TASK-001-2 starts only after TASK-001-1 (planned)", data["warnings"][0])

    def test_planning_shares_the_claim_through_the_checkpoint(self):
        code, _, err = self.forge("plan", "TASK-001-1")
        self.assertEqual(code, 0)
        self.assertIn("share: checkpoint:", err)
