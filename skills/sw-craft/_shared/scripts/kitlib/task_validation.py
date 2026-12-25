"""Read-only task coverage and planning checks shared by board, CLI and publish."""

import re
from pathlib import Path

from kitlib import (
    frontmatter,
    hashing,
    ids,
    markdown,
    paths,
    plan_doc,
    progress,
    rtm,
    schema,
    taskdoc,
    workspace,
)

APPROVED = ("accepted", "published", "ready-for-dev", "in-development", "done")
# A task says what must happen; the plan says which code changes. A code file name in a task is
# a sign the two are mixed up.
CODE_FILE = re.compile(
    r"\b[\w./-]+\.(?:py|ts|tsx|js|jsx|java|kt|go|rs|dart|rb|php|cs|swift|cpp|c|h|vue|svelte"
    r"|css|scss|sql|yaml|yml|json|toml|gradle)\b"
)


def asset_rows(base: Path) -> dict[str, tuple[str, str]]:
    """ASSET id to (kind, refs) from the scope's asset registry; empty when there is none."""
    path = base / paths.ASSET_REGISTRY
    if not path.is_file():
        return {}
    try:
        doc = rtm.read_table(path, list(schema.ASSET_REGISTRY_COLUMNS))
    except (OSError, ValueError):
        return {}
    kind, refs = doc.table.col("Kind"), doc.table.col("Refs")
    return {row[0].split(":")[-1]: (row[kind] or "other", row[refs]) for row in doc.table.rows}


def asset_files(base: Path) -> dict[str, str]:
    """ASSET id to its file, relative to the scope base; empty when there is no registry."""
    path = base / paths.ASSET_REGISTRY
    if not path.is_file():
        return {}
    try:
        doc = rtm.read_table(path, list(schema.ASSET_REGISTRY_COLUMNS))
    except (OSError, ValueError):
        return {}
    col = doc.table.col("File")
    return {row[0].split(":")[-1]: row[col] for row in doc.table.rows}


def asset_kinds(base: Path) -> dict[str, str]:
    """ASSET id to kind."""
    return {key: kind for key, (kind, _) in asset_rows(base).items()}


def _visual_findings(base: Path, tid: str, block, layer: str | None, feature_visuals: set[str]):
    """A task's Visuals must name registered assets or existing diagrams; UI tasks must cite one."""
    text = block.field_line("Visuals")
    cited = [r.id for r in ids.find_refs(text) if r.id.startswith("ASSET-")]
    diagrams = [
        p.rstrip(".,;") for p in text.replace(",", " ").split() if p.startswith("diagrams/")
    ]
    kinds = asset_kinds(base)
    out = [
        f"{tid}: Visuals names {a}, which is not in the asset registry"
        for a in cited
        if a not in kinds
    ]
    out += [
        f"{tid}: Visuals names {p}, which does not exist"
        for p in diagrams
        if not (base / p).is_file()
    ]
    if layer in schema.UI_TASK_LAYERS and feature_visuals and not (cited or diagrams):
        out.append(
            f"{tid}: a {layer} task needs Visuals: cite the mockup or diagram it builds "
            f"({', '.join(sorted(feature_visuals))})"
        )
    return out


def workspace_root(base: Path):
    """The spec root that holds base, or None when base is not inside a workspace."""
    try:
        return workspace.find_root(base)
    except workspace.AskUser:
        return None


def _dep_ids(block) -> set[str]:
    raw = block.field_line("Depends on").strip() if block else ""
    if not raw or raw.lower() == "none":
        return set()
    return {part.strip() for part in raw.replace(",", " ").split() if part.startswith("TASK-")}


def _ordered(before: str, after: str, blocks) -> bool:
    """True when `after` is built after `before`, directly or through the tasks between them."""
    seen: set[str] = set()
    pending = [before]
    while pending:
        current = pending.pop()
        if current in seen:
            continue
        seen.add(current)
        for other in blocks:
            if current in _dep_ids(blocks.get(other)):
                if other == after:
                    return True
                pending.append(other)
    return False


def overlap_findings(files: dict[str, list[str]], blocks) -> list[str]:
    """Two tasks whose plan sections write the same file must be ordered by Depends on.

    The order may be indirect: A → B → C builds C after A, so A and C never write the file at
    the same moment. Only a pair with no path between them in either direction is a finding.
    """
    items = [(tid, {p.removeprefix("new:") for p in paths_}) for tid, paths_ in files.items()]
    found = []
    for index, (tid, touched) in enumerate(items):
        for other, other_paths in items[index + 1 :]:
            if not touched & other_paths:
                continue
            if _ordered(tid, other, blocks) or _ordered(other, tid, blocks):
                continue
            found.append(f"{tid} and {other} change the same file and neither Depends on the other")
    return found


def new_path_findings(
    root: Path, scope: str, files: dict[str, list[str]], blocks=None
) -> list[str]:
    """A `(new)` file is legal only under a registered code root.

    Its parent folder must exist, or the plan must declare that folder `(new)` in the same task
    or an earlier one. A greenfield feature therefore writes `new:src/ui/` beside the files it
    puts there, and a later task's file is legal once the earlier task has made the folder
    (`_ordered`). Naming the folder is what proves the path was thought about; without it a
    deep path is a finding.
    """
    from kitlib import coderoots

    try:
        registered = coderoots.registered(root, scope)
        folder = workspace.code_root(root, scope)
        repo = workspace.code_repo_root(root)
    except (workspace.WorkspaceError, workspace.AskUser):
        registered, folder, repo = [], None, None
    # `new:src/ui/` declares the folder; `new:src/ui/shell.rs` is a file in it.
    folders: dict[str, list[str]] = {}
    for tid, items in files.items():
        for item in items:
            if item.startswith("new:") and item.endswith("/"):
                folders.setdefault(item[4:].rstrip("/"), []).append(tid)
    found = []
    for tid, items in files.items():
        for item in items:
            if not item.startswith("new:") or item.endswith("/"):
                continue
            parent = Path(item[4:]).parent.as_posix()
            if parent in ("", "."):
                parent = item[4:]
            inside = False
            if registered and folder is not None and repo is not None:
                try:
                    target = workspace.safe_join(repo, parent)
                    inside = target == folder or folder in target.parents
                except workspace.WorkspaceError:
                    inside = False
            ok = inside and (repo / parent).is_dir()
            if not ok and inside:
                ok = any(
                    other == tid or (blocks is not None and _ordered(other, tid, blocks))
                    for other in folders.get(parent, [])
                )
            if not ok:
                found.append(
                    f"{tid}: new file {item[4:]} needs a registered code root and an existing "
                    f"parent folder (or `new:{parent}/` in an earlier task)"
                )
    return found


def _block_lines(body: str, block) -> list[str]:
    return body.splitlines()[block.line - 1 : block.end]


def _concern_findings(base: Path, tid: str, concern: str) -> list[str]:
    """A traced concern must exist and be decided for tasks (or absorbed into this one)."""
    path = ids.find_record(paths.record_dir(base, concern), concern)
    if path is None:
        return [f"{tid}: traces to {concern}, which is not a recorded concern"]
    fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
    outcome, state = str(fm.get("outcome") or ""), str(fm.get("status") or "")
    if outcome == "reject":
        return [f"{tid}: traces to {concern}, which was rejected; withdraw the task"]
    if state == "open":
        return [f"{tid}: traces to {concern}, which is still open; a person decides it first"]
    if outcome not in ("task", "absorb"):
        return [f"{tid}: traces to {concern}, decided as {outcome}, not as tasks"]
    return []


def check(base: Path, feat: str):
    """Keep the CLI's (path, findings, parsed) contract without writing files."""
    findings = []
    feature_doc = paths.feature_doc(base, feat)
    tasks_path = taskdoc.source(base, feat) or feature_doc
    if not feature_doc.is_file():
        return None, [f"{feat}: feature draft not found"], None
    text = feature_doc.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    if parsed.error or not parsed.fm:
        return None, [f"{feat}: invalid feature front matter"], None
    status = str(parsed.fm.get("status", "unknown"))
    if status not in APPROVED:
        findings.append(f"{feat}: status is {status}; the review step in sw-craft finalizes it")
    # Imports are local to avoid a dependency cycle with the board evaluator.
    from kitlib.lifecycle import approval_state

    if approval_state(base, feat, text) != "fresh":
        findings.append(f"{feat}: active approval is absent, stale or invalidated")
    tasks_text = taskdoc.text(base, feat)
    if tasks_text is None:
        missing = f"{feat}: no tasks yet; write them in the feature's Tasks section"
        return tasks_path, [*findings, missing], None
    tp = frontmatter.parse(tasks_text)
    if tp.error or not tp.fm:
        return tasks_path, [*findings, f"tasks front matter: {tp.error or 'missing'}"], None
    if tp.fm.get("feat") not in (feat, f"{parsed.fm.get('scope')}:{feat}"):
        findings.append("tasks file belongs to another feature")
    if tp.fm.get("spec_hash") != hashing.draft_hash(text):
        findings.append("tasks are stale: spec_hash differs from the current feature")
    section = markdown.sections(parsed.body).get("Acceptance criteria")
    acs = set(markdown.ac_blocks(section))
    blocks = markdown.task_blocks(tp.body)
    removed = set(markdown.task_tombstones(tp.body))
    if not acs:
        findings.append("feature has no active acceptance criteria")
    if not blocks:
        findings.append("tasks file has no active tasks")
    from kitlib import changes

    covered = changes.proven_elsewhere(base, feat)
    kinds = asset_kinds(base)
    listed = {str(a) for a in parsed.fm.get("assets") or []}
    feature_visuals = {a for a in listed if kinds.get(a) in schema.VISUAL_ASSET_KINDS}
    for tid, block in blocks.items():
        layer = markdown.task_layer(block.title)
        if layer is None:
            findings.append(
                f"{tid}: title needs a layer prefix, one of [{'], ['.join(schema.TASK_LAYERS)}]"
            )
        elif layer not in schema.TASK_LAYERS:
            findings.append(
                f"{tid}: unknown layer [{layer}]; use one of {', '.join(schema.TASK_LAYERS)}"
            )
        findings += _visual_findings(base, tid, block, layer, feature_visuals)
        refs = ids.find_refs(block.field_line("Traces to"))
        if not refs:
            findings.append(f"{tid}: Traces to is empty")
        for ref in refs:
            if ref.id.startswith("AC-"):
                covered.add(ref.id)
                if ref.id not in acs or (ref.scope and ref.scope != parsed.fm.get("scope")):
                    findings.append(f"{tid}: traces to {ref}, which is not an active criterion")
            elif ref.id.startswith("TC-"):
                # A technical task traces to the concern it answers (concern.md), not an AC.
                findings += _concern_findings(base, tid, ref.id)
        if not block.field_line("Do"):
            findings.append(f"{tid}: Do is empty; list the steps that complete this piece")
        for line in _block_lines(tp.body, block):
            retired = markdown.RETIRED_TASK_FIELDS.match(line)
            if retired:
                findings.append(
                    f"{tid}: {retired.group(1)} belongs in the plan (Files and Context), "
                    "not the task; remove it"
                )
        for name in ("Do", "Done when"):
            hit = CODE_FILE.search(block.field_line(name))
            if hit:
                findings.append(
                    f"{tid}: {name} names the code file {hit.group(0)}; say what must happen "
                    "and leave files to the plan"
                )
        said = block.field_line("Status") or ""
        if said.strip() and markdown.status_word(said) not in markdown.TASK_PROGRESS:
            findings.append(
                f"{tid}: Status {said.split()[0]!r} is not a status, so it reads as not-started; "
                "set it with sw-forge: forge.py status " + tid + " <not-started|planned|"
                "in-progress|done|blocked>"
            )
        if markdown.task_progress(block) == "done" and not block.field_line("Evidence"):
            findings.append(f"{tid}: done needs an Evidence line (how it was proven)")
    for ac in sorted(acs - covered):
        findings.append(f"{ac}: no task covers this criterion")
    number = ids.feat_number(feat)
    for tid in [*blocks, *removed]:
        parsed_id = ids.parse_task(tid)
        if parsed_id is None or parsed_id[0] != number:
            findings.append(f"{tid}: task number does not belong to {feat}")
    return tasks_path, findings, tp


def planning(base: Path, feat: str) -> dict:
    """Whether the feature's plan is deliverable, and which tasks it covers so far.

    A plan covers the tasks that are `planned` or beyond; the rest stay `not-started` and are
    planned in a later wave. The gate passes with no findings and an existing plan.
    """
    _, findings, _ = check(base, feat)
    plan = plan_doc.load(base, feat)
    plan_exists = plan is not None and bool(plan.body.strip())
    if not plan_exists:
        findings.append(f"{feat}: implementation plan is missing or empty")
    planned: list[str] = []
    pending: list[str] = []
    if plan_exists:
        findings += plan_findings(base, feat)
        blocks = progress.task_blocks(base, feat)
        planned = [t for t in sorted(blocks) if markdown.task_progress(blocks[t]) != "not-started"]
        pending = [t for t in sorted(blocks) if t not in planned]
    return {
        "passing": not findings and plan_exists,
        "findings": findings,
        "planned": planned,
        "pending": pending,
        "partial": bool(planned) and bool(pending),
    }


def task_sections(body: str) -> dict[str, markdown.Section]:
    """Plan sections by task ID: `### TASK-001-1 — [backend] title` is keyed `TASK-001-1`."""
    out: dict[str, markdown.Section] = {}
    for section in markdown.iter_sections(body, level=3):
        key = section.name.split()[0] if section.name else ""
        out.setdefault(key, section)
    return out


def _design_mode(base: Path) -> str:
    from kitlib import stack

    root = workspace_root(base)
    if root is None:
        return "none"
    try:
        scope = workspace.resolve(root, None, None, base, False)
        data = stack.load(stack.path_for(root, scope)) or {}
    except (OSError, ValueError, workspace.WorkspaceError, workspace.AskUser):
        return "none"
    return str((data.get("tooling") or {}).get("design") or "none")


NOT_STARTED_SECTION = "plan section but task is not-started; mark it planned with forge.py"


def section_findings(section: plan_doc.TaskPlan) -> list[str]:
    """What one task's plan section lacks."""
    out = []
    for name in plan_doc.TASK_FIELDS:
        if not section.fields.get(name):
            out.append(f"{section.id}: plan section has no {name}: line")
    if section.fields.get("Files") and not section.files:
        out.append(f"{section.id}: Files names no file; write `path (new|changed)`")
    return out


def _has_map(base: Path, feat: str) -> bool:
    """An app of this project has a change map with a row, or `feat` is the skeleton that
    writes the first ones."""
    from kitlib import changemap, coderoots, foundation, skeleton, stack, workspace

    root = workspace_root(base)
    if root is None:
        return False
    try:
        scope = workspace.resolve(root, None, None, base, False)
        tooling = (stack.load(stack.path_for(root, scope)) or {}).get("tooling") or {}
        homes = [workspace.code_root(root, scope), *coderoots.all_roots(root, scope)]
    except (OSError, ValueError, workspace.WorkspaceError, workspace.AskUser):
        return False
    apps = [".", *(foundation.layer_folder(tooling, k) for k in foundation.sub_projects(tooling))]
    pages = [changemap.read(home / at) for home in homes if home for at in apps]
    if feat in skeleton.features(base):
        return any(changemap.section(page) is not None for page in pages)
    return any(changemap.rows(page) for page in pages)


def plan_findings(base: Path, feat: str) -> list[str]:
    """What keeps a plan from being handed to a builder agent.

    Sections: Context (Approach, Read first, Commands), Feature DoD, Open Dev questions, and
    Design docs when design documents are on and a planned task draws UI. One task section, with
    Files, Change and Tests, for each task that is `planned` or beyond, none for a `not-started`
    or gone task. Two planned tasks changing one file depend on each other; a new file sits
    under a registered code root.
    """
    plan = plan_doc.load(base, feat)
    if plan is None:
        return [f"{feat}: implementation plan is missing"]
    if plan.error:
        return [f"{feat}: plan front matter: {plan.error}"]
    out = [
        f"{feat}: plan section '{n}' is missing"
        for n in plan_doc.SECTIONS
        if n not in plan.sections
    ]
    if "Context" in plan.sections:
        for name in plan_doc.CONTEXT_FIELDS:
            if not plan.context_field(name):
                out.append(f"{feat}: Context has no {name}: line")
    if "Feature DoD" in plan.sections and not plan.section_text("Feature DoD"):
        out.append(f"{feat}: Feature DoD is empty")
    # Every plan ends with the quality gate (kitlib/verify.py).
    from kitlib import deps, verify, workspace

    out += verify.section_findings(feat, plan)
    # The foundation chose end-to-end tests: every plan proves its flows with them.
    if verify.has_section(plan) and "e2e" not in verify.commands(plan):
        from kitlib import foundation as foundation_lib
        from kitlib import stack as stack_lib

        root_dir = workspace.find_root(base)
        if root_dir is not None:
            scope_id = str(workspace.load(base / workspace.FLAT_MANIFEST).get("scope") or "")
            saved = stack_lib.load(stack_lib.path_for(root_dir, scope_id)) or {}
            if foundation_lib.e2e_of(saved.get("tooling")):
                out.append(
                    f"{feat}: Verify has no E2E: line; the project runs end-to-end tests "
                    "(`make e2e`), or write `E2E: None — <why this feature has no flow>`"
                )
    # The code has a change map: every plan says what it does to it, so the map stays true.
    if verify.has_section(plan) and "map" not in verify.commands(plan) and _has_map(base, feat):
        out.append(
            f"{feat}: Verify has no Map: line; docs/architecture.md says what a change to a "
            "shared part reaches. Write `skeleton.py map-check --dir .` and the rows this feature "
            "changes, or `Map: None — <why it changes no shared part>`"
        )
    # Another feature builds against this one's contract: the plan states it (kitlib/deps.py).
    root = workspace.find_root(base)
    if root is not None:
        scope = str(workspace.load(base / workspace.FLAT_MANIFEST).get("scope") or "")
        users = [d.key for d in deps.needed_by(root, scope, feat) if d.kind == "needs_contract"]
        text = plan.section_text(deps.CONTRACT_SECTION)
        if users and text.strip().lower() in ("", "none", "unknown", "tbd"):
            out.append(
                f"{feat}: {', '.join(users)} build against this feature's contract; add a "
                "`## Contract` section (endpoints, messages, shapes they call)"
            )
    # Each plan answers for the tasks it covers (kitlib/chain.py); a task belongs to one plan.
    from kitlib import chain

    for row in chain.feature_state(base, feat)["plans"]:
        if row["state"] == "stale-tasks":
            out.append(
                f"{feat}: {row['file']} is stale: the tasks it covers changed since it was "
                "written; update it"
            )
    out += [f"{feat}: {problem}" for problem in chain.coverage_problems(base, feat)]
    blocks = progress.task_blocks(base, feat)
    planned = {t for t, b in blocks.items() if markdown.task_progress(b) != "not-started"}
    for tid in sorted(blocks):
        section = plan.tasks.get(tid)
        if section is None:
            if tid in planned:
                out.append(f"{tid}: plan section is missing")
            continue
        out += section_findings(section)
        if tid not in planned:
            out.append(f"{tid}: {NOT_STARTED_SECTION}")
    for name in sorted(set(plan.tasks) - set(blocks)):
        out.append(f"{name}: plan section names no active task")
    # The front matter of a split plan names the tasks its own file covers; `load` merges every
    # plan of the feature, so compare the whole list, never the first file's.
    listed = {
        str(t) for found in plan_doc.load_all(base, feat) for t in found.fm.get("tasks") or []
    }
    have = {t for t in plan.tasks if t in planned}
    if listed != have:
        missing = ", ".join(sorted(have ^ listed))
        out.append(f"{feat}: plan front matter `tasks` must list every section ({missing})")
    screen_tasks = [
        t for t in sorted(blocks) if markdown.task_layer(blocks[t].title) in schema.UI_TASK_LAYERS
    ]
    ui = any(t in planned for t in screen_tasks)
    if ui and _design_mode(base) != "none" and plan_doc.DESIGN_SECTION not in plan.sections:
        out.append(
            f"{feat}: plan section '{plan_doc.DESIGN_SECTION}' is missing; name the design "
            "files the UI tasks bring in or build from, or None with a reason"
        )
    # A feature with screens is done only after the owner's design skill looked at them built.
    from kitlib import designreview

    out += designreview.line_findings(base, feat, plan, screen_tasks)
    files = {t: plan.tasks[t].touches() for t in plan.tasks if t in planned}
    out += overlap_findings(files, blocks)
    root = workspace_root(base)
    if root is not None:
        scope = ""
        feature_doc = paths.feature_doc(base, feat)
        if feature_doc.is_file():
            scope = str(
                (frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {}).get("scope")
                or ""
            )
        out += new_path_findings(root, scope, files, blocks)
    return out


def label(base: Path, feat: str) -> str:
    """`FEAT-001 — Request a refund (LEG-100)`: the ID with the names a reader knows it by."""
    feature_doc = paths.feature_doc(base, feat)
    fm = (
        (frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {})
        if feature_doc.is_file()
        else {}
    )
    name = str(fm.get("title") or fm.get("jira_summary") or "")
    aliases = [str(a) for a in fm.get("aliases") or []]
    text = f"{feat} — {name}" if name else feat
    return text + (f" ({', '.join(aliases)})" if aliases else "")
