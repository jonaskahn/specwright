"""The change map in docs/architecture.md: its place, its rows, and what it is checked against."""

import tempfile
import unittest
from pathlib import Path

from kitlib import changemap, coldtest, foundation, layout, repopaths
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


class CheckTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve()

    def hints(self):
        return changemap.hints(repopaths.Repo(self.repo), self.repo)

    def test_rows_that_are_not_whole(self):
        table = MAP.split("| --- | --- | --- |\n")[0] + "| --- | --- | --- |\n"
        table += "| `src/a.ts` | `src/gone.ts` | |\n| the client | x | nothing: it has no user |\n"
        table += "| `src/a.ts` | all | the calls |\n"
        put(self.repo / "docs/architecture.md", table)
        put(self.repo / "src/a.ts", "x")
        found = "\n".join(changemap.problems(repopaths.Repo(self.repo), self.repo))
        self.assertIn('src/a.ts: "Not touched" is empty', found)
        self.assertIn("src/a.ts: names src/gone.ts, which does not exist", found)
        self.assertIn("the client: the first cell needs the path", found)
        self.assertIn("src/a.ts: stands twice", found)
        self.assertEqual(len(found.splitlines()), 4, found)

    def test_a_shared_part_without_a_row(self):
        cases = {
            "typescript": (
                "src/shared/money.ts",
                {
                    "src/features/cart/a.ts": "import { cents } from '@/shared/money';",
                    "src/features/pay/b.tsx": 'import { cents } from "../../shared/money";',
                    "src/features/pay/b.test.ts": "import x from '../only-tests';",
                },
            ),
            "python": (
                "src/shop/shared/money.py",
                {
                    "src/shop/cart/a.py": "from shop.shared.money import cents\n",
                    "src/shop/pay/b.py": "from ..shared import money, other\n",
                },
            ),
            "go": (
                "internal/money/",
                {
                    "internal/money/money.go": "package money\n",
                    "internal/cart/a.go": 'import (\n\t"fmt"\n\t"shop/internal/money"\n)\n',
                    "cmd/shop/main.go": 'import m "github.com/acme/shop/internal/money"\n',
                },
            ),
            "java": (
                "src/main/java/com/shop/shared/Money.java",
                {
                    "src/main/java/com/shop/cart/A.java": "import com.shop.shared.Money;\n",
                    "src/main/java/com/shop/pay/B.java": "import com.shop.shared.Money;\n",
                },
            ),
            "dart": (
                "lib/shared/money.dart",
                {
                    "lib/features/cart/a.dart": "import 'package:shop/shared/money.dart';",
                    "lib/features/pay/b.dart": "import '../../shared/money.dart';",
                },
            ),
        }
        for language, (part, files) in cases.items():
            with self.subTest(language), tempfile.TemporaryDirectory() as tmp:
                self.repo = Path(tmp).resolve()
                if not part.endswith("/"):
                    put(self.repo / part, "x\n")
                for name, text in files.items():
                    put(self.repo / name, text)
                who = "features" if language in ("typescript", "dart") else "folders"
                self.assertEqual(self.hints(), [f"{part} is used by 2 {who} and has no row"])
                row = f"| `{part}` | both | nothing |"
                put(
                    self.repo / "docs/architecture.md",
                    f"## {changemap.HEADING}\n\n| a | b | c |\n| --- | --- | --- |\n{row}\n",
                )
                self.assertEqual(self.hints(), [])

    def test_a_part_of_one_feature_needs_no_row(self):
        put(self.repo / "src/features/cart/total.ts", "x")
        put(self.repo / "src/features/cart/a.ts", "import x from './total';")
        put(self.repo / "src/features/cart/list/b.ts", "import x from '../total';")
        put(self.repo / "src/features/pay/c.ts", "import x from '../cart/total';")
        self.assertEqual(self.hints(), [], "one other feature is not two")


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
