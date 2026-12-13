"""Relative links resolve, and fixing a file twice leaves it unchanged."""

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

from kitlib import links

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "sw_links_under_test", ROOT / "skills/_shared/scripts/sw_links.py"
)
sw_links = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = sw_links
SPEC.loader.exec_module(sw_links)


class LinkTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        feature_doc = self.base / "work/general/FEAT-001/FEAT-001.feature.md"
        feature_doc.parent.mkdir(parents=True)
        feature_doc.write_text("---\nid: FEAT-001\ntype: feature\n---\n", encoding="utf-8")
        other = self.base / "work/general/FEAT-002/FEAT-002.feature.md"
        other.parent.mkdir(parents=True)
        other.write_text(
            "---\nid: FEAT-002\ntype: feature\n---\n\n## Dependencies and relations\n\nFEAT-001\n",
            encoding="utf-8",
        )
        self.other = other

    def test_every_resolved_id_is_a_relative_link(self):
        rendered = links.link_for("FEAT-001", self.other, self.base)
        self.assertEqual(rendered, "[FEAT-001](../FEAT-001/FEAT-001.feature.md)")
        self.assertIsNone(links.link_for("FEAT-999", self.other, self.base))

    def test_fix_is_idempotent_and_skips_citations(self):
        original = (
            self.other.read_text(encoding="utf-8") + "Depends on: FEAT-001\nSRC-0001:L2#abcd\n"
        )
        # The citation is not in a dependency section here; Depends on is.
        once = sw_links.fix_text(original, self.other, self.base)
        twice = sw_links.fix_text(once, self.other, self.base)
        self.assertEqual(once, twice)
        self.assertIn("[FEAT-001](../FEAT-001/FEAT-001.feature.md)", once)
        self.assertIn("SRC-0001:L2#abcd", once)
