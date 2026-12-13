#!/usr/bin/env python3
"""Write one self-contained prompt per task for an implementing agent (Claude Code or similar).

    task_prompts.py --feat FEAT-NNN [--scope SCOPE] [--cwd <project>] [--draft]

Output: work/<group>/FEAT-NNN/plans/prompts/TASK-NNN-n.md plus _order.md (dependency order).
Each prompt
joins, without rewriting any of them: the task (Do, Done when, Stop and ask if), its acceptance
criteria verbatim, the rule lines it traces to, the plan's Context and the task's plan section
(Files, Change, Tests), the locked stack for its layer and the inputs. An agent needs no other
file. A SESSION file carries the plan's Context and Feature DoD once, then its tasks.

Sessions: tasks are also packed into SESSION-n.md files sized by the project's `session`
setting (small / medium / large = a budget of files touched). A small feature becomes one
session; related tasks share one; a task bigger than the budget gets its own session and is
flagged in _order.md so sw-forge splits it. A SESSION file is what you hand to a coding agent.
The folder is regenerated each run (prompts of withdrawn tasks are removed). Prompts are
derived: never edit them; change the feature or tasks and regenerate.

Exit codes: 0 written, 1 tasks not ready (without --draft) or invalid, 2 usage or file error.
"""

import argparse
import re
import sys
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
    analysis,
    deps,
    frontmatter,
    fsio,
    hashing,
    ids,
    live,
    markdown,
    paths,
    plan_doc,
    schema,
    stack,
    task_validation,
    verify,
    workspace,
)


def _order(blocks: dict) -> list[str]:
    """Task IDs in dependency order; ties keep file order. Cycles keep file order too."""
    # A prefixed task (`API:TASK-001-2`) is another project's, never one of these.
    needs = {
        tid: [
            r.id
            for r in ids.find_refs(b.field_line("Depends on"))
            if r.scope is None and r.id in blocks
        ]
        for tid, b in blocks.items()
    }
    done: list[str] = []
    pending = list(blocks)
    while pending:
        ready = [t for t in pending if all(d in done for d in needs[t])]
        if not ready:
            done += pending
            break
        done.append(ready[0])
        pending.remove(ready[0])
    return done


def _existing(base: Path, feat: str, fm: dict, body: str) -> dict:
    """For work on existing code: files to read first, regression tests, must-not-change ACs."""
    target = str(fm.get("changes") or "").split(":")[-1]
    cited = body
    tbody = ""
    if target and (paths.feature_doc(base, target)).is_file():
        tbody = frontmatter.parse(
            (paths.feature_doc(base, target)).read_text(encoding="utf-8")
        ).body
        cited += tbody
    code, tests = [], []
    for a in sorted((base / paths.ANALYSIS / "as-is").glob("*.analysis.md")):
        text = a.read_text(encoding="utf-8")
        afm = frontmatter.parse(text).fm or {}
        rel = a.relative_to(base).as_posix()
        if rel not in cited and str(afm.get("target", "")).split(":")[-1] not in (feat, target):
            continue
        for m in analysis.CODE_CITE.finditer(text):
            path = f"{m.group(1)}/{m.group(2)}"
            bucket = tests if analysis.TEST_PATH.search(m.group(2)) else code
            if path not in bucket:
                bucket.append(path)
    keep = []
    sec = markdown.sections(body, level=3).get("Must not change")
    if sec and tbody:
        tacs = markdown.ac_blocks(markdown.sections(tbody).get("Acceptance criteria"))
        for ac_id in re.findall(r"AC-\d{3}-\d+", sec.text):
            if ac_id in tacs:
                keep.append(f"{ac_id} — {tacs[ac_id].title}")
    return {"read_first": code[:8], "tests": tests[:8], "keep": keep, "target": target}


CONTEXT_MARK = "<!-- plan-context -->"


def _answered(base: Path, feat: str) -> list[str]:
    """Answers already recorded for this feature, so a coder does not reopen them."""
    folder = base / paths.QUESTIONS
    if not folder.is_dir():
        return []
    found = []
    for path in sorted(folder.glob("Q-*.md")):
        parsed = frontmatter.parse(path.read_text(encoding="utf-8"))
        fm = parsed.fm or {}
        if fm.get("status") not in ("answered", "assumed"):
            continue
        affects = [str(item).split(":")[-1] for item in fm.get("affects") or []]
        if feat not in affects:
            continue
        match = re.search(r"^## Answer\n+(.+)$", parsed.body or "", re.M)
        if match:
            found.append(f"- {fm.get('id')}: {match.group(1).strip()}")
    return found


def _rule_lines(body: str, refs: list[str]) -> list[str]:
    wanted = [r for r in refs if r.startswith(("BR-", "NFR-"))]
    out = []
    for name in ("Business rules", "Non-functional"):
        section = markdown.sections(body).get(name)
        if section is None:
            continue
        for _, line in section.lines:
            if any(r in line for r in wanted) and line.strip() not in out:
                out.append(line.strip())
    return out


def build(base: Path, scope: str, feat: str, draft: bool) -> tuple[list[Path], list[str]]:
    feature_path = paths.feature_doc(base, feat)
    tasks_path = paths.tasks_file(base, feat)
    if not feature_path.is_file() or not tasks_path.is_file():
        return [], [f"{feat}: feature or tasks file missing"]
    feature_doc = feature_path.read_text(encoding="utf-8")
    tasks_text = tasks_path.read_text(encoding="utf-8")
    sp, tp = frontmatter.parse(feature_doc), frontmatter.parse(tasks_text)
    if sp.error or tp.error or not sp.fm or not tp.fm:
        return [], [f"{feat}: invalid front matter"]
    status = str(tp.fm.get("status", "draft"))
    if status != "ready" and not draft:
        return [], [f"{feat}: tasks status is {status}; pass tasks.py --mark-ready first"]
    # A current plan is what makes a prompt implementable. Only planned-or-beyond tasks get a
    # prompt; the others are listed in _order.md as "Not planned yet" until a later wave.
    plan = plan_doc.load(base, feat)
    plan_problems = [
        f
        for f in task_validation.plan_findings(base, feat)
        if f.startswith("TASK-") and "section" in f
        if task_validation.NOT_STARTED_SECTION not in f and "names no active task" not in f
    ]
    if plan is not None and plan_problems and not draft:
        return [], [
            f"{feat}: some planned tasks have no complete plan section; run sw-forge first",
            *plan_problems[:4],
        ]
    context = plan.section_text("Context") if plan else ""
    dod = plan.section_text("Feature DoD") if plan else ""
    context += _contracts(base, scope, feat, plan)
    design_docs = plan.section_text(plan_doc.DESIGN_SECTION) if plan else ""
    full_hash = hashing.draft_hash(feature_doc)
    spec_hash = full_hash[:19]  # sha256:<12>, enough to detect a stale prompt
    if tp.fm.get("spec_hash") != full_hash:
        return [], [f"{feat}: tasks are stale against the feature; regenerate tasks first"]
    acs = markdown.ac_blocks(markdown.sections(sp.body).get("Acceptance criteria"))
    blocks = markdown.task_blocks(tp.body)
    profile = stack.effective(_root_of(base), scope)
    lock = (profile or {}).get("locked") or {}
    libs = (profile or {}).get("libraries") or {}
    summary = str(sp.fm.get("title") or sp.fm.get("jira_summary") or feat)
    folder = paths.prompts_dir(base, feat)
    folder.mkdir(parents=True, exist_ok=True)
    order = _order(blocks)
    existing = _existing(base, feat, sp.fm, sp.body)
    written = []
    for tid in order:
        b = blocks[tid]
        if markdown.task_progress(b) == "not-started":
            continue
        layer = markdown.task_layer(b.title)
        refs = [r.id for r in ids.find_refs(b.field_line("Traces to"))]
        lines = [
            f"# {tid} — {b.title}",
            "",
            f"Feature: {scope}:{feat} — {summary}",
            f"Source: spec_hash {spec_hash} · tasks {status}"
            + (" · DRAFT: do not start" if status != "ready" else ""),
            "",
            "## Goal",
            b.title.split("]", 1)[-1].strip(),
            "",
            "## Do",
            b.field_line("Do") or "UNKNOWN",
            "",
            "## Done when",
            b.field_line("Done when") or "UNKNOWN",
            "",
            "## Acceptance criteria",
        ]
        for ref in [r for r in refs if r.startswith("AC-")]:
            ac = acs.get(ref)
            lines += (
                [f"### {ref} — {ac.title}", ac.text.strip(), ""]
                if ac
                else [f"- {ref}: UNKNOWN", ""]
            )
        rules = _rule_lines(sp.body, refs)
        lines += ["## Rules", *(rules or ["None"]), ""]
        answered = _answered(base, feat)
        if answered:
            lines += ["## Answered questions", *answered, ""]
        lines += [
            CONTEXT_MARK,
            "## Context (whole feature)",
            context or "UNKNOWN",
            CONTEXT_MARK,
            "",
        ]
        section = plan.tasks.get(tid) if plan else None
        lines += ["## Plan for this task"]
        if section:
            lines += [
                *(
                    f"{name}: {section.fields.get(name, 'UNKNOWN')}"
                    for name in plan_doc.TASK_FIELDS
                ),
                "",
            ]
        else:
            lines += ["UNKNOWN — the plan has no section for this task; stop and ask.", ""]
        if layer in schema.UI_TASK_LAYERS and design_docs:
            lines += [
                "## Design",
                "Read DESIGN.md first and use its tokens. Design files for this feature:",
                design_docs,
                "",
            ]
        stack_line = stack.layer_line(profile, layer)
        lines += [
            "## Stack" + (f" (locked {lock.get('hash')})" if lock.get("hash") else " (NOT LOCKED)"),
            stack_line or "None — non-code layer",
        ]
        if libs.get("forbidden"):
            lines.append("Forbidden: " + ", ".join(libs["forbidden"]))
        if libs.get("needs_approval"):
            lines.append("Needs approval: " + ", ".join(libs["needs_approval"]))
        for c in (profile or {}).get("conventions") or []:
            lines.append(f"Convention: {c}")
        if existing["read_first"] or existing["tests"] or existing["keep"]:
            lines += ["", "## Existing code"]
            if existing["target"]:
                lines.append(
                    f"Changes {existing['target']}; behaviour not in the Delta stays as is."
                )
            if existing["read_first"]:
                lines.append("Read first: " + "; ".join(existing["read_first"]))
                lines.append("Follow the patterns in these files; do not restructure them.")
            if existing["keep"]:
                lines += ["Must not change:", *(f"- {k}" for k in existing["keep"])]
            if existing["tests"]:
                lines.append("Regression tests (must stay green): " + "; ".join(existing["tests"]))
        inputs = [
            f"{name}: {b.field_line(name)}"
            for name in ("Depends on", "Visuals")
            if b.field_line(name) and b.field_line(name).lower() != "none"
        ]
        if inputs:
            lines += ["", "## Inputs", *inputs]
        test = ((profile or {}).get("layers") or {}).get(layer or "", {}).get("test")
        stop_if = (b.field_line("Stop and ask if") or "an AC or rule is unclear").rstrip(".")
        lines += [
            "",
            "## Rules of engagement",
            "- Implement this task only, in the files the plan names. Do not edit feature, plan, "
            "tasks or prompt files.",
            "- Use only the stack above. New libraries outside it: stop and ask.",
            f"- Before done: `{test}` passes."
            if test
            else "- Before done: tests for the Done when pass.",
            f"- Stop and ask if: {stop_if}.",
            "- Stop on any conflict between code, criteria and stack. Do not guess.",
            "- Report: files changed, test result, AC IDs satisfied.",
            "- Last step, always: write the status back (the session's Last step). The task "
            "is not done until its status is written.",
        ]
        target = folder / f"{tid}.md"
        fsio.atomic_write(target, "\n".join(lines).rstrip() + "\n")
        written.append(target)
    weights = {t: max(1, len(plan.tasks[t].files)) for t in plan.tasks} if plan else {}
    sessions = _sessions(order, blocks, written, _budget(base), weights)
    session_files = _write_sessions(
        folder,
        feat,
        summary,
        spec_hash,
        sessions,
        {
            "context": context,
            "dod": dod,
            "close": lambda tids, last: _last_step(base, scope, feat, tids, plan, last),
        },
    )
    keep = {p.name for p in written} | {p.name for p in session_files} | {"_order.md"}
    for old in folder.glob("*.md"):
        if old.name not in keep:
            old.unlink()
    index = [f"# {feat} — task order", "", f"spec_hash {spec_hash}", ""]
    index += [f"{n}. {tid} — {blocks[tid].title}" for n, tid in enumerate(order, 1)]
    pending = [tid for tid in order if markdown.task_progress(blocks[tid]) == "not-started"]
    if pending:
        index += ["", "## Not planned yet", ""]
        index += [f"- {tid} — {blocks[tid].title}" for tid in pending]
    if sessions:
        index += ["", "## Sessions (hand one SESSION file to the coding agent at a time)", ""]
        for n, group in enumerate(sessions, 1):
            tids = [t for t, _ in group["tasks"]]
            flag = " — OVERSIZED: split this task in sw-forge" if group["oversized"] else ""
            index.append(f"{n}. SESSION-{n}.md — {', '.join(tids)} ({group['weight']} files){flag}")
    fsio.atomic_write(folder / "_order.md", "\n".join(index) + "\n")
    return written + session_files, []


def _budget(base: Path) -> int:
    try:
        root = workspace.find_root(base)
        scope = workspace.resolve(root, None, None, base, True) if root else None
        size = workspace.governance(root, scope)["session"] if root else "medium"
    except (OSError, ValueError, KeyError, workspace.WorkspaceError):
        size = "medium"
    return schema.SESSION_BUDGET.get(size, schema.SESSION_BUDGET["medium"])


def _sessions(
    order: list[str], blocks: dict, written: list[Path], budget: int, weights: dict[str, int]
) -> list[dict]:
    """Pack prompted tasks, in dependency order, into sessions under the file budget.

    A new session starts when the budget would be passed or a third layer would join. A task
    over the budget alone is its own, oversized session.
    """
    have = {p.stem: p for p in written}
    groups: list[dict] = []
    current: dict | None = None
    for tid in order:
        if tid not in have:
            continue
        weight = weights.get(tid, 1)
        layer = markdown.task_layer(blocks[tid].title) or "-"
        fits = (
            current is not None
            and current["weight"] + weight <= budget
            and len(current["layers"] | {layer}) <= 2
        )
        if not fits:
            current = {"tasks": [], "weight": 0, "layers": set(), "oversized": False}
            groups.append(current)
        current["tasks"].append((tid, have[tid]))
        current["weight"] += weight
        current["layers"].add(layer)
        current["oversized"] = current["oversized"] or weight > budget
    return groups


def _without_context(body: str) -> str:
    """A task prompt minus the plan Context, which the session states once at the top."""
    return re.sub(
        rf"{re.escape(CONTEXT_MARK)}.*?{re.escape(CONTEXT_MARK)}\n*", "", body, flags=re.S
    )


def _command(script: Path, project: Path) -> str:
    """How to call one of the kit's scripts from the project folder."""
    try:
        return f"python3 {script.relative_to(project).as_posix()}"
    except ValueError:
        return f"python3 {script.as_posix()}"


def _contracts(base: Path, scope: str, feat: str, plan) -> str:
    """The contracts the builder must honour: this feature's own, and those it builds against.

    A `needs_contract` feature is built in parallel with the one it calls, so its prompt
    carries that contract word for word (kitlib/deps.py); its own one is kept exact.
    """
    root = workspace.find_root(base)
    if root is None:
        return ""
    parts = []
    own = plan.section_text(deps.CONTRACT_SECTION) if plan else ""
    if own.strip():
        parts += ["", "Contract (other features build against it; keep it exact):", own]
    for dep in deps.of_feature(root, scope, feat):
        if dep.kind != "needs_contract":
            continue
        text = deps.contract_text(root, dep.scope, dep.feat)
        parts += [
            "",
            f"Builds against the contract of {dep.label(scope)} (it may not exist yet;"
            " call exactly this, never its code):",
            text or "UNKNOWN — stop and ask",
        ]
    return "\n".join(parts)


def _last_step(
    base: Path, scope: str, feat: str, tids: list[str], plan=None, last: bool = False
) -> list[str]:
    """The closing task of every session: write the status back, rebuild the boards, report.

    It is generated, never left to the plan's author, so no session can end with the code done
    and the specification still saying `planned`. With a Verify section the status commands
    carry the checks, and the last session ends with the whole gate (kitlib/verify.py).
    """
    root = workspace.find_root(base)
    project = root.parent if root is not None else base
    here = Path(__file__).resolve()
    forge = _command(here.parent / "forge.py", project)
    graph = _command(here.parents[1] / "_shared" / "scripts" / "graph.py", project)
    board = paths.feature_dir(base, feat) / paths.VIEW_NAME
    board = (board.relative_to(project) if project in board.parents else board).as_posix()
    lines = [
        "## Last step: write the status back (always, also when a task is blocked)",
        "",
        "The session is finished only when these ran, from the project folder. Never edit "
        "the tasks, feature or INDEX.md files by hand; the commands write them.",
        "",
        "1. Each task, as soon as its tests pass (or it is blocked):",
        "",
    ]
    gated = verify.has_section(plan)
    task_checks = verify.needed(plan, "task") if gated else []
    flags = "".join(f" --check {name}=<exit>" for name in task_checks)
    if task_checks:
        commands = verify.commands(plan)
        lines[-1:-1] = [
            "   First run each check of the plan's Verify and note its exit code:",
            *(f"       {name}: {commands[name]}" for name in task_checks),
            "   A task is done only when every one exits 0; the command refuses anything else.",
            "",
        ]
    for tid in tids:
        lines.append(
            f"       {forge} status {tid} done --scope {scope}{flags} --evidence "
            '"<test command and its result>"'
        )
    lines += [
        "",
        f'   Blocked instead: `{forge} status <task> blocked --scope {scope} --reason "<what '
        'is missing>"`.',
        "   This writes the task's `Status:` and `Evidence:` lines and moves the status of "
        "the plan and of the feature (feature) with them.",
        "2. Rebuild the boards, so every `INDEX.md` shows the new state:",
        "",
        f"       {graph} build --scope {scope}",
        "",
        f"3. Open `{board}` and end your report with its `State:` and `Next:` lines, after "
        "the files changed, the test results and the criteria met.",
    ]
    if gated and last:
        commands = verify.commands(plan)
        every = verify.needed(plan, "feature")
        lines += [
            "4. This is the last session: verify the whole feature once every task is done.",
            "   Run the whole gate, coverage included, and check every Feature DoD line:",
            *(f"       {name}: {commands[name]}" for name in every),
            "   Then record it (refused unless every check exits 0 and every task is done):",
            "",
            f"       {forge} verify --feat {feat} --scope {scope}"
            + "".join(f" --check {name}=<exit>" for name in every)
            + ' --dod --evidence "<what the gate printed>"',
            "",
            "   The feature is `done` only after this. A failing check: fix it, run it again.",
            "5. Ask the person: the feature is built; do they want to see it now? Its output "
            "(`see_it`) has the question and the command that starts the app in the dev "
            "environment. On a yes, start it in the background, give the address and how to "
            "stop it. Never start it against production or real data.",
        ]
    steps = sum(1 for line in lines if re.match(r"\d+\. ", line))
    lines += _review_step(steps + 1, last)
    return lines


def _review_step(n: int, last: bool) -> list[str]:
    """The optional, conditional last check: a code or security review by a skill or agent the
    coding agent already has installed. The agent checks its own; nothing is scanned or
    installed, and nothing runs without a yes."""
    scope = "the whole feature's changes" if last else "this session's changes"
    return [
        f"{n}. Last check (optional): once every check above passed, look at the skills, "
        "agents and commands you have installed. If one does code review or security review, "
        'ask the person: "The work is done and every check passed. I can review '
        f'{scope} with <name> (code review / security review). Run it now?" Name each one '
        "that fits. On a yes, load it and review the changes (`git diff` since the session "
        "began). None installed: skip this step and say nothing. Never install one.",
        "   Report the findings by severity. Fix the ones the person accepts that lie in this "
        "session's files, then run the tests"
        + (" and the verify command" if last else "")
        + " again; anything larger becomes a change request or a Q record, not a silent change.",
    ]


def _write_sessions(folder, feat, summary, spec_hash, sessions, plan_parts) -> list[Path]:
    out = []
    for n, group in enumerate(sessions, 1):
        tids = [t for t, _ in group["tasks"]]
        lines = [
            f"# SESSION-{n} — {feat} — {summary}",
            "",
            f"spec_hash {spec_hash} · covers {', '.join(tids)}",
            "",
            "## How to work this session",
            "- Do the tasks below in order. Finish, test and report one before starting the next.",
            "- Each task ends testable; never stop between tasks in a half-done state.",
            "- Stay inside these tasks; anything else waits for its own session.",
            '- The last step of this session is always "write the status back", at the end '
            "of this file.",
        ]
        if group["oversized"]:
            lines.append(
                "- OVERSIZED: this task is larger than one session. Stop at each natural "
                "checkpoint (a passing test) and report; sw-forge should split it."
            )
        lines += ["", "## Context (whole feature)", plan_parts["context"] or "UNKNOWN"]
        if n == len(sessions) and plan_parts["dod"]:
            lines += [
                "",
                "## Feature DoD (this is the last session: finish with it)",
                plan_parts["dod"],
            ]
        for tid, path in group["tasks"]:
            body = _without_context(path.read_text(encoding="utf-8")).strip()
            lines += ["", "---", "", body.replace(f"# {tid}", f"## Task {tid}", 1)]
        if plan_parts.get("close"):
            lines += ["", "---", "", *plan_parts["close"](tids, n == len(sessions))]
        target = folder / f"SESSION-{n}.md"
        fsio.atomic_write(target, "\n".join(lines).rstrip() + "\n")
        out.append(target)
    return out


def _root_of(base: Path) -> Path:
    root = workspace.find_root(base)
    if root is None:
        raise ValueError("no workspace")
    return root


@live.fresh_after
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feat", required=True)
    parser.add_argument("--scope")
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--draft", action="store_true", help="also for tasks not yet ready")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace")
        scope = workspace.resolve(root, args.scope, args.feat, cwd, True)
        feat = args.feat.split(":")[-1]
        written, problems = build(workspace.scope_dir(root, scope), scope, feat, args.draft)
        if problems:
            print("\n".join(problems), file=sys.stderr)
            return 1
        for p in written:
            print(p.relative_to(workspace.scope_dir(root, scope)).as_posix())
        return 0
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
