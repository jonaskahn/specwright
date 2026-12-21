"""A change to a touched feature is a nested CR: work/<group>/FEAT-NNN/changes/CR-NNN/."""

import contextlib
import io
import json
import unittest

from kitlib import (
    chain,
    changes,
    console_act,
    data_export,
    frontmatter,
    increment,
    lifecycle,
    paths,
    progress,
    recordops,
)
from tests import test_increment
from tests.support import FEATURE_CHECKS, TASK_CHECKS

DELTA = """# Refund shipping too

## Why

Customers asked for the shipping fee back as well.

## Delta

| Target | Action | Source |
| --- | --- | --- |
| AC-001-1 | change | "refund the shipping fee too", ticket 7 |
| new | add | "tell the customer the refund amount", ticket 7 |

## Delta criteria

### CR-001-AC-1 — Shipping is refunded with the order
Changes: AC-001-1
Given order "ORD-1001" for 1,200,000 VND with 30,000 VND shipping was delivered 5 days ago
When the customer submits a refund request
Then a request for 1,230,000 VND is stored with status "Pending approval"

### CR-001-AC-2 — The amount is shown
Changes: new
Given a refund request was stored
When the customer opens it
Then the refund amount is shown

## Must not change

- AC-001-2 — the 14-day window still applies.
"""


def _lint():
    from tests.test_lint_rules import lint

    return lint


class Nested(test_increment.Base):
    """FEAT-001 is built (touched); one nested CR is opened on it, not yet completed."""

    def ctx(self):
        return recordops.Ctx(self.root, "REF", "sw-craft")

    def open(self, title="Refund shipping too", why="customers asked"):
        plan, kind = recordops.change_of(self.ctx(), "FEAT-001", title, why, {"decided_by": "self"})
        self.assertEqual(kind, "nested")
        recordops.execute(self.ctx(), plan, "change-nested", ", ".join(plan.made))
        return plan.made[0]

    def write(self, cr, body=DELTA):
        """The author completes the CR; front matter is kept, the body replaced."""
        path = paths.cr_file(self.base, "FEAT-001", cr)
        fm = frontmatter.parse(path.read_text()).fm
        text = frontmatter.render(fm, body.replace("CR-001", cr))
        path.write_text(text)
        return path

    def accept(self, cr):
        plan = recordops.accept_change(self.ctx(), "FEAT-001", cr)
        recordops.execute(self.ctx(), plan, "accept-change", cr)

    def setUp(self):
        super().setUp()
        self.forge("plan", "--feat", "FEAT-001")
        for tid in ("TASK-001-1", "TASK-001-2"):
            self.forge("status", tid, "in-progress")
            self.forge("status", tid, "done", *TASK_CHECKS, "--evidence", "make test -> ok")
        code, _ = self.forge(
            "verify", "--feat", "FEAT-001", *FEATURE_CHECKS, "--dod", "--evidence", "ok"
        )
        self.assertEqual(code, 0)
        self.assertTrue(increment.built(self.base, "FEAT-001"))
        self.feature_files = self.snapshot()

    def snapshot(self):
        folder = paths.feature_dir(self.base, "FEAT-001")
        return {
            p.relative_to(folder).as_posix(): p.read_bytes()
            for p in folder.rglob("*")
            if p.is_file()
            and p.name != "INDEX.md"  # derived
            and paths.CHANGES_DIR not in p.relative_to(folder).parts
        }

    def run_to_plan(self, cr):
        self.write(cr)
        self.accept(cr)
        changes.draft_tasks(self.base, "FEAT-001", cr)
        changes.confirm_tasks(self.base, "FEAT-001", cr)
        plan = changes.draft_plan(self.base, "FEAT-001", cr)
        text = plan.read_text().replace("<files this task changes>", "src/refund.py (changed)")
        plan.write_text(text)
        changes.stamp_plan(self.base, "FEAT-001", cr)
        return plan


class CreationTests(Nested):
    def test_the_cr_nests_under_the_feature_with_no_new_feature(self):
        cr = self.open()
        self.assertEqual(cr, "CR-001")
        nested = self.base / "work/general/FEAT-001/changes/CR-001/CR-001.md"
        self.assertTrue(nested.is_file())
        fm = frontmatter.parse(nested.read_text()).fm
        self.assertEqual(fm["type"], "cr")
        self.assertEqual(fm["subtype"], "nested")
        self.assertEqual(fm["status"], "proposed")
        self.assertEqual(fm["affects"], ["REF:FEAT-001"])
        self.assertEqual(fm["base"], "REF:FEAT-001")
        self.assertNotIn("increment", fm)
        self.assertNotIn("increment_of", fm)
        features = [p.name for p in (self.base / "work/general").iterdir() if p.is_dir()]
        self.assertEqual(features, ["FEAT-001"])
        self.assertEqual(paths.crs_of(self.base, "FEAT-001"), ["CR-001"])
        self.assertFalse(list((self.base / "records/changes").glob("CR-*")), "not an in-place CR")

    def test_the_layout_holds_delta_tasks_and_plan_in_one_folder(self):
        self.open()
        self.run_to_plan("CR-001")
        folder = self.base / "work/general/FEAT-001/changes/CR-001"
        names = sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file())
        self.assertEqual(names, ["CR-001.md", "CR-001.tasks.md", "plans/CR-001.plan.md"])
        self.assertEqual(paths.cr_tasks_file(self.base, "FEAT-001", "CR-001").parent, folder)
        self.assertEqual(
            [p.name for p in paths.cr_plans_of(self.base, "FEAT-001", "CR-001")],
            ["CR-001.plan.md"],
        )
        self.assertEqual(paths.find_cr(self.base, "CR-001")[0], "FEAT-001")

    def test_a_second_cr_takes_the_next_id(self):
        self.open()
        self.assertEqual(self.open("Another change"), "CR-002")
        self.assertEqual(paths.crs_of(self.base, "FEAT-001"), ["CR-001", "CR-002"])

    def test_the_cli_opens_it(self):
        record = _load("skills/_shared/scripts/record.py", "record_cli")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = record.main(
                [
                    "change",
                    "--of",
                    "FEAT-001",
                    "--title",
                    "Refund shipping",
                    "--cwd",
                    str(self.root),
                    "--decided-by-role",
                    "PO",
                    "--decided-by-name",
                    "Lan",
                    "--evidence-kind",
                    "url",
                    "--evidence-ref",
                    "https://example.test/decision/7",
                ]
            )
        self.assertEqual(code, 0, out.getvalue() + err.getvalue())
        self.assertTrue((self.base / "work/general/FEAT-001/changes/CR-001/CR-001.md").is_file())

    def test_the_forced_increment_command_is_gone(self):
        record = _load("skills/_shared/scripts/record.py", "record_cli2")
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit):
            record.main(["increment", "--of", "FEAT-001", "--title", "x", "--cwd", str(self.root)])
        self.assertFalse(hasattr(recordops, "increment_of"))
        self.assertNotIn("increment", [a for a in console_act.ACTIONS])


def _load(rel, name):
    import importlib.util

    spec = importlib.util.spec_from_file_location(name, test_increment.ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RefusalTests(Nested):
    def test_refusal_text_points_to_change(self):
        text = increment.refusal("FEAT-001")
        self.assertIn("record.py change --of FEAT-001", text)
        self.assertNotIn("increment", text.lower().replace("increment.py", ""))
        with self.assertRaisesRegex(ValueError, "record.py change --of FEAT-001"):
            lifecycle.transition(self.base, "REF:FEAT-001", "return-spec")

    def test_no_script_still_names_record_increment(self):
        for path in (test_increment.ROOT / "skills/_shared").rglob("*.py"):
            self.assertNotIn("record.py increment", path.read_text(), path.name)
        for path in (test_increment.ROOT / "skills/_shared").rglob("*.md"):
            self.assertNotIn("record.py increment", path.read_text(), path.name)


class FlowTests(Nested):
    def test_a_proposal_cannot_be_accepted_while_it_is_a_stub(self):
        cr = self.open()
        found = changes.check(self.base, "FEAT-001", cr)
        self.assertFalse(found["pass"])
        with self.assertRaisesRegex(recordops.RecordError, "not ready to accept"):
            recordops.accept_change(self.ctx(), "FEAT-001", cr)

    def test_the_stub_writes_criteria_as_bold_steps_that_parse(self):
        _, blocks, _ = changes.stub_delta(self.base, "FEAT-001", "CR-001")
        self.assertIn("- **Given** <the context>", blocks)
        found = changes.criteria("## Delta criteria\n\n" + blocks + "\n")
        self.assertEqual(sorted(found), ["CR-001-AC-1", "CR-001-AC-2"])
        self.assertEqual(found["CR-001-AC-2"].then, "<the observable result>")
        self.assertEqual(found["CR-001-AC-2"].changes, "new")

    def test_tasks_wait_for_the_accept_and_the_plan_for_the_tasks(self):
        cr = self.open()
        self.write(cr)
        self.assertTrue(
            changes.check(self.base, "FEAT-001", cr)["pass"],
            changes.check(self.base, "FEAT-001", cr),
        )
        self.assertTrue(changes.tasks_gate(self.base, "FEAT-001", cr), "not accepted yet")
        with self.assertRaises(ValueError):
            changes.draft_tasks(self.base, "FEAT-001", cr)
        self.accept(cr)
        self.assertEqual(changes.state_of(self.base, "FEAT-001", cr)["stage"], "tasks")
        self.assertEqual(changes.tasks_gate(self.base, "FEAT-001", cr), [])
        self.assertTrue(changes.plan_gate(self.base, "FEAT-001", cr), "tasks not confirmed")
        changes.draft_tasks(self.base, "FEAT-001", cr)
        self.assertEqual(changes.tasks_state(self.base, "FEAT-001", cr)["state"], "unconfirmed")
        with self.assertRaises(ValueError):
            changes.draft_plan(self.base, "FEAT-001", cr)
        changes.confirm_tasks(self.base, "FEAT-001", cr)
        self.assertEqual(changes.tasks_state(self.base, "FEAT-001", cr)["state"], "confirmed")
        self.assertEqual(changes.state_of(self.base, "FEAT-001", cr)["stage"], "plan")
        changes.draft_plan(self.base, "FEAT-001", cr)
        self.assertTrue(changes.check_plan(self.base, "FEAT-001", cr), "files are placeholders")

    def test_own_hashes_go_stale_top_down(self):
        cr = self.open()
        self.run_to_plan(cr)
        state = changes.state_of(self.base, "FEAT-001", cr)
        self.assertEqual(
            (state["stage"], state["accept"]["state"], state["tasks"]["state"]),
            ("build", "fresh", "confirmed"),
        )
        self.assertEqual(state["plan"]["state"], "present")
        # Editing the CR stales its accept, and through it the tasks.
        path = paths.cr_file(self.base, "FEAT-001", cr)
        path.write_text(path.read_text().replace("tell the customer", "show the customer"))
        state = changes.state_of(self.base, "FEAT-001", cr)
        self.assertEqual(state["accept"]["state"], "stale")
        self.assertEqual(state["tasks"]["state"], "stale-cr")
        self.assertEqual(state["stage"], "accept")
        with self.assertRaises(ValueError):
            changes.confirm_tasks(self.base, "FEAT-001", cr)

    def test_a_changed_task_stales_the_confirm_and_the_plan(self):
        cr = self.open()
        self.run_to_plan(cr)
        tasks = paths.cr_tasks_file(self.base, "FEAT-001", cr)
        tasks.write_text(tasks.read_text().replace("Meet CR-001-AC-1", "Meet CR-001-AC-1 fully"))
        self.assertEqual(changes.tasks_state(self.base, "FEAT-001", cr)["state"], "stale")
        self.assertEqual(
            changes.state_of(self.base, "FEAT-001", cr)["plan"]["state"], "stale-tasks"
        )

    def test_building_the_cr_applies_it(self):
        cr = self.open()
        self.run_to_plan(cr)
        ids = sorted(changes.task_blocks(self.base, "FEAT-001", cr))
        self.assertEqual(ids, ["TASK-001-3", "TASK-001-4"])
        for tid in ids:
            changes.set_task_status(self.base, "FEAT-001", cr, tid, "in-progress")
            result = changes.set_task_status(
                self.base, "FEAT-001", cr, tid, "done", evidence="make test -> ok"
            )
        self.assertEqual(result["status"], "applied")
        self.assertEqual(changes.state_of(self.base, "FEAT-001", cr)["stage"], "done")
        self.assertEqual(
            frontmatter.parse(paths.cr_file(self.base, "FEAT-001", cr).read_text()).fm["status"],
            "applied",
        )
        with self.assertRaisesRegex(ValueError, "open a new change request"):
            changes.set_task_status(self.base, "FEAT-001", cr, ids[0], "not-started")

    def test_forge_moves_the_cr_tasks(self):
        """`forge.py plan|status --cr` moves a CR's tasks; the CR follows."""
        import importlib.util
        from pathlib import Path

        script = Path(__file__).resolve().parents[2] / "skills/sw-forge/scripts/forge.py"
        spec = importlib.util.spec_from_file_location("forge_for_cr", script)
        forge = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(forge)
        cr = self.open()
        self.run_to_plan(cr)
        ids = sorted(changes.task_blocks(self.base, "FEAT-001", cr))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = forge.main(["plan", "--feat", "FEAT-001", "--cr", cr, "--cwd", str(self.root)])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue())["planned"], ids)
        for tid in ids:
            with contextlib.redirect_stdout(io.StringIO()):
                forge.main(["status", tid, "in-progress", "--cr", cr, "--cwd", str(self.root)])
                code = forge.main(
                    ["status", tid, "done", "--cr", cr, "--evidence", "make test -> ok"]
                    + ["--cwd", str(self.root)]
                )
            self.assertEqual(code, 0)
        self.assertEqual(changes.state_of(self.base, "FEAT-001", cr)["stage"], "done")

    def test_forge_plans_cr_tasks_like_any_tasks(self):
        """A station concern, a blocking question and someone else's claim hold a CR task."""
        import importlib.util
        from pathlib import Path

        script = Path(__file__).resolve().parents[2] / "skills/sw-forge/scripts/forge.py"
        spec = importlib.util.spec_from_file_location("forge_for_cr_gate", script)
        forge = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(forge)
        cr = self.open()
        self.run_to_plan(cr)

        def plan(*more):
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                code = forge.main(
                    ["plan", "--feat", "FEAT-001", "--cr", cr, *more, "--cwd", str(self.root)]
                )
            return code, err.getvalue()

        records = self.base / "records"
        concern = records / "concerns/TC-001.md"
        concern.parent.mkdir(parents=True, exist_ok=True)
        concern.write_text(
            "---\nid: TC-001\ntype: concern\ntitle: Slow list\nstatus: open\n"
            "raised_by: sw-craft\ntouches: [REF:FEAT-001]\n---\n\nSlow.\n"
        )
        code, err = plan()
        self.assertNotEqual(code, 0)
        self.assertIn("TC-001", err)
        concern.unlink()
        question = records / "questions/Q-001.md"
        question.parent.mkdir(parents=True, exist_ok=True)
        question.write_text(
            "---\nid: Q-001\ntype: q\nscope: REF\ntitle: Which queue\nstatus: open\n"
            "stage: dev\nblocking: true\naffects: [REF:TASK-001-3]\n---\n\nWhich queue?\n"
        )
        code, err = plan()
        self.assertNotEqual(code, 0)
        self.assertIn("Q-001", err)
        question.unlink()
        tasks = paths.cr_tasks_file(self.base, "FEAT-001", cr)
        tasks.write_text(
            tasks.read_text().replace(
                "Do: as CR-001-AC-1\n",
                "Do: as CR-001-AC-1\nStatus: planned\nStatus by: lan via codex, 2026-12-18\n",
            )
        )
        code, err = plan("--tasks", "TASK-001-3")
        self.assertNotEqual(code, 0)
        self.assertIn("taken: TASK-001-3 by lan via", err)
        code, err = plan("--tasks", "TASK-001-4")
        self.assertEqual(code, 0, err)

    def test_a_task_is_done_only_with_evidence_and_after_its_dependencies(self):
        cr = self.open()
        self.run_to_plan(cr)
        with self.assertRaisesRegex(ValueError, "evidence"):
            changes.set_task_status(self.base, "FEAT-001", cr, "TASK-001-3", "done")

    def test_the_cli_runs_the_chain(self):
        cr = self.open()
        self.write(cr)
        record = _load("skills/_shared/scripts/record.py", "record_cli3")
        cli = _load("skills/_shared/scripts/chain.py", "chain_cli")
        cwd = ["--cwd", str(self.root)]

        def run(module, *argv):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                code = module.main([*argv, *cwd])
            return code, out.getvalue()

        self.assertEqual(
            run(record, "accept-change", "--of", "FEAT-001", "--cr", cr, "--by", "human")[0], 0
        )
        self.assertEqual(run(cli, "check", "FEAT-001", "--cr", cr)[0], 0)
        self.assertEqual(run(cli, "draft", "FEAT-001", "--cr", cr)[0], 0)
        self.assertEqual(
            run(cli, "confirm", "FEAT-001", "--tasks", "--cr", cr, "--by", "human")[0], 0
        )
        self.assertEqual(run(cli, "draft", "FEAT-001", "--cr", cr, "--layer", "plan")[0], 0)
        code, text = run(cli, "changes", "FEAT-001", "--json")
        self.assertEqual(code, 0)
        item = json.loads(text)[0]
        self.assertEqual(item["stage"], "build")
        self.assertTrue(item["blockers"], "the plan still names placeholder files")


class CollisionTests(Nested):
    def test_cr_tasks_continue_after_every_task_of_the_feature(self):
        cr = self.open()
        self.assertEqual(changes.next_task_number(self.base, "FEAT-001"), 3)
        self.write(cr)
        self.accept(cr)
        changes.draft_tasks(self.base, "FEAT-001", cr)
        held = changes.feature_task_ids(self.base, "FEAT-001")
        self.assertEqual(held["TASK-001-1"], "FEAT-001")
        self.assertEqual(held["TASK-001-3"], cr)
        self.assertEqual(changes.next_task_number(self.base, "FEAT-001"), 5)

    def test_a_second_cr_does_not_reuse_the_first_crs_ids(self):
        first = self.open()
        self.write(first)
        self.accept(first)
        changes.draft_tasks(self.base, "FEAT-001", first)
        second = self.open("Another")
        self.write(second)
        self.accept(second)
        changes.draft_tasks(self.base, "FEAT-001", second)
        one = set(changes.task_blocks(self.base, "FEAT-001", first))
        two = set(changes.task_blocks(self.base, "FEAT-001", second))
        built = set(progress.task_blocks(self.base, "FEAT-001"))
        self.assertFalse(one & two or one & built or two & built, (one, two, built))

    def test_a_task_reusing_a_built_id_is_refused(self):
        cr = self.open()
        self.write(cr)
        self.accept(cr)
        tasks = changes.draft_tasks(self.base, "FEAT-001", cr)
        tasks.write_text(tasks.read_text().replace("TASK-001-3", "TASK-001-2"))
        problems = changes.check_tasks(self.base, "FEAT-001", cr)
        self.assertTrue(
            any("TASK-001-2" in p and "already a task" in p for p in problems), problems
        )
        with self.assertRaises(ValueError):
            changes.confirm_tasks(self.base, "FEAT-001", cr)

    def test_delta_criteria_are_named_for_the_cr_not_the_feature(self):
        cr = self.open()
        self.write(cr)
        found = changes.check(self.base, "FEAT-001", cr)
        self.assertEqual(found["criteria"], ["CR-001-AC-1", "CR-001-AC-2"])
        self.assertNotIn("AC-001-3", json.dumps(found))
        feature_doc = frontmatter.parse(self.draft.read_text()).body
        self.assertNotIn("CR-001-AC", feature_doc)


class ImmutabilityTests(Nested):
    def test_the_built_feature_is_byte_identical_after_the_whole_flow(self):
        cr = self.open()
        self.run_to_plan(cr)
        for tid in sorted(changes.task_blocks(self.base, "FEAT-001", cr)):
            changes.set_task_status(self.base, "FEAT-001", cr, tid, "in-progress")
            changes.set_task_status(
                self.base, "FEAT-001", cr, tid, "done", evidence="make test -> ok"
            )
        self.assertEqual(self.snapshot(), self.feature_files)
        self.assertEqual(progress.status_of(self.draft), "done")
        self.assertTrue(increment.built(self.base, "FEAT-001"))

    def test_the_scripts_that_edit_a_built_feature_still_refuse(self):
        cr = self.open()
        self.run_to_plan(cr)
        with self.assertRaisesRegex(ValueError, "record.py change --of FEAT-001"):
            lifecycle.transition(self.base, "REF:FEAT-001", "return-spec")
        with self.assertRaisesRegex(ValueError, "is built"):
            chain.confirm_tasks(self.base, "FEAT-001")
        code, _ = self.forge("status", "TASK-001-1", "in-progress")
        self.assertEqual(code, 2)
        self.assertEqual(self.snapshot(), self.feature_files)

    def test_a_cr_task_is_never_a_task_of_the_feature(self):
        cr = self.open()
        self.run_to_plan(cr)
        own = set(progress.task_blocks(self.base, "FEAT-001"))
        self.assertEqual(own, {"TASK-001-1", "TASK-001-2"})
        with self.assertRaises(ValueError):
            changes.set_task_status(self.base, "FEAT-001", cr, "TASK-001-1", "not-started")

    def test_a_feature_edit_after_the_cr_opened_is_caught(self):
        cr = self.open()
        self.write(cr)
        self.draft.write_text(self.draft.read_text().replace("5 days ago", "6 days ago"))
        found = changes.check(self.base, "FEAT-001", cr)
        self.assertTrue(any("feature changed" in f for f in found["findings"]), found["findings"])


class GroupRoundTests(Nested):
    def test_a_cr_never_enters_a_group_round(self):
        before = json.dumps(chain.status(self.base), sort_keys=True)
        cr = self.open()
        self.run_to_plan(cr)
        for tid in sorted(changes.task_blocks(self.base, "FEAT-001", cr)):
            changes.set_task_status(self.base, "FEAT-001", cr, tid, "in-progress")
            changes.set_task_status(self.base, "FEAT-001", cr, tid, "done", evidence="ok")
        after = json.dumps(chain.status(self.base), sort_keys=True)
        self.assertEqual(before, after)
        group = chain.status(self.base)["groups"][0]
        self.assertEqual(list(group["features"]), ["FEAT-001"])
        self.assertNotIn("CR-001", before)

    def test_no_group_enumeration_sees_cr_tasks_as_features(self):
        cr = self.open()
        self.run_to_plan(cr)
        found = [p for p in paths.feature_dir(self.base, "FEAT-001").glob("*.tasks.md")]
        self.assertEqual(found, [])


class LintTests(Nested):
    def run_lint(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            _lint().main(["--root", str(self.root), "--gate", "review", "--format", "json"])
        return json.loads(out.getvalue())["findings"]

    def l086(self):
        return [f for f in self.run_lint() if f["rule"] == "L-086"]

    def test_a_proposal_being_written_is_not_held_to_the_guard(self):
        self.open()
        self.assertEqual(self.l086(), [])

    def test_an_accepted_cr_that_passes_is_clean(self):
        cr = self.open()
        self.write(cr)
        self.accept(cr)
        self.assertEqual(self.l086(), [])

    def test_the_must_not_change_list_is_required(self):
        cr = self.open()
        self.write(cr)
        findings = changes.check(self.base, "FEAT-001", cr)
        self.assertTrue(findings["pass"])
        self.assertEqual(findings["keep"], ["AC-001-2"])
        path = paths.cr_file(self.base, "FEAT-001", cr)
        original = path.read_text()
        path.write_text(
            original.replace("- AC-001-2 — the 14-day window still applies.", "- nothing")
        )
        self.assertTrue(
            any(
                "Must not change" in f for f in changes.check(self.base, "FEAT-001", cr)["findings"]
            )
        )
        path.write_text(original.replace("AC-001-2 — the", "AC-001-9 — the"))
        self.assertTrue(
            any("AC-001-9" in f for f in changes.check(self.base, "FEAT-001", cr)["findings"])
        )
        path.write_text(original.replace("AC-001-2 — the", "AC-001-1 — the"))
        self.assertTrue(
            any(
                "changed or removed" in f
                for f in changes.check(self.base, "FEAT-001", cr)["findings"]
            )
        )

    def test_an_accepted_cr_edited_into_a_broken_guard_is_flagged(self):
        cr = self.open()
        self.write(cr)
        self.accept(cr)
        path = paths.cr_file(self.base, "FEAT-001", cr)
        path.write_text(path.read_text().replace("AC-001-2 — the", "AC-001-1 — the"))
        messages = " ".join(f.get("message") or f.get("detail") or str(f) for f in self.l086())
        self.assertIn("AC-001-1", messages)
        self.assertIn("accept it again", messages)

    def test_the_preserved_list_survives_a_wording_answer(self):
        cr = self.open()
        text = paths.cr_file(self.base, "FEAT-001", cr).read_text()
        self.assertIn("## Must not change", text)
        self.assertIn("AC-001-2", text, "the criteria the Delta leaves alone are guarded")


class ExportTests(Nested):
    def test_the_feature_export_carries_its_change_requests(self):
        cr = self.open()
        self.run_to_plan(cr)
        data = data_export.export_features(self.root, ["REF"])
        row = next(r for r in data["rows"] if r["id"] == "REF:FEAT-001")
        self.assertEqual(row["changeIds"], ["REF:CR-001"])
        self.assertEqual([r["id"] for r in data["rows"]], ["REF:FEAT-001"], "no CR feature row")
        item = data["changes"][0]
        self.assertEqual(item["id"], "REF:CR-001")
        self.assertEqual(item["feature"], "REF:FEAT-001")
        self.assertEqual(item["stage"], "build")
        self.assertEqual(item["acceptState"], "fresh")
        self.assertEqual(item["tasksState"], "confirmed")
        self.assertEqual(item["planState"], "present")
        self.assertEqual(item["criteria"], ["CR-001-AC-1", "CR-001-AC-2"])
        self.assertEqual(item["mustNotChange"], ["AC-001-2"])
        self.assertEqual(item["tasks"], ["REF:TASK-001-3", "REF:TASK-001-4"])
        self.assertEqual((item["taskCount"], item["doneTasks"]), (2, 0))
        self.assertEqual(item["path"], "work/general/FEAT-001/changes/CR-001/CR-001.md")

    def test_cr_tasks_are_rows_of_the_same_feature(self):
        cr = self.open()
        self.run_to_plan(cr)
        rows = data_export.export_tasks(self.root, ["REF"])["rows"]
        mine = [r for r in rows if r["change"]]
        self.assertEqual([r["id"] for r in mine], ["REF:TASK-001-3", "REF:TASK-001-4"])
        self.assertTrue(all(r["feature"] == "REF:FEAT-001" for r in mine))
        self.assertTrue(all(r["change"] == "REF:CR-001" for r in mine))
        own = [r for r in rows if not r["change"]]
        self.assertEqual([r["id"] for r in own], ["REF:TASK-001-1", "REF:TASK-001-2"])


class ConsoleTests(Nested):
    def test_options_list_the_nested_crs_and_offer_change(self):
        cr = self.open()
        offered = console_act.options(self.root, "REF:FEAT-001")
        self.assertEqual([a["action"] for a in offered["actions"]], ["change"])
        self.assertEqual([c["id"] for c in offered["changes"]], [cr])
        self.assertNotIn("increment", [a for a in console_act.ACTIONS])

    def test_the_cr_page_offers_accept_then_confirm(self):
        cr = self.open()
        self.write(cr)
        offered = console_act.options(self.root, f"REF:{cr}")
        by = {a["action"]: a for a in offered["actions"]}
        self.assertTrue(by["cr-accept"]["enabled"], by["cr-accept"])
        self.assertFalse(by["cr-tasks-confirm"]["enabled"])
        self.accept(cr)
        changes.draft_tasks(self.base, "FEAT-001", cr)
        offered = console_act.options(self.root, f"REF:{cr}")
        by = {a["action"]: a for a in offered["actions"]}
        self.assertFalse(by["cr-accept"]["enabled"])
        self.assertTrue(by["cr-tasks-confirm"]["enabled"], by["cr-tasks-confirm"])


class AnswerRoutingTests(Nested):
    def test_a_wording_answer_on_a_touched_feature_opens_a_nested_cr(self):
        self.assertTrue(recordops._needs_change_request(self.ctx(), "FEAT-001"))
        plan = recordops.new_plan(self.ctx())
        made = recordops._answer_change(
            self.ctx(),
            "FEAT-001",
            "5 days ago",
            "6 days ago",
            {"decided_by": "self"},
            "DEC-001",
            plan,
            {"title": "Window"},
        )
        self.assertEqual(made, "CR-001")
        path = plan.creates[paths.cr_file(self.base, "FEAT-001", "CR-001")]
        self.assertIn("## Proposed wording", path)
        self.assertIn("decision: DEC-001", path)


class DesignTests(Nested):
    """A change to a feature with screens is design work first, through the named skill."""

    def choose(self, skill):
        from kitlib import stack, workspace

        path = stack.path_for(workspace.find_root(self.root), "REF")
        data = stack.load(path) or {}
        data.setdefault("tooling", {})["design_skill"] = skill
        stack.save(path, data)

    def test_a_ui_change_names_the_design_step_and_its_plan_waits(self):
        from kitlib import designflow

        self.choose("design-engine")
        designflow.folder(self.base, "FEAT-001").mkdir(parents=True)
        plan, _ = recordops.change_of(self.ctx(), "FEAT-001", "Bigger total", "asked", {})
        step = next((s for s in plan.summary if "design-engine draws" in s), None)
        self.assertIsNotNone(step, plan.summary)
        self.assertIn("brief --mode redesign", step)
        recordops.execute(self.ctx(), plan, "change-nested", ", ".join(plan.made))
        cr = plan.made[0]
        designflow.update(self.base, "FEAT-001", {"design_gate": "plan", "design": "redesign"})
        self.write(cr)
        self.accept(cr)
        changes.draft_tasks(self.base, "FEAT-001", cr)
        changes.confirm_tasks(self.base, "FEAT-001", cr)
        held = changes.plan_gate(self.base, "FEAT-001", cr)
        self.assertTrue(any("design for FEAT-001" in h for h in held), held)
        designflow.update(self.base, "FEAT-001", {"design": "confirmed"})
        # The screens build on the project design set: the plan waits for it too.
        self.assertTrue(
            any("design set" in h for h in changes.plan_gate(self.base, "FEAT-001", cr))
        )
        designflow.update(self.base, None, {"design": "confirmed"})
        self.assertEqual(changes.plan_gate(self.base, "FEAT-001", cr), [])

    def test_a_change_with_no_screens_has_no_design_step(self):
        self.choose("design-engine")
        plan, _ = recordops.change_of(self.ctx(), "FEAT-001", "New rule", "asked", {})
        self.assertFalse(any("draws" in s for s in plan.summary), plan.summary)


class CrScriptTests(Nested):
    def test_check_and_list_do_not_crash_on_options_they_lack(self):
        import subprocess
        import sys

        script = test_increment.ROOT / "skills/sw-craft/scripts/cr.py"
        for argv in (["check", "--cr", "CR-009"], ["list"]):
            run = subprocess.run(
                [sys.executable, str(script), *argv, "--cwd", str(self.root)],
                capture_output=True,
                text=True,
            )
            self.assertNotIn("AttributeError", run.stderr, run.stderr)
            self.assertNotIn("Traceback", run.stderr, run.stderr)


if __name__ == "__main__":
    unittest.main()
