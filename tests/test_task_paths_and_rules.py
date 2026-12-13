"""Task contract values must not be read as code paths, and IDs survive a backup.

Covers three defects found while writing a greenfield tasks file:

- `UNKNOWN` (a plan file with no code-root parent yet) used to be resolved by the graph as a
  literal path, so L-052 reported a missing file.
- Rules (BR/NFR/FR) live only as registry rows, so every edge to one stayed "unresolved" and
  L-048 refused a task that cited the rule it implements.
- `record.py backup` writes `.metadata/run/history/<artifact>/<rev>-<sha>.bak`, a folder whose name
  ends in `.md`; `taken_ids` read it as a document and every later ID allocation crashed.
"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "_shared" / "scripts"))

from kitlib import graph, ids, markdown, schema, tables  # noqa: E402

TASKS = """---
feat: FEAT-001
spec_hash: sha256:0
---

### TASK-001-1 — [backend] Write the service

Traces to: AC-001-1
Touches: UNKNOWN
Depends on: None
Done when: the service writes one row
"""

REGISTRY = (
    "# id registry\n\n| "
    + " | ".join(schema.REGISTRY_COLUMNS)
    + " |\n| "
    + " | ".join("---" for _ in schema.REGISTRY_COLUMNS)
    + " |\n"
    + "| GL:BR-001 | br | — | — | — | — | — | — | — | Refund window | — | — |\n"
    + "| GL:BR-002 | br | — | — | — | — | — | — | — | Not cited anywhere | — | — |\n"
    + "| GL:FEAT-001 | feature | — | — | — | — | — | — | reserved | Refunds | — | — |\n"
)


class TouchEdges(unittest.TestCase):
    def edges(self, touches):
        # The files come from the plan's task section (rtm fills details["touches"] from it).
        blocks = markdown.task_blocks(TASKS.split("---", 2)[2])
        details = {"line": 1, "title": blocks["TASK-001-1"].title, "touches": touches}
        seen = []
        made = []

        class FakeGraph:
            nodes: dict = {}
            edges: list = []

        g = FakeGraph()
        g.nodes = {"GL:TASK-001-1": graft_node()}
        original = graph._touch_edge

        def wrap(*a, **k):
            seen.append(a[4])
            made.append(original(*a, **k))
            return made[-1]

        graph._touch_edge = wrap
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "repo").mkdir()
                graph._add_task(
                    g, make_entity(details), root, "work/general/FEAT-001/FEAT-001.tasks.md"
                )
        finally:
            graph._touch_edge = original
        self.last = made[-1] if made else None
        return seen

    def test_unknown_is_not_a_path(self):
        self.assertEqual(self.edges("UNKNOWN"), [])

    def test_none_is_not_a_path(self):
        self.assertEqual(self.edges("None"), [])

    def test_a_real_path_is_kept(self):
        self.assertEqual(self.edges("src/lib.rs"), ["src/lib.rs"])

    def test_a_new_file_mark_is_not_part_of_the_path(self):
        """A plan lists `new:<path>` for a file it creates; the mark is not a folder name."""
        self.edges("new:src/lib.rs")
        self.assertEqual(self.last.dst, "GL:code/src/lib.rs")


class RuleNodes(unittest.TestCase):
    def test_only_cited_rules_get_nodes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / ".metadata").mkdir(parents=True)
            path = base / ".metadata/id-registry.md"
            path.write_text(REGISTRY)
            registry = tables.parse(path.read_text()).table
            self.assertEqual(len(registry.rows), 3)
            g = graph.Graph()
            g.edges.append(
                graph.Edge("GL:FEAT-001", "governed_by", "GL:BR-001", "declared", "x", 1)
            )
            graph._rule_nodes(g, base, "GL", registry, path)
            self.assertIn("GL:BR-001", g.nodes)
            self.assertEqual(g.nodes["GL:BR-001"].kind, "br")
            self.assertEqual(g.nodes["GL:BR-001"].title, "Refund window")
            self.assertNotIn("GL:BR-002", g.nodes)
            self.assertNotIn("GL:FEAT-001", g.nodes)


class BackupFolders(unittest.TestCase):
    def test_a_folder_named_like_a_document_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            feature_doc = base / "work/general/FEAT-001/FEAT-001.feature.md"
            feature_doc.parent.mkdir(parents=True)
            feature_doc.write_text("id: FEAT-001\n")
            backup = base / ".metadata/run/history/work/general/FEAT-001/FEAT-001.feature.md"
            backup.mkdir(parents=True)
            (backup / "r1-abc.bak").write_text("id: FEAT-009\n")
            found = ids.taken_ids(base)
            self.assertIn("FEAT-001", found)
            self.assertNotIn("FEAT-009", found)


def graft_node():
    return graph.Node("GL:TASK-001-1", "task", "active", "t", "-", 1, 1, "-", "")


def make_entity(details):
    return type(
        "Entity",
        (),
        {
            "key": "GL:TASK-001-1",
            "kind": "task",
            "withdrawn": False,
            "fm": details,
            "parent": "GL:FEAT-001",
            "refs": {"GL:FEAT-001"},
        },
    )()


if __name__ == "__main__":
    unittest.main()
