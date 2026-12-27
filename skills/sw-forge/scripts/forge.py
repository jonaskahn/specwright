#!/usr/bin/env python3
"""Per-task status: record what the code elsewhere proved, and let the feature follow.

    forge.py status TASK-001-1 planned
    forge.py status TASK-001-1 in-progress
    forge.py status TASK-001-1 done --check format=0 --check lint=0 --check test=0 \
        --evidence "make test -> 42 passed, exit 0"
    forge.py status TASK-001-1 blocked --reason "BR-001 undefined for tiers above 3"
    forge.py plan --feat FEAT-NNN       mark every not-started task planned
    forge.py plan --feat FEAT-NNN --cr CR-NNN [TASK-NNN-N]
    forge.py status TASK-NNN-N done --cr CR-NNN --evidence "..."
                                        the same for the tasks of a nested change request
    forge.py show --feat FEAT-NNN
    forge.py session start FEAT-NNN/1   a build session: note it, start its tasks
    forge.py session end FEAT-NNN/1 --check test=0 ... --evidence "make test -> green" [--dod]
        [--done TASK...] [--blocked TASK... --reason "..."]
                                        write every task back, verify the feature after its last
                                        one, rebuild the boards and say what to ask the person
    forge.py verify --feat FEAT-NNN --check format=0 --check lint=0 --check test=0 \
        --check coverage=0 --check gate=0 [--check e2e=0] --dod --evidence "make check -> green"
    forge.py preview --feat FEAT-NNN    how to start the app in the dev environment to see it
    forge.py concern TASK-001-1 --kind cache --title "List reads repeat per row" \
        --evidence "list 1.8 s p95, 40 queries" [--absorbed "what changed" | --block]

`concern` records a technical concern the builder found (kitlib/concerns.py). `--absorbed`: fixed
inside this in-progress task with no criterion, stack item or file outside the plan changed;
it is closed and listed once at the next finish. Otherwise it stays open for a person, and
`--block` also sets the task blocked on it while the rest of the work goes on.

When `verify` makes the feature `done`, its output carries `see_it`: the question to ask the
person ("See it now?") and how the app starts (kitlib/runapp.py). On a yes the agent starts
that command in the background, gives the address and how to stop it; this script never
starts anything itself.

A plan with a `## Verify` section (kitlib/verify.py) turns done into proof: a task is done
only with every task-level check it names reported as exit 0, and the feature only after
`verify` reports the whole gate, coverage included, and every Feature DoD line met. The
builder runs the commands; this script never does. When the Feature DoD has a `Design review:`
line, both also wait for the saved review of the built screens (kitlib/designreview.py) and
print its next step; `--dod` alone does not meet it.

In the `agents` audience done also names the test of each criterion, and the test must be in its
file (kitlib/proof.py): `--proof "AC-001-1=tests/test_refund.py::test_day_9"`, once per criterion.

Writes only the task's `Status:`, `Evidence:` and `Blocked because:` lines in the feature's
`## Tasks` section, then the `status:` of each plan
and the feature when the tasks move them (kitlib/progress.py, _shared/references/status-map.md):
a plan is ready once every task it covers is planned, the feature is `in-development` once a task
starts and `done` only when every task is done AND every acceptance criterion has evidence.
When the project has data files (the console was opened or data exported), they are rebuilt
after every change, so sw-view shows the new state at once (kitlib/live.py).
Exit codes: 0 written, 1 refused (no evidence, unknown task), 2 usage or unreadable data.
"""

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

_here = Path(__file__).resolve().parent
_source_shared = _here.parent.parent / "_shared" / "scripts"
_local_shared = _here.parent / "_shared" / "scripts"
_shared = _local_shared if _local_shared.is_dir() else _source_shared
if not (_shared / "kitlib").is_dir():
    sys.exit(
        f"error: shared library missing at {_shared}/kitlib; "
        "reinstall this skill from a zip that includes its _shared folder"
    )
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from kitlib import (  # noqa: E402
    activity,
    blockers,
    chain,
    changes,
    checkpoint,
    claims,
    concerns,
    dataformat,
    designreview,
    forge_scope,
    frontmatter,
    graph,
    ids,
    increment,
    live,
    markdown,
    paths,
    plan_doc,
    progress,
    proof,
    recap,
    recordops,
    schema,
    task_validation,
    taskdoc,
    verify,
    workspace,
)
from kitlib import identity as people  # noqa: E402

STATES = ("not-started", "planned", "in-progress", "done", "blocked")


def sync_feature(base: Path, feat: str, root: Path | None = None) -> dict:
    """Recompute plan and feature status from the tasks (kitlib/progress.py)."""
    scope = str(workspace.load(base / "project.yaml")["scope"])
    root = root or workspace.find_root(base) or base
    data = progress.sync(root, scope, feat)
    data["open_questions"] = [q for q, _ in blockers.open_questions(base, scope, feat)]
    return data


def _ready_plan(base: Path, feat: str) -> None:
    """A draft plan becomes ready once every task it covers is planned and the plans pass."""
    blocks = progress.task_blocks(base, feat)
    if not blocks:
        return
    findings = None
    for plan in paths.plans_of(base, feat):
        if progress.status_of(plan) != "draft":
            continue
        wanted = chain.covers(frontmatter.parse(plan.read_text(encoding="utf-8")).fm)
        mine = blocks if wanted == chain.ALL else {t: blocks[t] for t in wanted if t in blocks}
        if not mine or any(markdown.task_progress(b) == "not-started" for b in mine.values()):
            continue
        if findings is None:
            findings = task_validation.plan_findings(base, feat)
        if not findings:
            progress.set_status(plan, "ready")


def mark_planned(root: Path, args) -> dict:
    """`plan [TASK]`: set planned on one task, or on every task of --feat."""
    item = args.task or args.feat
    if not item:
        raise ValueError("plan needs a TASK id or --feat FEAT-NNN")
    if args.task and args.tasks:
        raise ValueError("use either one TASK id or --tasks, not both")
    scope = workspace.resolve(root, args.scope, item, Path(args.cwd).resolve(), True)
    base = workspace.scope_dir(root, scope)
    if args.task:
        parsed_task = ids.parse_task(args.task.split(":")[-1])
        if parsed_task is None:
            raise ValueError(f"not a task id: {args.task}")
        feat, targets = f"FEAT-{parsed_task[0]:03d}", [args.task.split(":")[-1]]
    else:
        feat = args.feat.split(":")[-1]
        targets = None
    increment.guard(base, feat, "plan again")
    text = taskdoc.text(base, feat)
    if text is None:
        raise ValueError(f"no tasks for {feat}")
    blocks = markdown.task_blocks(frontmatter.parse(text).body)
    if args.tasks:
        targets = [t.split(":")[-1] for t in args.tasks]
    targets = targets or sorted(
        tid for tid, block in blocks.items() if markdown.task_progress(block) == "not-started"
    )
    plan = plan_doc.load(base, feat)
    if plan is None:
        raise ValueError(f"{feat}: write the detailed plan section first")
    held_by = chain.concern_problems(base, feat)
    if held_by:
        raise ValueError("; ".join(held_by))
    _not_taken(base, feat, targets, blocks)
    budget = _session_budget(root, scope)
    for tid in targets:
        if tid not in blocks:
            raise ValueError(f"{feat} has no active task {tid}")
        held = blockers.blocking_task_questions(base, scope, feat, tid)
        if held:
            names = ", ".join(q for q, _ in held)
            raise ValueError(
                f"{tid}: open blocking question(s) {names}; answer them first with "
                "record.py q answer, which writes the decision back into the feature and plan"
            )
        state = markdown.task_progress(blocks[tid])
        if state in ("in-progress", "done", "blocked"):
            raise ValueError(f"{tid} is {state}; forge never rewrites frozen task status")
        section = plan.tasks.get(tid)
        if section is None:
            raise ValueError(
                f"{feat}: no plan section for {tid}; write the detailed plan section first"
            )
        problems = task_validation.section_findings(section)
        if problems:
            raise ValueError(f"{tid}: incomplete plan section: {'; '.join(problems[:3])}")
        touched = len({p.removeprefix("new:") for p in section.touches()})
        if touched > budget:
            raise ValueError(
                f"{tid} alone touches {touched} files, more than one session ({budget}); "
                "split it with the BA in sw-craft, then plan again"
            )
        text = progress.rewrite_block(
            text, tid, {"Status": "planned", "Status by": people.short(base)}
        )
    taskdoc.write(base, feat, text)
    _ready_plan(base, feat)
    data = {"feature": feat, "planned": targets, **sync_feature(base, feat, root)}
    warnings = _waits_on_open(root, scope, targets) + claims.overlap(base, feat, targets)
    if warnings:
        data["warnings"] = warnings
    _share_later(root, scope, base, feat, f"{feat} planned by {claims.me(base)}")
    live.refresh_if_shown(root, scope)
    return data


def cr_tasks(root: Path, args) -> dict:
    """`plan` and `status` with `--cr`: move the tasks of a nested change request. The CR and
    its plan follow (kitlib/changes.py); the feature's own tasks are never touched."""
    item = args.task or getattr(args, "feat", None)
    if not item:
        raise ValueError(f"{args.command} --cr needs a TASK id or --feat FEAT-NNN")
    scope = workspace.resolve(root, args.scope, item, Path(args.cwd).resolve(), True)
    base = workspace.scope_dir(root, scope)
    parsed_task = ids.parse_task(args.task.split(":")[-1]) if args.task else None
    if args.task and parsed_task is None:
        raise ValueError(f"not a task id: {args.task}")
    feat = f"FEAT-{parsed_task[0]:03d}" if parsed_task else item.split(":")[-1]
    feat, _ = changes.locate(base, args.cr, feat)
    blocks = changes.task_blocks(base, feat, args.cr)
    if args.command == "status":
        tid = args.task.split(":")[-1]
        evidence = args.evidence or ""
        if args.state == "done" and evidence.strip():
            plan, tests = _change_plan(base, feat, args.cr), proof.parse(args.proof)
            evidence = _change_proven(root, base, feat, args.cr, plan, {tid}, evidence, tests)
        result = changes.set_task_status(
            base, feat, args.cr, tid, args.state, evidence, args.reason or ""
        )
        _share_later(root, scope, base, feat, f"{args.cr} {tid} {args.state}")
        return {"cr": args.cr, "task": tid, "state": args.state, "cr_status": result["status"]}
    wanted = [t.split(":")[-1] for t in (args.tasks or ([args.task] if args.task else []))]
    targets = wanted or sorted(
        tid for tid, block in blocks.items() if markdown.task_progress(block) == "not-started"
    )
    # Planned like any tasks: no open station concern, nobody else's claim, no blocking question.
    held_by = chain.concern_problems(base, feat)
    if held_by:
        raise ValueError("; ".join(held_by))
    _not_taken(base, feat, targets, blocks)
    for tid in targets:
        held = blockers.blocking_task_questions(base, scope, feat, tid)
        if held:
            names = ", ".join(q for q, _ in held)
            raise ValueError(f"{tid}: open blocking question(s) {names}; answer them first")
    result = {}
    for tid in targets:
        result = changes.set_task_status(base, feat, args.cr, tid, "planned")
    _share_later(root, scope, base, feat, f"{args.cr} planned by {claims.me(base)}")
    return {"cr": args.cr, "planned": targets, "cr_status": result.get("status")}


def _started_first(tid: str, block) -> None:
    """Status first and last: a task is marked in-progress as the first step of its work, so
    `done` (the last step) is refused on a task that never started."""
    state = markdown.task_progress(block)
    if state != "in-progress":
        raise ValueError(
            f"{tid} is {state}; mark it in-progress as the first step of the work "
            f"(forge.py status {tid} in-progress), then done as the last"
        )


def _session_budget(root: Path, scope: str | None) -> int:
    """Files one coding session may touch (`workspace.py governance set session`)."""
    size = workspace.governance(root, scope).get("session", "medium")
    return schema.SESSION_BUDGET.get(size, schema.SESSION_BUDGET["medium"])


def _not_taken(base: Path, feat: str, targets: list[str], blocks: dict) -> None:
    """Plans run in parallel; a task someone else holds is theirs until they let it go."""
    user = claims.me(base)
    taken = {
        t: c
        for t in targets
        if t in blocks and (c := claims.of_block(blocks[t])) and c.get("user") and c["user"] != user
    }
    held = list(taken)
    if held:
        names = "; ".join(f"{t} by {claims.words(taken[t])}" for t in held)
        raise ValueError(
            f"taken: {names}; plan another task, or take it over only after that person's "
            f'yes: forge.py takeover {held[0]} --reason "..." --confirm'
        )


def _waits_on_open(root: Path, scope: str, targets: list[str]) -> list[str]:
    """Warnings: a target whose dependencies are not done yet starts only once they are."""
    out = []
    for tid in targets:
        waits = progress.unmet_dependencies(root, scope, tid)
        if waits:
            out.append(f"{tid} starts only after {', '.join(waits)} is done (Depends on)")
    return out


# What `main` shares with the team once the script's own writes and notes are all in.
_SHARE: list[tuple[Path, str, Path, str, str]] = []


def _share_later(root: Path, scope: str, base: Path, feat: str, subject: str) -> None:
    _SHARE.append((root, scope, base, feat, subject))


def _share(root: Path, scope: str, base: Path, feat: str, subject: str) -> None:
    """Commit and push the claim or the result at once, so other machines and the team see it.

    Only the feature's own files (its tasks, its plans, its change requests, its design review)
    and the notes that go with them are taken. A failed push or a clash is a warning on stderr:
    the status is written here either way, and the next share or `checkpoint.py commit` carries it.
    """
    mode = checkpoint.mode_for(root, scope)
    if mode != "push":
        print(
            f"share: checkpoint is {mode}, so this status stays on this machine until it is "
            "pushed; others may plan the same task (checkpoint.py mode --set push)",
            file=sys.stderr,
        )
        if mode == "off":
            return
    names = [claims.feature_file(base, feat), *paths.plans_of(base, feat)]
    names += designreview.files(base, feat)
    for cr in paths.crs_of(base, feat):
        names += [paths.cr_file(base, feat, cr), paths.cr_tasks_file(base, feat, cr)]
        names += paths.cr_plans_of(base, feat, cr)
    claim = [str(p) for p in names if p is not None and p.is_file()]
    result = checkpoint.commit(root, scope, "sw-forge", subject, claim=claim, sync=True)
    print(f"share: {result.line()}", file=sys.stderr)


def set_status(
    root: Path,
    scope: str,
    feat: str,
    tid: str,
    state: str,
    evidence: str | None = None,
    reason: str | None = None,
    given: dict[str, int] | None = None,
    tests: dict[str, str] | None = None,
) -> dict:
    """Write one task's status, or raise ValueError with why it may not move there."""
    base = workspace.scope_dir(root, scope)
    given = given or {}
    increment.guard(base, feat, "change a task status")
    text = taskdoc.text(base, feat)
    if text is None:
        raise ValueError(f"no tasks for {feat}")
    blocks = markdown.task_blocks(frontmatter.parse(text).body)
    if tid not in blocks:
        raise ValueError(f"{feat} has no active task {tid}")
    holder = claims.of_block(blocks[tid]) or {}
    if holder.get("user") and holder["user"] != claims.me(base):
        raise ValueError(
            f"{tid} is taken by {claims.words(holder)}; take it over only after that "
            f'person\'s yes: forge.py takeover {tid} --reason "..." --confirm'
        )
    if state in ("in-progress", "done"):
        # Depends on means "complete first": a task starts only after its dependencies.
        waits = progress.unmet_dependencies(root, scope, tid)
        if waits:
            raise ValueError(f"{tid} waits for {', '.join(waits)} to be done (Depends on)")
    if state == "done" and not (evidence or "").strip():
        raise ValueError("done needs --evidence: the command and its result")
    plan = plan_doc.load(base, feat)
    if state == "done" and verify.has_section(plan):
        missing = verify.check_findings(plan, given, "task")
        if missing:
            raise ValueError(
                f"{tid} is not proven done: " + "; ".join(missing) + " (the plan's Verify)"
            )
    if state == "done":
        _started_first(tid, blocks[tid])
        evidence = _proven(root, base, feat, plan, {tid}, tid, evidence or "", tests or {})
    if state == "blocked" and not (reason or "").strip():
        raise ValueError("blocked needs --reason")
    values = {
        "Status": state,
        "Status by": people.short(base),
        "Evidence": (evidence or "").strip(),
        "Checks": verify.render(given) if state == "done" else "",
        "Blocked because": (reason or "").strip(),
    }
    taskdoc.write(base, feat, progress.rewrite_block(text, tid, values))
    verify.clear(base, feat)  # the code moved: a feature verified before must be again
    if state == "in-progress" and markdown.task_layer(blocks[tid].title) in schema.UI_TASK_LAYERS:
        designreview.reopen(base, feat, tid)  # the screens the owner agreed to are moving
    data = sync_feature(base, feat, root)
    recap.stamp_feature(base, feat)
    live.refresh_if_shown(root, scope)
    return data


def _proven(
    root: Path,
    base: Path,
    feat: str,
    plan,
    finishing: set[str],
    tid: str,
    evidence: str,
    tests: dict[str, str],
) -> str:
    """The evidence of `tid` with the tests of its criteria, or ValueError when a criterion that
    `finishing` completes names no test (kitlib/proof.py)."""
    blocks = progress.task_blocks(base, feat)
    feature = frontmatter.parse(paths.feature_doc(base, feat).read_text(encoding="utf-8"))
    section = markdown.sections(feature.body).get("Acceptance criteria")
    needed = proof.due(section, blocks, finishing) if proof.wanted(base, feat, plan) else []
    problems = proof.findings(root, needed, proof.recorded(blocks), tests)
    if problems:
        raise ValueError("not proven done: " + "; ".join(problems))
    refs = {r.id for r in ids.find_refs(blocks[tid].field_line("Traces to"))}
    return proof.add(evidence, {ac: test for ac, test in tests.items() if ac in refs})


def _unproven(root: Path, base: Path, feat: str, plan, tests: dict[str, str]) -> list[str]:
    """The criteria of a whole feature that still name no test. A feature built before the
    audience asked for one names them at `verify`."""
    if not proof.wanted(base, feat, plan):
        return proof.findings(root, [], {}, tests)
    feature = frontmatter.parse(paths.feature_doc(base, feat).read_text(encoding="utf-8"))
    section = markdown.sections(feature.body).get("Acceptance criteria")
    elsewhere = changes.proven_elsewhere(base, feat)
    needed = [ac for ac in markdown.ac_blocks(section) if ac not in elsewhere]
    return proof.findings(root, needed, proof.recorded(progress.task_blocks(base, feat)), tests)


def _change_proven(root, base, feat, cr, plan, finishing, evidence, tests) -> str:
    """As `_proven`, for a change request: its criteria are proven with its last open task."""
    needed = proof.wanted(base, feat, plan) and proof.of_change(base, feat, cr, finishing)
    have = proof.recorded(changes.task_blocks(base, feat, cr))
    problems = proof.findings(root, needed or [], have, tests)
    if problems:
        raise ValueError(f"{cr} is not proven done: " + "; ".join(problems))
    return proof.add(evidence, tests)


def _change_plan(base: Path, feat: str, cr: str):
    found = paths.cr_plans_of(base, feat, cr)
    return plan_doc.parse(found[0]) if found else None


SESSION = re.compile(r"^(?:[A-Z]{2,5}:)?((?:FEAT|CR)-\d{3,})/(\d+)$")
REVIEW_OFFER = (
    "optional: when a skill, agent or command you already have does code review or security "
    "review, ask the person whether to run it on this work; none installed, say nothing"
)


@dataclass
class Session:
    """One SESSION file: `FEAT-001/1` of a feature, `CR-001/1` of a nested change request."""

    scope: str
    base: Path
    item: str
    feat: str  # the feature itself, or the one a change request is kept under
    number: int
    tasks: list[str]

    @property
    def change(self) -> str | None:
        return self.item if self.item.startswith("CR-") else None

    def states(self) -> dict[str, str]:
        blocks = (
            changes.task_blocks(self.base, self.feat, self.change)
            if self.change
            else progress.task_blocks(self.base, self.feat)
        )
        return {tid: markdown.task_progress(block) for tid, block in blocks.items()}

    def waits(self, root: Path, tid: str) -> list[str]:
        if self.change:
            return changes.unmet_dependencies(self.base, self.feat, self.change, tid)
        return progress.unmet_dependencies(root, self.scope, tid)

    def move(
        self, root: Path, tid: str, state: str, evidence="", reason="", given=None, tests=None
    ) -> None:
        if self.change:
            changes.set_task_status(self.base, self.feat, self.change, tid, state, evidence, reason)
        else:
            set_status(root, self.scope, self.feat, tid, state, evidence, reason, given, tests)

    def plan(self):
        if self.change:
            return _change_plan(self.base, self.feat, self.change)
        return plan_doc.load(self.base, self.feat)


def _session(root: Path, args) -> Session:
    match = SESSION.match(args.session)
    if match is None:
        raise ValueError("name the session as FEAT-NNN/<n> or CR-NNN/<n>, as on its first lines")
    item, number = match.group(1), int(match.group(2))
    scope = workspace.resolve(root, args.scope, item, Path(args.cwd).resolve(), True)
    base = workspace.scope_dir(root, scope)
    feat = item
    folder = paths.prompts_dir(base, feat)
    option = f"--feat {item}"
    if item.startswith("CR-"):
        feat, _ = changes.locate(base, item)
        folder = paths.cr_plan_dir(base, feat, item) / paths.PROMPTS
        option = f"--cr {item}"
    tasks = paths.session_covers(folder / f"SESSION-{number}.md")
    if not tasks:
        states = {markdown.task_progress(b) for b in progress.task_blocks(base, feat).values()}
        if item == feat and states == {"done"}:
            # A built session's prompt is cleared; what is left is the check of the feature.
            raise ValueError(f"every task of {feat} is built: forge.py verify --feat {feat}")
        raise ValueError(f"no SESSION-{number}.md for {item}; write it: task_prompts.py {option}")
    return Session(scope, base, item, feat, number, tasks)


def session_start(root: Path, args) -> dict:
    """`session start`: note the work and mark each task that can start in-progress. A task that
    waits for another one of the session is started by `session end`, once that one is done."""
    session = _session(root, args)
    states = session.states()
    started, waiting = [], {}
    for tid in session.tasks:
        waits = session.waits(root, tid)
        if states.get(tid) == "done":
            continue
        if waits:
            outside = [w for w in waits if w.split()[0] not in session.tasks]
            if outside:
                raise ValueError(f"{tid} waits for {', '.join(outside)} to be done (Depends on)")
            waiting[tid] = waits
            continue
        if states.get(tid) != "in-progress":
            session.move(root, tid, "in-progress")
        started.append(tid)
    doing = f"building {session.item} session {session.number}"
    activity.mark(session.base, session.scope, "working", session.tasks, "sw-forge", doing)
    return {"session": args.session, "started": started, "after_those": waiting}


def _write_back(root: Path, session: Session, args, given: dict[str, int]) -> dict:
    """Move every task of the session to where `session end` says it stands."""
    blocked = [t.split(":")[-1] for t in args.blocked or []]
    finished = args.done or [t for t in session.tasks if t not in blocked]
    wanted = [t.split(":")[-1] for t in finished]
    foreign = [t for t in [*blocked, *wanted] if t not in session.tasks]
    if foreign:
        raise ValueError(f"{', '.join(foreign)}: not in {args.session}")
    if blocked and not (args.reason or "").strip():
        raise ValueError("--blocked needs --reason: what is missing")
    if session.change and verify.has_section(session.plan()):
        missing = verify.check_findings(session.plan(), given, "feature")
        if wanted and missing:
            raise ValueError(f"{session.item} is not proven done: " + "; ".join(missing))
    # Checked before anything is written, so a missing test never leaves a session half done.
    before = session.states()
    finishing = {t for t in wanted if before.get(t) != "done"}
    evidence, tests = args.evidence or "", proof.parse(args.proof)
    if finishing and evidence.strip():
        where = (root, session.base, session.feat)
        if session.change:
            plan = session.plan()
            evidence = _change_proven(*where, session.change, plan, finishing, evidence, tests)
        else:
            _proven(*where, session.plan(), finishing, min(finishing), evidence, tests)
    done, left = [], {}
    for tid in session.tasks:
        state = session.states().get(tid)
        if tid in blocked:
            session.move(root, tid, "blocked", reason=args.reason)
        elif tid not in wanted:
            left[tid] = str(state)
        elif state == "done":
            done.append(tid)
        elif waits := session.waits(root, tid):
            left[tid] = "waits for " + ", ".join(waits)
        elif session.change and changes.review_waits(
            session.base, session.feat, session.change, but=(tid,)
        ):
            left[tid] = "waits for the design review"
        else:
            if state != "in-progress":
                session.move(root, tid, "in-progress")
            session.move(root, tid, "done", evidence, given=given, tests=tests)
            done.append(tid)
    return {"done": done, "blocked": blocked, "left": left}


def _review_waits(base: Path, feat: str, cr: str | None = None) -> list[str]:
    """What the review of the built screens still needs, when the plan's DoD asks for it. The
    saved record says so, never `--dod` (kitlib/designreview.py)."""
    if not designreview.needed(base, feat, cr):
        return []
    return designreview.waits(base, feat, cr)


def _record(
    base: Path, feat: str, given: dict[str, int], evidence: str, tests: dict[str, str]
) -> list[str]:
    """Record the verified feature, with the tests no task names and how its review ended."""
    kept = proof.recorded(progress.task_blocks(base, feat))
    evidence = proof.add(evidence, {ac: test for ac, test in tests.items() if ac not in kept})
    if designreview.needed(base, feat):
        evidence = f"{evidence.strip()} · {designreview.summary(designreview.load(base, feat))}"
    return verify.record(base, feat, given, evidence)


def _finish_feature(root: Path, session: Session, args, given: dict[str, int], out: dict) -> list:
    """After a feature's last task: verify it, or say what its gate still needs."""
    base, feat, plan = session.base, session.feat, session.plan()
    todo = []
    if verify.has_section(plan) and not increment.built(base, feat):
        missing = verify.check_findings(plan, given, "feature")
        missing += [] if args.dod else ["--dod: every Feature DoD line is met"]
        tests = proof.parse(args.proof)
        missing += _unproven(root, base, feat, plan, tests)
        todo += _review_waits(base, feat)
        if missing:
            todo.append(f"then forge.py verify --feat {feat}, which needs " + "; ".join(missing))
        elif todo:
            todo.append(
                f"then forge.py verify --feat {feat} --dod: the design review is one DoD line"
            )
        else:
            out["verified"] = _record(base, feat, given, args.evidence, tests)
    sync_feature(base, feat, root)
    out["feature"] = increment.status(base, feat)
    if increment.built(base, feat):
        out["see_it"] = see_it(root, session.scope, feat)
        todo.append("ask see_it.ask")
    recap.stamp_feature(base, feat)
    return todo


def session_end(root: Path, args) -> dict:
    """`session end`: write every task back in order, then close what the session completes.

    Every task of the session is done unless `--blocked` names it (with `--reason`) or `--done`
    names only some. Run it again after a fix: a task already done is left as it is. After its
    last task a feature is verified, and a change request is applied: the stories it changes take
    their new text."""
    session = _session(root, args)
    given = verify.parse_checks(args.check)
    out = {"session": args.session, **_write_back(root, session, args, given)}
    states = session.states()
    todo: list[str] = []
    if session.change:
        state = changes.state_of(session.base, session.feat, session.change)
        out["change"] = state["status"]
        if state["status"] == "applied":
            out["stories"] = state["stories"]
        elif "waits for the design review" in out["left"].values():
            todo += [
                *_review_waits(session.base, session.feat, session.change),
                "then run this again",
            ]
    elif states and all(state == "done" for state in states.values()):
        todo += _finish_feature(root, session, args, given, out)
    if not out["left"] and not out["blocked"]:
        todo.append(REVIEW_OFFER)
    graph.build(root, session.scope)
    moved = [*out["done"], *out["blocked"]]
    activity.mark(session.base, session.scope, "done", moved, "sw-forge", "session finished")
    _share_later(root, session.scope, session.base, session.feat, f"{args.session} built")
    live.refresh_if_shown(root, session.scope)
    out["next"] = todo
    out["report"] = "files changed, test result, criteria met, anything you could not settle"
    return out


def takeover(root: Path, args) -> dict:
    """`takeover FEAT|TASK`: move another person's open tasks to me, only on their yes.

    Without `--confirm` it only says what would move: ask the person first. With it, `Status
    by:` names me and the activity log keeps who took what from whom, and why."""
    item = args.item
    scope = workspace.resolve(root, args.scope, item, Path(args.cwd).resolve(), True)
    base = workspace.scope_dir(root, scope)
    bare = item.split(":")[-1]
    parsed = ids.parse_task(bare)
    feat = f"FEAT-{parsed[0]:03d}" if parsed else bare
    text = taskdoc.text(base, feat)
    if text is None:
        raise ValueError(f"no tasks for {feat}")
    user = claims.me(base)
    held = claims.held(base, feat)
    wanted = [bare] if parsed else sorted(held)
    if parsed and bare not in held:
        raise ValueError(f"{bare} is not planned or in progress; nothing to take over")
    moving = {t: held[t] for t in wanted if held[t].get("user") != user}
    if not moving:
        raise ValueError(f"{item}: no open task held by someone else")
    if not (args.reason or "").strip():
        raise ValueError('takeover needs --reason: why, e.g. "Minh is on leave, said yes"')
    rows = [
        {"task": t, "from": claims.words(c), "status": c.get("status")}
        for t, c in sorted(moving.items())
    ]
    if not args.confirm:
        return {
            "would_take": rows,
            "to": user,
            "confirm": "ask the person who holds them first; on their yes run again with --confirm",
        }
    stamp = people.short(base)
    blocks = markdown.task_blocks(frontmatter.parse(text).body)
    for tid in moving:
        # Every status line stays as it is; only who holds the task changes.
        kept = {name: (blocks[tid].field_line(name) or "").strip() for name in progress.TASK_LINES}
        text = progress.rewrite_block(text, tid, {**kept, "Status by": stamp})
    taskdoc.write(base, feat, text)
    reason = " ".join(args.reason.split())
    for row in rows:
        activity.note(
            base,
            {
                "at": people.now(),
                "who": people.agent(),
                **activity.person(base),
                "skill": "sw-forge",
                "verb": f"took over from {row['from']}: {reason}"[:200],
                "item": f"{scope}:{row['task']}",
                "mark": "takeover",
            },
        )
    _share_later(root, scope, base, feat, f"{feat} taken over by {user}")
    live.refresh_if_shown(root, scope)
    return {"taken": rows, "to": user, "reason": reason}


def verify_feature(root: Path, args) -> dict:
    """`verify`: every task done, the whole gate at exit 0, every DoD line met → recorded."""
    feat = args.feat.split(":")[-1]
    scope = workspace.resolve(root, args.scope, args.feat, Path(args.cwd).resolve(), True)
    base = workspace.scope_dir(root, scope)
    plan = plan_doc.load(base, feat)
    if not verify.has_section(plan):
        raise ValueError(f"{feat}: the plan has no Verify section; add it first (plan-detail.md)")
    problems = verify.section_findings(feat, plan)
    if problems:
        raise ValueError("; ".join(problems))
    states = {t: markdown.task_progress(b) for t, b in progress.task_blocks(base, feat).items()}
    open_tasks = sorted(t for t, state in states.items() if state != "done")
    if open_tasks:
        raise ValueError(f"{feat}: tasks not done yet: {', '.join(open_tasks)}")
    given = verify.parse_checks(args.check)
    failing = verify.check_findings(plan, given, "feature")
    if failing:
        raise ValueError(f"{feat} does not pass its gate: " + "; ".join(failing))
    if not args.dod:
        raise ValueError(
            f"{feat}: confirm every Feature DoD line is met (--dod) after checking each one"
        )
    if waits := _review_waits(base, feat):
        raise ValueError(f"{feat} is not done yet. " + "; ".join(waits))
    tests = proof.parse(args.proof)
    if unproven := _unproven(root, base, feat, plan, tests):
        raise ValueError(f"{feat} is not proven done: " + "; ".join(unproven))
    written = _record(base, feat, given, args.evidence, tests)
    data = sync_feature(base, feat, root)
    live.refresh_if_shown(root, scope)
    out = {"feature": feat, "verified": written, "checks": verify.render(given), **data}
    if increment.built(base, feat):
        out["see_it"] = see_it(root, scope, feat)
    return out


def see_it(root: Path, scope: str, feat: str) -> dict:
    """How to show a built feature: the question, and the command that starts the app."""
    from kitlib import runapp

    run = runapp.of(root, scope)
    base = workspace.scope_dir(root, scope)
    title = _title(base, feat)
    ask = (
        f"{feat} ({title}) is built and verified. Do you want to see it now? I start the app "
        "in the dev environment and give you the address."
        if increment.built(base, feat)
        else f"{feat} ({title}) is not built yet ({increment.status(base, feat) or 'no feature'}). "
        "Start the app in the dev environment anyway, to see the current state?"
    )
    return {
        "ask": ask,
        "options": ["yes, start it now", "later"],
        **run,
        "how": (
            "on yes: start `command` in `cwd` in the background, wait until it listens, give "
            "the address (`url`, or the one it prints) and the way to stop it; never in "
            "production, never with real data"
            if run.get("command")
            else "ask how the app starts in development, save it with foundation.py set "
            "--dev '<command>' --dev-url <address>, then start it"
        ),
    }


def _title(base: Path, feat: str) -> str:
    feature_doc = paths.feature_doc(base, feat)
    if not feature_doc.is_file():
        return feat
    return str(
        (frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {}).get("title") or feat
    )


def raise_concern(root: Path, args) -> dict:
    """`concern`: record what the builder found; absorb it, or leave it open (and block)."""
    tid = args.task.split(":")[-1]
    parsed_task = ids.parse_task(tid)
    if parsed_task is None:
        raise ValueError(f"not a task id: {args.task}")
    if args.absorbed and args.block:
        raise ValueError("an absorbed concern is fixed; it blocks nothing: drop --block")
    scope = workspace.resolve(root, args.scope, args.task, Path(args.cwd).resolve(), True)
    base = workspace.scope_dir(root, scope)
    feat = f"FEAT-{parsed_task[0]:03d}"
    increment.guard(base, feat, "take a concern on its tasks")
    blocks = progress.task_blocks(base, feat)
    if tid not in blocks:
        raise ValueError(f"{feat} has no active task {tid}")
    state = markdown.task_progress(blocks[tid])
    if args.absorbed and state != "in-progress":
        raise ValueError(f"{tid} is {state}: only a task in progress absorbs a fix")
    ctx = recordops.Ctx(root, scope, "sw-forge")
    plan = concerns.concern_new(
        ctx, args.title, args.kind, args.evidence, [], tid, fix=args.absorbed or ""
    )
    warnings = recordops.execute(ctx, plan, "concern-new", f"{scope}:{plan.made[0]}")
    identity = plan.made[0]
    out = {"concern": identity, "task": tid, "absorbed": bool(args.absorbed), "warnings": warnings}
    if args.block:
        text = taskdoc.read(base, feat)
        reason = f"{identity} {args.title.strip()} (open concern; a person decides)"
        values = {"Status": "blocked", "Status by": people.short(base), "Blocked because": reason}
        taskdoc.write(base, feat, progress.rewrite_block(text, tid, values))
        verify.clear(base, feat)
        out.update(sync_feature(base, feat, root))
        recap.stamp_feature(base, feat)
    out["blocked"] = bool(args.block)
    out["next"] = (
        f"{identity} is closed and listed once at the next finish"
        if args.absorbed
        else f"sw-forge discusses {identity} with the person (concern.md); other tasks go on"
    )
    for kind in ("records", "registry"):
        dataformat.refresh(root, kind, scope)
    live.refresh_if_shown(root, scope)
    return out


def scope_detect(root: Path, args) -> dict:
    """Report the current state of one scope without writing anything."""
    cwd = Path(args.cwd).resolve()
    root = workspace.find_root(cwd)
    if root is None:
        raise ValueError("no workspace")
    feat = args.feat.split(":")[-1] if args.feat else None
    group = args.group or None
    task = args.task.split(":")[-1] if args.task else None
    scope = workspace.resolve(root, args.scope, feat or task, cwd, False)
    return forge_scope.detect_scope(
        root,
        scope,
        feat=feat,
        group=group,
        task_id=task,
        all_items=args.all,
        foundation_later=args.foundation_later,
    )


def _recap(root: Path, args) -> None:
    """Keep the feature's files' `recap` blocks current (kitlib/recap.py)."""
    item = getattr(args, "feat", None) or getattr(args, "task", None)
    if not item and getattr(args, "tasks", None):
        item = args.tasks[0]
    if not item:
        return
    bare = item.split(":")[-1]
    feat = bare if bare.startswith("FEAT-") else "FEAT-" + bare.split("-")[1]
    scope = workspace.resolve(root, args.scope, item, Path(args.cwd).resolve(), False)
    recap.stamp_feature(workspace.scope_dir(root, scope), feat)


def main(argv=None):
    """Run the command; then share a claim or a result with the team (commit and push)."""
    _SHARE.clear()
    code = _run(argv)
    if code == 0:
        for share in _SHARE:
            try:
                _share(*share)
            except (OSError, ValueError, workspace.WorkspaceError) as exc:
                print(f"share: not shared: {exc}", file=sys.stderr)
    _SHARE.clear()
    return code


@live.fresh_after
def _run(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    status = sub.add_parser("status", help="record one task's state")
    status.add_argument("task")
    status.add_argument("state", choices=STATES)
    status.add_argument("--evidence", help="for done: the command and its result")
    status.add_argument("--reason", help="for blocked: what is missing")
    status.add_argument("--cr", help="the task belongs to this nested change request (CR-NNN)")
    status.add_argument("--cwd", default=".")
    status.add_argument("--scope")
    every = sub.add_parser("plan", help="mark one task or all tasks planned")
    every.add_argument("task", nargs="?", help="one TASK id; omit for every active task")
    every.add_argument("--feat", help="with no task: the feature whose tasks are marked")
    every.add_argument("--tasks", nargs="+", help="several TASK ids to mark planned together")
    every.add_argument("--cr", help="mark the tasks of this nested change request (CR-NNN)")
    every.add_argument("--cwd", default=".")
    every.add_argument("--scope")
    scop = sub.add_parser("scope", help="detect state and recommend what to plan")
    scop.add_argument("--feat", help="one feature: FEAT-NNN or FEATURE-NNN")
    scop.add_argument("--group", help="every feature of one group")
    scop.add_argument("--task", help="one task: TASK-NNN-n, plans its feature")
    scop.add_argument("--all", action="store_true", help="every feature of the scope")
    scop.add_argument(
        "--foundation-later",
        action="store_true",
        help="the owner put off the deferred foundation decision again, for this run only",
    )
    scop.add_argument("--cwd", default=".")
    scop.add_argument("--scope")
    status.add_argument(
        "--check",
        action="append",
        metavar="NAME=EXIT",
        help="for done: a check of the plan's Verify and its exit code, e.g. test=0",
    )
    ver = sub.add_parser("verify", help="record the whole gate for a feature whose tasks are done")
    ver.add_argument("--feat", required=True)
    ver.add_argument("--check", action="append", metavar="NAME=EXIT", required=True)
    ver.add_argument("--dod", action="store_true", help="every Feature DoD line is met")
    ver.add_argument("--evidence", required=True, help="what the gate printed, in one line")
    ver.add_argument("--cwd", default=".")
    ver.add_argument("--scope")
    prev = sub.add_parser("preview", help="how to start the app in development to see a feature")
    prev.add_argument("--feat", required=True)
    prev.add_argument("--cwd", default=".")
    prev.add_argument("--scope")
    conc = sub.add_parser("concern", help="record a technical concern found on a task")
    conc.add_argument("task")
    conc.add_argument("--kind", required=True, choices=concerns.KINDS)
    conc.add_argument("--title", required=True)
    conc.add_argument("--evidence", default="", help="what shows it: a measurement, a log")
    conc.add_argument("--absorbed", metavar="FIX", help="fixed in this task: what changed")
    conc.add_argument("--block", action="store_true", help="block this task on the concern")
    conc.add_argument("--cwd", default=".")
    conc.add_argument("--scope")
    take = sub.add_parser(
        "takeover", help="move another person's open tasks to me, only after their yes"
    )
    take.add_argument("item", help="TASK-NNN-N, or FEAT-NNN for every task held by others")
    take.add_argument("--reason", help="why, and that the person said yes")
    take.add_argument("--confirm", action="store_true", help="write it; without, only show")
    take.add_argument("--cwd", default=".")
    take.add_argument("--scope")
    sess = sub.add_parser("session", help="start or end one build session (its SESSION file)")
    sess.add_argument("step", choices=("start", "end"))
    sess.add_argument("session", help="FEAT-NNN/<n>, or CR-NNN/<n>")
    sess.add_argument("--check", action="append", metavar="NAME=EXIT", help="as for status, verify")
    for cmd in (status, ver, sess):
        cmd.add_argument(
            "--proof",
            action="append",
            metavar="AC=FILE::TEST",
            help="the named test that proves a criterion; repeat for each (needed in `agents`)",
        )
    sess.add_argument("--evidence", help="end: the test command and its result")
    sess.add_argument("--done", nargs="+", metavar="TASK", help="end: only these tasks are done")
    sess.add_argument("--blocked", nargs="+", metavar="TASK", help="end: tasks that are stuck")
    sess.add_argument("--reason", help="end: what the blocked tasks miss")
    sess.add_argument("--dod", action="store_true", help="end: every Feature DoD line is met")
    sess.add_argument("--cwd", default=".")
    sess.add_argument("--scope")
    show = sub.add_parser("show", help="print every task's state and the feature condition")
    show.add_argument("--feat", required=True)
    show.add_argument("--cwd", default=".")
    show.add_argument("--scope")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace")
        if args.command == "show":
            feat = args.feat.split(":")[-1]
            scope = workspace.resolve(root, args.scope, args.feat, cwd, False)
            print(
                json.dumps(
                    sync_feature(workspace.scope_dir(root, scope), feat, root),
                    indent=2,
                    sort_keys=True,
                )
            )
            return 0
        if args.command == "preview":
            feat = args.feat.split(":")[-1]
            scope = workspace.resolve(root, args.scope, args.feat, cwd, False)
            print(json.dumps(see_it(root, scope, feat), indent=2, sort_keys=True))
            return 0
        if args.command == "scope":
            print(json.dumps(scope_detect(root, args), indent=2, sort_keys=True))
            return 0
        if args.command in ("plan", "status") and args.cr:
            print(json.dumps(cr_tasks(root, args), indent=2, sort_keys=True))
            return 0
        if args.command == "plan":
            data = mark_planned(root, args)
            _recap(root, args)
            print(json.dumps(data, indent=2, sort_keys=True))
            return 0
        if args.command == "session":
            step = session_start if args.step == "start" else session_end
            print(json.dumps(step(root, args), indent=2, sort_keys=True))
            return 0
        if args.command == "takeover":
            print(json.dumps(takeover(root, args), indent=2, sort_keys=True))
            return 0
        if args.command == "concern":
            print(json.dumps(raise_concern(root, args), indent=2, sort_keys=True))
            return 0
        if args.command == "verify":
            data = verify_feature(root, args)
            _recap(root, args)
            print(json.dumps(data, indent=2, sort_keys=True))
            return 0
        tid = args.task.split(":")[-1]
        parsed_task = ids.parse_task(tid)
        if parsed_task is None:
            raise ValueError(f"not a task id: {args.task}")
        scope = workspace.resolve(root, args.scope, args.task, cwd, True)
        feat = f"FEAT-{parsed_task[0]:03d}"
        given, tests = verify.parse_checks(args.check), proof.parse(args.proof)
        data = set_status(
            root, scope, feat, tid, args.state, args.evidence, args.reason, given, tests
        )
        # Planned, done and blocked change what others may take; in-progress only moves mine.
        if args.state != "in-progress":
            _share_later(root, scope, workspace.scope_dir(root, scope), feat, f"{tid} {args.state}")
        print(json.dumps({"task": tid, **data}, indent=2, sort_keys=True))
        return 0
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
