"""Where the kit's metadata and generated folder views live inside a scope base.

`_meta/` holds three kinds of file, and git tracks only the first:
  truth      flat in `_meta/`; nothing can rebuild it, so it is committed.
  generated  `_meta/generated/`; rebuilt from the spec by `graph.py build`. Git-ignored.
  run        `_meta/run/`; scratch and crash-recovery state of a running command. Git-ignored.
"""

from __future__ import annotations

from pathlib import Path

META = "_meta"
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

# Spec folders.
INBOX = "00-inbox"
ANALYSIS = "01-analysis"
DRAFTS = "02-drafts"
PLAN = "03-plan"

# One generated `index.md` per top-level spec folder: who owns it and the state of every item
# in it, so an agent checks one short file instead of opening the folder. A view is never an
# input: every scanner skips it with `is_view`, or the graph would read its own output.
VIEW_NAME = "index.md"
VIEW_FOLDERS = (INBOX, ANALYSIS, DRAFTS, PLAN, "records", "assets", "diagrams")


def view(base: Path, folder: str) -> Path:
    return base / folder / VIEW_NAME


def is_view(path: Path, base: Path | None = None) -> bool:
    """True for a generated folder view (`<folder>/index.md`), which no scanner may read."""
    if path.name != VIEW_NAME or path.parent.name not in VIEW_FOLDERS:
        return False
    return base is None or path.parent.parent == base


def tasks_file(base: Path, feat: str) -> Path:
    return base / PLAN / f"{feat}.tasks.md"


def plan_file(base: Path, feat: str) -> Path:
    return base / PLAN / f"{feat}.plan.md"


def story(base: Path, feat: str) -> Path:
    return base / DRAFTS / f"{feat}.story.md"


def foundation_dir(base: Path) -> Path:
    return base / DRAFTS / "foundation"


def story_files(base: Path) -> list[Path]:
    """Every story file of one scope, in feature order."""
    return sorted((base / DRAFTS).glob("FEAT-*.story.md"))


def epic_files(base: Path) -> list[Path]:
    return sorted((base / ANALYSIS / "epics").glob("EPIC-*.md"))
