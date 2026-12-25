"""The change map in docs/architecture.md: its place, its rows, and what it is checked against."""

import tempfile
import unittest
from pathlib import Path

from kitlib import changemap, coldtest, foundation, layout
from tests.support import put

MAP = """# Shop

## Structure

Flat.

## What a change reaches

Look here first.

| If you change | Also check | Not touched |
| --- | --- | --- |
| `src/shared/api/client.ts` | every `src/features/<name>/api.ts`, `src/app/login/page.tsx` | \
`src/shared/ui/` |
| `src/app/layout.tsx` | every page, `e2e/smoke.spec.ts` | the API calls |

## Data

None.
""".replace("\\\n", "")


class PlaceTests(unittest.TestCase):
    def test_the_foundation_leaves_the_place_and_nothing_to_fill(self):
        page = layout.architecture_md("Shop", "backend", ["## Structure", "", "Layers.", ""])
        self.assertEqual(page.count(f"## {changemap.HEADING}"), 1)
        body = changemap.section(page)
        self.assertIn(changemap.EMPTY, body)
        self.assertNotIn("UNKNOWN", body)
        self.assertEqual(changemap.rows(page), [])
        self.assertIsNone(
            changemap.section(layout.architecture_md("Tool", "backend", shared=False))
        )

    def test_agents_md_leads_to_it_once_and_repeats_none_of_it(self):
        tooling = foundation.default_tooling({"layers": {"backend": {"language": "go"}}})
        tooling["layers"]["backend"]["structure"] = "layers"
        text = foundation.agents_md(tooling, "Shop")
        self.assertEqual(text.count("docs/architecture.md"), 1)
        self.assertIn("| A shared part, a new folder, or an import", text)
        self.assertNotIn(changemap.HEADING, text)
        self.assertNotIn(changemap.INTRO, text)

    def test_rows_and_their_paths(self):
        (client, frame) = changemap.rows(MAP)
        self.assertEqual(changemap.paths(client[0]), ["src/shared/api/client.ts"])
        self.assertEqual(
            changemap.paths(client[1]), ["src/features/<name>/api.ts", "src/app/login/page.tsx"]
        )
        self.assertEqual(frame[2], "the API calls")


class ColdTests(unittest.TestCase):
    def test_a_mapped_part_is_asked_about(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            put(repo / "AGENTS.md", "# Shop\n")
            self.assertEqual(coldtest.mapped(repo, []), ("", []))
            put(repo / "web/docs/architecture.md", MAP)
            put(repo / "web/AGENTS.md", "# Shop: web\n")
            part, check = coldtest.mapped(repo, ["web"])
            self.assertEqual(part, "web/src/shared/api/client.ts")
            asked = coldtest.questions("a refund", True, part)
            self.assertEqual(asked[-1]["key"], "reach")
            said = {"reach": {"answer": check}}
            rows = coldtest.check(repo, ["web"], asked[-1:], said)["answers"]
            self.assertTrue(rows[0]["right"], rows)
            said = {"reach": {"answer": check[:1]}}
            rows = coldtest.check(repo, ["web"], asked[-1:], said)["answers"]
            self.assertIn("also names web/src/app/login/page.tsx", rows[0]["why"])


if __name__ == "__main__":
    unittest.main()
