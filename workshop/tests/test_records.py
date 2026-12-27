"""Question, decision, reservation, split and registry scripts: validated, logged and undoable."""

import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

from kitlib import (
    frontmatter,
    graph,
    graph_query,
    groups,
    hashing,
    miniyaml,
    paths,
    recordops,
    rtm,
    schema,
    writelog,
)
from tests.test_workflow import WorkflowTestCase

SCRIPT = Path(__file__).resolve().parents[2] / "skills/_shared/scripts/record.py"
SNAPSHOT = (
    "---\nid: SRC-0001\ntype: snapshot\nstatus: raw\ntitle: Policy\naliases: []\n---\n"
    "Refunds close after 14 days.\n\nPayout needs approval.\n"
)
WHO = ["--decided-by-role", "PO", "--decided-by-name", "Lan", "--decided-by-account", "712020:aa11"]
URL = ["--evidence-kind", "url", "--evidence-ref", "https://example.test/minutes/1"]


class RecordTests(WorkflowTestCase):
    def setUp(self):
        super().setUp()
        (self.base / "inputs/sources/SRC-0001.md").write_text(SNAPSHOT)
        self.ctx = recordops.Ctx(self.root, "REF", "sw-craft", today="2026-11-12")

    def test_a_feature_moved_to_another_group_leaves_no_drift(self):
        home = self.base / "work/general/FEAT-002"
        with writelog.operation(self.ctx.log, "sw-craft", "split", "FEAT-002") as op:
            for name in (".gitkeep", "FEAT-002.feature.md"):
                home.mkdir(parents=True, exist_ok=True)
                (home / name).write_text("x\n")
                op.wrote(home / name)
        before = writelog.drift(self.ctx.log)
        moved = recordops.regroup(self.ctx, "FEAT-002", "billing")
        self.assertEqual(moved["moved"], "yes")
        self.assertEqual(writelog.drift(self.ctx.log), before)
        (self.base / "work/billing/FEAT-002/.gitkeep").unlink()
        self.assertEqual(writelog.drift(self.ctx.log), before, "a feature took its place")

    def edit_manifest(self, change):
        path = self.base / "project.yaml"
        data = miniyaml.loads(path.read_text())
        change(data)
        path.write_text(miniyaml.dumps(data))

    def snapshot_of_tree(self):
        return {
            p.relative_to(self.base).as_posix(): p.read_bytes()
            for p in sorted(self.base.rglob("*"))
            if p.is_file() and ".metadata/generated/graph" not in p.as_posix()
        }

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args, "--cwd", str(self.root)],
            capture_output=True,
            text=True,
            timeout=60,
        )

    def test_backup_cli_archives_an_authored_artifact_only(self):
        done = self.cli("backup", "work/general/FEAT-001/FEAT-001.feature.md")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(len(list((self.base / ".metadata/run/history").rglob("*.bak"))), 1)
        refused = self.cli("backup", "inputs/sources/SRC-0001.md")
        self.assertEqual(refused.returncode, 2)
        planned = self.cli("backup", "work/general/FEAT-001/FEAT-001.feature.md", "--dry-run")
        self.assertIn("plan:", planned.stdout)

    def make_question(self, **kwargs):
        values = {
            "title": "Which refund window applies",
            "affects": ["FEAT-001"],
            "owner": "PO",
            "raised_from": ["SRC-0001:L8"],
        }
        values.update(kwargs)
        plan = recordops.question_new(self.ctx, **values)
        recordops.execute(self.ctx, plan, "q-new", "REF:" + plan.made[0])
        return plan.made[0]

    # ---- questions

    def test_dry_run_writes_nothing(self):
        before = self.snapshot_of_tree()
        result = self.cli(
            "q", "new", "--title", "Window?", "--affects", "FEAT-001", "--owner", "PO", "--dry-run"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("create records/questions/Q-001--window.md", result.stdout)
        self.assertEqual(before, self.snapshot_of_tree())
        self.assertEqual(writelog.read(self.base / ".metadata/write-log.md"), [])

    def test_question_is_named_cited_logged_and_counted_on_the_board(self):
        ident = self.make_question(quote="Refunds close after 14 days")
        path = self.base / "records/questions/Q-001--which-refund-window-applies.md"
        self.assertEqual(ident, "Q-001")
        fm, body = frontmatter.split(path.read_text())
        self.assertEqual(fm["status"], "proposed")
        self.assertEqual(fm["affects"], ["FEAT-001"])
        self.assertRegex(fm["raised_from"][0], r"^SRC-0001:L8#[0-9a-f]{4}$")
        self.assertIn("> Refunds close after 14 days.", body)
        self.assertEqual(fm["sources"], ["SRC-0001"])
        entries = writelog.read(self.base / ".metadata/write-log.md")
        self.assertEqual([e.kind for e in entries], ["INTENT", "RESULT"])
        self.assertTrue(
            any(f.startswith("file=records/questions/Q-001--") for f in entries[1].fields)
        )
        rows = graph_query.board(graph_query.Store(self.root, "REF"))
        row = next(r for r in rows if r["id"] == "REF:FEAT-001")
        self.assertEqual(row["blocked_by_q"], ["REF:Q-001"])
        self.assertEqual(writelog.drift(self.base / ".metadata/write-log.md"), [])

    def test_invalid_questions_are_refused_before_any_write(self):
        before = self.snapshot_of_tree()
        cases = [
            {"affects": ["FEAT-099"]},
            {"affects": []},
            {"raised_from": ["SRC-0001:L99"]},
            {"raised_from": ["SRC-0001:L8"], "quote": "refunds never close"},
            {"due": "next week"},
            {"title": "  "},
        ]
        for case in cases:
            with self.assertRaises(recordops.RecordError, msg=case):
                values = {"title": "T", "affects": ["FEAT-001"], "owner": "PO", **case}
                recordops.question_new(self.ctx, **values)
        self.assertEqual(before, self.snapshot_of_tree())

    def test_a_withdrawn_question_keeps_its_id(self):
        self.make_question()
        plan = recordops.question_withdraw(self.ctx, "Q-001", "Duplicate of policy")
        recordops.execute(self.ctx, plan, "q-withdraw", "REF:Q-001")
        withdrawn = next((self.base / "records" / "questions").glob("Q-001--*.md"))
        self.assertEqual(frontmatter.split(withdrawn.read_text())[0]["status"], "withdrawn")
        self.assertEqual(self.make_question(title="Second question"), "Q-002")
        with self.assertRaises(recordops.RecordError):
            recordops.question_withdraw(self.ctx, "Q-001", "again")

    def test_answering_records_a_decision_and_closes_the_question(self):
        self.make_question()
        who = recordops.decision_fields(
            self.ctx, "PO", "Lan", "712020:aa11", "url", "https://example.test/minutes/1"
        )
        plan = recordops.question_answer(
            self.ctx, "Q-001", "Use the 14 day window.", who, no_change=["FEAT-001"]
        )
        recordops.execute(self.ctx, plan, "q-answer", "REF:Q-001")
        q = frontmatter.split(
            next((self.base / "records" / "questions").glob("Q-001--*.md")).read_text()
        )[0]
        self.assertEqual((q["status"], q["decision"]), ("answered", "DEC-001"))
        dec = frontmatter.split(
            next((self.base / "records" / "decisions").glob("DEC-001--*.md")).read_text()
        )[0]
        self.assertEqual(
            {k: dec["decided_by"][k] for k in ("role", "name", "account_id")},
            {"role": "PO", "name": "Lan", "account_id": "712020:aa11"},
        )
        self.assertEqual(dec["decided_by"]["user"], "tester")
        self.assertEqual((dec["answers"], dec["affects"]), (["Q-001"], ["FEAT-001"]))
        self.assertEqual(dec["evidence_url"], "https://example.test/minutes/1")
        rows = graph_query.board(graph_query.Store(self.root, "REF"))
        self.assertEqual(next(r for r in rows if r["id"] == "REF:FEAT-001")["open_q"], [])

    def answerer(self):
        return recordops.decision_fields(self.ctx, "PO", "Lan", "", "url", "https://e.test/a")

    def test_an_answer_must_say_what_it_changes_in_each_affected_feature(self):
        self.make_question()
        with self.assertRaisesRegex(recordops.RecordError, "never guess: FEAT-001 needs --amend"):
            recordops.question_answer(self.ctx, "Q-001", "14 days.", self.answerer())
        with self.assertRaisesRegex(recordops.RecordError, "does not name that feature"):
            recordops.question_answer(
                self.ctx, "Q-001", "14 days.", self.answerer(), no_change=["FEAT-001", "FEAT-002"]
            )
        with self.assertRaisesRegex(recordops.RecordError, "choose one"):
            recordops.question_answer(
                self.ctx,
                "Q-001",
                "14 days.",
                self.answerer(),
                ["FEAT-001||a||b"],
                ["FEAT-001"],
            )

    def test_an_answer_is_written_back_into_the_draft_feature(self):
        who = recordops.decision_fields(self.ctx, "PO", "Lan", "", "url", "https://e.test/s")
        split = recordops.accept_split(self.ctx, ["Payout"], [], "Refund journeys", who)
        recordops.execute(self.ctx, split, "accept-split", "x")
        self.make_question(affects=["FEAT-001"])
        self.make_question(title="Which currency", affects=["FEAT-001"])
        listing = "## Open questions\n- Q-001 Which refund window applies\n- Q-002 Which currency\n"
        text = self.draft.read_text().replace("status: in-review", "status: draft")
        text = text.replace("## Open questions\nNone\n", listing)
        self.draft.write_text(hashing.stamp(text))
        plan = recordops.question_answer(
            self.ctx, "Q-001", "Use 14 days.", self.answerer(), no_change=["FEAT-001"]
        )
        recordops.execute(self.ctx, plan, "q-answer", "REF:Q-001")
        feature_doc = self.draft.read_text()
        self.assertIn("- Q-002 Which currency", feature_doc)
        self.assertNotIn("Q-001", feature_doc)
        self.assertFalse(hashing.needs_stamp(feature_doc))

    def test_the_decision_records_what_it_changed_per_feature(self):
        self.make_question()
        plan = recordops.question_answer(
            self.ctx, "Q-001", "Use 14 days.", self.answerer(), no_change=["FEAT-001"]
        )
        recordops.execute(self.ctx, plan, "q-answer", "REF:Q-001")
        dec = frontmatter.split(
            next((self.base / "records" / "decisions").glob("DEC-001--*.md")).read_text()
        )[0]
        self.assertEqual(dec["reflected"], {"FEAT-001": "none"})

    def test_an_approved_feature_keeps_its_text_when_a_question_about_it_is_answered(self):
        before = self.draft.read_text()
        self.make_question()
        plan = recordops.question_answer(
            self.ctx, "Q-001", "Use 14 days.", self.answerer(), no_change=["FEAT-001"]
        )
        recordops.execute(self.ctx, plan, "q-answer", "REF:Q-001")
        self.assertEqual(self.draft.read_text(), before)

    def test_a_dev_question_is_answered_into_the_plan_and_never_the_feature(self):
        before = self.draft.read_text()
        with self.assertRaisesRegex(recordops.RecordError, "needs --why"):
            recordops.question_new(
                self.ctx, "Which queue?", ["FEAT-001"], "Dev", stage="dev", status="open"
            )
        self.make_question(
            title="Which queue", stage="dev", why="Only the codebase shows it.", status="open"
        )
        plan_file = self.base / "work/general/FEAT-001/plans/FEAT-001.plan.md"
        plan_file.parent.mkdir(parents=True, exist_ok=True)
        plan_file.write_text("## Approach\nx\n\n## Open Dev questions\n- Q-001 Which queue\n")
        plan = recordops.question_answer(
            self.ctx, "Q-001", "Use the refunds queue.", self.answerer(), no_change=["FEAT-001"]
        )
        recordops.execute(self.ctx, plan, "q-answer", "REF:Q-001")
        self.assertIn(
            "None — resolved:\n- Q-001 answered by DEC-001: Use the refunds queue.",
            plan_file.read_text(),
        )
        self.assertEqual(self.draft.read_text(), before)

    def test_withdrawing_a_question_takes_it_out_of_the_draft_feature(self):
        self.make_question()
        text = self.draft.read_text().replace("status: in-review", "status: draft")
        text = text.replace(
            "## Open questions\nNone\n", "## Open questions\n- Q-001 Which window\n"
        )
        self.draft.write_text(hashing.stamp(text))
        plan = recordops.question_withdraw(self.ctx, "Q-001", "Duplicate")
        recordops.execute(self.ctx, plan, "q-withdraw", "REF:Q-001")
        self.assertIn("None — resolved:\n- Q-001 withdrawn: Duplicate", self.draft.read_text())

    def test_a_question_can_move_between_stages_with_a_reason(self):
        self.make_question()
        plan = recordops.question_stage(self.ctx, "Q-001", "dev", "Only Dev can tell")
        recordops.execute(self.ctx, plan, "q-stage", "REF:Q-001")
        fm = frontmatter.split(
            next((self.base / "records" / "questions").glob("Q-001--*.md")).read_text()
        )[0]
        self.assertEqual(fm["stage"], "dev")
        with self.assertRaisesRegex(recordops.RecordError, "stage must be"):
            recordops.question_stage(self.ctx, "Q-001", "later", "x")

    # ---- decisions

    def test_decisions_need_a_listed_decider_and_acceptable_evidence(self):
        def fields(
            role="PO", name="Lan", account="712020:aa11", kind="url", ref="https://e.test/1"
        ):
            return recordops.decision_fields(self.ctx, role, name, account, kind, ref)

        self.assertEqual(fields()["evidence_kind"], "url")
        for bad in (
            {"name": "Stranger"},
            {"role": "Dev"},
            {"name": ""},
            {"account": "someone-else"},
            {"kind": "chat", "ref": "https://chat.test/1"},  # chat is opt-in
            {"kind": "smoke-signal"},
            {"ref": ""},
            {"ref": "http://insecure.test"},
        ):
            with self.assertRaises(recordops.RecordError, msg=bad):
                fields(**bad)

    def test_chat_evidence_is_accepted_only_when_the_manifest_allows_it(self):
        self.edit_manifest(lambda data: data["evidence"]["allowed_kinds"].append("chat"))
        who = recordops.decision_fields(
            self.ctx, "PO", "Lan", "", "chat", "https://chat.test/thread/9"
        )
        self.assertEqual(who["evidence_kind"], "chat")
        with self.assertRaises(recordops.RecordError):
            recordops.decision_fields(self.ctx, "PO", "Lan", "", "chat", "thread 9")

    def test_without_approvers_a_decision_keeps_who_decided(self):
        self.edit_manifest(lambda data: data.update(approvers=[]))
        who = recordops.decision_fields(self.ctx, "PO", "Lan", "", "url", "https://e.test/1")
        self.assertEqual((who["decided_by"]["role"], who["decided_by"]["name"]), ("PO", "Lan"))
        result = self.cli("dec", "new", "--title", "T", "--affects", "FEAT-001", *WHO, *URL)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_new_decision_supersedes_an_older_one(self):
        who = recordops.decision_fields(self.ctx, "PO", "Lan", "", "url", "https://e.test/1")
        first, _ = recordops.decision_new(self.ctx, "Window is 14 days", ["FEAT-001"], who)
        recordops.execute(self.ctx, first, "dec-new", "REF:DEC-001")
        second, ident = recordops.decision_new(
            self.ctx, "Window is 30 days", ["FEAT-001"], who, supersedes=["DEC-001"]
        )
        recordops.execute(self.ctx, second, "dec-new", "REF:" + ident)
        old = frontmatter.split(
            next((self.base / "records" / "decisions").glob("DEC-001--*.md")).read_text()
        )[0]
        self.assertEqual(old["status"], "superseded")
        self.assertEqual(ident, "DEC-002")

    # ---- reservations, splits, registry

    def test_reserving_features_names_them_and_refuses_a_taken_alias(self):
        plan = recordops.reserve_features(self.ctx, ["Payout|LEG-300,payout-flow", "Cancel"])
        recordops.execute(self.ctx, plan, "reserve-feat", ", ".join(plan.made))
        self.assertEqual(plan.made, ["FEAT-002", "FEAT-003"])
        table = rtm.read_table(
            self.base / ".metadata/id-registry.md", list(schema.REGISTRY_COLUMNS)
        ).table
        self.assertEqual(table.value("REF:FEAT-002", "Title"), "Payout")
        self.assertEqual(table.value("REF:FEAT-002", "Aliases"), "LEG-300|payout-flow")
        self.assertEqual(table.value("REF:FEAT-003", "State"), "reserved")
        with self.assertRaisesRegex(recordops.RecordError, "already names REF:FEAT-002"):
            recordops.reserve_features(self.ctx, ["Other|leg-300"])
        self.assertEqual(graph_query.Store(self.root, "REF").resolve("LEG-300"), "REF:FEAT-002")

    def test_accept_split_reserves_creates_and_decides_in_one_operation(self):
        who = recordops.decision_fields(self.ctx, "PO", "Lan", "", "url", "https://e.test/split")
        plan = recordops.accept_split(
            self.ctx, ["Payout|LEG-300", "Cancel|LEG-400"], ["FEAT-001"], "General", who
        )
        warnings = recordops.execute(self.ctx, plan, "accept-split", ", ".join(plan.made))
        self.assertEqual(warnings, [])
        self.assertEqual(plan.made, ["FEAT-002", "FEAT-003", "DEC-001"])
        self.assertEqual(
            groups.features(self.base, "general"), ["FEAT-001", "FEAT-002", "FEAT-003"]
        )
        self.assertEqual(groups.names(self.base), ["general"])
        store = graph_query.Store(self.root, "REF")
        members = sorted(
            e.src for e in store.edges_for({"REF:group/general"}, "in") if e.rel == "member_of"
        )
        self.assertEqual(members, ["REF:FEAT-001", "REF:FEAT-002", "REF:FEAT-003"])
        entries = writelog.read(self.base / ".metadata/write-log.md")
        self.assertEqual([e.kind for e in entries], ["INTENT", "RESULT"])
        self.assertEqual(graph.check(self.root, "REF").count("REF: graph is stale; run build"), 0)

    def test_foundation_is_reserved_as_feature_zero_even_after_other_features(self):
        who = recordops.decision_fields(self.ctx, "PO", "Lan", "", "url", "https://e.test/split")
        first = recordops.accept_split(self.ctx, ["Payout"], [], "Payouts", who)
        recordops.execute(self.ctx, first, "accept-split", ", ".join(first.made))
        plan = recordops.accept_split(self.ctx, [], [], "", who, foundation=True)
        recordops.execute(self.ctx, plan, "accept-split", ", ".join(plan.made))
        self.assertEqual(plan.made[0], "FEAT-000")
        self.assertEqual(groups.names(self.base)[0], "foundation", "the foundation group leads")
        self.assertEqual(paths.group_of(self.base, "FEAT-000"), "foundation")
        table = rtm.read_table(
            self.base / ".metadata/id-registry.md", list(schema.REGISTRY_COLUMNS)
        ).table
        self.assertEqual(table.value("REF:FEAT-000", "Title"), "Set up project foundation")
        self.assertEqual(table.value("REF:FEAT-000", "Aliases"), "foundation")
        later = recordops.reserve_features(self.ctx, ["Cancel"])
        self.assertEqual(later.made, ["FEAT-003"])

    def test_the_foundation_is_its_own_split(self):
        who = recordops.decision_fields(self.ctx, "PO", "Lan", "", "url", "https://e.test/split")
        with self.assertRaisesRegex(recordops.RecordError, "its own split"):
            recordops.accept_split(self.ctx, ["Payout"], [], "Payouts", who, foundation=True)

    def test_a_second_foundation_is_refused(self):
        plan = recordops.reserve_foundation(self.ctx)
        recordops.execute(self.ctx, plan, "reserve-feat", ", ".join(plan.made))
        with self.assertRaisesRegex(recordops.RecordError, "FEAT-000 is already used"):
            recordops.reserve_foundation(self.ctx)

    def test_a_failed_split_undoes_every_write_and_logs_the_error(self):
        who = recordops.decision_fields(self.ctx, "PO", "Lan", "", "url", "https://e.test/split")
        before = self.snapshot_of_tree()
        plan = recordops.accept_split(self.ctx, ["Payout"], [], "Journeys", who)
        with (
            patch("kitlib.recordops.rtm.registry_upsert", side_effect=OSError("disk full")),
            self.assertRaises(OSError),
        ):
            recordops.execute(self.ctx, plan, "accept-split", "x")
        after = self.snapshot_of_tree()
        after.pop(".metadata/write-log.md", None)
        before.pop(".metadata/write-log.md", None)
        self.assertEqual(before, after)
        self.assertEqual(writelog.read(self.base / ".metadata/write-log.md")[-1].fields[0], "error")
        self.assertEqual(writelog.unfinished(self.base / ".metadata/write-log.md"), [])

    def test_a_refused_reservation_does_not_hold_its_numbers(self):
        refused = recordops.Ctx(self.root, "REF", "sw-start", today="2026-11-12")
        plan = recordops.reserve_foundation(refused)
        with self.assertRaises(ValueError):
            recordops.execute(refused, plan, "accept-split", ", ".join(plan.made))
        retry = recordops.reserve_foundation(self.ctx)
        self.assertEqual(retry.made, plan.made)
        recordops.execute(self.ctx, retry, "accept-split", ", ".join(retry.made))

    def test_accept_split_needs_a_group(self):
        who = recordops.decision_fields(self.ctx, "PO", "Lan", "", "url", "https://e.test/s")
        with self.assertRaisesRegex(recordops.RecordError, "name the group"):
            recordops.accept_split(self.ctx, ["A"], [], "", who)
        with self.assertRaisesRegex(recordops.RecordError, "already lies in group general"):
            recordops.accept_split(self.ctx, [], ["FEAT-001"], "Payouts", who)

    def test_register_follows_column_ownership(self):
        ok = self.cli("register", "FEAT-001", "--set", "Tracker key=PROJ-9", "--as", "sw-ship")
        self.assertEqual(ok.returncode, 0, ok.stderr)
        denied = self.cli("register", "FEAT-001", "--set", "Tracker key=PROJ-8", "--as", "sw-craft")
        self.assertEqual(denied.returncode, 4)
        unknown = self.cli("register", "FEAT-001", "--set", "Colour=red")
        self.assertEqual(unknown.returncode, 2)
        table = rtm.read_table(
            self.base / ".metadata/id-registry.md", list(schema.REGISTRY_COLUMNS)
        ).table
        self.assertEqual(table.value("REF:FEAT-001", "Tracker key"), "PROJ-9")

    # ---- the command line

    def test_cli_creates_a_question_and_reports_json(self):
        result = self.cli(
            "q",
            "new",
            "--title",
            "Window?",
            "--affects",
            "FEAT-001",
            "--owner",
            "PO",
            "--raised-from",
            "SRC-0001:L8",
            "--format",
            "json",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["made"], ["Q-001"])

    def test_cli_exit_codes_for_invalid_and_ask(self):
        bad = self.cli("q", "new", "--title", "T", "--affects", "FEAT-404", "--owner", "PO")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("not defined or reserved", bad.stderr)
        bare = self.cli(
            "dec",
            "new",
            "--title",
            "T",
            "--affects",
            "FEAT-001",
            *WHO,
            "--evidence-kind",
            "chat",
            "--evidence-ref",
            "https://chat.test/1",
        )
        self.assertEqual(bare.returncode, 2)
        self.assertIn("does not accept chat", bare.stderr)
