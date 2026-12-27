"""A command's spec changes are committed, and pushed when a remote is set up. Real git."""

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from kitlib import activity, checkpoint, miniyaml, workspace, writelog

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills/_shared/scripts/checkpoint.py"
GIT = shutil.which("git")


def git(repo, *args, check=True):
    done = subprocess.run(
        [GIT, "-C", str(repo), *args],
        capture_output=True,
        text=True,
        env={
            **os.environ,
            "GIT_AUTHOR_NAME": "t",
            "GIT_AUTHOR_EMAIL": "t@example.test",
            "GIT_COMMITTER_NAME": "t",
            "GIT_COMMITTER_EMAIL": "t@example.test",
        },
    )
    if check and done.returncode:
        raise AssertionError(done.stderr)
    return done.stdout.strip()


@unittest.skipUnless(GIT, "git is not installed")
class CheckpointTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve() / "app"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "config", "user.name", "t")
        git(self.repo, "config", "user.email", "t@example.test")
        git(self.repo, "config", "commit.gpgsign", "false")
        workspace.init(self.repo, "flat", "REF", "Refunds")
        self.root = self.repo / ".specwright"
        (self.repo / "src.py").write_text("x = 1\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "start")
        self.remote = Path(tmp.name).resolve() / "remote.git"
        subprocess.run([GIT, "init", "-q", "--bare", "-b", "main", str(self.remote)], check=True)

    def log(self, skill, *files):
        """Log one operation of `skill` that wrote these files, as a script of the kit does."""
        with writelog.operation(self.root / ".metadata/write-log.md", skill, "write", "X") as op:
            op.wrote(*files)

    def draft(self, name="FEAT-001.feature.md", text="# feature\n", skill="sw-craft"):
        """A spec file written through a logged operation of `skill`."""
        path = self.hand(name, text)
        if skill:
            self.log(skill, path)
        return path

    def hand(self, name="FEAT-001.feature.md", text="# feature\n"):
        """A spec file written by hand: nothing logs it."""
        path = self.root / "work" / "general" / name.split(".")[0] / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def run_commit(self, skill="sw-craft", **kwargs):
        return checkpoint.commit(self.root, "REF", skill, "FEAT-001 feature draft", **kwargs)

    def committed(self):
        return git(self.repo, "show", "--name-only", "--format=", "HEAD").splitlines()

    def test_commits_the_spec_files_and_nothing_else(self):
        self.draft()
        (self.repo / "src.py").write_text("x = 2\n")
        result = self.run_commit()
        self.assertEqual((result.status, result.pushed), ("committed", None))
        self.assertEqual(
            git(self.repo, "log", "-1", "--format=%s"), "docs(sw-craft): FEAT-001 feature draft"
        )
        self.assertEqual(git(self.repo, "log", "-1", "--format=%b"), "")
        files = git(self.repo, "show", "--name-only", "--format=", "HEAD").splitlines()
        self.assertIn(".specwright/work/general/FEAT-001/FEAT-001.feature.md", files)
        self.assertNotIn("src.py", files)
        self.assertIn("src.py", git(self.repo, "status", "--porcelain"))

    def test_staged_work_outside_the_spec_stays_staged(self):
        self.draft()
        (self.repo / "src.py").write_text("x = 3\n")
        git(self.repo, "add", "src.py")
        self.run_commit()
        self.assertEqual(git(self.repo, "diff", "--cached", "--name-only"), "src.py")

    def test_derived_folders_are_not_committed(self):
        self.draft()
        for folder in (".metadata/generated/graph", ".metadata/run/work"):
            (self.root / folder).mkdir(parents=True, exist_ok=True)
            (self.root / folder / "x.json").write_text("{}\n")
        (self.root / ".metadata/generated/lint-report.md").write_text("report\n")
        self.run_commit()
        files = git(self.repo, "show", "--name-only", "--format=", "HEAD")
        self.assertNotIn(".metadata/generated/graph", files)
        self.assertNotIn(".metadata/run/work", files)
        self.assertNotIn("lint-report", files)

    def test_views_and_derived_files_stay_out_even_when_nothing_ignores_them(self):
        # A team may delete the kit's .gitignore lines; the checkpoint must still skip them.
        (self.root / ".gitignore").unlink()
        self.draft()
        (self.root / "work/INDEX.md").write_text("# view\n")
        (self.root / ".metadata/generated/INDEX.md").write_text("# index\n")
        (self.root / ".metadata/run/lifecycle.lock").write_text("")
        registry = self.root / ".metadata/id-registry.md"
        registry.write_text("# ID registry\n\nchanged\n")
        self.log("sw-craft", registry)
        self.assertEqual(self.run_commit().status, "committed")
        files = git(self.repo, "show", "--name-only", "--format=", "HEAD").splitlines()
        self.assertIn(".specwright/.metadata/id-registry.md", files)
        self.assertIn(".specwright/work/general/FEAT-001/FEAT-001.feature.md", files)
        for skipped in ("work/INDEX.md", ".metadata/generated/", ".metadata/run/"):
            self.assertFalse([f for f in files if skipped in f], skipped)

    def test_nothing_changed_makes_no_commit(self):
        before = git(self.repo, "rev-parse", "HEAD")
        self.assertEqual(self.run_commit().status, "nothing")
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), before)

    def test_pushes_when_a_remote_is_set_up_and_sets_the_upstream(self):
        git(self.repo, "remote", "add", "origin", str(self.remote))
        self.draft()
        result = self.run_commit()
        self.assertEqual(
            (result.status, result.pushed, result.where), ("committed", True, "origin/main")
        )
        self.assertEqual(git(self.remote, "rev-parse", "main"), git(self.repo, "rev-parse", "HEAD"))
        self.draft(text="# feature\nmore\n")
        self.assertTrue(self.run_commit().pushed)
        self.assertEqual(git(self.remote, "rev-parse", "main"), git(self.repo, "rev-parse", "HEAD"))

    def test_without_a_remote_it_only_commits(self):
        self.draft()
        result = self.run_commit()
        self.assertEqual(
            (result.status, result.pushed, result.detail), ("committed", None, "no remote")
        )
        self.assertEqual(result.exit_code, 0)

    def test_commit_mode_and_off_mode_never_push(self):
        git(self.repo, "remote", "add", "origin", str(self.remote))
        self.draft()
        self.assertIsNone(self.run_commit(mode="commit").pushed)
        self.assertEqual(git(self.remote, "branch", "--list"), "")
        self.draft(text="again\n")
        self.assertEqual(self.run_commit(mode="off").status, "off")
        self.assertIn("FEAT-001", git(self.repo, "status", "--porcelain"))

    def test_a_failed_push_keeps_the_commit_and_says_why(self):
        git(self.repo, "remote", "add", "origin", str(self.repo / "missing.git"))
        self.draft()
        result = self.run_commit()
        self.assertEqual((result.status, result.pushed), ("committed", False))
        self.assertEqual(result.exit_code, 4)
        self.assertIn("push failed", result.line())
        self.assertEqual(
            git(self.repo, "log", "-1", "--format=%s"), "docs(sw-craft): FEAT-001 feature draft"
        )

    def test_never_forces_a_rejected_push(self):
        git(self.repo, "remote", "add", "origin", str(self.remote))
        self.draft()
        self.run_commit()
        other = self.repo.parent / "other"
        git(self.repo.parent, "clone", "-q", "-b", "main", str(self.remote), str(other))
        git(other, "config", "commit.gpgsign", "false")
        (other / "n.txt").write_text("n\n")
        git(other, "add", "-A")
        git(other, "commit", "-q", "-m", "elsewhere")
        git(other, "push", "-q")
        self.draft(text="# feature\nchanged\n")
        result = self.run_commit()
        self.assertEqual((result.status, result.pushed), ("committed", False))
        self.assertNotEqual(
            git(self.remote, "rev-parse", "main"), git(self.repo, "rev-parse", "HEAD")
        )

    def other_pushes(self, path=None, text="n\n"):
        """A teammate's clone pushes one commit first."""
        other = self.repo.parent / "other"
        if not other.exists():
            git(self.repo.parent, "clone", "-q", "-b", "main", str(self.remote), str(other))
            git(other, "config", "commit.gpgsign", "false")
        target = other / (path or "n.txt")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        git(other, "add", "-A")
        git(other, "commit", "-q", "-m", "elsewhere")
        git(other, "push", "-q")

    def test_sync_rebases_on_a_push_someone_beat_and_pushes(self):
        git(self.repo, "remote", "add", "origin", str(self.remote))
        self.draft()
        self.run_commit()
        self.other_pushes()
        self.draft(text="# feature\nchanged\n")
        result = self.run_commit(sync=True)
        self.assertEqual((result.status, result.pushed), ("committed", True), result.detail)
        self.assertEqual(git(self.remote, "rev-parse", "main"), git(self.repo, "rev-parse", "HEAD"))
        self.assertTrue((self.repo / "n.txt").is_file(), "their commit came in")

    def test_sync_never_rebases_over_work_in_progress(self):
        git(self.repo, "remote", "add", "origin", str(self.remote))
        self.draft()
        self.run_commit()
        self.other_pushes()
        (self.repo / "src.py").write_text("x = 2\n")
        self.draft(text="# feature\nchanged\n")
        result = self.run_commit(sync=True)
        self.assertEqual((result.status, result.pushed), ("committed", False))
        self.assertIn("working tree has changes", result.detail)
        self.assertEqual((self.repo / "src.py").read_text(), "x = 2\n")

    def test_sync_undoes_a_clash_and_says_so(self):
        git(self.repo, "remote", "add", "origin", str(self.remote))
        mine = self.draft()
        self.run_commit()
        self.other_pushes(str(mine.relative_to(self.repo)), "# feature\ntheirs\n")
        self.draft(text="# feature\nmine\n")
        result = self.run_commit(sync=True)
        self.assertEqual((result.status, result.pushed), ("committed", False))
        self.assertIn("clash", result.detail)
        self.assertIsNone(checkpoint._busy(self.repo), "the rebase was undone")
        self.assertEqual(mine.read_text(), "# feature\nmine\n")

    def test_a_refusing_hook_blocks_and_is_not_skipped(self):
        hook = self.repo / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\necho no >&2\nexit 1\n")
        hook.chmod(0o755)
        self.draft()
        before = git(self.repo, "rev-parse", "HEAD")
        result = self.run_commit()
        self.assertEqual((result.status, result.exit_code), ("blocked", 3))
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), before)

    def test_waits_while_a_merge_is_open(self):
        (self.repo / ".git/MERGE_HEAD").write_text(git(self.repo, "rev-parse", "HEAD") + "\n")
        self.draft()
        result = self.run_commit()
        self.assertEqual((result.status, result.exit_code), ("busy", 3))

    def test_a_folder_outside_git_is_left_alone(self):
        shutil.rmtree(self.repo / ".git")
        self.draft()
        self.assertEqual(self.run_commit().status, "no-repo")

    def test_long_subjects_are_cut(self):
        self.draft()
        checkpoint.commit(self.root, "REF", "sw-craft", "x" * 200)
        self.assertLessEqual(
            len(git(self.repo, "log", "-1", "--format=%s")), checkpoint.SUBJECT_MAX
        )

    def test_a_change_this_command_did_not_write_is_left_and_reported(self):
        self.draft()
        other = self.hand("FEAT-002.feature.md", "someone else\n")
        result = self.run_commit()
        self.assertEqual(result.status, "committed")
        files = self.committed()
        self.assertIn(".specwright/work/general/FEAT-001/FEAT-001.feature.md", files)
        self.assertIn(".specwright/.metadata/write-log.md", files)
        self.assertNotIn(".specwright/work/general/FEAT-002/FEAT-002.feature.md", files)
        self.assertEqual(result.left, [".specwright/work/general/FEAT-002/FEAT-002.feature.md"])
        self.assertIn("left uncommitted", result.line())
        self.assertIn("FEAT-002", git(self.repo, "status", "--porcelain", "-uall"))
        self.assertTrue(other.is_file())

    def test_nothing_it_wrote_means_nothing_committed_and_says_how_to_name_files(self):
        self.hand()
        before = git(self.repo, "rev-parse", "HEAD")
        result = self.run_commit()
        self.assertEqual((result.status, result.exit_code), ("nothing", 0))
        self.assertIn("--path", result.detail)
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), before)

    def test_a_file_only_another_skill_wrote_is_left_to_that_skill(self):
        self.draft("FEAT-001.tasks.md", "tasks\n", skill="sw-forge")
        result = self.run_commit()
        self.assertEqual(result.status, "nothing")
        self.assertEqual(result.left, [".specwright/work/general/FEAT-001/FEAT-001.tasks.md"])
        built = self.run_commit(skill="sw-forge")
        self.assertEqual(built.status, "committed")
        self.assertIn(".specwright/work/general/FEAT-001/FEAT-001.tasks.md", self.committed())

    def test_mixed_ba_and_dev_edits_of_one_file_commit_nothing(self):
        # The BA wrote the tasks file through a script; the Dev role then changed the same
        # file by hand. A commit by either role would take the other's change along.
        tasks = self.draft("FEAT-001.tasks.md", "Status: planned\n")
        self.draft("FEAT-002.feature.md", "another feature\n")
        tasks.write_text("Status: done\n")
        before = git(self.repo, "rev-parse", "HEAD")
        result = self.run_commit()
        self.assertEqual((result.status, result.exit_code), ("blocked", 3))
        self.assertIn("FEAT-001.tasks.md", result.detail)
        self.assertIn("Nothing was committed", result.detail)
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), before)
        self.assertEqual(git(self.repo, "diff", "--cached", "--name-only"), "")
        self.assertIn("FEAT-002", git(self.repo, "status", "--porcelain", "-uall"))
        self.assertEqual(tasks.read_text(), "Status: done\n")

    def test_dev_progress_hand_written_before_the_ba_write_is_not_the_bas_to_commit(self):
        # The Dev role marked a task done by hand; the BA then rewrote the file through a script,
        # so the logged hash matches the file. The progress lines still are not the BA's.
        first = "### TASK-001-1 - one\n\n- Status: planned\n- Do the thing.\n"
        tasks = self.draft("FEAT-001.tasks.md", first)
        self.assertEqual(self.run_commit().status, "committed")
        tasks.write_text(first.replace("planned", "done") + "\n### TASK-001-2 - two\n")
        self.log("sw-craft", tasks)
        before = git(self.repo, "rev-parse", "HEAD")
        result = self.run_commit()
        self.assertEqual((result.status, result.exit_code), ("blocked", 3))
        self.assertIn("Nothing was committed", result.detail)
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), before)
        self.assertEqual(git(self.repo, "diff", "--cached", "--name-only"), "")

    def test_ba_edits_that_leave_the_progress_lines_alone_still_commit(self):
        first = "### TASK-001-1 - one\n\n- Status: planned\n- Do the thing.\n"
        tasks = self.draft("FEAT-001.tasks.md", first)
        self.assertEqual(self.run_commit().status, "committed")
        tasks.write_text(first.replace("Do the thing", "Do it") + "\n### TASK-001-2 - two\n")
        self.log("sw-craft", tasks)
        self.assertEqual(self.run_commit().status, "committed")

    def test_mixed_edits_logged_by_both_roles_commit_nothing_for_either(self):
        tasks = self.draft("FEAT-001.tasks.md", "Status: planned\n", skill="sw-craft")
        tasks.write_text("Status: done\n")
        self.log("sw-forge", tasks)
        for skill in ("sw-craft", "sw-forge"):
            with self.subTest(skill=skill):
                result = self.run_commit(skill=skill)
                self.assertEqual((result.status, result.exit_code), ("blocked", 3))
        self.assertEqual(git(self.repo, "diff", "--cached", "--name-only"), "")

    def test_a_dev_edit_after_the_ba_commit_is_not_the_bas(self):
        tasks = self.draft("FEAT-001.tasks.md", "Status: planned\n")
        self.assertEqual(self.run_commit().status, "committed")
        tasks.write_text("Status: done\n")
        result = self.run_commit()
        self.assertEqual((result.status, result.exit_code), ("nothing", 0))
        self.assertEqual(result.left, [".specwright/work/general/FEAT-001/FEAT-001.tasks.md"])
        built = self.run_commit(skill="sw-forge", claim=["work/general/FEAT-001/FEAT-001.tasks.md"])
        self.assertEqual(built.status, "committed")
        self.assertEqual(git(self.repo, "status", "--porcelain", "--", ".specwright"), "")

    def test_a_hand_written_file_is_the_commands_when_it_names_it(self):
        hand = self.hand()
        with self.assertRaises(ValueError):
            self.run_commit(claim=["../outside.md"])
        result = self.run_commit(claim=[str(hand)])
        self.assertEqual(result.status, "committed")
        self.assertIn(".specwright/work/general/FEAT-001/FEAT-001.feature.md", self.committed())

    def test_a_named_file_another_skill_also_wrote_is_not_provable(self):
        tasks = self.draft("FEAT-001.tasks.md", "tasks\n", skill="sw-forge")
        result = self.run_commit(claim=[str(tasks)])
        self.assertEqual(result.status, "blocked")

    def test_the_last_step_takes_the_item_in_hand_and_the_settings(self):
        # Written by hand or by a script that logs nothing: the finish saves them all the same.
        self.hand()
        self.hand("FEAT-002.feature.md", "someone else\n")
        manifest = self.root / "project.yaml"
        manifest.write_text(manifest.read_text() + "note: x\n")
        (self.root / "stack.yaml").write_text("layers: {}\n")
        brief = self.root / "analysis/ideas/IDEA-refund.md"
        brief.write_text("# idea\n")
        result = self.run_commit(station=["REF:FEAT-001"])
        self.assertEqual(result.status, "committed")
        files = " ".join(self.committed())
        for name in ("FEAT-001.feature.md", "project.yaml", "stack.yaml", "IDEA-refund.md"):
            self.assertIn(name, files)
        self.assertEqual(result.left, [".specwright/work/general/FEAT-002/FEAT-002.feature.md"])

    def test_a_logged_then_edited_manifest_never_blocks_the_last_step(self):
        manifest = self.root / "project.yaml"
        self.log("sw-craft", manifest)
        manifest.write_text(manifest.read_text() + "note: x\n")
        self.hand()
        self.assertEqual(self.run_commit(station=["FEAT-001"]).status, "committed")
        self.assertEqual(git(self.repo, "status", "--porcelain", "--", ".specwright"), "")

    def test_the_last_step_leaves_what_another_agent_is_working_on(self):
        brief = self.root / "analysis/ideas/IDEA-other.md"
        brief.write_text("# half written\n")
        with unittest.mock.patch.dict(os.environ, {"SPECWRIGHT_AGENT": "second"}):
            activity.mark(self.root, "REF", "working", ["IDEA-other"], "sw-craft", "writing")
        self.hand()
        result = self.run_commit(station=["FEAT-001"])
        self.assertEqual(result.left, [".specwright/analysis/ideas/IDEA-other.md"])

    def test_one_mixed_file_stays_behind_and_the_rest_is_saved(self):
        first = "### TASK-001-1 - one\n\n- Status: planned\n- Do the thing.\n"
        tasks = self.hand("FEAT-001.tasks.md", first)
        self.run_commit(station=["FEAT-001"])
        tasks.write_text(first.replace("planned", "done"))
        self.hand(text="# feature, changed\n")
        result = self.run_commit(station=["FEAT-001"])
        self.assertEqual(result.status, "committed")
        self.assertEqual(result.mixed, [".specwright/work/general/FEAT-001/FEAT-001.tasks.md"])
        self.assertIn("that role's finish takes it", result.line())
        built = self.run_commit(skill="sw-forge", station=["FEAT-001"])
        self.assertIn(".specwright/work/general/FEAT-001/FEAT-001.tasks.md", self.committed())
        self.assertEqual(built.left, [])

    def test_everything_commits_every_spec_change_whoever_wrote_it(self):
        self.draft()
        self.hand("FEAT-002.feature.md", "hand\n")
        result = self.run_commit(everything=True)
        self.assertEqual(result.status, "committed")
        files = self.committed()
        self.assertIn(".specwright/work/general/FEAT-001/FEAT-001.feature.md", files)
        self.assertIn(".specwright/work/general/FEAT-002/FEAT-002.feature.md", files)

    def test_shared_state_goes_with_the_command_that_wrote_it_only(self):
        registry = self.root / ".metadata/id-registry.md"
        registry.write_text("# ID registry\n\none\n")
        self.log("sw-forge", registry)
        self.draft()
        self.assertNotIn(".specwright/.metadata/id-registry.md", self.run_and_files())
        self.assertIn(".specwright/.metadata/id-registry.md", self.run_and_files("sw-forge"))

    def run_and_files(self, skill="sw-craft"):
        self.run_commit(skill=skill)
        return self.committed()

    def test_a_files_history_goes_with_it_and_a_left_files_history_stays(self):
        self.draft()
        own = self.hand("FEAT-001.feature.history.jsonl", '{"action": "created"}\n')
        theirs = self.hand("FEAT-002.feature.history.jsonl", '{"action": "created"}\n')
        self.hand("FEAT-002.feature.md", "someone else\n")
        files = self.run_and_files()
        self.assertIn(".specwright/work/general/FEAT-001/FEAT-001.feature.history.jsonl", files)
        self.assertNotIn(".specwright/work/general/FEAT-002/FEAT-002.feature.history.jsonl", files)
        self.assertTrue(own.is_file() and theirs.is_file())

    def test_a_file_moved_away_on_purpose_commits_its_removal(self):
        note = self.draft()
        self.assertEqual(self.run_commit().status, "committed")
        note.unlink()
        with writelog.operation(
            self.root / ".metadata/write-log.md", "sw-craft", "move", "X"
        ) as op:
            op.moved_away("work/general/FEAT-001/FEAT-001.feature.md")
        result = self.run_commit()
        self.assertEqual(result.status, "committed")
        self.assertIn(".specwright/work/general/FEAT-001/FEAT-001.feature.md", self.committed())
        self.assertEqual(
            git(self.repo, "ls-files", ".specwright/work/general/FEAT-001/FEAT-001.feature.md"), ""
        )

    def test_a_file_the_log_says_it_wrote_but_a_hand_edit_changed_is_not_provable(self):
        note = self.draft()
        note.write_text("edited by hand after the logged write\n")
        self.assertEqual(self.run_commit().status, "blocked")

    def test_a_manifest_edit_nobody_logged_is_left(self):
        self.draft()
        manifest = self.root / "project.yaml"
        manifest.write_text(manifest.read_text() + "note: x\n")
        result = self.run_commit()
        self.assertEqual(result.status, "committed")
        self.assertNotIn("project.yaml", " ".join(self.committed()))


@unittest.skipUnless(GIT, "git is not installed")
class ModeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / ".specwright"
        workspace.init(self.root, "program", "REF", "Refunds")
        workspace.init(self.root, "program", "ORD", "Orders")

    def test_defaults_to_push_and_a_project_overrides_the_program(self):
        self.assertEqual(checkpoint.mode_for(self.root, "REF"), "push")
        checkpoint.set_mode(self.root, None, "commit")
        self.assertEqual(checkpoint.mode_for(self.root, "REF"), "commit")
        checkpoint.set_mode(self.root, "ORD", "off")
        self.assertEqual(checkpoint.mode_for(self.root, "ORD"), "off")
        self.assertEqual(checkpoint.mode_for(self.root, "REF"), "commit")
        data = miniyaml.loads((self.root / "workspace.yaml").read_text())
        self.assertEqual(data["checkpoint"], "commit")
        self.assertEqual(data["projects"], ["REF", "ORD"])

    def test_an_unknown_value_is_refused(self):
        with self.assertRaises(workspace.WorkspaceError):
            checkpoint.set_mode(self.root, "REF", "always")

    def test_the_script_reads_and_sets_the_mode(self):
        spec = importlib.util.spec_from_file_location("checkpoint_cli", SCRIPT)
        cli = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = cli
        spec.loader.exec_module(cli)
        self.assertEqual(
            cli.main(["mode", "--cwd", str(self.root), "--scope", "REF", "--set", "off"]), 0
        )
        self.assertEqual(checkpoint.mode_for(self.root, "REF"), "off")
        self.assertEqual(
            cli.main(
                [
                    "commit",
                    "--cwd",
                    str(self.root),
                    "--scope",
                    "REF",
                    "--skill",
                    "sw-craft",
                    "--subject",
                    "x",
                ]
            ),
            0,
        )


if __name__ == "__main__":
    unittest.main()
