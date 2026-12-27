"""Who the spec is presented for: the one place that says what each audience changes.

`fusion` (the default) presents the work for the owner, the team and the coding agent.
`agents` keeps every human gate (Purpose agreement, split, accept, tasks confirm, decisions),
the whole Discover conversation and every review (critic, lenses, personas), and every hashed
section. It makes only what agents work and track with: no feature card, no status page, no
console, no tracker publishing, no task recap and no plan brief, no illustration warning, a
review record kept out of git, and a named design skill's screen files name the features and
criteria they serve.

Scripts ask `profile(base)`, `profile_of(name)` or `refusal(base, key)`; none reads
`governance.audience` itself (the shared reference audience.md says the same in words). Both
audiences share one contract grammar, so a switch never changes a hash or an accept.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from kitlib import schema, workspace

DEFAULT = schema.DEFAULT_GOVERNANCE["audience"]

# One row per key, one value per audience. A key added for one audience only is a bug
# (workshop/tests/test_audience.py checks every key has both). audience.md's Spec wording row
# has no key: no script reads it (agent-style.md, Terse lines).
PROFILES: dict[str, dict[str, Any]] = {
    "fusion": {
        # Lint: warn when a feature needs a picture and has none (L-064).
        "illustration_warning": True,
        # card_gen.py: the feature card, a page that sums a feature up for people.
        "feature_card": True,
        # status.py --save: .metadata/generated/status.md, the progress page for people.
        "status_page": True,
        # sw-view: the console, a dashboard for people, and the data files it reads.
        "console": True,
        # graph.py build: the pages people browse (an INDEX.md per folder, the master index and
        # the knowledge map). Without them graph.py board, show, find and map answer the same.
        "boards": True,
        # history.py: one log beside each spec file. Without it git alone keeps who changed what
        # (a workspace that git does not record keeps the logs in both).
        "file_history": True,
        # workspace.py init: the empty folders of a new project, each with a .gitkeep, and
        # READ-FIRST.md beside GUIDE.md. Without them a folder comes with its first file, and
        # GUIDE.md is the one guide.
        "starter_files": True,
        # review.py accept: the readiness checklist it has just checked, as review/dor.md.
        "dor_file": True,
        # sw-ship: publishing features and tasks to Jira, GitHub or GitLab for the team.
        "publish": True,
        # recap.py task: one task's recap (the feature recap lists every task either way).
        "task_recap": True,
        # recap.py brief on a plan, and L-087 on plans (feature briefs stay in both).
        "plan_brief": True,
        # debate.py: the review record (findings table) is tracked in git with the feature.
        "review_record_tracked": True,
        # foundation.py questions: each option comes with the reason for the pick.
        "question_reasons": True,
        # Agent files: the person sees which rules the app's facts added, changed or left out
        # before the files are written (conventions.md, Keep the reason).
        "rules_shown": True,
        # foundation.py cold-test: the person sees every question and answer; else the wrong ones.
        "cold_test_shown": True,
        # Design handoff: screen files of a named design skill list the features and criteria
        # they serve by ID (design-handoff.md, Audience). Fusion keeps design files ID-free.
        "design_trace": False,
        # task_prompts.py: a session holds the whole text of each rule, and also the rules no
        # task or criterion names (or that have no ID). Fusion copies the lines that name an ID.
        "every_rule": False,
        # forge.py: a criterion is built only with the named test that proves it, found in its
        # file (kitlib/proof.py).
        "test_proof": False,
        # A picture the person asked for (draw_request.py): embedded in a draft feature, or
        # asked where to save. Neither audience draws one unasked.
        "drawing_save": "embed",
    },
    "agents": {
        "illustration_warning": False,
        "feature_card": False,
        "status_page": False,
        "console": False,
        "boards": False,
        "file_history": False,
        "starter_files": False,
        "dor_file": False,
        "publish": False,
        "task_recap": False,
        "plan_brief": False,
        "review_record_tracked": False,
        "question_reasons": False,
        "rules_shown": False,
        "cold_test_shown": False,
        "design_trace": True,
        "every_rule": True,
        "test_proof": True,
        "drawing_save": "ask",
    },
}

# What each switched-off key says when a script is asked for it anyway.
REFUSALS: dict[str, str] = {
    "feature_card": "the agents audience writes no feature card; read recap.py feature instead",
    "status_page": "the agents audience writes no status page; read recap.py feature or group",
    "console": "the agents audience has no console; read recap.py feature or group",
    "publish": "the agents audience publishes nothing to a tracker",
    "task_recap": (
        "the agents audience keeps no task recap; recap.py feature lists every task, and the "
        "session prompt holds the task itself"
    ),
    "plan_brief": "the agents audience keeps briefs for features only, not for plans",
}


def name_of(manifest: dict[str, Any]) -> str:
    """The audience a loaded manifest names; absent or unknown reads as the default."""
    return workspace.governance_of(manifest)["audience"]


def of(base: Path) -> str:
    """The audience of the project folder `base` (the folder that holds project.yaml)."""
    try:
        return name_of(workspace.load(Path(base) / workspace.FLAT_MANIFEST))
    except workspace.WorkspaceError:
        return DEFAULT


def profile_of(name: str) -> dict[str, Any]:
    return dict(PROFILES.get(name, PROFILES[DEFAULT]))


def profile(base: Path) -> dict[str, Any]:
    """The profile of the project folder `base`, with its audience under `audience`."""
    name = of(base)
    return {"audience": name, **profile_of(name)}


def refusal(base: Path, key: str) -> str | None:
    """Why the project folder `base` refuses `key` in its audience, or None when it may run.
    Each script raises its own refusal with this text (audience.md, What agents changes)."""
    if profile(base).get(key, True):
        return None
    return f"{REFUSALS[key]} (governance.audience: agents; audience.md)"


def near(path: Path) -> Path:
    """The project folder that holds `path`: the nearest parent with project.yaml, else the
    path's own folder (which reads as the default audience)."""
    here = Path(path).resolve()
    for folder in [here, *here.parents]:
        if (folder / workspace.FLAT_MANIFEST).is_file():
            return folder
    return here.parent


def all_refuse(bases: list[Path], key: str) -> str | None:
    """For a tool over several projects (a program): refused only when every project refuses."""
    reasons = [refusal(base, key) for base in bases]
    return reasons[0] if reasons and all(reasons) else None


def everywhere(root: Path, key: str) -> bool:
    """False only when every project of the workspace turns `key` off: files that one reader
    shares (the console data, a program's merged index) stay while one project still uses them."""
    bases = [workspace.scope_dir(root, scope) for scope in workspace.list_scopes(root)]
    return not bases or any(profile(base).get(key, True) for base in bases)
