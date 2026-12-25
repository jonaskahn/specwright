"""The owner keeps, migrates or rewrites each file a repository already has."""

import importlib.util
import io
import json
import re
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import appnotes, foundation, oldfiles, recordops, stack, workspace
from tests.support import put

CLI = Path(__file__).resolve().parents[2] / "skills/_shared/scripts/foundation.py"
API = "[project]\nrequires-python = '>=3.13'\ndependencies = ['fastapi==0.121.0']\n"
FROM_KIT = (
    "# Shop — instructions for coding agents\n\n## 1. Think before coding\n\n"
    "State assumptions before writing. When unclear, ask.\n\n"
    "Source: https://raw.githubusercontent.com/x/y/CLAUDE.md\n\n"
    "## Stack (locked sha256:abcdef)\n\n- backend: Python\n\n"
    "## Definition of done\n\n- Every acceptance criterion the task covers has a test.\n"
)
TEAM = ("Never touch `billing/`: ask the finance team first.", "Prices are in cents.")
MIXED = FROM_KIT + "\n## Our rules\n\n" + "".join(f"- {rule}\n" for rule in TEAM)
RULES = (
    "# python conventions\n\nHow we write Python 3.9 in this repository.\n\nTooling: Ruff.\n\n"
    "## Naming\n\n- Name the unit. [1]\n  - Good: `timeout_ms = 5`\n  - Bad: `timeout = 5`\n"
    "\n## Sources\n\n1. PEP 8, https://peps.python.org/pep-0008/, read 2026-01-05.\n"
)


class Existing(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("foundation_cli_oldfiles", CLI)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "shop"
        put(self.repo / "pyproject.toml", API)
        self.root = self.repo / ".specwright"
        workspace.init(self.root, "flat", "REF", "Shop")
        data = stack.empty()
        data["layers"] = stack.detect(self.repo)
        stack.save(stack.path_for(self.root, "REF"), data)
        ctx = recordops.Ctx(self.root, "REF", "sw-craft", today="2026-12-24")
        who = recordops.decision_fields(ctx, "", "", "", "session", "")
        plan = recordops.accept_split(ctx, [], [], "", who, foundation=True)
        recordops.execute(ctx, plan, "accept-split", ", ".join(plan.made))
        self.git("init", "-q")

    def git(self, *argv):
        name = ["-c", "user.name=Jo", "-c", "user.email=jo@shop.test"]
        subprocess.run(["git", *name, *argv], cwd=self.repo, check=True, capture_output=True)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "work")

    def cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = self.module.main([*argv, "--cwd", str(self.root), "--scope", "REF"])
        text = out.getvalue().strip()
        return code, (json.loads(text) if text.startswith("{") else text), err.getvalue()

    def picks(self):
        return {f["file"]: f["pick"] for f in self.cli("scan")[1]["files"]}

    def draft(self):
        code, out, err = self.cli("draft", "--feat", "FEAT-000")
        self.assertEqual(code, 0, err)
        base = workspace.scope_dir(self.root, "REF")
        self.feature = (base / out["feature"]).read_text()
        folder = base / "work/foundation/FEAT-000/foundation"
        return out, {f.split("/foundation/")[-1]: base / f for f in out["files"]}, folder

    def test_each_file_gets_the_pick_its_content_asks_for(self):
        put(self.repo / "AGENTS.md", MIXED)
        put(self.repo / "CLAUDE.md", "Read AGENTS.md first.\n")
        put(self.repo / "GEMINI.md", "- Use tabs.\n- Be brief.\n- Ask first.\n")
        put(self.repo / "CONTRIBUTING.md", "- Squash commits.\n")
        put(self.repo / "docs/conventions/python.md", RULES)
        self.commit()
        self.assertEqual(
            self.picks(),
            {
                "AGENTS.md": "migrate",
                "CLAUDE.md": "keep",
                "GEMINI.md": "migrate",
                "CONTRIBUTING.md": "keep",
                "docs/conventions/python.md": "rewrite",
            },
        )
        asked, _ = self.cli("questions")[1]["existing"]["ask"]
        self.assertIn("2 team rules to keep", asked["table"])
        self.assertIn("an earlier version made it for Python 3.9", asked["table"])
        put(self.repo / "AGENTS.md", FROM_KIT)
        put(self.repo / "docs/conventions/python.md", RULES + "\n")
        self.commit()
        again = self.picks()
        self.assertEqual(again["AGENTS.md"], "rewrite")
        self.assertEqual(again["docs/conventions/python.md"], "migrate")

    def test_what_uses_a_file_stands_beside_it(self):
        put(self.repo / "AGENTS.md", MIXED)
        put(self.repo / "CONTRIBUTING.md", "- Squash commits.\n")
        put(self.repo / ".github/workflows/lint.yml", "run: ./check.sh AGENTS.md\n")
        put(self.repo / "docs/start.md", "Read [our rules](../AGENTS.md#our-rules).\n")
        put(self.repo / "docs/other.md", "NOT-AGENTS.md, MY_AGENTS.md, AGENTS.md.bak\n")
        put(self.repo / "api/README.md", "`AGENTS.md` of this folder; ../lib/AGENTS.md too\n")
        put(self.repo / "CHANGELOG.md", "- Add AGENTS.md\n")
        (self.repo / "GEMINI.md").symlink_to("AGENTS.md")
        self.commit()
        files = {f["file"]: f for f in self.cli("scan")[1]["files"]}
        self.assertEqual(
            files["AGENTS.md"]["used_by"],
            [".github/workflows/lint.yml", "api/README.md", "docs/start.md", "GEMINI.md"],
        )
        self.assertEqual(files["AGENTS.md"]["headings"], ["#our-rules"])
        self.assertNotIn("used_by", files["CONTRIBUTING.md"])
        asked, _ = self.cli("questions")[1]["existing"]["ask"]
        self.assertIn("used by: .github/workflows/lint.yml, ", asked["table"])
        self.cli("set", "--file", "yes", "--used-by", "none")
        self.draft()
        self.assertIn("What uses a changed file still works", self.feature)

    def test_a_file_waits_until_the_owner_says_who_else_uses_it(self):
        put(self.repo / "AGENTS.md", MIXED)
        put(self.repo / "CONTRIBUTING.md", "- Squash commits.\n")
        self.commit()
        _, who = self.cli("questions")[1]["existing"]["ask"]
        self.assertIn("outside this repository use these files: AGENTS.md?", who["q"])
        for answer in ([], ["--used-by", "unknown"]):
            self.assertEqual(self.cli("set", "--file", "yes", *answer)[0], 0)
            out, files, _ = self.draft()
            self.assertEqual(out["waits"], ["AGENTS.md"])
            self.assertNotIn("AGENTS.md", files)
            self.assertIn("Files that stay are not touched", self.feature)
        for wrong in ("AGENTS.md", "AGENTS.md=", "README.md=the site", "DESIGN.md=the site"):
            self.assertEqual(self.cli("set", "--used-by", wrong)[0], 2, wrong)
        self.assertEqual(self.cli("set", "--used-by", "AGENTS.md=the docs  site")[0], 0)
        self.assertEqual(self.cli("questions")[1]["existing"]["ask"], [])
        out, files, _ = self.draft()
        self.assertNotIn("waits", out)
        self.assertIn("AGENTS.md", files)
        self.assertIn("AGENTS.md (used by the docs site)", self.feature)

    def test_nobody_is_asked_when_every_file_stays(self):
        put(self.repo / "CONTRIBUTING.md", "- Squash commits.\n")
        self.commit()
        self.assertEqual(self.cli("questions")[1]["existing"]["ask"], [])

    def test_nothing_changes_before_the_old_file_is_committed(self):
        put(self.repo / "AGENTS.md", MIXED)
        for choice in ("AGENTS.md=migrate", "AGENTS.md=rewrite", "yes"):
            code, _, err = self.cli("set", "--file", choice)
            self.assertEqual(code, 2)
            self.assertIn("Commit it first", err)
        self.assertEqual(self.cli("set", "--file", "AGENTS.md=keep")[0], 0)
        self.commit()
        self.assertEqual(self.cli("set", "--file", "yes", "--used-by", "none")[0], 0)
        put(self.repo / "AGENTS.md", MIXED + "- One more.\n")
        code, _, err = self.cli("draft", "--feat", "FEAT-000")
        self.assertEqual(code, 2)
        self.assertIn("not committed", err)
        self.assertEqual(self.cli("set", "--file", "README.md=keep")[0], 2)

    def test_no_answer_keeps_every_file(self):
        put(self.repo / "AGENTS.md", MIXED)
        put(self.repo / "CONTRIBUTING.md", "- Squash commits.\n")
        out, files, _ = self.draft()
        self.assertEqual(out["kept"], ["AGENTS.md", "CONTRIBUTING.md"])
        self.assertNotIn("AGENTS.md", files)
        self.assertIn("Files that stay are not touched", self.feature)
        self.assertNotIn("Every rule of a migrated file", self.feature)
        found = self.cli("repo-check", "--dir", str(self.repo))[1]["findings"]
        self.assertFalse([f for f in found if f.startswith("AGENTS.md")])

    def test_a_document_that_stays_is_linked_from_the_new_rules(self):
        put(self.repo / "CONTRIBUTING.md", "- Squash commits.\n")
        put(self.repo / "docs/conventions/css.md", "- Use the grid.\n")
        put(self.repo / "docs/conventions/python.md", "- Use Ruff.\n")
        _, files, _ = self.draft()
        text = files["AGENTS.md"].read_text()
        self.assertIn("| Any code | also `CONTRIBUTING.md` |", text)
        self.assertIn("| Any code | also `docs/conventions/css.md` |", text)
        self.assertEqual(text.count("docs/conventions/python.md"), 1)

    def test_every_team_rule_of_a_migrated_file_needs_a_place(self):
        put(self.repo / "AGENTS.md", MIXED)
        self.commit()
        self.assertEqual(self.cli("set", "--file", "yes", "--used-by", "none")[0], 0)
        self.assertEqual(self.cli("questions")[1]["existing"]["ask"], [])
        _, files, _ = self.draft()
        self.assertIn("Every rule of a migrated file has a place", self.feature)
        notes = files["notes.md"]
        rows = appnotes.section(notes.read_text(), "Old rules").rows
        self.assertEqual([row[0] for row in rows], list(TEAM))
        open_ = [f for f in appnotes.findings(notes) if "has no place" in f]
        self.assertEqual(len(open_), 2)
        notes.write_text(
            notes.read_text().replace("| AGENTS.md | UNKNOWN |", "| AGENTS.md | here |")
        )
        self.draft()
        self.assertFalse([f for f in appnotes.findings(notes) if "has no place" in f])

    def test_a_rewrite_starts_new_and_carries_no_list(self):
        put(self.repo / "AGENTS.md", FROM_KIT)
        self.commit()
        self.cli("set", "--file", "AGENTS.md=rewrite", "--used-by", "none")
        _, files, _ = self.draft()
        self.assertIn("AGENTS.md", files)
        self.assertIsNone(appnotes.section(files["notes.md"].read_text(), "Old rules"))
        self.assertIn("A rewritten file comes from the facts and the code", self.feature)

    def test_a_second_run_changes_nothing(self):
        put(self.repo / "AGENTS.md", MIXED)
        self.commit()
        self.cli("set", "--file", "yes", "--used-by", "none")
        _, files, _ = self.draft()
        done = re.sub(r"UNKNOWN — .*", "Shop staff pay refunds.", files["AGENTS.md"].read_text())
        put(self.repo / "AGENTS.md", done.replace("## Limits\n\n", f"## Limits\n\n- {TEAM[0]}\n"))
        self.commit()
        self.assertEqual(self.picks(), {"AGENTS.md": "keep"})
        self.assertEqual(self.cli("questions")[1]["existing"]["ask"], [])
        out, again, _ = self.draft()
        self.assertNotIn("AGENTS.md", again)

    def test_every_app_folder_answers_for_its_own_files(self):
        tooling = {
            "layers": {"backend": {"language": "python"}, "frontend": {"language": "typescript"}},
            "existing": ["backend/CONTRIBUTING.md=keep", "AGENTS.md=migrate"],
        }
        own = foundation.sub_tooling(tooling, "backend")
        self.assertEqual(oldfiles.team_docs(own), ["CONTRIBUTING.md"])
        self.assertEqual(oldfiles.answers(foundation.sub_tooling(tooling, "frontend")), {})


if __name__ == "__main__":
    unittest.main()
