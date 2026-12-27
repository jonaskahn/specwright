"""The review of the built screens: nothing is right in advance, the owner picks, one re-check."""

import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import designflow, designreview, plan_doc, progress, stack, task_validation
from tests import test_lifecycle, test_workflow
from tests.support import FEATURE_CHECKS, PLAN, TASK_CHECKS, put

ROOT = Path(__file__).resolve().parents[2]


def script(rel):
    spec = importlib.util.spec_from_file_location(Path(rel).stem, ROOT / "skills" / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


forge = script("sw-forge/scripts/forge.py")
handoff = script("_shared/scripts/design_handoff.py")
prompts = script("sw-forge/scripts/task_prompts.py")

FEAT = "FEAT-001"
SCREEN_MAP = """# Screen map

| Screen | Route | Reached from | Milestone | Signed in | Features | Mockup |
| --- | --- | --- | --- | --- | --- | --- |
| Admin | /admin | start | m1 | yes | FEAT-002 | none |
| Refund form | /refund | Home | m1 | yes | FEAT-001 | none |
| Home | / | start | m1 | no | FEAT-001 | none |
"""
DESIGN = """---
version: alpha
name: Shop
colors:
  primary: "#000000"
settings:
  status: confirmed 2026-12-20
  library: docs/designs/
---

## Overview
Quiet counter

## Screens
| screen | file | source | status |
|---|---|---|---|
| Home | — | / | designed |
| Refund form | — | /refund | designed |
"""
FULL_PLAN = PLAN.replace("tasks: []", "tasks: [TASK-001-1, TASK-001-2]") + "".join(
    f"\n### TASK-001-{n} — [backend] Criterion\n\nFiles: src/criterion_{n}.py (changed)\n"
    f"Change: meet criterion {n}.\nTests: criterion {n} input → verified\n"
    for n in (1, 2)
)
SCREENS = ["Refund form", "Home"]


def difference(verdict="screen", screen="Refund form", **more):
    row = {
        "screen": screen,
        "what": "the total stands under the button",
        "proof": "#total top 412 px, button top 360 px at 390 px",
        "verdict": verdict,
        "fix": "move the total above the button",
        "reason": "the button keeps its place on every page" if verdict == "fine" else "",
    }
    return {**row, **more}


def report(*differences, round_=1, screens=SCREENS):
    seen = [
        {"screen": s, "seen": f"http://localhost:3000/{n}, 390 px"} for n, s in enumerate(screens)
    ]
    return {
        "status": "done",
        "skill": "design-engine",
        "round": round_,
        "checks": "88/100",
        "reviewed": seen,
        "differences": list(differences),
    }


class RecordTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.doc = self.base / "work/general/FEAT-001/FEAT-001.feature.md"
        self.doc.parent.mkdir(parents=True)
        self.doc.write_text("---\nid: FEAT-001\ndesign: confirmed\n---\n\n## Goal\n\nx\n")

    def take(self, *rows, round_=1, screens=SCREENS, cover=SCREENS):
        data = report(*rows, round_=round_, screens=screens)
        return designreview.take(self.base, FEAT, None, data, SCREENS, cover)

    def record(self):
        return designreview.load(self.base, FEAT)

    def decide(self, *picks, tokens=()):
        record = self.record()
        designreview.decide(self.base, record, list(picks))
        designreview.approve_tokens(self.base, record, list(tokens))
        designreview.save(self.base, FEAT, None, record)

    def waits(self):
        return designreview.waits(self.base, FEAT)

    def test_no_review_is_open_and_a_clean_one_is_closed(self):
        self.assertIn("start the app", self.waits()[0])
        self.assertEqual(self.take()[0], [])
        self.assertEqual(self.waits(), [])
        self.assertEqual(designreview.summary(self.record()), "design review: no difference")

    def test_every_screen_is_seen_running(self):
        findings, record = self.take(screens=["Home"])
        self.assertIsNone(record)
        self.assertEqual(findings, ["the running screen Refund form was not looked at"])
        data = {**report(), "reviewed": [{"screen": "Home", "seen": ""}]}
        findings, _ = designreview.take(self.base, FEAT, None, data, SCREENS, SCREENS)
        self.assertIn("seen running", findings[0])
        self.assertIsNone(self.record())

    def test_a_difference_needs_a_verdict_a_proof_and_a_fix_or_a_reason(self):
        for change, words in (
            ({"verdict": "ugly"}, "verdict is 'ugly'"),
            ({"proof": " "}, "proof is empty"),
            ({"fix": ""}, "fix is empty"),
            ({"verdict": "fine", "reason": ""}, "needs its reason"),
            ({"screen": "Admin"}, "not one of the reviewed screens"),
            ({"token": "colors.primary"}, "affects lists every screen"),
        ):
            findings, _ = self.take({**difference(), **change})
            self.assertTrue(any(words in f for f in findings), (words, findings))

    def test_a_kept_difference_needs_no_recheck(self):
        self.take(difference(), difference("fine", what="the title is centred"))
        self.assertIn("the owner picks for D1.", self.waits()[0])
        with self.assertRaisesRegex(ValueError, "needs the owner's reason"):
            self.decide("D1=keep")
        self.decide("D1=keep:the table is long, the total stays below")
        self.assertEqual(self.waits(), [])
        self.assertEqual(
            [d["reason"][:9] for d in designreview.kept(self.base, FEAT)],
            ["the table", "the butto"],
        )

    def test_the_owner_may_overrule_a_verdict(self):
        self.take(difference("fine"))
        self.assertEqual(self.waits(), [])
        self.decide("D1=screen")
        self.assertIn("change the code for D1", self.waits()[0])

    def test_yes_takes_every_verdict_but_never_a_token(self):
        token = difference("design", token="colors.primary", affects=["Refund form", "Home"])
        self.take(difference(), token)
        self.decide("yes")
        self.assertIn("D2 changes colors.primary", self.waits()[0])
        self.assertIsNone(designreview.redesign_notes(self.record()))
        self.decide(tokens=["D2"])
        notes = designreview.redesign_notes(self.record())
        self.assertIn("said yes to changing colors.primary", notes)
        self.assertNotIn("Home: ", notes)

    def test_the_design_is_confirmed_before_the_recheck(self):
        self.take(difference("both"))
        self.decide("yes")
        designflow.update(self.base, FEAT, {"design": "redesign"})
        self.assertIn("the design first", self.waits()[0])
        self.assertIn("re-check the changed screens once", self.waits()[1])
        with self.assertRaisesRegex(ValueError, "the design first"):
            designreview.next_round(self.base, FEAT)
        designflow.update(self.base, FEAT, {"design": "confirmed"})
        self.assertEqual(designreview.next_round(self.base, FEAT), 2)

    def test_the_recheck_looks_at_the_changed_screens_only(self):
        self.take(difference(), difference("fine", screen="Home"))
        self.decide("D1=screen")
        self.assertEqual(designreview.recheck_screens(self.record(), SCREENS), ["Refund form"])
        token = difference("design", token="colors.primary", affects=["Home"])
        record = {"differences": [{"id": "D1", "decision": "design", "token_yes": "x", **token}]}
        self.assertEqual(designreview.recheck_screens(record, SCREENS), SCREENS)

    def test_one_review_one_recheck_then_the_owner(self):
        self.take(difference(), difference("fine"))
        self.decide("yes")
        findings, _ = self.take(round_=2)
        self.assertIn("D1: say whether it is fixed", findings[0])
        back = {"id": "D1", "fixed": False, "proof": "#total top 380 px"}
        self.assertEqual(self.take(back, round_=2)[0], [])
        self.assertIn("the owner picks for D1.", self.waits()[0])
        self.decide("D1=screen")
        self.assertIn("the re-check is done, D1", self.waits()[0])
        with self.assertRaises(ValueError):
            designreview.next_round(self.base, FEAT)
        record = self.record()
        designreview.prove(record, "D1", "#total top 300 px")
        designreview.save(self.base, FEAT, None, record)
        self.assertEqual(self.waits(), [])
        self.assertEqual(designreview.summary(self.record()), "design review: 1 fixed, 1 kept")

    def test_a_saved_result_is_not_taken_twice(self):
        self.take(difference())
        self.decide("yes")
        self.assertIn("this is round 2", self.take(difference())[0][0])

    def test_a_skip_needs_a_reason_and_no_review(self):
        with self.assertRaisesRegex(ValueError, "needs --reason"):
            designreview.skip(self.base, FEAT, None, " ")
        designreview.skip(self.base, FEAT, None, "no emulator here")
        self.assertEqual(self.waits(), [])
        self.assertIn("no emulator here", designreview.summary(self.record()))
        self.take(difference())
        with self.assertRaisesRegex(ValueError, "close its differences"):
            designreview.skip(self.base, FEAT, None, "too late")

    def test_a_screen_task_that_starts_again_asks_for_another_look(self):
        self.assertFalse(designreview.reopen(self.base, FEAT, "TASK-001-1"))
        self.take()
        self.assertTrue(designreview.reopen(self.base, FEAT, "TASK-001-1"))
        self.assertIn("TASK-001-1 changed since the review", self.waits()[0])
        self.assertEqual(self.take(round_=2)[0], [])
        self.assertEqual(self.waits(), [])


class LineTests(unittest.TestCase):
    def plan(self, line):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "p.plan.md"
        path.write_text(f"---\nfeat: FEAT-001\n---\n\n## Feature DoD\n\n- Gate green.\n{line}\n")
        return plan_doc.parse(path)

    def test_the_line_makes_the_rule(self):
        self.assertFalse(designreview.required(self.plan("")))
        self.assertFalse(designreview.required(None))
        self.assertTrue(designreview.required(self.plan(designreview.dod_line("design-engine"))))
        none = self.plan("- Design review: None — no task changes a screen")
        self.assertFalse(designreview.required(none))
        self.assertIsNotNone(designreview.value(none))

    def test_a_broken_record_is_named(self):
        with tempfile.TemporaryDirectory() as folder:
            path = designreview.record_path(Path(folder), FEAT)
            path.parent.mkdir(parents=True)
            path.write_text("{")
            with self.assertRaisesRegex(ValueError, "review.json is not valid JSON"):
                designreview.load(Path(folder), FEAT)
            path.write_text(json.dumps([]))
            with self.assertRaisesRegex(ValueError, "holds no review"):
                designreview.load(Path(folder), FEAT)


class Built(test_workflow.WorkflowTestCase):
    """FEAT-001 has two screens, its tasks are done, and design-engine draws the project."""

    approve = test_lifecycle.LifecycleTests.approve
    plan = test_lifecycle.LifecycleTests.plan
    skill = "design-engine"
    line = designreview.dod_line("design-engine")

    def setUp(self):
        super().setUp()
        self.approve()
        self.plan()
        put(self.base / "work/general/FEAT-002/screen-map.md", SCREEN_MAP)
        put(self.base / "design/DESIGN.md", DESIGN)
        self.choose(self.skill)
        text = FULL_PLAN.replace("is green.\n", f"is green.\n{self.line}\n", 1)
        self.plan_path = put(self.base / "work/general/FEAT-001/plans/FEAT-001.plan.md", text)

    def choose(self, skill):
        path = stack.path_for(self.root, "REF")
        data = stack.load(path) or stack.empty()
        data["tooling"] = {
            "run": {"dev": "make dev", "url": "http://localhost:3000", "by": "owner"}
        }
        if skill:
            data["tooling"]["design_skill"] = skill
        stack.save(path, data)

    def cli(self, module, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = module.main([*argv, "--cwd", str(self.root)])
        try:
            return code, json.loads(out.getvalue()), err.getvalue()
        except json.JSONDecodeError:
            return code, {}, err.getvalue()

    def build(self):
        self.cli(forge, "plan", "--feat", FEAT)
        for tid in ("TASK-001-1", "TASK-001-2"):
            self.cli(forge, "status", tid, "in-progress")
            code, _, err = self.cli(
                forge, "status", tid, "done", *TASK_CHECKS, "--evidence", "make test -> ok"
            )
            self.assertEqual(code, 0, err)

    def brief(self, *more):
        return self.cli(handoff, "brief", "--mode", "review", "--feat", FEAT, *more)

    def result(self, *differences, **more):
        body = {"mode": "review", "feature": FEAT, **report(*differences), **more}
        path = put(self.base / ".metadata/run/work/design-FEAT-001.json", json.dumps(body))
        return self.cli(handoff, "result", "--feat", FEAT, "--file", str(path))


class BriefTests(Built):
    def test_the_brief_sends_the_skill_to_the_running_screens(self):
        self.build()
        put(self.base / "design/docs/designs/previews/refund-form.html", "<html></html>")
        code, data, err = self.brief()
        self.assertEqual(code, 0, err)
        self.assertEqual(data["scope"], ["Refund form", "Home"])
        drawn = ["design/DESIGN.md", "design/docs/designs/previews/refund-form.html"]
        self.assertEqual(data["context"][-2:], drawn)
        run = data["review"]["run"]
        self.assertEqual((run["command"], run["url"]), ("make dev", "http://localhost:3000"))
        self.assertTrue(data["review"]["counts_for_done"])
        self.assertEqual(data["skill_mode"], "review")
        self.assertIn("load the skill design-engine", data["rules"][0].lower())
        self.assertTrue(any("Nothing is right in advance" in r for r in data["rules"]))
        self.assertEqual(
            data["allowed"],
            ["work/general/FEAT-001/design/review/**", ".metadata/run/work/design-FEAT-001.json"],
        )
        self.assertIn("You drew and built none of this", data["say"])
        _, data, _ = self.brief("--url", "http://localhost:4173")
        self.assertEqual(data["review"]["run"]["url"], "http://localhost:4173")

    def test_before_the_build_a_review_looks_at_the_drawing(self):
        code, data, err = self.brief("--platform", "web")
        self.assertEqual(code, 0, err)
        self.assertNotIn("review", data)
        self.assertIn("against DESIGN.md", data["request"])

    def test_a_result_is_saved_with_its_differences(self):
        self.build()
        code, out, _ = self.result(difference())
        self.assertEqual(code, 0, out)
        self.assertEqual(out["differences"][0]["id"], "D1")
        self.assertIn("the owner picks for D1", out["next"][0])
        self.assertEqual(designreview.load(self.base, FEAT)["round"], 1)
        code, _, err = self.brief()
        self.assertEqual(code, 1)
        self.assertIn("the owner picks for D1", err)

    def test_another_skill_or_a_file_outside_is_refused(self):
        self.build()
        code, out, _ = self.result(skill="other")
        self.assertEqual(code, 1)
        self.assertIn("design-engine reviews this project", out["findings"][0])
        code, out, _ = self.result(files=["design/DESIGN.md"])
        self.assertEqual(
            (code, out["findings"]), (1, ["design/DESIGN.md is outside the allowed paths"])
        )
        self.assertIsNone(designreview.load(self.base, FEAT))

    def test_screens_nobody_could_see_save_nothing(self):
        self.build()
        code, out, _ = self.result(status="failed", checks="no browser here")
        self.assertEqual((code, out["checks"]), (0, "no browser here"))
        self.assertIn("Only the owner may leave the review out", out["next"])
        self.assertIsNone(designreview.load(self.base, FEAT))


class PlanLineTests(Built):
    def found(self, line, skill="design-engine", status="draft"):
        self.choose(skill)
        text = self.plan_path.read_text().replace("status: draft", f"status: {status}")
        self.plan_path.write_text(text.replace(self.line, line))
        found = task_validation.plan_findings(self.base, FEAT)
        self.plan_path.write_text(FULL_PLAN.replace("is green.\n", f"is green.\n{self.line}\n", 1))
        return [f for f in found if "esign" in f]

    def test_only_screens_and_a_named_skill_ask_for_the_line(self):
        self.assertEqual(self.found(self.line), [])
        missing = self.found("")
        self.assertEqual(len(missing), 1)
        self.assertIn(self.line, missing[0], "the plan check prints the line to add")
        self.assertEqual(self.found("- Design review: None — wording of one e-mail"), [])
        for nobody in ("self", None):
            self.assertEqual(self.found("", nobody), [])
            self.assertIn("no design skill is chosen", self.found(self.line, nobody)[0])
        (self.base / "work/general/FEAT-002/screen-map.md").unlink()
        self.assertEqual(self.found(""), [], "no screens, no line")

    def test_a_plan_past_draft_keeps_the_older_rule(self):
        self.assertEqual(self.found("", status="ready"), [])

    def test_a_task_that_builds_a_screen_cannot_say_none(self):
        text = self.draft.read_text().replace(
            "### TASK-001-2 — [backend]", "### TASK-001-2 — [frontend]"
        )
        self.draft.write_text(text)
        found = self.found("- Design review: None — small")
        self.assertIn("TASK-001-2 builds a screen", found[0])

    def test_the_last_session_says_how_the_review_starts(self):
        self.cli(forge, "plan", "--feat", FEAT)
        code, _, err = self.cli(prompts, "--feat", FEAT)
        self.assertEqual(code, 0, err)
        text = (self.base / "work/general/FEAT-001/plans/prompts/SESSION-1.md").read_text()
        self.assertIn("design_handoff.py brief --mode review --feat FEAT-001 --url", text)
        self.choose("self")
        self.cli(prompts, "--feat", FEAT)
        text = (self.base / "work/general/FEAT-001/plans/prompts/SESSION-1.md").read_text()
        self.assertNotIn("Design review", text)


class OwnerTests(Built):
    def review(self, *argv):
        return self.cli(handoff, "review", "--feat", FEAT, *argv)

    def test_a_wrong_design_goes_through_the_skill_first(self):
        designflow.update(self.base, None, {"platforms": ["web"]})
        self.build()
        token = difference("design", token="colors.primary", affects=["Refund form", "Admin"])
        self.result(difference(), token)
        code, out, _ = self.review("--decide", "yes")
        self.assertEqual(code, 0)
        self.assertIn("D2 changes colors.primary", out["next"][0])
        self.assertNotEqual(designflow.state(self.base, FEAT)["design"], "redesign")
        _, out, _ = self.review("--token", "D2")
        self.assertIn("the design first", out["next"][0])
        self.assertEqual(designflow.state(self.base, FEAT)["design"], "redesign")
        code, data, err = self.cli(handoff, "brief", "--mode", "redesign", "--feat", FEAT)
        self.assertEqual(code, 0, err)
        self.assertIn("The owner looked at the built screens", data["notes"])
        self.assertEqual((data["depth"], data["skill_mode"]), ("keep", "tune"))
        self.assertTrue(any("yes to changing colors.primary" in r for r in data["rules"]))
        self.assertEqual(self.brief()[0], 1, "the re-check waits for the confirmed design")
        designflow.update(self.base, FEAT, {"design": "confirmed"})
        code, data, err = self.brief()
        self.assertEqual(code, 0, err)
        self.assertEqual((data["review"]["round"], data["scope"]), (2, ["Refund form"]))
        self.assertEqual([d["id"] for d in data["review"]["differences"]], ["D1", "D2"])
        back = [{"id": i, "fixed": True, "proof": "top 300 px"} for i in ("D1", "D2")]
        code, out, _ = self.result(*back, round=2)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["next"], [designreview.CLOSED])
        self.assertEqual(self.review("--again")[1]["next"][0].count("another look"), 1)

    def test_the_owner_alone_leaves_the_review_out(self):
        self.build()
        self.assertEqual(self.review("--skip")[0], 2)
        code, out, _ = self.review("--skip", "--reason", "no phone here, I check it myself")
        self.assertEqual((code, out["next"]), (0, [designreview.CLOSED]))
        self.assertEqual(out["skipped"]["reason"], "no phone here, I check it myself")

    def test_a_pick_without_a_review_is_refused(self):
        code, _, err = self.review("--decide", "yes")
        self.assertEqual(code, 1)
        self.assertIn("start the app", err)


class DoneTests(Built):
    """`done` waits for the record, whatever `--dod` says."""

    VERIFY = ("verify", "--feat", FEAT, *FEATURE_CHECKS, "--dod", "--evidence", "make check -> ok")

    def status(self):
        return progress.status_of(self.draft)

    def test_verify_waits_for_the_review_and_then_records_it(self):
        self.build()
        code, _, err = self.cli(forge, *self.VERIFY)
        self.assertEqual(code, 2)
        self.assertIn("Design review: start the app", err)
        self.assertEqual(self.status(), "in-development")
        _, out, _ = self.result(difference("fine"))
        self.assertEqual(out["next"], [designreview.STAYS, designreview.CLOSED])
        code, out, err = self.cli(forge, *self.VERIFY)
        self.assertEqual(code, 0, err)
        self.assertEqual(self.status(), "done")
        self.assertIn("make check -> ok · design review: 1 kept", self.plan_path.read_text())
        # Built: another look reports, and a pick is a change request.
        self.assertFalse(self.brief()[1]["review"]["counts_for_done"])
        code, _, err = self.cli(handoff, "review", "--feat", FEAT, "--decide", "D1=screen")
        self.assertEqual(code, 1)
        self.assertIn("record.py change --of FEAT-001", err)

    def test_the_session_end_names_each_step(self):
        self.cli(forge, "plan", "--feat", FEAT)
        put(
            self.base / "work/general/FEAT-001/plans/prompts/SESSION-1.md",
            "# x\n\nspec_hash h · covers TASK-001-1, TASK-001-2\n",
        )
        self.cli(forge, "session", "start", "FEAT-001/1")
        end = ("session", "end", "FEAT-001/1", *FEATURE_CHECKS, "--dod", "--evidence", "ok")
        code, out, err = self.cli(forge, *end)
        self.assertEqual((code, out["done"]), (0, ["TASK-001-1", "TASK-001-2"]), err)
        self.assertEqual(out["feature"], "in-development")
        self.assertIn("start the app", out["next"][0])
        self.assertIn("then forge.py verify --feat FEAT-001", out["next"][1])
        self.result(difference())
        self.assertIn("the owner picks for D1", self.cli(forge, *end)[1]["next"][0])
        self.cli(handoff, "review", "--feat", FEAT, "--decide", "D1=keep:one hand can reach it")
        # Finish clears a built session's prompt: the refusal names what still works.
        (self.base / "work/general/FEAT-001/plans/prompts/SESSION-1.md").unlink()
        self.assertIn("forge.py verify --feat FEAT-001", self.cli(forge, *end)[2])
        verify = ("verify", "--feat", FEAT, *FEATURE_CHECKS, "--dod", "--evidence", "ok")
        self.assertEqual(self.cli(forge, *verify)[0], 0)

    def test_a_screen_task_that_starts_again_needs_another_look(self):
        text = self.draft.read_text()
        self.draft.write_text(text.replace("— [backend] Criterion", "— [frontend] Criterion", 1))
        self.build()
        self.result()
        self.cli(forge, "status", "TASK-001-2", "in-progress")
        self.assertEqual(designreview.waits(self.base, FEAT), [], "no screen task, no new look")
        self.cli(forge, "status", "TASK-001-1", "in-progress")
        self.assertIn("TASK-001-1 changed since", designreview.waits(self.base, FEAT)[0])

    def test_a_skill_the_owner_dropped_holds_nothing(self):
        self.build()
        self.choose("self")
        self.assertEqual(self.cli(forge, *self.VERIFY)[0], 0)


class OlderPlanTests(Built):
    line = "- Nothing else changed."

    def test_a_plan_without_the_line_finishes_as_before(self):
        self.plan_path.write_text(
            self.plan_path.read_text().replace("status: draft", "status: ready")
        )
        self.build()
        self.assertEqual(self.cli(forge, *DoneTests.VERIFY)[0], 0)
        self.assertEqual(progress.status_of(self.draft), "done")


class OnRequestTests(Built):
    line = "- Nothing else changed."

    def test_without_the_line_a_review_reports_and_saves_nothing(self):
        self.build()
        _, data, _ = self.brief()
        self.assertFalse(data["review"]["counts_for_done"])
        code, out, _ = self.result(difference())
        self.assertEqual(code, 0, out)
        self.assertEqual(len(out["differences"]), 1)
        code, _, err = self.cli(handoff, "review", "--feat", FEAT, "--decide", "yes")
        self.assertEqual(code, 1)
        self.assertIn("asks for no design review", err)
        self.assertIsNone(designreview.load(self.base, FEAT))


if __name__ == "__main__":
    unittest.main()
