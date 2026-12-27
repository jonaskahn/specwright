"""Keep generated folders out of git without touching the repository's own .gitignore.

A folder the kit generates (``.metadata/generated/data``, ``console``) gets a ``.gitignore`` holding
``*``. A ``*`` file ignores itself too, so git sees nothing in the folder: no stray file, no empty
tracked folder. The file is written only when the folder is created, so a team that wants the folder
in git deletes that one file and it stays deleted. The checks here only read git; they never run
``git add`` or ``git rm``.

``ensure_spec_ignores`` is the one exception to "only inside generated folders": it appends the
kit's lines (``.metadata/generated/``, ``.metadata/run/`` and the folder ``index.md`` views) to the
spec base's own ``.gitignore``, under a header, and never removes or reorders a line.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

SELF_IGNORE = "*\n"


def ensure_self_ignored(folder: Path) -> bool:
    """Create ``folder`` with a self-ignoring ``.gitignore``; True when it was created now."""
    if folder.exists():
        return False
    folder.mkdir(parents=True)
    (folder / ".gitignore").write_text(SELF_IGNORE, encoding="utf-8")
    return True


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str] | None:
    exe = shutil.which("git")
    if exe is None:
        return None
    try:
        return subprocess.run(
            [exe, "-C", str(repo), *args],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def repo_top(start: Path) -> Path | None:
    """The git work tree holding ``start``, or None outside git (or without git)."""
    done = _git(start, "rev-parse", "--show-toplevel")
    if done is None or done.returncode != 0:
        return None
    return Path(done.stdout.strip())


def recorded(base: Path) -> bool:
    """True when git keeps the spec folder ``base``: it lies in a work tree and is not ignored."""
    if repo_top(base) is None:
        return False
    done = _git(base, "check-ignore", "-q", "--", "project.yaml")
    return done is not None and done.returncode == 1


def git_findings(folder: Path, probes: list[str]) -> list[str]:
    """Warnings when a generated folder is tracked or not ignored; empty outside git.

    ``probes`` are paths relative to ``folder`` that exist (or would) inside it. Each warning
    carries the command for the user to run; nothing is run here.
    """
    if not folder.is_dir() or repo_top(folder) is None:
        return []
    findings: list[str] = []
    tracked = _git(folder, "ls-files", "--", ".")
    if tracked is not None and tracked.stdout.strip():
        findings.append(
            f"{folder} has tracked files; stop tracking them with: git rm -r --cached {folder}"
        )
    for probe in probes:
        done = _git(folder, "check-ignore", "-q", "--", str(folder / probe))
        if done is not None and done.returncode == 1:
            findings.append(
                f"{folder / probe} is not git-ignored; add a `*` .gitignore to {folder}"
            )
    return findings


SPEC_IGNORE_HEADER = "# Specwright: generated and run-time files. Rebuild them with graph.py build."


def spec_ignore_lines() -> list[str]:
    """The lines a spec base's own `.gitignore` needs.

    Generated and run-time files, the folder views, and the hand-off files a script writes
    again on demand: session prompts (finish.py for sw-forge) and the review pack and reviewer
    brief (debate.py). A file git already tracks stays tracked; nothing is ever untracked here.
    """
    from kitlib import paths

    return [
        f"/{paths.GENERATED}/",
        f"/{paths.RUN}/",
        *(f"/{folder}/" for folder in paths.REGENERATED),
        *(f"/{name}" for name in paths.REGENERATED_FILES),
    ]


def ensure_spec_ignores(base: Path) -> bool:
    """Add any missing Specwright lines to ``base/.gitignore``; True when the file changed.

    The file belongs to the spec folder, not to the repository: lines a person added stay, and
    a line is only ever appended, never removed or reordered.
    """
    path = base / ".gitignore"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    have = {line.strip() for line in text.splitlines()}
    missing = [line for line in spec_ignore_lines() if line not in have]
    if not missing:
        return False
    if text and not text.endswith("\n"):
        text += "\n"
    if SPEC_IGNORE_HEADER not in have:
        text += ("\n" if text else "") + SPEC_IGNORE_HEADER + "\n"
    text += "\n".join(missing) + "\n"
    base.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return True
