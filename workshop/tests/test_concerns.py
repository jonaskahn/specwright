"""Technical concerns: raised at any station or by the builder, decided by a person."""

import argparse
import importlib.util
import subprocess
import sys
from pathlib import Path

from kitlib import chain, concerns, frontmatter, handoff, recordops, task_validation
from tests import test_task_progress
from tests.test_workflow import WorkflowTestCase

SCRIPTS = Path(__file__).resolve().parents[2] / "skills"
RECORD = SCRIPTS / "_shared/scripts/record.py"
FORGE = SCRIPTS / "sw-forge/scripts/forge.py"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


forge = _load("forge_for_concerns", FORGE)
finish = _load("finish_for_concerns", SCRIPTS / "_shared/scripts/finish.py")
start = _load("start_for_concerns", SCRIPTS / "sw-start/scripts/start.py")

TECH_TASK = (
    "### TASK-001-3 — [backend] Keep exchange rates for five minutes\n"
    "Status: {state}\n"
    "Traces to: {trace}\n"
    "Do:\n"
    "  1. Keep each rate for five minutes after it is read.\n"
    "Done when: the refund list makes one rate lookup per currency\n"
    "{evidence}\n"
)


class ConcernCase(WorkflowTestCase):
    """Fixtures only; the tests live in the classes below."""

    signoff = "optional"
    # The fixture helpers only; subclassing would run that file's tests a second time.
    tasks = test_task_progress.TaskProgressTests.tasks
    accepted = test_task_progress.TaskProgressTests.accepted

    def setUp(self):
        super().setUp()
        self.ctx = recordops.Ctx(self.root, "REF", "sw-craft", today="2026-12-09")

    def run_plan(self, plan, action="test"):
        recordops.execute(self.ctx, plan, action, "REF")
        return plan.made

    def raise_one(self, raised_by="sw-craft", touches=("FEAT-001",), fix=""):
        plan = concerns.concern_new(
            self.ctx, "Rates read per row", "cache", "40 queries", list(touches), raised_by, fix
        )
        return self.run_plan(plan)[0]

    def decision(self):
        who = recordops.decision_fields(self.ctx, "", "", "", "", "")
        plan, identity = recordops.decision_new(
            self.ctx, "Cache rates in process", ["FEAT-001"], who, "Five minutes", "", []
        )
        self.run_plan(plan)
        return identity

    def fm(self, identity):
        path = next((self.base / "records/concerns").glob(f"{identity}--*.md"))
        return frontmatter.parse(path.read_text()).fm

    def add_technical_task(self, trace, state="not-started", evidence=""):
        path = self.base / "work/general/FEAT-001/FEAT-001.tasks.md"
        block = TECH_TASK.format(state=state, trace=trace, evidence=evidence)
        path.write_text(path.read_text() + block)

    def forge_concern(self, task, absorbed=None, block=False):
        args = argparse.Namespace(
            task=task,
            kind="performance",
            title="List runs a query per row",
            evidence="40 queries",
            absorbed=absorbed,
            block=block,
            scope=None,
            cwd=str(self.root),
        )
        return forge.raise_concern(self.root, args)


class ConcernTests(ConcernCase):
    # ---- the record -------------------------------------------------------------------------

    def test_a_station_raises_an_open_concern_even_before_any_feature(self):
        identity = self.raise_one(raised_by="sw-start", touches=())
        self.assertEqual(identity, "TC-001")
        fm = self.fm(identity)
        self.assertEqual((fm["status"], fm["kind"], fm["touches"]), ("open", "cache", []))
        self.assertEqual([r["id"] for r in concerns.listing(self.base)["open"]], ["TC-001"])

    def test_the_record_passes_lint_and_shows_on_the_records_board(self):
        self.raise_one()
        done = subprocess.run(
            [sys.executable, str(SCRIPTS / "_shared/scripts/sw_lint.py"), "--root", str(self.root)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertNotIn("records/concerns", done.stdout + done.stderr)
        board = (self.base / "records/concerns/INDEX.md").read_text()
        self.assertIn("TC-001", board)
        self.assertIn("1 open", board)

    def test_raised_by_and_kind_are_checked(self):
        with self.assertRaisesRegex(recordops.RecordError, "raised by"):
            concerns.concern_new(self.ctx, "x", "cache", "", [], "someone")
        with self.assertRaisesRegex(recordops.RecordError, "kind must be"):
            concerns.concern_new(self.ctx, "x", "speed", "", [], "sw-craft")
        with self.assertRaisesRegex(recordops.RecordError, "only the builder absorbs"):
            concerns.concern_new(self.ctx, "x", "cache", "", [], "sw-craft", fix="done")

    # ---- deciding -----------------------------------------------------------------------------

    def test_task_feature_and_reject_cite_a_real_decision_and_defer_a_reason(self):
        identity = self.raise_one()
        for outcome in ("task", "feature", "reject"):
            with self.assertRaisesRegex(recordops.RecordError, "cites the decision"):
                concerns.concern_decide(self.ctx, identity, outcome)
        with self.assertRaisesRegex(recordops.RecordError, "no decision DEC-009"):
            concerns.concern_decide(self.ctx, identity, "task", "DEC-009")
        with self.assertRaisesRegex(recordops.RecordError, "defer needs --why"):
            concerns.concern_decide(self.ctx, identity, "defer")

    def test_a_deferred_concern_is_listed_and_decided_again(self):
        identity = self.raise_one()
        self.run_plan(concerns.concern_decide(self.ctx, identity, "defer", why="after launch"))
        self.assertEqual([r["id"] for r in concerns.listing(self.base)["deferred"]], [identity])
        with self.assertRaisesRegex(recordops.RecordError, "deferred: decide it again"):
            concerns.concern_close(self.ctx, identity)
        dec = self.decision()
        self.run_plan(concerns.concern_decide(self.ctx, identity, "reject", dec, "not needed"))
        fm = self.fm(identity)
        self.assertEqual((fm["status"], fm["outcome"], fm["decision"]), ("closed", "reject", dec))
        with self.assertRaisesRegex(recordops.RecordError, "is closed"):
            concerns.concern_decide(self.ctx, identity, "defer", why="again")

    def test_a_decided_concern_is_not_decided_twice(self):
        identity = self.raise_one()
        self.run_plan(concerns.concern_decide(self.ctx, identity, "task", self.decision()))
        with self.assertRaisesRegex(recordops.RecordError, "only a deferred one"):
            concerns.concern_decide(self.ctx, identity, "feature", "DEC-001")

    # ---- technical tasks ----------------------------------------------------------------------

    def test_technical_tasks_join_a_started_feature_and_close_the_concern_when_done(self):
        self.accepted()
        self.tasks(one="in-progress")
        identity = self.raise_one()
        self.run_plan(concerns.concern_decide(self.ctx, identity, "task", self.decision()))
        with self.assertRaisesRegex(recordops.RecordError, "no task traces to it yet"):
            concerns.concern_close(self.ctx, identity)

        self.add_technical_task(identity)
        _, findings, _ = task_validation.check(self.base, "FEAT-001")
        self.assertFalse([f for f in findings if "TASK-001-3" in f or identity in f], findings)
        self.assertEqual([r["id"] for r in concerns.listing(self.base)["in_work"]], [identity])
        with self.assertRaisesRegex(recordops.RecordError, "TASK-001-3 is not-started"):
            concerns.concern_close(self.ctx, identity)

        self.tasks(one="in-progress")
        self.add_technical_task(identity, "done", "Evidence: one lookup per currency")
        self.assertEqual(
            [r["id"] for r in concerns.listing(self.base)["ready_to_close"]], [identity]
        )
        self.run_plan(concerns.concern_close(self.ctx, identity, "rates cached"))
        self.assertEqual(self.fm(identity)["status"], "closed")

    def test_a_task_may_not_trace_to_an_open_rejected_or_feature_concern(self):
        self.accepted()
        self.tasks()
        identity = self.raise_one()
        self.add_technical_task(identity)
        _, findings, _ = task_validation.check(self.base, "FEAT-001")
        self.assertIn(f"TASK-001-3: traces to {identity}, which is still open", " ".join(findings))
        self.run_plan(concerns.concern_decide(self.ctx, identity, "feature", self.decision()))
        _, findings, _ = task_validation.check(self.base, "FEAT-001")
        self.assertIn("decided as feature, not as tasks", " ".join(findings))
        self.tasks()
        self.add_technical_task("TC-042")
        _, findings, _ = task_validation.check(self.base, "FEAT-001")
        self.assertIn("TC-042, which is not a recorded concern", " ".join(findings))

    def test_a_feature_concern_waits_for_the_feature_that_names_it(self):
        identity = self.raise_one()
        self.run_plan(concerns.concern_decide(self.ctx, identity, "feature", self.decision()))
        self.assertIn(
            "no technical feature names it",
            " ".join(concerns.unfinished(self.base, identity, "feature")),
        )
        self.draft.write_text(
            self.draft.read_text().replace("status:", f"concern: {identity}\nstatus:", 1)
        )
        waiting = concerns.unfinished(self.base, identity, "feature")
        self.assertTrue(waiting and waiting[0].startswith("FEAT-001 is "), waiting)

    # ---- the builder --------------------------------------------------------------------------

    def test_the_builder_absorbs_only_inside_a_task_in_progress(self):
        self.accepted()
        self.tasks(one="in-progress")
        with self.assertRaisesRegex(ValueError, "TASK-001-2 is not-started"):
            self.forge_concern("TASK-001-2", absorbed="batched the lookup")
        with self.assertRaisesRegex(ValueError, "drop --block"):
            self.forge_concern("TASK-001-1", absorbed="batched", block=True)
        out = self.forge_concern("TASK-001-1", absorbed="batched the lookup")
        fm = self.fm(out["concern"])
        self.assertEqual((fm["status"], fm["outcome"], fm["reported"]), ("closed", "absorb", False))
        self.assertEqual(fm["touches"], ["FEAT-001"])
        listed = concerns.listing(self.base)["absorbed_unreported"]
        self.assertEqual([r["id"] for r in listed], [out["concern"]])

    def test_the_builder_blocks_a_task_on_an_open_concern(self):
        self.accepted()
        self.tasks()
        out = self.forge_concern("TASK-001-2", block=True)
        self.assertTrue(out["blocked"])
        text = (self.base / "work/general/FEAT-001/FEAT-001.tasks.md").read_text()
        self.assertIn("Status: blocked", text)
        self.assertIn(f"Blocked because: {out['concern']} List runs a query per row", text)
        self.assertEqual(self.fm(out["concern"])["status"], "open")

    # ---- hand-off and brief ------------------------------------------------------------------

    def test_finish_reports_absorbed_fixes_once(self):
        self.accepted()
        self.tasks(one="in-progress")
        identity = self.forge_concern("TASK-001-1", absorbed="batched")["concern"]
        found = finish._concerns(self.root, "REF", self.base, "sw-forge")
        self.assertEqual(len(found["absorbed_unreported"]), 1)
        self.assertTrue(self.fm(identity)["reported"])
        self.assertEqual(finish._concerns(self.root, "REF", self.base, "sw-forge"), {})

    def test_an_open_concern_waits_without_stopping_free_work(self):
        found = {"open": ["TC-001 [cache] Rates read per row (FEAT-001)"]}
        going = finish._with_concerns({"mode": "continue", "next_skill": "sw-craft"}, found)
        self.assertEqual(going["mode"], "continue")
        self.assertEqual(going["concerns_waiting"], found["open"])
        ending = finish._with_concerns({"mode": "done", "say": "Planned."}, found)
        self.assertEqual(ending["mode"], "stop")
        self.assertEqual(ending["menu"][0]["skill"], "sw-craft")
        self.assertIn("1 technical concern(s) open", ending["say"])
        noted = finish._with_concerns(
            {"mode": "done"}, {"absorbed_unreported": ["TC-002 [performance] N+1"]}
        )
        self.assertEqual(noted["mode"], "done")
        self.assertIn("Fixed by the builder: TC-002", noted["say"])

    def test_the_brief_counts_concerns(self):
        self.raise_one()
        item = {"scope": "REF", "concerns": start._concern_counts(self.base)}
        lines = start._concern_lines(item)
        self.assertEqual(lines[0], "Technical concerns (REF): 1 open (a person decides).")
        self.assertIn("TC-001 [cache] Rates read per row (FEAT-001)", lines[1])

    def test_the_record_cli_raises_decides_and_lists(self):
        def cli(*args):
            return subprocess.run(
                [sys.executable, str(RECORD), "concern", *args, "--cwd", str(self.root)],
                capture_output=True,
                text=True,
                timeout=60,
            )

        made = cli(
            "new",
            "--title",
            "Legacy API limit",
            "--kind",
            "resilience",
            "--raised-by",
            "sw-start",
            "--evidence",
            "10 requests per second",
        )
        self.assertEqual(made.returncode, 0, made.stderr)
        self.assertEqual(cli("decide", "TC-001", "--outcome", "task").returncode, 2)
        deferred = cli("decide", "TC-001", "--outcome", "defer", "--why", "after the pilot")
        self.assertEqual(deferred.returncode, 0, deferred.stderr)
        listed = cli("list")
        self.assertIn('"deferred"', listed.stdout)
        self.assertIn("TC-001", listed.stdout)


class PostponedConcernTests(ConcernCase):
    """sw-craft may postpone a concern it cannot judge; it must return before the plan."""

    def test_postpone_needs_a_reason_and_the_features_it_waits_for(self):
        identity = self.raise_one(touches=())
        with self.assertRaisesRegex(recordops.RecordError, "postpone needs --why"):
            concerns.concern_postpone(self.ctx, identity, ["FEAT-001"], "")
        with self.assertRaisesRegex(recordops.RecordError, "names the features"):
            concerns.concern_postpone(self.ctx, identity, [], "load unknown")
        self.run_plan(concerns.concern_postpone(self.ctx, identity, ["FEAT-001"], "load unknown"))
        fm = self.fm(identity)
        self.assertEqual(
            (fm["status"], fm["postponed"], fm["touches"]), ("open", "plan", ["FEAT-001"])
        )
        listed = concerns.listing(self.base)
        self.assertEqual(([r["id"] for r in listed["postponed"]], listed["open"]), ([identity], []))

    def test_only_an_open_station_concern_is_postponed(self):
        self.accepted()
        self.tasks(one="in-progress")
        built = self.forge_concern("TASK-001-1", block=True)["concern"]
        with self.assertRaisesRegex(recordops.RecordError, "came from a task"):
            concerns.concern_postpone(self.ctx, built, ["FEAT-001"], "later")
        identity = self.raise_one()
        self.run_plan(concerns.concern_decide(self.ctx, identity, "defer", why="after launch"))
        with self.assertRaisesRegex(recordops.RecordError, "only an open concern"):
            concerns.concern_postpone(self.ctx, identity, ["FEAT-001"], "later")

    def test_a_postponed_concern_stops_no_business_run(self):
        ended = finish._with_concerns(
            {"mode": "done", "say": "Features written."}, {"postponed": ["TC-001 [cache] x"]}
        )
        self.assertEqual(ended["mode"], "done")
        self.assertNotIn("concerns_waiting", ended)

    def test_it_holds_the_plan_of_the_features_it_touches_until_decided(self):
        identity = self.raise_one()
        self.run_plan(concerns.concern_postpone(self.ctx, identity, ["FEAT-001"], "load unknown"))
        held = [p for p in chain.plan_gate(self.base, "FEAT-001") if "technical concern" in p]
        self.assertEqual(len(held), 1)
        self.assertIn(f"technical concern {identity} is open", held[0])
        self.assertIn(held[0], chain.gate(self.base, "plans"))
        self.run_plan(concerns.concern_decide(self.ctx, identity, "defer", why="pilot first"))
        self.assertFalse([p for p in chain.plan_gate(self.base, "FEAT-001") if identity in p])

    def test_an_open_concern_left_undecided_holds_the_plan_too(self):
        identity = self.raise_one()
        self.assertTrue([p for p in chain.plan_gate(self.base, "FEAT-001") if identity in p])

    def test_a_builder_concern_never_holds_the_plan(self):
        self.accepted()
        self.tasks(one="in-progress")
        identity = self.forge_concern("TASK-001-2", block=True)["concern"]
        self.assertFalse([p for p in chain.plan_gate(self.base, "FEAT-001") if identity in p])

    def test_the_plan_row_waits_for_the_decision(self):
        row = {
            "id": "REF:FEAT-001",
            "station": "plan",
            "condition": "complete",
            "concerns": ["TC-001 Rates read per row"],
        }
        self.assertTrue(handoff._row_next(row, None, "optional").get("complete"))
        row["condition"] = "not-started"
        waiting = handoff._row_next(row, None, "optional")
        self.assertEqual(waiting["wait"], "input")
        self.assertIn("decide technical concern TC-001", waiting["why"])
        row["concerns"] = []
        self.assertEqual(handoff._row_next(row, None, "optional")["skill"], "sw-forge")

    def test_annotate_reads_the_concerns_from_records(self):
        identity = self.raise_one()
        self.run_plan(concerns.concern_postpone(self.ctx, identity, ["FEAT-001"], "load unknown"))
        rows = handoff.annotate(self.root, "REF", [{"id": "REF:FEAT-001"}])
        self.assertEqual(rows[0]["concerns"], [f"{identity} Rates read per row"])

    def test_the_cli_postpones(self):
        self.raise_one(touches=())
        done = subprocess.run(
            [
                sys.executable,
                str(RECORD),
                "concern",
                "postpone",
                "TC-001",
                "--touches",
                "FEAT-001",
                "--why",
                "no load figures yet",
                "--cwd",
                str(self.root),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.fm("TC-001")["postponed"], "plan")
