"""Recaps: what a feature, tasks file, plan or source holds, without reading it whole.

Every authored file carries a `recap` block in its front matter, written by the kit (never by
hand): the counts and names an agent needs to decide whether to open the file at all.

    feature     summary (the Goal line), criteria, rules, non-functional, edge cases, questions,
              depends_on
    tasks     tasks, progress counts (done 2 · planned 1), layers
    plan      the tasks it covers, files named, Verify and Contract present, verified
    snapshot  summary, headings (the outline), words — written when a source is imported

`body` in each recap is the short hash of the body it describes: a recap whose `body` no longer
matches is stale and is rebuilt on read, so a recap is never trusted past an edit. Front matter
is outside every approval hash (`hashing.draft_hash`), so stamping a recap never stales an
accept or a tasks confirm.

The read side (`feature`, `task`, `group`) answers from the files in one call: a skill asks
`recap.py feature FEAT-001` for the state of a feature, or `recap.py task TASK-001-2` for one
task's block and plan section, instead of loading the feature, the tasks and every plan.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from kitlib import frontmatter, fsio, groups, hashing, ids, markdown, paths, plan_doc

KEY = "recap"
HEADINGS_MAX = 12
SUMMARY_MAX = 200
_RULE = re.compile(r"\b(BR-\d{3})\b")
_NFR = re.compile(r"\b(NFR-[A-Z]{2,5}-\d{3})\b")
_QUESTION = re.compile(r"\b(Q-\d{3,})\b")
_HEADING = re.compile(r"^(#{1,2})\s+(.+?)\s*#*\s*$")
_NONE = re.compile(r"^\s*(none|n/a|-)\b", re.I)


def _short(body: str) -> str:
    return hashing.short(hashing.body_hash(body))


def _sentence(text: str) -> str:
    """The first sentence of a block of prose, cut to SUMMARY_MAX."""
    flat = " ".join(line.strip() for line in text.splitlines() if line.strip())
    flat = flat.lstrip("-* ").strip()
    match = re.match(r"(.+?[.!?])(\s|$)", flat)
    out = match.group(1) if match else flat
    return out if len(out) <= SUMMARY_MAX else out[: SUMMARY_MAX - 1].rstrip() + "…"


def _section(secs: dict, name: str) -> str:
    sec = secs.get(name)
    return sec.text if sec is not None else ""


def _items(text: str) -> int:
    if _NONE.match(text.strip() or "none"):
        return 0
    bullets = [line for line in text.splitlines() if line.strip().startswith(("-", "*"))]
    return len(bullets) or (1 if text.strip() else 0)


# ---------------------------------------------------------------------------------------------
# One file


def kind_of(path: Path, fm: dict | None) -> str | None:
    name = path.name
    if name.endswith(".feature.md"):
        return "feature"
    if name.endswith(".tasks.md"):
        return "tasks"
    if name.endswith(".plan.md"):
        return "plan"
    if (fm or {}).get("type") == "snapshot":
        return "snapshot"
    return None


def of_feature(body: str, fm: dict) -> dict[str, Any]:
    secs = markdown.sections(body)
    criteria = markdown.ac_blocks(secs.get("Acceptance criteria"))
    rules = sorted(set(_RULE.findall(_section(secs, "Business rules"))))
    nfrs = sorted(set(_NFR.findall(_section(secs, "Non-functional"))))
    questions = sorted(set(_QUESTION.findall(_section(secs, "Open questions"))))
    out: dict[str, Any] = {
        "summary": _sentence(_section(secs, "Goal")),
        "criteria": len(criteria),
        "rules": len(rules) or _items(_section(secs, "Business rules")),
        "nfrs": len(nfrs),
        "edge_cases": _items(_section(secs, "Edge cases and error behavior")),
        "questions": questions,
        "depends_on": [str(d) for d in fm.get("depends_on") or []],
        "body": _short(body),
    }
    return out


def of_tasks(body: str) -> dict[str, Any]:
    blocks = markdown.task_blocks(body)
    progress: dict[str, int] = {}
    layers: list[str] = []
    for block in blocks.values():
        state = markdown.task_progress(block)
        progress[state] = progress.get(state, 0) + 1
        layer = markdown.task_layer(block.title)
        if layer and layer not in layers:
            layers.append(layer)
    return {
        "tasks": len(blocks),
        "progress": " · ".join(f"{k} {v}" for k, v in sorted(progress.items())),
        "layers": layers,
        "body": _short(body),
    }


def of_plan(path: Path) -> dict[str, Any]:
    plan = plan_doc.parse(path)
    if plan is None:
        return {}
    files = {p for tp in plan.tasks.values() for p, _ in tp.files}
    return {
        "tasks": sorted(plan.tasks),
        "files": len(files),
        "verify": "Verify" in plan.sections,
        "contract": bool(plan.section_text("Contract")),
        "verified": bool(plan.fm.get("verified")),
        "body": _short(plan.body),
    }


def of_snapshot(body: str) -> dict[str, Any]:
    heads, prose = [], []
    for line in body.splitlines():
        match = _HEADING.match(line)
        if match:
            if len(heads) < HEADINGS_MAX:
                heads.append(match.group(2).strip())
        elif line.strip() and not prose and not line.lstrip().startswith(("|", "```", "<")):
            prose.append(line)
    return {
        "summary": _sentence(" ".join(prose)) if prose else "",
        "headings": heads,
        "words": len(re.findall(r"\w+", body)),
        "body": _short(body),
    }


def build(path: Path, text: str | None = None) -> dict[str, Any] | None:
    """The recap of one file from its text; None for a file kind with no recap."""
    text = path.read_text(encoding="utf-8") if text is None else text
    parsed = frontmatter.parse(text)
    kind = kind_of(path, parsed.fm)
    if kind == "feature":
        return of_feature(parsed.body, parsed.fm or {})
    if kind == "tasks":
        return of_tasks(parsed.body)
    if kind == "plan":
        return of_plan(path)
    if kind == "snapshot":
        return of_snapshot(parsed.body)
    return None


def read(path: Path) -> dict[str, Any] | None:
    """The stored recap when it still describes the body, else one built now."""
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    stored = (parsed.fm or {}).get(KEY)
    if isinstance(stored, dict) and stored.get("body") == _short(parsed.body):
        return stored
    return build(path, text)


def stamp(path: Path) -> bool:
    """Write the file's recap into its front matter; True when the file changed."""
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    parsed = frontmatter.parse(text)
    if parsed.fm is None or parsed.error:
        return False
    fresh = build(path, text)
    if fresh is None or parsed.fm.get(KEY) == fresh:
        return False
    fsio.atomic_write(path, frontmatter.update(text, {KEY: fresh}))
    return True


def feature_files(base: Path, feat: str) -> list[Path]:
    files = [
        paths.feature_doc(base, feat),
        paths.tasks_file(base, feat),
        *paths.plans_of(base, feat),
    ]
    return [p for p in dict.fromkeys(files) if p.is_file()]


def stamp_feature(base: Path, feat: str) -> list[Path]:
    return [p for p in feature_files(base, feat) if stamp(p)]


def stamp_all(base: Path) -> list[Path]:
    """Every feature, tasks file and plan in a project (sources are stamped when imported)."""
    changed = []
    for group in groups.names(base):
        for feat in groups.features(base, group):
            changed += stamp_feature(base, feat)
    return changed


# ---------------------------------------------------------------------------------------------
# What a skill asks


def _question_states(base: Path, refs: list[str]) -> dict[str, str]:
    out = {}
    for ref in refs:
        found = ids.find_record(paths.record_dir(base, ref), ref)
        if found is None:
            out[ref] = "missing"
            continue
        fm = frontmatter.parse(found.read_text(encoding="utf-8")).fm or {}
        out[ref] = str(fm.get("status") or "")
    return out


def feature(base: Path, feat: str) -> dict[str, Any]:
    """One feature at a glance: feature, tasks (one line each), plans, open questions."""
    feature_path = paths.feature_doc(base, feat)
    if not feature_path.is_file():
        return {"feature": feat, "feature_document": None, "group": paths.group_of(base, feat)}
    fm = frontmatter.parse(feature_path.read_text(encoding="utf-8")).fm or {}
    feature_doc = read(feature_path) or {}
    out: dict[str, Any] = {
        "feature": feat,
        "title": str(fm.get("title") or ""),
        "status": str(fm.get("status") or ""),
        "group": paths.group_of(base, feat),
        "feature_document": {k: v for k, v in feature_doc.items() if k != "body"},
        "files": [p.relative_to(base).as_posix() for p in feature_files(base, feat)],
    }
    questions = feature_doc.get("questions") or []
    if questions:
        out["questions"] = _question_states(base, questions)
    tasks_path = paths.tasks_file(base, feat)
    if tasks_path.is_file():
        body = frontmatter.parse(tasks_path.read_text(encoding="utf-8")).body
        out["tasks"] = [
            {
                "id": tid,
                "title": block.title,
                "status": markdown.task_progress(block),
                "traces": block.fields.get("Traces to", ""),
            }
            for tid, block in markdown.task_blocks(body).items()
        ]
        out["progress"] = (read(tasks_path) or {}).get("progress", "")
    plans = []
    for path in paths.plans_of(base, feat):
        recap = read(path) or {}
        plans.append({"file": path.relative_to(base).as_posix(), **_without_body(recap)})
    if plans:
        out["plans"] = plans
    return out


def _without_body(recap: dict) -> dict:
    return {k: v for k, v in recap.items() if k != "body"}


def task(base: Path, tid: str) -> dict[str, Any]:
    """One task: its block in the tasks file and its section in the plan, nothing else."""
    feat = "FEAT-" + tid.split("-")[1]
    tasks_path = paths.tasks_file(base, feat)
    if not tasks_path.is_file():
        raise ValueError(f"no tasks file for {feat}")
    parsed = frontmatter.parse(tasks_path.read_text(encoding="utf-8"))
    blocks = markdown.task_blocks(parsed.body, parsed.body_line or 1)
    block = blocks.get(tid)
    if block is None:
        raise ValueError(f"{feat} has no {tid}")
    lines = tasks_path.read_text(encoding="utf-8").splitlines()
    out: dict[str, Any] = {
        "task": tid,
        "feature": feat,
        "title": block.title,
        "status": markdown.task_progress(block),
        "block": "\n".join(lines[block.line - 1 : block.end]).strip(),
        "file": tasks_path.relative_to(base).as_posix(),
    }
    plan = plan_doc.load(base, feat)
    section = plan.tasks.get(tid) if plan else None
    if section is not None:
        out["plan"] = section.text
        out["plan_file"] = plan.path.relative_to(base).as_posix()
        out["files"] = [p for p, _ in section.files]
    return out


def group(base: Path, name: str) -> list[dict[str, Any]]:
    """One line per feature of a group."""
    rows = []
    for feat in groups.features(base, name):
        feature_doc = paths.feature_doc(base, feat)
        fm = (
            frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm
            if feature_doc.is_file()
            else {}
        )
        tasks = read(paths.tasks_file(base, feat)) or {}
        rows.append(
            {
                "feature": feat,
                "title": str((fm or {}).get("title") or "(not written)"),
                "status": str((fm or {}).get("status") or "reserved"),
                "tasks": tasks.get("tasks", 0),
                "progress": tasks.get("progress", ""),
                "plans": len(paths.plans_of(base, feat)),
            }
        )
    return rows


BARE = {"feature", "id", "title", "status", "file"}


def text(data: Any, indent: str = "") -> str:
    """Compact plain text for an agent's context: `key: value`, lists on one line when short."""
    lines: list[str] = []
    if isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                parts = [
                    str(v) if k in BARE else f"{k}: {v}"
                    for k, v in item.items()
                    if v not in ("", [], None)
                ]
                lines.append(f"{indent}- {' · '.join(parts)}")
            else:
                lines.append(f"{indent}- {item}")
        return "\n".join(lines)
    for key, value in data.items():
        if value in (None, "", [], {}):
            continue
        if (
            isinstance(value, dict)
            or isinstance(value, list)
            and value
            and isinstance(value[0], dict)
        ):
            lines.append(f"{indent}{key}:")
            lines.append(text(value, indent + "  "))
        elif isinstance(value, list):
            lines.append(f"{indent}{key}: {', '.join(str(v) for v in value)}")
        elif isinstance(value, str) and "\n" in value:
            lines.append(f"{indent}{key}: |")
            lines += [f"{indent}  {line}" for line in value.splitlines()]
        else:
            lines.append(f"{indent}{key}: {value}")
    return "\n".join(line for line in lines if line.strip())
