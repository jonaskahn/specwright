"""Where the history of the spec lives: with the code, or in its own local repository.

    shared  `.specwright/` is part of the code repository. A checkpoint commits the spec there
            and, when a remote is set up, pushes it with the code. The default.
    local   `.specwright/` holds its own git repository. Checkpoints commit there, nothing is
            pushed, and the code repository does not see the folder: it is listed in that
            repository's private `info/exclude`, never in its tracked `.gitignore`.

The mode is what the files say: a spec root with its own `.git` is `local`. Nothing is stored
in a manifest, so the two can never disagree. `switch` goes either way by script and loses
nothing: going back to `shared` parks the local history under `.metadata/run/` and a later
`local` picks it up again.

The script never stages, commits, unstages or removes a file from either repository. When the
code repository already tracks spec files, it prints the command that stops that and leaves the
decision to a person. Publishing to a tracker (sw-ship) reads only files, so it works the same
in both modes.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

from kitlib import gitignore, paths, workspace

MODES = ("shared", "local")
DEFAULT_MODE = "shared"
# A folder named `.git` is skipped by every scanner, wherever it lies.
PARKED = f"{paths.RUN}/local/.git"
EXCLUDE_NOTE = "# Specwright: the spec keeps its own local history (workspace.py repo set shared)"


class SpecRepoError(workspace.WorkspaceError):
    """The switch cannot be made safely; nothing was changed."""


def _git(folder: Path, *args: str) -> subprocess.CompletedProcess[str] | None:
    exe = shutil.which("git")
    if exe is None:
        return None
    try:
        return subprocess.run(
            [exe, "-C", str(folder), *args],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def mode_of(root: Path) -> str:
    """`local` when the spec root is its own git repository, else `shared`."""
    return "local" if (root / ".git").is_dir() else "shared"


def outer_repo(root: Path) -> Path | None:
    """The code repository around the spec root, when there is one."""
    return gitignore.repo_top(root.resolve().parent)


def _exclude_file(outer: Path) -> Path | None:
    done = _git(outer, "rev-parse", "--git-path", "info/exclude")
    if done is None or done.returncode != 0 or not done.stdout.strip():
        return None
    path = Path(done.stdout.strip())
    return path if path.is_absolute() else outer / path


def _exclude_line(root: Path, outer: Path) -> str:
    return "/" + root.resolve().relative_to(outer.resolve()).as_posix() + "/"


def _excluded(root: Path, outer: Path) -> bool:
    path = _exclude_file(outer)
    if path is None or not path.is_file():
        return False
    return _exclude_line(root, outer) in path.read_text(encoding="utf-8").splitlines()


def _tracked_by_outer(root: Path, outer: Path) -> int:
    done = _git(outer, "ls-files", "--", str(root.resolve().relative_to(outer.resolve())))
    return len(done.stdout.splitlines()) if done is not None and done.returncode == 0 else 0


def _commits(root: Path) -> int:
    done = _git(root, "rev-list", "--count", "HEAD")
    if done is None or done.returncode != 0:
        return 0
    return int(done.stdout.strip() or 0)


def status(root: Path) -> dict[str, Any]:
    """The mode and what each repository knows about the spec folder. Read-only."""
    outer = outer_repo(root)
    found = mode_of(root)
    out: dict[str, Any] = {
        "mode": found,
        "spec_root": str(root),
        "code_repository": str(outer) if outer else None,
        "parked_local_history": (root / PARKED).is_dir(),
    }
    if found == "local":
        out["local_commits"] = _commits(root)
    if outer:
        out["hidden_from_code_repository"] = _excluded(root, outer)
        out["tracked_by_code_repository"] = _tracked_by_outer(root, outer)
    return out


def _untrack_hint(root: Path, outer: Path, count: int) -> str:
    rel = root.resolve().relative_to(outer.resolve()).as_posix()
    return (
        f"the code repository still tracks {count} spec file(s), so it keeps committing them. "
        f"To stop, a person runs: git -C {outer} rm -r --cached {rel} (the files stay on disk; "
        "this script never runs it)"
    )


def plan(root: Path, target: str) -> dict[str, Any]:
    """What a switch to `target` would do. Nothing is written."""
    if target not in MODES:
        raise SpecRepoError(f"repo must be one of {list(MODES)}")
    if (root / ".git").is_file():
        raise SpecRepoError(
            f"{root / '.git'} is a file (a worktree or submodule link); this script leaves it alone"
        )
    current = mode_of(root)
    outer = gitignore.repo_top(root.resolve().parent)
    steps: list[str] = []
    warnings: list[str] = []
    if target == "local":
        if current != "local":
            steps.append(
                f"restore the parked local history from {PARKED}"
                if (root / PARKED).is_dir()
                else "git init inside the spec folder (no commit, no remote)"
            )
        if outer and not _excluded(root, outer):
            steps.append(f"add {_exclude_line(root, outer)} to the code repository's info/exclude")
        if outer:
            tracked = _tracked_by_outer(root, outer)
            if tracked:
                warnings.append(_untrack_hint(root, outer, tracked))
    else:
        if current == "local":
            if (root / PARKED).exists():
                raise SpecRepoError(
                    f"{PARKED} already holds a parked local history; move it away first"
                )
            steps.append(f"park the local history at {PARKED} (kept, git-ignored)")
        if outer and _excluded(root, outer):
            steps.append(
                f"remove {_exclude_line(root, outer)} from the code repository's info/exclude"
            )
        if not outer:
            warnings.append("there is no code repository around the spec folder to share with")
    return {
        "from": current,
        "to": target,
        "applied": False,
        "steps": steps,
        "warnings": warnings,
        "next": (
            "nothing to do"
            if not steps
            else f"workspace.py repo set {target} --apply (after the owner's yes)"
        ),
    }


def _set_exclude(root: Path, outer: Path, present: bool) -> None:
    path = _exclude_file(outer)
    if path is None:
        raise SpecRepoError("cannot find the code repository's info/exclude")
    line = _exclude_line(root, outer)
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    if present and line not in lines:
        lines += [EXCLUDE_NOTE, line]
    elif not present:
        lines = [text for text in lines if text not in (line, EXCLUDE_NOTE)]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def switch(root: Path, target: str, apply: bool = False) -> dict[str, Any]:
    """Plan, or with `apply` perform, the switch. Idempotent; each step is safe to repeat."""
    report = plan(root, target)
    if not apply or not report["steps"]:
        report["applied"] = apply
        return report
    outer = gitignore.repo_top(root.resolve().parent)
    current = mode_of(root)
    if target == "local":
        if current != "local":
            parked = root / PARKED
            if parked.is_dir():
                parked.rename(root / ".git")
            else:
                done = _git(root, "init", "-q", "--template=", ".")
                if done is None or done.returncode != 0:
                    raise SpecRepoError("git init failed; nothing else was changed")
        gitignore.ensure_spec_ignores(root)
        if outer:
            _set_exclude(root, outer, present=True)
    else:
        if current == "local":
            parked = root / PARKED
            parked.parent.mkdir(parents=True, exist_ok=True)
            (root / ".git").rename(parked)
        if outer:
            _set_exclude(root, outer, present=False)
    report["applied"] = True
    report["status"] = status(root)
    report["next"] = (
        "run finish.py for sw-start: the checkpoint commits the spec in its own repository"
        if target == "local"
        else "run finish.py for sw-start: the checkpoint commits the spec with the code"
    )
    return report
