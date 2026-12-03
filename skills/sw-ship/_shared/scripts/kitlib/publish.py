"""Prepare and execute one explicitly confirmed Jira story change."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from kitlib import (
    adf,
    frontmatter,
    hashing,
    ids,
    jira_diff,
    jira_port,
    miniyaml,
    paths,
    tables,
    workspace,
)

CONFIRM = re.compile(r"^PUBLISH ([A-Z]{2,5}:FEAT-\d{3}) ([0-9a-f]{8})$")
PROPERTY = "specwright.identity"


class PublishError(ValueError):
    """A precondition failed; no external write is allowed."""


@dataclass
class Context:
    root: Path
    base: Path
    scope: str
    scope_id: str
    draft: Path
    card: Path
    registry: Path
    rtm: Path
    log: Path
    manifest: dict
    jira_key: str | None = None


def context(root: Path, feat: str, scope: str | None = None) -> Context:
    base_root = workspace.find_root(root) or root
    selected = workspace.resolve(base_root, scope, None, root, write=True)
    base = workspace.scope_dir(base_root, selected)
    manifest = miniyaml.loads((base / "project.yaml").read_text(encoding="utf-8"))
    scope_id = f"{selected}:{feat}"
    draft = paths.story(base, feat)
    return Context(
        base_root,
        base,
        selected,
        scope_id,
        draft,
        paths.card(base, feat),
        base / ".metadata/id-registry.md",
        base / ".metadata/generated/rtm.md",
        base / ".metadata/write-log.md",
        manifest,
    )


def preconditions(ctx: Context, lint_report: str = "") -> list[str]:
    """What must hold before a remote write. A plan is not one: the level is the user's choice."""
    from kitlib import lifecycle

    errors = []
    draft = ctx.draft.read_text(encoding="utf-8")
    if lifecycle.approval_state(ctx.base, ctx.scope_id.split(":")[-1], draft) != "fresh":
        errors.append("active approval is absent, stale or invalidated")
    fm, _ = frontmatter.split(draft)
    if fm.get("status") != "ready-to-publish":
        errors.append("draft is not accepted (ready-to-publish)")
    report = ctx.base / ".metadata/generated/lint-report.md"
    if lint_report:
        if "0 blocking error(s)" not in lint_report:
            errors.append("publish lint gate is not clean")
    elif not report.is_file() or "0 blocking error(s)" not in report.read_text():
        errors.append("publish lint report is absent or not clean")
    if ctx.manifest.get("publish", {}).get("transitions") is True:
        errors.append("workflow transitions must stay off")
    return errors


def names(ctx: Context, draft: str) -> tuple[str, list[str]]:
    """The feature's name and aliases, so a report shows more than a bare ID."""
    fm = frontmatter.parse(draft).fm or {}
    aliases = [str(a) for a in fm.get("aliases") or []]
    row = tables.parse(ctx.registry.read_text(encoding="utf-8")).table
    if row is not None and "Aliases" in row.header:
        aliases += [a for a in row.value(ctx.scope_id, "Aliases").split("|") if a]
    return str(fm.get("title") or fm.get("jira_summary") or ""), list(dict.fromkeys(aliases))


def registry_key(ctx: Context) -> str | None:
    table = tables.parse(ctx.registry.read_text(encoding="utf-8")).table
    value = table.get(ctx.scope_id, "Tracker key") if table else None
    return None if value in (None, tables.EMPTY) else value


def identity(ctx: Context, port: jira_port.Port, project: str, feat: str) -> str:
    """Registry wins; labels and properties only identify candidates to verify."""
    known = registry_key(ctx)
    if known:
        return known
    candidates = port.search_by_label(project, f"feat:{feat}")
    if len(candidates) > 1:
        raise PublishError(f"duplicate identity candidates: {[c.get('key') for c in candidates]}")
    if not candidates:
        return "NEW"
    key = str(candidates[0].get("key"))
    value = port.get_property(key, PROPERTY)
    if isinstance(value, dict) and value.get("id") not in (None, ctx.scope_id):
        raise PublishError("entity property identifies another feature")
    return key


def payload(ctx: Context, fields: dict) -> dict:
    """Convert only owned fields; foreign labels and workflow data stay untouched."""
    draft = ctx.draft.read_text(encoding="utf-8")
    fm, body = frontmatter.split(draft)
    owned = dict(fields)
    owned["description"] = adf.md_to_adf(body)
    owned["summary"] = str(fm.get("title") or fm.get("jira_summary") or "")
    labels = set(owned.get("labels") or [])
    labels |= {"specwright", f"feat:{fm['id']}", f"proj:{ctx.scope}"}
    owned["labels"] = sorted(labels)
    return owned


def operations(
    ctx: Context, action: str, fields: dict, key: str, updated: str
) -> list[jira_port.Operation]:
    """Include dependent property writes in the same hash-bound plan."""
    if action == "no-op":
        return []
    result = []
    if action == "create":
        result.append(
            jira_port.Operation(
                "create", {"fields": fields}, idempotency_note="ambiguous create is never retried"
            )
        )
        result.append(
            jira_port.Operation(
                "set_property",
                {
                    "key": "$created",
                    "property_key": PROPERTY,
                    "value": {
                        "id": ctx.scope_id,
                        "draft": hashing.draft_hash(ctx.draft.read_text()),
                    },
                },
                idempotency_note="runs only after the create result supplies its key",
            )
        )
    else:
        result.append(
            jira_port.Operation(
                "edit",
                {"key": key, "fields": fields},
                expect_updated=updated,
                idempotency_note="rechecks updated before edit",
            )
        )
    return result


def substitute(operation: jira_port.Operation, created_key: str) -> jira_port.Operation:
    """Resolve the one advertised dependent path; never mutate the confirmed plan."""
    data = json.loads(json.dumps(operation.payload))
    if data.get("key") == "$created":
        data["key"] = created_key
    return jira_port.Operation(
        operation.kind, data, operation.expect_updated, operation.idempotency_note
    )


def confirmed(token: str, result: dict) -> bool:
    match = CONFIRM.match(token.strip())
    return bool(
        match and match.group(1) == result["scope_id"] and match.group(2) == result["short_hash"]
    )


def execute(
    ctx: Context, port: jira_port.Port, plan: jira_port.Plan, run: str
) -> jira_port.Outcome:
    """Bind every dependent operation to the original confirmed plan hash."""
    errors = preconditions(ctx)
    if errors:
        raise PublishError("; ".join(errors))
    original = [asdict(operation) for operation in plan.operations]
    completed, results, created_key = 0, [], None
    for operation in plan.operations:
        if asdict(operation) not in original:
            raise PublishError("operation is not part of the confirmed plan")
        if created_key:
            operation = substitute(operation, created_key)
        outcome = jira_port.apply_plan(
            port,
            jira_port.Plan([operation]),
            ctx.log,
            run,
            ctx.scope_id,
            plan_hash=plan.short_hash,
        )
        if not outcome.ok:
            return outcome
        completed += outcome.completed
        results.extend(outcome.results)
        if operation.kind == "create" and outcome.results:
            created_key = str(outcome.results[0].get("key"))
    return jira_port.Outcome("ok", completed, results)


def record(ctx: Context, key: str, draft: str) -> None:
    """Update local indexes only after all external operations succeeded."""
    doc = tables.parse(ctx.registry.read_text(encoding="utf-8"))
    doc.table.upsert(
        ctx.scope_id,
        {
            "Kind": "story",
            "Tracker key": key,
            "Label": f"feat:{ctx.draft.stem}",
            "Entity property": PROPERTY,
            "Last published draft hash": hashing.draft_hash(draft),
            "State": "published",
        },
    )
    ctx.registry.write_text(doc.render(), encoding="utf-8")
    matrix = tables.parse(ctx.rtm.read_text(encoding="utf-8"))
    matrix.table.upsert(ctx.scope_id, {"Tracker [sw-ship]": key})
    ctx.rtm.write_text(matrix.render(), encoding="utf-8")
    card = ctx.card.read_text(encoding="utf-8")
    ctx.card.write_text(
        frontmatter.update(
            card,
            {
                "status": "published",
                "home": "tracker",
                "links": [f"https://example.atlassian.net/browse/{key}"],
            },
        ),
        encoding="utf-8",
    )


LEVELS = ("epic", "story", "task")
DEFAULT_PRIORITY = {"must": "High", "should": "Medium", "could": "Low"}


def _priority(base: Path, key: str, manifest: dict) -> str | None:
    """Jira priority derived from the story. It is not stored on the story."""
    story = paths.story(base, key.split(":")[-1])
    if not story.is_file():
        return None
    fm = frontmatter.parse(story.read_text(encoding="utf-8")).fm or {}
    raw = str(fm.get("priority") or "").lower()
    table = (manifest.get("publish") or {}).get("priority_map") or DEFAULT_PRIORITY
    value = table.get(raw)
    return str(value) if value else None


# Default Jira issue types per level; a manifest `publish.issue_types` may override them.
ISSUE_TYPES = {"epic": "Epic", "story": "Story", "task": "Sub-task"}


def issue_types(manifest: dict) -> dict[str, str]:
    given = (manifest.get("publish") or {}).get("issue_types") or {}
    return {level: str(given.get(level) or name) for level, name in ISSUE_TYPES.items()}


def _registry_table(base: Path):
    path = base / ".metadata/id-registry.md"
    return tables.parse(path.read_text(encoding="utf-8")).table if path.is_file() else None


def _registry_cell(base: Path, key: str, column: str) -> str | None:
    table = _registry_table(base)
    value = table.get(key, column) if table and column in table.header else None
    return None if value in (None, tables.EMPTY) else value


def epic_of(store, key: str) -> str | None:
    """The qualified epic a feature belongs to, read from the graph's edges.

    A declared `epic:` wins over a parent that only the tracker or an import names. A feature
    with no epic (the normal case in the compact layout) answers None.
    """
    if store.node(key) is None:
        return None
    found: dict[str, str] = {}
    for edge in store.edges_for({key}, "out"):
        if edge.rel in ("member_of", "external_parent") and ":EPIC-" in edge.dst:
            found.setdefault(edge.rel, edge.dst)
    return found.get("member_of") or found.get("external_parent")


def dependencies(base: Path, row: dict) -> list[str]:
    """Qualified IDs this item must wait for: front matter `depends_on` of an epic or story,
    the `Depends on:` line of a task."""
    from kitlib import progress

    scope, _, ident = row["id"].partition(":")
    if row["level"] == "task":
        feat = "FEAT-" + ident.split("-")[1]
        block = progress.task_blocks(base, feat).get(ident)
        refs = ids.find_refs(block.field_line("Depends on")) if block else []
        return sorted({f"{r.scope or scope}:{r.id}" for r in refs if r.id.startswith("TASK-")})
    root = workspace.find_root(base) or base
    path = (
        progress.epic_file(root, scope, ident)
        if row["level"] == "epic"
        else paths.story(base, ident)
    )
    if path is None or not path.is_file():
        return []
    fm = frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}
    raw = fm.get("depends_on") or []
    out = set()
    for item in raw if isinstance(raw, list) else [raw]:
        dep_scope, _, dep = str(item).rpartition(":")
        if dep:
            out.add(f"{dep_scope or scope}:{dep}")
    return sorted(out)


def content(base: Path, row: dict) -> tuple[str, str]:
    """Title and Markdown body a GitHub or GitLab issue gets for one plan row. The body ends
    with the hidden identity marker; Jira bodies are converted by the Jira tool instead."""
    from kitlib import markdown, progress
    from kitlib import tracker as tracker_lib

    scope, _, ident = row["id"].partition(":")
    root = workspace.find_root(base) or base
    if row["level"] == "task":
        feat = "FEAT-" + ident.split("-")[1]
        tasks_file = paths.tasks_file(base, feat)
        body = frontmatter.parse(tasks_file.read_text(encoding="utf-8")).body
        block = markdown.task_blocks(body)[ident]
        lines = body.splitlines()[block.line : block.end] if hasattr(block, "end") else []
        text = "\n".join(lines).strip() or "\n".join(
            f"{name}: {value}" for name, value in block.fields.items()
        )
        title = f"{ident} {block.title}".strip()
    else:
        path = (
            progress.epic_file(root, scope, ident)
            if row["level"] == "epic"
            else paths.story(base, ident)
        )
        if path is None or not path.is_file():
            raise PublishError(f"{row['id']}: no file to publish")
        parsed = frontmatter.parse(path.read_text(encoding="utf-8"))
        title = str((parsed.fm or {}).get("title") or ident)
        text = parsed.body.strip()
    waits = ""
    if row.get("blocked_by"):
        # Plain text too, so every tier shows it: GitLab Free has no blocking link.
        waits = "\n\nBlocked by: " + ", ".join(row["blocked_by"]) + " (must be done first)"
    return title[:250], f"{text}{waits}\n\n{tracker_lib.marker(row['id'])}\n"


def levels_plan(base: Path, key: str, level: str, manifest: dict) -> dict:
    """One dry-run row per requested level; nothing is written and nothing is assumed."""
    from kitlib import tracker as tracker_lib

    if level not in LEVELS:
        raise PublishError(f"unknown level: {level}; choose {', '.join(LEVELS)}")
    found = tracker_lib.of(manifest)
    if not found.configured:
        raise PublishError(
            f"no {found.kind} target set; run workspace.py tracker set --kind ... first"
        )
    overrides = (manifest.get("publish") or {}).get("issue_types") or {}
    types = {lv: tracker_lib.item_type(found, lv, overrides) for lv in LEVELS}
    column = tracker_lib.KEY_COLUMN
    rows: list[dict] = []
    from kitlib import graph_query

    store = graph_query.Store(workspace.find_root(base) or base, key.split(":")[0])
    epic = epic_of(store, key)
    if level == "epic":
        if not epic:
            hint = (
                " (compact layout: a feature stands alone; publish the story level)"
                if paths.work_layout(base) == paths.COMPACT
                else ""
            )
            raise PublishError(f"{key} has no epic to publish{hint}")
        rows.append(
            {
                "level": "epic",
                "id": epic,
                "type": types["epic"],
                "action": "update" if _registry_cell(base, epic, column) else "create",
                "key": _registry_cell(base, epic, column),
                "parent": None,
            }
        )
    elif level == "story":
        row = {
            "level": "story",
            "id": key,
            "type": types["story"],
            "action": "update" if _registry_cell(base, key, column) else "create",
            "key": _registry_cell(base, key, column),
            "parent": _registry_cell(base, epic, column) if epic else None,
        }
        priority = _priority(base, key, manifest) if found.kind == "jira" else None
        if priority:
            row["priority"] = priority
        rows.append(row)
    else:
        tasks_file = paths.tasks_file(base, key.split(":")[-1])
        if not tasks_file.is_file():
            raise PublishError(f"{key} has no tasks file to publish")
        from kitlib import markdown

        blocks = markdown.task_blocks(
            frontmatter.parse(tasks_file.read_text(encoding="utf-8")).body
        )
        story_key = _registry_cell(base, key, column)
        for tid in sorted(blocks):
            task_key = f"{key.split(':')[0]}:{tid}"
            rows.append(
                {
                    "level": "task",
                    "id": task_key,
                    "type": types["task"],
                    "action": "update" if _registry_cell(base, task_key, column) else "create",
                    "key": _registry_cell(base, task_key, column),
                    "parent": story_key,
                    "status": markdown.task_progress(blocks[tid]),
                }
            )
    # Depends on means "complete first": each row names the published keys it waits on, so the
    # tracker shows a blocking link, never a plain relation.
    for row in rows:
        waits = dependencies(base, row)
        row["blocked_by"] = [k for k in (_registry_cell(base, d, column) for d in waits) if k]
        unpublished = [d for d in waits if not _registry_cell(base, d, column)]
        if unpublished:
            row["blocked_by_unpublished"] = unpublished
    if found.kind != "jira":
        for row in rows:
            if row["level"] == "task" and not row["parent"]:
                raise PublishError(f"{row['id']}: publish the story first (its key is the parent)")
            title, body = content(base, row)
            row.update(
                title=title,
                labels=tracker_lib.labels(found, row["id"], row["level"]),
                body_hash=hashing.short(hashing.text_hash(body), 12),
            )
    # A published item keeps its place: only a create is filed under a parent. An update
    # changes title, body, labels and blocking links, whatever the layout says today.
    for row in rows:
        if row["action"] == "update":
            row["parent"] = None
            row["keeps"] = "parent and place as published"
    return {
        "scope_id": key,
        "level": level,
        "layout": paths.work_layout(base),
        "tracker": found.kind,
        "place": found.place,
        "rows": rows,
    }


def level_options(base: Path, key: str, manifest: dict) -> dict:
    """What can be published for one feature now, per level, in this project's work layout.

    The scope question is built from this, so it never offers an epic a compact feature does
    not have, or tasks before their story has a tracker key. Published items are listed with
    their keys: a layout switch never moves, renames or removes them.
    """
    from kitlib import graph_query, markdown
    from kitlib import tracker as tracker_lib

    found = tracker_lib.of(manifest)
    column = tracker_lib.KEY_COLUMN
    store = graph_query.Store(workspace.find_root(base) or base, key.split(":")[0])
    epic = epic_of(store, key)
    feat = key.split(":")[-1]
    tasks_file = paths.tasks_file(base, feat)
    tasks = (
        sorted(markdown.task_blocks(frontmatter.parse(tasks_file.read_text(encoding="utf-8")).body))
        if tasks_file.is_file()
        else []
    )
    scope = key.split(":")[0]
    story_key = _registry_cell(base, key, column)
    task_keys = {t: _registry_cell(base, f"{scope}:{t}", column) for t in tasks}
    levels = []
    if epic:
        epic_key = _registry_cell(base, epic, column)
        levels.append(
            {
                "level": "epic",
                "item": epic,
                "action": "update" if epic_key else "create",
                "key": epic_key,
                "available": True,
            }
        )
    levels.append(
        {
            "level": "story",
            "item": key,
            "action": "update" if story_key else "create",
            "key": story_key,
            "available": True,
            "parent": None if story_key else (_registry_cell(base, epic, column) if epic else None),
        }
    )
    if tasks:
        published = sum(1 for k in task_keys.values() if k)
        levels.append(
            {
                "level": "task",
                "items": len(tasks),
                "published": published,
                "available": bool(story_key),
                "why_not": None if story_key else "publish the story first: its key is the parent",
            }
        )
    notes = []
    if not epic:
        notes.append("no epic: the story is filed at the top level of the tracker")
    elif epic and story_key and not _registry_cell(base, epic, column):
        notes.append(
            f"{key} is already published; publishing {epic} later creates the epic and "
            "leaves the story where it is"
        )
    return {
        "scope_id": key,
        "layout": paths.work_layout(base),
        "tracker": found.kind,
        "place": found.place,
        "configured": found.configured,
        "levels": levels,
        "default": "story",
        "notes": notes,
    }


def confirmed_levels(ctx: Context, level: str) -> dict:
    """The per-level plan with the hash a confirmation binds: the table, the bodies' hashes
    and the story's draft hash. Recomputed from the files at every step, never stored."""
    manifest = miniyaml.loads((ctx.base / "project.yaml").read_text(encoding="utf-8"))
    levels = levels_plan(ctx.base, ctx.scope_id, level, manifest)
    levels["draft_hash"] = hashing.draft_hash(ctx.draft.read_text(encoding="utf-8"))
    levels["short_hash"] = hashing.short(hashing.text_hash(json.dumps(levels, sort_keys=True)), 8)
    return levels


def record_levels(base: Path, plan: dict, keys: dict[str, str], draft_hash: str) -> list[str]:
    """Write the local index for every published level; the remote is already done."""
    from kitlib import rtm

    written = []
    for row in plan["rows"]:
        key = keys.get(row["id"])
        if not key:
            continue
        rtm.registry_upsert(
            base / ".metadata/id-registry.md",
            row["id"],
            {
                # Kind belongs to sw-craft; sw-ship writes only its own columns.
                "Tracker key": key,
                "Last published draft hash": draft_hash,
                "State": "published",
            },
            "sw-ship",
        )
        written.append(f"{row['id']} → {key}")
    matrix = rtm.read_table(base / ".metadata/generated/rtm.md", rtm.rtm_header())
    matrix.table.upsert(plan["scope_id"], {"Tracker [sw-ship]": keys.get(plan["scope_id"], "")})
    from kitlib import fsio

    fsio.atomic_write(base / ".metadata/generated/rtm.md", matrix.render())
    return written


def render_levels(plan: dict) -> str:
    """The per-level dry-run table shown before any confirmation."""
    where = f"{plan.get('tracker', 'jira')} {plan.get('place', '')}".strip()
    lines = [f"{plan['scope_id']} → publish {plan['level']} to {where}", ""]
    for row in plan["rows"]:
        parent = f" of {row['parent']}" if row.get("parent") else ""
        target = f" {row['key']}" if row.get("key") else ""
        kept = "; keeps its place" if row.get("keeps") else ""
        lines.append(f"{row['id']} → {row['action']}{target} ({row['type']}{parent}{kept})")
        if row.get("blocked_by"):
            lines.append(f"    blocked by: {', '.join(row['blocked_by'])}")
        if row.get("blocked_by_unpublished"):
            lines.append(
                f"    waits on unpublished {', '.join(row['blocked_by_unpublished'])}: "
                "publish them first, or the link is added on a later update"
            )
        if row.get("labels"):
            lines.append(f"    labels: {', '.join(row['labels'])} · body {row['body_hash']}")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "verify"])
    parser.add_argument("--root", default=".")
    parser.add_argument("--feat", required=True)
    parser.add_argument("--scope")
    parser.add_argument("--confirm")
    args = parser.parse_args(argv)
    try:
        ctx = context(Path(args.root).resolve(), args.feat, args.scope)
        errors = preconditions(ctx)
        if errors:
            raise PublishError("; ".join(errors))
        draft = ctx.draft.read_text(encoding="utf-8")
        if args.command == "verify":
            result = jira_diff.plan("", "", draft, scope_id=ctx.scope_id)
            print(
                json.dumps(
                    {
                        "confirm": confirmed(args.confirm or "", result),
                        "short_hash": result["short_hash"],
                    }
                )
            )
            return 0
        print(json.dumps({"scope_id": ctx.scope_id, "draft_hash": hashing.draft_hash(draft)}))
        return 0
    except (PublishError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
