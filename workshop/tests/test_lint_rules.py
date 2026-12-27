"""Exercise rule decisions separately so unrelated findings cannot hide a regression."""

import contextlib
import importlib.util
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kitlib import frontmatter, graph, hashing, recap, schema, tables, workspace
from tests.support import put, put_tasks

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills/_shared/scripts/sw_lint.py"
module_spec = importlib.util.spec_from_file_location("specwright_lint", SCRIPT)
lint = importlib.util.module_from_spec(module_spec)
sys.modules[module_spec.name] = lint
module_spec.loader.exec_module(lint)
GOOD = (ROOT / "workshop/fixtures/lint/good-feature.md").read_text()
BO = (ROOT / "workshop/fixtures/lint/BO-001.md").read_text()


def doc(text=GOOD, path="work/general/FEAT-001/FEAT-001.feature.md"):
    return lint.Doc.from_text(path, text)


def update(text=GOOD, **values):
    return frontmatter.update(text, values)


def snapshot(text=GOOD):
    return update(
        text,
        id="SRC-0001",
        type="snapshot",
        status="raw",
        source_kind="jira-issue",
        spec_id="REF:FEAT-001",
        jira_status="To Do",
        repo_status="accepted",
    )


class RuleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name) / ".specwright"
        self.base.mkdir()

    def context(self, documents, **kwargs):
        defaults = {
            "docs": documents,
            "gate": "publish",
            "definitions": lint.definitions_for([*documents, doc(BO, "analysis/BO-001.md")], "REF"),
        }
        defaults.update(kwargs)
        return lint.Context(self.base, **defaults)

    def findings(self, document, **kwargs):
        ctx = self.context([document], **kwargs)
        return lint.lint_document(document, ctx)

    def check_rule(self, rule, bad, good=None, **kwargs):
        good = good or doc()
        for label, document in (("bad", bad), ("good", good)):
            target = self.base / label / document.path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(document.raw)
            self.assertEqual(lint.Doc.read(target, self.base / label).raw, document.raw)
        self.assertIn(rule, {f.rule for f in self.findings(bad, **kwargs)})
        self.assertNotIn(rule, {f.rule for f in self.findings(good, **kwargs)})

    def test_l001(self):
        self.check_rule("L-001", doc("---\nid: [\n---\n"))

    def test_l002(self):
        self.check_rule("L-002", doc(update(id="FEATURE-1")))

    def test_l003(self):
        self.check_rule("L-003", doc(GOOD.replace("### AC-001-2", "### AC-001-1")))

    def test_l004(self):
        self.check_rule("L-004", doc(GOOD + "\nBR-999\n"))

    def test_l004_a_feature_defines_the_rules_and_tasks_it_holds(self):
        text = GOOD + "\n## Tasks\n\n### TASK-001-7 — [backend] Store it\nTraces to: AC-001-1\n"
        text = text.replace(
            "## Business rules\n", "## Business rules\n- BR-777 One open request.\n"
        )
        text += "Do: keep BR-777, then TASK-001-7 is done\n"
        page = doc(text)
        ctx = self.context([page], definitions=lint.definitions_for([page], "REF"))
        unresolved = [f.msg for f in lint.lint_document(page, ctx) if f.rule == "L-004"]
        self.assertFalse([m for m in unresolved if "BR-777" in m or "TASK-001-7" in m], unresolved)

    def test_l005(self):
        self.check_rule("L-005", doc(update(bo=[])))

    def test_l006(self):
        # The review gate needs two criteria, as the definition of ready does.
        one_ac = GOOD.replace("### AC-001-2", "## Removed AC-001-2")
        self.check_rule("L-006", doc(one_ac))

    def test_l007(self):
        self.check_rule("L-007", doc(GOOD.replace("Given a parcel", "When a parcel")))

    def test_l007_reads_the_word_that_opens_a_step(self):
        text = GOOD.replace("Given a parcel", "Given a refusal, then a parcel", 1)
        self.assertNotEqual(text, GOOD)
        page = doc(text)
        found = {f.rule for f in lint.lint_document(page, self.context([page]))}
        self.assertNotIn("L-007", found)

    def test_l008(self):
        self.check_rule(
            "L-008",
            doc(
                GOOD.replace("6 days", "several days").replace(
                    'status "Awaiting inspection"', "status awaiting inspection"
                )
            ),
        )

    def test_l009(self):
        self.check_rule("L-009", doc(GOOD.replace("the original price", "the FAST original price")))

    def test_l010(self):
        self.check_rule(
            "L-010",
            doc(
                GOOD.replace(
                    "Response time p95 is below 900 ms under 80 concurrent buyers, "
                    "measured over 10 minutes.",
                    "Performance is desired.",
                )
            ),
        )

    def test_l011(self):
        self.check_rule("L-011", doc(GOOD.replace("Example:", "Illustration:")))

    def test_l012(self):
        self.check_rule(
            "L-012", doc(GOOD.replace("States: default, empty, loading, error.", "A form."))
        )
        # Only a section that starts with None stands in for the states, as in review.py.
        listed = GOOD.replace(
            "States: default, empty, loading, error.", "A form.\nVisuals: None — none yet"
        )
        self.check_rule("L-012", doc(listed))
        none = GOOD.replace("States: default, empty, loading, error.", "None — no screen.")
        self.assertNotIn("L-012", {f.rule for f in self.findings(doc(none))})

    def test_l013(self):
        self.check_rule("L-013", doc(GOOD.replace("reason:", "because")))

    def test_a_lean_feature_needs_only_goal_and_criteria(self):
        """Optional sections are left out, not written as None; their checks skip them."""
        from kitlib import markdown, schema

        sections = markdown.sections(lint.Doc.from_text("x.md", GOOD).body)
        lean = GOOD
        for name in (
            "Context",
            "Business rules",
            "Edge cases and error behavior",
            "Non-functional",
            "UI/UX",
            "Out of scope",
            "Dependencies and relations",
            "Open questions",
        ):
            if name in sections:
                lean = markdown.drop_section(lean, name)
        rules = {f.rule for f in self.findings(doc(lean))}
        self.assertFalse({"L-010", "L-011", "L-012", "L-013", "L-018", "L-038"} & rules, rules)
        self.assertTrue(schema.feature_section_names(["Goal", "Acceptance criteria", "Tasks"]))
        self.assertTrue(schema.feature_section_names(["Goal", "Acceptance criteria", "UI/UX"]))
        self.assertFalse(schema.feature_section_names(["Acceptance criteria", "Goal"]))
        self.assertFalse(schema.feature_section_names(["Goal", "UI/UX"]))
        self.assertFalse(schema.feature_section_names(["Goal", "Acceptance criteria", "Notes"]))

    def test_a_criterion_that_names_a_rule_is_its_example(self):
        from kitlib import review

        rule = "- BR-001 Days 0-7 give 100%.\n- BR-002 One open request. Example: two asks."
        self.assertEqual(review.rules_without_example(rule, ""), ["BR-001 Days 0-7 give 100%."])
        self.assertEqual(review.rules_without_example(rule, "### BR-001 Window\n"), [])

    def test_the_choices_to_check_come_right_after_the_goal(self):
        from kitlib import schema

        names = ["Goal", schema.CHECK_SECTION, "Acceptance criteria"]
        self.assertTrue(schema.feature_section_names(names))
        self.assertFalse(schema.feature_section_names([names[0], names[2], names[1]]))

    def test_answered_questions_live_in_a_decisions_table(self):
        """A question answered in the talk is a Decisions row, not a Q or DEC file."""
        from kitlib import markdown, schema

        table = (
            "\n## Decisions\n\n| Question | Answer | Decided by | Date |\n|---|---|---|---|\n"
            "| Refund window? | 30 days | PO | 2026-12-18 |\n"
        )
        with_decisions = markdown.drop_section(GOOD, "Open questions").rstrip() + "\n" + table
        rules = {f.rule for f in self.findings(doc(with_decisions))}
        self.assertFalse({"L-001", "L-018", "L-038"} & rules, rules)
        self.assertTrue(
            schema.feature_section_names(["Goal", "Acceptance criteria", "Decisions", "Tasks"])
        )
        self.assertFalse(schema.feature_section_names(["Goal", "Decisions", "Acceptance criteria"]))

    def test_l014(self):
        self.check_rule("L-014", doc(GOOD + "\n[NEEDS CLARIFICATION]\n"))
        # A feature writes an unknown one way; another spelling is named and counted.
        for other in ("unanswered (Q-001)", "UNKNOWN — the window"):
            found = self.findings(doc(GOOD + f"\nThe window is {other}.\n"))
            named = [f for f in found if f.rule == "L-014" and "NEEDS CLARIFICATION" in f.msg]
            self.assertTrue(named, other)
        quoted = self.findings(doc(GOOD + "\nNever write `UNKNOWN — x` here.\n"))
        self.assertNotIn("L-014", {f.rule for f in quoted})

    def test_l015(self):
        self.check_rule(
            "L-015", doc(GOOD.replace("the original price", "the SQL database table price"))
        )

    def test_l016(self):
        self.check_rule("L-016", doc(update(status="raw")))

    def test_l017(self):
        self.check_rule("L-017", doc(GOOD.replace("AC-001-2", "AC-001-3")))

    def test_l018(self):
        self.check_rule(
            "L-018", doc(GOOD.replace("## Open questions\nNone", "## Open questions\nWho decides?"))
        )

    def test_l024(self):
        self.check_rule(
            "L-024",
            doc('<div style="border-left: 1px solid red">X</div>', "diagrams/a.html"),
            doc('<div style="border: 1px solid red">X</div>', "diagrams/a.html"),
        )

    def test_l037(self):
        registry = tables.Table(list(schema.REGISTRY_COLUMNS))
        registry.upsert("REF:FEAT-001", {"Tracker key": "PROJ-14"})
        ctx = self.context([doc()], registry=registry)
        self.assertNotIn("L-037", {f.rule for f in lint.registry_findings(ctx)})
        registry.upsert("REF:FEAT-002", {"Tracker key": "PROJ-14"})
        self.assertIn("L-037", {f.rule for f in lint.registry_findings(ctx)})

    def test_l038(self):
        broken = snapshot().replace("## Acceptance criteria\n", "## Criteria\n")
        self.check_rule(
            "L-038",
            doc(broken, "inputs/snapshots/jira/PROJ-14@1.md"),
            doc(snapshot(), "inputs/snapshots/jira/PROJ-14@1.md"),
        )

    def test_l039(self):
        self.check_rule(
            "L-039",
            doc(snapshot(GOOD.replace("reason:", "because")), "inputs/snapshots/jira/PROJ-14@1.md"),
            doc(snapshot(), "inputs/snapshots/jira/PROJ-14@1.md"),
        )

    def test_l040(self):
        card = update(
            "---\nid: FEAT-001\ntype: feature\nstatus: accepted\n---\n## Sum"
            "mary\nReturn requests.\n",
            card=True,
            home="jira",
            links=["https://example.test/1"],
        )
        self.check_rule(
            "L-040",
            doc(update(card, links=[]), "work/general/FEAT-001/FEAT-001.card.md"),
            doc(card, "work/general/FEAT-001/FEAT-001.card.md"),
        )

    def test_l040_names_the_failed_condition(self):
        card = doc(
            update(
                "---\nid: FEAT-001\ntype: feature\nstatus: accepted\ncard: true\n"
                "home: jira\n---\n## Summary\nReturn requests.\n",
                links=[],
            ),
            "work/general/FEAT-001/FEAT-001.card.md",
        )
        finding = next(f for f in self.findings(card) if f.rule == "L-040")
        self.assertIn("links", finding.msg)
        self.assertNotIn("Summary", finding.msg)

    def test_l004_reserved_registry_row_defines_the_feature(self):
        reg = tables.Table(list(schema.REGISTRY_COLUMNS))
        reg.upsert("REF:FEAT-009", {"Kind": "feature", "State": "reserved"})
        defs = lint.definitions_for([doc(), doc(BO, "analysis/BO-001.md")], "REF")
        defs |= lint.registry_definitions(reg, "REF")
        ctx = self.context([doc()], definitions=defs)
        text = GOOD + "\nSee FEAT-009 for the payout.\n"
        self.assertNotIn("L-004", {f.rule for f in lint.lint_document(doc(text), ctx)})
        reg.upsert("REF:FEAT-009", {"State": "withdrawn"})
        defs2 = lint.definitions_for([doc(), doc(BO, "analysis/BO-001.md")], "REF")
        defs2 |= lint.registry_definitions(reg, "REF")
        ctx = self.context([doc()], definitions=defs2)
        self.assertIn("L-004", {f.rule for f in lint.lint_document(doc(text), ctx)})

    def test_l041(self):
        registry = tables.Table(list(schema.REGISTRY_COLUMNS))
        registry.upsert(
            "REF:FEAT-001",
            {
                "Last published draft hash": hashing.draft_hash(GOOD),
                "Last snapshot": "inputs/snapshots/jira/PROJ-14@1.md",
            },
        )
        self.check_rule(
            "L-041",
            doc(
                snapshot(GOOD.replace("the original price", "the paid price")),
                "inputs/snapshots/jira/PROJ-14@1.md",
            ),
            doc(snapshot(), "inputs/snapshots/jira/PROJ-14@1.md"),
            registry=registry,
        )

    def test_l042(self):
        registry = tables.Table(list(schema.REGISTRY_COLUMNS))
        registry.upsert("REF:FEAT-001", {"Last published draft hash": hashing.draft_hash(GOOD)})
        self.check_rule("L-042", doc(GOOD + "\n## New contract\nChanged text\n"), registry=registry)

    def test_l043(self):
        self.check_rule("L-043", doc(update(links=["http://example.test/1"])))

    def test_l044(self):
        self.check_rule(
            "L-044",
            doc(update(snapshot(), jira_status="Done"), "inputs/snapshots/jira/PROJ-14@1.md"),
            doc(snapshot(), "inputs/snapshots/jira/PROJ-14@1.md"),
        )

    def test_l045(self):
        self.check_rule("L-045", doc(GOOD.replace("the original price", "the paid price")))

    def test_l085(self):
        # A built feature whose accept no longer matches its text was edited in place.
        built = update(status="done")
        self.check_rule(
            "L-085", doc(built.replace("the original price", "the paid price")), doc(built)
        )

    def test_l088(self):
        def feature(number, rule):
            text = GOOD.replace("FEAT-001", f"FEAT-00{number}")
            text = text.replace("AC-001-", f"AC-00{number}-")
            head, tail = text.split("## Business rules\n", 1)
            text = f"{head}## Business rules\n\n- {rule}\n{tail}"
            return lint.Doc.from_text(
                f"work/general/FEAT-00{number}/FEAT-00{number}.feature.md", text
            )

        first = feature(1, "BR-009 A rejection needs a reason of ten characters. Example: a.")
        same = feature(2, "BR-009 A rejection needs a reason of ten characters. Example: b.")
        other = feature(2, "BR-009 Finance writes at least ten words. Example: b.")

        def found(docs):
            ctx = self.context(docs)
            return [f for f in lint.lint_document(docs[1], ctx) if f.rule == "L-088"]

        self.assertEqual(found([first, same]), [])
        self.assertEqual([f.sev for f in found([first, other])], ["warn"])

    def test_l089(self):
        def rules(answer):
            table = (
                f"\n## Decisions\n\n| Question | Answer |\n|---|---|\n| Messages? | {answer} |\n"
            )
            return {f.rule for f in self.findings(doc(GOOD.rstrip() + "\n" + table))}

        self.assertIn("L-089", rules("As worded in AC-001-3 and AC-001-5"))
        self.assertNotIn("L-089", rules("The request day; the amount never changes after that"))

    def test_l090(self):
        line = (
            "The request day fixes the amount and a slow decision by the finance team never "
            "lowers it for the customer who asked"
        )
        once = GOOD.rstrip() + f"\n\n## Decisions\n\n- {line}.\n"
        self.assertNotIn("L-090", {f.rule for f in self.findings(doc(once))})
        twice = once.replace("## Business rules\n", f"## Business rules\n\n{line}.\n", 1)
        self.assertIn("L-090", {f.rule for f in self.findings(doc(twice))})

    def test_l086(self):
        # An accepted nested change request must still hold; a proposal is not checked yet.
        path = "work/general/FEAT-001/changes/CR-001/CR-001.md"
        base = update(
            id="CR-001", type="cr", subtype="nested", status="approved", affects=["REF:FEAT-001"]
        )
        proposal = update(base, status="proposed")
        misplaced = update(base, status="proposed")
        self.check_rule(
            "L-086",
            doc(misplaced, "records/changes/CR-001.md"),
            doc(proposal, path),
        )
        self.assertNotIn("L-086", {f.rule for f in self.findings(doc(proposal, path))})

    def test_l087(self):
        # The brief is the agent's: one or two short sentences, never lifted from the body.
        good = "Lets a customer ask for a paid order to be refunded and see where it stands."
        body = frontmatter.parse(GOOD).body
        written = update(recap={"brief": good, "brief_for": recap.brief_hash(GOOD)})
        copied = next(s.strip() for s in body.splitlines() if len(s.strip()) > 40)
        self.check_rule("L-087", doc(update(recap={"brief": copied})), doc(written))
        self.check_rule("L-087", doc(update(recap={"brief": "x" * 300})), doc(written))
        missing = [f for f in self.findings(doc()) if f.rule == "L-087"]
        self.assertEqual([f.sev for f in missing], ["warn"], "a missing brief only warns")
        stale = update(recap={"brief": good, "brief_for": "000000000000"})
        self.assertEqual([f.sev for f in self.findings(doc(stale)) if f.rule == "L-087"], ["warn"])

    def test_a_brief_still_fits_when_the_tasks_are_written(self):
        good = "Lets a customer ask for a paid order to be refunded and see where it stands."
        text = update(recap={"brief": good, "brief_for": recap.brief_hash(GOOD)})
        text += "\n## Tasks\n\n### TASK-001-1 - one\nTraces to: AC-001-1\nDo: it\n"
        self.assertNotIn("L-087", {f.rule for f in self.findings(doc(text))})

    def test_l046(self):
        self.check_rule("L-046", doc(update(title="Return " + "x" * 100)))
        found = self.findings(doc(update(title="Beautiful return form")))
        self.assertNotIn("L-046", {f.rule for f in found}, "any wording is fine")
        long = [
            f for f in self.findings(doc(update(title="Return " + "x" * 100))) if f.rule == "L-046"
        ]
        self.assertEqual(long[0].sev, "warn", "a long title never blocks")

    def graph_ctx(self, built, root=False):
        if root:
            self.base.mkdir(parents=True, exist_ok=True)
            (self.base / "project.yaml").write_text("scope: REF\n")
            (self.base / ".metadata").mkdir(parents=True, exist_ok=True)
            (self.base / "work/general/FEAT-001").mkdir(parents=True, exist_ok=True)
            put(self.base / "work/general/FEAT-001/FEAT-001.feature.md", GOOD)
        return self.context([doc()], built=built)

    def test_l047(self):
        g = graph.Graph(nodes={}, edges=[], inputs={})
        g.nodes["REF:feature/FEAT-001"] = graph.Node(
            "REF:feature/FEAT-001",
            "feature-file",
            "-",
            "x",
            "work/general/FEAT-001/FEAT-001.feature",
            1,
            1,
            "-",
            "REF:FEAT-001",
            {"source_hash": "sha256:bad"},
        )
        g.nodes["REF:FEAT-001"] = graph.Node(
            "REF:FEAT-001",
            "feat",
            "-",
            "x",
            "work/general/FEAT-001/FEAT-001.feature.md",
            1,
            1,
            hashing.draft_hash(GOOD),
            "REF:FEAT-001",
        )
        self.assertIn("L-047", {f.rule for f in lint.graph_findings(self.graph_ctx(g, root=True))})

    def test_l048(self):
        g = graph.Graph(
            nodes={},
            edges=[
                graph.Edge(
                    "REF:TASK-001-1",
                    "implements",
                    "REF:AC-001-1",
                    "declared",
                    "work/general/FEAT-001/x.md",
                    1,
                    "unresolved",
                )
            ],
            inputs={},
        )
        g.nodes["REF:TASK-001-1"] = graph.Node(
            "REF:TASK-001-1",
            "task",
            "-",
            "x",
            "work/general/FEAT-001/x.md",
            1,
            1,
            "-",
            "REF:FEAT-001",
        )
        self.assertIn("L-048", {f.rule for f in lint.graph_findings(self.graph_ctx(g))})

    def test_l049(self):
        g = graph.Graph(nodes={}, edges=[], inputs={})
        (self.base / ".metadata").mkdir(parents=True, exist_ok=True)
        self.assertIn("L-049", {f.rule for f in lint.graph_findings(self.graph_ctx(g, root=True))})

    def _write(self, rel, text):
        path = self.base / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def test_l050(self):
        self._write(
            "work/general/FEAT-001/FEAT-001.feature.md",
            "---\nid: FEAT-001\ntype: feature\ndepends_on: [FEAT-009]\n---\n## Goal\nx\n",
        )
        empty = graph.Graph(nodes={}, edges=[], inputs={})
        found = [f for f in lint.graph_findings(self.graph_ctx(empty)) if f.rule == "L-050"]
        self.assertEqual(len(found), 1)
        self.assertIn("FEAT-009, which has no folder", found[0].msg)

    def test_l051(self):
        put_tasks(
            self.base / "work/general/FEAT-001/FEAT-001.tasks.md",
            "---\nfeat: FEAT-001\n---\n### TASK-001-1 — [backend] A\nStatus: not-started\n",
        )
        self._write(
            "work/general/FEAT-001/plans/TASK-001-9.plan.md",
            "---\nfeat: FEAT-001\ntype: plan\ncovers: [TASK-001-9]\n---\n## Context\nx\n",
        )
        empty = graph.Graph(nodes={}, edges=[], inputs={})
        found = [f for f in lint.graph_findings(self.graph_ctx(empty)) if f.rule == "L-051"]
        self.assertEqual(len(found), 1)
        self.assertIn("TASK-001-9, which is not an active task", found[0].msg)

    def test_l052(self):
        g = graph.Graph(
            nodes={},
            edges=[
                graph.Edge(
                    "REF:TASK-001-1",
                    "touches",
                    "REF:code/x.py",
                    "declared",
                    "work/general/FEAT-001/x.md",
                    1,
                    "missing",
                )
            ],
            inputs={},
        )
        g.nodes["REF:TASK-001-1"] = graph.Node(
            "REF:TASK-001-1",
            "task",
            "-",
            "x",
            "work/general/FEAT-001/x.md",
            1,
            1,
            "-",
            "REF:FEAT-001",
        )
        self.assertIn("L-052", {f.rule for f in lint.graph_findings(self.graph_ctx(g))})

    def test_l052_is_a_warning_until_the_task_starts_building_the_file(self):
        def finding(progress):
            g = graph.Graph(nodes={}, edges=[], inputs={})
            g.nodes["REF:TASK-001-1"] = graph.Node(
                "REF:TASK-001-1",
                "task",
                "-",
                "x",
                "work/general/FEAT-001/x.md",
                1,
                1,
                "-",
                "REF:FEAT-001",
                extra={"progress": progress},
            )
            g.edges.append(
                graph.Edge(
                    "REF:TASK-001-1",
                    "touches",
                    "REF:code/src/new.rs",
                    "declared",
                    "work/general/FEAT-001/x.md",
                    1,
                    "missing",
                )
            )
            found = [f for f in lint.graph_findings(self.graph_ctx(g)) if f.rule == "L-052"]
            return found[0].sev if found else None

        # A plan names the files its task will create: not drift while the task is still ahead.
        self.assertEqual(finding("not-started"), "warn")
        self.assertEqual(finding("planned"), "warn")
        # Once the task claims the work, a missing file is a real failure.
        self.assertEqual(finding("in-progress"), "error")
        self.assertEqual(finding("done"), "error")

    def test_l053(self):
        reg = tables.Table(list(schema.REGISTRY_COLUMNS))
        reg.upsert("REF:FEAT-001", {"Last snapshot": "/tmp/x.md"})
        ctx = self.context([doc()], registry=reg)
        self.assertIn("L-053", {f.rule for f in lint.graph_findings(ctx)})

    def test_l054(self):
        self.check_rule("L-054", doc(GOOD.replace("aliases: []\n", "")))
        self.check_rule("L-054", doc(GOOD.replace("title: Submit a return request\n", "")))
        old_snapshot = snapshot().replace("aliases: []\n", "")
        found = [f for f in self.findings(doc(old_snapshot, "inputs/sources/SRC-0001.md"))]
        self.assertEqual([f.sev for f in found if f.rule == "L-054"], ["warn"])

    def test_l055(self):
        self.check_rule("L-055", doc(update(title="TBD")))
        self.check_rule("L-055", doc(update(title="FEAT-001")))
        reg = tables.Table(list(schema.REGISTRY_COLUMNS))
        reg.upsert("REF:FEAT-005", {"Kind": "feature"})
        bare = lint.registry_findings(self.context([doc()], registry=reg))
        self.assertIn("L-055", {f.rule for f in bare})
        reg.upsert("REF:FEAT-005", {"Title": "Payout"})
        named = lint.registry_findings(self.context([doc()], registry=reg))
        self.assertNotIn("L-055", {f.rule for f in named})

    def test_l056(self):
        manifest = {"sources": [{"id": "legacy", "legacy_id_pattern": r"^LEG-\d{3}$"}]}
        text = GOOD + "\nThis replaces LEG-100 and LEG-200.\n"
        listed = update(text, aliases=["LEG-100"])
        ctx = self.context([doc(listed)], manifest=manifest)
        found = [f for f in lint.legacy_findings(ctx)]
        self.assertEqual([f.rule for f in found], ["L-056"])
        self.assertIn("LEG-200", found[0].msg)
        both = self.context([doc(update(text, aliases=["LEG-100", "leg-200"]))], manifest=manifest)
        self.assertEqual(lint.legacy_findings(both), [])
        self.assertEqual(lint.legacy_findings(self.context([doc(listed)])), [])  # no pattern set
        reg = tables.Table(list(schema.REGISTRY_COLUMNS))
        reg.upsert("REF:FEAT-009", {"Aliases": "LEG-200"})
        mapped = self.context([doc(listed)], manifest=manifest, registry=reg)
        self.assertEqual(lint.legacy_findings(mapped), [])
        snap = doc(snapshot(text), "inputs/sources/SRC-0001.md")
        self.assertEqual(lint.legacy_findings(self.context([snap], manifest=manifest)), [])

    def test_l057(self):
        from kitlib import cite

        inbox = self.base / "inputs/sources"
        inbox.mkdir(parents=True)
        lines = ["---", "id: SRC-0001", "---", "Refunds close after 14 days.", ""]
        (inbox / "SRC-0001.md").write_text("\n".join(lines) + "\n")
        stamp = cite.quote_hash([lines[3]])
        good = doc(GOOD + f"\nSource: SRC-0001:L4#{stamp}\n")
        for bad_text in (
            "SRC-0001:L9",  # beyond the end
            "SRC-0001:L5",  # blank line
            "SRC-0001:L4#ffff",  # text does not match the hash
            "SRC-0009:L1",  # no such snapshot
        ):
            self.check_rule("L-057", doc(GOOD + f"\nSource: {bad_text}\n"), good)

    def test_l057_weak_evidence_is_only_a_warning(self):
        inbox = self.base / "inputs/sources"
        inbox.mkdir(parents=True)
        (inbox / "SRC-0001.md").write_text(
            "---\nid: SRC-0001\ncontent_class: index-only\n---\ntext\n"
        )
        found = self.findings(doc(GOOD + "\nSource: SRC-0001:L5\n"))
        self.assertEqual([f.sev for f in found if f.rule == "L-057"], ["warn"])

    def test_l058(self):
        self.base.joinpath("old-notes").mkdir()
        self.base.joinpath(".git").mkdir()
        ctx = self.context([doc()])
        found = [f for f in lint.graph_findings(ctx) if f.rule == "L-058"]
        self.assertEqual([(f.sev, f.subject) for f in found], [("warn", "old-notes")])
        ctx.manifest = {"ignore_folders": ["old-notes"]}
        self.assertEqual([f for f in lint.graph_findings(ctx) if f.rule == "L-058"], [])

    def test_l059(self):
        head = "---\nid: Q-001\ntype: q\nscope: REF\ntitle: Window\naliases: []\nstatus: open\n"
        bad = doc(head + "---\n# Window\n", "records/questions/Q-001.md")
        good = doc(head + "affects: [FEAT-001]\n---\n# Window\n", "records/questions/Q-001.md")
        self.check_rule("L-059", bad, good)
        withdrawn = doc(
            head.replace("open", "withdrawn") + "---\n# Window\n", "records/questions/Q-001.md"
        )
        self.assertNotIn("L-059", {f.rule for f in self.findings(withdrawn)})

    def decision(self, extra):
        head = (
            "---\nid: DEC-001\ntype: dec\nscope: REF\ntitle: Window\naliases: []\n"
            "status: accepted\n"
        )
        return doc(head + extra + "---\n# Decision\n", "records/decisions/DEC-001.md")

    GOOD_WHO = (
        "decided_by:\n  role: PO\n  name: Lan\nevidence_kind: url\nevidence_ref: https://e.test/1\n"
    )

    def test_l060(self):
        self.check_rule("L-060", self.decision(""), self.decision(self.GOOD_WHO))
        no_evidence = self.decision("decided_by:\n  role: PO\n  name: Lan\n")
        self.assertIn("L-060", {f.rule for f in self.findings(no_evidence)})
        blank = self.decision(
            "decided_by:\n  role: PO\n  name: ''\nevidence_kind: url\nevidence_ref: x\n"
        )
        self.assertIn("L-060", {f.rule for f in self.findings(blank)})
        lifecycle = self.decision("subtype: lifecycle\norigin: local-transition\n")
        self.assertNotIn("L-060", {f.rule for f in self.findings(lifecycle)})
        waiver = self.decision("waives: L-009\n")
        self.assertNotIn("L-060", {f.rule for f in self.findings(waiver)})

    def test_l061(self):
        manifest = {"approvers": [{"role": "PO", "name": "Lan", "account_id": "1"}]}
        good = self.decision(self.GOOD_WHO)
        bad = self.decision(self.GOOD_WHO.replace("Lan", "Stranger"))
        self.assertNotIn("L-061", {f.rule for f in self.findings(good, manifest=manifest)})
        self.assertIn("L-061", {f.rule for f in self.findings(bad, manifest=manifest)})
        self.assertNotIn("L-061", {f.rule for f in self.findings(bad)})

    def test_l063(self):
        head = (
            "---\nid: IDEA-refunds\ntype: idea\nscope: REF\ntitle: Refunds\naliases: []\n"
            "status: draft\n---\n## INVEST\n\n"
        )
        cols = "| Feature | I | N | V | E | S | T | Reason |\n|---|---|---|---|---|---|---|---|\n"
        good = doc(
            head + cols + "| Request | pass | pass | pass | pass | pass | pass | — |\n",
            "analysis/ideas/IDEA-refunds.md",
        )
        bad = doc(
            head + cols + "| Request | yes | pass | pass | pass | pass | pass | — |\n",
            "analysis/ideas/IDEA-refunds.md",
        )
        self.check_rule("L-063", bad, good)
        plain = doc(
            head.replace("## INVEST", "## Problem") + "text\n",
            "analysis/ideas/IDEA-refunds.md",
        )
        self.assertNotIn("L-063", {f.rule for f in self.findings(plain)})

    def test_l064(self):
        bad = doc((ROOT / "workshop/fixtures/lint/illustration-draw.md").read_text())
        good = doc(
            frontmatter.update(
                bad.raw,
                {"illustration": "none", "illustration_reason": "one screen of prose"},
            )
        )
        self.check_rule("L-064", bad, good)
        found = [f for f in self.findings(bad) if f.rule == "L-064"]
        self.assertEqual([f.sev for f in found], ["warn"])
        self.assertNotIn("L-064", {f.rule for f in self.findings(bad, gate="draft")})
        self.assertNotIn("L-064", {f.rule for f in self.findings(doc())})
        # submit-review reads this sentence and ignores warnings.
        self.assertIn("0 blocking error(s)", lint.report_text(self.context([bad]), found))

    def test_l065(self):
        (self.base / "work/general/FEAT-001/diagrams").mkdir(parents=True)
        (self.base / "work/general/FEAT-001/diagrams/flow.json").write_text(
            '{"title": "Return", "spec_ids": ["AC-001-1"]}\n'
        )
        old = (
            "### AC-001-1 — Return during the window\n"
            "Given a parcel delivered 6 days ago\n"
            "When the buyer requests a return\n"
            'Then the request has status "Awaiting inspection" '
            "and the original price is recorded\n"
        )
        withdrawn = GOOD.replace(old, "~~AC-001-1~~ withdrawn — CR-001\n")
        self.check_rule("L-065", doc(withdrawn), doc())
        found = [f for f in self.findings(doc(withdrawn)) if f.rule == "L-065"]
        self.assertEqual([f.sev for f in found], ["warn"])
        self.assertIn(
            "0 blocking error(s)", lint.report_text(self.context([doc(withdrawn)]), found)
        )

    def test_l070(self):
        (self.base / "work/general/FEAT-001/diagrams").mkdir(parents=True)
        (self.base / "work/general/FEAT-001/diagrams/flow.json").write_text(
            '{"title": "Return", "spec_ids": ["AC-001-1"]}\n'
        )
        (self.base / "work/general/FEAT-001/diagrams/flow.svg").write_text("<svg/>\n")
        shown = GOOD.replace(
            "## UI/UX\n", "## UI/UX\n\n![Return flow (AC-001-1)](diagrams/flow.svg)\n", 1
        )
        self.assertNotEqual(shown, GOOD)
        self.check_rule("L-070", doc(), doc(shown))
        found = [f for f in self.findings(doc()) if f.rule == "L-070"]
        self.assertEqual([f.sev for f in found], ["warn"])
        gone = shown.replace("diagrams/flow.svg", "diagrams/gone.svg")
        self.assertIn("L-070", {f.rule for f in self.findings(doc(gone))})
        (self.base / "work/general/FEAT-001/diagrams/flow.svg").unlink()
        self.assertNotIn("L-070", {f.rule for f in self.findings(doc())})

    def registry(self, *rows):
        table = tables.Table(list(schema.ASSET_REGISTRY_COLUMNS))
        table.rows = [list(r) for r in rows]
        path = self.base / ".metadata/asset-registry.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# asset-registry\n\n" + table.render())

    def test_l066(self):
        row = (
            "ASSET-001",
            "inputs/assets/ASSET-001.png",
            "mockup",
            "sha",
            "now",
            "user",
            "FEAT-001",
            "captured",
        )
        self.registry(row)
        listed = update(assets=["ASSET-001"])
        cited = doc(
            listed.replace(
                "## UI/UX\n", "## UI/UX\n\n- ASSET-001 (mockup) — default and error states\n", 1
            )
        )
        self.check_rule("L-066", doc(listed), cited)
        self.registry()
        self.assertIn("L-066", {f.rule for f in self.findings(cited)})

    def test_l067(self):
        row = (
            "ASSET-001",
            "inputs/assets/ASSET-001.url",
            "figma",
            "sha",
            "now",
            "https://x",
            "FEAT-001",
            "captured",
        )
        self.registry(row)
        self.assertIn("L-067", {f.rule for f in self.findings(doc())})
        self.assertEqual({f.sev for f in self.findings(doc()) if f.rule == "L-067"}, {"warn"})
        other = row[:6] + ("FEAT-002",) + row[7:]
        self.registry(other)
        self.assertNotIn("L-067", {f.rule for f in self.findings(doc())})
        doc_kind = row[:2] + ("document",) + row[3:]
        self.registry(doc_kind)
        self.assertNotIn("L-067", {f.rule for f in self.findings(doc())})

    def test_l062(self):
        amendment = doc(
            "---\nid: AMD-001\ntype: amendment\nscope: REF\ntitle: Amend FEAT-001\naliases: []\n"
            "status: proposed\naffects: [FEAT-001]\n---\n## Current wording\n\n> a\n",
            "records/changes/AMD-001.md",
        )
        feature = doc()
        self.assertIn(
            "L-062",
            {f.rule for f in lint.lint_document(feature, self.context([feature, amendment]))},
        )
        done = doc(
            amendment.raw.replace("status: proposed", "status: applied"),
            "records/changes/AMD-001.md",
        )
        self.assertNotIn(
            "L-062", {f.rule for f in lint.lint_document(feature, self.context([feature, done]))}
        )

    def test_l083(self):
        def question(ident, **fields):
            head = {
                "id": ident,
                "type": "q",
                "status": "open",
                "affects": "[FEAT-001]",
                **fields,
            }
            front = "\n".join(f"{k}: {v}" for k, v in head.items())
            return doc(
                f"---\n{front}\nscope: REF\ntitle: Which window\naliases: []\n---\n## Question\n",
                f"records/{ident}.md",
            )

        feature = doc()

        def rules(*records):
            ctx = self.context([feature, *records])
            return {f.rule for f in lint.lint_document(feature, ctx)}

        self.assertIn("L-083", rules(question("Q-001")))
        self.assertIn("L-083", rules(question("Q-001", blocking="false")))
        self.assertNotIn("L-083", rules(question("Q-001", stage="dev")))
        self.assertNotIn("L-083", rules(question("Q-001", status="answered")))
        self.assertNotIn("L-083", rules(question("Q-001", affects="[FEAT-002]")))
        self.assertIn("L-083", lint.REVIEW)

    def test_the_foundation_review_reads_no_design(self):
        from unittest import mock

        feature = doc(update(kind="foundation"))
        design = {"tooling": {"design": "foundation"}}
        with (
            mock.patch("kitlib.workspace.find_root", return_value=self.base),
            mock.patch("kitlib.stack.load", return_value=design),
        ):
            found = {f.rule for f in lint.lint_document(feature, self.context([feature]))}
        # The design set is the BA line's; FEAT-000's plan waits for it, never its review.
        self.assertNotIn("L-084", found)
        self.assertNotIn("L-084", lint.REVIEW)

    def test_l071(self):
        document = doc(update(legacy_ids=["F04.06"]))
        self.assertIn("L-071", {f.rule for f in self.findings(document)})
        self.assertNotIn("L-071", {f.rule for f in self.findings(doc())})

    def test_l072(self):
        self.check_rule("L-072", doc(GOOD + "\n[gone](missing.md)\n"))

    def test_l072_in_a_snapshot_is_one_note_not_one_per_link(self):
        """A snapshot's links are evidence of what the source said, not claims about this tree."""
        text = snapshot(GOOD + "\n[a](a.md)\n[b](b.md)\n[c](c.md)\n")
        found = [
            f for f in self.findings(doc(text, "inputs/sources/SRC-0001.md")) if f.rule == "L-072"
        ]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].sev, "warn")
        self.assertIn("3 relative link(s)", found[0].msg)

    def test_l072_a_snapshot_whose_links_resolve_says_nothing(self):
        text = snapshot(GOOD + "\n[a](a.md)\n")
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "inputs/sources").mkdir(parents=True)
            (base / "inputs/sources/a.md").write_text("target\n")
            document = doc(text, "inputs/sources/SRC-0001.md")
            (base / document.path).write_text(text)
            ctx = lint.Context(base, docs=[document], gate="review", scope="REF")
            self.assertNotIn("L-072", {f.rule for f in lint.lint_document(document, ctx)})

    def test_l009_threshold_phrases_are_not_hedges(self):
        """`at most 150 ms` already names the actor's condition and the bound the rule wants."""
        for phrase in (
            "Then the response time is at most 150 ms on the reference computer.",
            "Then all 4 rows show the current branch and the identity.",
            "Then the app opens at exactly 1 page per workspace.",
        ):
            text = GOOD.replace("Then the request has status", phrase)
            self.assertNotIn(
                "L-009",
                {f.rule for f in self.findings(doc(text))},
                f"a counted phrase was read as a hedge: {phrase}",
            )

    def test_l009_still_flags_a_bare_count_word(self):
        for phrase in ("Then most requests are shown.", "Then in most cases the request has"):
            text = GOOD.replace("Then the request has status", phrase)
            self.assertIn("L-009", {f.rule for f in self.findings(doc(text))}, phrase)

    def test_l009_exact_limits_and_role_nouns_are_not_hedges(self):
        for phrase in (
            "Then every request is never refunded twice and always keeps all 100% of",
            "Then the support agent role is recorded and the request has status",
        ):
            text = GOOD.replace("Then the request has status", phrase)
            self.assertNotIn("L-009", {f.rule for f in self.findings(doc(text))}, phrase)
        verb = GOOD.replace("Then the request has status", "Then the service will support status")
        self.assertIn("L-009", {f.rule for f in self.findings(doc(verb))})

    def test_l074(self):
        self.check_rule("L-074", doc(GOOD.replace("phone call.", "phone call is exercised.")))

    def test_l075(self):
        rewritten = GOOD.replace(
            "Then the request has status", "Then Given a parcel delivered 6 days ago"
        )
        self.check_rule("L-075", doc(rewritten))

    def test_l077(self):
        self.check_rule("L-077", doc(update(jira_summary="Submit a return request")))

    def test_l078(self):
        self.check_rule(
            "L-078",
            doc(
                GOOD.replace(
                    '- IF a parcel has no delivery date THEN display "Contact support".',
                    "None",
                )
            ),
        )

    def test_l080(self):
        extra = "".join(
            f"### AC-001-{n} — Case {n}\nGiven parcel {n} was delivered\n"
            f'When the buyer asks\nThen status is "Open {n}"\n'
            for n in range(3, 9)
        )
        document = doc(GOOD.replace("## Business rules", extra + "## Business rules"))
        found = [f for f in self.findings(document) if f.rule == "L-080"]
        self.assertEqual([f.sev for f in found], ["warn"])
        self.assertNotIn("L-080", {f.rule for f in self.findings(doc())})

    def test_l082(self):
        text = GOOD.replace("status: accepted", "status: in-development")
        document = doc(text)
        put(self.base / "work/general/FEAT-001/FEAT-001.feature.md", text)
        self.assertIn("L-082", {f.rule for f in self.findings(document)})
        self.assertNotIn("L-082", {f.rule for f in self.findings(doc())})

    def test_every_rule_has_a_named_test(self):
        covered = {"L-" + name.removeprefix("test_l") for name in dir(self) if re_rule(name)}
        self.assertEqual(lint.RULE_IDS, covered)

    def test_every_rule_has_help_text(self):
        self.assertEqual(lint.RULE_IDS, set(lint.RULE_HELP))
        self.assertTrue(all(isinstance(v, str) and v for v in lint.RULE_HELP.values()))

    def test_line_numbers_and_exempt_wording(self):
        text = GOOD.replace("the original price", "the FAST original price")
        finding = next(f for f in self.findings(doc(text)) if f.rule == "L-009")
        self.assertEqual(
            finding.line, next(n for n, s in enumerate(text.splitlines(), 1) if "FAST" in s)
        )
        safe = GOOD.replace(
            "## Goal\n", '## Goal\nShould have: Where returns apply, display "fast" and "should".\n'
        )
        safe = update(safe, priority="Should have", title="Fast returns")
        safe += "\n## Background\nThis used to be fast.\n"
        self.assertNotIn("L-009", {f.rule for f in self.findings(doc(safe))})
        bounded = GOOD.replace("the original price", "the breakfast price")
        self.assertNotIn("L-009", {f.rule for f in self.findings(doc(bounded))})

    def test_fences_tombstones_and_large_ordinal(self):
        text = GOOD.replace("AC-001-2", "AC-001-3").replace(
            "## Business rules", "~~AC-001-2~~ withdrawn\n## Business rules"
        )
        text += "\n~~~md\n### AC-999-4\n## Out of scope\nfast\n~~~\n"
        self.assertNotIn("L-017", {f.rule for f in self.findings(doc(text))})
        self.assertEqual(len(doc(text).ac), 2)
        self.assertIn(
            "L-017",
            {f.rule for f in self.findings(doc(GOOD.replace("AC-001-2", "AC-001-999999999999")))},
        )

    def test_waiver_targets_exact_id_only(self):
        bad = doc(GOOD.replace("reason:", "because"))
        decision = doc(
            "---\nid: DEC-001\ntype: dec\nstatus: accepted\nwaives: [L-013]\n"
            "applies_to: [FEAT-001]\nevidence: https://approval.test/1\n---\n"
            "Accepted exclusion.\n",
            "records/decisions/DEC-001.md",
        )
        ctx = self.context([bad, decision])
        lint.load_waivers(ctx)
        findings = lint.collect(ctx)
        self.assertTrue(next(f.waiver for f in findings if f.rule == "L-013"))
        ctx.docs[-1] = doc(decision.raw.replace("https://", "http://"), decision.path)
        ctx.waivers = []
        lint.load_waivers(ctx)
        self.assertFalse(ctx.waivers)

    def test_cr_suppresses_drift_not_signoff(self):
        bad = doc(GOOD.replace("the original price", "the paid price"))
        cr = doc(
            "---\nid: CR-001\ntype: cr\nstatus: proposed\naffected_ids: [FEAT"
            "-001]\n---\nReturn amount changes.\n",
            "records/changes/CR-001.md",
        )
        registry = tables.Table(list(schema.REGISTRY_COLUMNS))
        registry.upsert("REF:FEAT-001", {"Last published draft hash": hashing.draft_hash(GOOD)})
        fs = lint.lint_document(bad, self.context([bad, cr], registry=registry))
        self.assertNotIn("L-042", {f.rule for f in fs})
        self.assertIn("L-045", {f.rule for f in fs})


class CompilerGateTests(unittest.TestCase):
    def test_sample_defects_block_review_and_l076_is_not_a_rule(self):
        self.assertNotIn("L-076", lint.RULE_IDS)
        self.assertNotIn("L-073", lint.RULE_IDS)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve() / ".specwright"
        workspace.init(root, "flat", "GL", "GitLanes")
        source = (ROOT / "workshop/fixtures/compile/SRC-0010.md").read_text()
        put(root / "inputs/sources/SRC-0010.md", source)
        put(
            root / "analysis/BO-002.md",
            "---\nid: BO-002\ntype: bo\nscope: GL\nstatus: approved\naliases: []\n"
            "title: Accounts\n---\n## Outcome\n\nKeep identities together.\n",
        )
        feature_doc = """---
id: FEAT-001
type: feature
scope: GL
title: Test and repair a connection
aliases: [F04.06]
legacy_ids: [F04.06]
status: in-development
priority: should
bo: [BO-002]
br: []
nfr: []
sources: []
jira_summary: Test and repair a connection
code: true
---
## Goal
As a user, I want to check an account. Business objective: BO-002.
## Context
Given the context of F04.06
## Acceptance criteria
### AC-001-1 — works
- **Given** a working account
- **When** F04.06 AC1 is exercised
- **Then** Given a working account, then the result says it works
### AC-001-2 — revoked
- **Given** a revoked token
- **When** F04.06 AC2 is exercised
- **Then** the result says so <per-AC result and reason>
## Business rules
- BR-009 A test never changes anything on the server.
## Edge cases and error behavior
None
## Non-functional
None — no target (SRC-0010:L1#abcd)
## UI/UX
None
## Out of scope
None — no line names F04.06 (SRC-0010:L1#abcd)
## Dependencies and relations
None
## Open questions
None
"""
        put(root / "work/general/FEAT-001/FEAT-001.feature.md", feature_doc)
        put(
            root / "work/general/FEAT-001/FEAT-001.coverage.json",
            '{"profile":"heading-feature","source":"SRC-0010","legacy_ids":["F04.06"],'
            '"actor":"a user","page":"Accounts page","sizing_dec":null,"items":[]}\n',
        )
        other = feature_doc.replace("FEAT-001", "FEAT-002").replace("F04.06", "F04.07")
        other = other.replace("AC-001-", "AC-002-")
        put(root / "work/general/FEAT-002/FEAT-002.feature.md", other)
        put(
            root / "work/general/FEAT-002/FEAT-002.coverage.json",
            '{"profile":"heading-feature","source":"SRC-0010","legacy_ids":["F04.07"],'
            '"actor":"a user","page":"Accounts page","sizing_dec":null,"items":[]}\n',
        )
        tasks = """---
feat: FEAT-001
spec_hash: placeholder
status: draft
---
### TASK-001-1 — [backend] First change
Traces to: AC-001-1
Touches: new:src/repair.rs
Depends on: None
Done when: is exercised
Status: not-started
### TASK-001-2 — [backend] Second change
Traces to: AC-001-2
Touches: new:src/repair.rs
Depends on: None
Done when: the result says it works
Status: not-started
"""
        tasks = tasks.replace(
            "spec_hash: placeholder",
            "spec_hash: "
            + hashing.draft_hash((root / "work/general/FEAT-001/FEAT-001.feature.md").read_text()),
        )
        put_tasks(root / "work/general/FEAT-001/FEAT-001.tasks.md", tasks)
        code, text, err = self._lint(root)
        self.assertEqual(err, "")
        self.assertEqual(code, 20)
        rules = {item["rule"] for item in json.loads(text)["findings"]}
        self.assertTrue(
            {"L-071", "L-074", "L-075", "L-077", "L-078", "L-080", "L-082"} <= rules,
            rules,
        )
        self.assertNotIn("L-076", rules)

    def _lint(self, root):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = lint.main(["--root", str(root), "--gate", "review", "--format", "json"])
        return code, out.getvalue(), err.getvalue()


def re_rule(name):
    return name.startswith("test_l") and name[6:].isdigit()


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / ".specwright"
        workspace.init(self.root, "flat", "REF", "Returns")
        put(self.root / "work/general/FEAT-001/FEAT-001.feature.md", GOOD)
        (self.root / "analysis/BO-001.md").write_text(BO)

    def cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = lint.main(["--root", str(self.root), *args])
        return code, out.getvalue(), err.getvalue()

    def test_good_review_publish_and_report_determinism(self):
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        for gate in ("review", "publish"):
            code, text, err = self.cli("--gate", gate, "--format", "json")
            self.assertEqual((code, err), (0, ""), text)
        report = self.root / ".metadata/generated/lint-report.md"
        first = report.read_bytes()
        self.cli("--gate", "publish")
        self.assertEqual(first, report.read_bytes())
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        self.assertEqual(
            set(p for p in self.root.rglob("*") if p.is_file()) - before.keys(), {report}
        )

    def test_bad_feature_and_all_gate_codes(self):
        bad = (ROOT / "workshop/fixtures/lint/bad-feature.md").read_text()
        put(self.root / "work/general/FEAT-001/FEAT-001.feature.md", bad)
        code, text, _ = self.cli("--format", "json")
        self.assertEqual(code, 20)
        rules = {f["rule"] for f in json.loads(text)["findings"]}
        self.assertTrue({"L-008", "L-009"} <= rules)
        self.assertNotIn("L-013", rules, "an absent Out of scope is no exclusion to check")
        put(self.root / "work/general/FEAT-001/FEAT-001.feature.md", "---\nid: [\n---\n")
        for gate, expected in lint.GATES.items():
            self.assertEqual(self.cli("--gate", gate)[0], expected)

    def test_failure_is_loud_and_closed(self):
        with mock.patch.object(lint, "collect", side_effect=RuntimeError("checker unavailable")):
            code, text, err = self.cli()
        self.assertEqual(code, 2)
        self.assertEqual(text, "")
        self.assertIn("LINT FAILED CLOSED", err)
        with mock.patch.object(lint.fsio, "atomic_write", side_effect=OSError("read-only")):
            self.assertEqual(self.cli()[0], 2)

    def test_usage_help_and_missing_root(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as raised:
            lint.main([])
        self.assertEqual(raised.exception.code, 2)
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as raised:
            lint.main(["--help"])
        self.assertEqual(raised.exception.code, 0)
        shutil.rmtree(self.root / "work")
        (self.root / "project.yaml").unlink()
        self.assertEqual(self.cli()[0], 2)

    def test_explain_prints_a_rule_description(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = lint.main(["--root", str(self.root), "--explain", "L-040"])
        self.assertEqual(code, 0)
        self.assertIn("L-040:", out.getvalue())
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(lint.main(["--root", str(self.root), "--explain", "L-999"]), 2)

    def test_program_selection_and_cross_scope_resolution(self):
        (self.root / "project.yaml").unlink()
        workspace.init(self.root, "program", "REF", "Returns")
        workspace.init(self.root, "program", "ORD", "Orders")
        selected = self.root / "projects/REF"
        put(
            selected / "work/general/FEAT-001/FEAT-001.feature.md",
            GOOD.replace("BO-001", "ORD:BO-001"),
        )
        (self.root / "projects/ORD/analysis/BO-001.md").write_text(BO.replace("REF", "ORD"))
        self.assertEqual(self.cli()[0], 2)
        code, text, _ = self.cli("--scope", "REF", "--format", "json")
        self.assertEqual(code, 0, text)
        self.assertTrue((selected / ".metadata/generated/lint-report.md").exists())
        self.assertFalse((self.root / ".metadata/generated/lint-report.md").exists())

    def test_bad_registry_and_invalid_utf8_are_findings(self):
        (self.root / ".metadata/id-registry.md").write_text("| Wrong |\n|---|\n| x |\n")
        (self.root / "analysis/broken.md").write_bytes(b"\xff")
        code, text, _ = self.cli("--format", "json")
        self.assertEqual(code, 20)
        self.assertEqual(sum(f["rule"] == "L-001" for f in json.loads(text)["findings"]), 2)


if __name__ == "__main__":
    unittest.main()
