"""Where every work item lives inside one project folder.

One folder per item, grouped by kind, so an agent opens the folder of the item it works on and
nothing else. The project's work layout (`layout:` in project.yaml, `schema.LAYOUTS`) decides
where a feature's tasks and prompts live:

    layered (epic → story → tasks → plan)
        epics/EPIC-001/EPIC-001--slug.md
        features/FEAT-001/FEAT-001.story.md   .card.md   .feature   review/   foundation/
        tasks/FEAT-001/FEAT-001.tasks.md      prompts/
        plans/FEAT-001/FEAT-001.plan.md

    compact (feature → plan)
        features/FEAT-001/FEAT-001.story.md   FEAT-001.tasks.md   .card.md   review/   ...
        plans/FEAT-001/FEAT-001.plan.md       prompts/

A file is always found where it lies: when the layout's home holds no tasks file (or prompts
folder) and the other layout's home does, that one is returned. A half-finished or conflicting
layout switch therefore never hides work; `kitlib/layout.py` reports it instead.

Every other module asks this one; no other module spells these folder names.
"""

from __future__ import annotations

import re
from pathlib import Path

from kitlib import miniyaml, schema

EPICS = "epics"
FEATURES = "features"
TASKS = "tasks"
PLANS = "plans"
ITEM_FOLDERS = (EPICS, FEATURES, TASKS, PLANS)
PROMPTS = "prompts"
REVIEW = "review"
FOUNDATION = "foundation"

# Imported evidence and analysis live beside the item folders, without a number prefix.
SOURCES = "sources"
ANALYSIS = "analysis"

# `.metadata/` holds three kinds of file, and git tracks only the first:
#   truth      flat in `.metadata/`; nothing can rebuild it, so it is committed.
#   generated  `.metadata/generated/`; rebuilt from the spec by `graph.py build`. Git-ignored.
#   run        `.metadata/run/`; scratch and crash-recovery state of a running command. Git-ignored.
META = ".metadata"
GENERATED = f"{META}/generated"
RUN = f"{META}/run"

# Truth.
READ_FIRST = f"{META}/READ-FIRST.md"
ID_REGISTRY = f"{META}/id-registry.md"
ASSET_REGISTRY = f"{META}/asset-registry.md"
WRITE_LOG = f"{META}/write-log.md"
SCAN_DECISIONS = f"{META}/scan-decisions.tsv"
PROVENANCE = f"{META}/provenance"

# Generated.
GRAPH = f"{GENERATED}/graph"
DATA = f"{GENERATED}/data"
MASTER_INDEX = f"{GENERATED}/INDEX.md"
INDEX_TSV = f"{GENERATED}/index.tsv"
READY_TSV = f"{GENERATED}/ready.tsv"
CROSSWALK_TSV = f"{GENERATED}/CROSSWALK.tsv"
RTM = f"{GENERATED}/rtm.md"
STATUS = f"{GENERATED}/status.md"
LINT_REPORT = f"{GENERATED}/lint-report.md"
DRIFT_REPORT = f"{GENERATED}/drift-report.md"
INVENTORY = f"{GENERATED}/inventory.json"

# Run.
WORK = f"{RUN}/work"
HISTORY = f"{RUN}/history"
LIFECYCLE_LOCK = f"{RUN}/lifecycle.lock"
LIFECYCLE_PENDING = f"{RUN}/lifecycle-pending.json"
PUBLISH_PLAN = f"{RUN}/publish-plan.md"

# One generated `index.md` per spec folder: who owns the folder and the state of every item in
# it, so an agent checks one short file instead of opening the folder. A view is never an input:
# every scanner skips it with `is_view`, or the graph would read its own output.
VIEW_NAME = "index.md"
VIEW_FOLDERS = (
    "epics",
    "features",
    "tasks",
    "plans",
    "records",
    "sources",
    "analysis",
    "diagrams",
    "assets",
)

# The folders earlier versions used for the same items; read only by the migration.
LEGACY_DRAFTS = "02-drafts"
LEGACY_PLAN = "03-plan"
LEGACY_INBOX = "00-inbox"
LEGACY_ANALYSIS = "01-analysis"
LEGACY_EPICS = "01-analysis/epics"


# Hand-off and review files a script writes again on demand, so git does not track them: the
# session prompts (in either layout's home) and the review pack and reviewer brief. The debate
# record beside them is a record and stays tracked.
REGENERATED = (
    f"{TASKS}/*/{PROMPTS}",
    f"{PLANS}/*/{PROMPTS}",
)
REGENERATED_FILES = (
    f"{FEATURES}/*/{REVIEW}/*.pack.md",
    f"{FEATURES}/*/{REVIEW}/*.brief.md",
)


def epics_dir(base: Path) -> Path:
    return base / EPICS


def epic_dir(base: Path, epic: str) -> Path:
    return base / EPICS / epic


def features_dir(base: Path) -> Path:
    return base / FEATURES


def feature_dir(base: Path, feat: str) -> Path:
    return base / FEATURES / feat


def story(base: Path, feat: str) -> Path:
    return feature_dir(base, feat) / f"{feat}.story.md"


def card(base: Path, feat: str) -> Path:
    return feature_dir(base, feat) / f"{feat}.card.md"


def feature_file(base: Path, feat: str) -> Path:
    return feature_dir(base, feat) / f"{feat}.feature"


def review_dir(base: Path, feat: str) -> Path:
    return feature_dir(base, feat) / REVIEW


def foundation_dir(base: Path, feat: str) -> Path:
    return feature_dir(base, feat) / FOUNDATION


# ---- work layout ---------------------------------------------------------------------------

MANIFEST = "project.yaml"
LAYERED, COMPACT = schema.LAYOUTS
_layouts: dict[str, tuple[tuple[int, int, int], str]] = {}


def work_layout(base: Path) -> str:
    """The work layout of the project whose folder is base.

    An absent key, an unknown value or an unreadable manifest reads as `layered`, the layout
    every project had before the key existed.
    """
    manifest = base / MANIFEST
    try:
        stat = manifest.stat()
    except OSError:
        return schema.DEFAULT_LAYOUT
    stamp = (stat.st_ino, stat.st_mtime_ns, stat.st_size)
    hit = _layouts.get(str(manifest))
    if hit and hit[0] == stamp:
        return hit[1]
    try:
        value = miniyaml.loads(manifest.read_text(encoding="utf-8")).get("layout")
    except (OSError, UnicodeError, miniyaml.YamlError, AttributeError):
        value = None
    found = str(value) if value in schema.LAYOUTS else schema.DEFAULT_LAYOUT
    _layouts[str(manifest)] = (stamp, found)
    return found


def forget_work_layout(base: Path | None = None) -> None:
    """Drop the remembered layout after the manifest was rewritten in this process."""
    if base is None:
        _layouts.clear()
    else:
        _layouts.pop(str(base / MANIFEST), None)


def tasks_home(base: Path, feat: str, layout: str) -> Path:
    """The folder a layout keeps a feature's tasks file in."""
    return (base / FEATURES / feat) if layout == COMPACT else (base / TASKS / feat)


def prompts_home(base: Path, feat: str, layout: str) -> Path:
    """The folder a layout keeps a feature's session prompts in."""
    owner = PLANS if layout == COMPACT else TASKS
    return base / owner / feat / PROMPTS


# How each layout spells the two paths that differ. `respell` rewrites text from one spelling to
# the other; a hash reads both as the layered one (kitlib/hashing.py), so a layout switch moves
# files and rewrites links without making an approval, a confirmation or a plan link stale.
_FEAT_ID = r"FEAT-\d{3,}"
_SPELLINGS = {
    LAYERED: (
        re.compile(rf"(?<![\w-]){FEATURES}/({_FEAT_ID})/({_FEAT_ID}\.tasks\.md)"),
        rf"{TASKS}/\1/\2",
        re.compile(rf"(?<![\w-]){PLANS}/({_FEAT_ID})/{PROMPTS}(?![\w-])"),
        rf"{TASKS}/\1/{PROMPTS}",
    ),
    COMPACT: (
        re.compile(rf"(?<![\w-]){TASKS}/({_FEAT_ID})/({_FEAT_ID}\.tasks\.md)"),
        rf"{FEATURES}/\1/\2",
        re.compile(rf"(?<![\w-]){TASKS}/({_FEAT_ID})/{PROMPTS}(?![\w-])"),
        rf"{PLANS}/\1/{PROMPTS}",
    ),
}


def respell(
    text: str,
    layout: str,
    tasks_of: set[str] | None = None,
    prompts_of: set[str] | None = None,
) -> str:
    """Text with every tasks-file and prompts path written the way `layout` keeps them.

    `tasks_of` and `prompts_of` limit the rewrite to those features (a layout switch passes the
    features whose files really moved); None means every feature.
    """
    tasks, tasks_to, prompts, prompts_to = _SPELLINGS[layout]

    def only(wanted: set[str] | None, template: str):
        def swap(match: re.Match[str]) -> str:
            if wanted is not None and match.group(1) not in wanted:
                return match.group(0)
            return match.expand(template)

        return swap

    text = tasks.sub(only(tasks_of, tasks_to), text)
    return prompts.sub(only(prompts_of, prompts_to), text)


def _homes(base: Path) -> tuple[str, str]:
    """This project's layout first, the other one second."""
    own = work_layout(base)
    return own, (LAYERED if own == COMPACT else COMPACT)


def tasks_dir(base: Path, feat: str) -> Path:
    """The folder of a feature's tasks file: the layout's home, or where the file already lies."""
    own, other = _homes(base)
    home = tasks_home(base, feat, own)
    if not (home / f"{feat}.tasks.md").is_file():
        stray = tasks_home(base, feat, other)
        if (stray / f"{feat}.tasks.md").is_file():
            return stray
    return home


def tasks_file(base: Path, feat: str) -> Path:
    return tasks_dir(base, feat) / f"{feat}.tasks.md"


def prompts_dir(base: Path, feat: str) -> Path:
    """The folder of a feature's prompts: the layout's home, or where prompts already lie."""
    own, other = _homes(base)
    home = prompts_home(base, feat, own)
    if not home.is_dir():
        stray = prompts_home(base, feat, other)
        if stray.is_dir():
            return stray
    return home


def plan_dir(base: Path, feat: str) -> Path:
    return base / PLANS / feat


def plan_file(base: Path, feat: str) -> Path:
    return plan_dir(base, feat) / f"{feat}.plan.md"


def stories(base: Path) -> list[Path]:
    """Every story file, in feature order."""
    return sorted(base.glob(f"{FEATURES}/FEAT-*/FEAT-*.story.md"))


def story_ids(base: Path) -> list[str]:
    return [p.name.split(".")[0] for p in stories(base)]


def cards(base: Path) -> list[Path]:
    return sorted(base.glob(f"{FEATURES}/FEAT-*/FEAT-*.card.md"))


def feature_files(base: Path) -> list[Path]:
    return sorted(base.glob(f"{FEATURES}/FEAT-*/FEAT-*.feature"))


def tasks_files(base: Path) -> list[Path]:
    """Every feature's tasks file, in feature order, wherever the layout or a switch left it.

    A feature with a file in both homes counts once: the layout's own home wins.
    """
    own, other = _homes(base)
    found: dict[str, Path] = {}
    for layout in (other, own):
        folder = FEATURES if layout == COMPACT else TASKS
        for path in base.glob(f"{folder}/FEAT-*/FEAT-*.tasks.md"):
            found[path.name.split(".")[0]] = path
    return [found[feat] for feat in sorted(found)]


def tasks_ids(base: Path) -> set[str]:
    return {p.name.split(".")[0] for p in tasks_files(base)}


def plan_files(base: Path) -> list[Path]:
    return sorted(base.glob(f"{PLANS}/FEAT-*/FEAT-*.plan.md"))


def epic_files(base: Path) -> list[Path]:
    return sorted(base.glob(f"{EPICS}/EPIC-*/*.md"))


def item_dirs(base: Path) -> list[Path]:
    """Every folder that holds one work item (an epic, a feature, a task set or a plan)."""
    out: list[Path] = []
    for kind in ITEM_FOLDERS:
        root = base / kind
        if root.is_dir():
            out += sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))
    return out


def meta(base: Path, rel: str) -> Path:
    """A `.metadata` path constant from this module, resolved under one project base."""
    return base / rel


def view(base: Path, folder: str) -> Path:
    return base / folder / VIEW_NAME


def is_view(path: Path, base: Path | None = None) -> bool:
    """True for a generated folder view (`<folder>/index.md`), which no scanner may read."""
    if path.name != VIEW_NAME or path.parent.name not in VIEW_FOLDERS:
        return False
    return base is None or path.parent.parent == base


def story_files(base: Path) -> list[Path]:
    """Every story file of one scope, in feature order."""
    return stories(base)
