#!/usr/bin/env python3
"""Write the session prompts a coding agent (Claude Code or similar) implements from.

    task_prompts.py --feat FEAT-NNN [--scope SCOPE] [--cwd <project>] [--draft]

Output: work/<group>/FEAT-NNN/plans/prompts/SESSION-n.md plus _order.md (dependency order).
A session packs planned tasks under the project's `session` budget (small / medium / large =
files touched). Each SESSION file is one build brief, every fact once: the goal, the rules and
settled choices, the criteria its tasks meet, then what to build per task (from the plan) and
when it is done. The status work is two commands, `forge.py session start` and `session end`.
An agent needs no other spec file. A task bigger than the budget gets its own session and is
flagged in _order.md so sw-forge splits it. The folder is regenerated each run. Prompts are
derived: never edit them; change the feature, tasks or plan and regenerate.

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
    audience,
    changes,
    deps,
    designreview,
    frontmatter,
    fsio,
    hashing,
    ids,
    landing,
    live,
    markdown,
    paths,
    plan_doc,
    proof,
    schema,
    stack,
    task_validation,
    taskdoc,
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


def _bullets(body: str, name: str) -> list[str]:
    """The lines of a section worth a builder's time: no None, picture or bare pointer."""
    section = markdown.sections(body).get(name)
    kept = []
    for _, line in section.lines if section else []:
        text = line.strip()
        if re.match(r"(?i)visuals\s*:", text):
            break
        if not text or re.match(r"(?i)none\b", text) or text.startswith(("![", "|--", "<")):
            continue
        kept.append(text if text.startswith(("-", "*", "|")) or line[:1] == " " else f"- {text}")
    return kept


RULE_SECTIONS = ("Business rules", "Non-functional")


def _rule_ids(text: str) -> set[str]:
    return {r.id for r in ids.find_refs(text) if r.id.startswith(("BR-", "NFR-"))}


def _rule_items(body: str) -> list[str]:
    """Each rule of the feature whole: a bullet with its example lines, a heading with all it
    holds, or a paragraph or table of its own."""
    items: list[list[str]] = []
    for name in RULE_SECTIONS:
        section = markdown.sections(body).get(name)
        rule: list[str] = []
        gap = True
        for _, line in section.lines if section else []:
            if not line.strip():
                gap = True
                continue
            headed = bool(rule) and rule[0].startswith("#") and not line.startswith("#")
            fresh = line.startswith(("#", "- ", "* ")) or (gap and line[:1] != " ")
            if not rule or (fresh and not headed):
                rule = []
                items.append(rule)
            rule.append(line.rstrip())
            gap = False
    whole = ["\n".join(lines).strip() for lines in items]
    return [i for i in whole if not re.match(r"(?i)([-*]\s*)?(none\b|<)", i)]


def _unnamed(body: str, tasks: list[str]) -> list[str]:
    """The rules no task would carry: without an ID, or named by no task and by no criterion a
    task traces to. A withdrawn one (struck through) is no rule."""
    section = markdown.sections(body).get("Acceptance criteria")
    refs = [r.id for text in tasks for r in ids.find_refs(text)]
    named = _rule_ids(markdown.ac_extract(section, [r for r in refs if r.startswith("AC-")]))
    named |= {r for r in refs if r.startswith(("BR-", "NFR-"))}
    return [i for i in _rule_items(body) if not _rule_ids(i) & named and "~~" not in i]


def _rules(body: str, refs: list[str], criteria: str, unnamed: list[str] | None = None) -> list:
    """Every rule the tasks trace to or a criterion names, then what else is settled: the choices
    the owner accepted, the answers given and the edge cases. Each once, in the feature's words.
    `unnamed` (agents only) keeps each rule whole and adds the rules nothing names."""
    wanted = {r for r in refs if r.startswith(("BR-", "NFR-"))} | _rule_ids(criteria)
    out = []
    if unnamed is not None:
        out = [i for i in _rule_items(body) if i in unnamed or _rule_ids(i) & wanted]
    for name in RULE_SECTIONS if unnamed is None else ():
        section = markdown.sections(body).get(name)
        for _, line in section.lines if section else []:
            if any(r in line for r in wanted) and line.strip() not in out:
                out.append(line.strip())
    out += _bullets(body, schema.CHECK_SECTION)
    for line in _bullets(body, "Decisions"):
        row = markdown.cells(line) if line.startswith("|") else []
        if row and row[0].lower() != "question" and len(row) > 1:
            out.append(f"- {row[0]} {row[1]}")
        elif not row:
            out.append(line)
    return out + _bullets(body, "Edge cases and error behavior")


def _task_text(tid: str, block, plan, mark: str = "") -> str:
    """One task as its builder reads it: the plan's section, then what the task itself says."""
    lines = [f"### {tid} — {block.title}{mark}", ""]
    section = plan.tasks.get(tid) if plan else None
    if section:
        lines += [f"{name}: {section.fields.get(name, 'UNKNOWN')}" for name in plan_doc.TASK_FIELDS]
    else:
        lines.append("Plan: UNKNOWN — the plan has no section for this task; stop and ask.")
    said = [str(value).strip() for value in section.fields.values()] if section else []
    for name in ("Do", "Done when", "Visuals", "Stop and ask if"):
        value = block.field_line(name)
        if value and value.lower() != "none" and value.strip() not in said:
            lines.append(f"{name}: {value}" if "\n" not in value else f"{name}:\n{value}")
    return "\n".join(lines)


def _stack_lines(profile, layers: list) -> list[str]:
    libs = (profile or {}).get("libraries") or {}
    found = [(layer, stack.layer_line(profile, layer)) for layer in layers]
    out = [f"Stack, {layer}: {line}" for layer, line in found if line]
    if not ((profile or {}).get("locked") or {}).get("hash"):
        out.append("Stack: NOT LOCKED")
    out += [f"Convention: {c}" for c in (profile or {}).get("conventions") or []]
    if libs.get("forbidden"):
        out.append("Forbidden: " + ", ".join(libs["forbidden"]))
    if libs.get("needs_approval"):
        out.append("Ask before using: " + ", ".join(libs["needs_approval"]))
    return out


def _change_text(base: Path, feat: str, cr: str, body: str) -> list[str]:
    """What a change request asks: its reworded items as rows, then the full text of each criterion
    it changes or adds, under the ID it will have, and what it withdraws."""
    rows, blocks = changes.story_rows(base, feat, cr), changes.criteria(body)
    building = set(changes.to_build(base, feat, cr).values())
    words, criteria, gone, named = [], [], [], []
    whole: list[str] | None = [] if audience.profile(base)["every_rule"] else None
    for story in dict.fromkeys(row.feat for row in rows if row.feat in building):
        old = landing.story_body(base, story)
        new = landing.rewrite(old, story, rows, blocks, cr)
        mine = [row for row in rows if row.feat == story]
        for row in mine:
            if row.action == "reword":
                items = ", ".join(landing.reworded(row, old)) or "wording outside its criteria"
                words.append(f"| {story} | {items} | {row.was} | {row.now} |")
        wanted = [t for row in mine if row.action == "change" for t in row.targets]
        wanted += new.added.values()
        section = markdown.sections(new.body).get("Acceptance criteria")
        text = markdown.ac_extract(section, wanted)
        criteria += [text] if text else []
        gone += [f"- {t}" for row in mine if row.action == "remove" for t in row.targets]
        named += (
            [line for line in _rules(new.body, [], text, whole) if line.startswith("- BR")]
            if text
            else []
        )
    out: list[str] = []
    if words:
        out += ["## Words that change", "", "| Story | Criteria | Was | Now |", "|---|---|---|---|"]
        out += [*words, ""]
    if named:
        out += ["## Rules", "", *dict.fromkeys(named), ""]
    if criteria:
        out += ["## Acceptance criteria: one named test each", "", "\n\n".join(criteria), ""]
    if gone:
        out += ["## Withdrawn: take out the behaviour and its test", "", *gone, ""]
    return [*out, "Every other criterion keeps holding; its tests stay green.", ""]


def build_change(base: Path, scope: str, cr: str, feat: str | None = None):
    """The build briefs of a nested change request, in its own plans/prompts folder."""
    feat, path = changes.locate(base, cr, feat)
    problems = changes.plan_gate(base, feat, cr) or changes.check_plan(base, feat, cr)
    if problems:
        return [], problems[:5]
    text = path.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    plan = plan_doc.parse(paths.cr_plans_of(base, feat, cr)[0])
    blocks = changes.task_blocks(base, feat, cr)
    order = _order(blocks)

    def tested(last: bool) -> list[str]:
        needed = last and proof.wanted(base, feat, plan)
        return proof.of_change(base, feat, cr, set(blocks)) if needed else []

    bodies = {
        tid: _task_text(tid, blocks[tid], plan)
        for tid in order
        if markdown.task_progress(blocks[tid]) != "done"
    }
    folder = paths.cr_plan_dir(base, feat, cr) / paths.PROMPTS
    folder.mkdir(parents=True, exist_ok=True)
    profile = stack.effective(_root_of(base), scope)
    why = markdown.sections(parsed.body).get("Why")

    def shared(tids: list[str]) -> list[str]:
        layers = list(dict.fromkeys(markdown.task_layer(blocks[t].title) for t in tids))
        out = [*_change_text(base, feat, cr, parsed.body), "## Build", "", _context(plan)]
        return out + _stack_lines(profile, layers)

    weights = {t: max(1, len(s.files)) for t, s in plan.tasks.items()}
    sessions = _sessions(order, blocks, list(bodies), _budget(base), weights)
    parts = {
        "goal": " ".join(why.text.split()) if why else "",
        "dod": _dod(base, feat, plan, cr),
        "final": True,
        "commands": lambda n, last: _status_commands(base, scope, cr, n, plan, last, tested(last)),
        "checks": lambda last: _checks(base, plan, last, _layer_tests(profile, blocks, bodies)),
        "shared": shared,
        "bodies": bodies,
    }
    title = str((parsed.fm or {}).get("title") or cr)
    written = _write_sessions(folder, cr, title, changes.cr_hash(text)[:19], sessions, parts)
    for old in folder.glob("SESSION-*.md"):
        if old not in written:
            old.unlink()
    return written, []


def unnamed_rules(base: Path, feat: str) -> list[str] | None:
    """The rules every session of the feature carries because nothing names them (`_unnamed`);
    None in an audience that leaves them out (kitlib/audience.py, every_rule)."""
    if not audience.profile(base)["every_rule"]:
        return None
    blocks = markdown.task_blocks(frontmatter.parse(taskdoc.text(base, feat) or "").body)
    feature = frontmatter.parse(paths.feature_doc(base, feat).read_text(encoding="utf-8"))
    return _unnamed(feature.body, [b.field_line("Traces to") for b in blocks.values()])


def build(base: Path, scope: str, feat: str, draft: bool) -> tuple[list[Path], list[str]]:
    feature_path = paths.feature_doc(base, feat)
    tasks_text = taskdoc.text(base, feat)
    if not feature_path.is_file() or tasks_text is None:
        return [], [f"{feat}: feature or tasks missing"]
    feature_doc = feature_path.read_text(encoding="utf-8")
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
    context = _context(plan) if plan else ""
    dod = _dod(base, feat, plan)
    context += _contracts(base, scope, feat, plan)
    design_docs = plan.section_text(plan_doc.DESIGN_SECTION) if plan else ""
    full_hash = hashing.draft_hash(feature_doc)
    spec_hash = full_hash[:19]  # sha256:<12>, enough to detect a stale prompt
    if tp.fm.get("spec_hash") != full_hash:
        return [], [f"{feat}: tasks are stale against the feature; regenerate tasks first"]
    ac_section = markdown.sections(sp.body).get("Acceptance criteria")
    acs = markdown.ac_blocks(ac_section)
    blocks = markdown.task_blocks(tp.body)
    profile = stack.effective(_root_of(base), scope)
    summary = str(sp.fm.get("title") or sp.fm.get("jira_summary") or feat)
    folder = paths.prompts_dir(base, feat)
    folder.mkdir(parents=True, exist_ok=True)
    order = _order(blocks)
    existing = _existing(base, feat, sp.fm, sp.body)
    prompted: dict[str, str] = {}
    traced: dict[str, list[str]] = {}
    unnamed = unnamed_rules(base, feat)
    for tid in order:
        b = blocks[tid]
        # Plans are written one session at a time: a not-started task has no plan yet, and a
        # done task's session is history. Only the sessions still to build get a prompt.
        if markdown.task_progress(b) in ("not-started", "done"):
            continue
        traced[tid] = [r.id for r in ids.find_refs(b.field_line("Traces to"))]
        draft_mark = " · DRAFT: do not start" if status != "ready" else ""
        prompted[tid] = _task_text(tid, b, plan, draft_mark)

    def shared(tids: list[str]) -> list[str]:
        """What to know before building: rules, criteria, then how the code is approached."""
        refs = list(dict.fromkeys(r for tid in tids for r in traced.get(tid, [])))
        layers = list(dict.fromkeys(markdown.task_layer(blocks[tid].title) for tid in tids))
        wanted = [r for r in refs if r.startswith("AC-")]
        criteria = markdown.ac_extract(ac_section, wanted)
        criteria += "".join(f"\n- {ref}: UNKNOWN" for ref in wanted if ref not in acs)
        out = ["## Rules", "", *(_rules(sp.body, refs, criteria, unnamed) or ["None"])]
        out += _answered(base, feat)
        out += ["", "## Acceptance criteria: one named test each", "", criteria.strip() or "None"]
        screen = _bullets(sp.body, "UI/UX")
        if screen:
            out += ["", "## Screen", "", *screen]
        out += ["", "## Build", "", context or "UNKNOWN"]
        out += _stack_lines(profile, layers)
        if design_docs and any(layer in schema.UI_TASK_LAYERS for layer in layers):
            out += ["Read DESIGN.md first and use its tokens. Design files:", design_docs]
        if existing["target"] and (existing["read_first"] or existing["keep"]):
            out.append(f"Changes {existing['target']}; behaviour not in the Delta stays as is.")
        if existing["read_first"]:
            out.append("Follow these files, do not restructure them: ")
            out[-1] += "; ".join(existing["read_first"])
        if existing["keep"]:
            out += ["Must not change:", *(f"- {k}" for k in existing["keep"])]
        if existing["tests"]:
            out.append("Regression tests (must stay green): " + "; ".join(existing["tests"]))
        return out

    def tested(tids: list[str]) -> list[str]:
        """The criteria this session finishes, given that the sessions before it are done."""
        if not proof.wanted(base, feat, plan):
            return []
        built = {t for t in prompted if order.index(t) <= max(map(order.index, tids))}
        mine = {r for t in tids for r in traced.get(t, [])}
        return [ac for ac in proof.due(ac_section, blocks, built) if ac in mine]

    weights = {t: max(1, len(plan.tasks[t].files)) for t in plan.tasks} if plan else {}
    sessions = _sessions(order, blocks, list(prompted), _budget(base), weights)
    pending = [tid for tid in order if markdown.task_progress(blocks[tid]) == "not-started"]
    session_files = _write_sessions(
        folder,
        feat,
        summary,
        spec_hash,
        sessions,
        {
            "goal": _goal(sp),
            "dod": dod,
            "final": not pending,
            "commands": lambda n, last: _status_commands(
                base, scope, feat, n, plan, last, tested([t for t, _ in sessions[n - 1]["tasks"]])
            ),
            "checks": lambda last: _checks(
                base, plan, last, _layer_tests(profile, blocks, prompted)
            ),
            "shared": shared,
            "bodies": prompted,
        },
    )
    keep = {p.name for p in session_files} | {"_order.md"}
    for old in folder.glob("*.md"):
        if old.name not in keep:
            old.unlink()
    index = [f"# {feat} — task order", "", f"spec_hash {spec_hash}", ""]
    index += [f"{n}. {tid} — {blocks[tid].title}" for n, tid in enumerate(order, 1)]
    built = [tid for tid in order if markdown.task_progress(blocks[tid]) == "done"]
    if built:
        index += ["", "## Built", ""]
        index += [f"- {tid} — {blocks[tid].title}" for tid in built]
    if pending:
        index += ["", "## Not planned yet (planned one session at a time, after the last one)", ""]
        index += [f"- {tid} — {blocks[tid].title}" for tid in pending]
    if sessions:
        index += ["", "## Sessions (hand one SESSION file to the coding agent at a time)", ""]
        for n, group in enumerate(sessions, 1):
            tids = [t for t, _ in group["tasks"]]
            flag = " — OVERSIZED: split it with the BA in sw-craft" if group["oversized"] else ""
            index.append(f"{n}. SESSION-{n}.md — {', '.join(tids)} ({group['weight']} files){flag}")
    fsio.atomic_write(folder / "_order.md", "\n".join(index) + "\n")
    return session_files, []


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
    have = {getattr(p, "stem", p): p for p in written}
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


def _context(plan) -> str:
    """The plan's Context without the lines this brief already holds (commands, rule IDs)."""
    kept, skip = [], False
    for line in plan.section_text("Context").splitlines():
        name = re.match(r"\s*([A-Z][a-z]+(?: [a-z]+)*)\s*:", line)
        if name:
            skip = name.group(1) in ("Commands", "Rules")
            skip = skip or bool(re.search(r":\s*None\b", line))
        if not skip:
            kept.append(line)
    return "\n".join(kept).strip()


def _goal(feature) -> str:
    """Why this is built, in one or two sentences: the feature's brief, else its Goal."""
    recap = feature.fm.get("recap")
    brief = str((recap or {}).get("brief") or "").strip() if isinstance(recap, dict) else ""
    goal = markdown.sections(feature.body).get("Goal")
    return brief or (" ".join(goal.text.split()) if goal else "")


def _layer_tests(profile, blocks: dict, prompted: dict) -> list[str]:
    """The stack's test command of each layer, for a plan without a Verify section."""
    layers = (profile or {}).get("layers") or {}
    names = dict.fromkeys(markdown.task_layer(blocks[tid].title) for tid in prompted)
    found = [(layers.get(name or "") or {}).get("test") for name in names]
    return [f"`{command}`" for command in found if command]


def _status_commands(
    base: Path, scope: str, feat: str, n: int, plan, last: bool, criteria: list[str] | None = None
) -> list[str]:
    """The two commands around the work. They write every status, evidence line and board, so no
    session ends with the code done and the spec still saying `planned` (forge.py session)."""
    root = workspace.find_root(base)
    project = root.parent if root is not None else base
    forge = _command(Path(__file__).resolve().parent / "forge.py", project)
    names = verify.needed(plan, "feature" if last else "task") if verify.has_section(plan) else []
    flags = "".join(f" --check {name}=<exit>" for name in names)
    flags += " --dod" if last and names and feat.startswith("FEAT-") else ""
    flags += proof.flags(criteria or [])
    session = f"{feat}/{n} --scope {scope}"
    return [
        f"Start: `{forge} session start {session}`",
        f'End: `{forge} session end {session}{flags} --evidence "<test command and its result>"`',
        'Stuck on a task: add `--blocked <TASK> --reason "<what is missing>"`. Do what the end '
        "command prints under `next`; never edit spec files by hand.",
    ]


def _checks(base: Path, plan, last: bool, tests: list[str]) -> list[str]:
    if not verify.has_section(plan):
        return [f"- {', '.join(tests) if tests else 'The tests of the criteria above'} pass."]
    commands = verify.commands(plan)
    needed = verify.needed(plan, "feature" if last else "task")
    if "map" in needed:
        # The plan names the kit's script; the builder needs the way to it.
        root = workspace.find_root(base)
        script = _command(_shared / "skeleton.py", root.parent if root else base)
        commands["map"] = commands["map"].replace("`skeleton.py ", f"`{script} ")
    return [f"- {name}: {commands[name]} exits 0." for name in needed]


def _dod(base: Path, feat: str, plan, cr: str | None = None) -> str:
    """The Feature DoD as the last session reads it: the design review with the command that
    starts it, and no line for a review nobody asks for."""
    out = []
    for line in plan.section_text("Feature DoD").splitlines() if plan else []:
        if designreview.is_line(line):
            if not designreview.needed(base, feat, cr):
                continue
            root = workspace.find_root(base)
            script = _command(_shared / "design_handoff.py", root.parent if root else base)
            line += (
                f". After the tasks, start the app and run `{script} brief --mode review "
                f"{designreview.where(feat, cr)} --url <address>`; the End command names each "
                "step after it"
            )
        out.append(line)
    return "\n".join(out)


def _write_sessions(folder, feat, summary, spec_hash, sessions, parts) -> list[Path]:
    out = []
    for n, group in enumerate(sessions, 1):
        tids = [t for t, _ in group["tasks"]]
        # The feature's last session only when no task is left to plan after it.
        last = n == len(sessions) and parts.get("final", True)
        lines = [
            f"# Build {feat}, session {n}: {summary}",
            "",
            f"spec_hash {spec_hash} · covers {', '.join(tids)}",
            "",
        ]
        if parts.get("commands"):
            lines += [*parts["commands"](n, last), ""]
        if parts.get("goal"):
            lines += [parts["goal"], ""]
        if group["oversized"]:
            lines += [
                "OVERSIZED: this task is larger than one session. Stop at each passing test and "
                "report; split it with the BA in sw-craft.",
                "",
            ]
        if parts.get("shared"):
            lines += parts["shared"](tids)
        bodies = parts.get("bodies") or {}
        for tid, item in group["tasks"]:
            body = bodies.get(tid)
            if body is None:
                body = Path(item).read_text(encoding="utf-8").strip()
                body = body.replace(f"# {tid}", f"### {tid}", 1)
            lines += ["", body]
        lines += ["", "## Done when", ""]
        if len(tids) > 1:
            lines.append("- Tasks are built in the order above; one is tested before the next.")
        if parts.get("checks"):
            lines += parts["checks"](last)
        if last and parts["dod"]:
            lines += [
                line if line.lstrip().startswith(("-", "*")) or line[:1] == " " else f"- {line}"
                for line in parts["dod"].splitlines()
                if line.strip()
            ]
        lines.append(
            "- Only the files named above changed. When code, criteria and stack disagree, or a "
            "library outside the stack is needed, stop and ask; never guess."
        )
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
    parser.add_argument("--feat", help="the feature; not needed with --cr")
    parser.add_argument("--cr", help="write the briefs of this nested change request (CR-NNN)")
    parser.add_argument("--scope")
    parser.add_argument("--cwd", default=".")
    parser.add_argument("--draft", action="store_true", help="also for tasks not yet ready")
    args = parser.parse_args(argv)
    try:
        cwd = Path(args.cwd).resolve()
        root = workspace.find_root(cwd)
        if root is None:
            raise ValueError("no workspace")
        if not (args.feat or args.cr):
            raise ValueError("name --feat FEAT-NNN or --cr CR-NNN")
        scope = workspace.resolve(root, args.scope, args.feat or args.cr, cwd, True)
        base = workspace.scope_dir(root, scope)
        feat = args.feat.split(":")[-1] if args.feat else None
        if args.cr:
            written, problems = build_change(base, scope, args.cr.split(":")[-1], feat)
        else:
            written, problems = build(base, scope, str(feat), args.draft)
        if problems:
            print("\n".join(problems), file=sys.stderr)
            return 1
        for p in written:
            print(p.relative_to(workspace.scope_dir(root, scope)).as_posix())
        for item in (unnamed_rules(base, str(feat)) or []) if written and not args.cr else []:
            print(
                f'warning: rule "{" ".join(item.split()[:8])}" is named by no task and no '
                "criterion, so every session carries it; give it an ID and name it where it is "
                "built",
                file=sys.stderr,
            )
        return 0
    except workspace.AskUser as exc:
        print(f"{exc} options: {exc.options}", file=sys.stderr)
        return 2
    except (OSError, ValueError, workspace.WorkspaceError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
