"""Open-question counts come only from declared, kind-correct edges."""

from kitlib import frontmatter, graph, graph_query
from tests.test_workflow import WorkflowTestCase


class GraphModelTests(WorkflowTestCase):
    def write(self, rel, fm, body="# Title\n"):
        path = self.base / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(frontmatter.render(fm, body))

    def question(self, qid, **extra):
        fm = {"id": qid, "type": "q", "scope": "REF", "status": "open", "affects": ["REF:FEAT-001"]}
        fm.update(extra)
        self.write(f"records/questions/{qid}.md", fm, f"# {qid} question\n")

    def lifecycle(self):
        graph.build(self.root, "REF")
        rows = graph_query.board(graph_query.Store(self.root, "REF"))
        return next(r for r in rows if r["id"] == "REF:FEAT-001")

    def test_open_question_blocks_the_board_row(self):
        self.question("Q-001")
        self.question("Q-002", blocking=False)
        row = self.lifecycle()
        self.assertEqual(row["open_q"], ["REF:Q-001", "REF:Q-002"])
        self.assertEqual(row["blocked_by_q"], ["REF:Q-001"])

    def test_proposed_counts_and_answered_does_not(self):
        self.question("Q-001", status="proposed")
        self.question("Q-002", status="answered")
        self.assertEqual(self.lifecycle()["open_q"], ["REF:Q-001"])

    def test_mention_only_question_is_not_counted(self):
        self.question("Q-001", affects=[])
        self.write(
            "records/questions/Q-001.md",
            {"id": "Q-001", "type": "q", "scope": "REF", "status": "open"},
            "# Mentions FEAT-001 only\n",
        )
        self.assertEqual(self.lifecycle()["open_q"], [])

    def test_a_rule_is_found_where_its_feature_states_it(self):
        doc = self.base / "work/general/FEAT-001/FEAT-001.feature.md"
        fm, body = frontmatter.split(doc.read_text())
        body = body.split("## Business rules")[0]
        body += "\n## Business rules\n\n- BR-007 Refunds end after 14 days.\n"
        doc.write_text(frontmatter.render({**fm, "br": ["BR-007"]}, body))
        graph.build(self.root, "REF")
        store = graph_query.Store(self.root, "REF")
        self.assertEqual(store.node("REF:BR-007")["title"], "Refunds end after 14 days")
        edges = store.edges_for({"REF:BR-007"}, "in")
        self.assertEqual({(e.rel, e.res) for e in edges}, {("governed_by", "resolved")})

    def test_a_stray_folder_is_reported_by_build_check_and_the_work_folder_is_ignored(self):
        (self.base / "scratch").mkdir()
        (self.base / ".metadata/run/work").mkdir(parents=True, exist_ok=True)
        (self.base / ".metadata/run/work/notes.md").write_text(
            "---\nid: FEAT-009\n---\nnot evidence\n"
        )
        graph.build(self.root, "REF")
        self.assertIn(
            "REF: stray folder scratch/ is not read as evidence",
            graph.drift_warnings(self.root, "REF"),
        )
        self.assertIn(
            "REF: stray folder scratch/ is not read as evidence", graph.check(self.root, "REF")
        )
        store = graph_query.Store(self.root, "REF")
        self.assertIsNone(store.node("REF:FEAT-009"))
        self.assertEqual(store.freshness(), "fresh")
        (self.base / ".metadata/run/work/more.md").write_text("changed working file")
        self.assertEqual(store.freshness(), "fresh")
