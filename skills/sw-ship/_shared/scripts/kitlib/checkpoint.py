"""Commit what a command changed in the spec folder, and push when the repository has a remote.

Run once at the end of a skill command, after its own maintenance (graph, lint, data export). It
stages only the project's spec files that this command wrote, so a person's other work in the same
repository is neither committed nor reordered, and it never forces, never skips a hook and never
rewrites history. A failure is reported in words; the files stay as they are.

Which files are this command's comes from the write log (kitlib/writelog.py): the files its own
operations wrote since they were last committed, plus the files it names (`claim`). The last step
of a skill (`station`, `in_hand`) also takes the files of the items it worked on, written by hand
or not, and the project's settings. A changed file outside that is left alone (another role's
work, a person's edit) and reported as left.
A file it did write that also holds something else (another role wrote it too, or it was edited
after the logged write) cannot be split in a commit: nothing is committed and the files are named.
At the last step of a skill only that file stays behind, named, and the rest is committed.
`everything` stages every spec change, as before.

The manifest key ``checkpoint`` sets how far it goes: ``push`` (the default), ``commit`` or
``off``. A folder outside git is left alone.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from kitlib import (
    activity,
    chain,
    frontmatter,
    fsio,
    history,
    markdown,
    miniyaml,
    paths,
    workspace,
    writelog,
)

MODES = ("off", "commit", "push")
DEFAULT_MODE = "push"
KEY = "checkpoint"


def _pattern(rel: str, folder: bool = False) -> str:
    """`a/b/c` -> `a/b/[c]` (plus `/**` for a folder, or its files are still staged).

    Git refuses an exclude pathspec that literally names an ignored path ("paths are ignored by
    one of your .gitignore files"), and these paths are ignored. The bracket makes it a glob
    that matches the same path and is never refused.
    """
    head, _, last = rel.rpartition("/")
    return f"{head + '/' if head else ''}[{last[0]}]{last[1:]}" + ("/**" if folder else "")


# Generated files are rebuilt from the spec on demand and run-time files only matter while a
# command runs, so committing either would only add noise. Truth stays flat in `.metadata/`.
DERIVED = (
    _pattern(paths.GENERATED, folder=True),
    _pattern(paths.RUN, folder=True),
    # Hand-off files a script writes again on demand: prompts, review pack, reviewer brief.
    # These already hold a wildcard, so they are globs and need no bracket.
    *(f"{folder}/**" for folder in paths.REGENERATED),
    *paths.REGENERATED_FILES,
)

# Files every writing script appends to, whoever wrote: they go with the files they describe.
BOOKKEEPING = frozenset(
    {
        paths.WRITE_LOG,
        activity.LOG,
        activity.ATTRIBUTES,
        history.ATTRIBUTES,
        history.MARKER,
    }
)

# Settings and starter files the kit's scripts write: they go with whatever skill finishes next.
SETTINGS = frozenset(
    {
        workspace.FLAT_MANIFEST,
        workspace.PROGRAM_MANIFEST,
        "stack.yaml",
        paths.GUIDE_NAME,
        ".gitignore",
    }
)
# The folders one skill fills outside a feature: what was given, understood, designed, decided.
FOLDERS = {
    "sw-craft": (
        f"{paths.INPUTS}/",
        f"{paths.ANALYSIS}/",
        f"{paths.DESIGN_SET}/",
        f"{paths.RECORDS}/",
    ),
    "sw-start": (f"{paths.WORK}/{paths.FOUNDATION_GROUP}/", f"{paths.INPUTS}/"),
}

BUSY = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")
SUBJECT_MAX = 72
PUSH_SECONDS = 60


@dataclass
class Result:
    #: off, no-repo, nothing, committed, busy, blocked
    status: str
    detail: str = ""
    commit: str = ""
    #: True pushed, False push failed, None not attempted
    pushed: bool | None = None
    where: str = ""
    #: changed spec files this command did not write; left as they are
    left: list[str] = field(default_factory=list)
    #: files of this command that also hold another role's change; left when the rest is committed
    mixed: list[str] = field(default_factory=list)

    @property
    def exit_code(self) -> int:
        if self.status == "blocked" or self.status == "busy":
            return 3
        if self.status == "committed" and self.pushed is False:
            return 4
        return 0

    def line(self) -> str:
        if self.status == "committed":
            tail = {True: f"pushed to {self.where}", False: f"push failed: {self.detail}"}.get(
                self.pushed, self.detail or "no remote"
            )
            return f"checkpoint: committed {self.commit} · {tail}{self._left()}"
        return (
            f"checkpoint: {self.status}"
            + (f" · {self.detail}" if self.detail else "")
            + (self._left())
        )

    def _left(self) -> str:
        told = ""
        for names, why in (
            (self.mixed, "holds another role's change too, that role's finish takes it"),
            (self.left, "not written by this command"),
        ):
            if names:
                shown = ", ".join(names[:3]) + (" …" if len(names) > 3 else "")
                told += f" · left uncommitted ({why}): {shown}"
        return told


def mode_of(manifest: dict) -> str | None:
    value = manifest.get(KEY)
    return str(value) if value in MODES else None


def mode_for(root: Path, scope: str | None) -> str:
    """The project's setting, else the program's, else the default."""
    manifests = []
    if scope:
        manifests.append(workspace.scope_dir(root, scope) / workspace.FLAT_MANIFEST)
    manifests.append(root / workspace.PROGRAM_MANIFEST)
    manifests.append(root / workspace.FLAT_MANIFEST)
    for path in manifests:
        if path.is_file():
            found = mode_of(workspace.load(path))
            if found:
                return found
    return DEFAULT_MODE


def set_mode(root: Path, scope: str | None, value: str) -> str:
    if value not in MODES:
        raise workspace.WorkspaceError(f"{KEY} must be one of {list(MODES)}")
    if scope:
        path = workspace.scope_dir(root, scope) / workspace.FLAT_MANIFEST
    else:
        path = root / (
            workspace.PROGRAM_MANIFEST
            if (root / workspace.PROGRAM_MANIFEST).is_file()
            else workspace.FLAT_MANIFEST
        )
    data = workspace.load(path)
    data[KEY] = value
    fsio.atomic_write(path, miniyaml.dumps(data))
    return value


def _git(top: Path, *args: str, seconds: int = 30) -> subprocess.CompletedProcess[str]:
    exe = shutil.which("git")
    if exe is None:
        return subprocess.CompletedProcess(args, 127, "", "git is not installed")
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    try:
        return subprocess.run(
            [exe, "-C", str(top), *args],
            capture_output=True,
            text=True,
            timeout=seconds,
            check=False,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(args, 124, "", f"timed out after {seconds}s")
    except OSError as exc:
        return subprocess.CompletedProcess(args, 126, "", str(exc))


def _reason(done: subprocess.CompletedProcess[str]) -> str:
    lines = [ln.strip() for ln in (done.stderr or done.stdout or "").splitlines() if ln.strip()]
    useful = [ln for ln in lines if not ln.startswith(("hint:", "To "))]
    return (useful or lines or [f"git exited {done.returncode}"])[-1][:200]


def _top(folder: Path) -> Path | None:
    done = _git(folder, "rev-parse", "--show-toplevel")
    return Path(done.stdout.strip()).resolve() if done.returncode == 0 else None


def _paths(top: Path, root: Path, scope: str | None) -> list[str]:
    """Pathspecs, relative to the repository, for the project and its manifests."""
    base = workspace.scope_dir(root, scope) if scope else root
    wanted = [base]
    if scope and (root / workspace.PROGRAM_MANIFEST).is_file():
        shared = (workspace.PROGRAM_MANIFEST, paths.GUIDE_NAME, ".gitignore")
        wanted += [root / name for name in shared]
    specs = [str(p.resolve().relative_to(top)) or "." for p in wanted if p.exists()]
    prefix = str(base.resolve().relative_to(top))
    skip = [f":(exclude,glob){(prefix + '/' if prefix != '.' else '')}{d}" for d in DERIVED]
    return [*specs, *skip]


def _busy(top: Path) -> str | None:
    done = _git(top, "rev-parse", "--git-dir")
    if done.returncode != 0:
        return None
    gitdir = Path(done.stdout.strip())
    gitdir = gitdir if gitdir.is_absolute() else top / gitdir
    return next((name for name in BUSY if (gitdir / name).exists()), None)


def _subject(skill: str, subject: str) -> str:
    """A Conventional Commits subject: spec files are documentation, the skill is the scope."""
    text = f"docs({skill}): {' '.join(subject.split())}".strip()
    return text if len(text) <= SUBJECT_MAX else text[: SUBJECT_MAX - 1].rstrip() + "…"


def _push(top: Path) -> tuple[bool | None, str, str]:
    branch = _git(top, "symbolic-ref", "--short", "-q", "HEAD")
    if branch.returncode != 0:
        return None, "detached HEAD, nothing pushed", ""
    name = branch.stdout.strip()
    upstream = _git(top, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if upstream.returncode == 0:
        target = upstream.stdout.strip()
        done = _git(top, "push", seconds=PUSH_SECONDS)
    else:
        remotes = _git(top, "remote").stdout.split()
        if not remotes:
            return None, "no remote", ""
        remote = "origin" if "origin" in remotes else remotes[0]
        target = f"{remote}/{name}"
        done = _git(top, "push", "-u", remote, name, seconds=PUSH_SECONDS)
    if done.returncode != 0:
        return False, _reason(done), target
    return True, "", target


def _catch_up(top: Path, names: list[str]) -> tuple[bool | None, str, str] | None:
    """After a refused push: when someone pushed first, rebase on theirs and push again.
    None when the branch did not move on the remote (the push failed for another reason).

    Only with a clean working tree (untracked files aside), so nothing of the person's own
    work in progress is moved. A rebase that clashes (the same lines changed on both sides,
    say two people claimed one task at once) is undone at once and reported; nothing is reset
    or forced.
    """
    upstream = _git(top, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if upstream.returncode != 0 or _git(top, "fetch", "-q", seconds=PUSH_SECONDS).returncode:
        return None
    ahead = _git(top, "rev-list", "--count", "HEAD..@{u}")
    if ahead.returncode != 0 or ahead.stdout.strip() in ("", "0"):
        return None  # refused for another reason: keep that reason
    dirty = _git(top, "status", "--porcelain", "--untracked-files=no")
    if dirty.returncode != 0:
        return False, _reason(dirty), ""
    if dirty.stdout.strip():
        why = "someone pushed first and the working tree has changes, so it was not rebased"
        theirs = _git(top, "diff", "--name-only", "HEAD...@{u}", "--", *names)
        touched = theirs.stdout.split() if theirs.returncode == 0 else []
        if touched:
            why += (
                f"; they changed {', '.join(touched[:3])} too: pull and check who holds those tasks"
            )
        return False, why + "; run git pull --rebase, then checkpoint.py commit", ""
    pulled = _git(top, "pull", "--rebase", "-q", seconds=PUSH_SECONDS)
    if pulled.returncode != 0:
        if _busy(top):
            _git(top, "rebase", "--abort")
        return (
            False,
            f"clash: someone pushed a change to the same lines first ({_reason(pulled)}); "
            "the rebase was undone and your commit stands locally: pull, see who holds the "
            "task, then plan another or ask them",
            "",
        )
    return _push(top)


def _changed(top: Path, specs: list[str]) -> subprocess.CompletedProcess[str]:
    """Every changed file (one line each, untracked files listed one by one, no rename pairing)."""
    return _git(top, "status", "--porcelain", "-z", "--no-renames", "-uall", "--", *specs)


def _changed_paths(done: subprocess.CompletedProcess[str]) -> list[str]:
    return sorted({entry[3:] for entry in done.stdout.split("\0") if len(entry) > 3})


def _head_bytes(top: Path, rel: str) -> bytes | None:
    """The file as the last commit holds it; None when it holds none."""
    exe = shutil.which("git")
    if exe is None:
        return None
    try:
        done = subprocess.run(
            [exe, "-C", str(top), "cat-file", "blob", f"HEAD:{rel}"],
            capture_output=True,
            timeout=30,
            check=False,
        )
    except (subprocess.TimeoutExpired, OSError):
        return None
    return done.stdout if done.returncode == 0 else None


def _head_digest(top: Path, rel: str) -> str | None:
    """The hash of the file as the last commit holds it; None when it holds none."""
    data = _head_bytes(top, rel)
    return None if data is None else writelog.bytes_hash(data)


def _progress_marks(text: str) -> dict[str, list[str]]:
    """Each task's progress lines (Status, Evidence, ...), as chain.py reads them."""
    body = text.replace("\r\n", "\n")
    lines = body.splitlines()
    marks: dict[str, list[str]] = {}
    for block in markdown.task_blocks(body).values():
        marks[block.id] = [
            line.rstrip() for line in lines[block.line : block.end] if chain._PROGRESS.match(line)
        ]
    return marks


def _dev_progress_inside(top: Path, name: str, absolute: Path) -> bool:
    """True when the progress lines of a feature's tasks differ from the last commit's.

    The write log hashes the file after the BA's write, so Dev progress recorded by hand before
    that write is inside the hash. The BA never writes a task's progress lines (chain.py leaves
    them out of its hashes), so a difference from the committed text on a task both hold is
    another role's work in the same file.
    """
    if not name.endswith((".tasks.md", ".feature.md")) or not absolute.is_file():
        return False
    old = _head_bytes(top, name)
    if old is None:
        return False
    try:
        before = _progress_marks(old.decode("utf-8"))
        after = _progress_marks(absolute.read_text(encoding="utf-8"))
    except (OSError, UnicodeError):
        return True
    return any(after.get(task) != marks for task, marks in before.items() if task in after)


def _pending(history_: list[writelog.Write], head: str | None) -> list[writelog.Write]:
    """The logged writes a commit does not hold yet: those after the one the last commit has."""
    for index in range(len(history_) - 1, -1, -1):
        if head is not None and history_[index].digest == head:
            return history_[index + 1 :]
    return history_


def _claimed(base: Path, items: list[str] | None) -> set[str]:
    found = set()
    for item in items or []:
        path = Path(item)
        path = path if path.is_absolute() else base / path
        try:
            found.add(path.resolve().relative_to(base).as_posix())
        except ValueError:
            raise ValueError(f"{item} is not inside the project's spec folder") from None
    return found


def _named(rel: str, items: set[str]) -> bool:
    """True when a path belongs to one of these items: its folder, or a file named after it."""
    return any(
        part == item or part.startswith((f"{item}.", f"{item}--"))
        for part in rel.split("/")
        for item in items
    )


def _others_items(base: Path) -> set[str]:
    """Items another agent or person noted as being worked on and has not finished."""
    mine = (activity.who(), activity.person(base)["user"])
    held = activity.open_items(base).items()
    return {item for who, items in held if who != mine for item in items}


def in_hand(base: Path, names: list[str], skill: str, items: list[str]) -> set[str]:
    """The changed files a skill's last step takes, logged or not (project-relative names).

    The files of the items it worked on, the records that affect them, the settings and starter
    files, and the skill's own folders outside a feature, except what another agent or person
    is working on right now."""
    bare = {item.split(":")[-1] for item in items}
    others = _others_items(base) - bare
    taken = set()
    for rel in names:
        file = base / rel
        if (
            rel in SETTINGS
            or rel in writelog.SHARED_STATE
            or file.name == ".gitkeep"
            or rel.startswith(f"{paths.META}/")
            or _named(rel, bare)
        ):
            taken.add(rel)
        elif rel.startswith(f"{paths.RECORDS}/") and file.is_file():
            fm = frontmatter.parse(file.read_text(encoding="utf-8")).fm or {}
            affects = {str(a).split(":")[-1] for a in fm.get("affects") or []}
            if affects & bare or (skill == "sw-craft" and not affects & others):
                taken.add(rel)
        elif rel.startswith(FOLDERS.get(skill, ())) and not _named(rel, others):
            taken.add(rel)
    return taken


def _rel(top: Path, base: Path, name: str) -> str | None:
    """The project-relative path of a repository-relative one; None outside the project."""
    try:
        return (top / name).resolve().relative_to(base).as_posix()
    except ValueError:
        return None


def _verdict(
    top: Path,
    base: Path,
    name: str,
    rel: str,
    writes: dict[str, list[writelog.Write]],
    skill: str,
    claimed: set[str],
    hand: set[str],
) -> str:
    """`owned`, `left` or `unproven` for one changed file (see `select`)."""
    if rel in hand:
        # The BA's last step never takes a build status it did not write.
        mixed = skill == "sw-craft" and _dev_progress_inside(top, name, (top / name).resolve())
        return "unproven" if mixed else "owned"
    pending = _pending(writes.get(rel, []), _head_digest(top, name))
    mine = [w for w in pending if w.skill == skill]
    others = [w for w in pending if w.skill != skill]
    if rel in writelog.SHARED_STATE or rel.startswith(writelog.WORKER_OWNED):
        # Several parties rewrite these by design; the command that wrote one takes it.
        return "owned" if mine else "left"
    if mine:
        absolute = (top / name).resolve()
        current = writelog.file_hash(absolute) if absolute.is_file() else ""
        if others or pending[-1].digest != current:
            return "unproven"
        return "unproven" if _dev_progress_inside(top, name, absolute) else "owned"
    if rel in claimed:
        return "unproven" if others else "owned"
    return "left"


def select(
    top: Path,
    base: Path,
    changed: list[str],
    skill: str,
    claim: list[str] | None = None,
    station: list[str] | None = None,
) -> tuple[list[str], list[str], list[str]]:
    """Split the changed files into (this command's, left alone, not provably this command's).

    A file is this command's when the write log shows an operation of `skill` wrote it and the
    file still holds exactly its last logged write, or when the command named it (`claim`) and
    no other skill logged a write of it since the last commit. A file the log shows only another
    skill writing, or nobody, is left. A file this command wrote that another skill also wrote,
    or that was edited after its last logged write, is not provable: a commit would take the
    other party's change along, so the caller stops.

    `station` (the items a skill's last step worked on, maybe none) also takes `in_hand`.

    The files every script appends to (the write log, the activity notes, a file's history) go
    with the files they describe: with this command's when it has any, else they stay unstaged
    and are not reported. A skill's last step also saves them when nothing else is changed.
    Names are relative to the repository.
    """
    writes = writelog.writes(base / paths.WRITE_LOG)
    claimed = _claimed(base, claim)
    rels = [rel for rel in (_rel(top, base, name) for name in changed) if rel is not None]
    hand = set() if station is None else in_hand(base, rels, skill, station)
    owned: list[str] = []
    left: list[str] = []
    unproven: list[str] = []
    notes: dict[str, str] = {}
    for name in changed:
        rel = _rel(top, base, name)
        if rel is None:
            # Outside the project: the program's own settings.
            (left if station is None else owned).append(name)
        elif rel in BOOKKEEPING or rel.endswith(history.SUFFIX):
            notes[rel] = name
        else:
            verdict = _verdict(top, base, name, rel, writes, skill, claimed, hand)
            {"owned": owned, "left": left, "unproven": unproven}[verdict].append(name)
    taken = {_rel(top, base, name) for name in owned}
    alone = station is not None and not left and not unproven
    for rel, name in notes.items():
        if rel.endswith(history.SUFFIX):
            ours = history.source_of(base / rel).relative_to(base).as_posix() in taken
        else:
            ours = bool(taken) or alone
        if ours:
            owned.append(name)
    return sorted(owned), sorted(left), sorted(unproven)


def commit(
    root: Path,
    scope: str | None,
    skill: str,
    subject: str,
    mode: str | None = None,
    claim: list[str] | None = None,
    everything: bool = False,
    sync: bool = False,
    station: list[str] | None = None,
) -> Result:
    """Commit the spec files this command wrote; push when the mode and the repository allow it.

    `sync`: when the push is refused because someone pushed first, rebase on theirs once and
    push again (`_catch_up`), so a claim or a result reaches the team at once.
    `station`: this is a skill's last step, for these items (`in_hand`)."""
    chosen = mode or mode_for(root, scope)
    if chosen == "off":
        return Result("off", "set with: checkpoint.py mode --set commit")
    top = _top(root)
    if top is None:
        return Result("no-repo", "the spec folder is not in a git repository")
    action = _busy(top)
    if action:
        return Result("busy", f"{action} is in progress; finish it, then run checkpoint again")
    specs = _paths(top, root, scope)
    changed = _changed(top, specs)
    if changed.returncode != 0:
        return Result("blocked", _reason(changed))
    names = _changed_paths(changed)
    if not names:
        return Result("nothing", "no spec file changed")
    left: list[str] = []
    mixed: list[str] = []
    if everything:
        pathspec = specs
    else:
        base = (workspace.scope_dir(root, scope) if scope else root).resolve()
        owned, left, unproven = select(top, base, names, skill, claim, station)
        if station is not None and owned:
            mixed, unproven = unproven, []
        if unproven:
            return Result(
                "blocked",
                "cannot tell which part of "
                + ", ".join(unproven[:3])
                + (" …" if len(unproven) > 3 else "")
                + f" {skill} wrote: another role or a hand edit changed it too. Nothing was "
                "committed; split or review the change, then commit with --all or name the "
                "file with --path once it holds only this command's work",
                left=left,
            )
        if not owned:
            return Result(
                "nothing",
                "no changed spec file was written by this command"
                + (" (name hand-written files with --path, or use --all)" if left else ""),
                left=left,
            )
        pathspec = [f":(literal){name}" for name in owned]
    added = _git(top, "add", "-A", "--", *pathspec)
    if added.returncode != 0:
        return Result("blocked", _reason(added), left=left, mixed=mixed)
    done = _git(top, "commit", "-q", "-m", _subject(skill, subject), "--", *pathspec)
    if done.returncode != 0:
        return Result("blocked", _reason(done), left=left, mixed=mixed)
    sha = _git(top, "rev-parse", "--short", "HEAD").stdout.strip()
    if chosen != "push":
        return Result("committed", "push is off", sha, left=left, mixed=mixed)
    pushed, detail, where = _push(top)
    if pushed is False and sync:
        names = [p.removeprefix(":(literal)") for p in pathspec if not p.startswith(":(exclude")]
        caught = _catch_up(top, names)
        if caught is not None:
            pushed, detail, again = caught
            where = again or where
            sha = _git(top, "rev-parse", "--short", "HEAD").stdout.strip() or sha
    return Result("committed", detail, sha, pushed, where, left, mixed)
