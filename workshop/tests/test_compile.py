"""The heading-feature compiler bundles F04.05 apart from F04.06 and F04.07."""

import re
import unittest
from pathlib import Path

from kitlib import compile as compiler

ROOT = Path(__file__).resolve().parents[2]
SOURCE = (ROOT / "workshop/fixtures/compile/SRC-0010.md").read_text()


class CompileTests(unittest.TestCase):
    def test_split_bundles_by_actor_and_screen(self):
        payload = compiler.propose(SOURCE, "SRC-0010")
        bundles = {tuple(item["legacy_ids"]): item for item in payload["bundles"]}
        self.assertEqual(set(bundles), {("F04.05",), ("F04.06", "F04.07")})
        self.assertEqual(bundles[("F04.05",)]["actor"], "a company developer")
        self.assertEqual(bundles[("F04.06", "F04.07")]["page"], "Accounts page")
        self.assertEqual(bundles[("F04.06", "F04.07")]["ac_count"], 4)

    def test_compiled_feature_copies_clauses_and_records_gaps(self):
        catalogue = compiler.parse_snapshot(SOURCE, "SRC-0010")
        features = [item for item in catalogue.features if item.legacy_id in ("F04.06", "F04.07")]
        compiled = compiler.render(catalogue, features, "FEAT-218", "GL", "BO-002", [])
        body = compiled.body
        self.assertNotIn("is exercised", body)
        self.assertNotIn("the context of", body)
        self.assertNotIn("When the user selects", body)
        self.assertNotIn("SRC-0030", body)
        self.assertNotIn("2 repositories", body)
        self.assertRegex(body, r"BR-\d{3}:")
        self.assertIn("**When** [NEEDS CLARIFICATION: Q-", body)
        self.assertRegex(body, r"SRC-0010:L\d+(?:-L\d+)?#[0-9a-f]{4}")
        self.assertEqual(compiled.fm["legacy_ids"], ["F04.06", "F04.07"])
        self.assertTrue(compiled.fm["br"])
        self.assertFalse(compiled.fm["nfr"])
        self.assertEqual(compiler.coverage_problems(SOURCE, "SRC-0010", compiled.coverage), [])
        for match in re.finditer(
            r"- \*\*Given\*\* (.+)\n- \*\*When\*\* .+\n- \*\*Then\*\* (.+)", body
        ):
            self.assertNotIn(match.group(1), match.group(2))
            self.assertNotIn("Given", match.group(2))
