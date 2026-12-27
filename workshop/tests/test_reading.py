"""What a skill reads first: whole in fusion, without the parts of others in agents."""

import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

from kitlib import reading, workspace

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "reading_agents", ROOT / "skills/_shared/scripts/agents.py"
)
agents = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(agents)


class ReadingTests(unittest.TestCase):
    def test_every_passage_left_out_is_still_in_its_file_once(self):
        kernel = {start for starts in reading.OTHER_SKILLS.values() for start in starts}
        named = {**reading.FUSION_ONLY, "kernel.md": (*reading.FUSION_ONLY["kernel.md"], *kernel)}
        for name, starts in named.items():
            lines = (reading.REFERENCES / name).read_text().splitlines()
            for start in starts:
                self.assertEqual(sum(line.startswith(start) for line in lines), 1, (name, start))

    def test_a_passage_goes_whole_and_its_neighbours_stay(self):
        text = "## A\n- one\n  more\n- two\n\n| x |\n| y |\n## B\nb\n\n- c\n## C\nend\n"
        self.assertEqual(
            reading.without(text, ("- one", "| x |", "## B")), "## A\n- two\n\n| y |\n## C\nend\n"
        )

    def test_agents_reads_its_own_part_and_every_gate(self):
        for skill, names in reading.FILES.items():
            text = reading.rules(skill, "agents")
            whole = "".join((reading.REFERENCES / name).read_text() for name in names)
            self.assertLess(len(text), len(whole))
            self.assertNotIn("follow `Next:` down", text)
            for kept in ("## Gates", "graph.py board", "Approval is recorded only by"):
                self.assertIn(kept, text, skill)
        self.assertIn("| Build session |", reading.rules("sw-forge", "agents"))
        self.assertNotIn("| Build session |", reading.rules("sw-craft", "agents"))

    def test_the_command_follows_the_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve() / ".specwright"
            workspace.init(root, "flat", "REF", "Refunds")
            said = {}
            for name in ("fusion", "agents"):
                workspace.set_governance(root, "REF", "audience", name)
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    code = agents.main(["rules", "--skill", "sw-start", "--cwd", str(root)])
                self.assertEqual(code, 0)
                said[name] = out.getvalue()
        self.assertEqual(
            said["fusion"], "read _shared/references/kernel.md, _shared/references/station.md\n"
        )
        self.assertIn("# Kernel", said["agents"])


if __name__ == "__main__":
    unittest.main()
