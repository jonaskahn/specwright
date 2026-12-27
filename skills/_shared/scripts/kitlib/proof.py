"""Which named test proves each acceptance criterion.

    forge.py session end FEAT-001/1 … --proof "AC-001-1=tests/test_refund.py::test_day_9"

In the `agents` audience (kitlib/audience.py, test_proof) a criterion counts as built only with
the test that shows it: the file, from the repository root, and the test's name as the file
writes it. Both are looked up, so a made-up name is refused. The names are kept at the end of the
task's `Evidence:` line, which no hash reads.

A criterion needs its test when the last task that traces to it is done. The foundation and the
skeletons need none (their criteria are about the tools, and the gate runs those), nor does a
plan whose Verify section names no test command.
"""

from __future__ import annotations

import re
from pathlib import Path

from kitlib import (
    audience,
    changes,
    frontmatter,
    groups,
    ids,
    landing,
    markdown,
    paths,
    verify,
    workspace,
)

MARK = " · proof: "
_GIVEN = re.compile(r"^(AC-\d{3,}-\d+)\s*=\s*(\S.*?)::(\S.*)$")
_KEPT = re.compile(r"(AC-\d{3,}-\d+)=(.+?)(?=; AC-\d{3,}-\d+=|$)")


def parse(values: list[str] | None) -> dict[str, str]:
    """`["AC-001-1=tests/a.py::test_b"]` → {"AC-001-1": "tests/a.py::test_b"}."""
    out: dict[str, str] = {}
    for raw in values or []:
        match = _GIVEN.match(" ".join(raw.split()))
        if match is None:
            raise ValueError(f'--proof takes "AC-NNN-N=<test file>::<test name>": {raw}')
        out[match.group(1)] = f"{match.group(2)}::{match.group(3)}"
    return out


def wanted(base: Path, feat: str, plan) -> bool:
    """Whether the criteria of this feature need a named test."""
    if not audience.profile(base)["test_proof"]:
        return False
    if groups.of(base, feat) == paths.FOUNDATION_GROUP:
        return False
    return not verify.has_section(plan) or "test" in verify.needed(plan, "task")


def due(section, blocks: dict, finishing: set[str]) -> list[str]:
    """The criteria whose last open task is among `finishing`."""
    covers: dict[str, list[str]] = {ac: [] for ac in markdown.ac_blocks(section)}
    for tid, block in blocks.items():
        for ref in ids.find_refs(block.field_line("Traces to")):
            if ref.id in covers:
                covers[ref.id].append(tid)
    closed = finishing | {t for t, b in blocks.items() if markdown.task_progress(b) == "done"}
    return [ac for ac, tids in covers.items() if set(tids) & finishing and set(tids) <= closed]


def of_change(base: Path, feat: str, cr: str, finishing: set[str]) -> list[str]:
    """The criteria a change request changes or adds, under the ID each will have, once
    `finishing` are its last open tasks."""
    blocks = changes.task_blocks(base, feat, cr)
    if any(markdown.task_progress(b) != "done" for t, b in blocks.items() if t not in finishing):
        return []
    rows = changes.story_rows(base, feat, cr)
    text = paths.cr_file(base, feat, cr).read_text(encoding="utf-8")
    delta = changes.criteria(frontmatter.parse(text).body)
    out: list[str] = []
    for story in dict.fromkeys(changes.to_build(base, feat, cr).values()):
        out += [t for r in rows if r.feat == story and r.action == "change" for t in r.targets]
        body = landing.story_body(base, story)
        out += landing.rewrite(body, story, rows, delta, cr).added.values()
    return [ac for ac in dict.fromkeys(out) if ac.startswith("AC-")]


def recorded(blocks: dict) -> dict[str, str]:
    """The tests the tasks already name in their Evidence lines."""
    out: dict[str, str] = {}
    for block in blocks.values():
        _, mark, kept = (block.field_line("Evidence") or "").partition(MARK)
        out.update(_KEPT.findall(kept) if mark else [])
    return out


def findings(root: Path, needed: list[str], have: dict[str, str], given: dict[str, str]) -> list:
    """Why the criteria are not proven: one without a test, or a test that is not in its file."""
    out = [
        f'{ac}: name the test that proves it, --proof "{ac}=<test file>::<test name>"'
        for ac in needed
        if ac not in have and ac not in given
    ]
    repo = workspace.code_repo_root(root) or root.parent
    for ac, test in given.items():
        name, *parts = test.split("::")
        path = repo / name
        if not path.is_file():
            out.append(f"{ac}: no file {name} in the repository (write the path from its root)")
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        lost = [part for part in parts if re.sub(r"\[.*\]$", "", part) not in text]
        out += [f"{ac}: {name} holds no test named {part}" for part in lost]
    return out


def add(evidence: str, tests: dict[str, str]) -> str:
    """The evidence line with the tests that go with it."""
    named = "; ".join(f"{ac}={test}" for ac, test in tests.items())
    return f"{evidence.strip()}{MARK}{named}" if named else evidence.strip()


def flags(needed: list[str]) -> str:
    """The `--proof` part of the End command: one per criterion, for the builder to fill."""
    return "".join(f' --proof "{ac}=<test file>::<test name>"' for ac in needed)
