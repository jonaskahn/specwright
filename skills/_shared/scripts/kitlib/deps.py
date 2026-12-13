"""What a feature waits for, inside its project or across projects.

A feature names what it needs in its front matter, with the project prefix when the other feature
lives in another project of the program:

    depends_on: [FEAT-002, API:FEAT-003]   complete first: every task of that feature is done,
                                           or done and blocked (settled, kitlib/readiness.py)
    needs_contract: [API:FEAT-003]         its contract first: that feature has a plan that is
                                           ready (or further) with a `## Contract` section, so
                                           this feature can be built against it in parallel

An ID without a prefix is in the feature's own project. Order inside one group (waves) and the
group order still use `depends_on` of the same project only (kitlib/waves.py); this module is
what every gate asks across projects: sw-craft tasks and plans gates, sw-forge eligibility and
the run queue (batch.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from kitlib import frontmatter, ids, markdown, paths, plan_doc, progress, waves, workspace

KINDS = ("depends_on", "needs_contract")
CONTRACT_SECTION = "Contract"
# A plan's contract is fixed once its plan is ready; a draft plan may still change it.
CONTRACT_READY = ("ready", "in-progress", "done")
_EMPTY = ("", "none", "none.", "unknown", "tbd")


@dataclass(frozen=True)
class Dep:
    kind: str  # depends_on | needs_contract
    scope: str
    feat: str

    @property
    def key(self) -> str:
        return f"{self.scope}:{self.feat}"

    def label(self, home: str) -> str:
        """`FEAT-002` inside the same project, `API:FEAT-003` across projects."""
        return self.feat if self.scope == home else self.key


def _feature_fm(root: Path, scope: str, feat: str) -> dict:
    path = paths.feature_doc(workspace.scope_dir(root, scope), feat)
    if not path.is_file():
        return {}
    return frontmatter.parse(path.read_text(encoding="utf-8")).fm or {}


def _refs(value: object) -> list[ids.Ref]:
    items = value if isinstance(value, list) else [value] if value else []
    return [r for item in items for r in ids.find_refs(str(item)) if r.id.startswith("FEAT-")]


def of_feature(root: Path, scope: str, feat: str) -> list[Dep]:
    """Both kinds, qualified, in the order the feature lists them; itself never."""
    fm = _feature_fm(root, scope, feat)
    out: dict[tuple[str, str], Dep] = {}
    for kind in KINDS:
        for ref in _refs(fm.get(kind)):
            dep = Dep(kind, ref.scope or scope, ref.id)
            if dep.key != f"{scope}:{feat}":
                out.setdefault((kind, dep.key), dep)
    return list(out.values())


def local(root: Path, scope: str, feat: str, kinds: tuple[str, ...] = KINDS) -> list[str]:
    """Bare IDs of the features of the same project this one needs (writing order)."""
    return [d.feat for d in of_feature(root, scope, feat) if d.scope == scope and d.kind in kinds]


def tasks_done(root: Path, scope: str, feat: str) -> bool:
    """Every active task of the feature is done (the delivery rule, kitlib/readiness.py)."""
    blocks = progress.task_blocks(workspace.scope_dir(root, scope), feat)
    return bool(blocks) and all(markdown.task_progress(b) == "done" for b in blocks.values())


def contract_text(root: Path, scope: str, feat: str) -> str:
    """The `## Contract` section of the feature's plan, once that plan is ready; else ''."""
    base = workspace.scope_dir(root, scope)
    for plan in plan_doc.load_all(base, feat):
        if str(plan.fm.get("status", "")) not in CONTRACT_READY:
            continue
        text = plan.section_text(CONTRACT_SECTION)
        if text.strip().lower() not in _EMPTY:
            return text
    return ""


def tasks_settled(root: Path, scope: str, feat: str) -> bool:
    """Every active task done or blocked, at least one done: safe to build on
    (kitlib/readiness.py). Not the same as done: the feature cannot be verified yet."""
    from kitlib import readiness

    blocks = progress.task_blocks(workspace.scope_dir(root, scope), feat)
    return readiness.settled([markdown.task_progress(b) for b in blocks.values()])


def blocked_tasks(root: Path, scope: str, feat: str) -> list[str]:
    """Task IDs of the feature whose Status is blocked."""
    blocks = progress.task_blocks(workspace.scope_dir(root, scope), feat)
    return sorted(t for t, b in blocks.items() if markdown.task_progress(b) == "blocked")


def unmet(root: Path, dep: Dep) -> str | None:
    """Why the dependency is not met yet, or None when it is."""
    if dep.scope not in workspace.list_scopes(root):
        return f"{dep.key} is in no project of this workspace"
    if not paths.feature_doc(workspace.scope_dir(root, dep.scope), dep.feat).is_file():
        return f"{dep.key} has no feature"
    if dep.kind == "depends_on":
        settled_ok = tasks_done(root, dep.scope, dep.feat) or tasks_settled(
            root, dep.scope, dep.feat
        )
        return None if settled_ok else "not done yet"
    return None if contract_text(root, dep.scope, dep.feat) else "its contract is not ready yet"


def waits(root: Path, scope: str, feat: str, kinds: tuple[str, ...] = KINDS) -> list[str]:
    """One line per dependency that still holds the feature back, for gates and reports."""
    out = []
    for dep in of_feature(root, scope, feat):
        if dep.kind not in kinds:
            continue
        why = unmet(root, dep)
        name = dep.label(scope)
        if why is None:
            continue
        if why == "not done yet":
            out.append(f"waits for {name} to be done (Depends on)")
        elif why == "its contract is not ready yet":
            out.append(
                f"waits for the contract of {name}: its plan must be ready with a "
                "`## Contract` section (needs_contract)"
            )
        else:
            out.append(f"waits for {name}: {why}")
    return out


def needed_by(root: Path, scope: str, feat: str) -> list[Dep]:
    """Features anywhere in the workspace that name this one, with the kind they use."""
    key = f"{scope}:{feat}"
    out = []
    for other_scope in workspace.list_scopes(root):
        base = workspace.scope_dir(root, other_scope)
        for feature_doc in paths.feature_documents(base):
            other = feature_doc.name.split(".")[0]
            for dep in of_feature(root, other_scope, other):
                if dep.key == key:
                    out.append(Dep(dep.kind, other_scope, other))
    return out


def problems(root: Path, scope: str) -> list[tuple[str, str]]:
    """(feature, finding) for dependencies of a project that cannot hold: an unknown project,
    a feature with no feature, or a cycle through any project. Group order is waves.py's."""
    found: list[tuple[str, str]] = []
    known = set(workspace.list_scopes(root))
    base = workspace.scope_dir(root, scope)
    for feature_doc in paths.feature_documents(base):
        feat = feature_doc.name.split(".")[0]
        for dep in of_feature(root, scope, feat):
            if dep.scope not in known:
                found.append((feat, f"{dep.kind} {dep.key}: no project {dep.scope} here"))
            elif not paths.feature_doc(workspace.scope_dir(root, dep.scope), dep.feat).is_file():
                found.append((feat, f"{dep.kind} {dep.label(scope)}, which has no feature"))
        group = paths.group_of(base, feat)
        if group and waves.feature_docs(base, group).get(feat) == 0:
            continue  # a cycle inside one group: waves.order_problems reports it
        if _in_cycle(root, f"{scope}:{feat}", known):
            found.append((feat, "depends_on or needs_contract forms a cycle"))
    return found


def _in_cycle(root: Path, start: str, known: set[str]) -> bool:
    seen: set[str] = set()
    stack = [start]
    first = True
    while stack:
        key = stack.pop()
        if key == start and not first:
            return True
        first = False
        if key in seen:
            continue
        seen.add(key)
        scope, feat = key.split(":", 1)
        if scope in known:
            stack.extend(d.key for d in of_feature(root, scope, feat))
    return False
