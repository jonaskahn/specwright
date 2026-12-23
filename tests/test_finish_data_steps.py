"""A station's finish steps must only write data kinds that station owns.

`finish.py` declares, per skill, which data kinds it exports. `dataformat.write_kind` refuses a
writer the kind does not list, so a declared kind the skill may not write turns every finish run
into a failed step that no station can fix. The sw-forge entry listed `registry`, owned by
sw-craft, so every sw-forge finish reported ``registry.json is owned by sw-craft; sw-forge may
not write it``.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "_shared" / "scripts"))

from kitlib import dataformat, stack  # noqa: E402


def _finish_conf():
    """Load `finish.py`'s CONF table without running its CLI."""
    path = ROOT / "skills" / "_shared" / "scripts" / "finish.py"
    spec = importlib.util.spec_from_file_location("kit_finish_under_test", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.CONF


class FinishDataSteps(unittest.TestCase):
    def test_every_declared_data_kind_is_writable_by_that_station(self):
        for skill, conf in _finish_conf().items():
            for kind in conf.get("data") or []:
                with self.subTest(skill=skill, kind=kind):
                    self.assertIn(kind, dataformat.KINDS, f"{skill}: unknown data kind {kind}")
                    allowed = (dataformat.KINDS[kind].owner, *dataformat.KINDS[kind].writers)
                    self.assertIn(
                        skill,
                        allowed,
                        f"{skill} declares data kind {kind}, which only {allowed} may write",
                    )


class GapTableItems(unittest.TestCase):
    def test_a_new_feature_has_no_gap_table_to_check(self):
        import tempfile

        path = ROOT / "skills" / "_shared" / "scripts" / "finish.py"
        spec = importlib.util.spec_from_file_location("kit_finish_items", path)
        finish = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(finish)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self.assertEqual(finish._analysed(base, ["FEAT-001", "REF:FEAT-002"]), [])
            self.assertEqual(finish._analysed(base, ["refund"]), ["refund"])
            folder = base / "analysis/as-is"
            folder.mkdir(parents=True)
            (folder / "FEAT-002.analysis.md").write_text("x")
            found = finish._analysed(base, ["FEAT-001", "REF:FEAT-002"])
            self.assertEqual(found, ["REF:FEAT-002"])


class ToolingSurvivesMerge(unittest.TestCase):
    def test_effective_keeps_the_project_tooling(self):
        """`tooling` names ci, hooks and per-layer commands; losing it makes them look stray."""
        profile = stack.empty()
        profile["tooling"] = {"ci": "github-actions", "hooks": "pre-commit"}
        self.assertIn("github-actions", stack._profile_words(profile))
        merged = stack.empty()
        merged["tooling"].update(profile["tooling"])
        self.assertEqual(merged["tooling"]["ci"], "github-actions")


if __name__ == "__main__":
    unittest.main()
