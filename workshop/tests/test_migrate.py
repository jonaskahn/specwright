"""Explicit one-way workspace migration; runtime readers keep no old-name aliases."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from kitlib import frontmatter, hashing
from tests.support import put

SCRIPT = Path(__file__).resolve().parents[2] / "skills/_shared/scripts/migrate.py"
spec = importlib.util.spec_from_file_location("workspace_migrate", SCRIPT)
migrate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(migrate)


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        put(self.root / "project.yaml", "scope: DEMO\n")
        self.folder = self.root / "work/general/FEAT-001"
        self.old = put(
            self.folder / "FEAT-001.story.md",
            "---\nid: FEAT-001\ntype: feature\nstatus: ready-to-publish\n---\n\n"
            "## Criteria\n\nKeep this exact wording.\n",
        )

    def test_dry_run_then_one_way_idempotent_rename(self):
        old_hash = hashing.draft_hash(self.old.read_text())
        history = put(self.folder / "FEAT-001.story.history.jsonl", '{"event":"write"}\n')
        proposal = migrate.plan(self.root)
        self.assertTrue(self.old.exists())
        self.assertTrue(any("FEAT-001.feature.md" in str(dst) for dst, _ in proposal.values()))
        migrate.run(self.root, write=True)
        new = self.folder / "FEAT-001.feature.md"
        self.assertTrue(new.is_file())
        self.assertFalse(self.old.exists())
        self.assertFalse(history.exists())
        self.assertTrue((self.folder / "FEAT-001.feature.history.jsonl").is_file())
        self.assertEqual(hashing.draft_hash(new.read_text()), old_hash)
        self.assertEqual(migrate.plan(self.root), {})

    def test_updates_structural_keys_and_links_but_not_source_material(self):
        put(self.folder / "FEAT-001.tasks.md", "---\nstory: FEAT-001\n---\nSee FEAT-001.story.md\n")
        source = put(
            self.root / "inputs/sources/SRC-0001.md", "The customer said story. FEAT-001.story.md\n"
        )
        before = source.read_bytes()
        migrate.run(self.root, write=True)
        text = (self.folder / "FEAT-001.tasks.md").read_text()
        self.assertEqual(frontmatter.parse(text).fm["feature"], "FEAT-001")
        self.assertIn("FEAT-001.feature.md", text)
        self.assertEqual(source.read_bytes(), before)

    def test_embedded_workspace_migrates_history_and_registry(self):
        embedded = self.root / "repo/.specwright"
        put(embedded / "project.yaml", "scope: DEMO\n")
        folder = embedded / "work/general/FEAT-001"
        put(folder / "FEAT-001.story.md", self.old.read_text())
        put(folder / "FEAT-001.story.history.jsonl", '{"step":"story","kind":"story"}\n')
        registry = put(embedded / ".metadata/id-registry.md", "| DEMO:FEAT-001 | story | - |\n")
        migrate.run(embedded.parent, write=True)
        self.assertTrue((folder / "FEAT-001.feature.md").is_file())
        log = folder / "FEAT-001.feature.history.jsonl"
        self.assertEqual(json.loads(log.read_text()), {"step": "feature", "kind": "feature"})
        self.assertEqual(registry.read_text(), "| DEMO:FEAT-001 | feature | - |\n")
        self.assertEqual(migrate.run(embedded.parent), {})

    def test_program_scope_symlink_is_never_followed(self):
        outside = self.root / "external"
        old = put(outside / "work/general/FEAT-001/FEAT-001.story.md", self.old.read_text())
        put(outside / "project.yaml", "scope: EXT\n")
        (self.root / "projects").mkdir()
        (self.root / "projects/EXT").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "symlink directory"):
            migrate.run(self.root, write=True)
        self.assertTrue(old.is_file())
        self.assertTrue(self.old.is_file())

    def test_collision_refuses_before_any_write(self):
        put(self.folder / "FEAT-001.feature.md", "already here\n")
        before = self.old.read_bytes()
        with self.assertRaisesRegex(ValueError, "already exists"):
            migrate.run(self.root, write=True)
        self.assertEqual(self.old.read_bytes(), before)

    def test_legacy_increment_refuses_before_renaming(self):
        put(
            self.root / "work/general/FEAT-002/FEAT-002.story.md",
            "---\nincrement_of: FEAT-001\n---\nDelta\n",
        )
        with self.assertRaisesRegex(ValueError, "increment_of.*CR"):
            migrate.run(self.root, write=True)
        self.assertTrue(self.old.exists())

    def test_program_scopes_are_migrated_together(self):
        put(self.root / "program.yaml", "name: Example\n")
        second = put(
            self.root / "projects/API/work/general/FEAT-003/FEAT-003.story.md",
            "---\nid: FEAT-003\n---\nStable\n",
        )
        put(self.root / "projects/API/project.yaml", "scope: API\n")
        migrate.run(self.root, write=True)
        self.assertFalse(second.exists())
        self.assertTrue(second.with_name("FEAT-003.feature.md").is_file())

    def test_symlink_is_never_followed(self):
        with tempfile.TemporaryDirectory() as other:
            target = put(Path(other) / "FEAT-009.story.md", "secret\n")
            self.folder.joinpath("linked.story.md").symlink_to(target)
            with self.assertRaisesRegex(ValueError, "symlink"):
                migrate.run(self.root, write=True)
            self.assertEqual(target.read_text(), "secret\n")

    def test_malformed_json_does_not_partially_migrate(self):
        put(self.root / ".metadata/run/lifecycle-pending.json", "not JSON")
        with self.assertRaisesRegex(ValueError, "pending lifecycle"):
            migrate.run(self.root, write=True)
        self.assertTrue(self.old.exists())

    def test_pending_transition_refuses_even_with_valid_json(self):
        put(
            self.root / ".metadata/run/lifecycle-pending.json",
            json.dumps({"target": "DEMO:FEAT-001"}),
        )
        with self.assertRaisesRegex(ValueError, "pending lifecycle"):
            migrate.run(self.root, write=True)
        self.assertTrue(self.old.exists())
