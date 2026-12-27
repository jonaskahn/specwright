"""Nested change requests: a change to a feature whose building began.

A feature that is touched (a task started, or the feature `in-development`, `done` or `shipped`)
does not change in place and does not get a sibling feature. `record.py change --of FEAT-NNN`
opens a *nested CR* inside it:

    work/<group>/FEAT-001/changes/CR-001/
        CR-001.md             the change request: Delta, Delta criteria, Must not change
        CR-001.tasks.md       its tasks (written after the CR is accepted, confirmed after that)
        plans/CR-001.plan.md  its plan (written after the tasks are confirmed)

One change request can change several stories: `affects` lists them, and the folder stays under the
first one, its home. Each story keeps its ID, tasks and plans. Its text follows the change
(`land`, kitlib/landing.py): a story nobody started takes the new text when the owner accepts the
request, a story being built or built takes it when the request's tasks are done. Until then the
feature is not edited, and the scripts that could (kitlib/increment.py `guard`) refuse. The CR runs
its own short chain with its own hashes, each step stale as soon as the one above it changes:

    accept   `accepted_hash` (front matter of CR-001.md) = the CR body, set by `record.py
             accept-change`; any edit of the body after that makes the acceptance `stale`.
    tasks    `spec_hash` = the CR body hash; `confirmed_hash` = the tasks without progress lines.
    plan     `tasks_hash` = the tasks it covers (same rule as a feature plan).

A CR never enumerates groups: every path starts from its home (`paths.cr_dir`), and a gate looks at
the CR and the stories it names.

Names. A delta criterion is `CR-001-AC-1` (a criterion of the CR, never an `AC-001-n` of the
feature); an added one takes the story's next free ID when it lands. A CR task is
`TASK-001-<n>`: the number continues after every task of the feature and of its other CRs, so a
CR task never collides with a built one (`next_task_number`, and `check_tasks` refuses a collision).

The CLI surface is `chain.py ... --cr CR-NNN --feat FEAT-NNN` (confirm, gate, stamp, draft,
task, status) and `record.py accept-change`; the functions below are what those call.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from kitlib import (
    designflow,
    frontmatter,
    fsio,
    hashing,
    identity,
    increment,
    landing,
    markdown,
    paths,
    progress,
    schema,
    taskdoc,
)

SUBTYPE = "nested"
OPEN = ("proposed", "in-review", "approved")
CLOSED = ("applied", "withdrawn")
ACTIONS = landing.ACTIONS
STAGES = ("accept", "tasks", "plan", "build", "done", "withdrawn")
CONFIRMERS = ("human", "agent", "both")
TASK_STATES = ("not-started", "planned", "in-progress", "blocked", "done")

CR_ID = re.compile(r"^CR-\d{3}$")
CR_AC = re.compile(r"\bCR-\d{3}-AC-\d+\b")
_CR_AC_HEADING = re.compile(r"^### +(CR-\d{3}-AC-\d+)\b\s*(?:[—–-]+\s*(.*))?$")
_AC = re.compile(r"\bAC-\d{3}-\d+\b")
_CR_REF = re.compile(r"\bCR-\d{3}\b(?!-AC)")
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
    story: str = ""  # with `new`: the story it is added to, when the request has several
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
        cells = markdown.cells(text)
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
            named = match.group(1).strip().strip("`")
            story = re.search(r"\bFEAT-\d{3,}\b", named)
            if story and named.lower().startswith("new"):
                named, current.story = "new", story.group(0)
            current.changes = named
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


def affected(fm: dict[str, Any], home: str) -> list[str]:
    """The stories a CR changes, its home first."""
    named = [bare(a) for a in fm.get("affects") or []]
    return [home, *[a for a in dict.fromkeys(named) if a != home]]


def touching(base: Path, feat: str) -> list[tuple[str, str]]:
    """(home, CR) of every nested CR that changes a story, its own and those kept elsewhere."""
    out = []
    for path in paths.nested_cr_files(base):
        home, cr = path.parents[2].name, path.parent.name
        if home == feat:
            out.append((home, cr))
            continue
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        if feat in affected(fm, home):
            out.append((home, cr))
    return sorted(out, key=lambda item: item[1])


def story_rows(base: Path, feat: str, cr: str) -> list[landing.Row]:
    """The Delta of a CR by story."""
    fm, body, _ = _read(paths.cr_file(base, feat, cr))
    stories = affected(fm, feat)
    return landing.rows(
        delta_rows(body), stories, {f: landing.story_body(base, f) for f in stories}
    )


def guarded(base: Path, feat: str, cr: str) -> list[str]:
    """The criteria that must keep holding: the ones the CR names, else every criterion of its
    stories that no Delta row touches."""
    fm, body, _ = _read(paths.cr_file(base, feat, cr))
    named = must_not_change(body)
    if named or str(fm.get("status")) == "applied":
        return named
    moved: set[str] = set()
    for row in story_rows(base, feat, cr):
        if row.action != "keep":
            moved |= set(landing.reworded(row, landing.story_body(base, row.feat)))
    return [ac for f in affected(fm, feat) for ac in feature_criteria(base, f) if ac not in moved]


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


def _check_front(base: Path, feat: str, cr: str, fm: dict[str, Any]) -> list[str]:
    out: list[str] = []
    if fm.get("type") != "cr" or fm.get("subtype") != SUBTYPE:
        out.append(f"{cr}: front matter must say type: cr and subtype: {SUBTYPE}")
    if str(fm.get("id")) != cr:
        out.append(f"{cr}: front matter id is {fm.get('id')}")
    if str(fm.get("status")) not in (*OPEN, *CLOSED):
        out.append(f"{cr}: status {fm.get('status')} is not a change request status")
    if feat not in [bare(a) for a in fm.get("affects") or []]:
        out.append(f"{cr}: affects must name {feat}, the story it is kept under")
    return out


def _check_bases(base: Path, feat: str, cr: str, fm: dict[str, Any]) -> list[str]:
    out = []
    stored = bases(fm, feat)
    for story in pending(fm, feat):
        doc = paths.feature_doc(base, story)
        if stored.get(story) == hashing.draft_hash(doc.read_text(encoding="utf-8")):
            continue
        out.append(
            f"{story}'s feature changed since {cr} was opened. Edited by hand while it is built: "
            "put it back (lint L-085). Changed by another change request, or not started yet: "
            f"read it again, then chain.py rebase {feat} --cr {cr}"
        )
    return out


def _check_rows(cr: str, rows: list[landing.Row], bodies: dict[str, str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for row in rows:
        name = ", ".join(row.targets)
        if row.action not in ACTIONS:
            out.append(f"Delta {name}: action must be one of {', '.join(ACTIONS)}")
            continue
        out += [f"Delta {problem}" for problem in row.problems]
        if row.problems:
            continue
        if row.action == "reword":
            if not row.was or not row.now or row.was == row.now:
                out.append(f"Delta {name}: reword needs the words under Was and under Now")
            elif _PLACEHOLDER.search(row.was) or _PLACEHOLDER.search(row.now):
                out.append(f"Delta {name}: Was or Now is still a placeholder")
            else:
                out += [f"Delta {p}" for p in landing.reword(bodies[row.feat], row)[1]]
            continue
        if row.action == "add":
            if row.targets != [landing.NEW]:
                out.append(f"Delta {name}: an added criterion has target 'new'")
        else:
            acs = _acs(bodies[row.feat])
            for target in row.targets:
                if target not in acs:
                    rule = target.startswith(("BR-", "NFR-"))
                    why = "reword a rule with Was and Now" if rule else "not an active criterion"
                    out.append(f"Delta {target}: {why} of {row.feat}")
                elif target in seen:
                    out.append(f"Delta {target}: named twice")
                seen.add(target)
        if row.action != "keep" and (not row.source.strip() or _PLACEHOLDER.search(row.source)):
            word = "a reason" if row.action == "remove" else "a source (the wording it comes from)"
            out.append(f"Delta {name}: {row.action} needs {word}")
    return out


def _check_criteria(cr: str, rows: list[landing.Row], blocks: dict[str, Criterion]) -> list[str]:
    out: list[str] = []
    actions = {t: row.action for row in rows if row.action != "reword" for t in row.targets}
    wanted = {t for t, action in actions.items() if action == "change"}
    adds = [row.feat for row in rows if row.action == "add"]
    several = len({*adds}) > 1
    covered: set[str] = set()
    fresh: list[str] = []
    for item in blocks.values():
        if not item.id.startswith(f"{cr}-AC-"):
            out.append(f"{item.id}: a criterion of {cr} is named {cr}-AC-<n>")
        if item.changes == landing.NEW:
            fresh.append(item.story or (adds[0] if adds and not several else ""))
            if several and not item.story:
                out.append(f"{item.id}: say which story it is added to (Changes: new FEAT-NNN)")
        elif item.changes in wanted and item.changes not in covered:
            covered.add(item.changes)
        elif item.changes in covered:
            out.append(f"{item.id}: {item.changes} already has a changed criterion")
        elif item.changes in actions:
            out.append(f"{item.id}: Changes {item.changes}, but Delta says {actions[item.changes]}")
        else:
            out.append(f"{item.id}: Changes must be `new` or a criterion the Delta table changes")
        for word in ("given", "when", "then"):
            value = getattr(item, word)
            if not value:
                out.append(f"{item.id}: needs a {word.title()} line")
            elif _PLACEHOLDER.search(value):
                out.append(f"{item.id}: {word.title()} is still a placeholder")
        if _PLACEHOLDER.search(item.title):
            out.append(f"{item.id}: the title is still a placeholder")
    out += [
        f"Delta changes {target}: write its changed criterion under Delta criteria "
        f"(### {cr}-AC-<n> with `Changes: {target}`)"
        for target in sorted(wanted - covered)
    ]
    if len(fresh) != len(adds):
        out.append(
            f"Delta adds {len(adds)} criterion(s) but Delta criteria holds {len(fresh)} with "
            "`Changes: new`"
        )
    return out


def _acs(body: str) -> dict[str, markdown.AcBlock]:
    return markdown.ac_blocks(markdown.sections(body).get("Acceptance criteria"))


def bases(fm: dict[str, Any], home: str) -> dict[str, str]:
    """The hash each story had when the CR was opened, or last rebased."""
    others = fm.get("base_hashes")
    return {home: str(fm.get("base_hash") or ""), **(others if isinstance(others, dict) else {})}


def pending(fm: dict[str, Any], home: str) -> list[str]:
    """The stories whose text does not carry the change yet."""
    done = [bare(a) for a in fm.get("landed") or []]
    return [feat for feat in affected(fm, home) if feat not in done]


def _unlanded(body: str, landed: str) -> list[str]:
    """Proposed wording that the Delta carries into no story: it would stay in the CR, unread."""
    section = markdown.sections(body).get("Proposed wording")
    if section is None:
        return []

    def plain(text: str) -> str:
        return " ".join(re.sub(r"[>*`]|^\s*-\s", " ", text, flags=re.M).split())

    landed = plain(landed)
    lines = section.text.split("Proposed:", 1)[-1].splitlines()
    lost = [line for line in map(plain, lines) if line and line not in landed]
    return [
        f"Proposed wording is in no Delta row: {line[:80]!r}; add a reword row (its rule or "
        "criterion as Target, the old words under Was, the new under Now) or delete the line"
        for line in lost
    ]


def check(base: Path, feat: str, cr: str) -> dict[str, Any]:
    """Everything that keeps a CR from being accepted; `pass` is true when nothing does.

    `size` says how big the change is and which form suits it, and `notes` names what the owner
    may want to know; neither holds the CR back."""
    feat, path = locate(base, cr, feat)
    try:
        fm, body, _ = _read(path)
    except ValueError as exc:
        return {"cr": cr, "feature": feat, "findings": [str(exc)], "pass": False}
    findings = _check_front(base, feat, cr, fm)
    stories = pending(fm, feat)
    missing = [s for s in stories if not paths.feature_doc(base, s).is_file()]
    if missing:
        findings += [f"{s} has no feature" for s in missing]
        return {"cr": cr, "feature": feat, "findings": findings, "pass": False}
    findings += _check_bases(base, feat, cr, fm)
    bodies = {s: landing.story_body(base, s) for s in affected(fm, feat)}
    rows = landing.rows(delta_rows(body), affected(fm, feat), bodies)
    known = {row.feat for row in rows}
    findings += [f"Delta: {s} is not in affects" for s in sorted(known - {"", *bodies})]
    blocks = criteria(body)
    # Table and criteria must match for every story, also one that has its new text already.
    unmatched = _check_criteria(cr, rows, blocks)
    rows = [row for row in rows if not row.feat or row.feat in stories]
    if not known:
        findings.append(
            "Delta table is empty: name the criteria this change adds, changes or removes"
        )
    findings += [f"Delta names nothing of {s}" for s in stories if known and s not in known]
    held = _check_rows(cr, rows, bodies) + unmatched
    findings += held
    if not held:
        landed = {s: landing.rewrite(bodies[s], s, rows, blocks, cr) for s in stories}
        for story in stories:
            findings += landed[story].problems
        findings += _unlanded(body, " ".join(text.body for text in landed.values()))
    acs = {ac: s for s, text in bodies.items() for ac in _acs(text)}
    changed = {t for row in rows if row.action in ("change", "remove") for t in row.targets}
    for item in must_not_change(body):
        if item not in acs:
            findings.append(f"Must not change: {item} is not an active criterion of {feat}")
        elif item in changed:
            findings.append(f"Must not change: {item} is changed or removed by the Delta")
    if _PLACEHOLDER.search(markdown.sections(body).get("Why", markdown.Section("", 0)).text):
        findings.append("Why is still a placeholder")
    return {
        "cr": cr,
        "feature": feat,
        "stories": affected(fm, feat),
        "status": fm.get("status"),
        "rows": [
            {"story": r.feat, "target": ", ".join(r.targets), "action": r.action} for r in rows
        ],
        "criteria": sorted(blocks),
        "keep": guarded(base, feat, cr) if not held else must_not_change(body),
        "size": size(rows, bodies),
        "notes": _notes(base, rows, bodies),
        "findings": findings,
        "pass": not findings,
    }


def size(rows: list[landing.Row], bodies: dict[str, str]) -> dict[str, Any]:
    """How big a change is, and the form that suits it. Advice only: the person decides."""
    count = {action: 0 for action in ACTIONS}
    for row in rows:
        if row.action in count:
            reached = landing.reworded(row, bodies.get(row.feat, "")) if row.was else row.targets
            count[row.action] += len(reached)
    written = count["add"] + count["change"]
    if count["add"] >= 4 and count["add"] > count["change"] + count["remove"]:
        form = "new-feature"
        why = "mostly new behaviour: a feature of its own reads better than a change request"
    elif written > 12:
        form = "split"
        why = "too much to judge in one accept: open one change request per outcome"
    elif written > 4:
        form = "large"
        why = "group the tasks by outcome or layer and build in more than one session"
    elif written:
        form = "medium"
        why = "one accept; one task, or one per layer when both sides change"
    else:
        form = "small"
        why = "the table says it all: one accept, one task"
    stories = sorted({row.feat for row in rows if row.feat})
    return {
        "form": form,
        "why": why,
        "stories": len(stories),
        **{k: v for k, v in count.items() if v},
    }


def _notes(base: Path, rows: list[landing.Row], bodies: dict[str, str]) -> list[str]:
    """Words a reword leaves behind: elsewhere in its stories, in other stories and in pictures."""
    out: list[str] = []
    for words in dict.fromkeys(row.was for row in rows if row.action == "reword" and row.was):
        mine = [row for row in rows if row.was == words]
        for feat in dict.fromkeys(row.feat for row in mine):
            named = {t for row in mine if row.feat == feat for t in row.targets}
            left = [i for i in landing.holding(bodies.get(feat, ""), words) if i not in named]
            if landing.ALL not in named and left:
                out.append(f"{feat} still says {words!r} in {', '.join(left)}")
            pictures = [
                p.name
                for p in sorted(paths.feature_dir(base, feat).rglob("*"))
                if p.suffix in (".svg", ".json") and words in p.read_text(errors="ignore")
            ]
            if pictures:
                out.append(f"{feat}: draw {', '.join(pictures)} again; it says {words!r}")
        others = [f for f in landing.mentions(base, words) if f not in {row.feat for row in mine}]
        if others:
            out.append(f"{', '.join(others)} also says {words!r} and is not in this change")
    return out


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


def refs(value: str, cr: str) -> set[str]:
    """What a CR task traces to: delta criteria, items the Delta names, or the whole CR."""
    found = set(CR_AC.findall(value)) | set(landing.item_ids(CR_AC.sub("", value)))
    return found | ({cr} if cr in _CR_REF.findall(value) else set())


def to_build(base: Path, feat: str, cr: str) -> dict[str, str]:
    """What the CR's tasks must meet: each delta criterion, reworded item and withdrawn criterion
    of a story whose building began, with its story."""
    fm, body, _ = _read(paths.cr_file(base, feat, cr))
    applied = str(fm.get("status")) == "applied"
    stories = affected(fm, feat) if applied else pending(fm, feat)
    out: dict[str, str] = {}
    blocks = criteria(body)
    for row in story_rows(base, feat, cr):
        if row.feat not in stories:
            continue
        if row.action == "add":
            out |= {
                c.id: row.feat
                for c in blocks.values()
                if c.changes == landing.NEW and (c.story or row.feat) == row.feat
            }
        elif row.action == "change":
            out |= {c.id: row.feat for c in blocks.values() if c.changes in row.targets}
        elif row.action in ("reword", "remove"):
            words = row.now if applied else row.was
            for target in landing.reworded(row, landing.story_body(base, row.feat), words):
                out.setdefault(target, row.feat)
    return out


def _tasks_body(base: Path, feat: str, cr: str, title: str) -> str:
    number = next_task_number(base, feat)
    return (
        f"### TASK-{feat.split('-')[1]}-{number} — {title}\n"
        f"Traces to: {cr}\n"
        f"Do: make every Delta row of {cr} true\n"
    )


def draft_tasks(base: Path, feat: str, cr: str) -> Path:
    """Write the CR's tasks file: one task that meets the whole request, numbered after every task
    of its home story. It is a complete draft (no placeholders): the agent names the layer, says
    what to do and splits it where work differs by layer or outcome, then the owner confirms
    (`chain.py confirm FEAT --tasks --cr CR --by …`). Never overwrites a file."""
    feat, path = locate(base, cr, feat)
    problems = tasks_gate(base, feat, cr)
    if problems:
        raise ValueError("; ".join(problems))
    target = paths.cr_tasks_file(base, feat, cr)
    if target.is_file():
        raise ValueError(f"{target.name} exists; edit it, or update it after the CR changed")
    cr_fm, _, text = _read(path)
    if not to_build(base, feat, cr):
        raise ValueError(f"{cr} has nothing to build")
    title = str(cr_fm.get("title") or cr)
    fm = {"feat": feat, "cr": cr, "status": "draft", "spec_hash": cr_hash(text)}
    fsio.atomic_write(target, frontmatter.render(fm, _tasks_body(base, feat, cr, title)))
    return target


def check_tasks(base: Path, feat: str, cr: str) -> list[str]:
    """Why the CR's tasks cannot be confirmed; empty when they are sound."""
    path = paths.cr_tasks_file(base, feat, cr)
    if not path.is_file():
        return [f"{cr}: no tasks file; write the tasks first (chain.py draft {feat} --cr {cr})"]
    try:
        fm, body, _ = _read(path)
        wanted = set(to_build(base, feat, cr))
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
    traced: set[str] = set()
    for tid, block in blocks.items():
        if not tid.startswith(f"TASK-{prefix}-"):
            out.append(f"{tid}: a task of {feat} is TASK-{prefix}-<n>")
        if tid in held:
            out.append(f"{tid}: already a task of {held[tid]}; a CR task takes a free number")
        found = refs(block.field_line("Traces to"), cr)
        if not found:
            out.append(
                f"{tid}: Traces to must name {cr}, a delta criterion ({cr}-AC-<n>) or an item its "
                "Delta names"
            )
        for ref in sorted(found - wanted - {cr}):
            out.append(f"{tid}: traces to {ref}, which {cr} does not have")
        traced |= wanted if cr in found else found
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
        f"Approach: change what {cr} names on top of what is built; every other criterion keeps "
        "its test.\n"
        f"Read first: {parent.relative_to(base).as_posix() if parent.is_file() else 'None'}\n"
        f"{(commands or 'Commands: test `make test` · gate `make check`').strip()}\n",
        f"## Feature DoD\n\n- Every row of {cr} is proven by a test; the tests of every other "
        f"criterion still pass; the gate is green.\n{_review_line(base, feat, blocks)}",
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


def _review_line(base: Path, feat: str, blocks: dict[str, markdown.TaskBlock]) -> str:
    """The design review of a change to a feature with screens, for the plan's DoD. A task with
    no layer in its title may build one, so it counts; the planner writes `None — <reason>`
    when it does not."""
    from kitlib import designreview

    skill = designreview.reviewer(base)
    layers = {markdown.task_layer(b.title) for b in blocks.values()}
    if not skill or not layers & {None, *schema.UI_TASK_LAYERS}:
        return ""
    return designreview.dod_line(skill) + "\n" if designflow.draws_ui(base, feat) else ""


def review_waits(base: Path, feat: str, cr: str, but: tuple[str, ...] = ()) -> list[str]:
    """What the design review still needs before the last open task of the change is done: the
    change lands with that task, so nothing could be corrected in it afterwards. `but` names
    the tasks about to be done."""
    from kitlib import designreview

    states = {t: markdown.task_progress(b) for t, b in task_blocks(base, feat, cr).items()}
    if any(s != "done" for t, s in states.items() if t not in but):
        return []
    if not designreview.needed(base, feat, cr):
        return []
    return designreview.waits(base, feat, cr)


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
    if state == "done" and (waits := review_waits(base, feat, cr, but=(tid,))):
        raise ValueError(f"{tid} is the last task of {cr}. " + "; ".join(waits))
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
    with Evidence and everything it changes is traced by a done task. Applying it writes the new
    text into every story that did not have it yet (`land`)."""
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
        writes, out["stories"] = landing_writes(base, feat, cr, pending(fm, feat))
        for target, text in writes.items():
            fsio.atomic_write(target, text)
        after = "applied"
    if after != before:
        progress.set_status(path, after)
    out.update(status=after, previous=before, criteria_missing_evidence=missing)
    return out


def _missing_evidence(base: Path, feat: str, cr: str, blocks: dict) -> list[str]:
    wanted = to_build(base, feat, cr)
    covering: dict[str, list[str]] = {item: [] for item in wanted}
    for tid, block in blocks.items():
        found = refs(block.field_line("Traces to"), cr)
        for item in wanted if cr in found else found & set(wanted):
            covering[item].append(tid)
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


# ---- landing: the story text follows the change ------------------------------------------------


def _reword_values(value: Any, rows: list[landing.Row]) -> Any:
    if isinstance(value, str):
        for row in rows:
            value = value.replace(row.was, row.now)
        return value
    if isinstance(value, dict):
        return {k: _reword_values(v, rows) for k, v in value.items()}
    return value


def _recap(doc: Path, before: str, after: str, rows: list[landing.Row]) -> dict[str, Any] | None:
    """The story's recap for its new body. New words alone do not make its brief wrong, so a brief
    that fitted the old body keeps fitting."""
    from kitlib import recap

    stored = (frontmatter.parse(before).fm or {}).get(recap.KEY)
    fresh = recap.build(doc, after) if isinstance(stored, dict) else None
    if fresh and fresh.get("brief") and all(row.action == "reword" for row in rows):
        fresh["brief"] = _reword_values(fresh["brief"], rows)
        if stored.get("brief_for") in (recap.brief_hash(before), stored.get("body")):
            fresh["brief_for"] = recap.brief_hash(after)
    return fresh


def _accept_line(text: str, signoffs: list, today: str) -> str:
    line = f"self | accept | sha256:{hashing.short(hashing.draft_hash(text))} | {today}"
    found, n = line, 1
    while found in [str(s) for s in signoffs]:
        n += 1
        found = f"{line} #{n}"
    return found


def landing_writes(
    base: Path, feat: str, cr: str, stories: list[str], cr_text: str | None = None
) -> tuple[dict[Path, str], dict[str, Any]]:
    """The files that write the change into the text of `stories`, and what becomes of each.

    The owner's accept of the CR is the accept of the new text, so a story that was accepted gets
    an accept line for it and stays accepted. Tasks and plans already written keep standing for a
    story whose building began; for one not started they go stale unless the change only rewords
    text its tasks never quote. `cr_text` is the CR's text when it is about to change too."""
    path = paths.cr_file(base, feat, cr)
    cr_text = cr_text or path.read_text(encoding="utf-8")
    fm, body = frontmatter.split(cr_text)
    rows, blocks = story_rows(base, feat, cr), criteria(body)
    today = date.today().isoformat()
    added = dict(fm.get("added") or {})
    writes: dict[Path, str] = {}
    out: dict[str, Any] = {}
    for story in stories:
        new = landing.rewrite(landing.story_body(base, story), story, rows, blocks, cr)
        if new.problems:
            raise ValueError(f"{cr} cannot be written into {story}: {new.problems[0]}")
        doc = paths.feature_doc(base, story)
        text = doc.read_text(encoding="utf-8")
        old_fm, old_hash = frontmatter.parse(text).fm or {}, hashing.draft_hash(text)
        started = bool(increment.touched(base, story))
        mine = [r for r in rows if r.feat == story]
        wide = [r for r in mine if r.action == "reword" and landing.ALL in r.targets]
        changed = {
            k: _reword_values(old_fm[k], wide)
            for k in ("title", "jira_summary")
            if wide and k in old_fm
        }
        landed = frontmatter.render({**old_fm, **changed}, new.body)
        fresh = _recap(doc, text, landed, mine)
        if fresh:
            landed = frontmatter.update(landed, {"recap": fresh})
        signoffs = list(old_fm.get("signoffs") or [])
        if signoffs:
            line = _accept_line(landed, signoffs, today)
            landed = frontmatter.update(landed, {"signoffs": [*signoffs, line]})
        digest, meta = hashing.draft_hash(landed), dict(old_fm.get(taskdoc.META) or {})
        tasks = taskdoc.section_text(text)
        stale = tasks is not None and meta.get("spec_hash") != old_hash
        if tasks is not None and not stale:
            quiet = all(r.action == "reword" and r.was not in tasks for r in mine)
            stale = not (started or quiet)
            if not stale:
                meta["spec_hash"] = digest
                landed = frontmatter.update(landed, {taskdoc.META: meta})
        writes[doc] = landed
        if started:
            added |= new.added
        writes |= _rebase_others(base, cr, story, old_hash, digest, mine, writes)
        out[story] = {"added": sorted(new.added.values()), "tasks_stale": stale}
    values: dict[str, Any] = {"landed": [*(fm.get("landed") or []), *stories]}
    if added:
        values["added"] = added
    writes[path] = frontmatter.update(cr_text, values)
    return writes, out


def _rebase_others(
    base: Path,
    cr: str,
    story: str,
    old: str,
    new: str,
    rows: list[landing.Row],
    writes: dict[Path, str],
) -> dict[Path, str]:
    """Other open requests on the same story keep standing when they touch other items of it."""
    moved = {t for r in rows for t in r.targets}
    out: dict[Path, str] = {}
    for home, other in touching(base, story):
        path = paths.cr_file(base, home, other)
        text = writes.get(path) or path.read_text(encoding="utf-8")
        fm = frontmatter.parse(text).fm or {}
        if other == cr or fm.get("status") in CLOSED or bases(fm, home).get(story) != old:
            continue
        theirs = {t for r in story_rows(base, home, other) if r.feat == story for t in r.targets}
        if landing.ALL not in moved | theirs and not (moved & theirs) - {landing.NEW}:
            out[path] = _with_bases(text, home, {story: new})
    return out


def _with_bases(text: str, home: str, hashes: dict[str, str]) -> str:
    fm = frontmatter.parse(text).fm or {}
    values: dict[str, Any] = {}
    if home in hashes:
        values["base_hash"] = hashes[home]
    others = {k: v for k, v in hashes.items() if k != home}
    if others:
        values["base_hashes"] = {**(fm.get("base_hashes") or {}), **others}
    return frontmatter.update(text, values)


def rebase(base: Path, feat: str, cr: str) -> dict[str, str]:
    """Bind an open CR to its stories as they stand now, after someone read them again."""
    feat, path = locate(base, cr, feat)
    fm = _guard_open(base, feat, cr, "rebase")
    hashes = {
        story: hashing.draft_hash(paths.feature_doc(base, story).read_text(encoding="utf-8"))
        for story in pending(fm, feat)
    }
    fsio.atomic_write(path, _with_bases(path.read_text(encoding="utf-8"), feat, hashes))
    return hashes


def proven_elsewhere(base: Path, feat: str) -> set[str]:
    """Criteria of a story that an applied CR added and its own tasks proved."""
    out: set[str] = set()
    for home, cr in touching(base, feat):
        fm = _read(paths.cr_file(base, home, cr))[0]
        added = fm.get("added")
        out |= set(added.values()) if isinstance(added, dict) else set()
    return out


# ---- state: what a reader (the chain board, the console) shows -------------------------------


def state_of(base: Path, feat: str, cr: str) -> dict[str, Any]:
    """One CR, as the console and `chain.py status` read it.

    Keys: id, feature, title, status, subtype, stage (accept, tasks, plan, build, done,
    withdrawn), accept {state none|fresh|stale, by}, tasks {state missing|stale-cr|unconfirmed|
    stale|confirmed, by, tasks}, stories (every story it changes, its home first),
    plan {state missing|stale-tasks|present, covered, tasks},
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
        "stories": affected(fm, feat),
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
        "changes": sorted(to_build(base, feat, cr)),
        "must_not_change": guarded(base, feat, cr),
        "done_tasks": done_tasks,
        "blockers": blockers,
        "next": nxt,
        "created": fm.get("created"),
        "path": path.relative_to(base).as_posix(),
    }


def states(base: Path, feat: str) -> list[dict[str, Any]]:
    """Every nested CR that changes one feature, in ID order, also one kept under another story."""
    return [state_of(base, home, cr) for home, cr in touching(base, feat)]


def all_states(base: Path) -> dict[str, list[dict[str, Any]]]:
    """Home feature ID -> the nested CRs kept under it, each once (data export, boards)."""
    out: dict[str, list[dict[str, Any]]] = {}
    for path in paths.nested_cr_files(base):
        feat, cr = path.parents[2].name, path.parent.name
        out.setdefault(feat, []).append(state_of(base, feat, cr))
    return out


def open_for(base: Path, feat: str) -> list[str]:
    """IDs of the feature's nested CRs that are not applied or withdrawn."""
    return [s["id"] for s in states(base, feat) if s["status"] not in CLOSED]


def open_rows(base: Path, scope: str, stories: set[str] | None = None) -> list[dict[str, Any]]:
    """Each open change as a hand-off row (kitlib/handoff.py), so "what is next" never misses one.

    Nested ones, and in-place ones whose feature was not edited yet (after the edit the feature's
    own accept is what waits). `stories` keeps only the changes that reach these features."""
    rows = []
    for home, found in all_states(base).items():
        for state in found:
            if state["status"] not in CLOSED and (not stories or stories & set(state["stories"])):
                rows.append(
                    {
                        "id": f"{scope}:{state['id']}",
                        "kind": "cr",
                        "feature": home,
                        "stage": state["stage"],
                        "tasks": state["tasks"]["state"],
                        "blockers": state["blockers"],
                        "next": state["next"],
                    }
                )
    folder = base / paths.CHANGES
    for path in sorted(folder.glob("CR-*.md")) if folder.is_dir() else []:
        fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
        if fm.get("subtype") != "in-place" or fm.get("status") not in OPEN:
            continue
        feat = str(fm.get("base") or "").split(":")[-1]
        doc = paths.feature_doc(base, feat)
        if (stories and feat not in stories) or not doc.is_file():
            continue
        if hashing.draft_hash(doc.read_text(encoding="utf-8")) == fm.get("base_hash"):
            cr = str(fm.get("id"))
            rows.append(
                {
                    "id": f"{scope}:{cr}",
                    "kind": "cr",
                    "feature": feat,
                    "stage": "edit",
                    "tasks": "",
                    "blockers": [],
                    "next": f"fill the Delta of {cr}, edit {feat} top down, then accept it again",
                }
            )
    return rows


# ---- creating -----------------------------------------------------------------------------------


def _table(header: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
    return "\n".join([*out, *("| " + " | ".join(row) + " |" for row in rows)])


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def reword_delta(base: Path, stories: list[str], was: str, now: str) -> str:
    """The whole Delta of a change of words: per story, the items that hold them, or `all` when
    they also stand outside a criterion or rule."""
    rows = []
    for feat in stories:
        body = landing.story_body(base, feat)
        items = landing.holding(body, was)
        inside = {n for item in items for n in landing.spans(body)[item]}
        lines = body.splitlines()
        loose = [n for n in landing.open_lines(body) if was in lines[n - 1] and n not in inside]
        target = landing.ALL if loose or not items else ", ".join(items)
        rows.append([feat, target, "reword", f'"{_cell(was)}"', f'"{_cell(now)}"'])
    return _table(["Story", "Target", "Action", "Was", "Now"], rows)


def stub_delta(base: Path, stories: list[str], cr: str) -> tuple[str, str]:
    """(Delta table, Delta criteria) a new CR starts from: per story one criterion to change, and
    one criterion to add. The author rewrites them; `check` refuses what is still a placeholder."""
    rows = []
    for feat in stories:
        acs = sorted(feature_criteria(base, feat))
        rows.append([feat, acs[0] if acs else "AC-000-0", "change", "<the new wording's source>"])
    first = rows[0][1]
    rows.append([stories[0], landing.NEW, "add", "<the new criterion's source>"])
    blocks = (
        f"### {cr}-AC-1 — <what {first} now says>\n\nChanges: {first}\n\n{_STEPS}\n\n"
        f"### {cr}-AC-2 — <the added behaviour>\n\nChanges: new"
        f"{' ' + stories[0] if len(stories) > 1 else ''}\n\n{_STEPS}"
    )
    return _table(["Story", "Target", "Action", "Source"], rows), blocks


def record_body(
    base: Path,
    stories: list[str],
    cr: str,
    title: str,
    why: str,
    wording: tuple[str, str] | None = None,
    words: tuple[str, str] | None = None,
) -> str:
    """The body of a new CR: complete when it only changes words, else a stub to fill in."""
    if words:
        delta, blocks = reword_delta(base, stories, *words), ""
    else:
        delta, blocks = stub_delta(base, stories, cr)
    quoted = ""
    if wording:
        current, proposed = ("\n".join("> " + ln for ln in w.strip().splitlines()) for w in wording)
        quoted = f"\n## Proposed wording\n\nCurrent:\n\n{current}\n\nProposed:\n\n{proposed}\n"
    return (
        f"# {title}\n\n## Why\n\n{why}\n\n## Delta\n\n{delta}\n\n"
        "Everything this table does not name stays as it is.\n"
        + (f"\n## Delta criteria\n\n{blocks}\n" if blocks else "")
        + quoted
    )
