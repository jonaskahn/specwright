"""The console data follows every write: scripts, hand edits while the console is open, runs."""

import http.client
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

from kitlib import dataformat, live, paths, view_server

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "skills"
FEATURE = "work/general/FEAT-001/FEAT-001.feature.md"


def stale(root):
    return [f["message"] for f in dataformat.check(root) if f["status"] in ("stale", "missing")]


class FreshTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.root = self.tmp / ".specwright"
        shutil.copytree(ROOT / "workshop/fixtures/refund/after-spec", self.root)

    def edit_feature(self):
        path = self.root / FEATURE
        path.write_text(path.read_text() + "\nEdited by hand.\n")

    def script(self, path, *args):
        return subprocess.run(
            [sys.executable, str(SKILLS / path), *args, "--cwd", str(self.root)],
            capture_output=True,
            text=True,
            timeout=120,
        )

    def test_a_script_that_writes_leaves_the_shown_data_fresh(self):
        self.assertEqual(live.sync(self.root, create=True), [])
        self.assertEqual(stale(self.root), [])
        proc = self.script(
            "sw-craft/_shared/scripts/record.py",
            "q",
            "new",
            "--title",
            "Which refund window applies",
            "--affects",
            "FEAT-001",
            "--owner",
            "PO",
            "--status",
            "open",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(stale(self.root), [], "every kind follows, not only records.json")
        records = json.loads((dataformat.data_dir(self.root, None) / "records.json").read_text())
        self.assertIn("Which refund window applies", json.dumps(records))

    def test_a_hand_edit_is_caught_by_the_next_script_or_sync(self):
        live.sync(self.root, create=True)
        self.edit_feature()
        self.assertTrue(stale(self.root))
        self.assertEqual(live.stale(self.root), ["REF"])
        proc = subprocess.run(
            [sys.executable, str(SKILLS / "sw-craft/scripts/spec_hash.py"), "FEAT-001"]
            + ["--scope-root", str(self.root), "--stamp"],
            capture_output=True,
            text=True,
        )
        self.assertFalse(stale(self.root), proc.stderr)
        self.assertEqual(live.stale(self.root), [])

    def test_a_legacy_trace_header_does_not_leave_features_and_trace_stale(self):
        self.assertEqual(live.sync(self.root, create=True), [])
        report = self.root / paths.RTM
        legacy = (
            "# Trace\n\n"
            "| Spec ID | BO [sw-craft] | BR/NFR [sw-craft] | Story draft [sw-craft] |\n"
            "|---|---|---|---|\n"
            f"| REF:FEAT-001 | BO-001 | — | {FEATURE} |\n"
        )
        report.write_text(legacy)
        self.edit_feature()
        self.assertEqual(live.sync(self.root), [])
        self.assertEqual(stale(self.root), [])
        self.assertEqual(live.stale(self.root), [])
        data = dataformat.read(dataformat.data_dir(self.root, None), "rtm")
        self.assertEqual(data["rows"][0]["featureDraft"], FEATURE)
        self.assertEqual(report.read_text(), legacy, "refresh must not rewrite trace evidence")

    def test_a_project_never_shown_costs_nothing(self):
        self.edit_feature()
        live.after_script(["--cwd", str(self.root)])
        self.assertFalse((dataformat.data_dir(self.root, None) / "index.json").exists())

    def test_a_newer_lint_report_makes_the_data_stale(self):
        live.sync(self.root, create=True)
        report = self.root / paths.LINT_REPORT
        report.write_text("# Lint report\n\n0 blocking error(s).\n")
        index = dataformat.data_dir(self.root, None) / "index.json"
        stamp = index.stat().st_mtime_ns + 1_000_000
        os.utime(report, ns=(stamp, stamp))
        self.assertEqual(live.stale(self.root), ["REF"])

    def test_an_open_run_waits_for_batch(self):
        live.sync(self.root, create=True)
        run = live.progress_dir(self.root) / live.RUN_FILE
        live.write_json(run, {"round": "features"})
        self.edit_feature()
        keeper = live.Keeper(self.root, gap=0)
        keeper.tick()
        live.after_script(["--cwd", str(self.root)])
        self.assertTrue(stale(self.root), "unchecked work of a run never shows as data")
        run.unlink()
        keeper.tick()
        self.assertEqual(stale(self.root), [])

    def test_the_keeper_ticks_at_most_once_per_gap(self):
        keeper = live.Keeper(self.root, gap=60)
        self.assertTrue(keeper.tick())
        self.assertEqual(stale(self.root), [], "the first tick builds data never exported")
        self.edit_feature()
        self.assertFalse(keeper.tick())
        keeper.last = 0.0
        self.assertTrue(keeper.tick())
        self.assertEqual(stale(self.root), [])

    def test_the_hook_keeps_the_exit_code_and_only_warns(self):
        wrapped = live.fresh_after(lambda argv=None: 3)
        err = io.StringIO()
        with (
            mock.patch.object(live, "sync", side_effect=RuntimeError("boom")),
            redirect_stderr(err),
        ):
            self.assertEqual(wrapped(["--cwd", str(self.root)]), 3)
        self.assertIn("warning: data not refreshed: boom", err.getvalue())

    def test_the_hook_reads_where_the_script_was_pointed(self):
        self.assertEqual(live._start(["x", "--cwd", "/a"]), Path("/a"))
        self.assertEqual(live._start(["--scope-root=/b"]), Path("/b"))
        self.assertEqual(live._start(["--root", "/c", "y"]), Path("/c"))
        feature_doc = self.root / FEATURE
        self.assertEqual(live._start(["accept", "--draft", str(feature_doc)]), feature_doc.parent)
        self.assertEqual(live._start(["--manifest=" + str(self.root / "project.yaml")]), self.root)
        self.assertEqual(live._start(["no/such/path"]), Path.cwd())
        self.assertEqual(live._start([]), Path.cwd())


class ServedTests(unittest.TestCase):
    """While the console is open, a hand edit shows without anyone running anything."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        tmp = Path(temp.name)
        self.root = tmp / ".specwright"
        shutil.copytree(ROOT / "workshop/fixtures/refund/after-spec", self.root)
        (tmp / "dist").mkdir()
        self.server = view_server.make_server(
            tmp / "dist", dataformat.data_dir(self.root, None), 47600, root=self.root
        )
        self.server.RequestHandlerClass.keeper.gap = 0
        self.port = self.server.server_address[1]
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def live(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        conn.request("GET", "/live", headers={"Host": f"127.0.0.1:{self.port}"})
        body = json.loads(conn.getresponse().read())
        conn.close()
        return body

    def test_a_poll_builds_then_follows_hand_edits(self):
        first = self.live()
        self.assertEqual(stale(self.root), [], "no export needed before the first look")
        path = self.root / FEATURE
        path.write_text(path.read_text() + "\nEdited by hand.\n")
        second = self.live()
        self.assertNotEqual(second["stamp"], first["stamp"], "the page reloads")
        self.assertEqual(stale(self.root), [])
        self.assertEqual(self.live()["stamp"], second["stamp"], "nothing changed, no reload")


if __name__ == "__main__":
    unittest.main()
