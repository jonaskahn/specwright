import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from kitlib import writelog

NOW = datetime(2026, 11, 10, 3, 11, 58, tzinfo=timezone.utc)


class WriteLogTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / ".metadata" / "write-log.md"

    def test_intent_and_result_lines(self):
        writelog.intent(
            self.path, "7f3a", 1, "sw-ship", "create", "REF:FEAT-001", "jira:PROJ", now=NOW
        )
        writelog.result(self.path, "7f3a", 1, "ok", "PROJ-14", now=NOW)
        lines = self.path.read_text().splitlines()
        expected = (
            "2026-11-10T03:11:58Z | INTENT | run=7f3a | op=1 | sw-ship | create"
            " | REF:FEAT-001 | jira:PROJ"
        )
        self.assertEqual(lines[0], expected)
        self.assertEqual(lines[1], "2026-11-10T03:11:58Z | RESULT | run=7f3a | op=1 | ok | PROJ-14")

    def test_unfinished_reports_intents_without_result(self):
        writelog.intent(self.path, "a", 1, "sw-ship", "create", "X")
        writelog.result(self.path, "a", 1, "ok")
        writelog.intent(self.path, "a", 2, "sw-ship", "edit", "Y")
        pending = writelog.unfinished(self.path)
        self.assertEqual([(e.run, e.op) for e in pending], [("a", 2)])

    def test_log_is_append_only_across_calls(self):
        writelog.intent(self.path, "a", 1, "s", "x", "t")
        before = self.path.read_text()
        writelog.intent(self.path, "a", 2, "s", "x", "t")
        self.assertTrue(self.path.read_text().startswith(before))

    def test_separators_in_values_cannot_forge_lines(self):
        writelog.intent(self.path, "a", 1, "s", "x", "t | RESULT\nforged")
        self.assertEqual(len(self.path.read_text().splitlines()), 1)
        self.assertEqual(len(writelog.read(self.path)), 1)

    def test_missing_file_reads_as_empty(self):
        self.assertEqual(writelog.read(self.path), [])

    def test_headers_and_prose_are_skipped(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("# Write log\n\nnotes\n")
        self.assertEqual(writelog.read(self.path), [])

    def test_run_ids_are_short_hex(self):
        self.assertRegex(writelog.new_run_id(), r"^[0-9a-f]{4}$")


class OperationTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.base = Path(self.dir.name)
        (self.base / ".metadata").mkdir()
        (self.base / "records/questions").mkdir(parents=True)
        self.log = self.base / ".metadata/write-log.md"

    def test_an_operation_logs_intent_then_ok_with_file_hashes(self):
        note = self.base / "records/questions/Q-001.md"
        with writelog.operation(self.log, "sw-craft", "q-new", "REF:Q-001") as op:
            note.write_text("question\n")
            op.wrote(note)
        entries = writelog.read(self.log)
        self.assertEqual([e.kind for e in entries], ["INTENT", "RESULT"])
        self.assertEqual(entries[0].fields[:3], ["sw-craft", "q-new", "REF:Q-001"])
        self.assertEqual(entries[1].fields[0], "ok")
        self.assertEqual(
            entries[1].fields[1], f"file=records/questions/Q-001.md@{writelog.file_hash(note)}"
        )
        self.assertEqual(writelog.unfinished(self.log), [])

    def test_a_failure_is_logged_as_an_error_and_reraised(self):
        with (
            self.assertRaises(RuntimeError),
            writelog.operation(self.log, "sw-craft", "q-new", "X"),
        ):
            raise RuntimeError("disk full")
        entries = writelog.read(self.log)
        self.assertEqual(entries[-1].fields[:2], ["error", "RuntimeError"])
        self.assertEqual(writelog.unfinished(self.log), [])

    def test_only_remote_uncertainty_needs_recovery(self):
        with (
            self.assertRaises(RuntimeError),
            writelog.operation(self.log, "sw-craft", "q-new", "X"),
        ):
            raise RuntimeError("local failure")
        self.assertEqual(writelog.uncertain(self.log), [])
        writelog.intent(self.log, "ab12", 1, "sw-ship", "create", "REF:FEAT-001")
        self.assertEqual(len(writelog.uncertain(self.log)), 1)
        writelog.result(self.log, "ab12", 1, "error", "timeout")
        self.assertEqual(len(writelog.uncertain(self.log)), 1)

    def test_drift_names_files_edited_after_their_last_logged_write(self):
        note = self.base / "records/questions/Q-001.md"
        other = self.base / "records/questions/Q-002.md"
        other.write_text("never logged\n")
        with writelog.operation(self.log, "sw-craft", "q-new", "REF:Q-001") as op:
            note.write_text("v1\n")
            op.wrote(note)
        self.assertEqual(writelog.drift(self.log), [])
        note.write_text("edited by hand\n")
        other.write_text("also edited\n")
        self.assertEqual(
            writelog.drift(self.log), ["records/questions/Q-001.md changed outside a logged write"]
        )
        with writelog.operation(self.log, "sw-craft", "q-answer", "REF:Q-001") as op:
            op.wrote(note)
        self.assertEqual(writelog.drift(self.log), [])
        note.unlink()
        self.assertEqual(
            writelog.drift(self.log),
            ["records/questions/Q-001.md is gone since its last logged write"],
        )

    def test_shared_state_and_worker_files_are_not_judged(self):
        (self.base / "analysis/candidates").mkdir(parents=True)
        files = [
            self.base / ".metadata/id-registry.md",
            self.base / "analysis/candidates/CAND-001--x.md",
        ]
        with writelog.operation(self.log, "sw-craft", "x", "X") as op:
            for f in files:
                f.write_text("one\n")
                op.wrote(f)
        for f in files:
            f.write_text("two\n")
        self.assertEqual(writelog.drift(self.log), [])

    def test_line_ending_conversion_is_not_drift(self):
        note = self.base / "records/questions/Q-001.md"
        with writelog.operation(self.log, "sw-craft", "q-new", "X") as op:
            note.write_bytes(b"a\nb\n")
            op.wrote(note)
        note.write_bytes(b"a\r\nb\r\n")
        self.assertEqual(writelog.drift(self.log), [])

    def test_writes_lists_each_file_with_who_wrote_it_in_order(self):
        note = self.base / "records/questions/Q-001.md"
        with writelog.operation(self.log, "sw-craft", "q-new", "X", now=NOW) as op:
            note.write_text("v1\n")
            op.wrote(note)
        first = writelog.file_hash(note)
        with writelog.operation(self.log, "sw-forge", "status", "Y", now=NOW) as op:
            note.write_text("v2\n")
            op.wrote(note)
        found = writelog.writes(self.log)
        self.assertEqual(list(found), ["records/questions/Q-001.md"])
        history = found["records/questions/Q-001.md"]
        self.assertEqual([w.skill for w in history], ["sw-craft", "sw-forge"])
        self.assertEqual(history[0].digest, first)
        self.assertEqual(history[1].digest, writelog.file_hash(note))
        self.assertEqual(history[0].stamp, "2026-11-10T03:11:58Z")

    def test_a_failed_or_unfinished_operation_wrote_nothing(self):
        note = self.base / "records/questions/Q-001.md"
        with (
            self.assertRaises(RuntimeError),
            writelog.operation(self.log, "sw-craft", "q-new", "X") as op,
        ):
            note.write_text("half\n")
            op.wrote(note)
            raise RuntimeError("disk full")
        writelog.intent(self.log, "ab12", 1, "sw-craft", "q-new", "Y")
        self.assertEqual(writelog.writes(self.log), {})

    def test_a_file_moved_away_on_purpose_ends_with_an_empty_write(self):
        note = self.base / "records/questions/Q-001.md"
        with writelog.operation(self.log, "sw-craft", "q-new", "X") as op:
            note.write_text("v1\n")
            op.wrote(note)
        with writelog.operation(self.log, "sw-start", "layout", "Y") as op:
            note.unlink()
            op.moved_away("records/questions/Q-001.md")
        history = writelog.writes(self.log)["records/questions/Q-001.md"]
        self.assertEqual([(w.skill, w.digest) for w in history][1], ("sw-start", ""))

    def test_a_run_id_that_repeats_closes_the_latest_open_intent(self):
        writelog.intent(self.log, "ab12", 1, "sw-craft", "x", "A")
        writelog.result(self.log, "ab12", 1, "ok", "file=a.md@111111111111")
        writelog.intent(self.log, "ab12", 1, "sw-forge", "x", "B")
        writelog.result(self.log, "ab12", 1, "ok", "file=b.md@222222222222")
        found = writelog.writes(self.log)
        self.assertEqual(found["a.md"][0].skill, "sw-craft")
        self.assertEqual(found["b.md"][0].skill, "sw-forge")


if __name__ == "__main__":
    unittest.main()
