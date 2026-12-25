"""Do the files and folders that a product file names exist in the repository?

`AGENTS.md`, `docs/architecture.md` and the conventions name paths in code marks and in links.
This module reads them and compares them with what a fresh clone holds: a file git ignores and
an empty folder are not there. It only looks at names. It opens no file it was not given, and it
changes nothing.
"""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

SKIP = {".git", "node_modules", "dist", "build", "target", "vendor", "venv", ".venv", "__pycache__"}
_FENCE = re.compile(r"^(```|~~~).*?^\1[^\n]*$", re.M | re.S)
_MARK = re.compile(r"`([^`\n]+)`")
_LINK = re.compile(r"\]\(([^()\s]+)\)")
_NAME = re.compile(r"[\w.@<>*+-]+")
_FILE = re.compile(r"\.[A-Za-z][A-Za-z0-9]{0,9}$")
_DOCUMENT = re.compile(r"(?:^|/)(?:[\w-]+\.md|Makefile)$")


@dataclass(frozen=True)
class Named:
    """One path a file names. `kind`: `document` (a file to read), `path`, or `pattern`."""

    text: str
    kind: str


@dataclass(frozen=True)
class Problem:
    text: str
    why: str
    # True when the path can still come with the code of the app.
    later: bool = False


def _kind(token: str) -> str:
    """What a text in code marks is; empty when it is no path of the repository."""
    if token.startswith(("/", "-", "~", "@")) or "//" in token:
        return ""
    parts = token.rstrip("/").split("/")
    if not all(p in (".", "..") or _NAME.fullmatch(p) for p in parts):
        return ""
    plain = re.sub(r"<[^<>]*>|[*./]", "", token)
    if not plain:
        return ""  # `<app>/` and `**/*`: nothing to compare with
    if "*" in token or "<" in token:
        shaped = "/" in token or ("*" in token and _FILE.search(token))
        return "pattern" if shaped else ""
    if _DOCUMENT.search(token):
        return "document"
    if token.endswith("/") or ("/" in token and _FILE.search(token)):
        return "path"
    return ""


def named(text: str) -> list[Named]:
    """The paths a Markdown text names, each once. Code blocks hold samples, so they are left
    out, and so is a text with a space: that is a command."""
    text = _FENCE.sub("", text)
    out: list[Named] = []
    for token in _MARK.findall(text):
        kind = _kind(token.strip())
        if kind:
            out.append(Named(token.strip().removeprefix("./"), kind))
    return list(dict.fromkeys(out))


def links(text: str) -> list[str]:
    """The files a Markdown text links to in the same repository, without the heading."""
    found = (href.split("#")[0] for href in _LINK.findall(_FENCE.sub("", text)))
    return list(dict.fromkeys(h for h in found if h and ":" not in h and not h.startswith("/")))


def _fits(real: list[str], said: list[str], whole: bool) -> bool:
    """The parts of a real path against those a file writes. `whole`: every written part is met."""
    if not said:
        return True
    if not real:
        return not whole
    if re.fullmatch(r"<[^<>]*>", said[0]):
        # `<group>` stands for one or more folders; a longer one counts only with the rest met.
        return _fits(real[1:], said[1:], whole) or any(
            _fits(real[n:], said[1:], True) for n in range(2, len(real) + 1)
        )
    words = re.split(r"(<[^<>]*>)", said[0])
    shape = "".join(".+" if w.startswith("<") else re.escape(w) for w in words)
    return bool(re.fullmatch(shape, real[0])) and _fits(real[1:], said[1:], whole)


def overlap(folder: str, name: str) -> bool:
    """True when `name`, as a file writes it, is `folder`, a folder above it or one below it."""
    return _fits(folder.strip("/").split("/"), name.strip("/").split("/"), False)


def covers(name: str, path: str) -> bool:
    """True when `name`, as a file writes it, is `path` or a folder that holds it."""
    if name.strip("/") == path.strip("/"):
        return True
    return name.endswith("/") and _fits(
        path.strip("/").split("/"), name.strip("/").split("/"), True
    )


# ------------------------------------------------------------------------- what is there


def _git(folder: Path, *argv: str) -> str | None:
    try:
        done = subprocess.run(
            ["git", "-C", str(folder), *argv],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


class Repo:
    """The files and folders of a repository as a fresh clone has them, relative to its top."""

    def __init__(self, folder: Path):
        top = _git(folder, "rev-parse", "--show-toplevel")
        self.git = bool(top and top.strip())
        self.top = Path(top.strip()).resolve() if top and top.strip() else folder.resolve()
        self.files = set(self._listed(self.top) if self.git else self._walked(self.top))
        self.folders = {
            parent.as_posix() for name in self.files for parent in Path(name).parents
        } | {"."}

    def _listed(self, top: Path) -> list[str]:
        out = []
        shown = _git(top, "ls-files", "-z", "--cached", "--others", "--exclude-standard") or ""
        for name in shown.split("\0"):
            at = top / name
            if not name or not os.path.lexists(at):
                continue
            if at.is_dir() and not at.is_symlink():  # a git submodule, or a repository inside
                out += [f"{name.rstrip('/')}/{below}" for below in self._listed(at)]
            else:
                out.append(name)
        return out

    def _walked(self, top: Path) -> list[str]:
        out = []
        for at, folders, files in os.walk(top):
            folders[:] = [f for f in folders if f not in SKIP]
            out += [(Path(at) / f).relative_to(top).as_posix() for f in files]
        return out

    def place(self, base: Path, path: str) -> str | None:
        """`path`, written from the folder `base`, as a path from the top; None when it leaves
        the repository."""
        full = Path(os.path.normpath(base.resolve() / path))
        try:
            return full.relative_to(self.top).as_posix()
        except ValueError:
            return None

    def why_missing(self, place: str) -> str:
        """Empty when a file or a folder is there; else the reason it is not."""
        if place in self.files or place in self.folders:
            return ""
        other = next(
            (n for n in sorted(self.files | self.folders) if n.lower() == place.lower()), None
        )
        if other:
            return f"which is written {other} in the repository"
        if self.git and _git(self.top, "check-ignore", "-q", "--", place) is not None:
            return "which git ignores, so a fresh clone does not have it"
        return "which does not exist"

    def matches(self, base: Path, pattern: str) -> bool:
        """True when a file or a folder below `base` fits. `<name>` stands for one or more
        folders, `*` for any part of one name."""
        start = self.place(base, ".")
        prefix = "" if start in (None, ".") else f"{start}/"
        words = re.split(r"(<[^<>]*>|\*+)", pattern.strip("/"))
        shape = "".join(
            ".+" if w.startswith("<") else "[^/]*" if w.startswith("*") else re.escape(w)
            for w in words
        )
        # A bare `*.test.ts` means anywhere below; a path starts at the folder itself.
        lead = "" if "/" in pattern else "(?:.*/)?"
        fits = re.compile(re.escape(prefix) + lead + shape)
        pool = self.folders if pattern.endswith("/") else self.files
        return any(fits.fullmatch(name) for name in pool)


def problems(
    repo: Repo, base: Path, text: str, *, at: Path | None = None, documents: bool = False
) -> list[Problem]:
    """What the text of one file names and the repository does not have.

    Paths in code marks start at `base`, the folder of the app; a link starts at the file's own
    folder (`at`), and so may the name of a file to read. `documents`: only files to read
    count, because the other paths of a conventions file are examples."""
    wanted = [(base, item) for item in named(text) if item.kind == "document" or not documents]
    wanted += [(at or base, Named(href, "document")) for href in links(text)]
    out: list[Problem] = []
    for start, item in wanted:
        if item.kind == "pattern":
            if not repo.matches(start, item.text):
                out.append(Problem(item.text, "but nothing in the repository fits it", True))
            continue
        place = repo.place(start, item.text)
        if place is None:
            out.append(Problem(item.text, "which is outside this repository"))
            continue
        why = repo.why_missing(place)
        beside = repo.place(at, item.text) if at and item.kind == "document" else None
        if why and not (beside and not repo.why_missing(beside)):
            out.append(Problem(item.text, why, item.kind == "path"))
    return list(dict.fromkeys(out))
