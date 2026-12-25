"""What in this repository uses a file: a CI job, a script, another agent file, a link to one of
its headings.

A file that others read can not change freely. This finds only what names the file inside the
repository, so another repository, a docs site or a person stays unseen.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from kitlib import repopaths

MAX_BYTES = 400_000
# History, locks and the spec folder name files without using them.
_QUIET = re.compile(
    r"(?:^|/)(?:\.specwright/|CHANGELOG|HISTORY|[\w.-]*lock(?:file)?(?:\.\w+)?$|[\w-]+\.lock$"
    r"|go\.sum$|package-lock\.json$)",
    re.I,
)


def _candidates(repo: repopaths.Repo, name: str) -> list[str]:
    """The files whose text holds the name, by git when it can."""
    found = repopaths._git(repo.top, "grep", "-lIF", "--untracked", "-z", "-e", name)
    if found is not None:
        hits = [f for f in found.split("\0") if f in repo.files]
    elif repo.git:
        hits = []  # git grep says "nothing found" with an error code
    else:
        hits = [f for f in repo.files if _holds(repo.top / f, name)]
    return sorted(f for f in hits if not _QUIET.search(f))


def _holds(path: Path, name: str) -> bool:
    try:
        return path.stat().st_size <= MAX_BYTES and name.encode() in path.read_bytes()
    except OSError:
        return False


def look(folder: Path, names: list[str]) -> dict[str, dict[str, list[str]]]:
    """For each file, given from `folder`: `by`, the files that use it, and `headings`, the
    parts of it others link to. Files nothing uses are left out."""
    repo = repopaths.Repo(folder)
    out: dict[str, dict[str, list[str]]] = {}
    for name in names:
        place = repo.place(folder, name)
        if place is None:
            continue
        base = Path(place).name
        token = re.compile(rf"(?<![\w.-])((?:[\w.@-]+/)*{re.escape(base)})(#[\w-]+)?(?![\w-]|\.\w)")
        by: list[str] = []
        headings: list[str] = []
        for user in _candidates(repo, base):
            if user == place or (repo.top / user).is_symlink():
                continue
            text = (repo.top / user).read_text(encoding="utf-8", errors="replace")
            here = os.path.dirname(user)
            for said, heading in token.findall(text):
                # A path is written from the top of the repository or from the file's own folder.
                if place in (os.path.normpath(said), os.path.normpath(os.path.join(here, said))):
                    by.append(user)
                    headings += [heading] if heading else []
        for other in sorted(repo.files):
            at = repo.top / other
            if at.is_symlink() and other != place:
                target = os.path.normpath(os.path.join(os.path.dirname(other), os.readlink(at)))
                by += [other] if target == place else []
        if by:
            out[name] = {
                "by": list(dict.fromkeys(by)),
                "headings": list(dict.fromkeys(headings)),
            }
    return out
