"""Per-task progress drives the feature condition: accepted, in development, then done."""

import argparse
import importlib.util
from pathlib import Path

from kitlib import frontmatter, hashing, lifecycle, markdown, schema, task_validation
from tests.test_workflow import WorkflowTestCase

FORGE = Path(__file__).resolve().parents[2] / "skills/sw-forge/scripts/forge.py"
spec = importlib.util.spec_from_file_location("forge_for_questions", FORGE)
forge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(forge)

TASKS = (
    "### TASK-001-1 — [backend] Record a refund\n"
    "Status: {one}\n"
    "Traces to: AC-001-1\n"
    "Do:\n"
    "  1. Record the request as pending.\n"
    "Done when: one pending request exists\n"
    "{evidence_one}\n"
    "### TASK-001-2 — [backend] Refuse a late refund\n"
    "Status: {two}\n"
    "Traces to: AC-001-2\n"
    "Do:\n"
    "  1. Refuse a request after the window.\n"
    "Done when: a late request is refused\n"
    "{evidence_two}\n"
)


class TaskProgressTests(WorkflowTestCase):
    signoff = "optional"

    def tasks(self, one="not-started", two="not-started", evidence_one="", evidence_two=""):
        body = TASKS.format(one=one, two=two, evidence_one=evidence_one, evidence_two=evidence_two)
        path = self.base / "work" / "general" / "FEAT-001" / "FEAT-001.tasks.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            frontmatter.render(
                {
                    "feat": "FEAT-001",
                    "status": "ready",
                    "spec_hash": hashing.draft_hash(self.draft.read_text()),
                },
                body,
            )
        )
        return path

    def accepted(self, status="ready-to-publish"):
        """Put the draft in an accepted status with a sign-offs entry bound to its body hash."""
        text = self.draft.read_text()
        head, sep, body = text.partition("\n---\n")
        head = __import__("re").sub(r"^status:.*$", f"status: {status}", head, count=1, flags=8)
        # The draft hash covers the body only, so a front matter line never invalidates itself.
        digest = hashing.short(hashing.draft_hash(text))
        head = (
            head.rstrip("\n") + f"\nsignoffs:\n  - self | accept | sha256:{digest} | 2026-01-01\n"
        )
        self.draft.write_text(head + sep + body)

    def condition(self):
        return lifecycle.feature(self.base, "REF:FEAT-001")["condition"]

    def test_a_task_without_a_status_reads_as_not_started(self):
        block = markdown.task_blocks(
            "### TASK-001-1 — [backend] No status line\nTraces to: AC-001-1\n"
        )["TASK-001-1"]
        self.assertEqual(markdown.task_progress(block), markdown.DEFAULT_PROGRESS)
        self.assertEqual(markdown.DEFAULT_PROGRESS, "not-started")

    def test_an_unknown_status_word_falls_back_instead_of_breaking_the_board(self):
        block = markdown.task_blocks(
            "### TASK-001-1 — [backend] Odd status\nStatus: halfway\nTraces to: AC-001-1\n"
        )["TASK-001-1"]
        self.assertEqual(markdown.task_progress(block), "not-started")

    def test_hand_written_status_words_read_as_what_they_mean(self):
        for said, means in (
            ("In Progress", "in-progress"),
            ("in_progress", "in-progress"),
            ("building", "in-progress"),
            ("Building the refund API", "in-progress"),
            ("WIP", "in-progress"),
            ("in development", "in-progress"),
            ("done (2026-12-01)", "done"),
            ("blocked: waiting for keys", "blocked"),
            ("Not Started", "not-started"),
            ("finished", "not-started"),  # done needs evidence: no other word stands in
        ):
            block = markdown.task_blocks(
                f"### TASK-001-1 — [backend] Odd status\nStatus: {said}\nTraces to: AC-001-1\n"
            )["TASK-001-1"]
            self.assertEqual(markdown.task_progress(block), means, said)

    def test_lint_names_a_status_word_the_kit_does_not_know(self):
        self.accepted()
        self.tasks(one="halfway", two="building")
        findings = task_validation.check(self.base, "FEAT-001")[1]
        odd = [f for f in findings if "is not a status" in f]
        self.assertEqual(len(odd), 1, findings)  # "building" reads as in-progress
        self.assertIn("TASK-001-1: Status 'halfway'", odd[0])
        self.assertIn("forge.py status TASK-001-1", odd[0])

    def test_the_new_statuses_are_valid_for_a_feature(self):
        for status in ("in-development", "done"):
            self.assertIn(status, schema.STATUSES["feature"])

    def test_a_finished_feature_is_complete_even_without_a_plan_file(self):
        self.accepted("done")
        self.tasks(
            one="done",
            two="done",
            evidence_one="Evidence: make test -> 42",
            evidence_two="Evidence: make test -> 42",
        )
        row = lifecycle.feature(self.base, "REF:FEAT-001")
        self.assertEqual((row["station"], row["condition"]), ("plan", "complete"))

    def test_an_in_development_feature_is_never_reported_complete(self):
        self.accepted("in-development")
        self.tasks(
            one="done",
            two="done",
            evidence_one="Evidence: make test",
            evidence_two="Evidence: make test",
        )
        self.assertEqual(self.condition(), "in-progress")

    def test_done_requires_evidence_on_every_covered_task(self):
        self.accepted()
        path = self.tasks(one="done", two="done")
        findings = task_validation.check(self.base, "FEAT-001")[1]
        self.assertTrue(any("Evidence" in f for f in findings))
        self.tasks(
            one="done",
            two="done",
            evidence_one="Evidence: 42 passed",
            evidence_two="Evidence: 45 passed",
        )
        self.assertEqual(task_validation.check(self.base, "FEAT-001")[1], [])
        self.assertTrue(path.is_file())

    def test_planning_a_task_waits_for_a_blocking_question_that_names_it(self):
        self.tasks()
        question = self.base / "records/questions/Q-001.md"
        question.write_text(
            frontmatter.render(
                {
                    "id": "Q-001",
                    "type": "q",
                    "scope": "REF",
                    "title": "Which queue",
                    "aliases": [],
                    "status": "open",
                    "stage": "dev",
                    "affects": ["TASK-001-2"],
                },
                "# Q\n",
            )
        )

        plan_path = self.base / "work/general/FEAT-001/plans/FEAT-001.plan.md"
        plan_path.parent.mkdir(parents=True, exist_ok=True)
        plan_path.write_text(
            "---\nfeat: FEAT-001\ntype: plan\n---\n"
            + "".join(
                f"### {t} — [backend] x\nFiles: src/refunds/{t[-1]}.py (new)\n"
                "Change: c\nTests: t\n\n"
                for t in ("TASK-001-1", "TASK-001-2")
            )
        )

        def plan(task):
            args = argparse.Namespace(
                task=task, tasks=None, feat=None, scope=None, cwd=str(self.root)
            )
            return forge.mark_planned(self.root, args)

        self.assertEqual(plan("TASK-001-1")["planned"], ["TASK-001-1"])
        with self.assertRaisesRegex(ValueError, r"TASK-001-2: open blocking question\(s\) Q-001"):
            plan("TASK-001-2")
        question.write_text(question.read_text().replace("status: open", "status: answered"))
        self.assertEqual(plan("TASK-001-2")["planned"], ["TASK-001-2"])
