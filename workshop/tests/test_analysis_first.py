"""Analysis-first rules: discovery questions on an idea, the split gate, light depth, sessions."""

import contextlib
import importlib.util
import io
import json
import sys
from pathlib import Path
from types import SimpleNamespace

from kitlib import frontmatter, hashing, purpose, recordops, schema, workspace
from tests.test_workflow import WorkflowTestCase

SKILLS = Path(__file__).resolve().parents[2] / "skills"


def ids_taken(base):
    from kitlib import ids

    return ids.taken_ids(base)


BRIEF = """---
id: IDEA-preorder
type: idea
title: Pre-order coffee
---

## Purpose card

Busy office workers in Hanoi get their morning coffee without queuing, so pilot shops sell more.

- Direction: test first — reason: three shop owners will try it.
- Appetite: light; first release a four-week pilot.
- Value: {value}

## Riskiest assumptions

- Shops can confirm an order within two minutes at peak — 90% — {who} (Q-002).

## Mockup map

{mockups}
"""


def write_brief(base, value="Shops pay a small monthly fee.", who="owner-stated", mockups=None):
    ideas = base / "01-analysis/ideas"
    ideas.mkdir(parents=True, exist_ok=True)
    mockups = mockups or "- Shop list → finding an open shop → Order and pick up"
    path = ideas / "IDEA-preorder.md"
    path.write_text(BRIEF.format(value=value, who=who, mockups=mockups))
    return path


def _load(path: Path, name: str):
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses in a loaded script look themselves up here
    spec.loader.exec_module(module)
    return module


class DiscoveryQuestionTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def setUp(self):
        super().setUp()
        self.ctx = recordops.Ctx(self.root, "REF", "sw-discover", today="2026-11-30")
        self.brief = write_brief(self.base)

    def ask(self, blocking=True):
        plan = recordops.question_new(
            self.ctx,
            "Pay in the app or at the counter?",
            ["IDEA-preorder"],
            "owner",
            blocking=blocking,
        )
        recordops.execute(self.ctx, plan, "q-new", ", ".join(plan.made))
        return plan.made[0]

    def split(self):
        who = recordops.decision_fields(self.ctx, "", "", "", "session", "")
        return recordops.accept_split(
            self.ctx, ["Order and pick up"], [], [], "Pre-order", who, ideas=["IDEA-preorder"]
        )

    def test_a_question_can_name_an_idea_brief_before_any_feature_exists(self):
        self.assertTrue(self.ask().startswith("Q-"))

    def test_an_idea_under_discussion_needs_no_brief_yet(self):
        plan = recordops.question_new(self.ctx, "Who pays?", ["IDEA-new-idea"], "owner")
        self.assertTrue(plan.made[0].startswith("Q-"))

    def test_an_unanswered_question_holds_the_agreement_and_the_split(self):
        qid = self.ask()
        with self.assertRaisesRegex(ValueError, qid):
            self.agree()
        with self.assertRaisesRegex(recordops.RecordError, qid):
            self.split()

    def agree(self):
        shown = purpose.purpose_hash(self.brief.read_text())
        purpose.agree(self.base, "IDEA-preorder", shown)

    def test_a_non_blocking_question_also_needs_the_users_answer(self):
        qid = self.ask(blocking=False)
        with self.assertRaisesRegex(ValueError, qid):
            self.agree()
        who = recordops.decision_fields(self.ctx, "", "", "", "session", "")
        answer = recordops.question_answer(self.ctx, qid, "Pay at the counter", who)
        recordops.execute(self.ctx, answer, "q-answer", qid)
        self.agree()
        self.assertTrue(any(m.startswith("DEC-") for m in self.split().made))

    def test_the_split_needs_the_owners_agreement_to_the_purpose_card(self):
        with self.assertRaisesRegex(recordops.RecordError, "agreement .* is none"):
            self.split()

    def test_editing_the_brief_after_agreement_makes_it_stale(self):
        self.agree()
        self.brief.write_text(self.brief.read_text() + "\nA new thought.\n")
        with self.assertRaisesRegex(recordops.RecordError, "is stale"):
            self.split()


class PurposeCardTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def test_a_complete_card_passes(self):
        write_brief(self.base)
        self.assertEqual(purpose.check(self.base, "IDEA-preorder"), ([], []))

    def test_unknown_value_blocks_at_every_depth(self):
        write_brief(self.base, value="Unknown — Q-004")
        for depth in ("full", "light"):
            errors, _ = purpose.check(self.base, "IDEA-preorder", depth)
            self.assertTrue(any("Value" in e for e in errors), depth)

    def test_an_unknown_anywhere_in_the_brief_blocks(self):
        path = write_brief(self.base)
        path.write_text(path.read_text() + "\n## Constraints\n\nUnknown — open question\n")
        errors, _ = purpose.check(self.base, "IDEA-preorder")
        self.assertTrue(any("Constraints" in e for e in errors), errors)

    def test_an_analyst_recommended_assumption_is_raised_for_discussion(self):
        write_brief(self.base, who="analyst-recommended, accepted by the owner")
        errors, warnings = purpose.check(self.base, "IDEA-preorder")
        self.assertEqual(errors, [])
        self.assertTrue(any("discuss" in w for w in warnings))

    def test_an_unmapped_screen_blocks(self):
        write_brief(self.base, mockups="- Order status screen")
        errors, _ = purpose.check(self.base, "IDEA-preorder")
        self.assertTrue(any("Mockup map" in e for e in errors))

    def test_agreement_needs_the_hash_the_owner_saw(self):
        write_brief(self.base)
        with self.assertRaisesRegex(ValueError, "the brief changed"):
            purpose.agree(self.base, "IDEA-preorder", "sha256:000000000000")
        self.assertEqual(purpose.status(self.base, "IDEA-preorder"), "none")


class LightDepthTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def test_light_depth_with_optional_signoff_needs_no_debate(self):
        review = _load(SKILLS / "sw-review/scripts/review.py", "sw_review_light")
        self.assertFalse(review._light(self.base))
        workspace.set_governance(self.root, "REF", "depth", "light")
        self.assertTrue(review._light(self.base))

    def test_depth_and_session_are_governance_settings(self):
        gov = workspace.governance(self.root, "REF")
        self.assertEqual((gov["depth"], gov["session"]), ("full", "medium"))
        workspace.set_governance(self.root, "REF", "session", "small")
        self.assertEqual(workspace.governance(self.root, "REF")["session"], "small")


class SessionPackingTests(WorkflowTestCase):
    def setUp(self):
        super().setUp()
        self.tp = _load(SKILLS / "sw-plan/scripts/task_prompts.py", "sw_task_prompts")

    @staticmethod
    def block(title, files):
        # Session weight is the number of files the task's plan section names.
        return SimpleNamespace(title=title, files=[f.strip() for f in files.split(",")])

    def pack(self, blocks, budget):
        written = [Path(f"{tid}.md") for tid in blocks]
        weights = {tid: len(b.files) for tid, b in blocks.items()}
        return self.tp._sessions(list(blocks), blocks, written, budget, weights)

    def test_a_small_feature_becomes_one_session(self):
        blocks = {
            "TASK-001-1": self.block("[backend] Store order", "a.py"),
            "TASK-001-2": self.block("[backend] Accept order", "b.py, c.py"),
            "TASK-001-3": self.block("[frontend] Show status", "d.tsx"),
        }
        sessions = self.pack(blocks, schema.SESSION_BUDGET["medium"])
        self.assertEqual(len(sessions), 1)
        self.assertEqual(sessions[0]["weight"], 4)

    def test_a_task_over_the_budget_gets_its_own_flagged_session(self):
        big = ", ".join(f"f{n}.py" for n in range(6))
        blocks = {
            "TASK-001-1": self.block("[backend] Small", "a.py"),
            "TASK-001-2": self.block("[backend] Huge", big),
        }
        sessions = self.pack(blocks, schema.SESSION_BUDGET["small"])
        self.assertEqual(len(sessions), 2)
        self.assertFalse(sessions[0]["oversized"])
        self.assertTrue(sessions[1]["oversized"])

    def test_a_third_layer_starts_a_new_session(self):
        blocks = {
            "TASK-001-1": self.block("[data] Table", "m.sql"),
            "TASK-001-2": self.block("[backend] API", "a.py"),
            "TASK-001-3": self.block("[frontend] Screen", "s.tsx"),
        }
        self.assertEqual(len(self.pack(blocks, 15)), 2)


class LoopholeTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def test_a_vague_value_still_blocks_at_full_depth(self):
        write_brief(self.base, value="TBD after the pilot.")
        errors, _ = purpose.check(self.base, "IDEA-preorder", "full")
        self.assertTrue(any("Value" in e for e in errors))

    def test_the_procedure_wording_is_also_raised_for_discussion(self):
        write_brief(self.base, who="recommended by the analyst, accepted by the owner")
        _, warnings = purpose.check(self.base, "IDEA-preorder")
        self.assertTrue(warnings)

    def test_a_recommended_direction_is_raised_for_discussion(self):
        path = write_brief(self.base)
        path.write_text(
            path.read_text().replace(
                "test first — reason", "test first (analyst-recommended) — reason"
            )
        )
        _, warnings = purpose.check(self.base, "IDEA-preorder")
        self.assertTrue(any("Purpose card" in w for w in warnings))

    def test_not_decided_does_not_answer_a_question(self):
        write_brief(self.base)
        ctx = recordops.Ctx(self.root, "REF", "sw-discover", today="2026-11-30")
        plan = recordops.question_new(ctx, "How will it make money?", ["IDEA-preorder"], "owner")
        recordops.execute(ctx, plan, "q-new", plan.made[0])
        who = recordops.decision_fields(ctx, "", "", "", "session", "")
        with self.assertRaisesRegex(recordops.RecordError, "does not answer"):
            recordops.question_answer(ctx, plan.made[0], "Not decided", who)


class ConfirmedByTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def test_the_agreement_records_who_confirmed_it(self):
        path = write_brief(self.base)
        purpose.agree(
            self.base, "IDEA-preorder", purpose.purpose_hash(path.read_text()), by="agent"
        )
        self.assertEqual(purpose.confirmed_by(self.base, "IDEA-preorder"), "agent")
        self.assertEqual(purpose.status(self.base, "IDEA-preorder"), "fresh")

    def test_an_unknown_confirmer_is_refused(self):
        path = write_brief(self.base)
        with self.assertRaisesRegex(ValueError, "human, agent or both"):
            purpose.agree(
                self.base, "IDEA-preorder", purpose.purpose_hash(path.read_text()), by="x"
            )


class DiscoverRoutingTests(WorkflowTestCase):
    def test_after_discover_the_run_continues_to_shape(self):
        from kitlib import handoff

        answer = handoff.decide([], done="sw-discover")
        self.assertEqual((answer["mode"], answer["next_skill"]), ("continue", "sw-shape"))

    def test_a_draft_idea_routes_to_discover_until_its_purpose_is_agreed(self):
        start = _load(SKILLS / "sw-start/scripts/start.py", "sw_start_discover")
        state = {
            "graph": "fresh",
            "baseline": {"sources_registered": 0, "snapshots": 0, "register_items": None},
            "board": [],
            "feats": {},
            "feat_ids": [],
            "with_tasks": [],
            "ideas": {"draft": 1},
            "ideas_agreed": [],
            "sources": [],
        }
        self.assertEqual(start.route(state)[0], "sw-discover")
        state["ideas_agreed"] = ["IDEA-preorder"]
        self.assertEqual(start.route(state)[0], "sw-shape")


class AcceptWithOpenQuestionTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def test_a_story_with_an_open_blocking_question_cannot_be_accepted(self):
        review = _load(SKILLS / "sw-review/scripts/review.py", "sw_review_open_q")
        draft = self.base / "02-drafts/FEAT-001.story.md"
        found = [("Q-009", "Who confirms?")]
        args = SimpleNamespace(draft=draft, scope_id="REF")
        original = review.blockers.unanswered_questions
        review.blockers.unanswered_questions = lambda *a: found
        try:
            with self.assertRaisesRegex(review.review.ApprovalError, "Q-009"):
                review._require_no_open_questions(args)
            found.clear()
            review._require_no_open_questions(args)
        finally:
            review.blockers.unanswered_questions = original


class PurposeChainTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def setUp(self):
        super().setUp()
        self.brief = write_brief(self.base)
        purpose.agree(self.base, "IDEA-preorder", purpose.purpose_hash(self.brief.read_text()))
        self.ctx = recordops.Ctx(self.root, "REF", "sw-shape", today="2026-11-30")
        who = recordops.decision_fields(self.ctx, "", "", "", "session", "")
        plan = recordops.accept_split(
            self.ctx, ["Order and pick up"], [], [], "Pre-order", who, ideas=["IDEA-preorder"]
        )
        recordops.execute(self.ctx, plan, "accept-split", ", ".join(plan.made))
        self.feat = next(m for m in plan.made if m.startswith("FEAT-"))

    def test_the_split_records_which_idea_its_features_serve(self):
        epics, ideas = purpose.split_origin(self.base, self.feat)
        self.assertEqual(ideas, ["IDEA-preorder"])
        self.assertTrue(epics)

    def test_the_new_epic_names_its_idea(self):
        epic = next((self.base / "01-analysis").rglob("EPIC-*.md"))
        self.assertIn("IDEA-preorder", epic.read_text())

    def test_a_story_from_the_reservation_inherits_epic_and_idea(self):
        spec = _load(SKILLS / "sw-spec/scripts/new_story.py", "sw_new_story_chain")
        story = spec.create(self.base, "REF", "", reserved=self.feat)
        text = story.read_text()
        self.assertIn("IDEA-preorder", text)
        self.assertIn("EPIC-", text)

    def test_the_purpose_sentence_is_read_from_the_card(self):
        self.assertIn("without queuing", purpose.purpose_sentence(self.base, "IDEA-preorder"))

    def test_context_brings_the_idea_and_its_discovery_records(self):
        from kitlib import graph, graph_query

        spec = _load(SKILLS / "sw-spec/scripts/new_story.py", "sw_new_story_ctx")
        spec.create(self.base, "REF", "", reserved=self.feat)
        q = recordops.question_new(self.ctx, "Who confirms an order?", ["IDEA-preorder"], "owner")
        recordops.execute(self.ctx, q, "q-new", q.made[0])
        graph.build(self.root, "REF")
        lines = graph_query.context(
            graph_query.Store(self.root, "REF"), f"REF:{self.feat}", False, 4000
        )
        text = "\n".join(lines)
        self.assertIn("idea: REF:IDEA-preorder", text)
        self.assertIn("discovery-question", text)


class SingleSourceTests(WorkflowTestCase):
    def test_every_lint_rule_is_explained_in_the_catalog(self):
        lint = _load(SKILLS / "_shared/scripts/sw_lint.py", "sw_lint_catalog")
        catalog = (SKILLS / "_shared/references/rule-catalog.md").read_text()
        missing = sorted(r for r in lint.RULE_IDS if r not in catalog)
        self.assertEqual(missing, [], "explain these rules in rule-catalog.md")


class RuleCardTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def setUp(self):
        super().setUp()
        self.ctx = recordops.Ctx(self.root, "REF", "sw-spec", today="2026-11-30")
        spec = _load(SKILLS / "sw-spec/scripts/new_story.py", "sw_new_story_rules")
        self.story = spec.create(self.base, "REF", "Pick up a pre-order")
        self.feat = self.story.name.split(".")[0]

    def make(self, kind="br", detail="An order placed at 07:50 for 08:00 is refused."):
        plan, identity = recordops.card_new(
            self.ctx,
            kind,
            "Pickup lead time",
            "A pickup time is at least 15 minutes after the order is placed.",
            detail,
            [self.feat],
        )
        recordops.execute(self.ctx, plan, f"{kind}-new", identity)
        return identity

    def test_a_rule_gets_the_next_free_id_and_links_the_story(self):
        taken = set(ids_taken(self.base))
        first, second = self.make(), self.make()
        self.assertNotIn(first, taken)
        self.assertEqual(int(second[3:]), int(first[3:]) + 1)
        fm = frontmatter.parse(self.story.read_text()).fm
        self.assertEqual(fm["br"], [first, second])

    def test_linking_keeps_the_story_hash(self):
        before = hashing.draft_hash(self.story.read_text())
        self.make()
        self.assertEqual(hashing.draft_hash(self.story.read_text()), before)

    def test_a_rule_without_a_worked_example_is_refused(self):
        with self.assertRaisesRegex(recordops.RecordError, "worked example"):
            self.make(detail="")

    def test_the_card_passes_lint_and_resolves_the_reference(self):
        identity = self.make()
        lint = _load(SKILLS / "_shared/scripts/sw_lint.py", "sw_lint_rules_card")
        card = next((self.base / "01-analysis/rules").glob(f"{identity}*.md"))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            lint.main(["--root", str(self.root), "--gate", "draft", "--format", "json"])
        found = json.loads(out.getvalue())["findings"]
        about = [f for f in found if card.name in json.dumps(f) or identity in json.dumps(f)]
        errors = [f for f in about if f.get("severity", f.get("sev")) == "error"]
        self.assertEqual(errors, [], about)

    def test_an_objective_card_works_the_same_way(self):
        identity = self.make(kind="bo", detail="Pre-orders per pilot shop per week.")
        self.assertTrue(identity.startswith("BO-"))
        self.assertIn(identity, frontmatter.parse(self.story.read_text()).fm["bo"])


class DebateFormatTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def setUp(self):
        super().setUp()
        self.debate = _load(SKILLS / "sw-review/scripts/debate.py", "sw_debate_format")
        self.path = self.debate.start(self.base, "FEAT-001", "same-session")

    def rows(self, *rows):
        text = self.path.read_text()
        header = "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
        text = text.replace(header, header + "".join(r + "\n" for r in rows), 1)
        self.path.write_text(text)
        return self.debate.check(self.base, "FEAT-001")

    def test_a_decision_or_a_quoted_line_counts_as_evidence(self):
        result = self.rows(
            "| 1 | critic | minor | Window unclear | DEC-001 | open | owner | |",
            '| 2 | user | minor | Wording | "repayment is traceable here" | open | owner | |',
        )
        self.assertFalse([f for f in result["findings"] if "no evidence" in f], result)

    def test_a_rebutted_major_finding_needs_the_round_two_verdict(self):
        row = "| 1 | builder | major | Who refunds? | AC-001-1 | rebutted | BR-001 says it | {} |"
        waiting = self.rows(row.format(""))
        self.assertTrue(any("round 2 needed" in f for f in waiting["findings"]), waiting)
        self.path.unlink()
        self.path = self.debate.start(self.base, "FEAT-001", "same-session")
        held = self.rows(row.format("holds"))
        self.assertFalse([f for f in held["findings"] if "round 2" in f], held)
        self.assertTrue(held["disputes"])


class HandoffHonestyTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def test_a_delivered_named_item_does_not_claim_the_whole_pipeline(self):
        from kitlib import handoff

        answer = handoff.decide([], done="sw-plan", named=True)
        self.assertNotIn("pipeline finished", answer.get("reason", ""))

    def test_sw_start_finish_follows_the_start_route_on_an_empty_board(self):
        from kitlib import handoff

        answer = handoff.decide([], done="sw-start", fallback="sw-discover")
        self.assertEqual((answer["mode"], answer["next_skill"]), ("continue", "sw-discover"))


class SmallFixTests(WorkflowTestCase):
    signoff = "optional"
    approvers = ()

    def test_a_role_alone_records_the_owner_under_optional_signoff(self):
        ctx = recordops.Ctx(self.root, "REF", "sw-discover")
        who = recordops.decided_by(ctx, "PO", "")
        self.assertEqual((who["role"], who["name"]), ("PO", "self"))

    def test_a_bad_scope_gets_a_suggestion(self):
        with self.assertRaisesRegex(workspace.WorkspaceError, "for example --scope CP"):
            workspace.init(self.root / "other", "flat", "coffee-preorder", "Coffee pre-order")

    def test_lint_accepts_cwd_like_every_other_script(self):
        lint = _load(SKILLS / "_shared/scripts/sw_lint.py", "sw_lint_cwd")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = lint.main(["--cwd", str(self.root), "--gate", "draft", "--format", "json"])
        self.assertIn(code, (0, 10))
