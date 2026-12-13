"""The spec history lives with the code, or in its own local repository. Real git."""

import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from kitlib import checkpoint, specrepo, workspace

GIT = shutil.which("git")
WHO = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.test",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.test",
}


def git(repo, *args):
    done = subprocess.run(
        [GIT, "-C", str(repo), *args], capture_output=True, text=True, env={**os.environ, **WHO}
    )
    if done.returncode:
        raise AssertionError(done.stderr)
    return done.stdout.strip()


@unittest.skipUnless(GIT, "git is not installed")
class SpecRepoTestCase(unittest.TestCase):
    repo_mode = "shared"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ, WHO)
        env.start()
        self.addCleanup(env.stop)
        self.repo = Path(tmp.name).resolve() / "app"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "config", "commit.gpgsign", "false")
        (self.repo / "src.py").write_text("x = 1\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "start")
        workspace.init(self.repo, "flat", "REF", "Refunds", repo_mode=self.repo_mode)
        self.root = self.repo / ".specwright"

    def feature_doc(self, text="# feature\n"):
        path = self.root / "work/general/FEAT-001/FEAT-001.feature.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path


class LocalRepoTests(SpecRepoTestCase):
    repo_mode = "local"

    def test_a_local_spec_has_its_own_repository_the_code_repository_does_not_see(self):
        self.assertEqual(specrepo.mode_of(self.root), "local")
        self.assertEqual(git(self.repo, "status", "--porcelain"), "")
        self.assertFalse((self.repo / ".gitignore").exists(), "no tracked file was touched")
        found = specrepo.status(self.root)
        self.assertTrue(found["hidden_from_code_repository"])
        self.assertEqual(found["tracked_by_code_repository"], 0)

    def test_a_checkpoint_commits_in_the_local_repository_and_pushes_nothing(self):
        self.feature_doc()
        before = git(self.repo, "rev-parse", "HEAD")
        result = checkpoint.commit(
            self.root, "REF", "sw-craft", "FEAT-001 feature", everything=True
        )
        self.assertEqual((result.status, result.pushed), ("committed", None))
        self.assertEqual(git(self.repo, "rev-parse", "HEAD"), before)
        self.assertIn("docs(sw-craft): FEAT-001 feature", git(self.root, "log", "--format=%s"))
        self.assertIn("work/general/FEAT-001/FEAT-001.feature.md", git(self.root, "ls-files"))
        self.assertEqual(git(self.repo, "status", "--porcelain"), "")

    def test_going_shared_and_back_keeps_the_local_history(self):
        self.feature_doc()
        checkpoint.commit(self.root, "REF", "sw-craft", "FEAT-001 feature", everything=True)
        report = specrepo.switch(self.root, "shared", apply=True)
        self.assertEqual((report["applied"], specrepo.mode_of(self.root)), (True, "shared"))
        self.assertTrue((self.root / specrepo.PARKED).is_dir())
        self.assertIn("?? .specwright/", git(self.repo, "status", "--porcelain"))
        self.assertEqual(
            git(self.repo, "check-ignore", ".specwright/" + specrepo.PARKED),
            ".specwright/" + specrepo.PARKED,
        )
        specrepo.switch(self.root, "local", apply=True)
        self.assertEqual(specrepo.status(self.root)["local_commits"], 1)
        self.assertEqual(git(self.repo, "status", "--porcelain"), "")

    def test_a_dry_run_changes_nothing(self):
        report = specrepo.switch(self.root, "shared")
        self.assertFalse(report["applied"])
        self.assertEqual(len(report["steps"]), 2)
        self.assertEqual(specrepo.mode_of(self.root), "local")

    def test_switching_to_the_current_mode_is_a_no_op(self):
        report = specrepo.switch(self.root, "local", apply=True)
        self.assertEqual((report["steps"], report["next"]), ([], "nothing to do"))


class SharedRepoTests(SpecRepoTestCase):
    def test_shared_is_the_default_and_commits_with_the_code(self):
        self.assertEqual(specrepo.mode_of(self.root), "shared")
        self.feature_doc()
        result = checkpoint.commit(
            self.root, "REF", "sw-craft", "FEAT-001 feature", everything=True
        )
        self.assertEqual(result.status, "committed")
        self.assertIn(
            "docs(sw-craft): FEAT-001 feature", git(self.repo, "log", "-1", "--format=%s")
        )

    def test_spec_files_the_code_repository_tracks_are_reported_never_removed(self):
        self.feature_doc()
        checkpoint.commit(self.root, "REF", "sw-craft", "FEAT-001 feature", everything=True)
        tracked = len(git(self.repo, "ls-files", ".specwright").splitlines())
        report = specrepo.switch(self.root, "local", apply=True)
        self.assertIn("rm -r --cached .specwright", report["warnings"][0])
        self.assertEqual(len(git(self.repo, "ls-files", ".specwright").splitlines()), tracked)
        self.assertEqual(specrepo.mode_of(self.root), "local")

    def test_hand_off_files_are_ignored_and_stay_out_of_the_checkpoint(self):
        self.feature_doc()
        made = {
            "work/general/FEAT-001/plans/prompts/SESSION-1.md": False,
            "work/general/FEAT-001/plans/prompts/_order.md": False,
            "work/general/FEAT-001/review/FEAT-001.pack.md": False,
            "work/general/FEAT-001/review/FEAT-001.brief.md": False,
            "work/general/FEAT-001/review/FEAT-001.debate.md": True,
            "work/general/FEAT-001/FEAT-001.tasks.md": True,
        }
        for rel in made:
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("x\n")
        checkpoint.commit(self.root, "REF", "sw-forge", "FEAT-001 plan", everything=True)
        committed = git(self.repo, "show", "--name-only", "--format=", "HEAD").splitlines()
        for rel, kept in made.items():
            self.assertEqual(f".specwright/{rel}" in committed, kept, rel)
        # ... and with the ignore lines removed, the checkpoint still leaves them out
        (self.root / ".gitignore").write_text("")
        (self.root / "work/general/FEAT-001/plans/prompts/_order.md").write_text("changed\n")
        (self.root / "work/general/FEAT-001/FEAT-001.feature.md").write_text("# feature 2\n")
        checkpoint.commit(self.root, "REF", "sw-forge", "FEAT-001 again", everything=True)
        committed = git(self.repo, "show", "--name-only", "--format=", "HEAD").splitlines()
        self.assertNotIn(".specwright/work/general/FEAT-001/plans/prompts/_order.md", committed)
        self.assertIn(".specwright/work/general/FEAT-001/FEAT-001.feature.md", committed)

    def test_the_command_line_shows_and_switches_the_mode(self):
        out = io.StringIO()
        with redirect_stdout(out):
            workspace.main(["repo", "set", "local", "--apply", "--cwd", str(self.repo)])
        self.assertTrue(json.loads(out.getvalue())["applied"])
        out = io.StringIO()
        with redirect_stdout(out):
            workspace.main(["repo", "get", "--cwd", str(self.repo)])
        self.assertEqual(json.loads(out.getvalue())["mode"], "local")

    def test_a_git_link_file_is_left_alone(self):
        (self.root / ".git").write_text("gitdir: elsewhere\n")
        with self.assertRaisesRegex(specrepo.SpecRepoError, "worktree or submodule"):
            specrepo.switch(self.root, "local", apply=True)


class NoCodeRepositoryTests(unittest.TestCase):
    @unittest.skipUnless(GIT, "git is not installed")
    def test_a_local_spec_needs_no_code_repository(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name).resolve() / "notes"
        folder.mkdir()
        workspace.init(folder, "flat", "REF", "Refunds", repo_mode="local")
        self.assertFalse((folder / ".git").exists(), "no repository was made around the spec")
        self.assertTrue((folder / ".specwright/.git").is_dir())
