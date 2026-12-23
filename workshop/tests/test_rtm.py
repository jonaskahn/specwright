import shutil
import tempfile
import unittest
from pathlib import Path

from kitlib import frontmatter, gitignore, paths, publish, rtm, schema, workspace, writelog
from tests.support import put

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures/refund/after-spec"


class RtmTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "refund" / ".specwright"
        shutil.copytree(FIXTURE, self.root)

    def test_orphan_and_empty_bo_survive_rebuild(self):
        rtm.rebuild(self.root, "REF")
        self.assertIn("REF:FEAT-002 orphan: no BO (L-005)", rtm.check(self.root))
        doc = rtm.read_table(self.root / ".metadata/rtm.md", rtm.rtm_header())
        self.assertEqual(doc.table.get("REF:FEAT-002", "BO [sw-craft]"), "—")
        self.assertIsNotNone(doc.table.find("REF:AC-002-1"))

    def test_a_rule_stated_in_a_feature_is_defined_there(self):
        doc = self.root / "work/general/FEAT-002/FEAT-002.feature.md"
        text = doc.read_text().rstrip() + "\n\n## Business rules\n\n- BR-077 At most one.\n"
        doc.write_text(text)
        rtm.registry_upsert(
            self.root / ".metadata/id-registry.md", "REF:BR-077", {"Title": "One"}, "sw-craft"
        )
        self.assertFalse([line for line in rtm.check(self.root) if "BR-077" in line])
        doc.write_text(text.replace("- BR-077 At most one.", "- At most one, per BR-077."))
        self.assertTrue([line for line in rtm.check(self.root) if "BR-077" in line])

    def test_rebuild_preserves_every_cell_and_registry_evidence(self):
        rtm.set_cell(self.root, "REF", "FEAT-001", "Tracker", "PROJ-14", "sw-ship")
        path = self.root / ".metadata/id-registry.md"
        rtm.registry_upsert(
            path, "REF:FEAT-001", {"Tracker key": "PROJ-14", "State": "published"}, "sw-ship"
        )
        before = (self.root / ".metadata/rtm.md").read_bytes(), path.read_bytes()
        rtm.rebuild(self.root, "REF")
        self.assertEqual(before, ((self.root / ".metadata/rtm.md").read_bytes(), path.read_bytes()))

    def test_the_matrix_is_tracked_truth_and_a_set_is_logged(self):
        self.assertEqual(paths.RTM, ".metadata/rtm.md")
        self.assertFalse(any("rtm" in line for line in gitignore.spec_ignore_lines()))
        rtm.set_cell(self.root, "REF", "FEAT-001", "Test ref", "TC-1", "sw-forge")
        writes = writelog.writes(self.root / paths.WRITE_LOG)
        self.assertEqual([w.skill for w in writes[paths.RTM]], ["sw-forge"])

    def test_a_task_level_record_keeps_the_feature_tracker_cell(self):
        rtm.set_cell(self.root, "REF", "FEAT-001", "Tracker", "PROJ-14", "sw-ship")
        plan = {"scope_id": "REF:FEAT-001", "rows": [{"id": "REF:TASK-001-1"}]}
        publish.record_levels(self.root, plan, {"REF:TASK-001-1": "PROJ-15"}, "sha256:1")
        doc = rtm.read_table(self.root / paths.RTM, rtm.rtm_header())
        self.assertEqual(doc.table.get("REF:FEAT-001", "Tracker [sw-ship]"), "PROJ-14")

    def test_reject_ownership_without_writes(self):
        path = self.root / ".metadata/rtm.md"
        before = path.read_bytes()
        with self.assertRaises(rtm.OwnershipError):
            rtm.set_cell(self.root, "REF", "FEAT-001", "Tracker", "PROJ-14", "shared-trace")
        self.assertEqual(path.read_bytes(), before)
        with self.assertRaises(rtm.OwnershipError):
            rtm.registry_upsert(
                self.root / ".metadata/id-registry.md",
                "REF:FEAT-001",
                {"Tracker key": "PROJ-14"},
                "sw-craft",
            )
        with self.assertRaises(ValueError):
            rtm.set_cell(self.root, "REF", "FEAT-001", "missing", "x", "qa")
        with self.assertRaises(ValueError):
            rtm.set_cell(self.root, "REF", "FEAT-099", "Test ref", "x", "qa")

    def test_dangling_duplicate_jira_and_tombstone(self):
        path = self.root / "work/general/FEAT-001/FEAT-001.feature.md"
        path.write_text(path.read_text() + "\nSee BR-099.\n")
        for feat in ("FEAT-001", "FEAT-002"):
            rtm.registry_upsert(
                self.root / ".metadata/id-registry.md",
                "REF:" + feat,
                {"Tracker key": "PROJ-14"},
                "sw-ship",
            )
        path.write_text(
            path.read_text().replace("### AC-001-2 — Duplicate request", "~~AC-001-2~~ withdrawn")
        )
        rtm.rebuild(self.root, "REF")
        findings = "\n".join(rtm.check(self.root))
        self.assertIn("dangling reference: REF:BR-099", findings)
        self.assertIn("L-037", findings)
        self.assertIn("REF:AC-001-2 tombstone", findings)
        self.assertIsNotNone(
            rtm.read_table(self.root / ".metadata/rtm.md", rtm.rtm_header()).table.find(
                "REF:AC-001-2"
            )
        )

    def test_impact_includes_criteria_and_jira(self):
        rtm.registry_upsert(
            self.root / ".metadata/id-registry.md",
            "REF:FEAT-001",
            {"Tracker key": "PROJ-14"},
            "sw-ship",
        )
        result = rtm.impact(self.root, "BO-001", "REF")
        self.assertEqual(result["features"], ["REF:FEAT-001"])
        self.assertEqual(result["criteria"], ["REF:AC-001-1", "REF:AC-001-2"])
        self.assertEqual(result["tracker"], ["PROJ-14"])
        self.assertEqual(rtm.impact(self.root, "PROJ-14", "REF")["features"], ["REF:FEAT-001"])
        with self.assertRaises(ValueError):
            rtm.impact(self.root, "BO-099", "REF")

    def test_duplicate_definitions_block_rebuild_and_bad_yaml_fails(self):
        source = self.root / "work/general/FEAT-001/FEAT-001.feature.md"
        duplicate = source.with_name("duplicate.feature.md")
        duplicate.write_bytes(source.read_bytes())
        before = (self.root / ".metadata/rtm.md").read_bytes()
        self.assertIn("duplicate definition", "\n".join(rtm.check(self.root)))
        with self.assertRaises(ValueError):
            rtm.rebuild(self.root, "REF")
        self.assertEqual(before, (self.root / ".metadata/rtm.md").read_bytes())
        duplicate.write_text("---\nid: [broken\n---\n")
        with self.assertRaises(ValueError):
            rtm.scan(self.root)

    def test_cross_scope_resolution_and_snapshot_prose(self):
        root = Path(self.temp.name) / "program" / ".specwright"
        workspace.init(root, "program", "REF", "Refunds")
        workspace.init(root, "program", "ORD", "Orders")
        ref = root / "projects/REF"
        order = root / "projects/ORD"
        (order / "analysis/BO-001.md").write_text(
            frontmatter.render({"id": "BO-001", "type": "bo"}, "# Outcome\n")
        )
        put(
            ref / "work/general/FEAT-001/FEAT-001.feature.md",
            frontmatter.render(
                {"id": "FEAT-001", "type": "feature", "bo": ["ORD:BO-001"]},
                "## Acceptance criteria\n### AC-001-1 — Works\nDone.\n",
            ),
        )
        (ref / "inputs/snapshots/jira/source.md").write_text(
            frontmatter.render(
                {"id": "SRC-0001", "type": "snapshot"}, "FEAT-099 BR-099 are quoted text."
            )
        )
        self.assertEqual(rtm.check(root), [])
        self.assertEqual(rtm.impact(root, "ORD:BO-001", "REF")["features"], ["REF:FEAT-001"])
        self.assertNotIn("REF:FEAT-099", rtm.scan(root)[0])

    def test_historical_rows_are_retained_and_bad_tables_fail(self):
        (self.root / "work/general/FEAT-002/FEAT-002.feature.md").unlink()
        rtm.rebuild(self.root, "REF")
        self.assertIn("historical row", "\n".join(rtm.check(self.root)))
        path = self.root / ".metadata/id-registry.md"
        path.write_text("not a table\n")
        with self.assertRaises(ValueError):
            rtm.read_table(path, list(schema.REGISTRY_COLUMNS))


class RegistryColumnTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "id-registry.md"
        old = rtm.tables.Table(list(schema.REGISTRY_COLUMNS))
        old.upsert("REF:FEAT-001", {"Kind": "feature", "State": "published"})
        self.path.write_text("# ID registry\n\n" + old.render())

    def test_shape_may_name_a_reservation_but_not_touch_remote_keys(self):
        rtm.registry_upsert(
            self.path,
            "REF:FEAT-002",
            {"Kind": "feature", "Title": "Reset password", "Aliases": "LEG-12"},
            "sw-craft",
        )
        with self.assertRaises(rtm.OwnershipError):
            rtm.registry_upsert(self.path, "REF:FEAT-002", {"Tracker key": "PROJ-1"}, "sw-craft")
        doc = rtm.read_table(self.path, list(schema.REGISTRY_COLUMNS))
        self.assertEqual(doc.table.value("REF:FEAT-002", "Aliases"), "LEG-12")

    def test_ingest_owns_snapshot_and_source_ref_only(self):
        cells = {
            "Kind": "snapshot",
            "Last snapshot": "inputs/sources/SRC-0001.md",
            "Source ref": "wiki:12",
        }
        rtm.registry_upsert(self.path, "REF:SRC-0001", cells, "sw-craft")
        with self.assertRaises(rtm.OwnershipError):
            rtm.registry_upsert(self.path, "REF:SRC-0001", {"Confluence id": "9"}, "sw-craft")
