"""One rule, one owner: words and numbers that one reference owns stay there."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"


def canonical_docs() -> list[Path]:
    """The shared references and each skill's own SKILL.md and references, never the copies."""
    files = list((SKILLS / "_shared/references").rglob("*.md"))
    for skill in sorted(SKILLS.glob("sw-*")):
        files.append(skill / "SKILL.md")
        files += (skill / "references").rglob("*.md")
    return [f for f in files if f.is_file()]


class SettledAndReturned(unittest.TestCase):
    """`Settled` is a feature's build state; a finished batch item has `returned` (kernel.md)."""

    BATCH = ("parallel-writers.md", "parallel-spec.md", "data-format.md")
    BUILD = re.compile(r"\b(done|plan|plans|build|builds|built|milestone|blocked|task|tasks)\b")

    def test_batch_references_never_say_settled(self):
        for path in canonical_docs():
            if path.name in self.BATCH:
                self.assertNotRegex(path.read_text(), r"(?i)\bsettled\b", path)

    def test_settled_sits_next_to_build_words(self):
        for path in canonical_docs():
            lines = path.read_text().splitlines()
            for n, line in enumerate(lines):
                if not re.search(r"(?i)\bsettled\b", line) or "settled evidence" in line:
                    continue
                near = " ".join(lines[max(0, n - 1) : n + 2])
                self.assertRegex(near, self.BUILD, f"{path.relative_to(ROOT)}:{n + 1}")


class QuestionLimits(unittest.TestCase):
    """Question limits live in stop-and-ask.md alone; other files point there."""

    LIMIT = re.compile(
        r"(?i)\b(?:at most (?:five|two)|one or two|four or five)\b(?: questions?)?"
        r"(?: (?:at once|at a time|per (?:turn|message)|in one message|at routing))"
        r"|\bask\w*\b[^.]{0,20}\b(?:at most (?:five|two)|one or two)\b"
        r"|\b(?:one or two|at most (?:five|two)) questions\b|\bbatches of five\b"
    )

    def test_only_stop_and_ask_states_the_numbers(self):
        for path in canonical_docs():
            if path.name == "stop-and-ask.md":
                continue
            text = " ".join(path.read_text().split())
            self.assertNotRegex(text, self.LIMIT, path.relative_to(ROOT))


if __name__ == "__main__":
    unittest.main()
