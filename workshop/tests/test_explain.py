"""sw-explain: one read-only pack per item, from what the kit already holds."""

import importlib.util
import io
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from kitlib import hashing
from tests import test_increment

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "workshop/fixtures/refund/after-spec"
_spec = importlib.util.spec_from_file_location(
    "explain_cli", ROOT / "skills/sw-explain/scripts/explain.py"
)
cli = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cli)


def spec_digest(base: Path) -> dict[str, str]:
    out = {}
    for folder in ("work", "records", "analysis", "inputs"):
        for path in sorted((base / folder).rglob("*")):
            if path.is_file() and path.name != "INDEX.md":
                out[path.relative_to(base).as_posix()] = hashing.bytes_hash(path.read_bytes())
    return out


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class FixtureTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / ".specwright"
        shutil.copytree(FIXTURE, self.root)

    def pack(self, ref):
        return cli.pack(self.root, None, ref)

    def test_a_feature_pack_holds_state_next_helps_impact_and_gaps(self):
        data = self.pack("FEAT-001")
        self.assertEqual(data["item"]["key"], "REF:FEAT-001")
        self.assertEqual(data["state"]["station"], "review")
        self.assertEqual(data["state"]["questions"], {"Q-001": "open"})
        self.assertEqual(data["next"][0]["skill"], "sw-craft")
        self.assertIn("Q-001", data["next"][0]["what"])
        self.assertIn("objective", data["helps"])
        self.assertEqual(data["impact"]["criteria"], ["REF:AC-001-1", "REF:AC-001-2"])
        self.assertIn("X02", [g["code"] for g in data["gaps"]])

    def test_it_writes_no_spec_file(self):
        before = spec_digest(self.root)
        for ref in ("FEAT-001", "Q-001", "general", "AC-001-2"):
            self.pack(ref)
        run("search", "refund", "--cwd", str(self.root))
        self.assertEqual(spec_digest(self.root), before)

    def test_a_criterion_or_a_question_explains_its_feature(self):
        self.assertEqual(self.pack("AC-001-2")["features"], ["FEAT-001"])
        question = self.pack("Q-001")
        self.assertEqual(question["features"], ["FEAT-001"])
        self.assertIn("REF:FEAT-001", question["impact"]["features"])

    def test_a_group_lists_its_features_without_one_state(self):
        data = self.pack("general")
        self.assertEqual(data["features"], ["FEAT-001", "FEAT-002"])
        self.assertNotIn("state", data)
        self.assertEqual([r["feature"] for r in data["feature_states"]], ["FEAT-001", "FEAT-002"])

    def test_an_unknown_name_offers_body_text_hits_and_never_picks(self):
        code, _, err = run("pack", "duplicate refund", "--cwd", str(self.root))
        self.assertEqual(code, 3)
        self.assertIn("candidate:", err)
        code, _, err = run("pack", "FEAT-099", "--cwd", str(self.root))
        self.assertEqual(code, 3)

    def test_search_needs_every_word(self):
        hits = cli.search(self.root, ["refund", "window"])
        self.assertTrue(hits)
        self.assertEqual(cli.search(self.root, ["refund", "zebra-word"]), [])
        with self.assertRaises(ValueError):
            cli.search(self.root, [" "])

    def test_no_workspace_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as empty:
            code, _, err = run("pack", "FEAT-001", "--cwd", empty)
        self.assertEqual(code, 2)
        self.assertIn("/sw-start", err)


class AcceptedTests(test_increment.Base):
    """FEAT-001 accepted, tasks written, a plan saved."""

    def test_an_untouched_accepted_feature_changes_in_place(self):
        data = cli.pack(self.root, None, "FEAT-001")
        change = [s for s in data["next"] if s["command"].startswith("record.py change")]
        self.assertEqual(len(change), 1)
        self.assertIn("in place", change[0]["what"])
        self.assertTrue(data["state"]["tasks"])

    def test_a_started_task_makes_a_change_nested(self):
        self.forge("plan", "--feat", "FEAT-001")
        self.forge("status", "TASK-001-1", "in-progress")
        data = cli.pack(self.root, None, "TASK-001-1")
        self.assertEqual(data["features"], ["FEAT-001"])
        change = [s for s in data["next"] if s["command"].startswith("record.py change")]
        self.assertIn("nested change request", change[0]["what"])
        self.assertIn("TASK-001-1", change[0]["what"])


if __name__ == "__main__":
    unittest.main()
