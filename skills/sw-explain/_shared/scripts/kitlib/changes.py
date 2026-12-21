"""Nested change requests: a change to a feature whose building began.

A feature that is touched (a task started, or the feature `in-development`, `done` or `shipped`)
does not change in place and does not get a sibling feature. `record.py change --of FEAT-NNN`
opens a *nested CR* inside it:

    work/<group>/FEAT-001/changes/CR-001/
        CR-001.md             the change request: Delta, Delta criteria, Must not change
        CR-001.tasks.md       its tasks (written after the CR is accepted, confirmed after that)
        plans/CR-001.plan.md  its plan (written after the tasks are confirmed)

The feature keeps its ID. Its own feature, tasks and plans are immutable: the CR never edits them,
and the scripts that could (kitlib/increment.py `guard`) still refuse. The CR runs its own short
chain with its own hashes, in this order and each step stale as soon as the one above it changes:

    accept   `accepted_hash` (front matter of CR-001.md) = the CR body, set by `record.py
             accept-change`; any edit of the body after that makes the acceptance `stale`.
    tasks    `spec_hash` = the CR body hash; `confirmed_hash` = the tasks without progress lines.
    plan     `tasks_hash` = the tasks it covers (same rule as a feature plan).

A CR never enumerates groups or sibling features: every path starts from the feature
(`paths.cr_dir`), and a gate looks at the CR and its feature only.

Names. A delta criterion is `CR-001-AC-1` (a criterion of the CR, never an `AC-001-n` of the
feature, so the feature's criteria are not redefined). A CR task is `TASK-001-<n>`: the number
continues after every task of the feature and of its other CRs, so a CR task never collides with
a built one (`next_task_number`, and `check_tasks` refuses a collision).

The CLI surface is `chain.py ... --cr CR-NNN --feat FEAT-NNN` (confirm, gate, stamp, draft,
task, status) and `record.py accept-change`; the functions below are what those call.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from kitlib import (
    designflow,
    frontmatter,
    fsio,
    hashing,
    identity,
    markdown,
    paths,
    progress,
    taskdoc,
)

SUBTYPE = "nested"
OPEN = ("proposed", "in-review", "approved")
CLOSED = ("applied", "withdrawn")
ACTIONS = ("add", "change", "remove", "keep")
STAGES = ("accept", "tasks", "plan", "build", "done", "withdrawn")
CONFIRMERS = ("human", "agent", "both")
TASK_STATES = ("not-started", "planned", "in-progress", "blocked", "done")

CR_ID = re.compile(r"^CR-\d{3}$")
CR_AC = re.compile(r"\bCR-\d{3}-AC-\d+\b")
_CR_AC_HEADING = re.compile(r"^### +(CR-\d{3}-AC-\d+)\b\s*(?:[—–-]+\s*(.*))?$")
_AC = re.compile(r"\bAC-\d{3}-\d+\b")
_TASK = re.compile(r"\bTASK-(\d{3})-(\d+)\b")
_PLACEHOLDER = re.compile(r"<[^<>\n]+>")
_GWT = re.compile(r"^\s*(?:[-*]\s+)?(?:\*\*)?(Given|When|Then|And)\b(?:\*\*)?\s*:?\s*(.*)$", re.I)
_CHANGES = re.compile(r"^\s*Changes\s*:\s*(.*)$", re.I)
# A criterion's steps, one bold bullet each, as in a feature (ac-writing.md, Layout).
_STEPS = "- **Given** <the context>\n- **When** <the action>\n- **Then** <the observable result>"


# ---- locating ---------------------------------------------------------------------------------


def bare(value: object) -> str:
    return str(value).split(":")[-1].strip()


def locate(base: Path, cr: str, feat: str | None = None) -> tuple[str, Path]:
    """(feature, file) of a nested CR; the feature is looked up only when it was not given."""
    cr = bare(cr)
    if not CR_ID.match(cr):
        raise ValueError(f"{cr} is not a change request ID (CR-NNN)")
    if feat:
        feat = bare(feat)
        path = paths.cr_file(base, feat, cr)
        if not path.is_file():
            raise ValueError(f"{feat} has no nested change request {cr} (changes/{cr}/{cr}.md)")
        return feat, path
    found = paths.find_cr(base, cr)
    if found is None:
        raise ValueError(f"no nested change request {cr}; in-place ones live in records/changes/")
    return found


def is_nested(base: Path, cr: str) -> bool:
    return paths.find_cr(base, cr) is not None


def _read(path: Path) -> tuple[dict[str, Any], str, str]:
    text = path.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    if parsed.error:
        raise ValueError(f"{path.name}: {parsed.error}")
    return dict(parsed.fm or {}), parsed.body, text


def cr_hash(text: str) -> str:
    """The hash of a change request: its body, as the feature's draft hash does."""
    return hashing.draft_hash(text)


def _chain():
    # Imported late: the delivery chain may in turn import this module.
    from kitlib import chain

    return chain


# ---- reading the change request ---------------------------------------------------------------


@dataclass
class Criterion:
    id: str
    line: int
    title: str
    changes: str = ""  # an active AC of the feature, or `new`
    given: str = ""
    when: str = ""
    then: str = ""
    text: str = ""


def delta_rows(body: str) -> list[dict[str, str]]:
    """The Delta table: one row per target criterion with an action and a source."""
    section = markdown.sections(body).get("Delta")
    rows: list[dict[str, str]] = []
    header = None
    for _, line in section.lines if section else []:
        text = line.strip()
        if not text.startswith("|"):
            continue
        cells = [c.strip() for c in text.strip("|").split("|")]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if set(text.replace("|", "").strip()) <= {"-", ":", " "}:
            continue
        rows.append(dict(zip(header, cells, strict=False)))
    return rows


def criteria(body: str) -> dict[str, Criterion]:
    """The delta criteria: `### CR-001-AC-1 — title` blocks under `## Delta criteria`."""
    section = markdown.sections(body).get("Delta criteria")
    found: dict[str, Criterion] = {}
    current: Criterion | None = None
    for number, line in section.lines if section else []:
        head = _CR_AC_HEADING.match(line)
        if head:
            current = Criterion(head.group(1), number, (head.group(2) or "").strip())
            found.setdefault(current.id, current)
            continue
        if current is None:
            continue
        current.text += line + "\n"
        match = _CHANGES.match(line)
        if match:
            current.changes = match.group(1).strip().strip("`")
            continue
        clause = _GWT.match(line)
        if clause:
            word = clause.group(1).lower()
            if word in ("given", "when", "then"):
                setattr(current, word, clause.group(2).strip())
            elif current.then:
                current.then += " and " + clause.group(2).strip()
    return found


def must_not_change(body: str) -> list[str]:
    """The criteria of the feature that must keep holding, as the CR names them."""
    section = markdown.sections(body).get("Must not change")
    return sorted(set(_AC.findall(section.text))) if section else []


def feature_criteria(base: Path, feat: str) -> dict[str, markdown.AcBlock]:
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        return {}
    body = frontmatter.parse(feature_doc.read_text(encoding="utf-8")).body
    return markdown.ac_blocks(markdown.sections(body).get("Acceptance criteria"))


def accept_state(fm: dict[str, Any], text: str) -> str:
    """`none` (never accepted), `fresh` (the accepted body is this body) or `stale`."""
    stored = str(fm.get("accepted_hash") or "")
    if not stored:
        return "none"
    return "fresh" if stored == cr_hash(text) else "stale"


# ---- the change request check -----------------------------------------------------------------


def check(base: Path, feat: str, cr: str) -> dict[str, Any]:
    """Everything that keeps a CR from being accepted; `pass` is true when nothing does."""
    feat, path = locate(base, cr, feat)
    try:
        fm, body, text = _read(path)
    except ValueError as exc:
        return {"cr": cr, "feature": feat, "findings": [str(exc)], "pass": False}
    findings: list[str] = []
    if fm.get("type") != "cr" or fm.get("subtype") != SUBTYPE:
        findings.append(f"{cr}: front matter must say type: cr and subtype: {SUBTYPE}")
    if str(fm.get("id")) != cr:
        findings.append(f"{cr}: front matter id is {fm.get('id')}")
    if str(fm.get("status")) not in (*OPEN, *CLOSED):
        findings.append(f"{cr}: status {fm.get('status')} is not a change request status")
    affects = [bare(a) for a in fm.get("affects") or []]
    if affects != [feat]:
        findings.append(f"{cr}: a nested change request affects exactly {feat}")
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        return {
            "cr": cr,
            "feature": feat,
            "findings": [*findings, f"{feat} has no feature"],
            "pass": False,
        }
    acs = feature_criteria(base, feat)
    if str(fm.get("base_hash") or "") != hashing.draft_hash(
        feature_doc.read_text(encoding="utf-8")
    ):
        findings.append(
            f"{feat}'s feature changed since {cr} was opened; a feature whose building began "
            "does not change in place: put it back (lint L-085)"
        )
    rows = delta_rows(body)
    blocks = criteria(body)
    if not rows:
        findings.append(
            "Delta table is empty: name the criteria this change adds, changes or removes"
        )
    targets: dict[str, str] = {}
    new_rows = 0
    for row in rows:
        target = row.get("target", "")
        action = row.get("action", "").lower()
        source = row.get("source", "")
        if action not in ACTIONS:
            findings.append(f"Delta {target or 'new'}: action must be one of {', '.join(ACTIONS)}")
            continue
        if action in ("change", "remove", "keep"):
            if target not in acs:
                findings.append(f"Delta {target}: not an active criterion of {feat}")
            elif target in targets:
                findings.append(f"Delta {target}: named twice")
            targets[target] = action
        if action == "add":
            new_rows += 1
            if target not in ("new", "-", ""):
                findings.append(f"Delta {target}: an added criterion has target 'new'")
        if action in ("add", "change", "remove") and (
            not source.strip() or _PLACEHOLDER.search(source)
        ):
            word = "a reason" if action == "remove" else "a source (the wording it comes from)"
            findings.append(f"Delta {target or 'new'}: {action} needs {word}")
    wanted = {t for t, a in targets.items() if a == "change"}
    seen_new = 0
    covered: set[str] = set()
    for item in blocks.values():
        if not item.id.startswith(f"{cr}-AC-"):
            findings.append(f"{item.id}: a criterion of {cr} is named {cr}-AC-<n>")
        if item.changes == "new":
            seen_new += 1
        elif item.changes in wanted and item.changes not in covered:
            covered.add(item.changes)
        elif item.changes in targets and targets[item.changes] != "change":
            findings.append(
                f"{item.id}: Changes {item.changes}, but Delta says {targets[item.changes]}"
            )
        elif item.changes in covered:
            findings.append(f"{item.id}: {item.changes} already has a changed criterion")
        else:
            findings.append(
                f"{item.id}: Changes must be `new` or a criterion the Delta table changes"
            )
        for word in ("given", "when", "then"):
            value = getattr(item, word)
            if not value:
                findings.append(f"{item.id}: needs a {word.title()} line")
            elif _PLACEHOLDER.search(value):
                findings.append(f"{item.id}: {word.title()} is still a placeholder")
        if _PLACEHOLDER.search(item.title):
            findings.append(f"{item.id}: the title is still a placeholder")
    findings += [
        f"Delta changes {target}: write its changed criterion under Delta criteria "
        f"(### {cr}-AC-<n> with `Changes: {target}`)"
        for target in sorted(wanted - covered)
    ]
    if seen_new != new_rows:
        findings.append(
            f"Delta adds {new_rows} criterion(s) but Delta criteria holds {seen_new} with "
            "`Changes: new`"
        )
    keep = must_not_change(body)
    if not keep:
        findings.append("Must not change lists no criterion of the feature (regression guard)")
    for item in keep:
        if item not in acs:
            findings.append(f"Must not change: {item} is not an active criterion of {feat}")
        elif targets.get(item) in ("change", "remove"):
            findings.append(f"Must not change: {item} is changed or removed by the Delta")
    if _PLACEHOLDER.search(markdown.sections(body).get("Why", markdown.Section("", 0)).text):
        findings.append("Why is still a placeholder")
    return {
        "cr": cr,
        "feature": feat,
        "status": fm.get("status"),
        "rows": rows,
        "criteria": sorted(blocks),
        "keep": keep,
        "findings": findings,
        "pass": not findings,
    }


# ---- tasks --------------------------------------------------------------------------------------


def _task_ids_in(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    return _task_ids_of(path.read_text(encoding="utf-8"))


def _task_ids_of(text: str | None) -> set[str]:
    if text is None:
        return set()
    body = frontmatter.parse(text).body
    return set(markdown.task_blocks(body)) | set(markdown.task_tombstones(body))


def feature_task_ids(base: Path, feat: str, skip: str | None = None) -> dict[str, str]:
    """Every task ID the feature holds: its own tasks and those of its other CRs, with owner."""
    owners = {tid: feat for tid in _task_ids_of(taskdoc.text(base, feat))}
    for other in paths.crs_of(base, feat):
        if other != skip:
            for tid in _task_ids_in(paths.cr_tasks_file(base, feat, other)):
                owners.setdefault(tid, other)
    return owners


def next_task_number(base: Path, feat: str) -> int:
    """The sequence number after every task of the feature and of all its CRs."""
    numbers = [int(tid.rsplit("-", 1)[1]) for tid in feature_task_ids(base, feat)]
    return max(numbers, default=0) + 1


def _tasks_body(base: Path, feat: str, cr: str, items: list[Criterion]) -> str:
    number = next_task_number(base, feat)
    prefix = feat.split("-")[1]
    blocks = []
    for offset, item in enumerate(items):
        blocks.append(
            f"### TASK-{prefix}-{number + offset} — Meet {item.id}: {item.title}\n"
            f"Traces to: {item.id}\n"
            f"Do: as {item.id}\n"
        )
    return "\n".join(blocks)


def draft_tasks(base: Path, feat: str, cr: str) -> Path:
    """Write the CR's tasks file: one task per delta criterion, numbered after every task of
    the feature. It is a complete draft (no placeholders): the agent refines the steps, then
    the owner confirms (`chain.py confirm FEAT --tasks --cr CR --by …`). Never overwrites a file."""
    feat, path = locate(base, cr, feat)
    problems = tasks_gate(base, feat, cr)
    if problems:
        raise ValueError("; ".join(problems))
    target = paths.cr_tasks_file(base, feat, cr)
    if target.is_file():
        raise ValueError(f"{target.name} exists; edit it, or update it after the CR changed")
    _, body, text = _read(path)
    items = list(criteria(body).values())
    if not items:
        raise ValueError(f"{cr} has no delta criteria to write tasks for")
    fm = {"feat": feat, "cr": cr, "status": "draft", "spec_hash": cr_hash(text)}
    fsio.atomic_write(target, frontmatter.render(fm, _tasks_body(base, feat, cr, items)))
    return target


def check_tasks(base: Path, feat: str, cr: str) -> list[str]:
    """Why the CR's tasks cannot be confirmed; empty when they are sound."""
    path = paths.cr_tasks_file(base, feat, cr)
    if not path.is_file():
        return [f"{cr}: no tasks file; write the tasks first (chain.py draft {feat} --cr {cr})"]
    try:
        fm, body, _ = _read(path)
        _, cr_body, _ = _read(paths.cr_file(base, feat, cr))
    except ValueError as exc:
        return [str(exc)]
    out = []
    if bare(fm.get("feat", "")) != feat or str(fm.get("cr", "")) != cr:
        out.append(f"{path.name}: front matter must name feat: {feat} and cr: {cr}")
    blocks = markdown.task_blocks(body)
    if not blocks:
        return [*out, f"{path.name}: holds no task"]
    prefix = feat.split("-")[1]
    held = feature_task_ids(base, feat, skip=cr)
    wanted = set(criteria(cr_body))
    traced: set[str] = set()
    for tid, block in blocks.items():
        if not tid.startswith(f"TASK-{prefix}-"):
            out.append(f"{tid}: a task of {feat} is TASK-{prefix}-<n>")
        if tid in held:
            out.append(f"{tid}: already a task of {held[tid]}; a CR task takes a free number")
        refs = CR_AC.findall(block.field_line("Traces to"))
        if not refs:
            out.append(f"{tid}: Traces to must name a delta criterion ({cr}-AC-<n>)")
        for ref in refs:
            if ref not in wanted:
                out.append(f"{tid}: traces to {ref}, which {cr} does not have")
        traced |= set(refs)
        if not block.field_line("Do"):
            out.append(f"{tid}: needs a Do step")
        if any(_PLACEHOLDER.search(block.field_line(k)) for k in ("Do", "Done when", "Traces to")):
            out.append(f"{tid}: still holds a placeholder")
        for ref in _TASK.findall(block.field_line("Depends on")):
            dep = f"TASK-{ref[0]}-{ref[1]}"
            if dep not in blocks and dep not in held:
                out.append(f"{tid}: depends on {dep}, which the feature does not have")
    out += [f"{item}: no task traces to it" for item in sorted(wanted - traced)]
    return out


def tasks_state(base: Path, feat: str, cr: str, text_hash: str | None = None) -> dict[str, Any]:
    """`missing`, `stale-cr`, `unconfirmed`, `stale` or `confirmed`, with who confirmed."""
    path = paths.cr_tasks_file(base, feat, cr)
    if not path.is_file():
        return {"state": "missing", "by": None, "tasks": 0}
    fm, body, text = _read(path)
    ids = sorted(markdown.task_blocks(body))
    if text_hash is None:
        text_hash = cr_hash(paths.cr_file(base, feat, cr).read_text(encoding="utf-8"))
    if fm.get("spec_hash") != text_hash:
        state = "stale-cr"
    elif not fm.get("confirmed_by"):
        state = "unconfirmed"
    elif not _confirms(text, str(fm.get("confirmed_hash") or "")):
        state = "stale"
    else:
        state = "confirmed"
    return {"state": state, "by": fm.get("confirmed_by"), "tasks": len(ids)}


def _confirms(text: str, stored: str) -> bool:
    """The tasks match what was confirmed: progress lines are not part of that hash."""
    chain = _chain()
    return stored in (
        chain.confirmed_tasks_hash(text),
        hashing.body_hash(frontmatter.parse(text).body),
    )


# ---- gates --------------------------------------------------------------------------------------


def _guard_open(base: Path, feat: str, cr: str, what: str) -> dict[str, Any]:
    _, path = locate(base, cr, feat)
    fm, _, _ = _read(path)
    if fm.get("status") in CLOSED:
        raise ValueError(
            f"{cr} is {fm.get('status')}: it does not {what}; open a new change request"
        )
    return fm


def tasks_gate(base: Path, feat: str, cr: str) -> list[str]:
    """What holds the CR's tasks back: the CR itself is sound and accepted (fresh). Nothing about
    the feature's group or siblings."""
    try:
        feat, path = locate(base, cr, feat)
        fm, _, text = _read(path)
    except ValueError as exc:
        return [str(exc)]
    if fm.get("status") in CLOSED:
        return [f"{cr} is {fm.get('status')}"]
    problems = []
    state = accept_state(fm, text)
    if state != "fresh":
        word = "not accepted yet" if state == "none" else "changed since it was accepted"
        problems.append(
            f"{cr}: change request is {word}; accept it (record.py accept-change --of {feat} "
            f"--cr {cr} --by …)"
        )
        problems += [f"{cr}: {line}" for line in check(base, feat, cr)["findings"][:5]]
    return problems


def plan_gate(base: Path, feat: str, cr: str) -> list[str]:
    """What holds the CR's plan back: its tasks are confirmed and still match."""
    problems = tasks_gate(base, feat, cr)
    if problems:
        return problems
    state = tasks_state(base, feat, cr)["state"]
    if state != "confirmed":
        return [
            f"{cr}: tasks are {state}; confirm them "
            f"(chain.py confirm {feat} --tasks --cr {cr} --by …)"
        ]
    # A change that reopened the feature's design waits for it, like the feature's own plan.
    wait = designflow.waits(base, feat, "plan")
    return [f"{cr}: {wait}"] if wait else []


def confirm_tasks(base: Path, feat: str, cr: str, by: str = "human") -> str:
    if by not in CONFIRMERS:
        raise ValueError("by must be human, agent or both")
    feat, _ = locate(base, cr, feat)
    _guard_open(base, feat, cr, "confirm changed tasks")
    problems = tasks_gate(base, feat, cr)
    if problems:
        raise ValueError("; ".join(problems))
    sound = check_tasks(base, feat, cr)
    path = paths.cr_tasks_file(base, feat, cr)
    if path.is_file():
        _, _, text = _read(path)
        _, _, cr_text = _read(paths.cr_file(base, feat, cr))
        if frontmatter.parse(text).fm.get("spec_hash") != cr_hash(cr_text):
            raise ValueError(f"{cr}: tasks are stale against the change request; update them first")
    if sound:
        raise ValueError("; ".join(sound[:6]))
    digest = _chain().confirmed_tasks_hash(text)
    updates = {
        "confirmed_by": identity.stamp(by, base),
        "confirmed_hash": digest,
        "status": "ready",
    }
    fsio.atomic_write(path, frontmatter.update(text, updates))
    return digest


# ---- plans --------------------------------------------------------------------------------------


def plans(base: Path, feat: str, cr: str) -> list[dict[str, Any]]:
    out = []
    chain = _chain()
    for path in paths.cr_plans_of(base, feat, cr):
        fm, _, _ = _read(path)
        out.append({"path": path, "file": path.name, "covers": chain.covers(fm), "fm": fm})
    return out


def draft_plan(base: Path, feat: str, cr: str) -> Path:
    """Write the CR's plan from its confirmed tasks and the feature's own plan (Verify and
    commands are inherited). `Files:` stays a placeholder: only the builder knows the files, so
    the plan passes `check_plan` once those are real."""
    feat, _ = locate(base, cr, feat)
    problems = plan_gate(base, feat, cr)
    if problems:
        raise ValueError("; ".join(problems))
    target = paths.cr_plan_dir(base, feat, cr) / f"{cr}.plan.md"
    if target.is_file():
        raise ValueError(f"{target.name} exists; edit it")
    tasks = paths.cr_tasks_file(base, feat, cr)
    text = tasks.read_text(encoding="utf-8")
    blocks = markdown.task_blocks(frontmatter.parse(text).body)
    parent = paths.plan_file(base, feat)
    verify = commands = None
    if parent.is_file():
        pbody = frontmatter.parse(parent.read_text(encoding="utf-8")).body
        section = markdown.sections(pbody)
        if "Verify" in section:
            verify = section["Verify"].text
        context = section.get("Context")
        if context:
            commands = next(
                (ln for _, ln in context.lines if ln.strip().startswith("Commands:")), None
            )
    sections = [
        "## Context\n\n"
        f"Approach: build the delta criteria of {cr} on top of {feat} as it was built; the "
        "criteria under Must not change keep their tests.\n"
        f"Read first: {parent.relative_to(base).as_posix() if parent.is_file() else 'None'}\n"
        f"{(commands or 'Commands: test `make test` · gate `make check`').strip()}\n",
        f"## Feature DoD\n\n- Every delta criterion of {cr} has a passing test; the criteria under "
        "Must not change still pass; the gate is green.\n",
        "## Verify\n\n"
        + (
            verify
            or "Format: `make fmt-check`\nLint: `make lint`\nTest: `make test`\nGate: `make check`"
        )
        + "\n",
    ]
    for tid, block in blocks.items():
        sections.append(
            f"### {tid} — {block.title}\n\nFiles: <files this task changes>\n"
            f"Change: {_first_step(block) or block.title}\n"
            f"Tests: {block.field_line('Traces to')}, one edge, one negative\n"
        )
    sections.append("## Open Dev questions\n\nNone\n")
    fm = {
        "feat": feat,
        "cr": cr,
        "type": "plan",
        "status": "draft",
        "tasks": sorted(blocks),
        "tasks_hash": _chain().covered_hash(text, "all"),
    }
    fsio.atomic_write(target, frontmatter.render(fm, "\n".join(sections)))
    return target


def _first_step(block: markdown.TaskBlock) -> str:
    lines = block.field_line("Do").splitlines()
    return re.sub(r"^\d+[.)]\s*", "", lines[0].strip()) if lines else ""


def stamp_plan(base: Path, feat: str, cr: str, plan: Path | None = None) -> list[str]:
    """Link each plan of the CR (or the one given) to the tasks it was written from."""
    tasks = paths.cr_tasks_file(base, feat, cr)
    if not tasks.is_file():
        raise ValueError(f"{cr}: no tasks file")
    chain = _chain()
    text = tasks.read_text(encoding="utf-8")
    stamped = []
    for path in [plan] if plan else paths.cr_plans_of(base, feat, cr):
        if path.is_file():
            fm, _, ptext = _read(path)
            fsio.atomic_write(
                path,
                frontmatter.update(
                    ptext, {"tasks_hash": chain.covered_hash(text, chain.covers(fm))}
                ),
            )
            stamped.append(path.name)
    if not check_plan(base, feat, cr):
        # Complete and linked to its tasks: the plan is ready to build from.
        for path in paths.cr_plans_of(base, feat, cr):
            if progress.status_of(path) == "draft":
                progress.set_status(path, "ready")
    return stamped


def check_plan(base: Path, feat: str, cr: str) -> list[str]:
    """Why the CR's plan is not ready: structure, real files, and every task covered."""
    found = plans(base, feat, cr)
    if not found:
        return [f"{cr}: no plan; write it (chain.py draft {feat} --cr {cr} --layer plan)"]
    tasks = paths.cr_tasks_file(base, feat, cr)
    if not tasks.is_file():
        return [f"{cr}: no tasks file"]
    chain = _chain()
    task_ids = set(markdown.task_blocks(frontmatter.parse(tasks.read_text(encoding="utf-8")).body))
    out: list[str] = []
    covered: set[str] = set()
    for item in found:
        _, body, _ = _read(item["path"])
        sections = markdown.sections(body)
        for name in ("Context", "Verify"):
            if name not in sections:
                out.append(f"{item['file']}: needs a ## {name} section")
            elif _PLACEHOLDER.search(sections[name].text):
                out.append(f"{item['file']}: ## {name} still holds a placeholder")
        mine = task_ids if item["covers"] == chain.ALL else set(item["covers"])
        covered |= mine
        for tid in sorted(mine & task_ids):
            heading = re.search(rf"^### {tid}\b.*$", body, re.M)
            if not heading:
                out.append(f"{item['file']}: no section for {tid}")
                continue
            tail = body[heading.end() :].split("\n### ")[0].split("\n## ")[0]
            for field_name in ("Files", "Change", "Tests"):
                match = re.search(rf"^{field_name}\s*:\s*(.*)$", tail, re.M)
                if not match or not match.group(1).strip():
                    out.append(f"{item['file']}: {tid} needs {field_name}")
                elif _PLACEHOLDER.search(match.group(1)):
                    out.append(f"{item['file']}: {tid} {field_name} is still a placeholder")
        for tid in sorted(mine - task_ids):
            out.append(f"{item['file']}: covers {tid}, which is not a task of {cr}")
    out += [f"{tid}: no plan covers it" for tid in sorted(task_ids - covered)]
    return out


# ---- progress -----------------------------------------------------------------------------------


def task_blocks(base: Path, feat: str, cr: str) -> dict[str, markdown.TaskBlock]:
    path = paths.cr_tasks_file(base, feat, cr)
    if not path.is_file():
        return {}
    return markdown.task_blocks(frontmatter.parse(path.read_text(encoding="utf-8")).body)


def _state_of(base: Path, feat: str, tid: str, mine: dict[str, markdown.TaskBlock]) -> str:
    if tid in mine:
        return markdown.task_progress(mine[tid])
    block = progress.task_blocks(base, feat).get(tid)
    if block is not None:
        return markdown.task_progress(block)
    for other in paths.crs_of(base, feat):
        found = task_blocks(base, feat, other).get(tid)
        if found is not None:
            return markdown.task_progress(found)
    return "missing"


def unmet_dependencies(base: Path, feat: str, cr: str, tid: str) -> list[str]:
    mine = task_blocks(base, feat, cr)
    block = mine.get(tid)
    if block is None:
        return []
    unmet = []
    for ref in _TASK.findall(block.field_line("Depends on")):
        dep = f"TASK-{ref[0]}-{ref[1]}"
        state = _state_of(base, feat, dep, mine)
        if state != "done":
            unmet.append(f"{dep} ({state})")
    return unmet


def set_task_status(
    base: Path,
    feat: str,
    cr: str,
    tid: str,
    state: str,
    evidence: str = "",
    reason: str = "",
) -> dict[str, Any]:
    """Move one CR task: planned, in-progress, blocked, done (with Evidence) or not-started.

    A task starts only when the CR's plan is ready (tasks confirmed and unchanged, plan
    complete and stamped) and every task it depends on is done; the feature's own tasks are
    never touched."""
    if state not in TASK_STATES:
        raise ValueError(f"status must be one of {', '.join(TASK_STATES)}")
    feat, _ = locate(base, cr, feat)
    _guard_open(base, feat, cr, "move a task")
    blocks = task_blocks(base, feat, cr)
    if tid not in blocks:
        raise ValueError(f"{cr} has no task {tid}")
    if state != "not-started":
        problems = plan_gate(base, feat, cr) or check_plan(base, feat, cr)
        stale = [
            p["file"] for p in state_of(base, feat, cr)["plans"] if p["state"] == "stale-tasks"
        ]
        if stale:
            problems = [*problems, f"{stale[0]} is stale: its tasks changed; update and stamp it"]
        if problems:
            raise ValueError("; ".join(problems[:4]))
    if state in ("in-progress", "done"):
        unmet = unmet_dependencies(base, feat, cr, tid)
        if unmet:
            raise ValueError(f"{tid} waits for {', '.join(unmet)}")
    if state == "done" and not evidence.strip():
        raise ValueError(f"{tid}: done needs --evidence (what was run and what it showed)")
    now = markdown.task_progress(blocks[tid])
    if state == "done" and now != "in-progress":
        raise ValueError(
            f"{tid} is {now}; mark it in-progress as the first step of the work, "
            "then done as the last"
        )
    if state == "blocked" and not reason.strip():
        raise ValueError(f"{tid}: blocked needs --reason (what is missing)")
    path = paths.cr_tasks_file(base, feat, cr)
    text = path.read_text(encoding="utf-8")
    block = blocks[tid]
    values = {
        "Status": state,
        "Status by": identity.short(base),
        "Checks": block.field_line("Checks"),
    }
    if state == "done":
        values["Evidence"] = evidence.strip() or block.field_line("Evidence")
    if state == "blocked":
        values["Blocked because"] = reason.strip()
    fsio.atomic_write(path, progress.rewrite_block(text, tid, values))
    return sync(base, feat, cr)


def sync(base: Path, feat: str, cr: str) -> dict[str, Any]:
    """Recompute plan and CR status from the CR's tasks, as `progress.sync` does for a feature.

    plan: draft → ready → in-progress → done. CR: `approved` → `applied` once every task is done
    with Evidence and every delta criterion is traced by a done task."""
    feat, path = locate(base, cr, feat)
    blocks = task_blocks(base, feat, cr)
    states = {tid: markdown.task_progress(b) for tid, b in blocks.items()}
    chain = _chain()
    out: dict[str, Any] = {"cr": cr, "tasks": states, "plans": []}
    for found in plans(base, feat, cr):
        covered = found["covers"]
        mine = states if covered == chain.ALL else {t: s for t, s in states.items() if t in covered}
        before = progress.status_of(found["path"])
        after = progress.plan_condition(before, mine)
        if after != before:
            progress.set_status(found["path"], after)
        out["plans"].append({"file": found["file"], "status": after, "changed": after != before})
    fm, _, _ = _read(path)
    missing = _missing_evidence(base, feat, cr, blocks)
    done = bool(states) and all(s == "done" for s in states.values()) and not missing
    before = str(fm.get("status"))
    after = before
    if before in OPEN and done and accept_state(fm, path.read_text(encoding="utf-8")) == "fresh":
        after = "applied"
    elif before == "applied" and not done:
        after = "approved"
    if after != before:
        progress.set_status(path, after)
    out.update(status=after, previous=before, criteria_missing_evidence=missing)
    return out


def _missing_evidence(base: Path, feat: str, cr: str, blocks: dict) -> list[str]:
    _, _, text = _read(paths.cr_file(base, feat, cr))
    wanted = criteria(frontmatter.parse(text).body)
    covering: dict[str, list[str]] = {ac: [] for ac in wanted}
    for tid, block in blocks.items():
        for ref in CR_AC.findall(block.field_line("Traces to")):
            if ref in covering:
                covering[ref].append(tid)
    missing = []
    for ac in sorted(covering):
        if not covering[ac]:
            missing.append(f"{ac}: no task covers it")
        for tid in covering[ac]:
            if markdown.task_progress(blocks[tid]) != "done":
                missing.append(f"{ac}: {tid} is {markdown.task_progress(blocks[tid])}")
            elif not blocks[tid].field_line("Evidence"):
                missing.append(f"{ac}: {tid} is done without Evidence")
    return missing


# ---- state: what a reader (the chain board, the console) shows -------------------------------


def state_of(base: Path, feat: str, cr: str) -> dict[str, Any]:
    """One CR, as the console and `chain.py status` read it.

    Keys: id, feature, title, status, subtype, stage (accept, tasks, plan, build, done,
    withdrawn), accept {state none|fresh|stale, by}, tasks {state missing|stale-cr|unconfirmed|
    stale|confirmed, by, tasks}, plan {state missing|stale-tasks|present, covered, tasks},
    plans [{file, covers, state}], criteria, must_not_change, done_tasks, blockers, next, path.
    """
    feat, path = locate(base, cr, feat)
    fm, body, text = _read(path)
    accept = accept_state(fm, text)
    tasks = tasks_state(base, feat, cr, cr_hash(text))
    blocks = task_blocks(base, feat, cr)
    ttext = paths.cr_tasks_file(base, feat, cr).read_text(encoding="utf-8") if blocks else ""
    chain = _chain()
    rows = []
    planned: set[str] = set()
    for plan in plans(base, feat, cr):
        linked = plan["fm"].get("tasks_hash")
        stale = bool(ttext and linked and chain.covered_hash(ttext, plan["covers"]) != linked)
        planned |= set(blocks) if plan["covers"] == chain.ALL else set(plan["covers"])
        rows.append(
            {
                "file": plan["file"],
                "covers": plan["covers"],
                "state": "stale-tasks" if stale else "present",
            }
        )
    plan_state = (
        "missing"
        if not rows
        else "stale-tasks"
        if any(r["state"] == "stale-tasks" for r in rows)
        else "present"
    )
    done_tasks = sum(1 for b in blocks.values() if markdown.task_progress(b) == "done")
    status = str(fm.get("status") or "")
    blockers: list[str] = []
    if status == "withdrawn":
        stage, nxt = "withdrawn", "nothing: withdrawn"
    elif status == "applied":
        stage, nxt = "done", "nothing: applied"
    elif accept != "fresh":
        stage = "accept"
        found = check(base, feat, cr)["findings"]
        blockers = found[:6]
        nxt = (
            f"complete {cr} (delta criteria, Must not change), then accept it"
            if found
            else f"accept {cr} (record.py accept-change --of {feat} --cr {cr} --by …)"
        )
        if accept == "stale":
            nxt = f"show {cr} again and accept it: it changed since it was accepted"
    elif tasks["state"] != "confirmed":
        stage = "tasks"
        nxt = {
            "missing": f"write the tasks of {cr} (chain.py draft {feat} --cr {cr})",
            "stale-cr": f"update the tasks of {cr} (the change request changed)",
            "unconfirmed": (
                f"confirm the tasks of {cr} (chain.py confirm {feat} --tasks --cr {cr} --by …)"
            ),
            "stale": f"confirm the tasks of {cr} again (they changed)",
        }[tasks["state"]]
        blockers = check_tasks(base, feat, cr)[:6] if tasks["state"] != "missing" else []
    elif plan_state != "present" or (blocks and len(planned & set(blocks)) < len(blocks)):
        stage = "plan"
        nxt = (
            f"write the plan of {cr} (chain.py draft {feat} --cr {cr} --layer plan)"
            if plan_state == "missing"
            else f"update the plan of {cr}"
        )
        blockers = [] if plan_state == "missing" else check_plan(base, feat, cr)[:6]
    else:
        stage = "build"
        waiting = sorted(t for t, b in blocks.items() if markdown.task_progress(b) != "done")
        ready = next((t for t in waiting if not unmet_dependencies(base, feat, cr, t)), None)
        nxt = (
            f"build {ready or waiting[0]} (forge.py status TASK-NNN-N <state> --cr {cr})"
            if waiting
            else "done"
        )
        problems = check_plan(base, feat, cr)
        if problems:
            blockers = problems[:6]
            nxt = f"complete the plan of {cr}: {problems[0]}"
    return {
        "id": cr,
        "feature": feat,
        "title": str(fm.get("title") or cr),
        "status": status,
        "subtype": fm.get("subtype"),
        "stage": stage,
        "accept": {"state": accept, "by": fm.get("accepted_by")},
        "tasks": tasks,
        "plan": {
            "state": plan_state,
            "covered": len(planned & set(blocks)),
            "tasks": len(blocks),
        },
        "plans": rows,
        "criteria": sorted(criteria(body)),
        "must_not_change": must_not_change(body),
        "done_tasks": done_tasks,
        "blockers": blockers,
        "next": nxt,
        "created": fm.get("created"),
        "path": path.relative_to(base).as_posix(),
    }


def states(base: Path, feat: str) -> list[dict[str, Any]]:
    """Every nested CR of one feature, in ID order; never looks at another feature."""
    return [
        state_of(base, feat, cr)
        for cr in paths.crs_of(base, feat)
        if paths.cr_file(base, feat, cr).is_file()
    ]


def all_states(base: Path) -> dict[str, list[dict[str, Any]]]:
    """Feature ID -> its nested CRs, for every feature that has any (data export, boards)."""
    out: dict[str, list[dict[str, Any]]] = {}
    for path in paths.nested_cr_files(base):
        feat, cr = path.parents[2].name, path.parent.name
        out.setdefault(feat, []).append(state_of(base, feat, cr))
    return out


def open_for(base: Path, feat: str) -> list[str]:
    """IDs of the feature's nested CRs that are not applied or withdrawn."""
    return [s["id"] for s in states(base, feat) if s["status"] not in CLOSED]


# ---- creating -----------------------------------------------------------------------------------


@dataclass
class Opened:
    path: Path
    text: str
    summary: list[str] = field(default_factory=list)


def stub_delta(base: Path, feat: str, cr: str) -> tuple[str, str, str]:
    """(Delta table, Delta criteria, Must not change) a new CR starts from.

    The first criterion of the feature is the one to change, the rest are guarded, and one new
    criterion is added: the author rewrites them, and `check` refuses what is still a placeholder.
    """
    acs = sorted(feature_criteria(base, feat))
    first = acs[0] if acs else "AC-000-0"
    delta = (
        "| Target | Action | Source |\n| --- | --- | --- |\n"
        f"| {first} | change | <the new wording's source> |\n"
        "| new | add | <the new criterion's source> |"
    )
    blocks = (
        f"### {cr}-AC-1 — <what {first} now says>\n\nChanges: {first}\n\n{_STEPS}\n\n"
        f"### {cr}-AC-2 — <the added behaviour>\n\nChanges: new\n\n{_STEPS}"
    )
    keep = "\n".join(f"- {ac} — keeps holding; its regression test stays green." for ac in acs[1:])
    return delta, blocks, keep or "- <a criterion of the feature that keeps holding>"


def record_body(
    base: Path,
    feat: str,
    cr: str,
    title: str,
    why: str,
    reasons: list[str],
    wording: tuple[str, str] | None = None,
) -> str:
    delta, blocks, keep = stub_delta(base, feat, cr)
    quoted = ""
    if wording:
        current, proposed = ("\n".join("> " + ln for ln in w.strip().splitlines()) for w in wording)
        quoted = f"## Proposed wording\n\nCurrent:\n\n{current}\n\nProposed:\n\n{proposed}\n\n"
    return (
        f"# {title}\n\n## Why\n\n{why}\n\n## Built feature\n\n"
        f"{feat} stays as it is ({'; '.join(reasons)}): its feature, tasks and plans record what "
        f"was built or is being built. This change request carries only the change, as its own "
        f"delta criteria, tasks and plan under {feat}.\n\n"
        f"## Delta\n\n{delta}\n\n## Delta criteria\n\n{blocks}\n\n"
        f"## Must not change\n\n{keep}\n\n{quoted}"
        "## How it lands\n\n"
        f"1. Complete the delta criteria above; the owner accepts {cr} "
        f"(`record.py accept-change --of {feat} --cr {cr} --by …`).\n"
        f"2. Write the tasks (`chain.py draft {feat} --cr {cr}`), refine them, confirm them "
        f"(`chain.py confirm {feat} --tasks --cr {cr} --by …`).\n"
        f"3. Write the plan (`chain.py draft {feat} --cr {cr} --layer plan`), fill in the files, "
        f"stamp it (`chain.py stamp {feat} --cr {cr}`).\n"
        f"4. Build: `forge.py status TASK-NNN-N in-progress|done --cr {cr} ...`; {cr} is "
        "applied when every task is done with evidence.\n"
    )
