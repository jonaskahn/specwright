#!/usr/bin/env python3
"""Write one self-contained prompt per task for an implementing agent (Claude Code or similar).

    task_prompts.py --feat FEAT-NNN [--scope SCOPE] [--cwd <project>] [--draft]

Output: tasks/FEAT-NNN/prompts/TASK-NNN-n.md plus _order.md (dependency order). Each prompt
holds the task, its acceptance criteria verbatim, the rule lines it traces to, the locked stack
for its layer, inputs and the stop conditions; nothing else, so an agent needs no other file.

Sessions: tasks are also packed into SESSION-n.md files sized by the project's `session`
setting (small / medium / large = a budget of files touched). A small feature becomes one
session; related tasks share one; a task bigger than the budget gets its own session and is
flagged in _order.md so sw-forge splits it. A SESSION file is what you hand to a coding agent.
The folder is regenerated each run (prompts of withdrawn tasks are removed). Prompts are
derived: never edit them; change the story or tasks and regenerate.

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
    frontmatter,
    fsio,
    hashing,
    ids,
    markdown,
    paths,
    schema,
    stack,
    task_validation,
    workspace,
)


def _order(blocks: dict) -> list[str]:
    """Task IDs in dependency order; ties keep file order. Cycles keep file order too."""
    deps = {
        tid: [r.id for r in ids.find_refs(b.field_line("Depends on")) if r.id in blocks]
        for tid, b in blocks.items()
    }
    done: list[str] = []
    pending = list(blocks)
    while pending:
        ready = [t for t in pending if all(d in done for d in deps[t])]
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
    if target and (paths.story(base, target)).is_file():
        tbody = frontmatter.parse((paths.story(base, target)).read_text(encoding="utf-8")).body
        cited += tbody
    code, tests = [], []
    for a in sorted((base / "analysis" / "as-is").glob("*.analysis.md")):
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


def _plan_section(base: Path, feat: str, tid: str) -> str:
    """The task's own detailed plan section, verbatim; empty when the plan has none yet."""
    path = paths.plan_file(base, feat)
    if not path.is_file():
        return ""
    section = task_validation.task_sections(
        frontmatter.parse(path.read_text(encoding="utf-8")).body
    ).get(tid)
    return section.text.strip() if section else ""


def _answered(base: Path, feat: str) -> list[str]:
    """Answers already recorded for this feature, so a coder does not reopen them."""
    folder = base / "records"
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
    story_path = paths.story(base, feat)
    tasks_path = paths.tasks_file(base, feat)
    if not story_path.is_file() or not tasks_path.is_file():
        return [], [f"{feat}: story or tasks file missing"]
    story = story_path.read_text(encoding="utf-8")
    tasks_text = tasks_path.read_text(encoding="utf-8")
    sp, tp = frontmatter.parse(story), frontmatter.parse(tasks_text)
    if sp.error or tp.error or not sp.fm or not tp.fm:
        return [], [f"{feat}: invalid front matter"]
    status = str(tp.fm.get("status", "draft"))
    if status != "ready" and not draft:
        return [], [f"{feat}: tasks status is {status}; pass tasks.py --mark-ready first"]
    # A current plan is what makes a prompt implementable. Format 2 supports partial
    # plans: only planned-or-beyond tasks get a prompt; the others are listed in _order.md
    # as "Not planned yet" and stay not-started until a later wave. Legacy plans need
    # every active task covered.
    fmt = task_validation.plan_format_of(base, feat)
    plan_exists = (paths.plan_file(base, feat)).is_file()
    plan_problems = [
        f
        for f in task_validation.plan_findings(base, feat)
        if f.startswith("TASK-") and "section" in f
    ]
    if fmt == task_validation.PLAN_PARTIAL:
        # A section for a not-started task is stale but does not block prompts for the
        # planned tasks; a missing section for a planned task does block them.
        plan_problems = [
            f
            for f in plan_problems
            if "but task is not-started" not in f and "names no active task" not in f
        ]
    if plan_exists and plan_problems and not draft:
        return [], [
            f"{feat}: some planned tasks have no current plan section; run sw-forge first",
            *plan_problems[:4],
        ]
    full_hash = hashing.draft_hash(story)
    spec_hash = full_hash[:19]  # sha256:<12>, enough to detect a stale prompt
    if tp.fm.get("spec_hash") != full_hash:
        return [], [f"{feat}: tasks are stale against the story; regenerate tasks first"]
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
        if fmt == task_validation.PLAN_PARTIAL and markdown.task_progress(b) == "not-started":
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
        plan_detail = _plan_section(base, feat, tid)
        if plan_detail:
            lines += ["## Implementation plan", plan_detail, ""]
        else:
            lines += [
                "## Implementation plan",
                "UNKNOWN — the plan has no section for this task; stop and ask.",
                "",
            ]
        stack_line = b.field_line("Stack") or stack.layer_line(profile, layer)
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
        lines += ["", "## Inputs"]
        for name in ("Depends on", "Touches", "Visuals"):
            value = b.field_line(name)
            if value:
                lines.append(f"{name}: {value}")
        test = ((profile or {}).get("layers") or {}).get(layer or "", {}).get("test")
        stop_if = (b.field_line("Stop and ask if") or "an AC or rule is unclear").rstrip(".")
        lines += [
            "",
            "## Rules of engagement",
            "- Implement this task only. Do not edit story, plan, tasks or prompt files.",
            "- Use only the stack above. New libraries outside it: stop and ask.",
            f"- Before done: `{test}` passes."
            if test
            else "- Before done: tests for the Done when pass.",
            f"- Stop and ask if: {stop_if}.",
            "- Stop on any conflict between code, criteria and stack. Do not guess.",
            "- Report: files changed, test result, AC IDs satisfied.",
        ]
        target = folder / f"{tid}.md"
        fsio.atomic_write(target, "\n".join(lines).rstrip() + "\n")
        written.append(target)
    sessions = _sessions(order, blocks, written, _budget(base))
    session_files = _write_sessions(folder, feat, summary, spec_hash, sessions, blocks)
    keep = {p.name for p in written} | {p.name for p in session_files} | {"_order.md"}
    for old in folder.glob("*.md"):
        if old.name not in keep:
            old.unlink()
    index = [f"# {feat} — task order", "", f"spec_hash {spec_hash}", ""]
    index += [f"{n}. {tid} — {blocks[tid].title}" for n, tid in enumerate(order, 1)]
    if fmt == task_validation.PLAN_PARTIAL:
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


def _weight(block) -> int:
    """Files a task touches; a task that names none counts as one."""
    touches = [t for t in re.split(r"[,;]", block.field_line("Touches") or "") if t.strip()]
    return max(1, len(touches))


def _sessions(order: list[str], blocks: dict, written: list[Path], budget: int) -> list[dict]:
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
        weight = _weight(blocks[tid])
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


def _write_sessions(folder, feat, summary, spec_hash, sessions, blocks) -> list[Path]:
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
        ]
        if group["oversized"]:
            lines.append(
                "- OVERSIZED: this task is larger than one session. Stop at each natural "
                "checkpoint (a passing test) and report; sw-forge should split it."
            )
        for tid, path in group["tasks"]:
            body = path.read_text(encoding="utf-8").strip()
            lines += ["", "---", "", body.replace(f"# {tid}", f"## Task {tid}", 1)]
        target = folder / f"SESSION-{n}.md"
        fsio.atomic_write(target, "\n".join(lines).rstrip() + "\n")
        out.append(target)
    return out


def _root_of(base: Path) -> Path:
    root = workspace.find_root(base)
    if root is None:
        raise ValueError("no workspace")
    return root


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
