"""Who works (kitlib/identity.py) and the history beside every spec file (kitlib/history.py)."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kitlib import chain, data_export, dataformat, history, identity, live, progress, workspace
from tests import test_forge_scope as _forge
from tests.support import put
from tests.test_workflow import WorkflowTestCase

HAS_GIT = shutil.which("git") is not None
PINNED = ("SPECWRIGHT_USER", "SPECWRIGHT_USER_NAME")


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


class IdentityTests(unittest.TestCase):
    """Resolution order, saving, and the two shapes a sign-off can have."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        saved = {k: os.environ.get(k) for k in (*PINNED, "SPECWRIGHT_HOME", "HOME")}
        self.addCleanup(self._restore, saved)
        for key in PINNED:
            os.environ.pop(key, None)
        os.environ["SPECWRIGHT_HOME"] = str(self.tmp / "home")
        # A fake HOME with no global git config, so the machine's own identity never leaks in.
        os.environ["HOME"] = str(self.tmp / "user")
        (self.tmp / "user").mkdir()
        identity.current.cache_clear()
        self.addCleanup(identity.current.cache_clear)

    @staticmethod
    def _restore(saved):
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def test_the_environment_wins_and_counts_as_confirmed(self):
        os.environ["SPECWRIGHT_USER"] = "CI Bot"
        os.environ["SPECWRIGHT_USER_NAME"] = "Build bot"
        person = identity.current()
        self.assertEqual(
            (person.username, person.name, person.source), ("ci-bot", "Build bot", "env")
        )
        self.assertTrue(person.confirmed)

    def test_nothing_set_is_unconfirmed_and_a_saved_file_confirms(self):
        with mock.patch.object(identity, "_os_user", return_value="tuyen"):
            person = identity.current(self.tmp)
        self.assertEqual(person.source, "os")
        self.assertFalse(person.confirmed)
        saved = identity.save("Tuyen", "Tuyen  Nguyen\n")
        self.assertEqual((saved["username"], saved["name"]), ("tuyen", "Tuyen Nguyen"))
        self.assertNotIn("email", json.loads(identity.path().read_text()))
        person = identity.current(self.tmp)
        self.assertEqual(
            (person.username, person.source, person.confirmed), ("tuyen", "file", True)
        )
        with self.assertRaises(identity.IdentityError):
            identity.save("  ")

    @unittest.skipUnless(HAS_GIT, "git is not installed")
    def test_global_git_is_a_suggestion_and_a_different_repo_identity_wins(self):
        git(self.tmp, "config", "--global", "user.name", "Tuyen Nguyen")
        git(self.tmp, "config", "--global", "user.email", "tuyen.nguyen@work.example")
        repo = self.tmp / "repo"
        repo.mkdir()
        git(repo, "init", "-q")
        person = identity.current(repo)
        self.assertEqual(
            (person.username, person.source, person.confirmed), ("tuyen.nguyen", "git", False)
        )
        identity.save("tuyen.nguyen", "Tuyen Nguyen")
        self.assertEqual(identity.current(repo).source, "file")
        git(repo, "config", "user.email", "jonas@private.example")
        identity.current.cache_clear()
        person = identity.current(repo)
        self.assertEqual((person.username, person.source), ("jonas", "git-local"))
        self.assertTrue(person.confirmed)
        self.assertIn("this repository", person.note)
        # The same person spelled the same way in the repository is no override.
        git(repo, "config", "user.email", "tuyen.nguyen@other.example")
        identity.current.cache_clear()
        self.assertEqual(identity.current(repo).source, "file")

    def test_a_signoff_keeps_person_agent_and_mode_and_old_values_still_read(self):
        os.environ["SPECWRIGHT_USER"] = "tuyen"
        with mock.patch.dict(os.environ, {"SPECWRIGHT_AGENT": "codex"}):
            signed = identity.stamp("human")
        self.assertEqual(
            {k: signed[k] for k in ("user", "via", "mode")},
            {"user": "tuyen", "via": "codex", "mode": "human"},
        )
        self.assertEqual(identity.mode_of(signed), "human")
        self.assertEqual(identity.mode_of("both"), "both")
        self.assertEqual(identity.parse("agent"), {"mode": "agent"})
        self.assertIn("via codex", identity.words(signed))
        with mock.patch.dict(os.environ, {"SPECWRIGHT_ACTOR": "you"}):
            self.assertEqual(identity.via(), "console")
        with self.assertRaises(identity.IdentityError):
            identity.stamp("someone")

    def test_a_signoff_needs_a_confirmed_person_only_when_signoff_is_required(self):
        with mock.patch.object(identity, "_os_user", return_value="tuyen"):
            identity.require_confirmed("optional", "accepting FEAT-001", self.tmp)
            with self.assertRaisesRegex(identity.IdentityError, "identity.py set"):
                identity.require_confirmed("required", "accepting FEAT-001", self.tmp)


@live.fresh_after
def _writer(argv=None):
    """A stand-in kit script: writes what it is told (`path=text` pairs), nothing else."""
    for pair in argv[2:]:  # after --cwd <root>; a bare word is the item it is pointed at
        if "=" in pair:
            path, _, text = pair.partition("=")
            put(Path(path), text)
    return 0


class HistoryTests(WorkflowTestCase):
    """Lines beside each file: by script, noticed outside the kit, moved, and read for data."""

    signoff = "optional"

    def run_script(self, *pairs: str) -> int:
        return _writer(["--cwd", str(self.root), *pairs])

    def lines(self, path: Path) -> list[dict]:
        return history.read(history.sidecar(path))

    def test_a_script_logs_what_it_changed_and_who_did_it(self):
        feature_doc = self.root / "work/general/FEAT-002/FEAT-002.feature.md"
        with mock.patch.dict(os.environ, {"SPECWRIGHT_AGENT": "claude-code"}):
            self.run_script(f"{feature_doc}=---\nid: FEAT-002\n---\nv1\n", "FEAT-002")
        (line,) = self.lines(feature_doc)
        self.assertEqual(
            {k: line[k] for k in ("action", "user", "name", "via", "script", "target")},
            {
                "action": "created",
                "user": "tester",
                "name": "Test Person",
                "via": "claude-code",
                "script": "test_identity_history",
                "target": "REF:FEAT-002",
            },
        )
        self.assertEqual(line["after"], history.digest(feature_doc))
        self.assertIn(history.RULE, (self.root / ".gitattributes").read_text())

    def test_an_edit_between_scripts_is_noticed_by_the_next_writing_script_only(self):
        feature_doc = self.root / "work/general/FEAT-002/FEAT-002.feature.md"
        other = self.root / "records/questions/Q-001.md"
        self.run_script(f"{feature_doc}=---\nid: FEAT-002\n---\nv1\n")
        feature_doc.write_text("---\nid: FEAT-002\n---\nv2 by hand\n")
        self.run_script()  # changes nothing: reads only, so it writes no line at all
        self.assertEqual([e["action"] for e in self.lines(feature_doc)], ["created"])
        self.run_script(f"{other}=---\nid: Q-001\ntype: q\n---\nWhy?\n")
        edited = self.lines(feature_doc)[-1]
        self.assertEqual((edited["action"], edited["detected"]), ("edited", True))
        self.assertEqual(edited["after"], history.digest(feature_doc))
        self.assertEqual(self.lines(other)[0]["action"], "created")

    def test_a_file_made_by_hand_before_any_log_is_noticed_as_created(self):
        # Without git, a file younger than the workspace's history counts as new.
        put(self.root / history.MARKER, json.dumps({"since": "2000-01-01T00:00:00Z"}))
        tasks = put(
            self.root / "work/general/FEAT-001/FEAT-001.tasks.md", "---\nfeat: FEAT-001\n---\n"
        )
        with mock.patch.object(history, "_git_known", return_value=None):
            self.run_script(f"{self.root / 'records/questions/Q-002.md'}=---\nid: Q-002\n---\nx\n")
        (line,) = self.lines(tasks)
        self.assertEqual((line["action"], line["detected"]), ("created", True))

    def test_a_file_git_already_knows_waits_for_backfill(self):
        old = self.draft
        with mock.patch.object(history, "_git_known", return_value={old.resolve()}):
            self.run_script(f"{self.root / 'records/questions/Q-002.md'}=---\nid: Q-002\n---\nx\n")
        self.assertEqual(self.lines(old), [])

    def test_a_moved_feature_keeps_its_log_and_says_where_it_came_from(self):
        feature_doc = self.root / "work/general/FEAT-002/FEAT-002.feature.md"
        self.run_script(f"{feature_doc}=---\nid: FEAT-002\n---\nv1\n")
        before = history.snapshot(self.root)
        target = self.root / "work/refunds/FEAT-002"
        target.parent.mkdir(parents=True)
        shutil.move(str(feature_doc.parent), str(target))
        moved = target / feature_doc.name
        history.settle(self.root, before, "record regroup", "moved to another group", [])
        actions = [(e["action"], e.get("from")) for e in self.lines(moved)]
        self.assertEqual(
            actions, [("created", None), ("moved", "work/general/FEAT-002/FEAT-002.feature.md")]
        )
        self.assertFalse(feature_doc.parent.exists())

    def test_record_ids_drop_their_slug_and_rows_validate_as_data(self):
        dec = self.root / "records/decisions/DEC-004--refund-window.md"
        self.run_script(f"{dec}=---\nid: DEC-004\ntype: dec\n---\nCards only.\n")
        self.assertEqual(history.describe(dec, self.root), ("decision", "DEC-004", None))
        plan = self.root / "work/general/FEAT-001/plans/FEAT-001.plan.md"
        self.assertEqual(
            history.describe(plan, self.root), ("plan", "FEAT-001/FEAT-001.plan.md", "FEAT-001")
        )
        self.assertIsNone(
            history.describe(self.root / "work/general/FEAT-001/FEAT-001.card.md", self.root)
        )
        doc = data_export.export_activity(self.root, ["REF"])
        self.assertIn("REF:DEC-004", {r["item"] for r in doc["history"]})
        self.assertEqual(dataformat.validate({**self._envelope("activity"), **doc}, "activity"), [])

    def test_the_contract_and_the_writer_name_the_same_kinds_and_actions(self):
        self.assertEqual(dataformat.HISTORY_KINDS, history.KINDS)
        self.assertEqual(dataformat.HISTORY_ACTIONS, history.ACTIONS)

    @unittest.skipUnless(HAS_GIT, "git is not installed")
    def test_backfill_seeds_older_lines_from_git_and_runs_once(self):
        top = self.root.parent
        git(top, "init", "-q")
        git(top, "config", "user.name", "Anh Bui")
        git(top, "config", "user.email", "anh@example.test")
        git(top, "add", "-A")
        git(top, "commit", "-qm", "spec")
        plan = history.plan_backfill(self.root)
        feature_doc = next(r for r in plan if r["path"] == self.draft)
        self.assertEqual(feature_doc["lines"][0]["name"], "Anh Bui")
        self.assertTrue(feature_doc["lines"][0]["backfilled"])
        self.assertGreater(history.backfill(self.root, plan), 0)
        self.assertEqual(self.lines(self.draft)[0]["via"], "git")
        self.assertFalse(any(r["path"] == self.draft for r in history.plan_backfill(self.root)))

    def _envelope(self, kind):
        return {
            "format": dataformat.FORMAT,
            "formatVersion": dataformat.FORMAT_VERSION,
            "kind": kind,
            "scope": "REF",
            "owner": dataformat.KINDS[kind].owner,
            "kit": "test",
            "inputsDigest": None,
            "banner": "test",
        }


class SignoffTests(WorkflowTestCase):
    """Confirming tasks names the person; a required sign-off refuses an unconfirmed one."""

    tasks = _forge.ForgeScopeTests.tasks
    accepted = _forge.ForgeScopeTests.accepted

    def ready(self):
        self.accepted()
        self.draft.write_text(
            __import__("kitlib.frontmatter", fromlist=["x"]).update(
                self.draft.read_text(), chain.feature_stamp(self.base, "FEAT-001")
            )
        )
        self.tasks()

    def test_confirmed_tasks_carry_the_person_and_survive_a_status_line(self):
        self.ready()
        chain.confirm_tasks(self.base, "FEAT-001", "human")
        state = chain.feature_state(self.base, "FEAT-001")["tasks"]
        self.assertEqual((state["state"], state["by"]["user"]), ("confirmed", "tester"))
        path = self.base / "work/general/FEAT-001/FEAT-001.tasks.md"
        first = next(iter(progress.task_blocks(self.base, "FEAT-001")))
        path.write_text(
            progress.rewrite_block(
                path.read_text(),
                first,
                {"Status": "in-progress", "Status by": identity.short(self.base)},
            )
        )
        self.assertIn("Status by: tester via", path.read_text())
        block = progress.task_blocks(self.base, "FEAT-001")[first]
        self.assertEqual(block.field_line("Status"), "in-progress")
        self.assertEqual(chain.feature_state(self.base, "FEAT-001")["tasks"]["state"], "confirmed")

    def test_required_signoff_refuses_an_unconfirmed_person(self):
        self.ready()
        with (
            mock.patch.dict(os.environ, {"SPECWRIGHT_USER": ""}),
            mock.patch.object(identity, "load_file", return_value=None),
            mock.patch.object(identity, "_repo_override", return_value=None),
        ):
            identity.current.cache_clear()
            try:
                with self.assertRaisesRegex(ValueError, "confirmed person"):
                    chain.confirm_tasks(self.base, "FEAT-001", "human")
            finally:
                identity.current.cache_clear()
        self.assertEqual(workspace.signoff_mode(self.base), "required")


if __name__ == "__main__":
    unittest.main()
