"""Append-only log of every external write: an intent before the call, a result after it.

An intent line without a matching result means a call may or may not have landed, so the
next run must check the remote state before doing anything else.
"""

from __future__ import annotations

import hashlib
import os
import re
import secrets
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

# Only these skills write outside the project; only their lines mean "may not have landed".
REMOTE_SKILLS = frozenset({"sw-ship"})


def utc_stamp(now: datetime | None = None) -> str:
    moment = now or datetime.now(timezone.utc)
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_run_id() -> str:
    return secrets.token_hex(2)


def _clean(value: object) -> str:
    return " ".join(str(value).replace("|", "/").split())


def _append(path: Path, fields: list[object]) -> None:
    line = " | ".join(_clean(f) for f in fields) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, line.encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)


def intent(
    path: str | Path,
    run: str,
    op: int,
    skill: str,
    action: str,
    target: str,
    *detail: object,
    now: datetime | None = None,
) -> None:
    """Record what is about to happen. Call this before the external request is sent."""
    _append(
        Path(path),
        [utc_stamp(now), "INTENT", f"run={run}", f"op={op}", skill, action, target, *detail],
    )


def result(
    path: str | Path,
    run: str,
    op: int,
    outcome: str,
    *detail: object,
    now: datetime | None = None,
) -> None:
    """Record how the operation ended; outcome is 'ok' or 'error'."""
    _append(Path(path), [utc_stamp(now), "RESULT", f"run={run}", f"op={op}", outcome, *detail])


@dataclass
class Entry:
    stamp: str
    kind: str
    run: str
    op: int
    fields: list[str]


def _entry(line: str) -> Entry | None:
    parts = [p.strip() for p in line.split(" | ")]
    if len(parts) < 4 or parts[1] not in ("INTENT", "RESULT"):
        return None
    if not (parts[2].startswith("run=") and parts[3].startswith("op=")):
        return None
    try:
        op = int(parts[3][3:])
    except ValueError:
        return None
    return Entry(parts[0], parts[1], parts[2][4:], op, parts[4:])


def read(path: str | Path) -> list[Entry]:
    target = Path(path)
    if not target.exists():
        return []
    lines = target.read_text(encoding="utf-8").splitlines()
    return [entry for entry in map(_entry, lines) if entry]


def without_failed(text: str) -> str:
    """The log text minus both lines of every operation that ended in `error`.

    A failed local write is undone, so the IDs its lines name were never allocated. A result
    closes the latest open intent with its run and op, because run ids are short and can repeat.
    """
    lines = text.splitlines()
    pending: dict[tuple[str, int], int] = {}
    failed: set[int] = set()
    for number, line in enumerate(lines):
        entry = _entry(line)
        if entry is None:
            continue
        key = (entry.run, entry.op)
        if entry.kind == "INTENT":
            pending[key] = number
        elif key in pending:
            start = pending.pop(key)
            if entry.fields[:1] == ["error"]:
                failed.update((start, number))
    return "\n".join(line for number, line in enumerate(lines) if number not in failed)


def unfinished(path: str | Path) -> list[Entry]:
    """Intents that never received a result."""
    entries = read(path)
    done = {(e.run, e.op) for e in entries if e.kind == "RESULT"}
    return [e for e in entries if e.kind == "INTENT" and (e.run, e.op) not in done]


def uncertain(path: str | Path, skills: frozenset[str] = REMOTE_SKILLS) -> list[Entry]:
    """Remote intents with no result, or that ended in error: state that needs recovery."""
    entries = read(path)
    remote = {
        (e.run, e.op)
        for e in entries
        if e.kind == "INTENT" and e.fields[:1] and e.fields[0] in skills
    }
    done = {(e.run, e.op) for e in entries if e.kind == "RESULT"}
    failed = [
        e
        for e in entries
        if e.kind == "RESULT" and (e.run, e.op) in remote and e.fields[:1] == ["error"]
    ]
    return [e for e in entries if e.kind == "INTENT" and (e.run, e.op) in remote - done] + failed


def bytes_hash(data: bytes) -> str:
    """Short content hash of file bytes; line-ending changes do not count."""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()[:12]


def file_hash(path: Path) -> str:
    """Short content hash for logged files; line-ending changes do not count."""
    return bytes_hash(path.read_bytes())


class Operation:
    """Collects the files one logged operation wrote, so the result can hash them."""

    def __init__(self, log: Path) -> None:
        self.base = log.parent.parent
        self.files: list[Path] = []
        self.gone: list[str] = []

    def wrote(self, *paths: Path) -> None:
        self.files.extend(paths)

    def moved_away(self, *names: str) -> None:
        """Project-relative names of logged files this operation moved elsewhere on purpose."""
        self.gone.extend(names)


@contextmanager
def operation(
    path: str | Path,
    skill: str,
    action: str,
    target: str,
    *detail: object,
    now: datetime | None = None,
) -> Iterator[Operation]:
    """Log one local write: an intent first, then a result that is always written.

    Call `op.wrote(file)` for each file written; the result carries `file=<path>@<hash>` so a later
    edit made outside the scripts can be told apart. An exception ends the operation with `error`
    and is re-raised, so an intent never dangles.
    """
    log = Path(path)
    run = new_run_id()
    intent(log, run, 1, skill, action, target, *detail, now=now)
    op = Operation(log)
    try:
        yield op
    except BaseException as exc:
        result(log, run, 1, "error", type(exc).__name__, str(exc), now=now)
        raise
    written = []
    for file in dict.fromkeys(op.files):
        if file.is_file():
            rel = (
                file.relative_to(op.base).as_posix() if file.is_relative_to(op.base) else file.name
            )
            written.append(f"file={rel}@{file_hash(file)}")
    written += [f"gone={name}" for name in dict.fromkeys(op.gone)]
    result(log, run, 1, "ok", *written, now=now)


# Shared state several tools rewrite, and files a worker (not a script) owns, are not judged.
SHARED_STATE = frozenset(
    {
        ".metadata/id-registry.md",
        ".metadata/rtm.md",
        ".metadata/asset-registry.md",
        "project.yaml",
        "stack.yaml",
    }
)
WORKER_OWNED = ("analysis/candidates/",)
# A change request is created by a script and then filled in by hand.
_CHANGE = re.compile(r"(?:.*/)?changes/(?:.*/)?CR-\d")


def logged_files(path: str | Path) -> dict[str, str]:
    """Each file a logged operation wrote, with the hash of its last logged write.

    A file an operation moved away on purpose (`gone=`, a move to another group) leaves the set.
    """
    last: dict[str, str] = {}
    for entry in read(Path(path)):
        if entry.kind != "RESULT" or entry.fields[:1] != ["ok"]:
            continue
        for item in entry.fields[1:]:
            if item.startswith("gone="):
                last.pop(item[5:], None)
        for item in entry.fields[1:]:
            if item.startswith("file=") and "@" in item:
                name, digest = item[5:].rsplit("@", 1)
                last[name] = digest
    return last


def drift(path: str | Path) -> list[str]:
    """Logged files whose content changed after their last logged write (or that vanished).

    Only files that a logged operation wrote are judged; everything else is unknown, not drift.
    The registry, trace matrix and worker-owned candidate files are rewritten by several parties.
    """
    log = Path(path)
    base = log.parent.parent
    last = logged_files(log)
    found = []
    for name, digest in sorted(last.items()):
        if name in SHARED_STATE or name.startswith(WORKER_OWNED) or _CHANGE.match(name):
            continue
        if name.endswith("/.gitkeep"):  # it goes when the first file of its folder comes
            continue
        target = base / name
        if not target.is_file():
            found.append(f"{name} is gone since its last logged write")
        elif file_hash(target) != digest:
            found.append(f"{name} changed outside a logged write")
    return found


@dataclass
class Write:
    """One logged write of one file: who wrote it, in which operation, and what it held."""

    skill: str
    run: str
    op: int
    digest: str
    stamp: str


def writes(path: str | Path) -> dict[str, list[Write]]:
    """Every file a logged operation wrote, each with its writes in log order.

    Only an operation that ended `ok` counts, under the skill its intent names. A result closes
    the latest open intent with its run and op (run ids are short and can repeat). A file an
    operation moved away on purpose (`gone=`) gets a write with an empty digest: it holds nothing.
    """
    open_by: dict[tuple[str, int], str] = {}
    found: dict[str, list[Write]] = {}
    for entry in read(Path(path)):
        key = (entry.run, entry.op)
        if entry.kind == "INTENT":
            open_by[key] = entry.fields[0] if entry.fields else ""
            continue
        skill = open_by.pop(key, None)
        if skill is None or entry.fields[:1] != ["ok"]:
            continue
        for item in entry.fields[1:]:
            if item.startswith("gone="):
                found.setdefault(item[5:], []).append(
                    Write(skill, entry.run, entry.op, "", entry.stamp)
                )
        for item in entry.fields[1:]:
            if item.startswith("file=") and "@" in item:
                name, digest = item[5:].rsplit("@", 1)
                found.setdefault(name, []).append(
                    Write(skill, entry.run, entry.op, digest, entry.stamp)
                )
    return found
