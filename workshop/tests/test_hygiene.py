import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "hygiene", Path(__file__).resolve().parent.parent / "tools" / "hygiene.py"
)
hygiene = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(hygiene)


class HygieneTests(unittest.TestCase):
    # Offending samples are assembled at runtime so this file passes the check it tests.
    LABELS = ["done in " + "phase " + "2", "ta" + "sk-14", "see m" + "-001", "wa" + "ve 3 agents"]
    BRIEF = "see specwright-kit" + "-v1.2.md"

    def problems(self, text, patterns=None):
        return hygiene.scan(text, patterns or hygiene.CONTENT_PATTERNS, "x")

    def test_flags_work_tracking_labels(self):
        for bad in [*self.LABELS, "p" + "-12 done"]:
            self.assertTrue(self.problems(bad), bad)

    def test_allows_product_identifiers(self):
        for good in ("L-024 fires", "FEAT-001 and AC-001-2", "BR-001", "a step-by-step guide"):
            self.assertFalse(self.problems(good), good)

    def test_flags_the_brief_file_name(self):
        self.assertTrue(self.problems(self.BRIEF))

    def test_staged_files_returns_empty_when_git_is_missing(self):
        original = hygiene.subprocess.run

        def boom(*args, **kwargs):
            raise FileNotFoundError("git")

        hygiene.subprocess.run = boom
        try:
            self.assertEqual(hygiene.staged_files(), [])
        finally:
            hygiene.subprocess.run = original

    def _with_run(self, fake):
        original = hygiene.subprocess.run
        hygiene.subprocess.run = fake
        try:
            return hygiene.tracked_files()
        finally:
            hygiene.subprocess.run = original

    def test_tracked_files_lists_git_output(self):
        def fake(*args, **kwargs):
            return hygiene.subprocess.CompletedProcess(args, 0, stdout="a.md\0b/c.py\0")

        self.assertEqual(self._with_run(fake), ["a.md", "b/c.py"])

    def test_tracked_files_fails_when_git_fails_or_lists_nothing(self):
        def missing(*args, **kwargs):
            raise FileNotFoundError("git")

        def broken(*args, **kwargs):
            raise hygiene.subprocess.CalledProcessError(128, args)

        def empty(*args, **kwargs):
            return hygiene.subprocess.CompletedProcess(args, 0, stdout="")

        for fake in (missing, broken, empty):
            with self.assertRaises(RuntimeError):
                self._with_run(fake)

    def test_all_flag_exits_nonzero_when_git_fails(self):
        original = hygiene.tracked_files

        def boom():
            raise RuntimeError("nope")

        hygiene.tracked_files = boom
        try:
            self.assertEqual(hygiene.main(["files", "--all"]), 2)
        finally:
            hygiene.tracked_files = original

    def test_commit_messages_reject_trailers(self):
        msg = "Add parser\n\nCo-authored-by: someone <a@b.c>\n"
        self.assertTrue(self.problems(msg, hygiene.MESSAGE_PATTERNS))
        self.assertTrue(self.problems("Generated with a tool", hygiene.MESSAGE_PATTERNS))
        self.assertFalse(self.problems("Add parser for front matter", hygiene.MESSAGE_PATTERNS))


if __name__ == "__main__":
    unittest.main()
