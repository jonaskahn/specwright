"""Where everything lives inside one project folder (the scope base).

    INDEX.md  GUIDE.md  project.yaml  stack.yaml
    inputs/     what was given, never edited     sources/  assets/  snapshots/
    analysis/   what was understood              ideas/  baseline/  candidates/
    work/       what is built                    <group>/FEAT-001/
                                                   FEAT-001.feature.md (its tasks inside)  .card.md
                                                   plans/      *.plan.md, prompts/ (derived)
                                                   review/     pack, brief, debate
                                                   diagrams/   this feature's pictures
                                                   changes/    CR-001/: a change to this feature
                                                               once building began (changes.py)
                                                   foundation/ (FEAT-000 only)
    records/    what was decided, and why        questions/  decisions/  changes/
    design/     the project design set (BA)      DESIGN.md, the library, system/ (run files)
    .metadata/  machine truth, generated/, run/

A feature's group is the folder it lies in; `groups:` in project.yaml keeps the work order.
Every folder above carries a generated `INDEX.md` board (kitlib/boards.py).

Every other module asks this one; no other module spells these folder names.
"""

from __future__ import annotations

import re
from pathlib import Path

INPUTS = "inputs"
SOURCES = f"{INPUTS}/sources"
ASSETS = f"{INPUTS}/assets"
SNAPSHOTS = f"{INPUTS}/snapshots"
ANALYSIS = "analysis"
IDEAS = f"{ANALYSIS}/ideas"
BASELINE = f"{ANALYSIS}/baseline"
CANDIDATES = f"{ANALYSIS}/candidates"
WORK = "work"
RECORDS = "records"
QUESTIONS = f"{RECORDS}/questions"
DECISIONS = f"{RECORDS}/decisions"
CHANGES = f"{RECORDS}/changes"
CONCERNS = f"{RECORDS}/concerns"
STAGES = (INPUTS, ANALYSIS, WORK, RECORDS)

PLANS = "plans"
CHANGES_DIR = "changes"
PROMPTS = "prompts"
REVIEW = "review"
DIAGRAMS = "diagrams"
FOUNDATION = "foundation"
FOUNDATION_NOTES = "notes.md"  # why the product's rules are what they are (kitlib/appnotes.py)
# The project design set: DESIGN.md and the library, drawn and confirmed on the BA line
# (design-handoff.md). FEAT-000 only brings it into the repository.
DESIGN_SET = "design"
# The group a feature lands in when none was named, and the group of FEAT-000.
DEFAULT_GROUP = "general"
FOUNDATION_GROUP = "foundation"
GROUP_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
_FEAT = "FEAT-[0-9][0-9][0-9]*"
_CR_DIR = re.compile(r"CR-\d{3}")

# `.metadata/` holds three kinds of file, and git tracks only the first:
#   truth      flat in `.metadata/`; nothing can rebuild it, so it is committed.
#   generated  `.metadata/generated/`; rebuilt from the spec by `graph.py build`. Git-ignored.
#   run        `.metadata/run/`; scratch and crash-recovery state of a running command. Git-ignored.
META = ".metadata"
GENERATED = f"{META}/generated"
RUN = f"{META}/run"
# Every write the person makes from the console, one JSON line each (kitlib/console_act.py).
CONSOLE_LOG = f"{RUN}/console.log"

# Truth.
READ_FIRST = f"{META}/READ-FIRST.md"
ID_REGISTRY = f"{META}/id-registry.md"
ASSET_REGISTRY = f"{META}/asset-registry.md"
WRITE_LOG = f"{META}/write-log.md"
# The trace matrix: rows come from the spec, but sign-off, tracker, drift and test cells are set
# by hand-run commands, so it is truth, not generated.
RTM = f"{META}/rtm.md"
SCAN_DECISIONS = f"{META}/scan-decisions.tsv"
PROVENANCE = f"{META}/provenance"

# Generated.
GRAPH = f"{GENERATED}/graph"
DATA = f"{GENERATED}/data"
MASTER_INDEX = f"{GENERATED}/INDEX.md"
INDEX_TSV = f"{GENERATED}/index.tsv"
READY_TSV = f"{GENERATED}/ready.tsv"
CROSSWALK_TSV = f"{GENERATED}/CROSSWALK.tsv"
STATUS = f"{GENERATED}/status.md"
LINT_REPORT = f"{GENERATED}/lint-report.md"
DRIFT_REPORT = f"{GENERATED}/drift-report.md"
INVENTORY = f"{GENERATED}/inventory.json"

# Run.
SCRATCH = f"{RUN}/work"
HISTORY = f"{RUN}/history"
LIFECYCLE_LOCK = f"{RUN}/lifecycle.lock"
LIFECYCLE_PENDING = f"{RUN}/lifecycle-pending.json"
PUBLISH_PLAN = f"{RUN}/publish-plan.md"

# One generated `INDEX.md` board per spec folder: what the folder holds, its state, the next
# action and one row per child (kitlib/boards.py). A board is never an input: every scanner
# skips it with `is_view`, or the graph would read its own output.
VIEW_NAME = "INDEX.md"
GUIDE_NAME = "GUIDE.md"

# Files a script writes again on demand, so git does not track them: every board, the session
# prompts and the review pack and reviewer brief. The debate record stays tracked.
REGENERATED = (
    f"{WORK}/*/*/{PLANS}/{PROMPTS}",
    f"{WORK}/*/*/{CHANGES_DIR}/*/{PLANS}/{PROMPTS}",
)
REGENERATED_FILES = (
    f"**/{VIEW_NAME}",
    f"{WORK}/*/*/{REVIEW}/*.pack.md",
    f"{WORK}/*/*/{REVIEW}/*.brief.md",
)

MANIFEST = "project.yaml"


def group_slug(name: str) -> str:
    """A group name as its folder name: lower case, words joined by `-`."""
    slug = re.sub(r"[^a-z0-9]+", "-", str(name).strip().lower()).strip("-")[:40].strip("-")
    return slug or DEFAULT_GROUP


def work_dir(base: Path) -> Path:
    return base / WORK


def group_dir(base: Path, group: str) -> Path:
    return base / WORK / group_slug(group)


def groups_on_disk(base: Path) -> list[str]:
    root = base / WORK
    if not root.is_dir():
        return []
    return sorted(p.name for p in root.iterdir() if p.is_dir() and not p.name.startswith("."))


def feature_dir(base: Path, feat: str, group: str | None = None) -> Path:
    """The folder of one feature: where it lies, else under `group` (for a new feature)."""
    found = sorted((base / WORK).glob(f"*/{feat}"))
    if found:
        return found[0]
    return group_dir(base, group or DEFAULT_GROUP) / feat


def group_of(base: Path, feat: str) -> str | None:
    """The group a feature lies in, or None when it has no folder yet."""
    found = sorted((base / WORK).glob(f"*/{feat}"))
    return found[0].parent.name if found else None


def base_of(path: Path) -> Path:
    """The project folder a file under `work/<group>/FEAT-NNN/` belongs to."""
    path = path.resolve()
    for parent in path.parents:
        if parent.name == WORK:
            return parent.parent
    return path.parents[3] if len(path.parents) > 3 else path.parent


def feature_doc(base: Path, feat: str) -> Path:
    return feature_dir(base, feat) / f"{feat}.feature.md"


def card(base: Path, feat: str) -> Path:
    return feature_dir(base, feat) / f"{feat}.card.md"


def feature_file(base: Path, feat: str) -> Path:
    return feature_dir(base, feat) / f"{feat}.feature"


def review_dir(base: Path, feat: str) -> Path:
    return feature_dir(base, feat) / REVIEW


def diagrams_dir(base: Path, feat: str) -> Path:
    return feature_dir(base, feat) / DIAGRAMS


def foundation_dir(base: Path, feat: str) -> Path:
    """Reference files of the foundation feature (Makefile, AGENTS.md, conventions)."""
    return feature_dir(base, feat) / FOUNDATION


def design_set_dir(base: Path) -> Path:
    """The project design set: DESIGN.md and the library beside it, for a named skill and for
    `self` alike."""
    return base / DESIGN_SET


def plan_dir(base: Path, feat: str) -> Path:
    return feature_dir(base, feat) / PLANS


def plan_file(base: Path, feat: str) -> Path:
    """The plan that covers the whole feature. Other plans of the feature: `plans_of`."""
    return plan_dir(base, feat) / f"{feat}.plan.md"


def plans_of(base: Path, feat: str) -> list[Path]:
    """Every plan file of one feature: the whole-feature plan, task plans, task-group plans."""
    return sorted(plan_dir(base, feat).glob("*.plan.md"))


def prompts_dir(base: Path, feat: str) -> Path:
    return plan_dir(base, feat) / PROMPTS


def session_covers(path: Path) -> list[str]:
    """The tasks a SESSION prompt carries, in build order, from its `covers` line."""
    import re

    for line in path.read_text(encoding="utf-8").splitlines()[:6] if path.is_file() else []:
        if "covers " in line:
            return re.findall(r"TASK-\d{3}-\d+", line.split("covers ", 1)[1])
    return []


def session_tasks(base: Path, feat: str) -> dict[str, str]:
    """Task ID → the SESSION prompt that carries it."""
    folder = prompts_dir(base, feat)
    found: dict[str, str] = {}
    for path in sorted(folder.glob("SESSION-*.md")) if folder.is_dir() else []:
        for tid in session_covers(path):
            found.setdefault(tid, path.stem)
    return found


# ---- nested change requests: work/<group>/FEAT-NNN/changes/CR-NNN/ ------------------------------
# A change to a feature whose building began lives inside that feature (kitlib/changes.py): the
# feature, its tasks and plans stay as they were built. Every path below starts from the
# feature, so no caller enumerates groups to find a change request of a known feature.


def changes_dir(base: Path, feat: str) -> Path:
    return feature_dir(base, feat) / CHANGES_DIR


def cr_dir(base: Path, feat: str, cr: str) -> Path:
    return changes_dir(base, feat) / cr


def cr_file(base: Path, feat: str, cr: str) -> Path:
    """The change request itself: front matter, delta criteria, Must not change."""
    return cr_dir(base, feat, cr) / f"{cr}.md"


def cr_tasks_file(base: Path, feat: str, cr: str) -> Path:
    return cr_dir(base, feat, cr) / f"{cr}.tasks.md"


def cr_plan_dir(base: Path, feat: str, cr: str) -> Path:
    return cr_dir(base, feat, cr) / PLANS


def cr_plans_of(base: Path, feat: str, cr: str) -> list[Path]:
    return sorted(cr_plan_dir(base, feat, cr).glob("*.plan.md"))


def crs_of(base: Path, feat: str) -> list[str]:
    """The IDs of the nested change requests of one feature, in order."""
    folder = changes_dir(base, feat)
    if not folder.is_dir():
        return []
    return sorted(p.name for p in folder.iterdir() if p.is_dir() and _CR_DIR.fullmatch(p.name))


def nested_cr_files(base: Path) -> list[Path]:
    """Every nested change request file of the project, in ID order."""
    return sorted(
        base.glob(f"{WORK}/*/{_FEAT}/{CHANGES_DIR}/CR-[0-9][0-9][0-9]/CR-[0-9][0-9][0-9].md"),
        key=lambda p: p.name,
    )


def find_cr(base: Path, cr: str) -> tuple[str, Path] | None:
    """(feature, change request file) of a nested CR by its ID alone; None when it is not nested."""
    cr = str(cr).split(":")[-1]
    for path in nested_cr_files(base):
        if path.name == f"{cr}.md":
            return path.parents[2].name, path
    return None


def _by_feature(found) -> list[Path]:
    return sorted(found, key=lambda p: (p.name.split(".")[0], p.as_posix()))


def feature_docs(base: Path) -> list[Path]:
    """Every feature file, in feature order."""
    return _by_feature(base.glob(f"{WORK}/*/{_FEAT}/FEAT-*.feature.md"))


def feature_documents(base: Path) -> list[Path]:
    return feature_docs(base)


def feature_ids(base: Path) -> list[str]:
    return [p.name.split(".")[0] for p in feature_docs(base)]


def cards(base: Path) -> list[Path]:
    return _by_feature(base.glob(f"{WORK}/*/{_FEAT}/FEAT-*.card.md"))


def feature_files(base: Path) -> list[Path]:
    return _by_feature(base.glob(f"{WORK}/*/{_FEAT}/FEAT-*.feature"))


def plan_files(base: Path) -> list[Path]:
    """Every plan file of every feature."""
    return sorted(base.glob(f"{WORK}/*/{_FEAT}/{PLANS}/*.plan.md"))


def item_dirs(base: Path) -> list[Path]:
    """Every feature folder."""
    return sorted(p for p in (base / WORK).glob(f"*/{_FEAT}") if p.is_dir())


def meta(base: Path, rel: str) -> Path:
    """A `.metadata` path constant from this module, resolved under one project base."""
    return base / rel


def view(base: Path, folder: str = "") -> Path:
    return (base / folder / VIEW_NAME) if folder else (base / VIEW_NAME)


def is_view(path: Path, base: Path | None = None) -> bool:
    """True for a generated board (`INDEX.md`), which no scanner may read."""
    if path.name != VIEW_NAME:
        return False
    if base is None:
        return True
    try:
        rel = path.relative_to(base).parts
    except ValueError:
        return False
    return not rel[0].startswith(".")


# ---- records and diagrams ------------------------------------------------------------------

_RECORD_HOME = {
    "Q": QUESTIONS,
    "DEC": DECISIONS,
    "CR": CHANGES,
    "AMD": CHANGES,
    "TC": CONCERNS,
}


def record_dir(base: Path, ident: str) -> Path:
    """The folder a record lives in, by its ID prefix: questions, decisions, changes or concerns."""
    prefix = str(ident).split(":")[-1].split("-")[0].upper()
    return base / _RECORD_HOME.get(prefix, DECISIONS)


def record_files(base: Path, prefix: str) -> list[Path]:
    """Every record of one kind (`Q`, `DEC`, `CR`, `AMD`, `TC`), in ID order.

    `CR` also lists the nested change requests of features (`changes/CR-NNN/` inside a feature).
    """
    found = sorted(record_dir(base, prefix).glob(f"{prefix}-*.md"))
    if prefix.upper() == "CR":
        found = sorted([*found, *nested_cr_files(base)], key=lambda p: p.name)
    return found


def record_file(base: Path, ident: str) -> Path | None:
    """The file of one record by its ID (`<ID>.md` or `<ID>--<slug>.md`); a nested change
    request of a feature is found too. None when there is none."""
    ident = str(ident).split(":")[-1]
    folder = record_dir(base, ident)
    exact = folder / f"{ident}.md"
    if exact.is_file():
        return exact
    named = sorted(folder.glob(f"{ident}--*.md")) if folder.is_dir() else []
    if named:
        return named[0]
    nested = find_cr(base, ident) if ident.startswith("CR-") else None
    return nested[1] if nested else None


def all_records(base: Path) -> list[Path]:
    root = base / RECORDS
    found = sorted(p for p in root.glob("*/*.md") if p.name != VIEW_NAME) if root.is_dir() else []
    return sorted([*found, *nested_cr_files(base)], key=lambda p: p.name)


SHARED_DIAGRAMS = f"{ANALYSIS}/diagrams"


def diagrams_home(base: Path, name: str) -> Path:
    """Where a diagram file lives: its feature's `diagrams/`, else the shared analysis folder."""
    match = re.match(r"(FEAT-\d{3,})", name)
    if match and group_of(base, match.group(1)):
        return diagrams_dir(base, match.group(1))
    return base / SHARED_DIAGRAMS


def diagram_files(base: Path, pattern: str = "*") -> list[Path]:
    """Every diagram file of the project: shared ones and each feature's."""
    found = list((base / SHARED_DIAGRAMS).glob(pattern))
    found += list(base.glob(f"{WORK}/*/{_FEAT}/{DIAGRAMS}/{pattern}"))
    return sorted(p for p in found if p.is_file() and p.name != VIEW_NAME)
